---
title: "ASGI and RSGI entry points"
description: "The exported application, Orionis server, HTTP and WebSocket protocols and startup and shutdown events."
editUrl: true
lastUpdated: false
---

Orionis exposes the same application instance through ASGI and RSGI. The server receives connections and lifecycle events; `Application` directs them to the HTTP kernel. Your routes and controllers use Orionis APIs without implementing the server protocol.

<a id="application-target"></a>

## The exported application

The project entry point is **`bootstrap.app:app`**:

- `bootstrap.app` is the `bootstrap/app.py` module.
- `app` is the instance created and exported by that module.
- The final `app.create()` call prepares configuration and provider registration. The server completes HTTP startup.

Inspect the existing application's `bootstrap/app.py`: retain its exported `app` instance, final `create()` call, routes, providers and options. This guide needs no alternative bootstrap. Registered route files must exist. Use [the complete controller](/en/application#application-example) to observe the serving instance.

Adapt the existing declarations in `bootstrap/app.py` before its final creation step. Keep the routes and options already used by the project.

```python
def finish_bootstrap(app):
    return app.create()
```

<a id="entry-point-property"></a>

### Inspect `entryPoint`

`app.entryPoint -> str | None` derives the module from the file that called `create()` and appends `:app`. It returns `None` before application creation. With the default bootstrap, it returns `"bootstrap.app:app"`.

The method does not discover arbitrary variable names: its suffix is always `:app`. Moving the `create()` call also changes the calculated module. Keep that call in the file exporting `app`, especially when using `serve`, which uses this property as its target.

<a id="serve"></a>

## Select an interface when starting the server

Run one of these alternatives from the project root:

```shell
uv run orionis serve
```

The effective default interface is `rsgi`. To select ASGI explicitly:

```shell
uv run orionis serve --interface asgi --port 8001
```

To select RSGI explicitly:

```shell
uv run orionis serve --interface rsgi
```

