---
title: "Exceptions by context and transport"
description: "Distinguish HTTP and CLI handling from WebSocket, Realtime and MCP protocol errors, and from task and job failure policies."
editUrl: true
lastUpdated: false
---

## Runtime boundaries

Orionis observes failures after the corresponding runtime starts successfully and throughout its shutdown. `create()` and provider registration are not that boundary. Failure-handler preparation occurs before activation, outside request and operation scopes.

| Runtime | Activation |
| --- | --- |
| ASGI with lifespan | Startup callbacks and kernel initialization finish, then `lifespan.startup.complete` is successfully sent. |
| HTTP without lifespan | Lazy kernel initialization, endpoint metadata, and handler preparation finish before the first request dispatch. This path does not run omitted lifespan hooks. |
| RSGI | `__rsgi_init__` completes startup before serving requests. |
| CLI | Kernel initialization and startup callbacks finish before executing the command. Concurrent commands keep separate ownership tokens. |
| Headless and direct workers | `await app.boot()` completes; the owner opens an explicit `operation(...)` around supervised work and eventually calls `await app.aclose()`. |

Construction, configuration, and bootstrap failures before activation remain outside automatic observation. Arbitrary external tasks, threads, processes, and code that consumes errors without notifying an owner are not automatically covered.

Keep a single registration and creation step in the existing bootstrap. Only a standalone host manages its own startup and shutdown.

```python
from app.exceptions.handler import ExceptionHandler


def configure_handler(app):
    app.withExceptionHandler(ExceptionHandler)
    return app.create()


async def inspect_in_host(app):
    await app.boot()
    try:
        handler = await app.getExceptionHandler()
        return type(handler).__name__
    finally:
        await app.aclose()
```

## One observation, owner-controlled outcomes

The execution owner supplies the original exception to `capture` or declares a failed value through `capture_result`. The coordinator invokes `handleFailure(exception, context)` or `handleResult(value, context)` once for the incident. A returned `FailureHandling` selects deferred effects: the coordinator completes logging, and an HTTP or CLI owner may request presentation from that same plan through `Catch.exception()`.

| Integration | Observation and retained outcome |
| --- | --- |
| HTTP ASGI/RSGI | Request execution, validation, rejected results, streams, send failures, and background cleanup notify at their ownership boundaries. Native statuses and responses remain owned by HTTP. A late failure after sending starts cannot initiate a second HTTP response. |
| WebSocket | Adapters observe operational accept, receive, send, and close failures; disconnects and protocol close decisions retain their meanings. |
| CLI | Exceptions and declared nonzero outcomes are distinct. Observation does not change the command's exit status. The command's original exception survives a secondary shutdown failure. |
| MCP HTTP/STDIO | Dispatch, tools, streams, delivery, and cleanup preserve JSON-RPC envelopes and protocol-owned responses. `isError` is a failed result without an invented traceback. Emergency diagnostics use stderr, never protocol stdout. |
| Realtime | Invocation, listeners, broadcasts, delivery, and cleanup keep their protocol completion or close behavior. Failed delivery is observed without inventing a successful completion. |
| Queues | Each attempt owns its failure, retry, acknowledgment, and failed-job decision. Independent attempts are separate incidents even when an exception object is reused. |
| Scheduler and background work | Scheduled callbacks, managed tasks, futures, and their drains notify before consuming operational errors. Cancellation remains a control signal. |
| Internal services | Recoveries in cache, session, mail, storage, authorization, and views observe operational failures before returning their existing fallback. Normal absence is not automatically an exception. |
| Shutdown | Observation remains active through callbacks, supervised work, and resource closure. All independent shutdown callbacks are attempted after ordinary failures. Closing logging resources disables ordinary logging while retaining bounded emergency diagnostics. |

These integrations do not require one catch in every method. Errors that propagate intact are observed by the owning boundary. A recovery or failed result that consumes the error must notify before discarding it. An incident already observed must be transferred explicitly when a task or callback hands it to another owner.

In a policy test, pass the plan selected by the handler. The runtime runs these steps in production.

