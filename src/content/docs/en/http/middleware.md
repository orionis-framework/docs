---
title: "HTTP middleware"
description: "Create HTTP middleware, process requests and responses, register global or route-specific classes and understand their execution order."
editUrl: true
lastUpdated: false
---

Middleware intercepts an HTTP request and can run logic before and after the next component in the chain: another middleware or the controller. It shares behavior across actions without repeating their logic.

Typical uses include authentication and authorization, access conditions, request logging, header manipulation and processing-time measurement. Each middleware decides whether to continue the chain or return a response immediately.

## Creating middleware with the CLI

Integrate the middleware class with your application's existing HTTP pipeline. If you need a new class and its target path is free, the generator is optional; an existing class needs only the relevant behavior and registration.

```bash
uv run orionis make:http-middleware global
```

The local `reactor` compatibility launcher delegates to the same CLI.

```bash
uv run python reactor make:http-middleware global
```

This generates `app/http/middleware/global_middleware.py` with `GlobalMiddleware`. Existing skeletons may already include it. Use **`uv run orionis ...`** for application commands.

The command's only argument is `name`: a required positional string with no default value. The generator defines no options of its own; `-h` or `--help` display help.

Use `snake_case` names. The generator appends `_middleware` to the filename and `Middleware` to the class when missing, and supports subdirectories:

| Input name | Class | Generated file |
| --- | --- | --- |
| `global` | `GlobalMiddleware` | `app/http/middleware/global_middleware.py` |
| `timing` | `TimingMiddleware` | `app/http/middleware/timing_middleware.py` |
| `access/check_access` | `CheckAccessMiddleware` | `app/http/middleware/access/check_access_middleware.py` |

The destination uses the `app_http_middleware` application path; customizing that path changes the generator's destination. It creates intermediate directories but does not overwrite existing files. Use valid relative names: absolute paths and `..` segments are rejected.

:::note
Passing `GlobalMiddleware` produces `globalmiddleware.py`: the generator does not split PascalCase words. Use `global` or `global_middleware` to obtain `global_middleware.py`.
:::

## Middleware structure

The template generates public imports, a `BaseMiddleware` subclass and a `handle()` method that delegates the request. This example preserves the generated delegation behavior.

```python
from orionis.http import BaseMiddleware, NextCallable, Request, Response


class GlobalMiddleware(BaseMiddleware):
    """Delegate incoming HTTP requests."""

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """
        Delegate the request without modifying it.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument callable for continuing the middleware chain.

        Returns
        -------
        Response
            Response returned by the next middleware or route handler.
        """
        return await call_next()
```

- **`BaseMiddleware`** defines the HTTP base class. Implement `handle()`; its base implementation raises `NotImplementedError`.
- **`async def handle()`** receives the request and its continuation, processes the layer and returns a `Response`.
- **`request`** is the same `Request` instance received by subsequent layers. Share data for that request through `request.state`.
- **`NextCallable`** represents `Callable[[], Awaitable[Response]]`: call it without arguments and await its result.
- **`await call_next()`** executes the next layer or final handler. When it completes, its response returns to this middleware.
- **`Response`** is the HTTP response you must return, whether continuing or responding early.

This middleware delegates without modifying the request or response. It does not itself transmit the response to the client.

## Before logic and early responses

Generate the files for the following examples:

```bash
uv run orionis make:http-middleware client_context
uv run orionis make:http-middleware response_header
uv run orionis make:http-middleware timing
```

In `app/http/middleware/client_context_middleware.py`, require a header before continuing:

```python
from orionis.http import BaseMiddleware, NextCallable, Request, Response, response


class ClientContextMiddleware(BaseMiddleware):
    """Require a client identifier before dispatch."""

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """Process the request and return the downstream or early response.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument asynchronous continuation.

        Returns
        -------
        Response
            Response returned to the preceding layer.
        """
        client_id = request.headers.get("X-Client-Id")
        if not client_id:
            return response.json(
                {"message": "X-Client-Id is required."},
                status_code=400,
            )

        request.state.client_id = client_id
        return await call_next()
```

