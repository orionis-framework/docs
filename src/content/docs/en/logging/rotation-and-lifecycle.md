---
title: "Configuring rotation and lifecycle"
description: "File locations, suffixes, retention by file count, and the actual behavior of log rotation and shutdown."
editUrl: true
lastUpdated: false
---

Work inside your **existing Orionis application**, using its current environment, providers and bootstrap. Run commands from that application's root; add the named example files only when those names are unused. No second application or manual event loop is needed.

The selected channel determines which file receives records and how it rotates. All six channels write to the local filesystem; `stack` means a single file rather than a combination of channels. Set its fields in [Logging configuration](/en/logging/configuration) and use the [facade or service](/en/logging/writing-logs) to write messages.

<a id="log-files"></a>

## Where files are written

Default paths start at the project root:

| Channel | Default path | Initial opening |
|---|---|---|
| `stack` | `storage/logs/stack.log` | When the logger initializes, even if the first message is filtered out. |
| `hourly` | `storage/logs/hourly_{suffix}.log` | When the first record passes the level filter. |
| `daily` | `storage/logs/daily_{suffix}.log` | When the first record passes the level filter. |
| `weekly` | `storage/logs/weekly_{suffix}.log` | When the first record passes the level filter. |
| `monthly` | `storage/logs/monthly_{suffix}.log` | When the first record passes the level filter. |
| `chunked` | `storage/logs/chunked_{suffix}.log` | When the first record passes the level filter. |

Parent directories are created automatically. Records are appended using UTF-8. The process user needs permission to create and write files, and to delete them when using rotating channels.

Configuration entities require a nonempty string ending in `.log`; rotating channels also require the literal `{suffix}` placeholder. Put it in the **filename**, as shown here: cleanup only scans the directory of the file that has just been closed. Using `{suffix}` to split periods into separate directories does not provide cleanup across those directories.

Relative paths resolve from the application root; absolute paths retain their location for every built-in channel, including initial `stack` setup and channel switching.

<a id="time-rotation"></a>

## Rotation by period

For time-based channels, the record’s creation time determines the destination file and the timestamp printed in the log. A record queued before midnight still belongs to that day when the listener writes it after midnight. A change of suffix closes the open file and triggers retention. Cleanup runs on rotation.

| Channel | Suffix | Effective file boundary |
|---|---|---|
| `hourly` | `YYYY-MM-DD_HH` | Hour change in the application's configured timezone. |
| `daily` | `YYYY-MM-DD` | Date change in that timezone. |
| `weekly` | `YYYY-weekWW` | ISO week change: Monday, using the ISO year. |
| `monthly` | `YYYY-MM` | Calendar month change. |

December 29, 2025 belongs to ISO week `2026-week01`. When clocks move back, the second occurrence of an hour adds its UTC offset to the hourly filename, for example `2026-11-01_01_-0500` in `America/New_York`. The built-in resolvers use the current application zone each time. They convert aware datetimes to that zone and interpret naive datetimes as local time. Set a resolver’s `tz` to a specific `tzinfo` to pin it, or assign `None` to follow the application again.

```dotenv
LOG_CHANNEL=daily
LOG_LEVEL=INFO
LOG_PATH=storage/logs/application_{suffix}.log
LOG_RETENTION=int:14
```

With that configuration, a record on October 23 writes to `application_2026-10-23.log`. The first record of the following day opens `application_2026-10-24.log`. Changing `.env` requires reloading application configuration as explained in [Environment](/en/environment); reloading the logger alone does not do that.

### What `daily.at` affects

`Daily.at` accepts `datetime.time` or a string supported by `time.fromisoformat()`, such as `"02:30:00"`. The resolver can calculate the next time through `getNextRotationTime()`, but the integrated handler **does not call that method**: it decides when to rotate by comparing suffixes. Therefore, `LOG_ROTATION_TIME=02:30:00` does not move the effective daily boundary from midnight to 02:30 or schedule a cleanup task.

