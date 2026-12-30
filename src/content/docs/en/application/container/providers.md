---
title: "Service providers"
description: "Create providers, register services and coordinate their immediate or deferred initialization with the application."
editUrl: true
lastUpdated: false
---

A service provider connects a component to the **current application**. Its synchronous `register()` declares bindings; its asynchronous `boot()` prepares them before consumers run. `self.app` is the application's container and exposes configuration through `self.app.config(...)`.

Use Python 3.14 or later and the project's existing Orionis environment. Read `AGENTS.md`, `bootstrap/app.py` and the registered provider path first. The commands below run from the project root; the CLI owns startup and shutdown. Read environment values in [configuration files](/en/environment).

## Create a provider

```shell
uv run --no-sync orionis make:provider docs_catalog
```

The generator creates `app/providers/docs_catalog_provider.py` with `DocsCatalogProvider`.

<a id="provider-generator"></a>

| Input | Behavior |
| --- | --- |
| `name` | Required; underscores preserve word boundaries. Relative subdirectories are accepted. |
| `--deferred` | Defaults to false; adds `DeferrableProvider` and an initially empty `provides()`. |
| `-h`, `--help` | Display command help. |

Intermediate directories are created. Absolute paths, `..` and invalid Python module names are rejected. Existing files are preserved; there is no `--force`. For example, use `product_catalog` for `ProductCatalogProvider`; `ProductCatalog` produces `productcatalog_provider.py`.

<a id="provider-service-provider"></a>
<a id="provider-construction"></a>

## Responsibilities of each hook

`ServiceProvider(app: IApplication)` stores `self.app`. Keep the inherited constructor. Eager providers are constructed directly with that application; extra required constructor dependencies are not injected. Hooks receive no injected arguments: resolve dependencies explicitly with `await self.app.make(...)` inside `boot()`.

<a id="provider-register"></a>

### `register()`: declare services

Declare `def register(self) -> None`. Use `singleton`, `transient`, `scoped` or `instance` according to the [required lifetime](/en/application/container/bindings-and-invocation). The loader calls this method synchronously; an `async def register()` would produce an unawaited coroutine.

To test the hook in isolation, supply a test application where this provider is not yet registered. Let Orionis invoke it in normal operation.

```python
from app.providers.docs_catalog_provider import DocsCatalogProvider


def check_registration(app):
    provider = DocsCatalogProvider(app)
    provider.register()
    return provider
```

```python
def register_existing(app, contract, service):
    app.instance(contract, service)
```

<a id="provider-boot"></a>

### `boot()`: initialize registered services

Declare `async def boot(self) -> None` for work requiring `await`. Eager asynchronous hooks run after eager registration completes. The CLI and HTTP startup await them before executing handlers. `app.create()` alone makes `isCreated` and its compatibility alias `isBooted` true; it does **not** guarantee these hooks finished. `areProvidersBooted` reports completion of eager hooks, not activation of every deferred provider or HTTP readiness.

A host that owns application integration can await `app.boot()` for provider startup. Commands below already receive a ready application. Do not call application startup recursively from a provider hook. A synchronous `boot()` is called immediately during the registration traversal, so it may run before other providers register; a coroutine returned from such a synchronous hook is not awaited.

To test the hook in isolation, supply a test application where this provider is not yet registered. Let Orionis invoke it in normal operation.

```python
from app.providers.docs_catalog_provider import DocsCatalogProvider


async def check_boot(provider: DocsCatalogProvider):
    await provider.boot()
    return provider.app.config("app.name")
```

```python
from app.services.provider_catalog import ProviderCatalog


async def build_catalog(app):
    return await app.build(ProviderCatalog)
```

## Complete example: contract, implementation and consumer

Save this complete service module as `app/services/provider_catalog.py`. It needs no database or network connection. `prepare()` represents asynchronous initialization, and `names()` deliberately rejects early use.

