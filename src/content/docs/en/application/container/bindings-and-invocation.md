---
title: "Registering and invoking services"
description: "Container registration and resolution reference: instances, lifetimes, aliases, construction, functions and methods with dependency injection."
editUrl: true
lastUpdated: false
---

The application implements `IContainer`. Register services through `self.app` in `ServiceProvider.register()` and receive the same application as `app: IApplication` in components that require explicit resolution. Ordinary actions can request their services directly through type annotations.

## Prepare the example services

Save the following classes and functions as `app/services/container_examples.py`. The examples on this page refer to that module:

```python
"""Define the container examples module."""

from abc import ABC, abstractmethod


class ICatalog(ABC):
    """Define the product catalog contract."""

    @abstractmethod
    def names(self) -> list[str]:
        """Return the available product names.

        Returns
        -------
        list[str]
            Product names in their display order.

        Raises
        ------
        NotImplementedError
            Require a concrete implementation of this contract.
        """
        raise NotImplementedError


class Catalog(ICatalog):
    """Provide the local product catalog."""

    def names(self) -> list[str]:
        """Return the available product names.

        Returns
        -------
        list[str]
            Product names in their display order.
        """
        return ["Notebook", "Pencil"]


class CatalogPresenter:
    """Format the catalog supplied through constructor injection."""

    def __init__(self, catalog: ICatalog) -> None:
        """Initialize the service with its dependencies.

        Parameters
        ----------
        catalog : ICatalog
            Catalog implementation supplied explicitly or by injection.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self._catalog = catalog

    def render(self, prefix: str = "Products") -> str:
        """Return a formatted product list.

        Parameters
        ----------
        prefix : str
            Heading to prepend to the product list.

        Returns
        -------
        str
            Heading and comma-separated product names.
        """
        return f"{prefix}: {', '.join(self._catalog.names())}"


def render_catalog(catalog: ICatalog, *, prefix: str = "Products") -> str:
    """Return product names through an injected catalog.

    Parameters
    ----------
    catalog : ICatalog
        Catalog implementation supplied explicitly or by injection.
    prefix : str
        Heading to prepend to the product list.

    Returns
    -------
    str
        Heading and comma-separated product names.
    """
    return f"{prefix}: {', '.join(catalog.names())}"


async def create_catalog() -> Catalog:
    """Create an initialized catalog asynchronously.

    Returns
    -------
    Catalog
        Initialized catalog ready for registration.
    """
    return Catalog()
```

A provider publishes the contract and additional lifetimes used below:

Save as `app/providers/container_examples_provider.py`:

```python
"""Define the container examples provider module."""

from app.services.container_examples import Catalog, CatalogPresenter, ICatalog
from orionis.container.providers import ServiceProvider


class CatalogProvider(ServiceProvider):
    """Register the catalog and presenter lifetimes."""

    def register(self) -> None:
        """Register the example service bindings.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self.app.singleton(ICatalog, Catalog, alias="docs.container.catalog")
        self.app.singleton(None, Catalog)
        self.app.transient(None, CatalogPresenter)
```

Under the default `app_providers` path, `app/providers/container_examples_provider.py` is discovered automatically. Keep the existing bootstrap; for customized paths see [Providers and facades](/en/application/container/providers). Also save the work provider below. Run the following commands separately from the application root after saving their modules below: They use the same booted application and return status `0` when their assertions pass.

```shell
uv run orionis docs:container-publish
uv run orionis docs:container-bound
uv run orionis docs:container-make
uv run orionis docs:container-build
uv run orionis docs:container-invoke
uv run orionis docs:container-call
uv run orionis docs:container-explicit
```

## Registration reference

These operations are synchronous and return `True` after successful registration. `abstract` is a required argument: pass `None` to use the service class as its contract.

Adapt the existing declarations in `bootstrap/app.py` before its final creation step. Keep the routes and options already used by the project.

```python
def register_provider(app, provider_type):
    app.withProviders(provider_type)
    return app.create()
```

<a id="container-instance"></a>

### `instance()` — publish an existing object

```text
instance(abstract: type[Any] | None, instance: object, *,
         alias: str | None = None, override: bool = False) -> bool
```

`instance` must be an initialized object; supplying a class raises `TypeError`. With an explicit contract, the object must satisfy `isinstance(object, contract)`.

Outside an active scope it registers an already-created singleton. Inside a scope it publishes the object only there and rejects an `alias`, because aliases are registered globally. `override=True` replaces an entry for the same contract in the corresponding destination.

