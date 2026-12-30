---
title: "IApplication: services and reference"
description: "Inject the application and inspect configuration, directories, readiness, middleware and registered services."
editUrl: true
lastUpdated: false
---

<a id="application-contract"></a>
## Receive IApplication

Import the contract from `orionis.foundation.contracts.application`. `Application` implements it and extends the container. During `create()`, it registers its own instance with alias `x-orionis-IApplication`. Receiving the contract does not start another application.

You can inject it into a component's constructor when the container builds it, or into a method Orionis invokes through DI. An ordinary Python call to a method does not inject its parameters automatically.

Save the complete module as `app/http/controllers/runtime_info_controller.py`. Add `Route.get("/api/demo/application-runtime", RuntimeInfoController)` and its import to the existing API file, then request that URI using the current server. Retain your route prefixes and access controls.

```python
"""Demonstrate constructor and action injection with the same application."""

from orionis.foundation.contracts.application import IApplication
from orionis.http import JSONResponse


class ApplicationName:
    """Read the application name through a constructor dependency."""

    def __init__(self, app: IApplication) -> None:
        """Retain the current application reference.

        Parameters
        ----------
        app : IApplication
            Application supplied when the container builds this service.

        Returns
        -------
        None
            Store the reference without changing its lifecycle.
        """
        self.app = app

    def get(self) -> str:
        """Read the configured public name.

        Returns
        -------
        str
            Current application name as text.
        """
        return str(self.app.config("app.name"))


class RuntimeInfoController:
    """Receive services as action parameters."""

    async def __call__(self, app: IApplication, name: ApplicationName) -> JSONResponse:
        """Read state using action and constructor injection together.

        Parameters
        ----------
        app : IApplication
            Application supplied to the controller action.
        name : ApplicationName
            Service whose constructor received the same application.

        Returns
        -------
        JSONResponse
            Selected public metadata and readiness state.
        """
        return JSONResponse({
            "name": name.get(),
            "same_application": name.app is app,
            "http_ready": app.isHttpReady,
            "production": app.isProduction(),
        })
```

The service and controller receive the same application. Use the route pattern in the [introduction](/en/application). Commands can declare the same contract in `handle()`; for providers, review the limits of their [constructors and hooks](/en/application/container/providers).

<a id="application-construction"></a>
## Application and current()

```text
Application(base_path: Path = _CWD) -> None
Application.current() -> Self | None
```

`_CWD` is the directory captured when importing the module. `bootstrap/app.py` supplies an explicit root, normally `Path(__file__).parent.parent`. The constructor resolves that root, records the initial timestamp and prepares state, locks and metadata; it does not complete configuration on its own.

The container retains one instance per class in each process. Constructing the same class again does not create an independent application or change its root. `current()` returns that class's existing instance, or `None`, without creating or booting it; it can return an instance without configuration yet. Prefer injected `IApplication` in components.

```python
from orionis import Application

current = Application.current()
if current is not None:
    print(current.basePath)
```

This is the construction step inside the existing bootstrap, where the caller passes `__file__`. Keep a single application instance.

```python
from pathlib import Path
from orionis import Application


def bootstrap_root(file: str):
    root = Path(file).resolve().parent.parent
    return Application(base_path=root)
```

<a id="application-properties"></a>
## State and identity properties

All are read-only and accessed without parentheses.

| Property and type | Result and scope |
|---|---|
| `isCreated: bool` | `True` when `create()` finishes. Does not mean async boot methods have finished. |
| `isBooted: bool` | Alias for the same creation stage. |
| `areProvidersBooted: bool` | Creation finished and no eager provider pending. Does not include unresolved deferred providers. |
| `isHttpReady: bool` | Eager providers completed and ASGI/RSGI handlers published. Does not check sockets, databases or other service health. |
| `startAt: int` | Unix timestamp in nanoseconds recorded during first initialization. |
| `basePath: Path` | Absolute application root. |
| `entryPoint: str \| None` | Entry inferred from the file calling `create()`, normally `bootstrap.app:app`; `None` before recording it. Does not discover another variable name instead of `app`. |
| `routeHealthCheck: str` | Configured route; uses `/up` when absent or empty. |
| `compiled: bool` | `compile()` was enabled. **Does not indicate that startup found a valid file**. |
| `compiledPath: Path \| None` | Compilation directory, or `None` when not enabled. |
| `compiledInvalidationPathsDirs: list[Path]` | Copy of monitored directories; registration order is not guaranteed. |
| `compiledInvalidationPathsFiles: list[Path]` | Copy of monitored files; modifying it does not change the internal registry. |

