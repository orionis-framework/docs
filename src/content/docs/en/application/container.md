---
title: "Service container"
description: "Contracts, constructor and method injection, lifetimes, and service resolution through the existing Orionis application."
editUrl: true
lastUpdated: false
---

The container builds application objects and connects their dependencies. A controller can request a service through a type annotation; a provider registers the implementation of that contract and how long its instances should be reused.

`Application` extends `Container`, and `IApplication` extends `IContainer`. Receiving `app: IApplication` gives you both application features and the bindings registered by its providers. Ordinary application code uses this existing instance.

The native application registers `IApplication`. If a helper accepts `IContainer`, pass that application to it, or use `container: IContainer = app` for a narrower local annotation. The inherited interface does not create an automatic registration for `IContainer`.

## From contract to consumer

Save this example as `app/services/container_greetings.py`:

```python
"""Define the greeting contract and its consumer."""

from abc import ABC, abstractmethod


class IGreeter(ABC):
    """Define the greeting contract."""

    @abstractmethod
    def greet(self, name: str) -> str:
        """Return a greeting for the supplied name.

        Parameters
        ----------
        name : str
            Name to include in the greeting.

        Returns
        -------
        str
            Greeting containing the supplied name.

        Raises
        ------
        NotImplementedError
            Require a concrete implementation of this contract.
        """
        raise NotImplementedError


class Greeter(IGreeter):
    """Produce greetings for the example consumer."""

    def greet(self, name: str) -> str:
        """Return a greeting for the supplied name.

        Parameters
        ----------
        name : str
            Name to include in the greeting.

        Returns
        -------
        str
            Greeting containing the supplied name.
        """
        return f"Hello, {name}!"


class WelcomeService:
    """Compose a message using the injected greeting contract."""

    def __init__(self, greeter: IGreeter) -> None:
        """Initialize the service with its dependencies.

        Parameters
        ----------
        greeter : IGreeter
            Greeting implementation resolved from its contract.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self._greeter = greeter

    def message(self, name: str) -> str:
        """Return the greeting produced by the registered service.

        Parameters
        ----------
        name : str
            Name to include in the greeting.

        Returns
        -------
        str
            Message returned by the greeting service.
        """
        return self._greeter.greet(name)
```

Register the implementation in `app/providers/container_greeting_provider.py`:

```python
"""Register the greeting service in the existing application."""

from app.services.container_greetings import Greeter, IGreeter
from orionis.container.providers import ServiceProvider


class GreetingProvider(ServiceProvider):
    """Register the greeting contract as a singleton."""

    def register(self) -> None:
        """Register the example service bindings.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self.app.singleton(IGreeter, Greeter)
```

Configure or discover this provider as described in the [provider guide](/en/application/container/providers). Save the consumer below as `app/console/commands/container_greet_command.py`. It receives its service through the existing application:

```python
"""Print a greeting through the native application console."""

from app.services.container_greetings import WelcomeService
from orionis.console.base import BaseCommand


class ContainerGreetCommand(BaseCommand):
    """Print a greeting using an automatically constructed consumer."""

    signature = "docs:container-greet"
    description = "Check constructor injection."
    timestamps = False

    async def handle(self, welcome: WelcomeService) -> int:
        """Print the greeting returned by the injected service.

        Parameters
        ----------
        welcome : WelcomeService
            Consumer constructed by the existing application container.

        Returns
        -------
        int
            Zero after printing the greeting.
        """
        self.writeLine(welcome.message("Orionis"))
        return 0
```

Run `uv run orionis docs:container-greet` from the application root; it prints `Hello, Orionis!`. Reactor selects the command and injects its dependencies. The framework builds `WelcomeService`, resolves its `IGreeter` contract, and reuses the singleton `Greeter`. The concrete `WelcomeService` class can be built without its own binding.

```mermaid
flowchart TD
    A[The framework invokes an action] --> B[Preserve explicit arguments]
    B --> C[Inspect missing parameters]
    C --> D[WelcomeService: unbound concrete class]
    D --> E[Build its dependencies]
    E --> F[IGreeter: singleton binding to Greeter]
    F --> G[Reuse or build Greeter]
    G --> H[Build WelcomeService and execute the action]
```

Injection happens when the container builds or invokes the component. Calling `ContainerGreetCommand().handle(...)` directly in Python requires you to supply its arguments. The native runtime owns startup, the event loop, and shutdown. Under the default paths, providers and commands defined in these files are discovered automatically; keep the project’s existing bootstrap.

## Choose a lifetime

| Registration | Creation and reuse | Typical use |
|---|---|---|
| `transient(contract, class)` | A new instance for each `make()`. | Services without shared identity. |
| `singleton(contract, class)` | One instance per container, created on first resolution. | Services reusable throughout the process lifetime. |
| `scoped(contract, class)` | One instance per active scope. | Request or command state. |
| `instance(contract, object)` | Publishes an existing object in the active scope; globally when outside one. | Adapters or resources you have already initialized. |

A singleton is shared inside the process that owns the container. Other workers, servers, or Fargate tasks have their own instances. The application's JSON cache stores bootstrap metadata, not container objects.

```python
class Report:
    def label(self) -> str:
        return "daily"


def register_reports(app):
    app.transient(Report, Report)


async def compare(app):
    first = await app.make(Report)
    second = await app.make(Report)
    return first is second


def register_workspace(app, settings_type, settings, context_type):
    app.instance(settings_type, settings)
    app.scoped(context_type, context_type)
```

## Resolve and invoke

| Operation | Purpose |
|---|---|
| `await app.make(contract_or_alias)` | Resolve a registration using its lifetime; an unbound concrete class can be built automatically. |
| `await app.build(Class)` | Create a new instance of that class and inject its constructor. |
| `await app.invoke(function, ...)` | Inject and execute a synchronous or asynchronous function. |
| `await app.call(object, "method", ...)` | Inject and execute a method on an existing object. |

`build()` constructs the supplied type even if that type has a singleton registration. Use `make()` to retrieve the shared instance.

```python
class Report:
    def label(self) -> str:
        return "daily"


async def inspect_report(app):
    report = await app.build(Report)
    direct = await app.invoke(report.label)
    return direct, await app.call(report, "label")
```

## Read the guide

- [Register and invoke services](/en/application/container/bindings-and-invocation): the complete `IContainer` API, arguments, classes, and functions.
- [Providers and facades](/en/application/container/providers): publishing services and accessing them through facades.
- [Scopes, isolation and concurrency](/en/application/container/scopes-and-concurrency): HTTP and CLI scopes, child tasks, and resource cleanup.

See [Application and container](/en/application) for bootstrap and the `IApplication` lifecycle, and [Schemas and validation](/en/validation) for typed payloads.
