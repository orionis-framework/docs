---
title: "Error policies and reference"
description: "Catch and ICatch API, resolution scope, Throwable, reporting, presentation, and exception handling boundaries."
editUrl: true
lastUpdated: false
---

## Public API

### Application handler contract

`IBaseExceptionHandler`, available from `orionis.failure.contracts.handler`, declares two abstract async methods:

| Method | Return | Responsibility |
|---|---|---|
| `handleFailure(exception, context)` | `FailureHandling \| None` | Receive the original exception and select deferred effects once per incident. |
| `handleResult(value, context)` | `FailureHandling \| None` | Receive a declared failed outcome without manufacturing an exception. |

Calling `await handler.handleCLI(exception, console)` or `await handler.handleHTTP(exception, request)` on a `BaseExceptionHandler` instance emits `DeprecationWarning` in the current release. When extending the handler, use `handleFailure` to choose the presentation in either transport.

`BaseExceptionHandler` implements both. Its `handleFailure` returns a plan preserving default logging and HTTP/CLI presentation; its `handleResult` returns `None`. The helper `toThrowable(exception)` stringifies arguments and retains the native traceback. `isExceptionIgnored(exception)` tests exact exception-class membership in `dont_catch` and rejects non-exceptions with `TypeError`.

```python
from orionis.failure.entities import FailureContext


async def test_handler(app):
    handler = await app.getExceptionHandler()
    error = ValueError("Invalid report")
    context = FailureContext(flow="http", expected=True)
    plan = await handler.handleFailure(error, context)
    result = await handler.handleResult(1, FailureContext(flow="cli", expected=True))
    return plan, result


def inspect_error(handler, error):
    details = handler.toThrowable(error)
    return details.classtype, handler.isExceptionIgnored(error)
```

### `FailureHandling`

Import from `orionis.failure.entities`. This mutable, incident-local plan is separate from immutable context and receipts.

| Member | Meaning |
|---|---|
| `logging` | Optional async callable with no arguments. The runtime owns execution. |
| `presentation` | Optional async callable accepting keyword arguments `flow` and `request=None`. The protocol owner requests execution. |
| `complete()` | Runs logging once; a successful logging callback marks `reported=True`. Without a callback it remains `False`. Repeated calls do not retry a failed callback. |
| `present(*, flow, request=None)` | Runs presentation once and caches its result or failure. |
| `reported`, `degraded` | Status of the plan's handling. Runtime receipts expose delivery status without retaining the plan or exception. |

The handler selects callbacks and returns the plan. Runtime reporting protection wraps completion; `complete()` is not an independent emergency reporter. Presentation is deferred until the execution owner has its live request. Keep plans out of singleton attributes and never retain them across independent incidents.

In a policy test, pass the plan selected by the handler. The runtime runs these steps in production.

```python
async def test_presentation(plan, request):
    await plan.complete()
    response = await plan.present(flow="http", request=request)
    return plan.reported, response
```

### Context, receipt, and throwable

`FailureContext`, `FailureReceipt`, and `Throwable` are exported from `orionis.failure.entities`.

- `FailureContext` is immutable and contains flow, phase, operation, correlation/event identifiers, `expected`, `reporting_allowed`, and bounded scalar metadata. It does not retain transport objects. The runtime disables `reporting_allowed` when reporting resources begin closing.
- `FailureReceipt` contains `event_id`, `delivered`, `reported`, `duplicate`, and `degraded`. Delivery does not imply logging: expected, ignored, or observation-only failures can be delivered without an ERROR record.
- `Throwable` is frozen, keyword-only, and slotted, with `classtype`, `message`, `args`, and optional native `traceback`. The entity stores the supplied values without converting its tuple elements. `BaseExceptionHandler.toThrowable()` sets `message=str(exception)` and stringifies each argument. The entity does not serialize or format itself.

### Catch, facade, and runtime helpers

`Catch` is exported by `orionis.failure`; `ICatch` by `orionis.failure.contracts`. Applications normally receive `ICatch` by injection or use `orionis.support.facades.Catch`. `CatchProvider` binds the singleton service and pins the facade.

`Catch.exception(exception, request=None)` reads the active scope's `kernel`, captures the incident, and asks its plan for HTTP/CLI presentation. Existing incident state is reused without a second application-hook call. `Catch.capture(exception, *, context)` requires no scope and requests no presentation.

An explicit `Catch.exception()` call can also handle an incident when the application is created but no failure runtime is active. It uses a standalone coordinator with the same handler and reporting safeguards. This requires an active scope containing `kernel`; it does not activate automatic observation of startup or arbitrary external work. The capture-only APIs still return `None` without an active runtime.

