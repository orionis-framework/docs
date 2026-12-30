---
title: "Exception handling"
description: "Observe failures from existing services and controllers, and customize reporting or presentation only when policy requires it."
editUrl: true
lastUpdated: false
---

## Overview

Framework execution boundaries deliver exceptions to one application handler after successful startup. `handleFailure(exception, context)` receives the original exception once per incident and returns a `FailureHandling` plan or `None`. `handleResult(value, context)` receives declared failed outcomes without inventing exceptions; its default implementation returns `None`.

`BaseExceptionHandler` builds deferred logging and presentation. The runtime completes logging under its reporting safeguards; `Catch.exception()` requests HTTP or CLI presentation from the same plan without calling the handler again. The defaults preserve `Throwable` and native traceback logging, known HTTP status mapping, safe production 500 responses, debug detail, and CLI output.

Failures before startup are outside this coverage. External code that consumes errors still needs an explicit owner to notify the runtime. Observation remains available during shutdown; once reporting resources start closing, `context.reporting_allowed` is false and the base plan stops scheduling logger calls.

```python
from orionis.failure.entities import FailureContext


async def test_handler(app):
    handler = await app.getExceptionHandler()
    error = ValueError("Invalid report")
    context = FailureContext(flow="http", expected=True)
    plan = await handler.handleFailure(error, context)
    result = await handler.handleResult(1, FailureContext(flow="cli", expected=True))
    return plan, result
```

## Requirements

- Python 3.14 or newer. Automatic observation requires a successfully started Orionis runtime; explicit `Catch.exception()` handling requires a created application and the scope below.
- An active scope containing `kernel` for `Catch.exception()`; `capture()` does not require a scope.
- A request or transport adapter for HTTP presentation.
- Application services for logging, console output, and default responses.
- Custom handlers implementing the two-hook contract; overrides must return the inherited plan to preserve default effects.

Customize `handleFailure` for exceptions and `handleResult` for declared failed results. Return the selected plan so the runtime can complete its effects.

## Module learning path