The middleware receives the request, checks the header and stores the identifier in `request.state` for subsequent components. This example validates an input requirement; use the [authentication](/en/authentication) mechanisms to authenticate an identity.

When the header is missing, it returns a JSON `400` response without calling `call_next()`. Subsequent layers and the controller do not execute. Earlier middleware already awaiting their continuation receive that response and may execute their after logic.

## After logic

In `app/http/middleware/response_header_middleware.py`, capture the response and modify its headers:

```python
from orionis.http import BaseMiddleware, NextCallable, Request, Response


class ResponseHeaderMiddleware(BaseMiddleware):
    """Add an application header to responses."""

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """Process the request and return the downstream or early response.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument asynchronous continuation.

        Returns
        -------
        Response
            Response returned to the preceding layer.
        """
        response = await call_next()
        response.setHeader("X-Application", "Orionis")
        return response
```

`setHeader()` replaces the header value and returns `None`; return the `response` object after modifying it. The response may come from the controller or another middleware that stopped the chain.

After logic executes when control returns from `await call_next()`, before transmission to the client. It does not measure complete delivery of a streaming response or act as a task after sending. See [Responses](/en/http/responses) for other supported operations.

## Before and after logic in one middleware

In `app/http/middleware/timing_middleware.py`, measure the execution of subsequent layers:

```python
from time import perf_counter
from orionis.http import BaseMiddleware, NextCallable, Request, Response


class TimingMiddleware(BaseMiddleware):
    """Measure downstream request processing."""

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """Process the request and return the downstream or early response.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument asynchronous continuation.

        Returns
        -------
        Response
            Response returned to the preceding layer.
        """
        started_at = perf_counter()
        response = await call_next()
        elapsed_ms = (perf_counter() - started_at) * 1000
        response.setHeader("X-Process-Time-Ms", f"{elapsed_ms:.3f}")
        return response
```

The clock starts before continuing; the calculation and header are added when control returns. This wraps the next component's execution. The value includes subsequent layers and the handler, until they return their response.

`started_at` is a local variable. The kernel may reuse a middleware instance across requests: keep request-specific data in local variables or `request.state`, throughout concurrent execution.

## Dependency injection in middleware

Orionis constructs middleware through the container, so you can receive annotated services in `__init__`. In `app/services/duration_formatter.py`, define a service without request state:

```python
class DurationFormatter:
    """Format processing durations."""

    def milliseconds(self, seconds: float) -> str:
        """Format seconds as milliseconds.

        Parameters
        ----------
        seconds : float
            Elapsed duration in seconds.

        Returns
        -------
        str
            Milliseconds rounded to three decimal places.
        """
        return f"{seconds * 1000:.3f}"
```

In `app/http/middleware/timed_response_middleware.py`, request that service in the constructor:

```python
from time import perf_counter

from app.services.duration_formatter import DurationFormatter
from orionis.http import BaseMiddleware, NextCallable, Request, Response


class TimedResponseMiddleware(BaseMiddleware):
    """Format downstream timing with an injected service."""

    def __init__(self, formatter: DurationFormatter) -> None:
        """Store the shared duration formatter.

        Parameters
        ----------
        formatter : DurationFormatter
            Stateless formatting service.

        Returns
        -------
        None
            Retain the injected dependency.
        """
        self._formatter = formatter

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """Process the request and return the downstream or early response.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument asynchronous continuation.

        Returns
        -------
        Response
            Response returned to the preceding layer.
        """
        started_at = perf_counter()
        response = await call_next()
        response.setHeader(
            "X-Process-Time-Ms",
            self._formatter.milliseconds(perf_counter() - started_at),
        )
        return response
```

For example, in `routes/api.py`:

```python
from app.http.middleware.timed_response_middleware import TimedResponseMiddleware
from orionis.http import JSONResponse, response
from orionis.support.facades import Route


async def timed_status() -> JSONResponse:
    """Return the sample route data.

    Returns
    -------
    JSONResponse
        JSON payload for this route.
    """
    return response.json({"status": "ok"})


Route.get("/timed-status", timed_status).middleware(TimedResponseMiddleware)
```