`--interface` has the `-i` alias and only accepts `asgi` or `rsgi`. `--port` has the `-p` alias. `--host` selects the bind address. The other command-specific options are `--hot`, `--vite-port`, `--log`, `--debugger`, `--debug-port`, `--debug-wait`, `--no-reload` and `--export`. See their effects and platform differences in the [complete `serve` reference](/en/console/built-in-application#command-serve).

`serve` prepares Granian using `app.entryPoint`. `--host` and `--port` override `APP_HOST` and `APP_PORT` in `.env`. With neither set, `serve` checks `app.host` and `app.port`. The defaults are port `8000` and host `127.0.0.1` outside production or `0.0.0.0` in production. With `--hot`, use a loopback host and optionally set `VITE_PORT` for Vite. The **Orionis HTTP Server** panel lists the application and Vite URLs. `--no-reload` or [`--debugger`](/en/console/built-in-application#serve-debugger) disables automatic HTTP worker restarts while Vite continues to handle frontend edits. Production disables worker reload. Paths containing spaces remain valid.

```shell
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8001 --no-reload --export
uv run orionis serve --interface rsgi --host 127.0.0.1 --port 8001 --no-reload --export
```

`--export` lets you inspect the command without opening a socket. Choose an interface and omit `--export` to start one server, or use the server already running. Request `/api/demo/application-info` from [the complete example](/en/application#application-example), supplying any headers the application requires; both protocols expose the same fields and injection.

The launcher keeps the CLI lifecycle active while supervising the HTTP worker. Windows uses one worker; elsewhere development uses one and production uses the available CPU count. On Windows an attached debugger with reload disabled allows serving in-process. Its RSGI variant awaits startup and shutdown on the active loop without nesting `run_until_complete()`. The launcher coordinates worker shutdown before returning; Ctrl+C requests that shutdown. See [serve](/en/console/built-in-application#command-serve) for all options and [deployment](/en/deployment) for production.

<a id="asgi"></a>

## ASGI: scopes and messages

The application implements this signature:

```text
async def __call__(
    self,
    scope: dict,
    receive: Callable[[], Awaitable[dict[str, Any]]],
    send: Callable[[dict[str, Any]], Awaitable[None]],
) -> Any | None:
    ...
```

The server supplies `scope`, `receive` and `send`; do not construct them in a route.

| `scope["type"]` | Destination |
|---|---|
| `"lifespan"` | Application startup and shutdown events. |
| `"http"` | HTTP kernel, request adaptation, middleware and handler. |
| `"websocket"` | HTTP kernel and WebSocket connection lifecycle. |
| Another value | The application returns `None` without dispatching a handler. |

```mermaid
flowchart TD
    A["ASGI server"] --> B["Application.__call__"]
    B --> C{"scope.type"}
    C -- "lifespan" --> D["Application startup/shutdown"]
    C -- "http" --> E["KernelHTTP.handleASGI"]
    C -- "websocket" --> F["KernelHTTP: WebSocket connection"]
    E --> G["Adapt request and resolve route"]
    G --> H["Middleware and handler"]
    H --> I["Adapt response and send ASGI messages"]
    F --> J["Connection scope, handler and cleanup"]
```

### Lifespan messages

On `lifespan.startup`, Orionis awaits eager providers, runs callbacks and prepares the kernel. Successful completion sends `lifespan.startup.complete`. An ordinary exception sends `lifespan.startup.failed` with `message=str(error)` and ends the loop.

`lifespan.shutdown` runs shutdown callbacks, sends `lifespan.shutdown.complete` and returns. An ordinary error produces `lifespan.shutdown.failed`. Repeated startup within the same lifespan conversation is acknowledged without repeating callbacks. `lifespan.disconnect` ends that conversation, while unrecognized types are ignored.

This duplicate-startup protection belongs to the lifespan conversation; it is not a global lock around every possible startup. If your server or tests omit lifespan, first dispatch can prepare the kernel, but does not replace HTTP startup callbacks.

<a id="rsgi"></a>

## RSGI: protocol and server hooks

RSGI uses the same instance's special methods:

```text
async def __rsgi__(
    self,
    scope: Scope,
    protocol: HTTPProtocol | WebsocketProtocol | ProtocolError | ProtocolClosed,
) -> object:
    ...


def __rsgi_init__(self, loop: asyncio.AbstractEventLoop) -> None:
    ...


def __rsgi_del__(self, loop: asyncio.AbstractEventLoop) -> None:
    ...
```

These names and objects belong to the server contract. They are not methods to call from a controller:

| Entry | Behavior |
|---|---|
| `__rsgi_init__(loop)` | The server supplies its loop; Orionis runs HTTP startup with interface `"rsgi"` through `run_until_complete()`. |
| `__rsgi__(scope, protocol)` | Dispatches `scope.proto == "http"` or `"ws"` to the kernel. Other protocols return `None`. |
| `__rsgi_del__(loop)` | Runs HTTP shutdown through the supplied loop. |

The kernel creates the RSGI transport adapter and uses `handleRSGI()` for HTTP or its WebSocket flow for `"ws"`. Route definitions, injected services and controller actions remain the same.

Synchronous hooks require the server to control the loop at that moment. Do not call them inside an async method to start or stop the application. In particular, `await app.boot()` is the public API for completing providers in headless usage; it does not equal RSGI startup.

Inside an RSGI adapter, forward the server objects to the initialized HTTP kernel.

```python
async def forward_http(kernel, scope, protocol):
    return await kernel.handleRSGI(scope, protocol)
```

<a id="kernels"></a>

## The boundary between application and kernels

Core configuration defines two kernels. `get_core_kernels_mapping() -> MappingProxyType` returns the immutable metadata map; `CORE_KERNELS` exposes that map:

| Key | Registered class |
|---|---|
| `KernelHTTP` | `orionis.http.kernel.KernelHTTP`. |
| `KernelCLI` | `orionis.console.kernel.KernelCLI`. |

The application imports classes from that metadata, constructs them through the container and checks their `IKernelHTTP` or `IKernelCLI` contracts. A type not implementing the contract raises `TypeError`. A missing CLI kernel raises `RuntimeError`; a missing HTTP entry has no such specific conversion and accessing its metadata can raise `KeyError`.

HTTP startup calls `await kernel.boot()` and publishes both handlers only when it finishes. CLI startup accepts `boot(application)` and awaits its result if awaitable. Each initialization shares its own lock so concurrent first dispatches cannot publish incomplete kernels.

These entries belong to core integration; `bootstrap/app.py` does not offer a `withKernel()` method or a public selector to replace them. Customize application behavior through providers, middleware, routes, callbacks and the exception handler.

Use this only in an isolated host that owns startup and shutdown. The normal HTTP and CLI runtimes already own these steps.

```python
async def read_from_host(app):
    await app.boot()
    try:
        return app.config("app.name")
    finally:
        await app.aclose()
```

```python
from orionis.foundation.core_kernels import get_core_kernels_mapping

print(get_core_kernels_mapping().keys())
```

<a id="disconnects"></a>

## Disconnects, cancellation and long responses

Without extra monitoring, Application delegates HTTP handling directly within the server task. Cancelling that task propagates cancellation through the handler and its `finally` blocks.

`http.monitor_disconnects=True` enables HTTP monitoring. Compiled endpoint policies can also enable monitoring for specific paths. The setting must be a `bool` when configured; a non-`None`, non-boolean value makes `create()` raise `TypeError`.

- In ASGI, an additional consumer dispatches incoming messages to the handler through a bounded queue. It can keep eight queued messages and one waiting to enter; disconnect detection pauses while that queue is full.
- In RSGI, a task awaits `protocol.client_disconnect()` and requests handler cancellation when the client disconnects.
- The monitoring task is awaited and cleaned up when processing ends. Cancellation attributed to that disconnect returns `None`; server cancellation and transport errors propagate.
- WebSocket uses its own connection lifecycle and does not pass through this additional HTTP monitor.

Configure this policy through [bootstrap](/en/application/bootstrap) or HTTP configuration. For streaming and SSE, retain `try/finally` in your application's generators and see [HTTP responses](/en/http/responses) and [Realtime, WebSocket and SSE](/en/realtime).

<a id="lifespan-presentation"></a>

## Startup and shutdown presentation

Foundation wraps HTTP callbacks with two internal presentation generators. They are not a resource-registration mechanism and do not replace `app.on(...)`:

| Function | Signature and effect |
|---|---|
| `before_startup_orionis_generator()` | `-> None`: displays the initial startup panel. |
| `after_startup_orionis_generator(host: str, port: int)` | `-> None`: displays address, date, timezone, PID, loop and interface. Server launch metadata adjusts the presented address and interface. |
| `startup_orionis_generator(app: IApplication)` | `-> Generator[None]`: displays the before panel, yields, then displays the result after kernel preparation finishes. |
| `before_shutdown_orionis_generator()` | `-> None`: displays the before-shutdown panel. |
| `after_shutdown_orionis_generator(start_at: int)` | `-> None`: calculates elapsed time from the nanosecond timestamp and displays days, hours, minutes, seconds and milliseconds. |
| `shutdown_orionis_generator(app: IApplication)` | `-> Generator[None]`: yields between the before panel and the summary after shutdown. |

The application uses these wrappers only in the HTTP lifecycle. Wrappers display their content when `app.isDebug()` is true and `app.isProduction()` is false. If callbacks or kernel preparation fail, the generator's later step is not reached. Duration is calculated from `app.startAt`, set when constructing the application.

Complete the walkthrough with [Application lifecycle and resource ownership](/en/application/lifecycle), [Bootstrap options](/en/application/bootstrap) and [Scopes and concurrency](/en/application/container/scopes-and-concurrency).

```python
from orionis.foundation.enums import Lifespan, Runtime


def register_startup(app):
    def check_routes():
        print(app.routingPaths("api"))

    app.on(Lifespan.STARTUP, check_routes, runtime=Runtime.HTTP)


def runtime_flags(app):
    return app.isProduction(), app.isDebug(), app.underMaintenance()
```

These two independent previews only exercise the presentation functions in a local integration test. Let the server own its normal lifecycle.

```python
from orionis.foundation.lifespan.startup import (
    before_startup_orionis_generator,
    after_startup_orionis_generator,
    startup_orionis_generator,
)
from orionis.foundation.lifespan.shutdown import (
    before_shutdown_orionis_generator,
    after_shutdown_orionis_generator,
    shutdown_orionis_generator,
)


def preview_panels(app):
    before_startup_orionis_generator()
    after_startup_orionis_generator("127.0.0.1", 8000)
    before_shutdown_orionis_generator()
    after_shutdown_orionis_generator(app.startAt)


def preview_generators(app):
    for panels in (startup_orionis_generator(app), shutdown_orionis_generator(app)):
        next(panels)
        next(panels, None)
```