- [Handling exceptions](/en/exceptions/handling-exceptions)
- [Error policies and reference](/en/exceptions/policies-and-reference)
- [Capture after startup](/en/exceptions/handling-exceptions#capture-after-startup)
- [Define a custom handler](/en/exceptions/policies-and-reference#define-a-custom-handler)

Continue with: [http](/en/http) · [logging](/en/logging).

## Compiled configuration and running processes

Register `app.withExceptionHandler(ExceptionHandler)` before `create()`. Once configuration is locked, an ordinary registration change raises `RuntimeError`. With compiled configuration, selection comes from cached bootstrap metadata; calling the registration method does not replace that selection.

The application caches both the handler class and its shared instance. Restart running processes after changing registration or handler code. Keep `app` and `bootstrap` in the compilation invalidation paths. When optimization artifacts must be rebuilt, `uv run orionis optimize:clear` clears the project's compiled caches and build artifacts; it does not configure the handler itself.

Keep a single registration and creation step in the existing bootstrap. Only a standalone host manages its own startup and shutdown.

```python
from app.exceptions.handler import ExceptionHandler


def configure_handler(app):
    app.withExceptionHandler(ExceptionHandler)
    return app.create()
```

## Observe a failure in your application

Work from the root of your **existing Orionis application**, using its current dependencies, configuration, bootstrap and handler. Do not create another application or change its environment for these examples. The existing HTTP or CLI runtime owns startup and shutdown.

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

<a id="exceptions-service"></a>

### Recover an expected failure in a service

Save these modules under available names. The service owns a rejected import field, observes the expected conversion error and returns `None` as its recovery decision. It uses the current handler; there is no handler or bootstrap change:

```python title="app/services/import_quantity_service.py"
"""Recover an expected invalid row through the existing failure runtime."""

from orionis.failure.runtime import capture


class ImportQuantityService:
    """Convert a trusted import field while retaining recovery ownership."""

    async def parse(self, raw: str) -> int | None:
        """Parse an integer or report its expected conversion failure.

        Parameters
        ----------
        raw : str
            Text field already selected from an application import.

        Returns
        -------
        int | None
            Parsed quantity, or absence when conversion is rejected.
        """
        try:
            return int(raw)
        except ValueError as error:
            await capture(error, expected=True, metadata={"field": "quantity"})
            return None
```

```python title="app/http/controllers/import_quantity_controller.py"
"""Preview an import conversion within the existing HTTP runtime."""

from app.services.import_quantity_service import ImportQuantityService
from orionis.http import JSONResponse


class ImportQuantityController:
    """Demonstrate a service-owned recovery without replacing the handler."""

    async def preview(self, service: ImportQuantityService) -> JSONResponse:
        """Return a rejected fixture without exposing its exception details.

        Parameters
        ----------
        service : ImportQuantityService
            Import service supplied by the active request container.

        Returns
        -------
        JSONResponse
            Explicit validation response with HTTP status 422.
        """
        quantity = await service.parse("invalid-row")
        return JSONResponse({"accepted": quantity is not None}, status_code=422)
```

Append the preview action to your existing registered API route file, preserving its access policy:

```python title="routes/api.py"
"""Register the import preview action in the current route file."""

from app.http.controllers.import_quantity_controller import ImportQuantityController
from orionis.support.facades import Route

Route.get("/imports/quantity-preview", [ImportQuantityController, "preview"])
```

Call it through your current server, URL and route prefix. This deterministic fixture returns HTTP 422 with `{"accepted": false}`. For real imports, pass the field selected by your existing validation/import flow; do not return raw exception text or unvalidated request objects. `expected=True` suppresses default ERROR reporting; a custom handler may choose different effects. The service's return and the controller's status are explicit recovery decisions: `capture()` itself does not choose them.

Let unexpected failures propagate to the native HTTP or CLI boundary. If a service observes an unexpected error and must propagate it, use a bare `raise` inside the `except`; do not swallow it merely to obtain a receipt. A custom handler is only needed when changing policy, as described in [handling exceptions](/en/exceptions/handling-exceptions).

### Optional: inspect receipts and deduplication with a command

Save this module in the commands directory the application already uses, normally `app/console/commands`. If the filename exists, choose another and preserve the original:

```python title="app/console/commands/failure_observation_command.py"
"""Observe handled failures within the application's existing CLI lifecycle."""

import json
from orionis.console.base import BaseCommand
from orionis.failure.runtime import capture, capture_result, operation
from orionis.foundation.contracts.application import IApplication


class FailureObservationCommand(BaseCommand):
    """Check exception observation, deduplication and declared failed results."""

    signature: str = "docs:failure-observe"
    description: str = "Observe a handled validation failure and a failed value."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """
        Observe failures without replacing their owner's recovery decision.

        Parameters
        ----------
        app : IApplication
            Existing application started by the native command dispatcher.

        Returns
        -------
        int
            Return zero after receiving the three expected receipts.
        """
        with operation(app, flow="worker", operation="sample-row", isolated=True):
            try:
                int("invalid-row")
            except ValueError as error:
                first = await capture(error, expected=True, metadata={"row": 1})
                duplicate = await capture(error, expected=True)
            result = await capture_result({"accepted": False}, metadata={"row": 1})
        if first is None or duplicate is None or result is None:
            self.error("Failure observation is not active.")
            return 1
        self.writeLine(json.dumps({
            "delivered": first.delivered,
            "reported": first.reported,
            "duplicate": duplicate.duplicate,
            "same_event": first.event_id == duplicate.event_id,
            "result_delivered": result.delivered,
        }))
        return 0
```

```shell
uv run orionis docs:failure-observe
```

With default policy, it should show `delivered: true`, `reported: false`, `duplicate: true`, `same_event: true` and `result_delivered: true`. The first receipt confirms delivery to the handler, not a log write. `expected=True` suppresses default ERROR logging; `capture_result` defaults to `expected=True`. Custom policy can select other effects.

The second capture reuses the incident because it receives **the same exception object within the same operation**. The failed result is declared explicitly: the runtime does not interpret every dictionary or return value as failure. The command demonstrates recovery and chooses to return `0`; capturing does not automatically change an exit code, HTTP response or retry decision.

`operation` is a synchronous context manager adding context and deduplication; it does not capture automatically. When the owner must propagate, call `capture(error)` and use a bare `raise` inside `except`. Follow [customization](/en/exceptions/handling-exceptions) to define effects and [contexts and transports](/en/exceptions/contexts-and-transports) to preserve flow ownership.
