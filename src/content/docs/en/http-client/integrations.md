---
title: "Use the HTTP client in your application"
description: "Reuse a catalog integration in a controller, Reactor command, queue worker and standalone script with the correct Orionis lifecycle."
editUrl: true
lastUpdated: false
---

Use the client from a service and controller in your existing Orionis application. `IHttpManager` is also injectable into its commands and queue workers; those are optional entry points shown after the HTTP example. Keep injectable annotations available at runtime. The `Http` facade in the [first request](/en/http-client) resolves the same manager. One service function gives every caller the same interpretation of a missing product.

If a booted application needs the manager object itself, use `await Http.resolve()` after `from orionis.support.facades import Http`. It returns the same instance as `await app.make(IHttpManager)`. Inside an injected handler you already have that object as `http`.

## Put the provider contract in one place

Reuse your existing catalog profile and service. Add the following function to that service, or save it as `app/services/catalog.py` when the path is free. Only if the integration or package is missing, add the relevant [profile](/en/http-client/configuration) or `app/services/__init__.py`. No provider account, database migration or server restart is required merely to add service code. This provider contract returns `200` with `{"data":{"name":"Desk lamp"}}` or `404` for a missing product.

```python
from http import HTTPStatus

# Keep injectable annotations available to Orionis at runtime.
from orionis.http.client import IHttpManager


class CatalogContractError(ValueError):
    """Report an unexpected response from the remote catalog."""


async def product_name(http: IHttpManager, product_id: int) -> str | None:
    """Read a product name while distinguishing a missing product.

    Parameters
    ----------
    http : IHttpManager
        Application-managed outbound HTTP client.
    product_id : int
        Identifier understood by the remote catalog.

    Returns
    -------
    str | None
        Product name, or None when the provider responds with 404.

    Raises
    ------
    CatalogContractError
        If a non-error response violates the expected provider contract.
    """
    result = await http.client("catalog").acceptJson().get(f"/products/{product_id}")
    if result.status() == HTTPStatus.NOT_FOUND:
        return None
    result.throw()
    if not result.ok():
        message = "Expected 200 from the catalog"
        raise CatalogContractError(message)
    name = result.json("data.name", default=None)
    if not isinstance(name, str):
        message = "Expected a product name"
        raise CatalogContractError(message)
    return name
```

Here `404` has a business meaning. Other 4xx/5xx statuses raise an exception. A redirect, an unexpected success status or a document with the wrong shape is a contract error. Keeping these decisions in the service prevents every caller from interpreting the provider differently.

## Serve a product through a controller

Add this action to an existing controller, or save the class as `app/http/controllers/catalog_controller.py` if that path is free. Adjust the service import to its actual location. The framework supplies the integer from the incoming URL and injects `IHttpManager`. The outgoing result belongs to the catalog; create a separate server response containing only the fields promised by your own API.

```python
from http import HTTPStatus

from app.services.catalog import CatalogContractError, product_name
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
# Keep the action's injectable annotation available at runtime.
from orionis.http.client import IHttpManager
from orionis.http.client.exceptions import (
    HttpCapacityException,
    HttpDecodeException,
    HttpSizeLimitException,
    HttpStatusException,
    HttpTimeoutException,
    HttpTransportException,
)


class CatalogController(BaseController):
    """Expose selected catalog fields through the existing application."""

    async def show(self, product_id: int, http: IHttpManager) -> JSONResponse:
        """Read a catalog product and translate expected integration failures.

        Parameters
        ----------
        product_id : int
            Product identifier converted from the route parameter.
        http : IHttpManager
            Outbound client supplied by the application container.

        Returns
        -------
        JSONResponse
            Product data or the controller's public error representation.
        """
        try:
            name = await product_name(http, product_id)
        except HttpTimeoutException:
            return response.json(
                {"error": "catalog_timeout"}, status_code=HTTPStatus.GATEWAY_TIMEOUT,
            )
        except HttpCapacityException:
            return response.json(
                {"error": "catalog_busy"}, status_code=HTTPStatus.SERVICE_UNAVAILABLE,
            )
        except (
            CatalogContractError,
            HttpDecodeException,
            HttpSizeLimitException,
            HttpStatusException,
            HttpTransportException,
        ):
            return response.json(
                {"error": "catalog_unavailable"}, status_code=HTTPStatus.BAD_GATEWAY,
            )
        if name is None:
            return response.json(
                {"error": "product_not_found"}, status_code=HTTPStatus.NOT_FOUND,
            )
        return response.json({"id": product_id, "name": name})
```

Add a non-conflicting route to the API route file already registered by the application, usually `routes/api.py`, adapting the controller import as needed. The following declaration is literal: the loader does not add an `/api` prefix. Preserve the application's current groups, middleware and authentication; account for their prefixes when choosing the URL.

```python
from app.http.controllers.catalog_controller import CatalogController
from orionis.support.facades import Route

Route.get("/catalog/{product_id:int}", [CatalogController, "show"])
```