```python
"""Define catalogs and state for the provider examples."""

import asyncio
from abc import ABC, abstractmethod


class IProviderCatalog(ABC):
    """Describe the catalog consumed by application commands."""

    ready: bool

    @abstractmethod
    async def prepare(self) -> None:
        """Prepare the catalog for its consumers.

        Returns
        -------
        None
            Prepare the catalog for its consumers.
        """

    @abstractmethod
    def names(self) -> list[str]:
        """Return the available product names.

        Returns
        -------
        list[str]
            Available names after preparation.
        """
        raise NotImplementedError

    @abstractmethod
    async def summary(self) -> dict[str, int]:
        """Return the product count.

        Returns
        -------
        dict[str, int]
            Product count after preparation.
        """
        raise NotImplementedError


class ProviderCatalog(IProviderCatalog):
    """Prepare an in-memory catalog without external services."""

    def __init__(self) -> None:
        """Initialize an unprepared catalog.

        Returns
        -------
        None
            Store the initial service state.
        """
        self.ready = False

    async def prepare(self) -> None:
        """Prepare the catalog before its consumers run.

        Returns
        -------
        None
            Prepare the catalog for its consumers.
        """
        await asyncio.sleep(0)
        self.ready = True

    def names(self) -> list[str]:
        """Return product names after provider startup.

        Returns
        -------
        list[str]
            Available product names.

        Raises
        ------
        RuntimeError
            If provider startup has not completed.
        """
        if not self.ready:
            message = "Catalog is not ready"
            raise RuntimeError(message)
        return ["book", "lamp"]

    async def summary(self) -> dict[str, int]:
        """Count the prepared products.

        Returns
        -------
        dict[str, int]
            Product count.
        """
        return {"products": len(self.names())}


class IDeferredCatalog(IProviderCatalog):
    """Identify the separately registered deferred catalog."""


class DeferredCatalog(ProviderCatalog, IDeferredCatalog):
    """Implement the deferred catalog with the same preparation."""


class ProviderOperation:
    """Store state belonging to one command scope."""

    def __init__(self) -> None:
        """Initialize the operation label.

        Returns
        -------
        None
            Store the initial service state.
        """
        self.label = "provider-command"
```

Replace the generated `app/providers/docs_catalog_provider.py` with:

```python
"""Register and prepare the application catalog."""

from app.services.provider_catalog import (
    IProviderCatalog,
    ProviderCatalog,
    ProviderOperation,
)
from orionis.container.providers import ServiceProvider


class DocsCatalogProvider(ServiceProvider):
    """Provide a shared catalog and command-local state."""

    def register(self) -> None:
        """Declare bindings without asynchronous work.

        Returns
        -------
        None
            Register bindings on the existing application.
        """
        self.app.singleton(
            IProviderCatalog, ProviderCatalog, alias="docs.provider.catalog",
        )
        self.app.scoped(None, ProviderOperation)

    async def boot(self) -> None:
        """Prepare the registered singleton before handlers run.

        Returns
        -------
        None
            Complete provider initialization before resolution continues.
        """
        catalog = await self.app.make(IProviderCatalog)
        await catalog.prepare()
```

Both `IProviderCatalog` and `"docs.provider.catalog"` resolve the same singleton. `ProviderOperation` is cached separately in each active scope. Keep injectable types imported at runtime.

Save `app/console/commands/docs_provider_catalog_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Read a catalog through the existing application's CLI."""

from app.services.provider_catalog import IProviderCatalog
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class DocsProviderCatalogCommand(BaseCommand):
    """Verify provider readiness and contract injection."""

    signature: str = "docs:provider-catalog"
    description: str = "Read the provider catalog."
    timestamps: bool = False

    async def handle(self, app: IApplication, catalog: IProviderCatalog) -> int:
        """Read the prepared singleton injected by the command runtime.

        Parameters
        ----------
        app : IApplication
            Current application supplied by dependency injection.
        catalog : IProviderCatalog
            Catalog prepared by the eager provider.

        Returns
        -------
        int
            Zero after verifying the binding.
        """
        assert app.areProvidersBooted
        assert catalog is await app.make("docs.provider.catalog")
        self.writeLine(", ".join(catalog.names()))
        return 0
```

