---
title: "Application and container"
description: "Understand how bootstrap, the container, providers and HTTP/CLI runtimes work together."
editUrl: true
lastUpdated: false
---

`Application` coordinates configuration, services and execution. It extends `Container`: **the application is also the container** that builds and injects dependencies. `IApplication` includes that contract; controllers and commands receive the instance already handling their work.

This section uses **your existing application and Python 3.14 or later**. Work at the root containing `pyproject.toml` and `bootstrap/app.py`. Keep its bootstrap, `.env`, dependencies, routes and providers; examples add components without constructing another application or container.

## How the components connect

```mermaid
flowchart TD
    accTitle: Orionis application and container
    A[Existing bootstrap/app.py] --> B[Application: configuration and registrations]
    B --> C[Service providers]
    C --> D[Container and lifetimes]
    B --> E[HTTP server or uv run orionis]
    E --> F[Kernel and execution scope]
    F --> D
    D --> G[Controller, command or service with dependencies]
```

Bootstrap prepares metadata and registrations. A valid cache can restore that metadata; services, connections and tasks are built in each process. A container singleton is not shared between workers, and leaving a scope does not automatically close every resource it held.

A typical flow has four stages:

1. `bootstrap/app.py` configures the instance and calls `create()`: configuration and eager registrations become available.
2. The HTTP or CLI runtime awaits pending eager-provider async `boot()` hooks. Deferred providers activate when their services are resolved.
3. The kernel receives a request or command and opens its context. The container builds the handler and injects annotated classes.
4. The runtime releases its resources and invokes the appropriate callbacks. Application-owned resources need an owner and explicit cleanup.