For an optional live check, use the application's current server and origin, append the registered route and any existing group prefix, and authenticate as its middleware requires. With a configured real provider and the sample payload, `/catalog/42` returns `{"id":42,"name":"Desk lamp"}`. Do not start another server for this example. The `502`, `503` and `504` mappings are this controller's public error policy. Configuration/destination errors remain application configuration failures, and cancellation propagates. [HTTP controllers](/en/http/controllers)

## Run a check from the terminal

If a terminal check helps your project, add this class under its configured command-discovery directory, for example `app/console/commands/catalog_check_command.py` when that path is free. The command runtime supplies the typed dependency to `handle()`. This optional check reuses the service; it is not required by the controller.

```python
from app.services.catalog import product_name
from orionis.console.base import BaseCommand
# Keep the command's injectable annotation available at runtime.
from orionis.http.client import IHttpManager


class CatalogCheckCommand(BaseCommand):
    """Check the existing catalog integration from the application CLI."""

    signature: str = "catalog:check"
    description: str = "Check that the catalog can return product 42."

    async def handle(self, http: IHttpManager) -> int:
        """Print the selected product name using the configured integration.

        Parameters
        ----------
        http : IHttpManager
            Outbound client supplied by the application container.

        Returns
        -------
        int
            Zero for an existing product, or one for a missing product.
        """
        name = await product_name(http, 42)
        if name is None:
            self.error("Product 42 was not found.")
            return 1
        self.info(name)
        return 0
```

```shell
uv run orionis catalog:check
```

With a real provider, a successful lookup prints the product name and exits with code `0`. A missing product prints the message and exits with code `1`. Transport and provider failures propagate to the command handler. The application CLI owns startup and shutdown. [Create a command](/en/console/creating-commands)

## Call the API in a queue worker

If this task belongs in your existing queue workflow, add the job at an available application path such as `app/jobs/save_product_name_job.py`. Only the product ID belongs in the queued message. Use an existing configured storage disk; this example names it `local`. The worker loads its own configuration and resolves the HTTP and storage services when executing the job.

```python
from app.services.catalog import product_name
# Keep the job's injectable annotations available at runtime.
from orionis.http.client import IHttpManager
from orionis.queues import BaseJob
from orionis.storage.contracts.manager import IStorageManager


class SaveProductNameJob(BaseJob):
    """Save a catalog product name through the configured storage disk."""

    __slots__ = ("product_id",)
    product_id: int

    def __init__(self, product_id: int) -> None:
        """Store the serializable product identifier.

        Parameters
        ----------
        product_id : int
            Identifier understood by the remote catalog.

        Returns
        -------
        None
            Retain only the identifier in the queued job.
        """
        self.product_id = product_id

    async def handle(self, http: IHttpManager, storage: IStorageManager) -> None:
        """Fetch the product and save its name when it exists.

        Parameters
        ----------
        http : IHttpManager
            Outbound HTTP client resolved by the worker.
        storage : IStorageManager
            Storage manager resolved by the worker.

        Returns
        -------
        None
            Update the application-owned catalog file when a name is available.
        """
        name = await product_name(http, self.product_id)
        if name is not None:
            await storage.disk("local").put(f"catalog/{self.product_id}.txt", name)
```

Submit the job from a booted async command or controller. Orionis returns a job ID. The worker writes the name to `catalog/42.txt` on the `local` disk when product `42` exists.

```python
from app.jobs.save_product_name_job import SaveProductNameJob
from orionis.support.facades import Queue


async def queue_product(product_id: int) -> str:
    """Submit a catalog lookup through the application's configured queue.

    Parameters
    ----------
    product_id : int
        Identifier to serialize into the queued job.

    Returns
    -------
    str
        Identifier assigned by the queue manager.
    """
    return await Queue.dispatch(SaveProductNameJob(product_id))
```

With the `sync` queue connection, the work executes during dispatch. With an existing persistent queue, use its current worker. Only when adding that backend for the first time, complete its conditional setup in [jobs and dispatch](/en/queues/jobs-and-dispatch). This job reads the provider and overwrites a known file. If you replace that operation with a remote write, account for worker retries and duplicate deliveries. [Writes and retries](/en/http-client/recipes)

## Own the lifecycle in a standalone script

A controller, service, command or queued job already runs under its application's runtime owner. Do not import `bootstrap.app`, call `boot()`/`aclose()`, or create an event loop from those components. For a repeatable local check, use the optional `catalog:check` command above or the application's [native tests with fake responses](/en/http-client/testing).

A genuinely independent host embedding Orionis has a separate lifecycle contract, including boot and final closure on its owning loop. That integration is not a prerequisite for these examples; consult [application lifecycle](/en/application/lifecycle) and [connection ownership](/en/http-client/runtime).

Only a standalone script that owns the application lifecycle should start and close it. Here it verifies that both access paths resolve the same manager.

```python
from orionis.http.client import IHttpManager
from orionis.support.facades import Http

async def check_manager(app):
    await app.boot()
    try:
        manager = await app.make(IHttpManager)
        assert await Http.resolve() is manager
    finally:
        await app.aclose()
```
