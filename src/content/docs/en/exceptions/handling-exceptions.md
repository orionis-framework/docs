---
title: "Reporting and handling exceptions"
description: "Customize the global handler, separate reporting from presentation, preserve dependency injection, and handle failures from HTTP, console, and services."
editUrl: true
lastUpdated: false
---

## Application entry points

Ordinary controllers and services use the handler already registered by the application, as in [the service example](/en/exceptions#exceptions-service). No registration change is required for observation. The following customization is optional, only when you intend to change failure policy. Use the handler registered by your existing application's bootstrap. The following example **extends** `app.exceptions.handler.ExceptionHandler`, retaining its current policy. If yours lives elsewhere, import that class. First save the next section's complete module as `app/exceptions/failure_docs_handler.py`; then change only the existing import and registration in `bootstrap/app.py`, before its `app.create()`:

In that file, import `FailureDocsHandler` from `app.exceptions.failure_docs_handler` and replace the existing registration with `app.withExceptionHandler(FailureDocsHandler)`.

Do not add a second application or registration call. Integrate overrides you already have: do not replace business policy with the example. The original class can extend `BaseExceptionHandler`, which provides both hooks; implementing `IBaseExceptionHandler` directly requires both.

The application prepares and reuses one handler outside request scopes. Constructor dependencies need a compatible lifetime. `handleFailure(exception, context)` and `handleResult(value, context)` must return their selected plan or `None`. Awaiting the inherited method and discarding its return drops its effects. Do not capture again from a hook or retain exceptions or plans on the singleton.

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

## One incident, one deferred plan

1. An execution boundary supplies the original exception and immutable `FailureContext` to the runtime.
2. The runtime deduplicates propagation within the operation and invokes `handleFailure` once for that incident.
3. `BaseExceptionHandler` constructs a `FailureHandling` plan without logging or rendering. The runtime calls its `complete()` under recursion, timeout, and fallback safeguards.
4. When an HTTP or CLI owner needs output, `Catch.exception()` uses the same plan's `present(flow=..., request=...)`. It does not invoke another application hook. Other owners retain their own recovery, protocol response, or propagation behavior.

The plan belongs to the incident, not the shared handler. `complete()` executes its optional asynchronous `logging()` callback once. `present()` executes its optional asynchronous `presentation(*, flow, request=None)` callback once and caches the result. A failed callback is retained and is not retried by repeated calls. Do not execute these methods inside the application hook.

The default logging action resolves `ILogger` and writes one exception record using `Throwable` and the original traceback. `context.expected=True` skips this logging action. Exact classes in `dont_catch` skip logging and presentation, while the hook still receives the original exception. During final shutdown, `context.reporting_allowed=False` also prevents the base plan from scheduling logging; custom logging policy must honor that flag.

`handleResult` receives a declared failed result without constructing an exception or traceback. Its base implementation returns `None`. A custom implementation can return a plan for deferred logging; capturing that result does not replace the original value or automatically present an HTTP/CLI response.

## Customize an HTTP response

This module defines a domain exception and both hooks in one class. For `OrderConflictError`, it replaces only HTTP presentation with a public 409 message; inherited logging and other flows' presentation remain available. Save the prior callback before replacing it: calling the plan's own `present()` from that callback would recurse.

```python title="app/exceptions/failure_docs_handler.py"
"""Extend existing application policy with a domain response and result logging."""

from orionis.failure.entities import FailureContext, FailureHandling
from orionis.http import JSONResponse
from orionis.support.facades import Log
from app.exceptions.handler import ExceptionHandler as ApplicationExceptionHandler


class OrderConflictError(Exception):
    """Represent an order that has already been processed."""


class FailureDocsHandler(ApplicationExceptionHandler):
    """Preserve application policy while handling an order conflict."""

    async def handleFailure(
        self, exception: BaseException, context: FailureContext,
    ) -> FailureHandling | None:
        """
        Select an HTTP conflict response without replacing other presentation.

        Parameters
        ----------
        exception : BaseException
            Original incident supplied by the execution owner.
        context : FailureContext
            Immutable metadata controlling reporting policy.

        Returns
        -------
        FailureHandling | None
            Inherited plan with incident-local conflict presentation when needed.
        """
        plan = await super().handleFailure(exception, context)
        if (
            plan is None
            or not isinstance(exception, OrderConflictError)
            or self.isExceptionIgnored(exception)
        ):
            return plan
        inherited_presentation = plan.presentation

        async def present(*, flow: str, request: object | None = None) -> object:
            """
            Render the public conflict message for HTTP callers.

            Parameters
            ----------
            flow : str
                Presentation flow requested by the protocol owner.
            request : object | None, optional
                Live request forwarded to inherited presentation when needed.

            Returns
            -------
            object
                Conflict response, inherited output or no presentation.
            """
            if flow == "http":
                return JSONResponse(
                    {"message": "Order already processed"}, status_code=409,
                )
            if inherited_presentation is not None:
                return await inherited_presentation(flow=flow, request=request)
            return None

        plan.presentation = present
        return plan

    async def handleResult(
        self, value: object, context: FailureContext,
    ) -> FailureHandling | None:
        """
        Select logging for declared nonzero console results.

        Parameters
        ----------
        value : object
            Original outcome declared failed by its execution owner.
        context : FailureContext
            Origin and reporting permissions for the outcome.

        Returns
        -------
        FailureHandling | None
            Deferred logging plan, or the application's inherited result policy.
        """
        if (
            context.flow != "console"
            or not isinstance(value, int)
            or value == 0
            or not context.reporting_allowed
        ):
            return await super().handleResult(value, context)

        async def record() -> None:
            """
            Record the command's declared failed value.

            Returns
            -------
            None
                Send the numeric outcome to the application's logger.
            """
            Log.error(f"Command {context.operation} returned exit code {value}")

        return FailureHandling(logging=record)
```

Do not add `OrderConflictError` to `dont_catch` when its 409 response is required: that policy suppresses logging and presentation. To suppress logging alone, set `plan.logging = None` before returning the plan. The runtime runs logging after the hook; the transport owner requests presentation. Nested functions retain incident-local state.

<a id="failed-results"></a>

## Observe failed command results

The same module's `handleResult` receives nonzero codes Reactor declares failed with `context.flow == "console"`. CLI exception presentation separately uses `flow="cli"`; do not confuse these values.

The `record()` callback is selected for a nonzero integer with `reporting_allowed=True`. Reactor uses `capture_result`'s default `expected=True`: this policy deliberately logs those outcomes too. To omit expected results, add a `context.expected` condition and retain the inherited result; then dispatcher nonzero codes will not produce this log. Capturing does not manufacture an exception or change the exit code. The base result policy returns `None`; the example adds a deferred ERROR record. Other outcomes delegate to inherited policy. Keep both overrides in one class.



## Default HTTP and CLI policy

`Catch.exception()` reads `kernel` from the active scope: `KernelContext.CONSOLE` requests `flow="cli"`, and `KernelContext.HTTP` requests `flow="http"` with the live request or adapter. Other values do not present. A missing scope or `kernel` raises `RuntimeError`. Kernels already do this work; do not add another `Catch` call to every controller.

The base handler maps known errors through their MRO, including subclasses. Unknown errors return a generic 500 with debug disabled. Known JWT failures include their 400/401/503 statuses, Bearer challenges, JSON and specific cache headers; see the [complete table](/en/exceptions/policies-and-reference#configuration-and-defaults).

To check policy without replacing the active handler or sending network requests, add this test module. It deliberately invokes hooks and effects as a **policy unit test**, not as a way to report production emergencies. The mock prevents application log writes:

```python title="tests/operations_docs/test_failure_policy.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify failure policy within the existing application's native test runner."""

import json
from unittest.mock import patch
from orionis.failure.entities import FailureContext
from orionis.foundation.contracts.application import IApplication
from orionis.http import JSONResponse
from orionis.support.facades import Log
from orionis.test import TestCase
from app.exceptions.failure_docs_handler import FailureDocsHandler, OrderConflictError


class TestFailurePolicy(TestCase):
    """Verify domain presentation and deferred reporting without external effects."""

    async def testDomainResponse(self, app: IApplication) -> None:
        """
        Check a public conflict response without exposing the internal message.

        Parameters
        ----------
        app : IApplication
            Existing application providing handler dependencies.

        Returns
        -------
        None
            Complete the response and reporting assertions.
        """
        handler = await app.make(FailureDocsHandler)
        plan = await handler.handleFailure(
            OrderConflictError("Internal sample detail"),
            FailureContext(flow="http", expected=True),
        )
        self.assertIsNotNone(plan)
        self.assertIsNone(plan.logging)
        response = await plan.present(flow="http")
        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.getStatusCode(), 409)
        self.assertEqual(
            json.loads(response.getBody()), {"message": "Order already processed"},
        )

    async def testResultLogging(self, app: IApplication) -> None:
        """
        Execute the deferred logger once and preserve the failed value.

        Parameters
        ----------
        app : IApplication
            Existing application providing handler dependencies.

        Returns
        -------
        None
            Assert one logger call without writing application logs.
        """
        handler = await app.make(FailureDocsHandler)
        plan = await handler.handleResult(
            2, FailureContext(flow="console", operation="sample", expected=True),
        )
        self.assertIsNotNone(plan)
        self.assertFalse(plan.reported)
        with patch.object(Log, "error") as error:
            await plan.complete()
            await plan.complete()
            error.assert_called_once_with("Command sample returned exit code 2")
        self.assertTrue(plan.reported)

    async def testReportingPermission(self, app: IApplication) -> None:
        """
        Retain inherited result policy when reporting is unavailable.

        Parameters
        ----------
        app : IApplication
            Existing application providing handler dependencies.

        Returns
        -------
        None
            Assert that no new logging action was selected.
        """
        handler = await app.make(FailureDocsHandler)
        plan = await handler.handleResult(
            2, FailureContext(flow="console", reporting_allowed=False),
        )
        self.assertIsNone(plan)

    def testSafeMetadata(self) -> None:
        """
        Bound diagnostic values and redact credential-like metadata keys.

        Returns
        -------
        None
            Assert safe scalar retention and redaction.
        """
        context = FailureContext(metadata={
            "job_id": 7,
            "authorization": "demonstration-value",
            "request": object(),
            "detail": "x" * 1100,
        })
        self.assertEqual(context.metadata["job_id"], 7)
        self.assertEqual(context.metadata["authorization"], "[REDACTED]")
        self.assertNotIn("request", context.metadata)
        self.assertEqual(len(context.metadata["detail"]), 1024)
```

```shell
uv run orionis tests --start-dir tests/operations_docs/test_failure_policy.py --verbosity 1 --no-panel
```

It should execute four passing cases. `tests` is the native alias unless your application registers its own command with that name; then use `uv run orionis test` with the same options. This verifies presentation and effect contracts, not an HTTP server or ASGI/RSGI delivery.

A logging failure does not by itself prevent presentation. The runtime contains hook and logging errors, uses bounded stderr diagnostics and preserves the primary exception when secondary failures occur. Cancellation and control signals retain their behavior.

## Capture after startup

CLI and HTTP activate observation after successful startup; HTTP without lifespan uses lazy initialization. `create()` alone does not activate that guarantee. The complete command in [the introduction](/en/exceptions#observe-a-failure-in-your-application) uses the application and runtime already started by the dispatcher: it needs no manual `boot()` or `aclose()` calls.

An external headless host has a different ownership contract: `IApplication.boot()` acquires its owner and `IApplication.aclose()` releases it, cancels and drains supervised work when the final owner finishes, and closes logging resources. It does not run HTTP callbacks. For your own host integration, follow [lifecycle](/en/application/lifecycle); do not copy that ownership into controllers, commands or native test methods.

For a receipt without presentation, you can also inject `ICatch` and await `catch.capture(error, context=FailureContext(...))`. It requires no scope, but does need an active runtime. A receipt distinguishes delivery, reporting, duplication and degradation. `None` means no active runtime or an excluded control signal. For synchronous callbacks, use the [complete callback example](/en/exceptions/contexts-and-transports#explicit-headless-observation).

Keep stream consumption and supervised tasks within their owning operation. `Loop.createTask` permits supervision; external tasks created directly with `asyncio.create_task` need their own owner and cleanup. No global Python hook automatically observes arbitrary external execution.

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