`GET /timed-status` returns the status and the header calculated with the injected service. `DurationFormatter` is concrete and auto-constructible; abstract contracts need a [container binding](/en/application/container/bindings-and-invocation).

**`handle()` keeps the `handle(request, call_next)` signature**. The kernel calls it directly; adding a third service parameter does not enable injection. Use the constructor for those services and the `request` parameter for current request data.

Instances are prepared during startup and reused. Their dependencies must be resolvable at that point and safe to share across requests. Do not request `Request` or services requiring an active HTTP scope in this constructor. Keep timers, users, and other request data in local variables or `request.state`.

## Registering global middleware

For middleware that genuinely applies globally, extend the existing application's global registration before its next startup; keep other middleware and bootstrap settings. Route-specific behavior can stay on its route instead. The fragment references the existing `app` instance:

```python
from app.http.middleware.global_middleware import GlobalMiddleware
from app.http.middleware.timing_middleware import TimingMiddleware

app.withMiddleware(
    GlobalMiddleware,
    TimingMiddleware,
)
```

For a single class, use `app.withMiddleware(GlobalMiddleware)`. The method accepts classes as individual arguments, preserves their order and avoids duplicate registrations. Pass classes without instantiating them.

Registration stores configuration; it does not execute `handle()` at that point. Middleware are incorporated into HTTP routes during compilation, and the kernel prepares their instances through the container during startup.

:::note[Global middleware scope]
Application-global middleware execute on the HTTP routes that include them, after resolving the route and establishing its API or WEB context. Internal proxies, maintenance, security, CORS and rate limiting checks are earlier kernel layers.

