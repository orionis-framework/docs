---
title: "Configure bootstrap/app.py"
description: "Constructor, compile, callbacks, routes, providers, middleware, scheduler and every withConfig setter."
editUrl: true
lastUpdated: false
---

Edit the existing `bootstrap/app.py`. Its `app` instance and final `app.create()` already belong to the project; place the following registrations between them. Preserve the project's current routes, providers, handler, scheduler and monitored paths. The server and Reactor load that bootstrap in their respective processes.

<a id="bootstrap-order"></a>
## File order

The distributed project constructs the application, optionally enables compilation, registers lifespan callbacks, defines routes, selects the scheduler and exception handler, declares providers and middleware, and calls `create()`.

The `with...` methods return `Self`. Call `compile()` separately because it returns `None`. A valid snapshot restores the bootstrap. Most registrations then reuse the saved values. Orionis [checks page declarations again](/en/application/paths-and-caching#compiled-pages) during `create()`. Changing a frozen registration on a cold start raises `RuntimeError`.

Callbacks registered through `on()` remain in memory and are not serialized. Register them before their event; the code does not require registration before `create()`.

<a id="bootstrap-construction"></a>
## Constructor and root

Keep the existing application instance and explicit project root. The resolved root is exposed as `app.basePath`; relative string paths in these registrations use that root. The instance is retained per concrete class and process. See [IApplication](/en/application/api#application-construction) for its properties.

The Python blocks on this page are edits inside the existing bootstrap, where `app` is already defined. Combine them with that file's existing registrations before its final `app.create()`.

<a id="bootstrap-compile"></a>
## compile(): persistence

```text
compile(path: str | None = None,
        invalidation_paths: list[str] | None = None) -> None
```

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Configure compilation inside the existing bootstrap."""

# Edit the existing compile() call in bootstrap/app.py, before app.create().
app.compile(
    path="storage/framework/bootstrap",
    invalidation_paths=[
        "app",
        "bootstrap",
        "config",
        "database/factories",
        "database/migrations",
        "database/schemas",
        "database/seeders",
        "resources",
        "routes",
        ".env",
    ],
)
```

This is the Blank skeleton's existing call. Keep additional inputs used by your project. The default path when omitted is `<basePath>/storage/framework/cache`; the skeleton selects `storage/framework/bootstrap`. Compilation creates the cache directory. Existing directories contribute recursive `*.py` files; list `.env` and other non-Python inputs explicitly. Missing inputs are ignored when registered.

`app.compiled` means caching is enabled, including a cache miss; `app.compiledPath` identifies the resolved directory. The invalidation-path properties expose registered inputs. Core path, configuration and provider registries are always monitored. A valid `config` artifact is restored and committed immediately, before later setters; those setters retain its values. Callbacks must still be registered per process.

[Directories and cache](/en/application/paths-and-caching) explains process scope and invalidation. [Environment](/en/environment/compiled-configuration) covers JSON persistence and process-variable changes.

<a id="bootstrap-on"></a>
## on(): callbacks

```text
on(lifespan: Lifespan, *callbacks: Callable[..., Any] |
   Callable[..., Awaitable[Any]], runtime: Runtime | None = None) -> Self
```

Accepts `Lifespan.STARTUP` and `Lifespan.SHUTDOWN`; use `Runtime.HTTP`, `Runtime.CLI`, or `None` for both. Requires at least one callable. An incompatible event or callback raises `TypeError`; no callbacks raises `ValueError`. An unknown string runtime raises `ValueError`; a runtime of another type raises `TypeError`. Use the runtime enums.

```python
# ruff: noqa: F821, S101
# Use the app already defined in the existing bootstrap/app.py.
# Keep assertions in documentation verification commands and test helpers.
"""Register a callback on the existing application."""

from orionis.foundation.contracts.application import IApplication
from orionis.foundation.enums import Lifespan, Runtime


async def verify_http_settings(app: IApplication) -> None:
    """Check resolved identity during HTTP startup.

    Parameters
    ----------
    app : IApplication
        Existing application injected into the lifespan callback.

    Returns
    -------
    None
        Complete the configured identity assertion.
    """
    assert isinstance(app.config("app.name"), str)


app.on(Lifespan.STARTUP, verify_http_settings, runtime=Runtime.HTTP)
```

Callbacks are invoked through DI and stored in sets: execution order is not guaranteed, and the same callable is not duplicated within a set. [Application lifecycle](/en/application/lifecycle) explains execution and errors.

<a id="bootstrap-routing"></a>
## withRouting(): all contexts

```text
withRouting(
    api: str | list[str] | None = None,
    web: str | list[str] | None = None,
    console: str | list[str] | None = None,
    health: str | None = None,
    ai: str | list[str] | None = None,
    *,
    websocket: str | list[str] | None = None,
    docs: str | None = None,
    inertia: str | list[str] | None = None,
) -> Self
```

| Argument | Purpose |
|---|---|
| `api` | HTTP route files without the default web state. |
| `web` | HTTP route files with their web layer. |
| `console` | Reactor command route registrations. |
| `ai` | MCP registration files. |
| `websocket` | WebSocket and Realtime routes; keyword-only. |
| `docs` | Optional [Swagger UI](/en/openapi) URL. |
| `inertia` | [Page route files](/en/inertia/configuration), supplied by keyword. |
| `health` | Health URL, not a file. Without an effective value, `routeHealthCheck` uses `/up`. |

Call `app.withRouting(...)` on the `Application` instance imported from `orionis` before `app.create()`. It returns that instance synchronously. The same-named facade in `orionis.support.facades` returns an awaitable and cannot reopen bootstrap configuration. Both `docs` and `inertia` are keyword-only.

Use the `inertia` keyword to register page routes. `serve` can prepare the client before starting HTTP workers. The `docs` and `health` values select endpoint paths rather than files.

Lists preserve order. `None` produces an empty list; tuples are not accepted. Each call replaces **all** contexts: successive partial calls do not accumulate options.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Preserve the application's configured route files."""

app.withRouting(
    api="routes/api.py",
    web="routes/web.py",
    console="routes/console.py",
    ai="routes/ai.py",
    websocket="routes/websocket.py",
    health="/up",
)
```

Files are resolved against `basePath`, must exist, and must pass the `orionis.support.facades` import validation, or be an accepted empty file. An incompatible type raises `TypeError`; a missing file raises `FileNotFoundError`. Bootstrap repair commands can temporarily allow the repaired context's file to be missing.

Registration syntax is covered in [HTTP routes](/en/http/routing), [console](/en/console/command-routing), [MCP](/en/mcp), and [Realtime](/en/realtime).

<a id="bootstrap-providers"></a>
## withProviders(): services

```text
withProviders(*providers: type[IServiceProvider]) -> Self
```

Accepts compatible classes, not instances. The application also loads native providers and discovers concrete classes in `app_providers`. Eager and deferred providers differ in construction and boot timing; see [Providers](/en/application/container/providers) for creation, ordering, and DI.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Register the existing application service provider."""

from app.providers.app_service_provider import AppServiceProvider

app.withProviders(AppServiceProvider)
```

<a id="bootstrap-middleware"></a>
## withMiddleware(): global HTTP middleware

```text
withMiddleware(*middleware: type[IBaseMiddleware]) -> Self
getMiddleware() -> list[type[IBaseMiddleware]]
```

Adds classes in order and avoids duplicates by module/class. Define the example middleware in an importable application module and register that class in bootstrap. Rejects instances and classes outside the contract with `TypeError`. Does not start the chain or configure CLI command middleware.

```python
# ruff: noqa: ARG002, F821
# Preserve the required middleware hook signature.
# Use the app already defined in the existing bootstrap/app.py.
"""Declare and register application middleware."""

from orionis.http import BaseMiddleware, NextCallable, Request, Response


class ApplicationDocsMiddleware(BaseMiddleware):
    """Continue the request through the configured HTTP stack."""

    async def handle(self, request: Request, call_next: NextCallable) -> Response:
        """Return the next response without changing its content.

        Parameters
        ----------
        request : Request
            Current HTTP request supplied by the kernel.
        call_next : NextCallable
            Callable that continues middleware and route dispatch.

        Returns
        -------
        Response
            Response produced by the next middleware or route.
        """
        return await call_next()


app.withMiddleware(ApplicationDocsMiddleware)
```

[Middleware](/en/http/middleware) explains how the kernel combines this registration with its native layer and route middleware.

```python
def middleware_names(app):
    return [item.__name__ for item in app.getMiddleware()]
```

<a id="bootstrap-exceptions"></a>
## withExceptionHandler(): global handler

```text
withExceptionHandler(handler: type[IBaseExceptionHandler]) -> Self
```

Replaces the descriptor with the selected class; incompatible types or classes raise `TypeError`.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Select the existing application exception handler."""

from app.exceptions.handler import ExceptionHandler

app.withExceptionHandler(ExceptionHandler)
```

`await app.getExceptionHandler()` builds it through DI after application creation. See [Exception handling](/en/exceptions) for customization.

```python
async def selected_handler(app):
    handler = await app.getExceptionHandler()
    return type(handler).__name__
```

<a id="bootstrap-scheduler"></a>
## withScheduler(): schedule class

```text
withScheduler(scheduler: type[IBaseScheduler]) -> Self
```

Replaces the schedule class. Requires a subclass of `IBaseScheduler`; otherwise it raises `TypeError`.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Select the existing application scheduler."""

from app.console.scheduler import Scheduler

app.withScheduler(Scheduler)
```

`await app.getScheduler()` builds its instance. Registration or application creation does not start a clock: [Schedule and tasks](/en/console/task-scheduling) explains `tasks()`, `Schedule.command()`, and `schedule:work`.

```python
async def preview_agenda(app, schedule):
    scheduler = await app.getScheduler()
    await scheduler.tasks(schedule)
    return await schedule.info()
```

```python
def schedule_reports(schedule):
    return schedule.command("list").dailyAt("08:00")
```

<a id="bootstrap-config-setters"></a>
## withConfig...(): section values

All setters are synchronous, accept optional keyword fields and return `Self`. `options` refers to `orionis.foundation.config.options`; the TypedDicts describe native keyword types. Omitted fields use their entity defaults at cold creation, after merging configuration files.

| Signature | Section |
| --- | --- |
| `withConfigApp(**app_config: Unpack[options.AppOptions]) -> Self` | `app` |
| `withConfigAuth(**auth_config: Unpack[options.AuthOptions]) -> Self` | `auth` |
| `withConfigMcp(**mcp_config: Unpack[options.McpOptions]) -> Self` | `mcp` |
| `withConfigCache(**cache_config: Unpack[options.CacheOptions]) -> Self` | `cache` |
| `withConfigHttp(**http_config: Unpack[options.HttpOptions]) -> Self` | `http` |
| `withConfigInertia(**inertia_config: Unpack[options.InertiaOptions]) -> Self` | [`inertia`](/en/inertia/configuration) |
| `withConfigOpenAPI(**openapi_config: Unpack[options.OpenAPIOptions]) -> Self` | [`openapi`](/en/openapi/configuration) |
| `withConfigHttpClient(**http_client_config: Unpack[options.HttpClientOptions]) -> Self` | `http_client` |
| `withConfigDatabase(**database_config: Unpack[options.DatabaseOptions]) -> Self` | `database` |
| `withConfigFilesystems(**filesystems_config: Unpack[options.FilesystemsOptions]) -> Self` | `filesystems` |
| `withConfigLogging(**logging_config: Unpack[options.LoggingOptions]) -> Self` | `logging` |
| `withConfigMail(**mail_config: Unpack[options.MailOptions]) -> Self` | `mail` |
| `withConfigQueue(**queue_config: Unpack[options.QueueOptions]) -> Self` | `queue` |
| `withConfigSession(**session_config: Unpack[options.SessionOptions]) -> Self` | `session` |
| `withConfigTesting(**testing_config: Unpack[options.TestingOptions]) -> Self` | `testing` |
| `withConfigVite(**vite_config: Unpack[options.ViteOptions]) -> Self` | [`vite`](/en/views/vite) |

A repeated setter replaces its pending section dictionary. Configuration files then override matching top-level fields; nested values supplied by a file replace matching pending values. The effective built-in sections are constructed and validated through their native entities during cold `create()`. The setter itself only records options. See [Typed configuration](/en/application/configuration) for discovery, defaults and errors.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Record pending application options before creation."""

# Keep this with the existing bootstrap settings, before app.create().
app.withConfigApp(name="Application settings demo", debug=False)
```

A discovered `config/app.py` can override both fields; edit the source that owns the option. The `hashing`, `realtime`, `scheduler`, and `view` sections have no dedicated setter: use their configuration files. On a valid compiled restore every setter retains the snapshot, including after creation. Without a restored snapshot a setter after creation raises `RuntimeError`. Runtime edits use `app.config(...)` and do not rewrite the compiled artifact.

Adapt the existing declarations in `bootstrap/app.py` before its final creation step. Keep the routes and options already used by the project.

```python
def apply_sections(app, sections):
    if "app" in sections:
        app.withConfigApp(**sections["app"])
    if "auth" in sections:
        app.withConfigAuth(**sections["auth"])
    if "mcp" in sections:
        app.withConfigMcp(**sections["mcp"])
    if "cache" in sections:
        app.withConfigCache(**sections["cache"])
    if "http" in sections:
        app.withConfigHttp(**sections["http"])
    if "inertia" in sections:
        app.withConfigInertia(**sections["inertia"])
    if "openapi" in sections:
        app.withConfigOpenAPI(**sections["openapi"])
    if "http_client" in sections:
        app.withConfigHttpClient(**sections["http_client"])
    if "database" in sections:
        app.withConfigDatabase(**sections["database"])
    if "filesystems" in sections:
        app.withConfigFilesystems(**sections["filesystems"])
    if "logging" in sections:
        app.withConfigLogging(**sections["logging"])
    if "mail" in sections:
        app.withConfigMail(**sections["mail"])
    if "queue" in sections:
        app.withConfigQueue(**sections["queue"])
    if "session" in sections:
        app.withConfigSession(**sections["session"])
    if "testing" in sections:
        app.withConfigTesting(**sections["testing"])
    if "vite" in sections:
        app.withConfigVite(**sections["vite"])
    return app


def configure_application(app):
    return apply_sections(app, {"app": {"name": "Report center"}})
```

<a id="bootstrap-paths"></a>
## withConfigPaths(): directories

```text
withConfigPaths(**paths: Unpack[options.PathsOptions]) -> Self
```

Use actual keys such as `app_http_controllers` or `resources_views`. A relative string resolves against `basePath`; a relative `Path` resolves against the working directory. `None` or an omitted known key uses its default; another type for a known key raises `TypeError` and preserves the previous map. Unknown keys are ignored. `root` always comes from `basePath`.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Override selected application directory paths."""

app.withConfigPaths(
    resources_views="resources/templates",
    app_http_controllers="app/http/handlers",
)
```

Rebuilds the entire registry: another partial call can reset other paths to their defaults. Changing `app` does not relocate other independently defined keys. Does not create directories. [Directory](/en/application/paths-and-caching) lists the complete registry.

<a id="bootstrap-create"></a>
## create(), boot() and execution

Keep the existing final `app.create()`. It commits configuration and registers eager providers; synchronous provider boot hooks run then, while asynchronous hooks are awaited by the owning runtime. Creation is idempotent. `isCreated` and legacy `isBooted` describe creation; `areProvidersBooted` also requires completion of pending eager hooks. `isHttpReady` additionally requires both HTTP handlers.

Run commands and application-aware tests through the project's native CLI. Let the server or CLI own startup and shutdown. See [Entry points](/en/application/server-entrypoints) and [Application lifecycle](/en/application/lifecycle) for runtime ownership. The server selects ASGI/RSGI; there is no `withKernel()` bootstrap method.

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
