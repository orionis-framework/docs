---
title: "Running actions after responding"
description: "Run ordered in-process response callbacks and native command checks inside an existing Orionis application."
editUrl: true
lastUpdated: false
---

Use `orionis.background` for short side effects whose loss is acceptable. Each callback runs in the current application process. A response task has no broker, persisted job record, automatic retry or independent worker. Choose a [persistent queue](/en/queues) for work that must survive a restart or be retried.

## Requirements

- Python 3.14 or later and the existing application's installed Orionis environment. Use the [shared application prerequisites](/en/queues#queues-demo) for the CLI and bootstrap checks; background tasks require no SQL setup or queue worker.
- The existing bootstrap must load the API route file used below and discover `app/console/commands` for the command example. If your project overrides those paths, use its registered paths.
- Keep the application's environment, providers and logging configuration. The CLI and HTTP server own startup and shutdown; callbacks require no additional bootstrap.
- The HTTP marker example uses only newly created local temporary directories. No external service, notification or user data is involved.

## Quick start

The [first response example](/en/queues/background-tasks#return-a-response-with-a-short-follow-up-action) is a complete controller and route. The next example adds two observable callbacks. Save **all** of this module as `app/http/controllers/background_receipt_demo_controller.py`:

```python
"""Observe ordered callbacks with an owned local marker."""

import asyncio
from pathlib import Path
from tempfile import mkdtemp

from orionis.background import BackgroundTasks
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class BackgroundReceiptDemoRecorder:
    """Write the marker owned by one demonstration request."""

    def record(self, *, marker: Path) -> None:
        """Write the first marker from the executor worker.

        Parameters
        ----------
        marker : pathlib.Path
            New marker reserved by the current demonstration request.

        Returns
        -------
        None
            Create the first ordered marker.
        """
        marker.write_text("recorded\n", encoding="utf-8")

    async def finish(self, *, marker: Path) -> None:
        """Finish the marker after a cooperative demonstration delay.

        Parameters
        ----------
        marker : pathlib.Path
            Marker written by the preceding callback.

        Returns
        -------
        None
            Replace the marker with the completed ordered result.
        """
        await asyncio.sleep(0.2)
        await asyncio.to_thread(
            marker.write_text, "recorded\nfinished\n", encoding="utf-8",
        )


class BackgroundReceiptDemoController(BaseController):
    """Return an accepted response with two ordered local callbacks."""

    def __init__(self, recorder: BackgroundReceiptDemoRecorder) -> None:
        """Retain the service resolved by controller injection.

        Parameters
        ----------
        recorder : BackgroundReceiptDemoRecorder
            Stateless service constructed by the application container.

        Returns
        -------
        None
            Keep the bound service for the response callbacks.
        """
        self._recorder = recorder

    async def store(self) -> JSONResponse:
        """Reserve a unique marker and attach the ordered callbacks.

        Returns
        -------
        JSONResponse
            Report the marker path and its absence before execution.
        """
        directory = Path(mkdtemp(prefix="orionis-background-webdocs-"))
        marker = directory / "receipt.txt"
        tasks = BackgroundTasks()
        tasks.addTask(self._recorder.record, marker=marker)
        tasks.addTask(self._recorder.finish, marker=marker)
        return JSONResponse(
            {"accepted": True, "marker": str(marker), "exists_before": marker.exists()},
            status_code=202,
        ).withBackground(tasks)
```

Append the registration to your already configured API route file, normally `routes/api.py`:

```python
from app.http.controllers.background_receipt_demo_controller import BackgroundReceiptDemoController
from orionis.support.facades import Route


Route.post("/api/docs/background-receipt", [BackgroundReceiptDemoController, "store"])
```

From the application root:

Use the application server already running and the route file it loads. If your deployment caches route metadata, follow its normal refresh procedure after adding this action. The optional requests below illustrate a localhost origin; use the origin and authentication of your current application.

Run this check in a second PowerShell terminal:

```powershell
$receipt = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/docs/background-receipt
$receipt
Start-Sleep -Milliseconds 500
Get-Content -LiteralPath $receipt.marker
```

The response uses status `202` and reports `accepted=True`, a new temporary marker path and `exists_before=False`. After completion, the file contains `recorded` and `finished` on separate lines. Its absence in the controller proves that constructing the collection did not execute it. The 0.2-second delay only makes the deferred work visible; client scheduling can still mean the marker is finished by the time you inspect it.

Each call owns a new temporary directory. Once its marker contains both lines, remove only that invocation's marker and now-empty directory:

```powershell
Remove-Item -LiteralPath $receipt.marker
Remove-Item -LiteralPath (Split-Path -Parent $receipt.marker)
```

To compare RSGI optionally, use a development instance whose interface you control and repeat only this request and its owned-marker cleanup. Keep the running application's normal service management. The diagnostic action returns an absolute local path and belongs only in that local exercise.

## Prepare dependencies before deferring work

Orionis injects `BackgroundReceiptDemoRecorder` into the controller constructor. The callbacks receive only the `marker` explicitly supplied to `addTask()`. `BackgroundTask` does not resolve callback annotations, construct a service or invoke a container method. Pass an already bound method or a fully prepared callable.

The recorder is stateless. The synchronous `record()` runs in a worker thread, while async `finish()` runs on the active loop and delegates its file write with `asyncio.to_thread()`. A service that owns a loop-bound database connection must not be used from a synchronous executor callback. Open callback-owned resources inside the callback, use them on the correct thread and close them before it finishes.

## Design a reliable side effect

Pass stable identifiers and immutable data instead of a mutable request, session or temporary upload. Constructor arguments are retained by reference, not serialized or deep-copied. A later mutation can change what the callback sees. Commit dependent transactions and finish session changes before returning; there is no automatic after-commit hook, and response middleware may already have saved session state.

If a callback fails after the response starts, the client may already have status `202`. Reporting the exception does not retract that status. Apply your recovery policy inside the callable or use a persistent queue. Keep repeated operations idempotent: manual re-execution repeats the side effect, and a logging error can occur after the effect succeeded.

To extend response tasks, subclass `BackgroundTask` and override `async __call__()`. The HTTP response checks that concrete base class; implementing only `IBackgroundTask` is insufficient.

## Core concepts

### Deferred response work

A response has one `background` slot. It accepts a `BackgroundTask`, its subclasses such as `BackgroundTasks`, or `None`. `response.withBackground(task)` replaces that slot and returns the same response; `withBackground(None)` clears it. Creating or attaching a task performs no callback work. Let the adapter invoke `runBackground()` in an HTTP route; calling it yourself would execute before the send and could repeat the work later.

### Callable classification

The constructor classifies the callable once. Coroutine functions, objects with async `__call__`, and `functools.partial` wrappers of these execute on the current event loop and are awaited. Other callables execute with `run_in_executor(None, ...)` in the loop's default executor, forwarding positional and keyword arguments. If a synchronous callable returns an awaitable, Orionis awaits that result back on the loop. The final result is discarded; both `await task()` and `await task.run()` return `None`.

Executor work receives a copy of the caller's `contextvars` bindings. Setting a binding in the worker does not set it in the caller. This is a shallow context copy: mutable values can still refer to shared objects. It does not make services thread-safe or transfer ownership of loop-bound resources.

### Ordered collections

`BackgroundTasks(source)` copies the source sequence into its public mutable `tasks` list. This is a snapshot of the sequence at construction, retaining the same task objects. Execution iterates the current list; it does **not** take a fresh snapshot for each run. Complete the collection before returning or running it, and avoid concurrent mutation.

`addTask()` appends a wrapped callable. Each run awaits items sequentially in insertion order, stopping at the first error or cancellation. It creates no task group and provides no parallel execution. An empty collection is a no-op. Execution retains the items, so a second invocation starts from the first item again. Collections can be nested directly in the constructor sequence or as the callable passed to `addTask()`.

## Common workflows

### Run one action after a response

Use the complete [controller and route](/en/queues/background-tasks) with `background=BackgroundTask(...)`. Return the response through the existing route so that the adapter owns the send and callback lifecycle.

### Group related actions

Use the complete marker controller above. `record()` finishes before `finish()` starts. If separate actions must be attempted despite one failing, handle those failures deliberately inside the callbacks or dispatch independent persistent jobs.

### Run a task manually

Use an async native command in the existing application's lifecycle. No extra event loop or application instance is needed. The following command verifies synchronous and async callbacks, an awaitable returned by a sync function, the constructor snapshot, repeated execution, copied context and stopping after failure.

## Examples

### Build an ordered collection

The HTTP marker example is the complete ordered-collection workflow. The command below checks the same ordering without HTTP. Save this complete file as `app/console/commands/background_docs_demo_command.py`:

```python
# ruff: noqa: PLR2004, S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Check background execution through the application's native CLI."""

import threading
from collections.abc import Awaitable
from contextvars import ContextVar

from orionis.background import BackgroundTask, BackgroundTasks
from orionis.console.base import BaseCommand

BACKGROUND_DEMO_CONTEXT: ContextVar[str] = ContextVar(
    "background_docs_demo", default="unset",
)


def record_background_event(events: list[str], *, event: str) -> None:
    """Append a synchronous event using an explicit keyword argument.

    Parameters
    ----------
    events : list[str]
        Ordered events owned by the current command invocation.
    event : str
        Label to append from the executor worker.

    Returns
    -------
    None
        Append one event.
    """
    events.append(event)


async def record_background_async(events: list[str], *, event: str) -> None:
    """Append an asynchronous event on the active loop.

    Parameters
    ----------
    events : list[str]
        Ordered events owned by the current command invocation.
    event : str
        Label to append on the event loop.

    Returns
    -------
    None
        Append one event.
    """
    events.append(event)


def make_background_awaitable(events: list[str]) -> Awaitable[None]:
    """Return a coroutine from a synchronous executor callback.

    Parameters
    ----------
    events : list[str]
        Ordered events owned by the current command invocation.

    Returns
    -------
    collections.abc.Awaitable[None]
        Coroutine for Orionis to await back on the active loop.
    """
    return record_background_async(events, event="awaitable")


def inspect_background_context(observed: dict[str, object]) -> None:
    """Inspect copied bindings and change only the worker's binding.

    Parameters
    ----------
    observed : dict[str, object]
        Result container inspected after the worker completes.

    Returns
    -------
    None
        Record the worker thread and inherited context value.
    """
    observed["context"] = BACKGROUND_DEMO_CONTEXT.get()
    observed["thread"] = threading.get_ident()
    BACKGROUND_DEMO_CONTEXT.set("worker-only")


def fail_background_demo() -> None:
    """
    Raise the deliberate demonstration error.

    Returns
    -------
    None
        Raise the controlled error before returning a value.

    Raises
    ------
    RuntimeError
        Signal the expected failure used to check collection ordering.
    """
    message = "expected background demo failure"
    raise RuntimeError(message)


class BackgroundDocsDemoCommand(BaseCommand):
    """Exercise callbacks inside the current application's console lifecycle."""

    signature: str = "docs:background-demo"
    description: str = "Check ordered callbacks, context and failure propagation."
    timestamps: bool = False

    async def handle(self) -> int:
        """Verify the callbacks without starting another application or loop.

        Returns
        -------
        int
            Zero after the assertions and the expected handled failure.
        """
        events: list[str] = []
        source = [BackgroundTask(record_background_event, events, event="sync")]
        tasks = BackgroundTasks(source)
        source.clear()
        tasks.addTask(record_background_async, events, event="async")
        tasks.addTask(make_background_awaitable, events)
        assert events == []
        assert len(tasks.tasks) == 3
        assert await tasks.run() is None
        assert events == ["sync", "async", "awaitable"]
        self.writeLine(f"events={events}")
        await tasks()
        assert events == ["sync", "async", "awaitable"] * 2
        self.writeLine("source_snapshot=True; repeat=True")

        observed: dict[str, object] = {}
        token = BACKGROUND_DEMO_CONTEXT.set("demo")
        try:
            await BackgroundTask(inspect_background_context, observed).run()
            assert observed["context"] == "demo"
            assert observed["thread"] != threading.get_ident()
            assert BACKGROUND_DEMO_CONTEXT.get() == "demo"
            self.writeLine("context=demo; caller_context=demo; worker_thread=True")
        finally:
            BACKGROUND_DEMO_CONTEXT.reset(token)

        failures = BackgroundTasks()
        failures.addTask(fail_background_demo)
        failures.addTask(record_background_event, events, event="skipped")
        try:
            await failures.run()
        except RuntimeError as error:
            assert str(error) == "expected background demo failure"  # noqa: PT017
            assert "skipped" not in events
            self.writeLine(f"failure={error}; skipped=True")
        else:
            message = "The deliberate failure did not propagate"
            raise AssertionError(message)
        return 0
```

### Execute manually in an async Orionis context

Run the command from the **existing application root**, after saving the module:

```shell
uv run --no-sync orionis optimize:clear
uv run --no-sync orionis docs:background-demo --help
uv run --no-sync orionis docs:background-demo
```

Expected command output, in addition to the application's normal logs:

```text
events=['sync', 'async', 'awaitable']
source_snapshot=True; repeat=True
context=demo; caller_context=demo; worker_thread=True
failure=expected background demo failure; skipped=True
```

The command returns exit code `0` after catching the deliberate `RuntimeError`. Its failure report in the configured application logs is expected. The CLI supplies the running loop, application scope and logger and then performs its normal shutdown.

### Preserve keyword arguments for synchronous work

The complete command passes `event="sync"` to `record_background_event`. Orionis uses a bound callable for executor dispatch, so the keyword reaches the worker. Pass the function itself, not the result of calling it. `make_background_awaitable()` illustrates the supported synchronous factory whose returned coroutine is awaited on the loop.

### Handle a failure at the execution boundary

The command's `failures` collection catches the original `RuntimeError` around `await failures.run()`. The later `"skipped"` item never runs. Ordinary errors are reported through an isolated `background` operation in the central [exception system](/en/exceptions) when available, then re-raised. Without that runtime, `Log.error()` is the fallback. A failed fallback logger preserves the callback's original exception.

Successful work attempts `Log.info()`. If that success log fails, its exception propagates after the work already ran. Keep the normal logger available during manual runs and do not interpret every propagated error as proof that the side effect did not happen.

```python
from orionis.support.facades import Log
from orionis.background import BackgroundTask


async def check_delivery(task: BackgroundTask):
    try:
        await task.run()
    except Exception:
        Log.error("Receipt callback failed")
        raise
    Log.info("Receipt callback finished")
```

## Configuration

This module consumes no configuration keys or environment variables and defines no provider or container binding. It uses the application's normal logging and failure policies. Executor sizing and shutdown belong to the active event loop. The existing application CLI and server own those resources.

## Integration with Orionis

The adapter awaits `runBackground()` at the end of an eligible successful response path. “Successful” here describes adapter progress; it is not an acknowledgement of receipt by the client.

| Response path | Background boundary |
| --- | --- |
| ASGI buffered or empty body | After successful final body framing. |
| ASGI ordinary stream or file | After iteration, successful iterator cleanup and final body framing. |
| RSGI buffered, empty body, file or file range | After handing the response to the native protocol operation. File handoff does not wait for client receipt. |
| RSGI ordinary stream | After iteration and successful iterator cleanup. |
| SSE on either adapter | After successful stream completion and producer cleanup. An earlier observed disconnect skips the callback; send, producer or cleanup failure can also prevent it. |
| `HEAD` on either adapter | After empty-body framing and stream cleanup. An unstarted SSE source is closed and the callback can still run on the successful path. |

For an admitted route, the kernel keeps its request scope and request-capacity slot until the adapter finishes awaiting background work. Request cleanup follows that wait. A long callback can therefore exhaust per-worker request capacity even when the body has already been accepted by the transport. See [HTTP](/en/http) for admission and streaming policies. None of these boundaries promises callback execution after a disconnect or process termination.

Test this boundary in isolation. HTTP adapters normally run it automatically.

```python
from orionis.background import BackgroundTask
from orionis.http import JSONResponse


async def test_adapter():
    events = []
    response = JSONResponse({"ok": True})
    response.withBackground(BackgroundTask(events.append, "sent"))
    await response.runBackground()
    assert events == ["sent"]
```

## Errors and edge cases

- Callability and callback argument errors are generally deferred until execution. An invalid callable can construct successfully and then raise `TypeError` when awaited.
- The first error or cancellation stops a collection. No automatic retry, persistence or rollback is provided.
- `asyncio.CancelledError` propagates as control flow. Async callbacks and awaitable results follow normal cancellation while being awaited.
- Cancellation while awaiting synchronous executor work waits for the submitted worker to finish, including work still queued, before propagating. It does not forcibly stop the thread. An awaitable returned after cancellation is released where possible rather than executed: native coroutines are closed, futures receive cancellation on their owning loop when possible, and custom awaitables need synchronous `close` for this cleanup.
- With an active failure runtime, late worker errors can be observed as `cancelled_work` and result cleanup errors as `cancelled_cleanup`. This cleanup does not provide durable execution or recovery.
- Send failures, stream failures, failed cleanup and observed SSE disconnects can prevent the task from starting. Do not use the task as proof of HTTP delivery.

## Performance and concurrency

Sync callbacks use executor threads, which avoids occupying the event loop thread during their execution. Executor capacity remains finite. Async callbacks must yield normally; CPU work or blocking I/O inside an async function still blocks the loop. Use the correct thread for application services.

The collection is sequential. Callbacks retain references and extend request lifetime, so keep their work short. Use a persistent queue and independent workers for work requiring durable processing or its own capacity budget.

## Public API

### `BackgroundTask`

```text
BackgroundTask(func: Callable, *args: object, **kwargs: object)
await task() -> None
await task.run() -> None
```

Import from `orionis.background`. Store a callable and explicit arguments without executing them. Each invocation performs the work again. `run()` dispatches to `self()`. A callable keyword named `func` conflicts with the constructor parameter; bind such a callback argument with `functools.partial` first.

```python
from orionis.background import BackgroundTask


async def test_task():
    events = []
    task = BackgroundTask(events.append, "saved")
    await task.run()
    assert events == ["saved"]
```

### `BackgroundTasks`

```text
BackgroundTasks(tasks: Sequence[BackgroundTask] | None = None)
tasks: list[BackgroundTask]
```

The constructor copies the supplied sequence; `None` and an empty sequence create an empty collection. It inherits `run()` and overrides `__call__()` for ordered execution.

```python
from orionis.background import BackgroundTask, BackgroundTasks


async def test_order():
    events = []
    tasks = BackgroundTasks([BackgroundTask(events.append, "first")])
    tasks.addTask(events.append, "second")
    await tasks()
    assert events == ["first", "second"]
```

#### `addTask(func, *args, **kwargs)`

Wrap the callable in `BackgroundTask`, append it and return `None`.

```python
from orionis.background import BackgroundTask, BackgroundTasks


async def collect_events():
    events = []
    tasks = BackgroundTasks()
    tasks.addTask(events.append, "sent")
    await tasks.run()
    return events
```

#### `run()` and `__call__()`

Await the current items sequentially and return `None`. The first exception or cancellation propagates, leaving subsequent items unexecuted and the collection intact.

```python
from orionis.background import BackgroundTask, BackgroundTasks


async def run_callbacks():
    events = []
    first = BackgroundTask(events.append, "created")
    await first.run()
    second = BackgroundTasks([BackgroundTask(events.append, "sent")])
    await second()
    return events
```

### `IBackgroundTask`

Import from `orionis.background.contracts.task`. The contract requires `async run() -> None`. For a response or collection extension, subclass `BackgroundTask` and override `async __call__()` because those consumers invoke the object directly.

## Implementation reference for extensions

| Path | Responsibility |
| --- | --- |
| `orionis/background/task.py` | Callable classification, executor dispatch, context copying, cancellation cleanup and reporting. |
| `orionis/background/tasks.py` | Ordered public list, constructor copy and `addTask()`. |
| `orionis/background/contracts/task.py` | `IBackgroundTask` contract. |
| `orionis/http/responses.py` | Attachment validation, replacement and `runBackground()`. |
| `orionis/http/adapters/response/asgi.py` and `rsgi.py` | Transport-specific callback boundary. |
| `orionis/http/kernel.py` | Request scope, cleanup and admission lifetime. |

`is_async_callable(func: object) -> bool` in `orionis.background.task` detects coroutine functions, partials and objects with async `__call__`. A synchronous function returning an awaitable is classified as synchronous.

[Index](/en/queues/background-tasks) · [http](/en/http) · [queues](/en/queues) · [logging](/en/logging)