`capture`, `capture_result`, and `operation` are available from `orionis.failure.runtime`. Capture requires an active post-startup runtime. Owners explicitly notify failures and retain their response, retry, recovery, and propagation behavior. A custom result plan may log, but `capture_result` does not replace the original result or render automatically.

When cleanup crosses a task boundary, an owner may pass the original receipt's
`event_id` as `capture(..., parent_event_id=...)`. This preserves causal incident
metadata without changing the secondary exception's Python cause or context.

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

## Configuration and defaults

There is no dedicated configuration file. Register the handler class through `app.withExceptionHandler(...)` before `create()`. The base HTTP policy reads `app.debug`:

| Value | Unknown HTTP exception behavior |
|---|---|
| `False` | Sanitized status 500 with `Internal Server Error`. |
| `True` | Detailed exception response with request path and method. |

HTTP mapping walks the MRO and includes subclasses. These public framework messages are independent of the exception's internal text:

| Exception | Status | Public message |
| --- | --- | --- |
| `JwtRequestException` | 400 | `Invalid bearer request` |
| `JwtRefreshException` | 400 | `Invalid refresh token` |
| `JwtAuthenticationException` / `AuthenticationException` | 401 | `Unauthenticated` |
| `AuthorizationException` | 403 | `This action is unauthorized` |
| `RouteNotFound` | 404 | `Route not found` |
| `MethodNotAllowed` | 405 | `Method not allowed` |
| `PayloadTooLargeException` | 413 | `Payload too large` |
| `UnsupportedMediaTypeException` | 415 | `Unsupported media type` |
| `CSRFTokenMismatchException` | 419 | `CSRF token mismatch` |
| `JwtStorageException` | 503 | `Authentication service temporarily unavailable` |

Ordinary negotiation uses `request.wantsJson()`. Known JWT failures and mapped errors under the `jwt` guard force JSON and `Cache-Control: no-store, private`. `JwtRequestException` adds `WWW-Authenticate: Bearer error="invalid_request"`; `JwtAuthenticationException` adds `Bearer error="invalid_token"`. An ordinary `AuthenticationException` adds `Bearer` when the current guard is `token` or `jwt`. Preserve these responses without exposing keys, tokens or internal details.


`dont_catch` is a class-level `frozenset` of exact classes. Matching suppresses both default logging and presentation. Subclasses are not implicitly ignored. `context.expected=True` suppresses default ERROR logging while retaining presentation. `context.reporting_allowed=False` suppresses default logger use during final shutdown; custom logging callbacks must honor this flag.

```python
def response_format(request):
    return "json" if request.wantsJson() else "html"
```

## Failure and lifecycle boundaries

- Missing scope or `kernel` raises `RuntimeError` in `Catch.exception()`; use capture for observation without a scope.
- Pass the live request or adapter for HTTP presentation. The base plan has no HTTP output without it.
- The runtime protects hook execution and deferred logging with recursion checks, a cooperative timeout, and a bounded stderr fallback. Reporting failure can degrade delivery while allowing presentation.
- Presentation requested through `Catch` uses the same cooperative timeout and reentry guard. A failed or internally cancelled presenter is diagnosed once on stderr and propagates the primary failure without replacing its cause. Genuine caller cancellation still propagates. Output that may have partially completed is never retried; subsequent calls reuse the failed plan.
- Cancellation, `KeyboardInterrupt`, `SystemExit`, and `GeneratorExit` are not converted into server failures.
- Before activation, capture returns `None`. `create()` alone does not activate the runtime, and failures before successful startup are outside the coverage guarantee.
- External code that consumes exceptions must notify explicitly. Orionis installs no global Python exception hooks for arbitrary external execution.
- A failed result must be explicitly declared by its execution owner; the runtime does not infer failure from every ordinary return value.

Only use these calls in compatibility tests for existing legacy handlers. Both emit a deprecation warning.

```python
async def check_legacy_cli(handler, console):
    await handler.handleCLI(ValueError("Invalid report"), console)


async def check_legacy_http(handler, request):
    return await handler.handleHTTP(ValueError("Invalid report"), request)
```

## Performance and concurrency

The application reuses one prepared handler. Operation context, deduplication, and handling plans isolate incident state; completed operations release retained references. Independent operations and retry attempts are not one global incident. Constructor dependencies and custom policy must be safe for the shared handler lifetime.

Incident records and identifiers are allocated on failure paths. Execution boundaries and supervised tasks still perform context and lifecycle work during successful execution; this is not a zero-overhead guarantee. Deferred logging and presentation avoid doing protocol work where the execution owner does not request it.

## Define a custom handler

The application contract has two hooks. Implement both when extending `IBaseExceptionHandler` directly, or inherit the default behavior from `BaseExceptionHandler`.