```python
from orionis.failure.entities import FailureContext


async def test_handler(app):
    handler = await app.getExceptionHandler()
    error = ValueError("Invalid report")
    context = FailureContext(flow="http", expected=True)
    plan = await handler.handleFailure(error, context)
    result = await handler.handleResult(1, FailureContext(flow="cli", expected=True))
    return plan, result


async def test_presentation(plan, request):
    await plan.complete()
    response = await plan.present(flow="http", request=request)
    return plan.reported, response
```

## Explicit headless observation

A custom headless host explicitly owns the startup and shutdown described above. Within your application, preserve the existing owner: this worker command runs through the initialized CLI. It creates no new application, loop or runtime.

Save the module in the current commands directory, normally `app/console/commands`:

```python title="app/console/commands/failure_callback_command.py"
"""Own a report scheduled from a synchronous application callback."""

import asyncio
import json
from orionis.console.base import BaseCommand
from orionis.failure.runtime import capture_nowait, operation
from orionis.foundation.contracts.application import IApplication


class FailureCallbackCommand(BaseCommand):
    """Await callback reporting before leaving the owning operation."""

    signature: str = "docs:failure-callback"
    description: str = "Schedule and await a handled callback failure."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """
        Complete a callback report on the command's existing event loop.

        Parameters
        ----------
        app : IApplication
            Existing application whose CLI runtime owns the report.

        Returns
        -------
        int
            Return zero for a delivered receipt, otherwise one.
        """
        with operation(app, flow="worker", operation="callback", isolated=True):
            pending = capture_nowait(ValueError("Invalid sample"), expected=True)
            if not isinstance(pending, asyncio.Future):
                self.error("No report was scheduled on the current event loop.")
                return 1
            receipt = await pending
        delivered = receipt is not None and receipt.delivered
        self.writeLine(json.dumps({"delivered": delivered}))
        return int(not delivered)
```

```shell
uv run orionis docs:failure-callback
```

It should show `delivered: true` and exit `0`. `capture_nowait()` lets a synchronous callback schedule observation; its owner awaits the future before leaving the operation. On the runtime loop it returns an asyncio task/future; another thread receives a `concurrent.futures.Future`, which an async consumer can await with `asyncio.wrap_future()`. It can also return `None` for an inactive runtime, excluded signal or unavailable scheduling.

Do not abandon the future without an owner or close its resources early. `operation` supplies context and deduplication, not automatic capture. Keep complete stream consumption within the operation. Managed `Loop.createTask` work is supervised; other tasks need explicit ownership.

## Context, cancellation, and cleanup

`FailureContext` records flow, phase, operation, correlation/event identifiers, expected status, reporting permission, and bounded scalar metadata. Receipts contain delivery status without retaining the request or exception. The operation releases its incident ledger when it ends; independent operations do not share deduplication merely because they reuse the same exception object.

Original exception identity, tracebacks, causes, and exception groups remain available. Secondary reporting, sending, or cleanup failures cannot silently replace the primary incident. Cooperative reporting timeouts do not interrupt synchronous code that blocks the event loop. A real caller cancellation propagates after owned cleanup; it is distinct from a callback raising an internal `CancelledError`.

Do not invoke either application hook directly as an emergency reporter, and do not call `complete()` or `present()` inside a hook. Return the selected plan to the coordinator. Reentry, duplicate notification, or retrying a partially completed effect cannot serve as a fallback strategy.

See [handler customization](/en/exceptions/handling-exceptions), [policies and reference](/en/exceptions/policies-and-reference), and [HTTP exceptions](/en/http/exceptions).

Use the first function for a recovered failure. The second belongs only to the owner of an active HTTP scope that needs a response.

```python
from orionis.failure.entities import FailureContext
from orionis.support.facades import Catch


async def observe_retry(error):
    context = FailureContext(flow="runtime", expected=True)
    receipt = await Catch.capture(error, context=context)
    return receipt is not None and receipt.delivered


async def render_http_error(error, request):
    return await Catch.exception(error, request=request)
```
