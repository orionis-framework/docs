---
title: "HTTP: from routes to responses"
description: "Orionis provides a common HTTP API over ASGI and RSGI. The same controller can receive a normalized request, validate input and return JSON, HTML, a file, a stream or SSE.…"
editUrl: true
lastUpdated: false
---

Orionis provides a common HTTP API over ASGI and RSGI. The same controller can receive a normalized request, validate input and return JSON, HTML, a file, a stream or SSE. WebSocket connections use a separate connection API within the same routing system.

You need Python 3.14+, the framework's declared dependencies and a booted application to use facades and container services. Function examples are application code executed when the kernel handles a request. Examples that only construct responses can run without starting a server.

Create an Orionis project first using [installation](/en/getting-started/installation). The paths below are relative to that application, not to the installed framework package. Route declarations run during application boot; handlers run when a request matches a route.

Check the existing `app.withRouting(...)` call in `bootstrap/app.py`: it must register the route files you use, commonly `web="routes/web.py"` and `api="routes/api.py"`. Creating an unregistered route file does not expose its endpoints. Keep existing arguments when adding another file.

## Return your first JSON response

Add this handler and route to the API route file registered above, usually `routes/api.py`.

```python
from orionis.support.facades import Route


async def greeting(name: str) -> dict[str, str]:
    return {"message": f"Hello, {name}"}


Route.get("/greetings/{name}", greeting)
```

Start the development server from the project root with `uv run python -B reactor serve`. In a second terminal, run `curl http://127.0.0.1:8000/greetings/Ada` (use the address printed by `serve` if different). Expect HTTP `200` and `{"message":"Hello, Ada"}`. The route supplies `name` from the path and Orionis serializes the returned dictionary as JSON. If you get `404`, check the file registered under `api` and the URL. Orionis adds no `/api` prefix automatically.

## Recommended path

1. [Routes](/en/http/routing): methods, parameters, groups and endpoint registration.
2. [Middlewares](/en/http/middleware): creation, registration and request/response processing.
3. [Controllers](/en/http/controllers): generation, actions, parameters and route integration.
4. [Validation](/en/http/validation): receive validated controller input and return schemas as JSON.
5. [Request and HTTP payloads](/en/http/requests): request access, body formats and uploaded files.
6. [Responses](/en/http/responses): JSON, schemas, views, redirects and downloads.
7. [HTTP exceptions](/en/http/exceptions): error responses and the diagnostic page.

To call another service from a controller or a command, start with [your first outbound request](/en/http-client). The HTTP Client section shows [how to send each HTTP method](/en/http-client/requests), [how to pass parameters and credentials](/en/http-client/request-data) and how to test calls without network access.

For other HTTP flows and services, see [streaming and SSE](/en/realtime/streaming-and-sse), [WebSocket](/en/realtime/websocket) and [default pages and routes](/en/deployment/health-and-default-responses).

Continue with [sessions](/en/sessions), [authentication](/en/authentication), [schemas](/en/validation), [views](/en/views) and [Realtime hubs](/en/realtime).