Read the [lifecycle guide](/en/application/lifecycle) to distinguish creation, eager boot and runtime startup.

<a id="application-config"></a>
## config(): read and modify process values

```text
config(key: str | None = None, value: object = _SENTINEL) -> object
resetRuntimeConfig() -> bool
```

`config()` needs initialized configuration; otherwise it raises `RuntimeError`. `_SENTINEL` distinguishes an omitted second argument from `None`: do not import or pass it manually.

| Call | Effect |
|---|---|
| `app.config()` | Returns the entire runtime dictionary. This is the process's mutable reference, not a defensive copy. |
| `app.config("app.name")` | Reads dot-separated segments. A missing key or a non-dictionary intermediate segment returns `None`. |
| `app.config("reports.limit", 100)` | Writes `100` and returns it; **this is not a read with a default**. |
| `app.config("reports.limit", None)` | Writes an explicit `None`. |
| `app.resetRuntimeConfig()` | Rebuilds a mutable copy from bootstrap and returns `True`. Does not reload `.env`. |

Names are split literally at `.`; avoid empty segments. Writes create or replace intermediate dictionaries when needed. The first access thaws bootstrap: tuples become lists; sets and bytes keep their type. Sets and other unhandled objects also retain their identity: `resetRuntimeConfig()` does not undo their internal mutations.

Configuration is shared by requests handled by the same application. **Do not store user identity, request state or temporary command values in it.** Changes do not modify `.env`, `config/*.py`, the compiled file or other processes either. A constructed service may already have captured earlier options. Use [scoped services](/en/application/container/scopes-and-concurrency) for operation state.

Save this module as `app/console/commands/application_policy_command.py` and run `uv run orionis docs:application-policy`. A component can read an optional value without accidentally invoking the setter:

```python
"""Read an optional setting without accidentally calling its setter."""

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class ReportPolicy:
    """Choose a report limit from the existing application configuration."""

    def limit(self, app: IApplication) -> int:
        """Read the configured value or apply an explicit absent-value default.

        Parameters
        ----------
        app : IApplication
            Existing application supplied through method injection.

        Returns
        -------
        int
            Configured report limit, or one hundred when the path is absent.
        """
        value = app.config("reports.limit")
        return 100 if value is None else int(value)


class ApplicationPolicyCommand(BaseCommand):
    """Invoke an application service with method injection."""

    signature: str = "docs:application-policy"
    description: str = "Read the optional report policy."
    timestamps: bool = False

    async def handle(self, app: IApplication, policy: ReportPolicy) -> int:
        """Let the container supply the policy method's application dependency.

        Parameters
        ----------
        app : IApplication
            Application acting as the invocation container.
        policy : ReportPolicy
            Service constructed by the command container.

        Returns
        -------
        int
            Zero after displaying the resolved numeric limit.
        """
        self.writeLine(str(await app.call(policy, "limit")))
        return 0
```

The container must invoke `limit()` to inject `app`. If you already have the application, you can pass it explicitly. Define values through [typed configuration](/en/application/configuration), resolving service settings in `config/`.

After `create()`, use `app.config("app.timezone", "America/Bogota")` to change the worker's timezone. Orionis validates the IANA name before storing it, updates `DateTime` and sets the process variable `TZ`. It calls `time.tzset()` on platforms that provide it. Invalid names and writes below `app.timezone` raise `ValueError`. Replacing the whole `app` section applies its timezone, defaulting to UTC if omitted. `resetRuntimeConfig()` restores the bootstrap timezone. For formatting one user's dates, pass `tz` to the date operation to keep the worker setting intact.