Save as `app/console/commands/container_publish_command.py`:

```python
"""Define the container publish command module."""

from app.services.container_examples import Catalog, ICatalog
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def publish_for_work(app: IApplication) -> list[str]:
    """Publish a catalog for one owned unit of work.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    list[str]
        Product names read inside the owned scope.
    """
    async with app.beginScope():
        app.instance(ICatalog, Catalog())
        catalog = await app.make(ICatalog)
        return catalog.names()


class PublishCommand(BaseCommand):
    """Run the publish checks through the native console."""

    signature = "docs:container-publish"
    description = "Check container publish behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await publish_for_work(app)
        self.writeLine(str(value))
        return 0
```

Within this scope, resolving `ICatalog` or its registered alias returns the local catalog. On exit, the container can resolve the original singleton again. See [resolution in nested scopes](/en/application/container/scopes-and-concurrency#scope-precedence).

<a id="container-transient"></a>

### `transient()` — create on every resolution

```text
transient(abstract: type[Any] | None, concrete: type[Any], *,
          alias: str | None = None, override: bool = False) -> bool
```

`concrete` must be a class. If you supply `abstract`, it must be a base class of `concrete`. Registration stores the relationship; construction happens through `make()`.

In `CatalogProvider.register()`, choose `self.app.transient(ICatalog, Catalog)` instead of `singleton`. Each resolution receives another `Catalog`; its constructor dependencies retain their own lifetimes.

```python
from app.services.container_examples import Catalog, ICatalog


def register_catalog(app):
    app.transient(ICatalog, Catalog)


async def independent(app):
    return await app.make(ICatalog) is not await app.make(ICatalog)
```

<a id="container-singleton"></a>

### `singleton()` — reuse inside the container

```text
singleton(abstract: type[Any] | None, concrete: type[Any], *,
          alias: str | None = None, override: bool = False) -> bool
```

The first resolution builds and stores the object; subsequent resolutions return the same identity. Explicit constructor values only affect its initial construction. Reuse is local to the container and process, without exchanging objects between workers.

With the provider above, `await app.make(ICatalog)` and `await app.make("docs.container.catalog")` retrieve the same singleton. The additional `Catalog` registration has its own singleton key; using the same concrete class under two contracts does not merge their cached objects.

```python
from app.services.container_examples import Catalog, ICatalog


def register_catalog(app):
    app.singleton(ICatalog, Catalog)


async def shared(app):
    return await app.make(ICatalog) is await app.make(ICatalog)
```

<a id="container-scoped"></a>

### `scoped()` — reuse within a unit of work

```text
scoped(abstract: type[Any] | None, concrete: type[Any], *,
       alias: str | None = None, override: bool = False) -> bool
```

The binding is global, but its instance is created and stored separately in each scope. Resolution requires an active `async with app.beginScope()`; otherwise it raises `RuntimeError`. HTTP requests and Reactor calls already delimit their own scopes.

Save as `app/providers/container_work_provider.py`:

```python
"""Define the container work provider module."""

from orionis.container.providers import ServiceProvider


class WorkState:
    """Keep mutable state for one unit of work."""

    def __init__(self) -> None:
        """Initialize empty state for one unit of work.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self.visited: list[str] = []


class WorkProvider(ServiceProvider):
    """Register state with a scoped lifetime."""

    def register(self) -> None:
        """Register the example service bindings.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self.app.scoped(None, WorkState)
```

The [scope guide](/en/application/container/scopes-and-concurrency) shows how to share `WorkState` within an execution and isolate it from the next.

<a id="container-lifetime"></a>

### `Lifetime`

`orionis.container.enums.lifetimes.Lifetime` contains `TRANSIENT`, `SINGLETON`, and `SCOPED`. The methods above select the value for you. `instance()` does not add a fourth enum member: it stores an existing object globally or in the scope.

### Aliases, contracts and replacements

An alias must be a nonempty `str`. Registration strips leading and trailing whitespace; resolution uses the exact registered key. The alias points to the contract and shares its lifetime.

Duplicate contracts and aliases raise `ValueError` unless `override=True`. Incompatible contracts, invalid classes, or nonstring aliases raise `TypeError`.

Reassigning an existing alias with `override=True` can point it to a different contract. A local instance can shadow a global contract without `override=True` when that scope has no entry yet. Replacing a binding evicts that contract's cached singleton. It does not modify previously returned objects, clear instances in active scopes, or automatically remove previous aliases. Register services during bootstrap; avoid changing bindings while requests are being processed.

<a id="container-bound"></a>

### `bound()` — check a registration

```text
bound(key: type[Any] | str) -> bool
```

Checks the global alias and the contract's presence in the current scope, bindings, or singleton cache. It does not build the service or activate a deferred provider. Therefore, `False` does not mean `make()` will fail: a concrete class can be built automatically, and a deferred provider can register its contract during resolution. Conversely, `bound()` can be `True` for a scoped registration even when no active scope exists to resolve it.

Save as `app/console/commands/container_bound_command.py`:

```python
"""Define the container bound command module."""

from app.services.container_examples import ICatalog
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def catalog_status(app: IApplication) -> dict[str, bool]:
    """Report the installed contract and alias registrations.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    dict[str, bool]
        Whether the contract and alias are installed.
    """
    return {
        "contract": app.bound(ICatalog),
        "alias": app.bound("docs.container.catalog"),
    }


class BoundCommand(BaseCommand):
    """Run the bound checks through the native console."""

    signature = "docs:container-bound"
    description = "Check container bound behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await catalog_status(app)
        self.writeLine(str(value))
        return 0
```

## Resolve, build and invoke

Await these four operations even when the final constructor or function is synchronous.

<a id="container-make"></a>

### `make()` — resolve a contract or alias

```text
async make[T](key: type[T], *args: object, **kwargs: object) -> T
async make(key: str, *args: object, **kwargs: object) -> Any
```

Respects the binding's lifetime. Without a registration, it attempts to activate a deferred provider and, for a concrete class, build it automatically. Independent resolution waits for an activated deferred provider’s `boot()` before returning its service; the provider’s own hook can resolve its registered services. `bound()` alone does not establish readiness. A string identifies an alias; it does not arbitrarily import a class from its module path. An unknown alias raises `ValueError`.

`*args` and `**kwargs` are passed to the constructor when the object needs to be created; they do not reconfigure an already-cached instance.

Save as `app/console/commands/container_make_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Define the container make command module."""

from app.services.container_examples import ICatalog
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def names(app: IApplication) -> list[str]:
    """Return the available product names.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    list[str]
        Product names in their display order.
    """
    catalog = await app.make(ICatalog)
    by_alias = await app.make("docs.container.catalog")
    assert catalog is by_alias
    return catalog.names()


class MakeCommand(BaseCommand):
    """Run the make checks through the native console."""

    signature = "docs:container-make"
    description = "Check container make behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await names(app)
        self.writeLine(str(value))
        return 0
```

The result is the service object. Resolving a callable instance does not execute its `__call__`.

<a id="container-build"></a>

### `build()` — construct a concrete class

```text
async build[T](type_: type[T], *args: object, **kwargs: object) -> T
```

Pass a concrete class. Passing a function or a non-class instance raises `TypeError`. It constructs that class directly with recursive `__init__` injection; it does not substitute the target's contract binding or retrieve its singleton instance. Its dependencies are resolved through `make()`.

Save as `app/console/commands/container_build_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Define the container build command module."""

from app.services.container_examples import Catalog, CatalogPresenter
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def present(app: IApplication) -> str:
    """Build independent presenters with injected dependencies.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    str
        Product list returned by the first presenter.
    """
    shared = await app.make(Catalog)
    assert await app.make(Catalog) is shared
    assert await app.build(Catalog) is not shared
    first = await app.build(CatalogPresenter)
    second = await app.build(CatalogPresenter)
    assert first is not second
    return first.render()


class BuildCommand(BaseCommand):
    """Run the build checks through the native console."""

    signature = "docs:container-build"
    description = "Check container build behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await present(app)
        self.writeLine(str(value))
        return 0
```

`build()` can activate or await a deferred provider before constructing the supplied class, but still constructs that exact class. Reflection rejects abstract or otherwise nonconstructible classes. An exception raised by a constructor propagates to the caller.

<a id="container-invoke"></a>

### `invoke()` — execute a function

```text
async invoke(fn: Callable[..., Any], *args: object,
             **kwargs: object) -> Any
```

Supports inspectable Python functions, asynchronous functions, lambdas, and bound methods. Built-ins, `functools.partial`, and ordinary callable instances are rejected by callable reflection; use a Python wrapper or bound method. Classes and noncallable values raise `TypeError`. Reflection does not accept every object merely because it implements `__call__`; use `call(object, "__call__", ...)` in that case.

Save as `app/console/commands/container_invoke_command.py`:

```python
"""Define the container invoke command module."""

from app.services.container_examples import render_catalog
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def present_function(app: IApplication) -> str:
    """Invoke a function with an explicit display prefix.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    str
        Product list prefixed with Available.
    """
    return await app.invoke(render_catalog, prefix="Available")


class InvokeCommand(BaseCommand):
    """Run the invoke checks through the native console."""

    signature = "docs:container-invoke"
    description = "Check container invoke behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await present_function(app)
        self.writeLine(str(value))
        return 0
```

Returns the function's result. It awaits functions declared with `async def`; a synchronous function runs directly on the current thread, without a thread pool. If a synchronous function returns a coroutine, the result remains that coroutine and must be awaited explicitly.

<a id="container-call"></a>

### `call()` — execute a method

```text
async call(instance: object, method_name: str,
           *args: object, **kwargs: object) -> Any
```

Retrieves the object's attribute, checks that it is callable, and executes it with the same injection rules as `invoke()`. A missing method raises `AttributeError`; a noncallable attribute raises `TypeError`.

Save as `app/console/commands/container_call_command.py`:

```python
"""Define the container call command module."""

from app.services.container_examples import CatalogPresenter
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def present_method(app: IApplication) -> str:
    """Invoke a method on an existing presenter.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    str
        Product list prefixed with Available.
    """
    presenter = await app.build(CatalogPresenter)
    return await app.call(presenter, "render", prefix="Available")


class CallCommand(BaseCommand):
    """Run the call checks through the native console."""

    signature = "docs:container-call"
    description = "Check container call behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await present_method(app)
        self.writeLine(str(value))
        return 0
```

An invokable controller uses the same mechanism with `"__call__"`. Instance, static, and class methods retain their normal Python descriptor behavior.

## Classes, functions and factories

`transient()`, `singleton()`, and `scoped()` register classes, not factories. To create a service through a function, execute it with `invoke()` and publish its initialized result:

Save as `app/services/container_factory_provider.py`:

```python
"""Define the container factory provider module."""

from app.services.container_examples import ICatalog, create_catalog
from orionis.container.providers import ServiceProvider


class FactoryCatalogProvider(ServiceProvider):
    """Publish a catalog created by an asynchronous factory."""

    def register(self) -> None:
        """Leave catalog publication to the asynchronous boot hook.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """

    async def boot(self) -> None:
        """Create and publish the initialized catalog.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        catalog = await self.app.invoke(create_catalog)
        self.app.instance(ICatalog, catalog)
```

This alternative lives outside provider discovery so the examples can compare its hook safely. To select it for normal startup, remove `app/providers/container_examples_provider.py`, import `FactoryCatalogProvider` from `app.services.container_factory_provider`, and add that class to the existing `app.withProviders(...)` call before `app.create()`. This alternative replaces the first provider; do not register both for the same contract. When run outside a scope, `instance()` publishes the object globally. Do not pass an unawaited coroutine to `instance()`: ordinary container resolution does not turn that object into the factory's result.

For a synchronous factory, `await app.invoke(factory)` returns its immediate result. For an `async def` factory, it awaits the function and returns the final result. Resource creation and cleanup remain the responsibility of the service or [application hooks](/en/application).

<a id="container-arguments"></a>

## How parameters are resolved

The container walks the parameters in declaration order and applies these rules to omitted values:

1. Preserve an explicit positional value or matching keyword, including `None`.
2. For a missing parameter, activate the corresponding deferred provider.
3. For a schema parameter, validate the active HTTP `Request` data.
4. Resolve a binding using the parameter's recognized type.
5. Use its default value or build a concrete class automatically; raise an error if resolution is impossible.

Keyword-only parameters participate in injection. Remaining `*args` and `**kwargs` values are forwarded to the callable; variadic parameters do not generate dependencies themselves.

Parameters before `/` can only receive an explicit positional value. For example, if `def load(limit: int = 3, /, **options)` receives `await app.invoke(load, limit=9)`, the function sees the default `limit=3` and `options={"limit": 9}` when no `int` binding is registered. Without `**options`, Python raises `TypeError` for the unexpected keyword.

Save as `app/console/commands/container_explicit_command.py`:

```python
"""Define the container explicit command module."""

from app.services.container_examples import Catalog, CatalogPresenter
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def explicit_values(app: IApplication) -> str:
    """Build a presenter with an explicitly supplied catalog.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    str
        Product list produced with the supplied catalog.
    """
    custom = Catalog()
    presenter = await app.build(CatalogPresenter, catalog=custom)
    return await app.call(presenter, "render", prefix="Selected")


class ExplicitCommand(BaseCommand):
    """Run the explicit checks through the native console."""

    signature = "docs:container-explicit"
    description = "Check container explicit behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await explicit_values(app)
        self.writeLine(str(value))
        return 0
```

The explicit object takes precedence over a binding and skips resolution of that parameter, including activation of its deferred provider. Annotations do not automatically convert or validate explicitly supplied values.

```python
def load(limit: int = 3, /, **options):
    return limit, options


async def inspect_forwarding(app):
    return await app.invoke(load, limit=9)
```

### Types, defaults and forward references

A required parameter such as `limit: int` needs an explicit value or a suitable registration; the container does not invent an integer. Use `limit: int = 20` for an ordinary default.

When a default exists, metadata uses that value's type. Consequently, `service: ICatalog | None = None` is not a request to inject `ICatalog`: it normally remains `None`. For mandatory injection, declare `service: ICatalog` without a default. A registration for the default's recognized type can take precedence over its default value.

Import the necessary classes at runtime. Resolvable module-level forward references are recognized, and constructors also handle references to their own class. An unavailable name raises `TypeError` during injection; importing only under `TYPE_CHECKING` does not provide the class at runtime.

### HTTP payloads and other entry points

In the general container, a missing schema parameter reads `Request.data()` and performs asynchronous validation. It needs the `Request` published by the HTTP flow in the active scope. An explicitly supplied schema skips that read.

MCP, Realtime, and other components can prepare their own arguments before invoking the container. Do not assume an HTTP request exists in a command or worker. See [Schemas and validation](/en/validation), [Controllers](/en/http/controllers), [MCP](/en/mcp), and [Console](/en/console) for their specific rules.

```python
async def read_label(request):
    body = await request.data()
    return body.get("label")
```

<a id="container-errors"></a>

## Resolution errors

| Situation | Result |
|---|---|
| Duplicate contract or alias without `override=True`. | `ValueError`. |
| Class or object incompatible with its contract; invalid target. | `TypeError` or reflection rejection for nonconstructible classes. |
| Unknown alias. | `ValueError`. |
| Required parameter that cannot be resolved. | `TypeError`. |
| Scoped binding without a scope, or publication into a closed scope. | `RuntimeError`. |
| Missing method or noncallable attribute. | `AttributeError` or `TypeError`, respectively. |
| Circular dependencies. | `CircularDependencyException`. |
| Constructor, function, validation, or provider failure. | The corresponding exception propagates. |

Import `CircularDependencyException` from `orionis.container.exceptions`. The container detects construction cycles in the task's context and restores that state even when resolution fails. It does not itself convert these exceptions into HTTP responses or CLI exit codes; the invoking flow handles that.

Save the application-aware tests below as `tests/container_docs/test_container_examples.py`:

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Check container examples through the application's native test runner."""

from app.services.container_examples import (
    Catalog,
    CatalogPresenter,
    ICatalog,
    create_catalog,
    render_catalog,
)
from app.services.container_factory_provider import FactoryCatalogProvider
from typing import TYPE_CHECKING
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


if TYPE_CHECKING:
    from orionis.container.contracts.container import IContainer


class TestContainerExamples(TestCase):
    """Verify registration, explicit arguments, and native injection."""

    async def testApplicationIdentity(self, app: IApplication) -> None:
        """Use the injected application through its container interface.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Check identity and the singleton's alias.
        """
        container: IContainer = app
        self.assertIs(app, container)
        self.assertIs(
            await app.make(ICatalog), await container.make("docs.container.catalog"),
        )
        shared = await app.make(Catalog)
        self.assertIs(await app.make(Catalog), shared)
        self.assertIsNot(await app.build(Catalog), shared)
        self.assertIsNot(
            await app.make(CatalogPresenter), await app.make(CatalogPresenter),
        )

    async def testInvocationAndFactories(self, app: IApplication) -> None:
        """Invoke functions, methods, and an asynchronous factory.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Check values and reject unsupported targets.
        """
        presenter = await app.build(CatalogPresenter, catalog=Catalog())
        expected = "Available: Notebook, Pencil"
        self.assertEqual(await app.invoke(render_catalog, prefix="Available"), expected)
        self.assertEqual(
            await app.call(presenter, "render", prefix="Available"), expected,
        )
        created = await app.invoke(create_catalog)
        self.assertIsInstance(created, Catalog)
        async with app.beginScope():
            app.instance(ICatalog, created)
            self.assertIs(await app.make("docs.container.catalog"), created)
            with self.assertRaises(ValueError):
                app.instance(ICatalog, Catalog())
            replacement = Catalog()
            app.instance(ICatalog, replacement, override=True)
            self.assertIs(await app.make(ICatalog), replacement)
            with self.assertRaises(ValueError):
                app.instance(ICatalog, Catalog(), alias="docs.container.local")
        with self.assertRaises(ValueError):
            await app.make("docs.container.missing")
        with self.assertRaises(TypeError):
            await app.invoke(len, [1])

    async def testAlternativeFactoryHook(self, app: IApplication) -> None:
        """Exercise the alternative hook inside a test-owned scope.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Verify factory output without replacing global registrations.
        """
        original = await app.make(ICatalog)
        async with app.beginScope():
            provider = FactoryCatalogProvider(app)
            provider.register()
            await provider.boot()
            current = await app.make(ICatalog)
            self.assertIsInstance(current, Catalog)
            self.assertIsNot(current, original)
        self.assertIs(await app.make(ICatalog), original)
```

Run `uv run orionis tests --start-dir=tests/container_docs/test_container_examples.py --no-panel`. These checks use the native runner and existing application; the alternative factory hook is exercised only in a test-owned scope.

<a id="container-binding"></a>

## Binding metadata

`orionis.container.entities.binding.Binding` is an immutable entity with keyword-only arguments:

```text
Binding(*, contract: type | None = None, concrete: type | None = None,
        instance: object | None = None, lifetime: Lifetime = Lifetime.TRANSIENT,
        alias: str | None = None)
```

Describes the contract, implementation, optional instance field, lifetime, and alias. It validates that `lifetime` is a `Lifetime` member, otherwise raising `TypeError`. Registration also checks class and object compatibility. Creating a `Binding` directly does not register it in the application; use the public registration methods.

```python
from orionis.container.entities.binding import Binding
from app.services.container_examples import Catalog, ICatalog

metadata = Binding(contract=ICatalog, concrete=Catalog, alias="reports.catalog")
print(metadata.alias, metadata.lifetime)
```

<a id="container-invocation-plan"></a>

## Invocation plans

Plans avoid repeated signature analysis. They are in-memory metadata and do not store controllers or their dependencies. A warmed plan still checks current bindings during resolution.

The utilities in `orionis.container.entities.invocation` can help when integrating a new dispatcher:

| Utility | Signature and result |
|---|---|
| `InvocationPlan` | `InvocationPlan(arguments: tuple[Argument, ...], is_async: bool)`: immutable dataclass containing ordered parameters and coroutine metadata. |
| `callable_plan()` | `callable_plan(target: Callable) -> InvocationPlan`: analyzes a function or method without retaining a bound receiver. |
| `constructor_plan()` | `constructor_plan(target: type, constructor: object) -> InvocationPlan`: analyzes and validates the class and constructor. |
| `warm_controller_plan()` | `warm_controller_plan(target: type, method_name: str) -> None`: prepares ordinary constructor and action descriptors without creating a controller. |

`InvocationPlan.has_keyword_only` is a computed read-only field, not a constructor parameter. The container uses this cached shape for positional calls while continuing to resolve current transient, singleton and scoped bindings. Callable or constructor replacements select new metadata. Use [`@threaded`](/en/utilities/helpers/concurrency) to opt a blocking synchronous callable into worker execution; signature caching alone does not move work off the event loop.

Plan caches are limited to 1,024 entries per cached function. Custom descriptors remain lazy. These utilities propagate signature or reflection errors and do not execute the action. Use `build()`, `invoke()`, and `call()` to construct or invoke application services.

Continue with [Providers and facades](/en/application/container/providers) and [Scopes, isolation and concurrency](/en/application/container/scopes-and-concurrency).

```python
from orionis.container.entities.invocation import (
    InvocationPlan,
    callable_plan,
    constructor_plan,
    warm_controller_plan,
)


class ReportController:
    def __init__(self, limit: int = 10):
        self.limit = limit

    async def show(self, label: str):
        return label, self.limit


warm_controller_plan(ReportController, "show")
init = constructor_plan(ReportController, ReportController.__init__)
action = callable_plan(ReportController.show)
snapshot = InvocationPlan(arguments=action.arguments, is_async=action.is_async)
print(len(init.arguments), snapshot.is_async, snapshot.has_keyword_only)
```
