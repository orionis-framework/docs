---
title: "Outbound HTTP client"
description: "Call external HTTPS APIs from Orionis with named clients, deadlines, HTTP QUERY and network-free integration tests."
editUrl: true
lastUpdated: false
---

Use the async `Http` facade or inject `IHttpManager` into a controller, command or service. Both use the application's policy and connection pool. In this guide a catalog API accepts a JSON search document and returns matching items.

## Configure an integration

From your application root, run `python -B reactor bootstrap:config http_client` if `config/http_client.py` is missing. The default allowlist is empty. Edit the generated class to allow the catalog's exact HTTPS origin and bind a profile to it.

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http_client import HttpClientConfig


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    allowed_origins: tuple[str, ...] = ("https://catalog.example.com",)
    clients: dict[str, dict] = field(
        default_factory=lambda: {
            "catalog": {"base_url": "https://catalog.example.com", "deadline": 4.0}
        }
    )
```

An origin contains a scheme, hostname and optional port. Include a non-default port explicitly. The profile's `base_url` is an origin. Supply endpoint paths on individual requests. Restrict outbound network access and DNS according to your deployment policy. Profile headers enter the compiled configuration, so supply credentials at request time. An application that configures services in code can pass the same fields to `app.withConfigHttpClient(...)` before creation. Discovered project configuration takes precedence. [Configuration loading](/en/application/configuration)

## Send requests and read results

In the following function the caller supplies the token. Selecting a named client binds the destination before `withToken()` attaches credentials. Builder methods return independent configurations synchronously. Await the terminal method.

```python
from orionis.http.client.contracts.manager import IHttpManager


async def find_products(http: IHttpManager, token: str) -> list:
    catalog = http.client("catalog").withToken(token).acceptJson()
    result = await catalog.query("/products", json={"available": True})
    return result.throw().json("data.items")
```

- Use `get`, `head`, `options`, `post`, `put`, `patch`, `delete` or `query`. `send("QUERY", ...)` also sends the literal method. For an unnamed integration use `Http.baseUrl("https://catalog.example.com")` with an allowed origin.
- `params=` adds URL query parameters. Use a sequence of string pairs for repeated keys. Choose one body encoder per request: `json=`, `data=` for URL-encoded forms, or `content=` for bytes. `query()` sends HTTP QUERY to a server that supports it and requires an explicit body. For raw bytes set a concrete `Content-Type`. A server can advertise media types in its `Accept-Query` response header.
- `withToken()` and `withBasicAuth()` attach credentials to the selected origin. Each operation makes one attempt. Redirects are returned to the caller. Cookies arrive as response headers and are not replayed automatically.
- `status()` returns the status code, `ok()` tests for 200 and `successful()` for any 2xx. `headerValues(name)` preserves repeated headers. Read a bounded response with `body()`, `text()` or `json()`. `json("data.items", default=[])` supplies a fallback for a missing path. `throw()` raises `HttpStatusException` for 4xx and 5xx responses.

## Set resource limits

| Setting in `config/http_client.py` | Default | What it bounds |
| --- | --- | --- |
| `connect_timeout`, `read_timeout`, `write_timeout` | 5 s each | Connection setup and periods without read or write progress |
| `pool_timeout` / `deadline` | 2 s / 15 s | Pool acquisition / the complete operation, including waiting and reading |
| `max_request_bytes` / `max_response_bytes` | 1 MiB / 4 MiB | Encoded request body / buffered response body |
| `max_connections` / `max_keepalive_connections` / `keepalive_expiry` | 32 / 16 / 5 s | Open connections, idle connections and idle lifetime |
| `max_in_flight` / `max_pending` | 32 / 64 | Concurrent operations and queued waiters per event loop |

Named profiles can tighten phase timeouts, deadlines and byte limits. A chain can further shorten time budgets with `timeout()`, `connectTimeout()` and `deadline()`. Import exceptions from `orionis.http.client.exceptions`. `HttpTimeoutException.phase` identifies the expired phase. `HttpCapacityException` reports a full admission queue, `HttpSizeLimitException` a byte limit, and `HttpTransportException` a transport failure. Task cancellation propagates as `asyncio.CancelledError`.

## Test without making a connection

Load the profile above before running Reactor. Fake fixtures match the method and final URL, including URL parameters. The fake applies even to a builder created before entering its context. A missing fixture raises `HttpFakeException`.

```python
from orionis.support.facades.http import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    async def test_available_products(self) -> None:
        catalog = Http.client("catalog")
        fixtures = {
            ("QUERY", "https://catalog.example.com/products"): Http.response(
                {"data": {"items": ["book"]}}
            )
        }
        async with Http.fake(fixtures) as fake:
            result = await catalog.query("/products", json={"available": True})
            self.assertEqual(result.throw().json("data.items"), ["book"])
            fake.assertSent(lambda request: request.method == "QUERY")
            fake.assertSentCount(1)
```

Run the test using `python -B reactor test`. HTTP and CLI lifecycles manage their own outbound resources. For a standalone script, pair `await app.boot()` with `await app.aclose()` in a `finally` block on the same event loop. [Application lifecycle](/en/application/lifecycle)