<a id="size-rotation"></a>

## `chunked`: size, suffixes, and compression

Configuration exposes `mb_size` —an integer from 1 to 1000, default 10— and `files` —a positive integer, default 5—. The factory converts `mb_size` to bytes using `mb_size * 1024 * 1024`, making the effective unit MiB. The handler counts the encoded text bytes and its line break.

`ChunkedSuffixResolver.getSuffix()` produces a suffix formatted as `YYYYMMDD_HHMMSS_counter`. The handler keeps its current suffix while the file is below `max_bytes`, and requests a new one when the threshold has been reached. Consecutive records therefore accumulate in the same file until size-based rotation.

For example, three small consecutive messages stay in one active `.log` file when their accumulated size remains below the threshold. A later record triggers rotation once the accumulated size reaches the threshold. The counter starts at `0001` for each resolver instance; timestamp and counter are not a global identifier across processes.

```dotenv
LOG_CHANNEL=chunked
LOG_PATH=storage/logs/application_{suffix}.log
LOG_MB_SIZE=int:10
LOG_FILES=int:5
```

Gzip compression runs during rotation, after closing the previous file. It stages a complete gzip archive in a uniquely named temporary file before replacing the destination, preserving an existing archive if compression fails. On success, the original `.log` is removed. The active file remains uncompressed; `close()` does not compress it. Compression and temporary-file cleanup errors are observed through the failure runtime.

The handler checks size **before** writing the next record, using the bytes already accumulated. It does not anticipate the next message's size: one entry can exceed the threshold. This is also not a maximum disk usage limit.

<a id="log-retention"></a>

## What retention preserves

The names `retention_hours`, `retention_days`, `retention_weeks`, and `retention_months` express the channel's period, but the factory passes them directly as `backup_count`. Cleanup retains a **number of files** rather than comparing record age with a duration.

| Channel | Field | Default | Entity validation range |
|---|---|---|---|
| `stack` | No integrated retention | — | — |
| `hourly` | `retention_hours` | `24` | `1` to `168` |
| `daily` | `retention_days` | `7` | `1` to `90` |
| `weekly` | `retention_weeks` | `4` | `1` to `12` |
| `monthly` | `retention_months` | `4` | `1` to `12` |
| `chunked` | `files` | `5` | Integer greater than `0` |

On every rotation, cleanup runs in this order:

1. Find files in the directory of the file that has just been closed.
2. Select names matching the template, including the `.gz` variant.
3. Sort by modification time (`mtime`), newest first.
4. Delete each matched file beyond `backup_count`; `.log` and `.log.gz` are separate entries and are ranked independently.
5. The handler then opens the new active file.

```mermaid
flowchart TD
    A[Record accepted by the level filter] --> B[Obtain suffix]
    B --> C{Suffix changed or max_bytes reached?}
    C -- No --> G[Write and update byte count]
    C -- Yes --> D[Close previous file]
    D --> E[Compress when enabled]
    E --> F[Keep the newest backup_count files]
    F --> H[Open active file]
    H --> G
```

After this sequence there may be up to **`backup_count + 1` files**: those kept during cleanup plus the new active file. Setting `daily.retention_days=7` does not delete each record exactly seven days later. Periods without traffic generate no files, while changing `mtime` or sharing a pattern with another process affects which files count as newest.

Cleanup does not run when constructing a handler with no active file or when closing it. Filesystem inspection and deletion errors are observed through the failure runtime and suppressed, so retention remains attempted cleanup rather than a strict maximum-space guarantee. Configuration entities reject zero retention; do not use it to disable keeping files.

<a id="logger-lifecycle"></a>

## Initialization, channel switching, and shutdown

The service reads `app.config("logging")` during construction and prepares the native logger on its first operation that requires it. It initializes a single default channel. Channel enumeration methods inspect configuration or the handler cache without forcing initialization.