```shell
uv run --no-sync orionis docs:provider-catalog
```

Expected output: `book, lamp`, exit status `0`. The command uses the application's existing bootstrap, command discovery and provider startup.

<a id="provider-registration"></a>

## Discovery and registration in `bootstrap/app.py`

The default `app_providers` path is `app/providers`. Discovery registers concrete `ServiceProvider` subclasses **defined in each discovered module**; imported or reexported classes are skipped there. With that default, saving the modules above is enough.

If the application uses another provider directory, extend its existing registration before its existing `app.create()`. Import `DocsCatalogProvider` from `app.providers.docs_catalog_provider`, then add `DocsCatalogProvider,` to the current `app.withProviders(...)` arguments. Preserve `AppServiceProvider` and every existing provider, routing, middleware and lifespan registration.

`withProviders(*providers: type[IServiceProvider]) -> Self` accepts classes, returns the application and rejects instances or incompatible classes with `TypeError`. An eager class is identified by module and name; repeating it repositions its metadata instead of creating a duplicate entry.

Adapt the existing declarations in `bootstrap/app.py` before its final creation step. Keep the routes and options already used by the project.

```python
from app.providers.docs_catalog_provider import DocsCatalogProvider


def configure_catalog(app):
    app.withProviders(DocsCatalogProvider)
    return app.create()
```

<a id="provider-order"></a>

## Actual order and concurrent initialization

Metadata insertion prepends eager providers: `withProviders(FirstProvider, SecondProvider)` initially places `SecondProvider` first. Discovery sorts module names and can reposition classes; core providers are added with priority. Treat the argument list as registration, not a dependency ordering API.

Each eager `register()` runs once on creation. Pending asynchronous hooks are awaited sequentially in the resulting registry order. Concurrent startup shares a startup lock. A hook is removed only after success; failure or cancellation leaves it pending for retry. Make initialization safe to retry and avoid cyclic startup dependencies.

<a id="provider-deferred"></a>

## Deferred providers

A deferred provider postpones its construction, registration and startup until a published key needs resolution. It still participates in metadata discovery. This second provider uses distinct keys and can coexist with the eager example.

```shell
uv run --no-sync orionis make:provider docs_deferred_catalog --deferred
```

Replace `app/providers/docs_deferred_catalog_provider.py` with:

```python
"""Register a catalog only when its published key is resolved."""

from app.services.provider_catalog import DeferredCatalog, IDeferredCatalog
from orionis.container.providers import DeferrableProvider, ServiceProvider


class DocsDeferredCatalogProvider(ServiceProvider, DeferrableProvider):
    """Defer the second catalog until a consumer requests it."""

    @classmethod
    def provides(cls) -> list[type | str]:
        """List every key that can activate this provider.

        Returns
        -------
        list[type | str]
            Contract and alias advertised during bootstrap.
        """
        return [IDeferredCatalog, "docs.provider.deferred"]

    def register(self) -> None:
        """Declare a binding that survives the activating command scope.

        Returns
        -------
        None
            Register bindings on the existing application.
        """
        self.app.singleton(
            IDeferredCatalog, DeferredCatalog, alias="docs.provider.deferred",
        )

    async def boot(self) -> None:
        """Prepare the catalog before external resolution returns.

        Returns
        -------
        None
            Complete provider initialization before resolution continues.
        """
        catalog = await self.app.make(IDeferredCatalog)
        await catalog.prepare()
```

