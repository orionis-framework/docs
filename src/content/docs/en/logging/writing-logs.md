---
title: "Recording application events"
description: "Record events with Log or ILogger, inspect channels, and use the logging service's complete synchronous API."
editUrl: true
lastUpdated: false
---

Work inside your **existing Orionis application**, using its current environment, providers and bootstrap. Run commands from that application's root; add the named example files only when those names are unused. No second application or manual event loop is needed.

The `Log` facade and `ILogger` contract access the application logger. Use them from controllers, commands, jobs, services, or other components: [logging configuration](/en/logging/configuration) determines where records go and which levels are accepted.

<a id="logger-facade"></a>

## Record events with the Log facade

Import the facade from the public module. During normal application operation, its writing methods are **synchronous**, including inside an `async def` action:

```python title="app/http/controllers/import_status_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.support.facades import Log


class ImportStatusController:
    """Report the requested import status through the existing logger."""

    async def __call__(self, import_id: int) -> JSONResponse:
        """
        Handle the operation with the existing application logger.

        Parameters
        ----------
        import_id : int
            Value supplied for ``import_id``.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        Log.info(f"event=import-status-requested import_id={import_id}")
        return JSONResponse({"import_id": import_id, "status": "ready"})
```

Save this controller in `app/http/controllers/import_status_controller.py`. Before loading the following route block, also save the `OrderAuditController`, `HealthLogController` and `LoggingStatusController` modules shown later in this guide: all four imports must exist. Append the block to the API route file already registered by your application, normally `routes/api.py`:

```python title="routes/api.py"
"""Exercise logging through the existing application runtime."""

from orionis.support.facades import Route
from app.http.controllers.import_status_controller import ImportStatusController
from app.http.controllers.order_audit_controller import OrderAuditController
from app.http.controllers.health_log_controller import HealthLogController
from app.http.controllers.logging_status_controller import LoggingStatusController

Route.get("/imports/{import_id:int}/status", ImportStatusController)
Route.get("/orders/{order_id:int}/audit", [OrderAuditController, "show"])
Route.get("/internal/logging/health", HealthLogController)
Route.get("/internal/logging/status", LoggingStatusController)
```

With the default configuration, the `INFO` event reaches `storage/logs/stack.log`. Do not add `await` to `Log.info(...)` after normal startup: the method returns `None`. With `queue_capacity=0`, writing and rotation run in the calling thread; an asynchronous action does not turn file access into asynchronous I/O. A positive queue capacity moves delivery to the listener thread while the producer method remains synchronous.

<a id="logger-provider"></a>

### How the service is obtained

The native provider registers `ILogger → Logger` as a **singleton**, with the `x-orionis-ILogger` alias. Its asynchronous `boot()` executes `await Log.pin()`, retaining that same service on the facade. HTTP and CLI startup await this stage before executing application components; you do not need to register the provider manually.

`app.create()` can leave asynchronous provider boot pending. Normal HTTP/CLI dispatch awaits readiness before invoking application components; keep that lifecycle under the native entry point. You can also resolve and call `ILogger` directly, as shown below. The service methods remain synchronous in both cases.

Use only in a test that owns a fresh application and its shutdown.

```python
from orionis.foundation.contracts.application import IApplication


async def start_test_application(app: IApplication):
    app.create()
    await app.boot()
    return app.config("logging.default")
```

<a id="logger-injection"></a>

## Constructor and method injection

Import the contract from `orionis.logging.contracts.logger`. Use constructor injection when several actions need to record events:

```python title="app/http/controllers/order_audit_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.logging.contracts.logger import ILogger


class OrderAuditController:
    """Record order access using the injected application logger."""

    def __init__(self, logger: ILogger) -> None:
        """
        Store the injected application logger.

        Parameters
        ----------
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        self.logger = logger

    async def show(self, order_id: int) -> JSONResponse:
        """
        Record the selected order and return its identifier.

        Parameters
        ----------
        order_id : int
            Value supplied for ``order_id``.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        message = f"event=order-viewed order_id={order_id}"
        self.logger.info(message)
        return JSONResponse({"order_id": order_id})
```

If only one action needs the service, declare it on the method:

```python title="app/http/controllers/health_log_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.logging.contracts.logger import ILogger


class HealthLogController:
    """Record a diagnostic health event."""

    async def __call__(self, logger: ILogger) -> JSONResponse:
        """
        Handle the operation with the existing application logger.

        Parameters
        ----------
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        logger.debug("event=health-checked")
        return JSONResponse({"ok": True})
```

