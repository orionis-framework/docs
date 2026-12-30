---
title: "Connecting synchronous and asynchronous code"
description: "Loop centralizes loop creation, callable dispatch, and synchronous bridges. Start by deciding whether your code already runs inside an event loop: that determines which…"
editUrl: true
lastUpdated: false
---

Use `await` inside an Orionis command, controller or job: its runtime already supplies the event loop. `Loop` adds callable dispatch, task creation and loop ownership tools. For application features, await collaborators in your existing controller or service on that runtime's loop. The command below is an optional diagnostic of dispatch and task ownership through the **existing application's CLI**, which owns startup and shutdown.

## Requirements

- Python 3.14 or later and the project's existing Orionis environment.
- The application's usual `bootstrap/app.py` and command discovery under `app/console/commands`.
- No AIO provider, extra, configuration key or external service. Import `Loop` from `orionis.aio`.

For new loops, Orionis tries `uvloop` on non-Windows platforms, `asyncio.ProactorEventLoop` on Windows when available, then the asyncio default. The package declares `uvloop>=0.23.0` outside Windows. Factory choice is cached; it does not replace a loop already running.

## Quick start

Save this complete file as `app/console/commands/docs_async_dispatch_command.py`. Keep all current bootstrap and provider registrations. The command demonstrates a blocking callback, an async callback, a callback returning a coroutine and an owned task.

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Dispatch callbacks and own tasks on the CLI's running event loop."""

import asyncio
from collections.abc import Coroutine
from contextvars import ContextVar
from threading import get_ident
from time import sleep

from orionis.aio import Loop
from orionis.console.base import BaseCommand


operation_label: ContextVar[str] = ContextVar("docs_operation", default="missing")


def blocking_label(value: str) -> str:
    """Format a value in a worker with the copied operation context.

    Parameters
    ----------
    value : str
        Label to format.

    Returns
    -------
    str
        Operation prefix and uppercase label.
    """
    sleep(0.01)
    return f"{operation_label.get()}:{value.upper()}"


async def format_label(value: str) -> str:
    """Format a label on the caller's loop.

    Parameters
    ----------
    value : str
        Label to format.

    Returns
    -------
    str
        Uppercase label.
    """
    await asyncio.sleep(0)
    return value.upper()


def defer_formatting(value: str) -> Coroutine[None, None, str]:
    """Return a coroutine for the original loop to await.

    Parameters
    ----------
    value : str
        Label to format later.

    Returns
    -------
    collections.abc.Coroutine
        Formatting coroutine, still unstarted.
    """
    return format_label(value)


async def read_operation() -> str:
    """Read the context captured when this task was created.

    Returns
    -------
    str
        Current operation label.
    """
    await asyncio.sleep(0)
    return operation_label.get()