Early kernel responses, automatic `OPTIONS` and unresolved routes with their possible fallback do not pass through application-global middleware. They are not added to WebSocket routes either. See the [API and WEB flows](/en/http/routing#automatic-api-layers) for the distinction.
:::

When changing registrations in an application with compiled configuration, review [cache invalidation and process restart](/en/application/paths-and-caching).

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

## HTTP CORS

HTTP CORS uses these defaults:

```dotenv
CORS_ALLOW_ORIGINS="list:['*']"
CORS_ALLOW_METHODS="list:['*']"
CORS_ALLOW_HEADERS="list:['*']"
```

These correspond to `allow_origins`, `allow_methods` and `allow_headers` in `Cors`. Wildcard methods include `DELETE`, `GET`, `HEAD`, `OPTIONS`, `PATCH`, `POST`, `PUT`, and `QUERY`. For wildcard headers, preflight responses reflect the requested header list when present.

Empty lists for these three options are also normalized to `["*"]`. `expose_headers` retains `[]` and `allow_credentials` retains `False`. To restrict methods or headers, declare explicit values. For example, to permit `GET` and JSON `POST` requests with an `Authorization` header, add or adjust the `cors` field in your existing `BootstrapHTTP` class in `config/http.py`:

```python
from dataclasses import dataclass, field
from orionis.foundation.config.http import HTTP, Cors


@dataclass(frozen=True, kw_only=True)
class BootstrapHTTP(HTTP):
    """Configure HTTP policies for the application."""

    cors: Cors | dict = field(
        default_factory=lambda: Cors(
            allow_origins=["*"],
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type", "Authorization"],
            allow_credentials=False,
        ),
    )
```

Keep the other fields in your existing configuration. CORS is an internal kernel layer; it does not require registration through `app.withMiddleware()`. For cross-origin cookies with credentials, configure explicit origins and `allow_credentials=True`: the framework rejects credentials combined with `allow_origins=["*"]`.

These defaults belong to HTTP. [WebSocket](/en/realtime/websocket) and [MCP](/en/mcp/stdio-and-configuration#allowed-http-origins) use their own origin policies. Core `McpConfig` defaults to `[]`; configure each trusted browser origin explicitly. Setting the shared `CORS_ALLOW_ORIGINS` variable to `["*"]` fails MCP configuration validation. For applications using MCP, provide explicit origins in the shared variable or configure each protocol separately. Use [`serve --host`](/en/console/built-in-application#command-serve) to change the server's bind address.

## Built-in HTTP policies

The `HTTP` entity groups `security`, `proxies`, `rate_limit`, `cors`, `csrf`, `body_limits`, and `websocket`. Configure those fields in `config/http.py`; the kernel installs their internal layers. For example, merge these fields into your existing `BootstrapHTTP` class, keeping any other application options:

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http import HTTP, HTTPRateLimit, HTTPSecurity


@dataclass(frozen=True, kw_only=True)
class BootstrapHTTP(HTTP):
    """Configure HTTP policies for the application."""

    security: HTTPSecurity | dict = field(
        default_factory=lambda: HTTPSecurity(
            allowed_hosts=["localhost", "127.0.0.1", "api.example.com"],
        ),
    )
    rate_limit: HTTPRateLimit | dict = field(
        default_factory=lambda: HTTPRateLimit(
            rate_limit_enabled=True,
            rate_limit_requests=60,
            rate_limit_window_seconds=60,
        ),
    )
    monitor_disconnects: bool = True
```

This example accepts the listed hosts and limits each resolved client IP to 60 accepted requests in a sliding 60-second window. These explicit values override the corresponding environment defaults. Restart workers after configuration changes and refresh [compiled bootstrap](/en/application/paths-and-caching) when used.

### Request admission and shared policy order

An endpoint-specific policy can answer before admission. The kernel then reserves a worker-local execution slot. Exhausted capacity returns `503` with `Retry-After: 1` before opening a request scope. `HTTP_MAX_CONCURRENT_REQUESTS` defaults to `128`.

Inside an admitted request scope, the normal order is as follows.

1. Resolve trusted-proxy client IP and scheme.
2. Check maintenance, with exemptions for the health path and packaged page assets.
3. Validate headers and Host.
4. Process CORS preflight or packaged assets.
5. Check declared body framing and size.
6. Apply the enabled per-IP rate limit.
7. Resolve the route and create `Request`.
8. Run web or API context layers, followed by application, group, and route middleware.

Earlier responses finish the remaining pipeline. `Content-Length` framing errors return `400`; a declared oversized body returns `413`. Body readers enforce their own incoming and materialization limits. See [request data and limits](/en/http/requests).

### Automatic web and API contexts

| Route profile | Context prepared before registered HTTP middleware |
| --- | --- |
| Web | Session, CSRF, then session identity. |
| API | Bearer identity through `auth.api_guard`, initially `token`, or the route's `.authGuard(...)` selection. |
| `.public()` | Direct execution of the registered middleware stack. |

Identity resolution allows guests. Add authentication and authorization middleware to require an identity or permission. A public route retains applicable shared kernel checks and its registered application, group, and route middleware. Excluding a class with `.withOutMiddleware()` affects that registered stack.

JWT is optional and disabled initially. After configuring `auth.jwt.enabled` and installing the `jwt` extra, select `.authGuard("jwt")` on a non-public API route, or set `auth.api_guard="jwt"`. `AuthenticateJwtMiddleware` requires that identity. HTTP startup rejects JWT resolver middleware on web or public routes and guards conflicting with the route's identity pipeline. On a public route, generic identity middleware uses `auth.default` until an earlier explicit resolver establishes another guard. HTTP startup rejects an implicit JWT selection in that stack too. Authentication is resolved on request entry, so long-lived streams need their own expiry or revalidation policy. See [authentication](/en/authentication) for service configuration.

### Host and proxy checks

`security.allowed_hosts` reads `ALLOWED_HOSTS`, initially `[]`. The entity also adds a nonlocal hostname from `APP_URL` when configured. An empty resulting list or the literal `"*"` disables the host allowlist; header format and duplicate-Host checks still run. A list entry `"*.example.com"` matches both that domain and its subdomains. Rejected hosts or malformed headers produce `400`.

With `allowed_hosts=["::1", "api.example.com"]` the middleware validates the entire authority before matching the host without its port. A browser sends `Host: [::1]:8443` with brackets for IPv6. Store `::1` without brackets in the allowlist. A numeric port in the range 0–65535 is valid. `Host: api.example.com:65536` or `Host: [::1]:443:80` fails with `400` before dispatch.

`proxies.trusted_proxies` reads `TRUSTED_PROXIES`, initially `["127.0.0.1"]`. It accepts IP addresses and CIDR ranges. Forwarding normalization uses `X-Forwarded-For` and `X-Forwarded-Proto` only when the immediate peer is trusted. The client is the first untrusted hop when walking the forwarded chain from right to left. The accepted scheme is `http` or `https`. Configure the actual proxy network and control those headers at the proxy. The resolved client IP also identifies the rate-limit bucket. See [trusted reverse proxies](/en/deployment/reverse-proxies) for the full configuration.

### Rate limits and storage

The options below belong to `rate_limit` (`HTTPRateLimit`). Numeric budgets must be positive integers; the backend is exactly `"memory"` or `"redis"`.

| Field | Environment variable | Default |
| --- | --- | --- |
| `rate_limit_enabled` | `RATE_LIMIT_ENABLED` | `False` |
| `rate_limit_requests` | `RATE_LIMIT_REQUESTS` | `100` |
| `rate_limit_window_seconds` | `RATE_LIMIT_WINDOW` | `60` seconds |
| `rate_limit_store` | `RATE_LIMIT_STORE` | `"memory"` |
| `rate_limit_max_keys` | `RATE_LIMIT_MAX_KEYS` | `10000` retained client buckets |
| `rate_limit_max_events` | `RATE_LIMIT_MAX_EVENTS` | `100000` accepted timestamps |
| `rate_limit_redis_prefix` | `RATE_LIMIT_REDIS_PREFIX` | `"orionis:http:rate-limit"` |
| `rate_limit_redis_timeout_seconds` | `RATE_LIMIT_REDIS_TIMEOUT` | `1` second |

`rate_limit_redis` accepts a `Redis` entity from `orionis.foundation.config.http` or a dictionary with `endpoint`, `port`, `db`, and `password`. Defaults read `REDIS_HOST="127.0.0.1"`, `REDIS_PORT=6379`, `REDIS_DB=0`, and `REDIS_PASSWORD=None`. These are the HTTP limiter's connection settings; configuring a cache or queue store does not switch this limiter to Redis.

The memory backend belongs to the worker and rejects attempts when either the client's quota or its total storage capacity is exhausted. Redis coordinates workers using the same connection and prefix. Set an application-specific prefix when independent applications share Redis. No client IP means this layer skips the request.

A rejected quota returns `429` with `Retry-After` equal to the configured window. A Redis connection or command failure returns `503` with `Retry-After: 1`; it does not fall back to an independent memory quota. This is a global IP policy, not an authenticated-user or per-route quota. CORS preflight and other earlier kernel responses can finish before the limiter.

### CORS options

Alongside the three allowlists shown above, `Cors` accepts:

| Field | Environment variable | Default | Effect |
| --- | --- | --- | --- |
| `allow_origin_regex` | `CORS_ALLOW_ORIGIN_REGEX` | `None` | Full regular-expression match for an allowed origin. |
| `expose_headers` | `CORS_EXPOSE_HEADERS` | `[]` | Response headers browser scripts may read. |
| `allow_credentials` | `CORS_ALLOW_CREDENTIALS` | `False` | Emit the credentials response header. |
| `max_age` | `CORS_MAX_AGE` | `600` | Preflight cache lifetime in seconds; `None` omits that header. |

The allowlist variables are `CORS_ALLOW_ORIGINS`, `CORS_ALLOW_METHODS`, and `CORS_ALLOW_HEADERS`. An allowed preflight requires `OPTIONS`, `Origin`, and `Access-Control-Request-Method` and returns `204` with the configured permission headers. Other `OPTIONS` requests reach the kernel's method inventory response with status `200` and `Allow`. The browser checks whether the advertised methods and headers permit its requested operation. A disallowed origin receives no allow-origin header; the CORS layer does not itself turn an ordinary HTTP request into an authorization error. Route authentication and authorization remain separate checks.

### CSRF tokens for WEB requests

The automatic WEB layer uses `csrf` (`HTTPCsrf`), with these defaults:

| Field | Environment variable | Default |
| --- | --- | --- |
| `enabled` | `CSRF_ENABLED` | `True` |
| `token_length` | `CSRF_TOKEN_LENGTH` | `32` random bytes; minimum `32` |
| `session_key` | `CSRF_SESSION_KEY` | `"_csrf_token"` |
| `xsrf_cookie` | `CSRF_XSRF_COOKIE` | `False` |
| `cookie_name` | `CSRF_COOKIE_NAME` | `"XSRF-TOKEN"` |
| `cookie_secure` | `CSRF_COOKIE_SECURE` | `False`; enabled automatically on HTTPS requests |
| `cookie_same_site` | `CSRF_COOKIE_SAME_SITE` | `"lax"`; also accepts `"strict"` and `"none"` |
| `cookie_path` | `CSRF_COOKIE_PATH` | `"/"` |
| `cookie_domain` | `CSRF_COOKIE_DOMAIN` | `None` |

`GET`, `HEAD`, `OPTIONS`, and `TRACE` do not compare a submitted token. Other WEB methods, including `QUERY`, must send the session token through `X-CSRF-Token`, then `X-XSRF-Token`, or a form's `_csrf` / `csrf_token` field. JSON bodies must use a header. Headers are checked before form parsing. A missing or mismatched token raises `CSRFTokenMismatchException` and normally produces `419`.

For a form field, Orionis compares only the media type before the first semicolon, ignoring case. For example, `Content-Type: Multipart/Form-Data; boundary=AaB03x` preserves `AaB03x` when the request parser reads the parts. URL-encoded forms also qualify. A parameter mentioning a form type in another media type, such as `application/json; note="multipart/form-data"`, does not trigger a form read. Send a token header with JSON.

Render `{% csrf %}` inside HTML forms, as shown in [sessions](/en/sessions). With `xsrf_cookie=True`, browser scripts can read the separate XSRF cookie and copy its token into `X-XSRF-Token`; the session cookie must accompany the request too. The XSRF cookie is intentionally not HttpOnly. Using `cookie_same_site="none"` with this cookie requires `cookie_secure=True` in configuration. Login replaces the token, logout clears the session, and session identifier regeneration alone preserves its data and token.

### Client disconnection monitoring

`HTTP.monitor_disconnects` defaults to `False` in the core entity. The stock `config/http.py` reads `HTTP_MONITOR_DISCONNECTS` for this field. Enable it through that configuration to monitor disconnection while ordinary HTTP handlers execute and cancel them proactively. The application snapshots it during `create()`. Server cancellation still propagates in either mode; SSE also owns its streaming disconnection handling. Release resources in `finally`, and do not assume that a disconnected client automatically cancels ordinary application work when monitoring is disabled.

## Assigning middleware to a route

In the file registered as API, usually `routes/api.py`, import the classes and use `.middleware(...)`:

```python
from app.http.middleware.client_context_middleware import ClientContextMiddleware
from app.http.middleware.response_header_middleware import ResponseHeaderMiddleware
from orionis.http import JSONResponse, Request, response
from orionis.support.facades import Route


async def client_profile(request: Request) -> JSONResponse:
    """Return the sample route data.

    Parameters
    ----------
    request : Request
        Incoming request with middleware state.

    Returns
    -------
    JSONResponse
        JSON payload for this route.
    """
    return response.json({"client_id": request.state.client_id})


Route.get("/client", client_profile).middleware(
    ClientContextMiddleware,
    ResponseHeaderMiddleware,
)
```

`GET /client` without `X-Client-Id` receives the first middleware's JSON `400`. With `X-Client-Id: demo`, the handler returns `{"client_id": "demo"}` and the second middleware adds `X-Application: Orionis`.

A class registered only on this route is not added to other routes. `.middleware()` accepts one or several classes; a list or tuple of classes is also supported.

In `routes/api.py`, keep the status check public and select the token guard only for the private action. Both handlers belong to your application.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

### Route group middleware

This alternative `routes/api.py` example has two routes sharing the same condition:

```python
from app.http.middleware.client_context_middleware import ClientContextMiddleware
from app.http.middleware.response_header_middleware import ResponseHeaderMiddleware
from orionis.http import JSONResponse, Request, response
from orionis.support.facades import Route


async def profile(request: Request) -> JSONResponse:
    """Return the sample route data.

    Parameters
    ----------
    request : Request
        Incoming request with middleware state.

    Returns
    -------
    JSONResponse
        JSON payload for this route.
    """
    return response.json({"client_id": request.state.client_id})


async def orders(request: Request) -> JSONResponse:
    """Return the sample route data.

    Parameters
    ----------
    request : Request
        Incoming request with middleware state.

    Returns
    -------
    JSONResponse
        JSON payload for this route.
    """
    return response.json({"client_id": request.state.client_id, "orders": []})


Route.group(
    prefix="/client",
    middleware=[ClientContextMiddleware, ResponseHeaderMiddleware],
    routes=[
        Route.get("/profile", profile),
        Route.get("/orders", orders),
    ],
)
```

Both routes, `/client/profile` and `/client/orders`, inherit the group's middleware in declaration order. This avoids repeating their configuration. Inner groups inherit their parents' layers first; see [Groups and nested groups](/en/http/routing#groups-and-nested-groups).

Exclude the optional timing middleware for a single health check inside the group.

```python
Route.group(
    prefix="/ops",
    middleware=[MeasureTime],
    routes=[
        Route.get("/health", health).withOutMiddleware(MeasureTime),
        Route.get("/summary", summary),
    ],
)
```

### Choosing a scope

| Scope | When to use it | Registration |
| --- | --- | --- |
| Application | Behavior shared across HTTP routes, such as timing. | `app.withMiddleware(...)` |
| Group | Several routes share a condition or policy. | `Route.group(middleware=..., routes=[...])` |
| Route | The condition belongs to one endpoint. | `Route.get(...).middleware(...)` |

Matching scopes are combined. To exclude an explicit class, use `.withOutMiddleware(Class)` on a route or `without_middleware=[Class]` on a group. Exclusions match exact classes and can also remove application-global middleware; they do not remove internal session, CSRF or identity layers, or shared kernel checks.

## Execution order and chaining

Orionis builds the chain in this incoming order:

**Application globals → outer group → inner group → route → handler.**

The compiler keeps each class's first occurrence and removes duplicates, after applying exclusions. Use ordered arguments, lists or tuples when order matters.

Imagine three middleware with before and after logic: A is global, B belongs to the group and C to the route. When all continue without exceptions, the flow is:

```mermaid
flowchart TD
    accTitle: Incoming and returning order of an HTTP middleware chain
    accDescr: The request enters A, B and C before reaching the controller. Each layer waits for the next. As the response returns, after logic runs in C, then B and finally A.
    P["Request"] --> A["A: before"]
    A --> B["B: before"]
    B --> C["C: before"]
    C --> H["Controller"]
    H --> CR["C: after"]
    CR --> BR["B: after"]
    BR --> AR["A: after"]
    AR --> R["Response"]
```

Each `await call_next()` suspends the current layer while executing subsequent layers. Once the controller finishes, the nearest layer resumes first; returning therefore reverses the incoming order.

If B responds without continuing, C and the controller are skipped, but A receives B's response and can execute its after logic.

## Implementation considerations

- Implement `handle()` with `async def` and return a valid `Response`. For an early JSON response, use `response.json(...)` as in the example.
- Call `call_next()` without arguments and await it. Each continuation can only be consumed once; repeating it raises `RuntimeError`, even if the first attempt raised an exception.
- Share custom data through `request.state`. The rest of the chain receives that same `Request` object; response methods such as `setHeader()` modify the response you will return.
- Instances may serve several requests. Do not store the request, user, response or timing start in `self`.
- If a subsequent layer raises an exception, ordinary statements after `await call_next()` do not run. Use `try/finally` to release resources owned by the middleware; HTTP layers and the kernel delegate failure handling to the [exception system](/en/http/exceptions).