`switchChannel(name)` closes and removes current handlers before creating the replacement. A missing channel returns `False` before removing them; a configured channel whose creation fails can return `False` after the logger has lost its handlers. Check the result and `getActiveChannel()` when the change matters to your operation. Switching does not modify `logging.default`.

`reloadConfiguration()` removes handlers, reads application configuration again, and rebuilds the default channel. It does not preserve a previous channel switch or reload `.env` or Python configuration modules. Initialization and reloading can raise `RuntimeError`.

`close()` attempts every handler before clearing its references. It observes and suppresses ordinary `OSError`, `RuntimeError`, and `ValueError` from cleanup; queued delivery failures and unexpected exceptions propagate after cleanup. It is idempotent but does not permanently disable the service: a later record can initialize it again. The native HTTP/CLI entry point performs final closure after callbacks; keep that responsibility in the existing lifecycle:

```text
HTTP/CLI shutdown callbacks → final runtime owner → logger.aclose()
```

No additional callback is needed for normal application shutdown. Avoid logging after final cleanup, because that can reopen the logger. See the [application lifecycle](/en/application/lifecycle) for ownership and hook ordering.

```python
from orionis.logging.contracts.logger import ILogger
from orionis.foundation.contracts.application import IApplication


def reload_logger(app: IApplication, logger: ILogger):
    logger.reloadConfiguration()
    channel = app.config("logging.default")
    if channel:
        logger.switchChannel(channel)
    return logger.getActiveChannel(), logger.getLogger().name
```

<a id="log-concurrency"></a>

## Workers, concurrency, and write errors

The service uses thread locks for initialization, switching, reloading, and closing; the rotating handler protects writes and file changes with another lock. These mechanisms work within a process: there is no distributed lock or rotation coordination between workers or servers.

Each process owns its counters and file descriptors. Processes sharing a template in a shared directory can compress or delete files another process is still using. Separate their files by configuring an instance-specific path at deployment, or adopt an external collection infrastructure. [Configuration](/en/logging/configuration) explains how to construct a path from configuration values.