```python
def reset_after_test(app):
    restored = app.resetRuntimeConfig()
    return restored, app.config("app.name")
```

<a id="application-path"></a>
## path() and routingPaths()

```text
path(key: str | None = None) -> Path | Mapping[str, Path] | None
routingPaths(key: str | None = None) -> list[Path] | dict | None
```

Both require initialized configuration and reject non-`str` keys with `TypeError` when not omitted. `path()` returns the frozen directory map; `path("resources_views")` returns a path, and an unknown key returns `None`. It does not create or write files.

`routingPaths()` returns a thawed copy of the file registry. Without a key it includes the contexts; for `api`, `web`, `console`, `ai` or `websocket`, it returns the corresponding `Path` list. Access health through `routeHealthCheck`, not `routingPaths("health")`. Changing the returned list does not register new routes. [Directories](/en/application/paths-and-caching) lists every key and `Directory` method.

```python
def inspect_paths(app):
    return app.path("app_services"), app.routingPaths("api")
```

<a id="application-runtime-flags"></a>
## Environment, debug and maintenance

```text
isProduction() -> bool
isDebug() -> bool
underMaintenance() -> bool
```

These methods require completed `create()`; otherwise they raise `RuntimeError`.

- `isProduction()` retains whether `"prod"` appears in the text of `app.env` during creation. It is neither a dynamic check nor an exact comparison with one name.
- `isDebug()` retains whether `app.debug is True` during creation. Changing runtime configuration does not recompute these flags.
- `underMaintenance()` reads `app.path("storage_framework") / "maintenance"` (`storage/framework/maintenance` with stock paths), with `app.maintenance` as fallback. `down` enables it and `up` disables it; unknown text uses the fallback. The result is cached for up to 100 ms in each worker. Read or decoding errors enable maintenance; this is not a distributed lock.

Use [up/down commands](/en/console/built-in-application) to manage the marker; cross-process scope depends on sharing that file.

```python
def runtime_flags(app):
    return app.isProduction(), app.isDebug(), app.underMaintenance()
```

<a id="application-components"></a>
## Retrieve middleware, handler and scheduler

```text
getMiddleware() -> list[type[IBaseMiddleware]]
async getExceptionHandler() -> IBaseExceptionHandler
async getScheduler() -> IBaseScheduler
```

`getMiddleware()` returns global classes, not the running chain. Async getters require a created application. `getExceptionHandler()` constructs and retains one shared handler, coordinates concurrent resolution, and detaches request scope while resolving its dependencies. Keep its constructor dependencies suitable for that shared lifetime. `getScheduler()` retains the configured class but builds an instance through DI on each call; it does not start the scheduler.

Save `app/console/commands/application_components_command.py` and run `uv run orionis docs:application-components`. This inspects names without starting the scheduler or publishing complete configuration.

```python
"""Inspect configured component types without starting another runtime."""

from json import dumps

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class BootstrapInspector:
    """Resolve the exception handler and scheduler through their native APIs."""

    async def inspect(self, app: IApplication) -> dict[str, object]:
        """Read component identities while preserving their configured lifetimes.

        Parameters
        ----------
        app : IApplication
            Existing application supplying component registrations.

        Returns
        -------
        dict[str, object]
            Global middleware class names and the handler and scheduler names.
        """
        handler = await app.getExceptionHandler()
        scheduler = await app.getScheduler()
        return {
            "middleware": [cls.__name__ for cls in app.getMiddleware()],
            "handler": type(handler).__name__,
            "scheduler": type(scheduler).__name__,
        }


class ApplicationComponentsCommand(BaseCommand):
    """Print selected component identities from the current application."""

    signature: str = "docs:application-components"
    description: str = "Show configured middleware, exception handler and scheduler."
    timestamps: bool = False

    async def handle(self, app: IApplication, inspector: BootstrapInspector) -> int:
        """Invoke the inspector through the application's container.

        Parameters
        ----------
        app : IApplication
            Existing application acting as the method invocation container.
        inspector : BootstrapInspector
            Inspection service built for the command.

        Returns
        -------
        int
            Zero after printing the selected component names.
        """
        result = await app.call(inspector, "inspect")
        self.writeLine(dumps(result, sort_keys=True))
        return 0
```

