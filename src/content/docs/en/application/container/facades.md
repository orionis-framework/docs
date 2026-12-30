---
title: "Synchronous and asynchronous facades"
description: "Expose container services through facades, understand sync and async dispatch and preserve scope isolation."
editUrl: true
lastUpdated: false
---

A facade forwards class-level calls to a service in the **current application**. Its accessor selects the contract or alias; the service still owns its methods and state. Injection declares dependencies in a consumer's signature; a facade accesses the same binding without adding that parameter. Both honor the binding's lifetime unless you explicitly pin a facade instance.

Framework facades are imported from `orionis.support.facades`. Follow each component's documented calling convention: some framework providers pin their process services. Use the general rules below for your own facades; do not unpin framework facades to experiment.

## Create a facade

First complete the [provider catalog example](/en/application/container/providers#complete-example-contract-implementation-and-consumer): it supplies `app/services/provider_catalog.py` and `DocsCatalogProvider` in the existing application. Keep its bootstrap and registrations. The facade generator requires a name and an accessor:

```shell
uv run --no-sync orionis make:facade docs_provider_catalog --accessor docs.provider.catalog
```

<a id="facade-generator"></a>

| Input | Behavior |
| --- | --- |
| `name` | Required; accepts relative subdirectories and underscore-separated words. |
| `--accessor`, `-a` | Required string key registered by a provider. |
| `--contract` | Optional qualified service class, such as `app.services.provider_catalog.ProviderCatalog`; generates typed method signatures, including inherited methods and overloads. |
| `-h`, `--help` | Display help. |

This creates `app/facades/docs_provider_catalog.py` and `.pyi`, declaring `DocsProviderCatalog`. The stub is for completion and type analysis; it does not register or execute the service. Without `--contract`, add the service's method signatures yourself when needed. The generator creates directories, rejects unsafe paths and never overwrites files. It writes `.py` first; if creating `.pyi` raises `OSError`, `TypeError` or `ValueError`, it removes that newly created `.py` and propagates the failure. Existing files are preserved. There is no `--force`.

<a id="facade-accessor"></a>

## Choose the accessor and register the service

Replace `app/facades/docs_provider_catalog.py` with this complete implementation:

```python
"""Expose the application's catalog through its registered alias."""

from orionis.container.facades import Facade


class DocsProviderCatalog(Facade):
    """Forward calls to the provider catalog."""

    @classmethod
    def getFacadeAccessor(cls) -> str:
        """Return the alias registered by DocsCatalogProvider.

        Returns
        -------
        str
            Catalog binding alias.
        """
        return "docs.provider.catalog"
```

`getFacadeAccessor()` may return a class contract or a registered string alias. It must match the provider binding. This accessor selects the singleton registered as `"docs.provider.catalog"`; it does not create a binding. The normal CLI startup prepares the catalog before the command below runs.

<a id="facade-dispatch"></a>
<a id="facade-meta"></a>

## When to use `await`

| Access | Synchronous service method | Asynchronous service method | Plain attribute |
| --- | --- | --- | --- |
| Ordinary unpinned `Facade` | `await MyFacade.names()` | `await MyFacade.summary()` | `await MyFacade.ready()` |
| Pinned `Facade` | `MyFacade.names()` | `await MyFacade.summary()` | `MyFacade.ready` |
| `ScopedFacade` | `MyFacade.names()` | `await MyFacade.asyncMethod()` | `MyFacade.value` |

### Pinned facade: preserve the service API

`await MyFacade.pin()` resolves and retains one instance on that facade class. Forwarded members then behave like direct instance access. Pin only a deliberately shared process service after its required initialization. Pinning a transient retains one resolution; pinning a scoped service lets it escape the scope. Keep scoped state on a `ScopedFacade` instead.

In the application provider, use an asynchronous hook for pinning.

```python
from app.facades.docs_provider_catalog import DocsProviderCatalog


async def boot(self):
    await DocsProviderCatalog.pin()
```

### Unpinned facade: resolve when awaiting the call

Building `MyFacade.names()` produces a deferred dispatcher; service resolution happens when awaited or entered as an async context manager. Each dispatch resolves through the application again. Singleton and scope caches belong to the container; the dispatcher does not cache service instances. A transient binding therefore produces fresh instances across separate calls.

The metaclass caches dispatch functions for up to 1,024 facade-class/member pairs. That cache does not make the service a singleton. Missing Python protocol names such as `__wrapped__` raise `AttributeError`.

### Attributes and context managers

An unpinned plain attribute uses callable syntax, such as `await DocsProviderCatalog.ready()`. Once pinned, read it directly as `DocsProviderCatalog.ready`.

For a method that **directly returns** an async context manager, the unpinned dispatcher supports `async with MyFacade.openReport() as resource:`. A factory decorated by `@asynccontextmanager` has that shape. This path enters the returned manager directly; it does not first await a coroutine that would return a manager. After pinning, follow the service's own context-manager API.

<a id="facade-resolve"></a>

## `resolve()`: obtain the container instance

`await MyFacade.resolve(*args, **kwargs)` calls the current application's `make(accessor, *args, **kwargs)` **each time, even while pinned**. It returns the service, not the facade. Resolution requires a created application and raises `RuntimeError` otherwise. The creation guard does not await eager provider startup; rely on the CLI/HTTP lifecycle or the host's completed startup when initialization matters. Deferred resolution waits for its provider's initialization as described in [providers](/en/application/container/providers#provider-deferred).

```python
from app.facades.docs_provider_catalog import DocsProviderCatalog


async def catalog_names():
    catalog = await DocsProviderCatalog.resolve()
    return catalog.names()
```

<a id="facade-pin"></a>

## `pin()`: retain a process instance

The command below temporarily pins only the custom catalog facade and restores it in `finally`. A provider can pin its own singleton during asynchronous `boot()` if all consumers need direct access; preparing that service remains the provider's responsibility.

```python
from app.facades.docs_provider_catalog import DocsProviderCatalog


async def start_catalog():
    await DocsProviderCatalog.pin()
    return DocsProviderCatalog.names()
```

<a id="facade-unpin"></a>

## `unpin()`: return to deferred dispatch

`MyFacade.unpin()` is synchronous and clears the facade's retained reference. It does not remove the container binding, evict its singleton cache or close the service. Later forwarded calls use deferred resolution again. It is safe to repeat for an already unpinned ordinary facade.

```python
from app.facades.docs_provider_catalog import DocsProviderCatalog


async def release_catalog():
    DocsProviderCatalog.unpin()
    return await DocsProviderCatalog.names()
```

<a id="scoped-facade"></a>
<a id="scoped-facade-meta"></a>

## Scope facades: `ScopedFacade`

`ScopedFacade` reads an instance **already published** under its exact accessor key in the current active scope. It does not call `make()` or search global aliases for you. The catalog provider registered `ProviderOperation` as scoped; materialize it inside the command's existing scope before facade access.

Save `app/facades/docs_provider_operation.py`:

```python
"""Read the state already materialized in the command scope."""

from app.services.provider_catalog import ProviderOperation
from orionis.container.facades.facade import ScopedFacade


class DocsProviderOperation(ScopedFacade):
    """Expose the current command's operation state."""

    @classmethod
    def getFacadeAccessor(cls) -> type[ProviderOperation]:
        """Return the exact key stored in the current scope.

        Returns
        -------
        type[ProviderOperation]
            Scoped binding contract.
        """
        return ProviderOperation
```

Save `app/console/commands/docs_provider_facades_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Compare unpinned, pinned and scoped custom facades."""

from app.facades.docs_provider_catalog import DocsProviderCatalog
from app.facades.docs_provider_operation import DocsProviderOperation
from app.services.provider_catalog import IProviderCatalog, ProviderOperation
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class DocsProviderFacadesCommand(BaseCommand):
    """Use custom facades inside the existing CLI scope."""

    signature: str = "docs:provider-facades"
    description: str = "Check custom facade dispatch."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Observe each access pattern without changing framework facades.

        Parameters
        ----------
        app : IApplication
            Current application supplied by dependency injection.

        Returns
        -------
        int
            Zero after the facade assertions pass.
        """
        catalog = await app.make(IProviderCatalog)
        assert await DocsProviderCatalog.resolve() is catalog
        assert await DocsProviderCatalog.names() == ["book", "lamp"]
        assert await DocsProviderCatalog.ready() is True
        assert await DocsProviderCatalog.summary() == {"products": 2}
        try:
            await DocsProviderCatalog.pin()
            assert DocsProviderCatalog.names() == ["book", "lamp"]
            assert DocsProviderCatalog.ready is True
            assert await DocsProviderCatalog.summary() == {"products": 2}
            assert await DocsProviderCatalog.resolve() is catalog
        finally:
            DocsProviderCatalog.unpin()
        operation = await app.make(ProviderOperation)
        assert DocsProviderOperation.scopedInstance() is operation
        assert await DocsProviderOperation.resolve() is operation
        self.writeLine(DocsProviderOperation.label)
        self.writeLine(", ".join(await DocsProviderCatalog.names()))
        return 0
```

```shell
uv run --no-sync orionis docs:provider-facades
```

Expected output: `provider-command`, then `book, lamp`; exit status `0`. Command discovery runs this handler on the current application and opens its scope. The explicit `app.make(ProviderOperation)` populates that scope's cache. A declaration with `scoped()` alone would not publish a ready instance for the facade.

After the scope closes, facade access raises `RuntimeError`. An asynchronous child may inherit that same scope reference, but closing its owner also makes it unavailable to the child. Finish child tasks before the scope ends; scope exit does not close arbitrary service resources or take ownership of externally supplied tasks.

```python
def register_scoped_service(app, contract, implementation):
    app.scoped(contract, implementation)
```

<a id="scoped-facade-instance"></a>

### `ScopedFacade` API

| Method | Behavior |
| --- | --- |
| `scopedInstance()` | Return the service directly; raise `RuntimeError` without an active scope and non-null entry. |
| `await resolve(*args, **kwargs)` | Return `scopedInstance()`; arguments are ignored, nothing is constructed. |
| `await pin()` | Validate that the scoped instance exists; retain no global reference. |
| `unpin()` | Leave lifetime and entries with the scope. |

Forwarded attributes are returned directly from the local service: consume synchronous results directly and await asynchronous methods. This behavior needs no pinning.

## Choose an access pattern

- Use contract injection for explicit dependencies and container-managed construction.
- Use an unpinned facade when the consumer can await resolution according to the binding.
- Pin a custom facade only for a deliberately shared process instance.
- Use `ScopedFacade` for state already materialized in the active scope.

See [bindings and invocation](/en/application/container/bindings-and-invocation) and [scopes and concurrency](/en/application/container/scopes-and-concurrency).
