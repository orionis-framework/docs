---
title: "HTTP: from routes to responses"
description: "Develop HTTP routes and APIs with Orionis, from parameters and validation to middleware, responses, files, and errors."
editUrl: true
lastUpdated: false
---

Orionis provides a common HTTP API over ASGI and RSGI. The kernel prepares routes, applies HTTP policies, opens a container scope, and invokes the handler with its dependencies. You can receive validated input and return JSON, HTML, files, streams, or SSE events. WebSocket connections use their own handlers and middleware.

To serve a Vue, React or Svelte page, register its routes with `inertia=`. [Inertia pages](/en/inertia) share web session controls and negotiate HTML or JSON on each visit. Ordinary API routes retain their contract.

Continue in your running Orionis application with Python 3.14 or later. Add the handler to a route file already registered for the required HTTP context, and retain its authentication and middleware policy. CLI inventory queries and request clients below are optional ways to check the integration.

To explore operations in the browser, follow the [OpenAPI and Swagger UI guide](/en/openapi). Publish a route in the public contract, try its inputs and compare the response with its schema.

## Your first JSON endpoint

Check that the `app.withRouting(...)` call in `bootstrap/app.py` registers `api="routes/api.py"`. Add this code to the registered API route file.

```python
from orionis.support.facades import Route


async def greeting() -> dict[str, str]:
    """Return the API greeting.

    Returns
    -------
    dict[str, str]
        Greeting serialized by the HTTP kernel.
    """
    return {"message": "Hello, Orionis!"}


Route.get("/api/hello", greeting).name("api.hello")
```

The registered handler is served by the existing HTTP process once your usual reload or deployment has loaded the change. You can optionally inspect its declaration from the application root:

```bash
uv run orionis route:list
```

Call `/api/hello` through your application's current HTTP origin. The optional curl command illustrates a local address only: replace that prefix with your actual origin and any deployment prefix. In PowerShell, you can use `curl.exe`.

```bash
curl -i http://127.0.0.1:8000/api/hello
```

The result is JSON with status `200` and body `{"message":"Hello, Orionis!"}`. Registering the file through `withRouting(api=...)` selects the API context and its authentication layers, regardless of the physical filename. Each endpoint declares its complete URL.

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

## Choose the context and result

| Element | Behavior |
| --- | --- |
| `web` routes | Apply sessions, CSRF, and session identity resolution. |
| `api` routes | Resolve bearer credentials through the selected guard. Authentication middleware requires an identity when the endpoint needs one. |
| `public()` | Skips the context's session, CSRF, and identity layers. Applicable global policies and application and route middleware still run. |
| Route parameters | Convert according to the type declared in the URL and reach the handler by name. |
| `Request` | Provides metadata, body readers, and temporary files for the active request. |
| Input `Schema` | Receives the parsed, validated body before the action is invoked. |
| `Response`, `dict`, or `msgspec.Struct` | Are supported return values. A directly returned `Schema` also undergoes output validation. |

Injectable service types must be available at runtime. Persist uploaded files before using them in work that outlives the request. The scope and kernel capacity are released when the flow finishes, including work attached to the response.

In `routes/api.py`, keep the status check public and select the token guard only for the private action. Both handlers belong to your application.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

## Recommended path

1. Declare methods, parameters, groups, and names in [Routes](/en/http/routing).
2. Configure the pipeline and access policies in [HTTP middleware](/en/http/middleware).
3. Organize actions and dependency injection in [Controllers](/en/http/controllers).
4. Define body and output contracts in [HTTP validation](/en/http/validation).
5. Read formats, repeated fields, and uploads in [Request and HTTP payloads](/en/http/requests).
6. Build JSON, views, cookies, and downloads in [Responses](/en/http/responses).
7. Handle error statuses and diagnostics in [HTTP exceptions](/en/http/exceptions).
8. Call external services, configure their destinations, and test their responses in [Outbound HTTP client](/en/http-client/reference).

For other HTTP flows and services, see [streaming and SSE](/en/realtime/streaming-and-sse), [WebSocket](/en/realtime/websocket) and [default pages and routes](/en/deployment/health-and-default-responses).

Continue with [sessions](/en/sessions), [authentication](/en/authentication), [schemas](/en/validation), [views](/en/views) and [Realtime hubs](/en/realtime).