Save each controller under the filename shown and append the complete route block to your already registered API route file. The `/internal/logging/*` inspection examples belong behind your application's existing internal access policy. Use your running server and actual base URL to request the corresponding URLs, including your existing route prefix. `uv run orionis serve` is only needed when starting a development server. See the [routing API](/en/http/routing). The container supplies `ILogger`; it is not a payload field. The same contract works in services, commands, and other components that the framework constructs or invokes through its container. A direct Python call does not inject arguments automatically.

Save this complete command in the existing commands directory. Explicit resolution is asynchronous and subsequent use is synchronous:

```python title="app/console/commands/logging_resolve_command.py"
"""Exercise logging through the existing application runtime."""

from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger


class LoggingResolveCommand(BaseCommand):
    """Verify the documented logging behavior."""

    signature: str = "docs:logs-resolve"
    description: str = "Verify the documented logging operation."
    timestamps: bool = False

    async def handle(self, app: IApplication, logger: ILogger) -> int:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        int
            Complete the operation and return its documented result.
        """
        resolved = await app.make(ILogger)
        if resolved is not logger:
            return 1
        logger.info("event=startup-check-completed")
        self.writeLine("Application logger resolved.")
        return 0
```

The returned implementation is `Logger`, exported by `orionis.logging`. Receive **`ILogger` as your dependency** to reuse the provider singleton. Injecting the concrete `Logger` class can autoconstruct a different wrapper because the native binding is registered by contract. Both wrappers target the standard logger `__orionis__`: initializing a new one closes and replaces the previous instance's handlers. Do not construct a logger per request.

<a id="logger-write-methods"></a>

## Writing methods

These are the service's five public writing signatures; the pinned facade exposes the same operations:

```text
debug(message: str) -> None
info(message: str) -> None
warning(message: str) -> None
error(message: str) -> None
critical(message: str) -> None
```

| Method | When to use it |
| --- | --- |
| `debug` | Diagnostic details about an operation: identifiers, stages, or decisions. |
| `info` | Normal events worth retaining, such as a completed import. |
| `warning` | An unusual condition from which the application can still recover. |
| `error` | An operation failed, although the process can continue handling others. |
| `critical` | A serious failure compromises an essential application function. |

```python title="app/console/commands/logging_levels_command.py"
"""Exercise logging through the existing application runtime."""

from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger
from orionis.support.facades import Log


class LoggingLevelsCommand(BaseCommand):
    """Verify the documented logging behavior."""

    signature: str = "docs:logs-levels"
    description: str = "Verify the documented logging operation."
    timestamps: bool = False

    async def handle(self, app: IApplication, logger: ILogger) -> int:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        int
            Complete the operation and return its documented result.
        """
        facade_logger = await Log.resolve()
        if facade_logger is not logger or await app.make(ILogger) is not logger:
            return 1
        Log.debug("event=import-started import_id=42")
        Log.info("event=import-completed import_id=42 rows=3")
        Log.warning("event=import-retry-scheduled import_id=42")
        Log.error("event=import-failed import_id=42")
        Log.critical("event=import-storage-unavailable")
        self.writeLine("Five demonstration events submitted.")
        return 0
```

Run `uv run orionis docs:logs-levels` after saving that command. It prints a confirmation and illustrates all five levels; select the one matching the actual outcome of your operation. Records below the channel threshold are discarded. A `None` result does not confirm a record was written: it might have been filtered.

Each method accepts **one message only**. It does not accept the standard logger's `*args`, `extra`, `exc_info`, or `stack_info` arguments. Build the string before calling, or use [`getLogger()`](#logger-standard) for advanced options. This contract has no native `Log.log()`, `Log.notice()`, or `Log.exception()` methods.

Messages are forwarded without trimming, sanitization, or automatic request context. The caller is responsible for selecting fields and handling sensitive information while constructing the message. The built-in format is `date [LEVEL]: message`, with the date format `%Y-%m-%d %H:%M:%S`.

<a id="logger-inspection"></a>

## Inspect names and channels

```text
name: str
getAvailableChannels() -> list[str]
getActiveChannels() -> list[str]
getActiveChannel() -> str | None
```

`name` is `"__orionis__"`: the shared standard logger identifier, **not** the file channel name. `ILogger` declares a property; `Logger` implements it with a class attribute.

| Query | Result and effect |
| --- | --- |
| `getAvailableChannels()` | A new list of keys from `logging.channels`, in configuration order. Does not check whether each channel can be constructed. |
| `getActiveChannels()` | A new list containing the names of handlers registered in the wrapper. Normally contains one name. |
| `getActiveChannel()` | The first active name, or `None` when no handlers are registered. |