1. Define exception policy in `handleFailure(exception, context)` and failed-result policy into `handleResult(value, context)`.
2. Start from `plan = await super().handleFailure(exception, context)` to retain native behavior. Return that plan; awaiting and discarding it loses the deferred effects.
3. Replace logging or presentation by assigning async callbacks to the plan. Preserve the inherited presentation callback when other flows still need it. Use `context.reporting_allowed` when adding logging.
4. Keep callback state local to the incident. Let the runtime complete logging and the protocol owner request presentation. Do not call capture again from either hook.

Direct implementations of `IBaseExceptionHandler` must implement both abstract methods and may return `None` for observation without effects. The base `handleResult` returns `None`, so delegating overrides should return its result too.

Orionis requires Python 3.14+ and uses its HTTP, auth, logging, console, and container services without adding a separate third-party dependency for this module.

Keep a single registration and creation step in the existing bootstrap. Only a standalone host manages its own startup and shutdown.

```python
from app.exceptions.handler import ExceptionHandler


def configure_handler(app):
    app.withExceptionHandler(ExceptionHandler)
    return app.create()
```

## Module structure

| Path | Responsibility |
|---|---|
| `catch.py` | Capture and presentation dispatch using the selected incident plan. |
| `runtime.py` | Post-startup activation, protected completion, capture, supervision, and deduplication. |
| `entities/context.py` | Immutable context and delivery receipt. |
| `entities/handling.py` | Deferred logging and cached presentation for one incident. |
| `base/handler.py` | Default policy selected through the two application hooks. |
| `entities/throwable.py` | Structured exception record with native traceback. |
| `enums/kernel_type.py` | `CONSOLE` and `HTTP` scope markers. |
| `contracts/` | Catch and two-hook handler interfaces. |
| `provider.py` | Singleton binding and facade pinning. |

## Observation helpers and receipts

| API | Behavior |
| --- | --- |
| `with operation(app, flow="runtime", operation=None, correlation_id=None, isolated=False)` | Open or share context without capturing. `isolated=True` separates the attempt's ledger. |
| `await capture(error, expected=False, phase="execution", ...)` | Deliver the original exception and return `FailureReceipt` or `None`. Accept `parent_event_id` for an observed cause when transferring cleanup between tasks. |
| `await capture_result(value, expected=True, phase="result", ...)` | Declare a failed value without an artificial traceback or replacement. Each call can produce another observation. |
| `capture_nowait(error, expected=False, phase="execution", ...)` | Schedule callback observation; return an asyncio future, thread-safe future or `None`. |

All three helpers accept `app=`, `runtime=`, `flow`, `operation`, `correlation_id` and `metadata`; an explicit runtime takes precedence. Default flow, name and correlation values can inherit from a compatible operation. `capture_result` does not accept `parent_event_id`. Use [the introduction](/en/exceptions#observe-a-failure-in-your-application) and [callback](/en/exceptions/contexts-and-transports#explicit-headless-observation) as executable modules in the current application.

Deduplication follows exception identity and a live ledger, not its message. Independent operations or attempts with `isolated=True` can observe the same instance again. A `duplicate=True` receipt can refer to delivery still in progress; await the owning capture when you need its final status. `delivered=True` does not imply `reported=True`, and `degraded=True` identifies degraded handling or fallback. Do not use a receipt as a replacement response or retry decision.

`FailureContext` retains up to 32 metadata entries with string keys limited to 128 characters and string values truncated to 1024. It accepts `str`, `int`, `float`, `bool` and `None`, discarding live objects. Keys containing `password`, `secret`, `token`, `authorization` or `cookie` are redacted case-insensitively. This filter does not discover secrets embedded in other values: supply only safe identifiers and diagnostics. `parent_event_id` relates a causal incident without changing Python exception chaining.

The default cooperative timeout is 5 seconds per protected action (hook, logging or presentation). It does not interrupt synchronous code blocking the loop. The runtime does not convert cancellation or process signals into ordinary HTTP errors.

For a synchronous callback, retain the returned future and await it on its owning loop before shutdown.

```python
import asyncio
from concurrent.futures import Future
from orionis.failure.runtime import capture, capture_nowait, capture_result, operation


async def read_status(app, read):
    with operation(app, flow="runtime", operation="read-status"):
        try:
            result = await read()
        except ValueError as error:
            await capture(error, app=app, expected=True)
            return None
        if result == "failed":
            await capture_result(result, app=app)
        return result


def report_from_callback(app, error):
    return capture_nowait(error, app=app, expected=True)


async def finish_reporting(pending):
    if pending is None:
        return None
    if isinstance(pending, Future):
        return await asyncio.wrap_future(pending)
    return await pending
```