## Configure, start and resolve

| Methods | Reference |
|---|---|
| `create()`, `boot()`, `aclose()`, `on()`, `handleCommand()` | [Lifecycle](/en/application/lifecycle). |
| `__call__`, `__rsgi__`, `__rsgi_init__`, `__rsgi_del__` | [ASGI and RSGI](/en/application/server-entrypoints): entries used by the server. |
| `compile()` and every `with...` method | [Bootstrap options](/en/application/bootstrap). |
| `instance`, `transient`, `singleton`, `scoped`, `bound`, `make`, `build`, `invoke`, `call` | [Registration and invocation](/en/application/container/bindings-and-invocation): inherited from Container. |
| `beginScope`, `getCurrentScope` | [Scopes](/en/application/container/scopes-and-concurrency). |

Use this only in an isolated host that owns startup and shutdown. The normal HTTP and CLI runtimes already own these steps.

```python
from orionis.foundation.enums import Lifespan, Runtime


def configure_bootstrap(app):
    app.compile(path="storage/framework/bootstrap", invalidation_paths=["config", "routes"])
    app.withRouting(api="routes/api.py", health="/up")
    return app.create()


def register_startup(app):
    def check_routes():
        print(app.routingPaths("api"))

    app.on(Lifespan.STARTUP, check_routes, runtime=Runtime.HTTP)


async def read_from_host(app):
    await app.boot()
    try:
        return app.config("app.name")
    finally:
        await app.aclose()


async def list_commands(app):
    return await app.handleCommand(["list"])
```

<a id="foundation-core-metadata"></a>
## Native component maps

These modules describe bootstrap defaults; normally you do not need to call or modify them.

| `orionis.foundation` module | API and contents |
|---|---|
| `core_config` | `get_core_config_mapping(overrides: dict[str, dict[str, object]] | None = None) -> MappingProxyType` builds independent defaults for 20 sections. `CORE_CONFIG` is the compatibility export created on access; startup uses the function. |
| `core_kernels` | `get_core_kernels_mapping() -> MappingProxyType`, `CORE_KERNELS`: modules and classes of the HTTP/CLI kernels. |
| `core_providers` | `get_core_providers_mapping() -> tuple[type[IServiceProvider], ...]`, `CORE_PROVIDER_METADATA` and `CORE_PROVIDERS`: native provider references and classes. |
| `core_exception_handler` | `get_core_exception_handler_mapping() -> MappingProxyType`, `CORE_EXCEPTION_HANDLER`: default handler. |
| `core_scheduler` | `get_core_scheduler_mapping() -> MappingProxyType`, `CORE_SCHEDULER`: scheduler base class. |
| `core_paths` | `CORE_APP_PATHS`: default relative paths, listed under [Directories](/en/application/paths-and-caching). |

Read-only maps protect their outer level; do not infer deep immutability of every nested structure. A disk snapshot retains compatible metadata, not live services.

Configuration entities for each subsystem are linked from [configuration](/en/application/configuration), keeping their options with the component using them.

```python
from orionis.foundation.core_config import get_core_config_mapping
from orionis.foundation.core_exception_handler import get_core_exception_handler_mapping
from orionis.foundation.core_kernels import get_core_kernels_mapping
from orionis.foundation.core_providers import get_core_providers_mapping
from orionis.foundation.core_scheduler import get_core_scheduler_mapping

print(sorted(get_core_config_mapping()))
print(sorted(get_core_kernels_mapping()))
print(len(get_core_providers_mapping()))
print(sorted(get_core_exception_handler_mapping()))
print(sorted(get_core_scheduler_mapping()))
```