class DocsAsyncDispatchCommand(BaseCommand):
    """Use Loop without starting another application or event loop."""

    signature: str = "docs:async-dispatch"
    description: str = "Dispatch callbacks on the current runtime."
    timestamps: bool = False

    async def handle(self) -> int:
        """Await callbacks and retain the scheduled task until completion.

        Returns
        -------
        int
            Zero after current-loop and dispatch checks pass.
        """
        current = asyncio.get_running_loop()
        assert Loop.isLoopRunning()
        assert Loop.getEventLoop() is current
        with Loop.eventLoopContext() as borrowed:
            assert borrowed is current
        assert not current.is_closed()
        assert await Loop.execute(get_ident) != get_ident()
        token = operation_label.set("docs-42")
        task = Loop.createTask(read_operation(), name="docs-operation")
        try:
            operation_label.set("docs-43")
            self.writeLine(await Loop.execute(blocking_label, "book"))
            assert await Loop.execute(format_label, "lamp") == "LAMP"
            assert await Loop.execute(defer_formatting, "desk") == "DESK"
            assert await task == "docs-42"
            self.writeLine(f"{task.get_name()}: {task.result()}")
        finally:
            operation_label.reset(token)
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        return 0
```

From the project root:

```shell
uv run --no-sync orionis docs:async-dispatch
```

Expected output is `docs-43:BOOK` and `docs-operation: docs-42`, exit status `0`. The worker sees context copied when `execute()` runs; the task sees context captured when it was created. The current event loop remains open and belongs to the CLI.

## Choose the right entry point

| Situation | Operation |
| --- | --- |
| Known async function in a command/controller/job | `await operation(...)` |
| Blocking or dynamically chosen callable | `await Loop.execute(callback, ...)` |
| Concurrent coroutine on the current loop | `task = Loop.createTask(work())`, then await it |
| Inspect the current loop | `Loop.getEventLoop()` and `Loop.isLoopRunning()` |
| Host integration at a synchronous boundary without a running loop | `Loop.run(coro)` or `Loop.runSync(coro)` |

### Resource ownership

Retain tasks and collect their result, error or cancellation before their owning operation releases its scope and resources. `Loop.createTask()` integrates with an active Orionis failure runtime, which observes supervised task failures and participates in shutdown. Outside that context it uses `asyncio.create_task()`. Supervision does not make a task persistent or add retries. Use [queues](/en/queues) for durable jobs and [response background tasks](/en/queues/background-tasks/response-tasks) for work attached to an HTTP response.

## Core concepts

### Entry-point loop versus the current loop

In async application code, `Loop.getEventLoop()` returns the loop running in the calling thread. Outside async code it reuses that thread's open asyncio registration or creates and registers a loop. The caller owns a loop created by that lookup; it is not automatically closed. A closed registration is treated as absent. Lookup follows asyncio's registration, not a separate loop cache.

### Callable bridge

`execute()` takes the **callable**, not a coroutine object. A function recognized by `inspect.iscoroutinefunction` runs and is awaited on the caller's loop. Other callables run in that loop's default executor with a copy of the caller's `ContextVar` bindings. If the worker returns an awaitable, it is awaited on the original loop. Each branch resolves one level of awaitable.

An async callable object's `__call__` may go through the executor before its returned coroutine is awaited. Generator-based coroutine results are awaitable; ordinary generators are returned unchanged. Rebinding a `ContextVar` in a worker does not rebind it in the caller, although mutable values in the context can still be shared. Keep loop-bound clients, connections and futures on their owning loop; a pending future returned from a worker must belong to the loop awaiting it.

### Synchronous coroutine bridge

`runSync(coro)` delegates to `run(coro)` in the calling thread. Both require a native coroutine object and a thread without a running loop. They create a fresh owned loop even if an idle one is registered, wait for the result, then clean up. They do not move execution to another thread. Use ordinary `await` in application async code.

### Loop ownership and cleanup

`eventLoopContext()` borrows an open registered loop, including a running loop and one previously obtained with `getEventLoop()`. It leaves borrowed loops and tasks untouched. Nested contexts borrow their outer loop.

With no open registration, the context creates and owns a loop through `asyncio.Runner`. Owned cleanup cancels and drains pending tasks, finalizes async generators, shuts down the default executor and closes the loop, then restores a previous open registration or clears it. Leave an owned loop open and stopped at context exit; premature closure or a still-running loop raises `RuntimeError`.

Only in a fresh synchronous thread with no registered loop. Never close a loop borrowed from a host.

```python
from orionis.aio import Loop


def use_owned_loop():
    loop = Loop.getEventLoop()
    try:
        return loop.is_running()
    finally:
        loop.close()