`isCreated`, `areProvidersBooted` and `isHttpReady` describe different stages. They do not check a socket or database; see [lifecycle](/en/application/lifecycle#readiness).

Use this only in an isolated host that owns startup and shutdown. The normal HTTP and CLI runtimes already own these steps.

```python
def finish_bootstrap(app):
    return app.create()


async def read_from_host(app):
    await app.boot()
    try:
        return app.config("app.name")
    finally:
        await app.aclose()
```

## Recommended reading

| Need | Guide |
|---|---|
| Creation, startup and shutdown | [Application lifecycle](/en/application/lifecycle) |
| Server and protocol integration | [ASGI and RSGI](/en/application/server-entrypoints) |
| Inject the application and access services | [IApplication and API](/en/application/api) |
| Configure the bootstrap file | [Bootstrap options](/en/application/bootstrap) |
| Define and access configuration | [Application configuration](/en/application/configuration) |
| Paths and cache per deployment | [Directories and caching](/en/application/paths-and-caching) |
| Register classes and invoke callables with DI | [Container](/en/application/container) and [bindings and invocation](/en/application/container/bindings-and-invocation) |
| Choose transient, singleton or scoped | [Scopes and concurrency](/en/application/container/scopes-and-concurrency) |
| Organize registrations and initialization | [Providers](/en/application/container/providers) |
| Expose a service through a facade | [Sync and async facades](/en/application/container/facades) |


Resolve service options in configuration files and consume them through `app.config()` during execution. `Env` also supports explicit environment operations, which do not reconfigure the application by themselves; [Environment](/en/environment) explains the distinction. This section covers component integration, rather than their business APIs.

<a id="application-example"></a>

## An injection example

Save this complete module as `app/http/controllers/app_info_controller.py`, or under your bootstrap's registered controller directory. The class receives the application through its constructor:

```python
"""Inspect the existing application through an injected controller."""

from orionis.foundation.contracts.application import IApplication
from orionis.http import JSONResponse


class AppInfoController:
    """Read selected application state without creating another container."""

    def __init__(self, app: IApplication) -> None:
        """Retain the application supplied by the request container.

        Parameters
        ----------
        app : IApplication
            Existing application serving this request.

        Returns
        -------
        None
            Store the shared application reference.
        """
        self.app = app

    async def __call__(self) -> JSONResponse:
        """Return selected non-secret application state.

        Returns
        -------
        JSONResponse
            Application name and process-local readiness flags.
        """
        return JSONResponse({
            "name": self.app.config("app.name"),
            "created": self.app.isCreated,
            "http_ready": self.app.isHttpReady,
        })
```

Add the import and route to the application's **already registered** API file, normally `routes/api.py`. Preserve its other routes and middleware:

```python
"""Add the application inspection endpoint to the existing API route file."""

from app.http.controllers.app_info_controller import AppInfoController
from orionis.support.facades import Route

Route.get("/api/demo/application-info", AppInfoController)
```

The example declares the full URI. If your group already adds `/api`, avoid repeating that prefix and use the resulting URI. If no API context exists, see [bootstrap:api](/en/console/built-in-bootstrap#command-bootstrap-api). Keep the application's normal access controls and supply authentication headers when testing a protected project.

Use the development server already running. If it is not started yet, you can run the native command in another terminal:

```shell
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8000
```

Request the endpoint using your server's actual address:

```shell
curl http://127.0.0.1:8000/api/demo/application-info
```

You receive the configured name, `created: true` and `http_ready: true` after normal server startup. The container builds `AppInfoController`; you do not construct it manually or pass another `Application`. This diagnostic route does not check external dependencies.

## Inspect the same application through the console

Save `app/console/commands/application_info_command.py` under the configured command directory. This time `IApplication` is injected into `handle()`:

```python
"""Inspect selected application state from the native console."""

from json import dumps

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class ApplicationInfoCommand(BaseCommand):
    """Inspect the application already running this command."""

    signature: str = "docs:application-info"
    description: str = "Show selected application readiness and entry-point metadata."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Read state after the console has completed eager startup.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the command dispatcher.

        Returns
        -------
        int
            Zero after displaying selected non-secret fields.
        """
        self.writeLine(dumps({
            "name": app.config("app.name"),
            "created": app.isCreated,
            "providers_ready": app.areProvidersBooted,
            "http_ready": app.isHttpReady,
            "entry_point": app.entryPoint,
            "compiled_enabled": app.compiled,
        }, sort_keys=True))
        return 0
```

```shell
uv run orionis docs:application-info
```

In a fresh CLI invocation, `created` and `providers_ready` are `true`, while `http_ready` is normally `false`: executing a command does not start the HTTP kernel. With stock bootstrap, `entry_point` is `bootstrap.app:app`. `compiled_enabled` indicates enabled caching, rather than a cache hit. This process is independent of the server even though both load the same project.

## Test injection in the project

Save this module as `tests/application_docs/test_application_intro.py`. The native runner uses the real application and command registry:

```python
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify application injection through the current project's native runner."""

from contextlib import redirect_stdout
from io import StringIO
from json import loads

from app.http.controllers.app_info_controller import AppInfoController
from orionis import Application
from orionis.console.core.contracts.reactor import IReactor
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestApplicationIntroduction(TestCase):
    """Verify identity, constructor injection and native command dispatch."""

    async def testApplicationIdentity(self, app: IApplication) -> None:
        """Resolve the same application through its contract and alias.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native runner.

        Returns
        -------
        None
            Assert identity without constructing or booting another application.
        """
        self.assertIs(Application.current(), app)
        self.assertIs(await app.make(IApplication), app)
        self.assertIs(await app.make("x-orionis-IApplication"), app)

    async def testController(self, app: IApplication) -> None:
        """Build the controller and invoke its action through dependency injection.

        Parameters
        ----------
        app : IApplication
            Existing application used as the dependency container.

        Returns
        -------
        None
            Assert the JSON response against current application state.
        """
        controller = await app.build(AppInfoController)
        self.assertIs(controller.app, app)
        response = await app.call(controller, "__call__")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(loads(response.getBody()), {
            "name": app.config("app.name"),
            "created": app.isCreated,
            "http_ready": app.isHttpReady,
        })

    async def testCommand(self, app: IApplication, reactor: IReactor) -> None:
        """Dispatch the registered inspection command in the same application.

        Parameters
        ----------
        app : IApplication
            Existing application supplying expected metadata.
        reactor : IReactor
            Dispatcher supplied by the native runner.

        Returns
        -------
        None
            Assert the status and selected fields without exposing configuration.
        """
        output = StringIO()
        with redirect_stdout(output):
            status = await reactor.call("docs:application-info")
        self.assertEqual(status, 0)
        data = loads(output.getvalue())
        self.assertEqual(data["name"], app.config("app.name"))
        self.assertEqual(data["entry_point"], app.entryPoint)
        self.assertTrue(data["created"])
        self.assertTrue(data["providers_ready"])
```

```shell
uv run orionis tests --start-dir tests/application_docs/test_application_intro.py --no-panel
```

The three cases check identity, controller construction/invocation and command dispatch. The controller test inspects its in-memory response; the earlier `curl` also verifies HTTP transport. If your application declares its own `tests` command, use `uv run orionis test` with the same options.