Save `app/console/commands/docs_provider_deferred_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Exercise concurrent resolution of a deferred provider."""

import asyncio

from app.services.provider_catalog import IDeferredCatalog
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class DocsProviderDeferredCommand(BaseCommand):
    """Resolve both advertised keys through the running application."""

    signature: str = "docs:provider-deferred"
    description: str = "Resolve the deferred catalog."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Await deferred startup through independent concurrent resolvers.

        Parameters
        ----------
        app : IApplication
            Current application supplied by dependency injection.

        Returns
        -------
        int
            Zero after verifying one ready singleton.
        """
        assert app.areProvidersBooted
        before = app.bound("docs.provider.deferred")
        first, second = await asyncio.gather(
            app.make(IDeferredCatalog), app.make("docs.provider.deferred"),
        )
        assert first is second
        assert first.ready
        self.writeLine(f"bound before resolution: {before}")
        self.writeLine(", ".join(first.names()))
        return 0
```

```shell
uv run --no-sync orionis docs:provider-deferred
```

In a fresh CLI process with no other consumer of this catalog, output is `bound before resolution: False`, then `book, lamp`; exit status `0`. `bound()` only inspects installed bindings and scope entries. It does not activate the provider. An injected deferred dependency can activate it before `handle()` begins, which is why this command resolves it explicitly.

<a id="provider-provides"></a>

### `provides()` and its limits

Return every triggering class and alias in `list[type | str]`. Classes become module-and-class identifiers; strings stay unchanged. Invalid entry types raise `TypeError`; the base method raises `NotImplementedError`. An empty list or an omitted alias cannot activate loading for that key. The framework validates entry types, not agreement with `register()`; an advertised alias never bound still ends in `ValueError`.

`provides()` runs during registry construction, even when the service is never used. Keep it free of initialization and service reads. Assign each deferred key to one provider: later metadata for the same key replaces the earlier entry. A binding already present can satisfy resolution before deferred activation.

```python
from app.providers.docs_deferred_catalog_provider import DocsDeferredCatalogProvider

print(DocsDeferredCatalogProvider.provides())
```

### What happens on the first resolution

1. Resolution encounters an advertised key without a satisfying binding.
2. The container imports and constructs the provider through `build()`.
3. It calls synchronous `register()` and retains that provider instance.
4. It awaits asynchronous `boot()` before an independent resolver receives the service.
5. It marks the entire provider complete, including all its advertised keys.

Concurrent independent resolutions of different keys share the provider lock and wait for initialization. The hook itself can resolve its registered services without waiting on itself; those services can still be unprepared **inside that hook**. Keep child work that needs readiness outside the startup chain until the hook completes.

If `boot()` fails or is cancelled after registration succeeds, the caller fails and later resolution retries the hook using the same provider and bindings. A failing `register()` does not roll back bindings already published. Deferred activation can happen inside a command/request scope: `instance()` then writes locally and rejects aliases. Use class bindings for services that must remain available after that scope closes, as above.

<a id="provider-cache"></a>

## Providers and bootstrap cache

[Compiled bootstrap metadata](/en/application/paths-and-caching) stores provider module/class identifiers, not service instances, connections or startup results. A valid snapshot can skip discovery, and `withProviders()` does not change a loaded compiled registry. Each process still creates its own services and runs required hooks. Keep provider files and bootstrap changes within the application's invalidation paths; use its normal cache rebuild procedure after registration changes.

## Errors to check

| Symptom | Check |
| --- | --- |
| Provider is absent | Configured `app_providers`, concrete class, module ownership and cached metadata. |
| Hook reports missing arguments | Keep the standard constructor and parameterless hooks; resolve services inside `boot()`. |
| Catalog is not ready | Let CLI/HTTP startup finish; `isBooted` alone only confirms creation. |
| Deferred key is unknown | Match `provides()` to `register()`, including aliases. |
| Binding already exists | Inspect ownership; use `override=True` only for an intentional replacement. |

Continue with [facade dispatch](/en/application/container/facades) and [scope lifetime](/en/application/container/scopes-and-concurrency).