These queries do not initialize the logger or open files. A newly constructed service can report available channels while also returning `[]` and `None` for active state. The first message or `getLogger()` performs initialization. A fallback can appear as `fallback` even though it is absent from configured channels.

```python title="app/http/controllers/logging_status_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.logging.contracts.logger import ILogger


class LoggingStatusController:
    """Inspect the existing logger without changing its channels."""

    async def __call__(self, logger: ILogger) -> JSONResponse:
        """
        Handle the operation with the existing application logger.

        Parameters
        ----------
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        return JSONResponse(
            {
                "logger": logger.name,
                "available": logger.getAvailableChannels(),
                "active": logger.getActiveChannel(),
                "active_channels": logger.getActiveChannels(),
            },
        )
```

This inspection example is intended for an internal tool. Active state describes the wrapper; manually changing standard logger handlers does not update its cache of names.

<a id="logger-switch-channel"></a>

## Change the active channel

```text
switchChannel(channel_name: str) -> bool
```

Accepts an exact key from `logging.channels`, such as `"daily"`. When present, it initializes the logger if needed, closes and removes current handlers, then constructs the target handler. Returns `True` when the new handler is attached; it also attempts to record `Successfully switched to channel: daily` at `INFO`, subject to the new channel filter.

```python title="app/console/commands/logging_select_command.py"
"""Exercise logging through the existing application runtime."""

from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger
import json


class LoggingSelectCommand(BaseCommand):
    """Verify the documented logging behavior."""

    signature: str = "docs:logs-select"
    description: str = "Verify the documented logging operation."
    timestamps: bool = False

    async def handle(self, app: IApplication, logger: ILogger) -> int:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        int
            Complete the operation and return its documented result.
        """
        if await app.make(ILogger) is not logger:
            return 1
        changed = logger.switchChannel("daily")
        self.writeLine(
            json.dumps({"changed": changed, "active": logger.getActiveChannel()}),
        )
        return int(not changed)
```

Selection affects **every operation using the service in that process**, including concurrent requests. It does not create a request-local channel context and is not restored when a function exits. It also leaves `logging.default` unchanged: `reloadConfiguration()` or reconstruction after `close()` returns to the default.

An unconfigured name returns `False` before changing state. A construction failure after handlers were removed can return `False` and leave the logger **without an active channel**: the previous handler is not restored automatically. The method contains `OSError`, `RuntimeError`, and `ValueError`; it does not guarantee catching every error type from modified configuration. Check the result and state before depending on an operational channel change.

<a id="logger-reload"></a>

## Reload configuration

```text
reloadConfiguration() -> None
```

Closes handlers, clears the channel cache, rereads `app.config("logging")`, and reconstructs the default channel. Finally emits `Logger configuration reloaded successfully` at `INFO`; the threshold may filter it. Any exception during this process is raised as `RuntimeError`, preserving its original cause.

