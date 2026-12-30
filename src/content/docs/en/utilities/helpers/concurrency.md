---
title: "Bounded concurrency"
description: "Run blocking callbacks with threaded and BoundedExecutor, preserve dependency injection, and handle overload, cancellation and shutdown."
editUrl: true
lastUpdated: false
---

Use this helper within the services and handlers of your **existing Orionis application**. Keep the current environment, configuration and runtime. The reference operations below act on values your application already owns; the commands and tests at the end are optional diagnostics.

Offload a blocking report read from the existing async service or handler that owns it. Await a `@threaded` function with an explicitly authorized file path, or pass the synchronous callback to an owned `BoundedExecutor`. Continue using the application's active event loop; do not call `asyncio.run()` inside a request. Reuse an application-owned pool for a shared workload budget and close it through its owner's existing shutdown path. The temporary-file command at the end only verifies these contracts without reading application data.

## Decorate a blocking callable

Use `orionis.support.concurrency` for blocking **synchronous I/O**. `@threaded` returns an async wrapper that preserves the original signature for reflection and DI; await it. Dependencies are resolved by the application before entering the worker thread and must be safe to use there. Coroutine functions cannot be decorated (`TypeError`). A thread does not make a client thread-safe or guarantee CPU parallelism under the GIL.

```python
from orionis.support.concurrency import threaded


@threaded
def read_report(path):
    return path.read_text(encoding="utf-8")


async def preview(path):
    return (await read_report(path))[:100]
```

## Own a worker budget

```text
BoundedExecutor(max_workers: int = 4, *, max_pending: int = 32,
                name: str = "orionis-worker")
async run(callback, /, *args, **kwargs) -> callback result
close() -> None
async aclose() -> None
```

Threads start lazily. `max_workers` must be a positive integer and `max_pending` a nonnegative integer; booleans and invalid counts raise `ValueError`. The capacity is shared by callers of the **same executor instance**, including across event loops in the process. Context-variable bindings are copied into each admitted worker call. Arguments and mutable bound objects are passed by reference rather than deep-copied.

Admission does not wait for a slot: a full instance raises `WorkQueueFullError`, a `RuntimeError`. Choose reject/retry behavior explicitly. The callback's result or exception propagates; `run()` is not an async-client adapter. Use one pool across operations intended to compete for a shared capacity. A per-operation pool, as in the optional diagnostic, does not provide a process-wide application budget.

`close()` blocks, rejects new submissions, cancels queued work where possible and joins running work. `await aclose()` moves shutdown off the loop and drains it before propagating cancellation. Closing is terminal; submissions after close raise `RuntimeError`. Close only pools you own, not the private shared pool used by `@threaded`.

```python
from orionis.support.concurrency import BoundedExecutor


async def calculate_total(prices):
    pool = BoundedExecutor(max_workers=2, max_pending=8, name="totals")
    try:
        return await pool.run(sum, prices)
    finally:
        await pool.aclose()


def finish_in_sync_host(pool: BoundedExecutor):
    pool.close()
```

## Cancellation and resource ownership

Cancelling attempts to prevent a queued native call from starting. A race can make it already running: admitted running work must finish before cancellation propagates and its slot is released. Cancellation is not rollback. Configure finite timeouts on blocking I/O; Python cannot forcibly terminate a blocked thread. Do not free files, clients or buffers still used by that thread.

The same module exposes three helpers with different ownership contracts:

| API | Behavior |
| --- | --- |
| `await wait_for_completion(pending)` | Accept an asyncio Future/Task. Cancellation detaches the waiter without cancelling the future; its owner must still collect it. |
| `await complete_on_cancel(awaitable, *, on_cancel=None)` | Drain owned work before propagating cancellation, including repeated cancellation. The optional hook is synchronous. Late failures go to the active failure runtime. |
| `close_abandoned_awaitable(result, *, on_error)` | Synchronous cleanup for unconsumed awaitables. Close a closeable coroutine or request future cancellation on its owner loop; report deferred cleanup errors through the callback. |

These are cleanup primitives, not timeout handlers or task schedulers. Wait for a Future on its owning loop: `wait_for_completion()` is not a cross-loop bridge. When `close_abandoned_awaitable()` receives a Future, invoke it from an operation with a running loop so it can identify whether cancellation must be scheduled on another loop. Keep ownership explicit rather than discarding the task after cancelling a wait.

## Framework worker budgets

Defaults below are **per process**, not shared across server worker processes:

| Work | Active | Additional pending |
| --- | ---: | ---: |
| `@threaded` | 4 | 32 |
| Argon2 + bcrypt | 2 | 14 |
| Template loading and warmup | 2 | 64 |
| SMTP `sendMany()` | 4 | 16 |