With the default `queue_capacity=0`, writing, gzip compression and deletion are synchronous. A positive [queue capacity](/en/logging/configuration#logging-queue-capacity) moves that work to a bounded listener thread. It does not add a network transport or cross-process rotation coordination.

The handler captures `OSError` during emission and reports it through `handleError(record)`, the standard logging mechanism. Returning `None` is not a persisted-write acknowledgment. Other errors, such as those from a custom formatter, are not covered by that `OSError` handler.

<a id="handler-extension"></a>

## Integrating your own handler

`getLogger()` returns the underlying `logging.Logger`. You can attach another handler through the standard API; coordinate its lifecycle because `switchChannel()`, `reloadConfiguration()`, and `close()` remove handlers attached to that logger. The service uses a shared native logger name, `__orionis__`, within the process: manually constructing another `Logger` does not provide an isolated destination.

The factory recognizes only the six integrated names; the service has no `extend` channel registry. This complete native test creates and closes an isolated daily handler without changing the application logger or its files:

```python title="tests/logging_docs/test_logging_handler.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.foundation.contracts.application import IApplication
from orionis.logging.handlers.rotating_handler_factory import RotatingHandlerFactory
from orionis.test import TestCase


class TestLoggingHandler(TestCase):
    """Verify the documented logging behavior."""

    def testOwnedHandler(self, app: IApplication) -> None:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        with TemporaryDirectory() as directory:
            handler = RotatingHandlerFactory.createHandler(
                channel_name="daily",
                channel_config={
                    "path": str(Path(directory) / "audit_{suffix}.log"),
                    "level": logging.WARNING,
                    "retention_days": 14,
                },
                app_root=str(app.path("root")),
            )
            if handler is None:
                self.fail("The daily factory must return a handler.")
            handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
            try:
                handler.handle(
                    logging.LogRecord(
                        "docs.audit",
                        logging.WARNING,
                        __file__,
                        0,
                        "event=audit-ready",
                        (),
                        None,
                    ),
                )
            finally:
                handler.close()
            files = list(Path(directory).glob("audit_*.log"))
            self.assertEqual(len(files), 1)
            self.assertIn(
                "WARNING event=audit-ready", files[0].read_text(encoding="utf-8"),
            )
```

`createHandler(channel_name: str, channel_config: dict, app_root: str) -> Handler | None` returns `FileHandler` for `stack`, `AdvancedRotatingFileHandler` for the other five channels, or `None` for an unsupported name. It accepts a numeric level; `Logger` normalizes `Level` or strings before calling the factory. The factory uses the supplied `path` or `storage/logs/default.log`, with a default level of `20`; it does not replace configuration entity validation. Its `stack` opens the file lazily, unlike the service's default initialization.

<a id="suffix-resolvers"></a>

## Suffix resolver contract

`SuffixResolver` is an abstract contract with two methods. All integrated implementations expose:

```text
getSuffix(dt: datetime | None = None) -> str
getNextRotationTime(current_time: datetime) -> datetime
```

| Class | Constructor | `getNextRotationTime()` result |
|---|---|---|
| `HourlySuffixResolver` | `()` | Next change of local hour or occurrence of a repeated hour. |
| `DailySuffixResolver` | `(at_time: time \| None = None)` | Next configured daily date/time; the following day if it has passed. |
| `WeeklySuffixResolver` | `(at_time: time \| None = None)` | The upcoming Monday at that time; today if it is Monday before the configured time, otherwise next week. |
| `MonthlySuffixResolver` | `(at_time: time \| None = None)` | The upcoming first day at that time; today if it is the first before that time, otherwise next month. |
| `ChunkedSuffixResolver` | `()` | One elapsed hour later in the resolver’s zone. Chunk rotation uses the file size. |

For the three constructors with `at_time`, `None` means midnight. When a configured boundary falls in a skipped local hour, the resolver advances to the next existing daily, weekly or monthly boundary. These are extension APIs: the integrated handler consumes `getSuffix()` and does not schedule the time calculated by `getNextRotationTime()`.

```python title="tests/logging_docs/test_logging_suffixes.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

from datetime import UTC, datetime, time
from orionis.logging.handlers.daily_suffix_resolver import DailySuffixResolver
from orionis.logging.handlers.weekly_suffix_resolver import WeeklySuffixResolver
from orionis.test import TestCase


class TestLoggingSuffixes(TestCase):
    """Verify the documented logging behavior."""

    def testExplicitTimezone(self) -> None:
        """
        Verify the documented logging operation.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        moment = datetime(2026, 10, 23, 15, 30, tzinfo=UTC)
        daily = DailySuffixResolver(time(2, 30))
        daily.tz = UTC
        weekly = WeeklySuffixResolver()
        weekly.tz = UTC
        self.assertEqual(daily.getSuffix(moment), "2026-10-23")
        self.assertEqual(weekly.getSuffix(moment), "2026-week43")
```

```python
from datetime import datetime, time
from orionis.logging.handlers.daily_suffix_resolver import DailySuffixResolver

resolver = DailySuffixResolver(time(2, 30))
print(resolver.getNextRotationTime(datetime.now().astimezone()))
```

<a id="handler-api"></a>

## `AdvancedRotatingFileHandler` reference

```text
AdvancedRotatingFileHandler(
    path_template: str,
    suffix_resolver: SuffixResolver,
    max_bytes: int | None = None,
    backup_count: int = 5,
    encoding: str = "utf-8",
    *,
    delay: bool = True,
    compress_rotated: bool = False,
    app_root: str = ".",
) -> None

emit(record: LogRecord) -> None
close() -> None
```

`path_template` and `app_root` determine the path; `suffix_resolver` generates suffixes. `max_bytes=None` disables the size check. `backup_count` controls how many files are kept during rotation. `encoding` is used both to write and count bytes. `delay=True` defers opening until the first emission; `False` prepares the stream in the constructor. `compress_rotated=True` compresses files closed during rotation.

`emit()` formats a record, adds `\n`, ensures the correct file, writes, and updates the byte counter. `close()` closes the stream under a lock and delegates to the base class without compression or cleanup. Reopening an existing file restores its initial size; later external writes do not continuously update that counter.

The configuration attributes above are accessible on the handler, as are `stream`, `current_path`, `current_suffix`, and `file_size`. The latter represent active-file state rather than an API for forcing rotation. The handler maintains an internal path cache and exposes no public manual cleanup or `rotate()` method.

```python
import logging
from tempfile import TemporaryDirectory
from orionis.logging.handlers.daily_suffix_resolver import DailySuffixResolver
from orionis.logging.handlers.advanced_rotating_file_handler import AdvancedRotatingFileHandler

with TemporaryDirectory() as root:
    handler = AdvancedRotatingFileHandler("events_{suffix}.log", DailySuffixResolver(), app_root=root)
    try:
        record = logging.makeLogRecord({"msg": "Export completed", "levelno": logging.INFO})
        handler.emit(record)
    finally:
        handler.close()
```

<a id="logging-async-close"></a>

## Drain queued logging on shutdown

`await logger.aclose()` is available on `ILogger` and `Logger`. It stops queue admission, waits for accepted records, closes owned handlers and reports background failures after cleanup. `close()` remains synchronous; use `aclose()` from an event loop.

```python title="tests/logging_docs/test_logging_queue.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

import asyncio
import logging
from pathlib import Path
from queue import Full
from tempfile import TemporaryDirectory
from orionis.foundation.contracts.application import IApplication
from orionis.logging.handlers.queued import BoundedQueueHandler
from orionis.support.concurrency import complete_on_cancel
from orionis.test import TestCase


class TestLoggingQueue(TestCase):
    """Verify the documented logging behavior."""

    async def testAcceptedRecords(self, app: IApplication) -> None:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        with TemporaryDirectory() as directory:
            target = Path(directory) / "queued.log"
            sink = logging.FileHandler(target, encoding="utf-8")
            sink.setFormatter(logging.Formatter("%(message)s"))
            handler = BoundedQueueHandler(sink, capacity=4, app=app)
            accepted: list[str] = []
            rejected = 0
            try:
                for index in range(20):
                    message = f"event=queued item={index}"
                    record = logging.LogRecord(
                        "docs.queue", logging.INFO, __file__, 0, message, (), None,
                    )
                    try:
                        handler.handle(record)
                    except Full:
                        rejected += 1
                    else:
                        accepted.append(message)
            finally:
                await complete_on_cancel(asyncio.to_thread(handler.close))
            self.assertTrue(accepted)
            self.assertEqual(len(accepted) + rejected, 20)
            self.assertEqual(target.read_text(encoding="utf-8").splitlines(), accepted)
```

This complete test owns a temporary queued handler and checks accepted records after draining; it leaves the shared application logger untouched. The number of rejected records depends on scheduling and is deliberately not fixed. For configured queued logging, application HTTP/CLI shutdown performs this cleanup after lifecycle callbacks, including when a callback fails. The queue does not guarantee durable delivery after abrupt process termination, and cancellation cannot interrupt an in-progress native file write safely.

In queued mode, standard handler emission failures are retained by the listener and exposed as `LoggingDeliveryError`; a successful enqueue does not acknowledge persistence. Handle overload or sink failures through the application's policy without recursively logging the same failure to the affected queue.

Use a logger owned by the test. The application manages the shared logger.

```python
from orionis.logging.contracts.logger import ILogger


async def finish_test(logger: ILogger):
    await logger.aclose()
```

## Run the documented checks

Save the named test modules inside the existing application and run:

```shell
uv run orionis tests --start-dir tests/logging_docs --verbosity 1 --no-panel
```

These cases use the application's native runner and test-owned temporary resources. They do not start another application or replace its environment, bootstrap or log configuration.