The method rereads **application runtime configuration**. It does not execute `config/logging.py` again, reload `.env`, or change bootstrap cache. Use [application configuration](/en/application/api#application-config) mechanisms for deliberate runtime changes:

```python title="app/console/commands/logging_reload_command.py"
"""Exercise logging through the existing application runtime."""

from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger
import json


class LoggingReloadCommand(BaseCommand):
    """Verify the documented logging behavior."""

    signature: str = "docs:logs-reload"
    description: str = "Verify the documented logging operation."
    timestamps: bool = False

    async def handle(self, app: IApplication, logger: ILogger) -> int:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        int
            Complete the operation and return its documented result.
        """
        app.config("logging.channels.stack.level", "WARNING")
        app.config("logging.default", "stack")
        logger.reloadConfiguration()
        logger.warning("event=logging-threshold-changed level=WARNING")
        self.writeLine(json.dumps({"active": logger.getActiveChannel()}))
        return 0
```

Save this administrative operation as the command shown above and run `uv run orionis docs:logs-reload`; do not expose an unauthenticated HTTP endpoint for it. It changes shared process state and returns to `stack`. The change is not sent to other workers and does not persist by itself after an application restart. A failed reload can leave handlers detached; configuration replacement is not transactional.

<a id="logger-close"></a>

## Close and release files

```text
close() -> None
async aclose() -> None
```

Removes and closes handlers, clears the cache, and resets the internal logger reference. Ordinary cleanup contains `OSError`, `RuntimeError` and `ValueError`; queued-handler delivery failures are collected and raised as `LoggingDeliveryError` after cleanup. It may be called repeatedly. `__del__()` also attempts to close a destroyed wrapper, but does not replace explicit cleanup when resources must be released at a particular time.

`close()` does not unregister the singleton or unpin `Log`. A later message or `getLogger()` reconstructs the default channel using the configuration retained by the wrapper. Consequently, do not call it after every request.

The existing HTTP/CLI lifecycle owns final cleanup after callbacks, even when one fails. Do not close the shared logger from a controller or add a redundant shutdown callback. This complete native test verifies that injection and the facade share the application's service:

```python title="tests/logging_docs/test_logging_binding.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger
from orionis.support.facades import Log
from orionis.test import TestCase


class TestLoggingBinding(TestCase):
    """Verify the documented logging behavior."""

    async def testSharedService(self, app: IApplication, logger: ILogger) -> None:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        self.assertIs(await app.make(ILogger), logger)
        self.assertIs(await Log.resolve(), logger)
        self.assertEqual(logger.name, "__orionis__")
```

Save that test and run `uv run orionis tests --start-dir tests/logging_docs/test_logging_binding.py --verbosity 1 --no-panel`. Keep producer shutdown and cleanup coordinated through the [existing application lifecycle](/en/application/lifecycle).

Use a logger owned by the test. The application manages the shared logger.

```python
from orionis.logging.contracts.logger import ILogger


async def finish_test(logger: ILogger):
    await logger.aclose()
```

```python
from orionis.logging.contracts.logger import ILogger


def finish_sync_test(logger: ILogger):
    logger.close()
```

<a id="logger-standard"></a>

## Access the standard logger and record tracebacks

```text
getLogger() -> logging.Logger
```

Initializes the service and returns the configured standard logger, not a copy. Use it for capabilities outside the five simple writing methods, such as recording the traceback of a caught exception:

```python title="app/services/logging_integer_parser.py"
"""Exercise logging through the existing application runtime."""

from orionis.logging.contracts.logger import ILogger


class IntegerParser:
    """Parse integers and retain diagnostic tracebacks on failure."""

    def __init__(self, logger: ILogger) -> None:
        """
        Store the injected application logger.

        Parameters
        ----------
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        self.logger = logger

    def parse(self, raw_value: str) -> int:
        """
        Parse an integer and report a failed conversion.

        Parameters
        ----------
        raw_value : str
            Value supplied for ``raw_value``.

        Returns
        -------
        int
            Complete the operation and return its documented result.

        Raises
        ------
        ValueError
            If the supplied text is not an integer.
        """
        try:
            return int(raw_value)
        except ValueError:
            self.logger.getLogger().exception("event=integer-parse-failed")
            raise
```

`logger.error("...")` alone does not attach the traceback; `.exception(...)` belongs to the object returned by `getLogger()`. Catching and recording an exception does not alter its propagation: this example raises it again. If the global handler also records it, there will be two records; choose which component is responsible for reporting it.

You can also use standard logger interpolation: `logger.getLogger().info("event=order-viewed order_id=%s", order_id)`. Its handlers are the same ones used by the facade. The logger is set to `DEBUG`, the handler applies the channel threshold, and `propagate` is `False`; records are not automatically forwarded to root logger handlers. Changing its levels or handlers affects other consumers in the process.

<a id="logger-constructor"></a>

## Construction, initialization, and errors

```text
Logger(app: IApplication) -> None
```

The constructor captures `app.config("logging")`. It does not create files yet. The first writing call or `getLogger()` initializes the logger using a double-checked lock, creates the required directory, and configures its handler and formatter. File selection and policies are explained in [rotation and lifecycle](/en/logging/rotation-and-lifecycle).

<a id="logger-errors"></a>

| Situation | Behavior |
| --- | --- |
| Configuration cannot be obtained when constructing `Logger` | The exception from `app.config(...)` propagates. |
| Initialization fails: inaccessible directory, locked file, or invalid data | Writing methods and `getLogger()` receive `RuntimeError` with the original cause. |
| The default name is absent from `channels` | Creates `storage/logs/default.log` with active name `fallback`. |
| The name exists but has no channel implementation | Initialization can finish without handlers; this does not trigger fallback. |
| A channel change or reload fails | Return and exception rules are explained with each method. |

Service initialization does not guarantee every subsequent writing operation succeeds. Handlers follow their own emission and I/O error rules; the service does not provide a retry queue or per-message delivery acknowledgment.

For an isolated integration test, supply the application and services owned by the fixture. In a controller, use the injected service.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.logging.logger import Logger


async def test_channels(app: IApplication):
    logger = Logger(app)
    try:
        return logger.getActiveChannels()
    finally:
        await logger.aclose()
```

<a id="logger-facade-api"></a>

## Facade API and infrastructure

`Log` exposes the twelve `ILogger` methods above and `name` after an instance is pinned. It also retains infrastructure methods inherited from `Facade`:

| Signature | Use and result |
| --- | --- |
| `Log.getFacadeAccessor() -> str` | Returns `"x-orionis-ILogger"`. Does not initialize the logger. |
| `await Log.resolve(*args: object, **kwargs: object) -> object` | Resolves the registered service. Requires a created application; does not itself pin the instance on the facade. Arguments are forwarded to the container. |
| `await Log.pin() -> None` | Resolves and retains the instance for direct calls; the native provider already does this. |
| `Log.unpin() -> None` | Removes the pinned reference. Does not close files or remove the service binding. |

**Without a pinned instance**, `Log.info(...)` and other service accesses return a deferred operation: they must be awaited to execute. In that state, `await Log.info("...")` is valid; after pinning, use the synchronous call. Do not switch between these states during normal requests. For code that must work independently of pinning, receive `ILogger` or use `logger = await Log.resolve()` followed by `logger.info(...)`.

Resolution before application creation raises `RuntimeError`; container construction and resolution errors can also propagate. General dispatch behavior is explained in [synchronous and asynchronous facades](/en/application/container/facades#facade-dispatch).

Use `await logger.aclose()` when closing from async code. The application automatically drains configured queued logging after shutdown callbacks, even if a callback fails. Do not register an extra callback solely for that default behavior. Custom standalone loggers still require an owner to close them. See [queued logging shutdown](/en/logging/rotation-and-lifecycle#logging-async-close).

Only change facade bindings in an isolated lifecycle test.

```python
from orionis.support.facades import Log


async def check_binding():
    await Log.pin()
    try:
        return Log.getFacadeAccessor()
    finally:
        Log.unpin()
```

## Run the complete examples

The four commands are discovered under the existing `app/console/commands` path. Run `uv run orionis docs:logs-resolve`, `uv run orionis docs:logs-levels`, `uv run orionis docs:logs-select` or `uv run orionis docs:logs-reload`. Keep custom command paths and registrations intact. Channel selection and reloading affect the current process.

For the parser service, construct it through the current container, for example `parser = await app.make(IntegerParser)` inside an invoked component, then call `parser.parse("42")`. Invalid input raises `ValueError` after recording its traceback; do not log secrets as raw input.

## Verify the application components

After saving the controllers and parser shown above, this complete test invokes them through the existing container. It checks application responses and conversion behavior without creating another application. It does not replace an end-to-end HTTP transport test.

```python title="tests/logging_docs/test_logging_controllers.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Verify the documented controllers and parser in the existing application."""

import json
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase
from app.http.controllers.report_status_controller import ReportStatusController
from app.http.controllers.import_status_controller import ImportStatusController
from app.http.controllers.order_audit_controller import OrderAuditController
from app.http.controllers.health_log_controller import HealthLogController
from app.http.controllers.logging_status_controller import LoggingStatusController
from app.services.logging_integer_parser import IntegerParser


class TestLoggingControllers(TestCase):
    """Exercise the documented components through the current container."""

    async def testControllerResults(self, app: IApplication) -> None:
        """
        Invoke the controllers and check their JSON bodies.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native test runner.

        Returns
        -------
        None
            Complete the response and logging assertions.
        """
        status = await app.build(ReportStatusController)
        response = await app.call(status, "index")
        self.assertEqual(json.loads(response.getBody()), {"status": "ready"})
        imports = await app.build(ImportStatusController)
        response = await app.call(imports, "__call__", import_id=42)
        self.assertEqual(json.loads(response.getBody())["import_id"], 42)
        orders = await app.build(OrderAuditController)
        response = await app.call(orders, "show", order_id=7)
        self.assertEqual(json.loads(response.getBody()), {"order_id": 7})
        health = await app.build(HealthLogController)
        response = await app.call(health, "__call__")
        self.assertEqual(json.loads(response.getBody()), {"ok": True})
        logging_status = await app.build(LoggingStatusController)
        response = await app.call(logging_status, "__call__")
        self.assertEqual(json.loads(response.getBody())["logger"], "__orionis__")

    async def testParserResults(self, app: IApplication) -> None:
        """
        Resolve the parser and check successful and failed conversion.

        Parameters
        ----------
        app : IApplication
            Existing application providing the injected logger.

        Returns
        -------
        None
            Complete conversion and exception assertions.
        """
        parser = await app.make(IntegerParser)
        self.assertEqual(parser.parse("42"), 42)
        with self.assertRaises(ValueError):
            parser.parse("invalid")
```

```shell
uv run orionis tests --start-dir tests/logging_docs/test_logging_controllers.py --verbosity 1 --no-panel
```