SMTP batch calls accept up to 100 prepared messages. Ordinary SMTP `send()` retains its separate executor path. Queued logging uses its own handler listener and `queue_capacity`, not these pools. Multiply process budgets by the deployed worker count. Capacity does not bound memory held by arguments, returned results or SDK buffers. See [hashing](/en/cryptography/hashing/password-storage#hashing-worker-budget), [views](/en/views/configuration-and-cache#view-warmup), [mail](/en/mail/transports-and-extensions#smtp-batches) and [logging](/en/logging/configuration#logging-queue-capacity).

For the SMTP transport, pass prepared messages from the existing mail pipeline. Use only with a configured test destination.

```python
async def send_prepared(transport, messages):
    if len(messages) == 1:
        return (await transport.send(messages[0], mailer="smtp", driver="smtp"),)
    return await transport.sendMany(messages, mailer="smtp", driver="smtp")
```

## Optional: inspect a synthetic case with a command

If you want an isolated check, add this complete module only when its path is unused and the application's existing command discovery includes that directory. It uses synthetic data within normal CLI dispatch; installing it is not required to use this helper in a service.

```python title="app/console/commands/utility_concurrency_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.support.concurrency import BoundedExecutor, threaded


@threaded
def read_report(path: Path) -> str:
    """
    Read the supplied UTF-8 report in a worker thread.

    Parameters
    ----------
    path : Path
        Owned report path supplied explicitly to the callback.

    Returns
    -------
    str
        UTF-8 text read from the supplied report.
    """
    return path.read_text(encoding="utf-8")


class UtilityConcurrencyCommand(BaseCommand):
    """Read an owned temporary report through bounded worker APIs."""

    signature: str = "docs:utility-concurrency"
    description: str = "Read an owned report through both bounded execution APIs."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """
        Execute the documented operation in the existing application.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by native command dispatch.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        pool = BoundedExecutor(2, max_pending=8, name="report-docs")
        try:
            with TemporaryDirectory() as directory:
                path = Path(directory) / "report.txt"
                path.write_text("Report ready", encoding="utf-8")
                decorated = await app.invoke(read_report, path=path)
                owned = await pool.run(path.read_text, encoding="utf-8")
                self.writeLine(f"{decorated}; {owned}")
        finally:
            await pool.aclose()
        return 0
```

```shell
uv run orionis docs:utility-concurrency
```

It prints `Report ready; Report ready`. The injected application invokes the decorated function with an explicit file path. Native async clients should instead be awaited on their owning loop.

## Optional native checks

The following tests are optional regression checks in the current application. They are not part of the helper's runtime setup.

The four complete native tests below use bounded waits and always release owned work:

```python title="tests/utility_runtime_docs/test_concurrency.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

import asyncio
import inspect
from contextvars import ContextVar
from threading import Event
from orionis.support.concurrency import (
    BoundedExecutor,
    WorkQueueFullError,
    close_abandoned_awaitable,
    complete_on_cancel,
    wait_for_completion,
)
from orionis.test import TestCase


def wait_for_release(started: Event, release: Event) -> str:
    """
    Wait for the owning test to release its worker.

    Parameters
    ----------
    started : Event
        Signal published when the native worker starts.
    release : Event
        Signal controlled by the owning test to finish native work.

    Returns
    -------
    str
        Completion marker after the owner releases its worker.
    """
    started.set()
    if not release.wait(timeout=5):
        message = "The test did not release its worker."
        raise TimeoutError(message)
    return "complete"


class TestUtilityConcurrency(TestCase):
    """Verify bounded admission, context propagation and cleanup."""

    async def testContextAndCapacity(self) -> None:
        """
        Verify context propagation and immediate overload rejection.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        value = ContextVar("utility_docs_value", default="missing")
        pool = BoundedExecutor(1, max_pending=0)
        started, release = Event(), Event()
        token = value.set("report-7")
        try:
            self.assertEqual(await pool.run(value.get), "report-7")
            pending = asyncio.create_task(pool.run(wait_for_release, started, release))
            try:
                self.assertTrue(await asyncio.to_thread(started.wait, 2))
                with self.assertRaises(WorkQueueFullError):
                    await pool.run(str, "another")
            finally:
                release.set()
                await pending
        finally:
            value.reset(token)
            await pool.aclose()

    async def testCancellationDrainsRunningWork(self) -> None:
        """
        Drain admitted work before propagating cancellation.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        pool = BoundedExecutor(1, max_pending=0)
        started, release = Event(), Event()
        pending = asyncio.create_task(pool.run(wait_for_release, started, release))
        try:
            self.assertTrue(await asyncio.to_thread(started.wait, 2))
            pending.cancel()
            await asyncio.sleep(0)
            self.assertFalse(pending.done())
            release.set()
            with self.assertRaises(asyncio.CancelledError):
                await pending
        finally:
            release.set()
            await asyncio.gather(pending, return_exceptions=True)
            await pool.aclose()

    async def testWaitingAndAbandonedCoroutine(self) -> None:
        """
        Collect owned results and close an unconsumed coroutine.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        pending = asyncio.create_task(asyncio.sleep(0, result="ready"))
        self.assertEqual(await wait_for_completion(pending), "ready")
        self.assertEqual(await complete_on_cancel(asyncio.sleep(0, result=3)), 3)
        abandoned = asyncio.sleep(0)
        close_abandoned_awaitable(abandoned, on_error=self.fail)
        self.assertEqual(inspect.getcoroutinestate(abandoned), inspect.CORO_CLOSED)

    async def testClosedPoolRejectsWork(self) -> None:
        """
        Reject submissions after the owned executor closes.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        pool = BoundedExecutor(1)
        await pool.aclose()
        with self.assertRaises(RuntimeError):
            await pool.run(str, "closed")
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_concurrency.py --no-panel --verbosity 1
```