```

## Common workflows

### Start a CLI or script

Run application features through native commands, as above. The Orionis CLI uses `Loop.run` internally to enter async command handling. A host integrating Orionis at a synchronous process boundary can use that API when no loop runs in its thread; the host must also honor application startup and shutdown. See [application lifecycle](/en/application/lifecycle).

### Call blocking code from async code

Await `Loop.execute(blocking_label, "book")` inside the command's existing loop. The function runs in the default executor while other coroutines can progress. Pass arguments explicitly; `execute()` performs no container injection. It creates no private worker pool or admission limit. For a bounded worker budget, see [concurrency helpers](/en/utilities/helpers/concurrency).

### Schedule concurrent work

`createTask()` is synchronous and schedules immediately. Do not await its creation. Save the returned `asyncio.Task`, then await it for its result. Coroutines must yield to allow concurrent progress. A child task normally inherits the current context and scope reference; complete it before that scope closes.

### Adapt an async operation to a synchronous contract

Reserve `runSync()` for a synchronous host adapter whose thread has no running loop. If that thread already runs a loop, the call raises `RuntimeError` instead of blocking or spawning a helper thread. The rejected coroutine is still yours to await or close. Moving a synchronous wrapper around async code into an executor does not make loop-bound resources safe on a new loop.

## Examples

### Dispatch sync and async callables through one interface

The quick-start command executes `blocking_label`, `format_label` and `defer_formatting` through the same public method. It checks that synchronous dispatch uses another thread, that returned coroutines finish on the caller's loop and that borrowing the current loop does not close it.

### Create and identify a task

For a cancellation example, save `app/console/commands/docs_async_cancel_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Cancel and drain a task owned by one command."""

import asyncio

from orionis.aio import Loop
from orionis.console.base import BaseCommand


async def wait_for_release(started: asyncio.Event, cleaned: asyncio.Event) -> None:
    """Wait for cancellation and publish cleanup completion.

    Parameters
    ----------
    started : asyncio.Event
        Signal that the coroutine has started.
    cleaned : asyncio.Event
        Signal that its finally block has run.

    Returns
    -------
    None
        Publish cleanup completion when the owned operation ends.
    """
    try:
        started.set()
        await asyncio.Event().wait()
    finally:
        cleaned.set()


class DocsAsyncCancelCommand(BaseCommand):
    """Keep task cancellation within the operation that owns it."""

    signature: str = "docs:async-cancel"
    description: str = "Cancel and await an owned task."
    timestamps: bool = False

    async def handle(self) -> int:
        """Wait for startup, cancel the task and await its cleanup.

        Returns
        -------
        int
            Zero after cleanup completes.
        """
        started = asyncio.Event()
        cleaned = asyncio.Event()
        task = Loop.createTask(
            wait_for_release(started, cleaned), name="docs-cancellation",
        )
        try:
            await started.wait()
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        assert task.cancelled()
        assert cleaned.is_set()
        self.writeLine("cancelled and cleaned")
        return 0
```

```shell
uv run --no-sync orionis docs:async-cancel
```

Expected output: `cancelled and cleaned`, exit status `0`. Cancellation requests termination; awaiting the task lets its `finally` block run before the command finishes. Handle `CancelledError` only at the boundary that deliberately cancels and drains the task. Let cancellation propagate from ordinary operations.

### Bridge an async operation into synchronous code

The synchronous bridges are host integration tools. In an async command, await the operation directly so its clients, tasks and resources remain on the CLI's loop. Running application features does not require another application instance, manual application startup or a second event loop.

### Handle invalid entry-point usage

`run` validates its input before checking loop state. Passing a function, task, future, generator-based coroutine or plain value raises `TypeError("A coroutine object is required")`. Passing a native coroutine while a loop already runs raises `RuntimeError` and leaves the coroutine unconsumed. Its creator must await or close it. The same ownership rule applies if scheduling a created coroutine is rejected.

## Configuration

There are no AIO environment variables or application settings, separate installation extra or public loop-factory override. Importing `orionis.aio` starts no application, loop or executor. Worker capacity and shutdown belong to the actual loop's default executor. Factory detection is cached for the process; asyncio loop registration is per thread.

## Integration with Orionis

CLI entry points manage their loop and application lifecycle. `Loop.execute` also supports synchronous work in mail rendering and transports. `Loop.createTask` uses the active [failure runtime](/en/exceptions/contexts-and-transports) when one exists in the current operation; otherwise it schedules directly with asyncio. Keep application lifecycle management with the runtime invoking your handler.

## Errors and edge cases

- A non-callable passed to awaited `execute()` raises `TypeError("The provided object is not callable")`. Argument errors and operation exceptions propagate unchanged.
- Cancellation of an async callable follows its ordinary await chain. Cancellation while waiting for an executor worker can skip queued work if the startup check sees it first. A synchronous callable already running can finish and perform side effects after the caller receives `CancelledError`.
- When the executor wait is abandoned, `Loop` observes the late outcome. It closes abandoned coroutine results and other awaitables with a synchronous `close()`. It requests cancellation of abandoned futures/tasks on their owning open loop when possible. A failure winning that cancellation race is still observed.
- Late worker or cleanup errors go to the active failure runtime, or the originating loop's exception handler without a runtime. Keep the loop alive until worker completion and cleanup your operation depends on have finished. Cancellation is not a rollback of worker side effects.
- Coroutine exceptions, including cancellation, and `KeyboardInterrupt` propagate through `run()` and `runSync()`.

## Performance and concurrency

Factory detection uses a lock on first use and a cached fast path afterward. Loop registration follows the calling thread. `execute()` shares the loop's default executor, so it provides no workload-specific capacity guarantee. `runSync()` has no shared pool that serializes independent threads. Loop-affine resources still belong to their original loop.

## Public API

### `Loop`

Import with `from orionis.aio import Loop`; call methods on the class. These seven methods are the public API.

#### `getEventLoop()`

`Loop.getEventLoop() -> asyncio.AbstractEventLoop` returns the running loop, then an open registered loop, or creates and registers one. The caller owns cleanup of a newly created loop.

```python
from orionis.aio import Loop


async def inspect_loop():
    loop = Loop.getEventLoop()
    return loop.is_running()
```

#### `run(coro)`

`Loop.run(coro: Coroutine[Any, Any, T]) -> T` runs a native coroutine on a fresh owned loop in the calling thread. It rejects an already running loop. Runner cleanup restores an earlier open registration. This is for synchronous host entry points.

```python
from orionis.aio import Loop


async def total():
    return sum([5, 8])


if __name__ == "__main__":
    print(Loop.run(total()))
```

#### `execute(func, /, *args, **kwargs)`

`await Loop.execute(func, /, *args, **kwargs)` dispatches the positional-only callable and forwards arguments. Coroutine functions are awaited directly; other callables use the default executor and an awaitable result is then awaited on the caller's loop. Each route unwraps one level.

```python
from orionis.aio import Loop


async def read_report(path):
    return await Loop.execute(path.read_text, encoding="utf-8")
```

#### `eventLoopContext()`

`with Loop.eventLoopContext() as loop:` borrows an open loop or creates a Runner-owned one. Only the owned case performs task draining, executor shutdown and loop closure. The quick-start command exercises the borrowed case.

```python
from orionis.aio import Loop


with Loop.eventLoopContext() as loop:
    print(loop.is_running(), loop.is_closed())
```

#### `isLoopRunning()`

`Loop.isLoopRunning() -> bool` reports whether a loop runs in the calling thread. A registered idle loop or a loop running in another thread does not count.

```python
from orionis.aio import Loop


def host_can_start_loop():
    return not Loop.isLoopRunning()
```

#### `createTask(coro, *, name=None)`

`Loop.createTask(coro, *, name=None) -> asyncio.Task[T]` schedules a coroutine on the current running loop and returns immediately. `name` is optional and keyword-only. Keep and await the task. Without a running loop, scheduling raises `RuntimeError`.

```python
import asyncio
from orionis.aio import Loop


async def read_status():
    task = Loop.createTask(asyncio.sleep(0, result="ready"), name="status")
    return await task
```

#### `runSync(coro)`

`Loop.runSync(coro: Coroutine[Any, Any, T]) -> T` delegates to `run()` with the same validation, calling thread, cleanup and errors. Async callers use `await` directly.

```python
import asyncio
from orionis.aio import Loop


def check_from_sync_host():
    if Loop.isLoopRunning():
        raise RuntimeError("Use await inside an active loop")
    return Loop.runSync(asyncio.sleep(0, result="ready"))
```

## Implementation reference for extensions

The package's `__init__.py` lazily exports `Loop`; `loop.py` implements factory choice, dispatch and ownership. Worker-result disposal uses the concurrency helpers. Source tests cover current-thread lookup, borrowing, Runner cleanup, context propagation, concurrent callers and cancellation races. Platform defaults above describe the implementation; validate a host integration on its deployment platform.
