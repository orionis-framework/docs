---
title: "Application lifecycle and resource ownership"
description: "Creation, provider startup, HTTP readiness, startup and shutdown callbacks and command execution in Orionis."
editUrl: true
lastUpdated: false
---

The project exports an application from `bootstrap/app.py`. That file prepares configuration and registers services; the HTTP server or Reactor completes the startup its runtime needs. Distinguishing these stages lets you initialize asynchronous resources before accepting requests and close them at the correct time.

Work with the existing instance. In controllers, commands and services, receive `IApplication` through dependency injection; do not construct another application to inspect its state.

<a id="creation"></a>

## 1. Construction and creation

Calling `Application(base_path=...)` initializes the container, validates the root and minimum Python version, records the initial timestamp and prepares internal state. It does not yet load application configuration.

`create() -> Self` performs synchronous creation once and returns the same instance:

```mermaid
flowchart TD
    A["Application: container and root"] --> B["Bootstrap options and callbacks"]
    B --> C["create: register IApplication"]
    C --> D{"Valid compiled bootstrap available?"}
    D -- "No" --> E["Resolve paths, configuration and providers; persist if enabled"]
    D -- "Yes" --> F["Reuse metadata restored by compile"]
    E --> G["Frozen bootstrap snapshot"]
    F --> G
    G --> H["Apply timezone and locale"]
    H --> I["Publish deferred services and register eager providers"]
    I --> J["Run synchronous boot and leave async boot pending"]
    J --> K["isCreated and isBooted = True"]
```

`compile()` can restore a valid snapshot before `create()`; creation reuses that metadata. Compiled configuration stores metadata, not open instances, tasks or connections. Its files, invalidation and process or deployment scope are covered in [Directories and bootstrap cache](/en/application/paths-and-caching).

Eager providers run `register()` during `create()`. A synchronous `boot()` also runs here; methods declared as `async def boot()` remain pending until `boot()` or runtime startup. Deferred providers are still resolved when one of their services is requested. See [Providers and facades](/en/application/container/providers) to define them.

Later calls to `create()` return the instance without repeating completed creation. They do not turn modified configuration into a new initialization. `Application.current() -> Self | None` returns the existing instance without constructing or booting it; it can return an application not yet created, or `None` when none exists.

Adapt the existing declarations in `bootstrap/app.py` before its final creation step. Keep the routes and options already used by the project.

```python
def configure_bootstrap(app):
    app.compile(path="storage/framework/bootstrap", invalidation_paths=["config", "routes"])
    app.withRouting(api="routes/api.py", health="/up")
    return app.create()
```

<a id="readiness"></a>

## 2. Creation, providers and HTTP readiness

These are read-only properties; do not call them with parentheses:

| Property | Type | When it is true |
|---|---|---|
| `isCreated` | `bool` | `create()` finished, including configuration and service registration. |
| `isBooted` | `bool` | Alias of the same creation state. It does not guarantee that async providers have finished. |
| `areProvidersBooted` | `bool` | The application was created and no eager async provider remains pending. It does not eagerly load deferred providers. |
| `isHttpReady` | `bool` | Eager providers finished and both HTTP kernel handlers, ASGI and RSGI, were published. |
| `startAt` | `int` | Construction timestamp in nanoseconds since Unix epoch; useful for calculating process duration. |

`isHttpReady` describes kernel preparation. It does not check sockets, database connectivity, load balancer state or external service health. It is not automatically reset to `False` when the server shuts down either; do not use it as a deployment-wide liveness signal.

For example, this controller inspects the application the framework already registered:

Use `AppInfoController` and the route from [the complete example](/en/application#application-example); it returns HTTP readiness from the actual instance.

Register it like any [HTTP controller](/en/http/controllers). This example exposes internal states; the health route configured through `withRouting(health=...)` has its own treatment in the kernel.

```python
from orionis import Application

app = Application.current()
if app is not None:
    print(app.isCreated, app.areProvidersBooted)
```

```python
def test_registration(provider):
    provider.register()
    return provider.app.isCreated
```

<a id="headless-boot"></a>

## 3. Boot services without an HTTP server

A native command already completes eager startup without starting an HTTP server. Run `uv run orionis docs:application-info` from [the complete example](/en/application#application-example): its handler receives the application with eager providers ready. Do not add `app.boot()` or `app.aclose()` calls inside the command to repeat or close the lifecycle owned by the CLI.

For a host integrating Orionis without either server or CLI, these headless ownership APIs are available:

```text
async boot() -> Self
async aclose() -> None
```

`boot()` ensures creation, awaits eager providers and acquires shared outbound HTTP and failure-observation resources for that owner. It does not construct HTTP/CLI kernels, execute their callbacks or start the scheduler. The host acquiring ownership must release it through `aclose()` in its `finally`; do not transfer that responsibility to an arbitrary controller or service.

`aclose()` releases headless ownership and, when it is the final owner, drains supervised work and closes shared reporting resources. Other runtimes retain resources they still own. It does not scan every service for `close()`/`aclose()`, execute HTTP/CLI callbacks or undo creation. Application-owned resources need explicit cleanup in their owning component.

Async eager startup is coordinated through a lock in registration order. A failed or cancelled provider stays pending for a possible retry: initialization must tolerate partial execution. See [providers](/en/application/container/providers) for a complete example inside the existing bootstrap.

Use this only in an isolated host that owns startup and shutdown. The normal HTTP and CLI runtimes already own these steps.

```python
async def read_from_host(app):
    await app.boot()
    try:
        return app.config("app.name")
    finally:
        await app.aclose()
```

<a id="lifespan-events"></a>

## 4. Startup and shutdown callbacks

Callbacks add application behavior to lifecycle events. The project includes `bootstrap/lifespan.py` and calls `register_lifespan_callbacks(app)` from `bootstrap/app.py`.

The actual API is:

```text
def on(
    self,
    lifespan: Lifespan,
    *callbacks: Callable[..., Any] | Callable[..., Awaitable[Any]],
    runtime: Runtime | None = None,
) -> Self:
    ...
```

| Argument | Usage |
|---|---|
| `lifespan` | A `Lifespan` member: `STARTUP` or `SHUTDOWN`. A plain string does not replace the enum. |
| `*callbacks` | One or more callables. Sync and async functions are supported; they run through `await app.invoke(callback)`, with injection of annotated dependencies. |
| `runtime=None` | Global callback: participates in both HTTP and CLI events. |
| `runtime=Runtime.HTTP` | Participates only in the HTTP server lifecycle, including WebSocket. |
| `runtime=Runtime.CLI` | Participates only in calls to `handleCommand()`. |

`on()` returns the application. It rejects an incorrectly typed event with `TypeError`, missing callbacks with `ValueError` and a non-callable item with `TypeError`. Callbacks must be storable in a set. Use functions or callable instances supported by `invoke()`, rather than classes. `runtime=None` selects the global group; `Runtime.HTTP`/`Runtime.CLI` and exact strings `"http"`/`"cli"` are valid. An unknown runtime raises `ValueError`; another runtime type raises `TypeError`.

<a id="lifespan-enums"></a>

### Available events and runtimes

`from orionis.foundation.enums import Lifespan, Runtime`

| Enum | Members and values |
|---|---|
| `Lifespan` | `STARTUP = "lifespan.startup"`, `SHUTDOWN = "lifespan.shutdown"`. |
| `Runtime` | `HTTP = "http"`, `CLI = "cli"`. |

Both are `StrEnum`. There is no separate per-request event or `Runtime` variant for MCP or WebSocket: their transport determines the runtime handling them.

### Dependency injection in callbacks

Save this complete module as `bootstrap/application_events.py`. Inside the existing registration function in `bootstrap/lifespan.py`, import `register_application_events` from that module and add `register_application_events(app)`, retaining all current callbacks:

```python
"""Register additional lifecycle diagnostics without replacing existing callbacks."""

from orionis.foundation.contracts.application import IApplication
from orionis.foundation.enums import Lifespan, Runtime
from orionis.logging.contracts.logger import ILogger


async def on_docs_http_startup(app: IApplication, logger: ILogger) -> None:
    """Record HTTP startup before kernel publication.

    Parameters
    ----------
    app : IApplication
        Application whose eager providers have completed startup.
    logger : ILogger
        Configured application logger.

    Returns
    -------
    None
        Record the public application name without assuming HTTP readiness.
    """
    message = f"application-docs: HTTP starting {app.config('app.name')}"
    logger.info(message)


async def on_docs_http_shutdown(logger: ILogger) -> None:
    """Record HTTP shutdown through the still-owned logging service.

    Parameters
    ----------
    logger : ILogger
        Configured application logger available before runtime cleanup.

    Returns
    -------
    None
        Record completion of this diagnostic callback.
    """
    logger.info("application-docs: HTTP shutdown callback")


async def on_docs_cli_startup(logger: ILogger) -> None:
    """Record startup of the CLI lifecycle.

    Parameters
    ----------
    logger : ILogger
        Configured application logger.

    Returns
    -------
    None
        Record the event without writing to protocol stdout.
    """
    logger.info("application-docs: CLI startup callback")


async def on_docs_cli_shutdown(logger: ILogger) -> None:
    """Record shutdown of the CLI lifecycle.

    Parameters
    ----------
    logger : ILogger
        Configured application logger available before cleanup.

    Returns
    -------
    None
        Record completion of this diagnostic callback.
    """
    logger.info("application-docs: CLI shutdown callback")


def register_application_events(app: IApplication) -> None:
    """Add diagnostics to the existing application's HTTP and CLI events.

    Parameters
    ----------
    app : IApplication
        Application already configured by the project bootstrap.

    Returns
    -------
    None
        Register callbacks without invoking them or replacing earlier ones.
    """
    app.on(Lifespan.STARTUP, on_docs_http_startup, runtime=Runtime.HTTP)
    app.on(Lifespan.SHUTDOWN, on_docs_http_shutdown, runtime=Runtime.HTTP)
    app.on(Lifespan.STARTUP, on_docs_cli_startup, runtime=Runtime.CLI)
    app.on(Lifespan.SHUTDOWN, on_docs_cli_shutdown, runtime=Runtime.CLI)
```

Registration does not execute a function. The `app` dependency is resolved when the event occurs. Callbacks stay in memory and are not restored from compiled JSON: the bootstrap module must register them again in every process.

You can register callbacks after `create()`; that method does not lock `on()`. They must be registered before the event you want to observe. Adding one after startup does not replay the earlier event.

```python
async def run_callback(app, callback):
    return await app.invoke(callback)
```

<a id="callback-order"></a>

### Ordering and deduplication

The framework unions the global set with the runtime set, then executes their members sequentially. **Registration order is not guaranteed**, either between global and specific callbacks or within a group. Registering the same function in both groups runs it once for that event.

When two operations depend on each other, write their sequence inside a single callback. Do not assume shutdown callbacks run in reverse startup order. Registration retains the original functions; `app.invoke()` does not provide an enter/exit mechanism for generator or async-generator callbacks: use `async def` for asynchronous work and an explicit `SHUTDOWN` callback for cleanup.

<a id="http-startup"></a>

## 5. HTTP server lifecycle

With ASGI, the server sends a startup event; with RSGI, it calls the initialization hook. Both reach the same process:

```mermaid
flowchart TD
    A["Server startup"] --> B["Await eager async providers"]
    B --> C["Start presentation generator"]
    C --> D["Global and HTTP callbacks through invoke"]
    D --> E["Build and boot KernelHTTP once"]
    E --> F["Publish handleASGI and handleRSGI"]
    F --> G["Finish startup presentation"]
    G --> H["Acknowledge startup to server"]
    H --> I["HTTP requests and WebSocket connections"]
    I --> J["Server shutdown"]
    J --> K["Before-shutdown presentation"]
    K --> L["Global and HTTP shutdown callbacks"]
    L --> M["Uptime summary; acknowledge shutdown"]
```

Startup callbacks run before the HTTP kernel is built. The kernel loads routes, prepares handlers and middleware, creates adapters and registers internal cleanup where applicable. Only then are both protocol handlers published. Callbacks can consume registered services, but must not assume the kernel is ready at that point.

If a request arrives before lifespan has run, dispatch can initialize the kernel on demand. This path does not replay HTTP startup callbacks; use a server that manages the lifecycle correctly. See [ASGI and RSGI entry points](/en/application/server-entrypoints).

The kernel maintains one scope per HTTP request and per WebSocket connection. An HTTP request retains its scope during response generation and transmission; its `Request` is closed in `finally`. A WebSocket connection keeps its scope for the connection lifetime and closes the socket when it ends. Requests rejected early by policies or capacity may finish before opening a scope. Details are covered in [Scopes and concurrency](/en/application/container/scopes-and-concurrency).

When WebSocket routes exist, the kernel registers cancellation and cooperative cleanup of active WebSocket connections during HTTP shutdown. Cleanup waiting is limited to five seconds. Other framework resources can register their own callbacks; this does not automatically close every service in the container.

<a id="cli-lifecycle"></a>

## 6. Lifecycle of a CLI execution

The `uv run orionis` entry point loads the existing application from the project's `bootstrap.app` and dispatches its command arguments through `app.handleCommand(...)` on the framework-managed loop. Its public signature is:

```text
async def handleCommand(self, args: list[str] | None = None) -> int:
    ...
```

```mermaid
flowchart TD
    A["orionis: import bootstrap.app"] --> B["handleCommand: reserve protocol output if needed"]
    B --> C["Build and boot CLI kernel if absent"]
    C --> D["CLI startup: pending eager providers"]
    D --> E["Global and CLI startup callbacks"]
    E --> F["KernelCLI selects command"]
    F --> G["Reactor: isolated scope and execution"]
    G --> H["Exit command scope"]
    H --> I["finally: global and CLI shutdown callbacks"]
    I --> J["Return exit code"]
```

CLI kernel boot happens before CLI startup. That kernel obtains Reactor; pending eager providers and startup callbacks are completed afterward. Reactor opens the command's isolated scope when executing it. Repeated `handleCommand()` calls reuse the kernel, while startup and shutdown events repeat.

The shutdown `finally` begins after CLI startup finishes successfully. If kernel construction or a startup callback fails, that `finally` is not entered. When a command raises after execution begins, shutdown is still attempted. A secondary shutdown error is observed without replacing the original exception. If execution returned normally, a shutdown failure propagates instead of returning the command status. Each concurrent command keeps its own runtime ownership; logging resources close when the final owner finishes.

To invoke a command from another component, normally use [Reactor](/en/console/reactor-and-injection). `Reactor.call()` executes the command within its scope; it does not replay the application callbacks of `handleCommand()`.

Use this only in an isolated host that owns startup and shutdown. The normal HTTP and CLI runtimes already own these steps.

```python
async def list_commands(app):
    return await app.handleCommand(["list"])
```

```python
async def inspect_cli(reactor):
    return await reactor.call("list")
```

<a id="failures-and-ownership"></a>

## 7. Failures, concurrency and resource ownership

A failure while loading configuration, registering providers or running their boot propagates. A failed eager async provider remains pending. A failing startup callback stops the remaining startup callbacks. Shutdown attempts every callback after ordinary failures and retains the first error for propagation. Resources already opened by other callbacks are not automatically rolled back.

In ASGI, an ordinary startup/shutdown exception produces `lifespan.startup.failed` or `lifespan.shutdown.failed` and ends that lifespan loop. Cancellation is not converted into these ordinary-exception messages. In RSGI, hooks propagate the error to the server. Readiness states are published only when the relevant preparation finishes.

Each kernel's initialization and pending provider boot use asynchronous locks to coordinate concurrent tasks in a worker's event loop. These locks do not make the entire application thread-safe or synchronize separate processes. Callbacks have no general exactly-once guarantee across several concurrent lifecycle calls; do not use concurrent `handleCommand()` calls as a mutex for application resources.

For resources you own:

- Open and close the resource through callbacks or its owning component, using injected dependencies and a recovery strategy for incomplete startup.
- Use `try/finally` inside a task or handler when the resource lives only for that operation.
- Do not rely on shutdown to persist essential data after forced process termination.
- A container singleton does not imply automatic invocation of its `close()`/`aclose()` method. Scope exit removes that context's references; resource cleanup remains explicit.

Built-in startup/shutdown presentation is covered under [Entry points](/en/application/server-entrypoints#lifespan-presentation). Initial configuration is detailed in [Bootstrap options](/en/application/bootstrap), and inspection APIs in [Application reference](/en/application/api).

```python
def count_rows(stream):
    try:
        return sum(1 for row in stream if row.strip())
    finally:
        stream.close()
```
