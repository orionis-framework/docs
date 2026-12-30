---
title: "Outbound HTTP client"
description: "Call external APIs with Http or IHttpManager, configure allowed destinations and budgets, inspect responses, and test integrations with Http.fake."
editUrl: true
lastUpdated: false
---

Use `Http` from `orionis.support.facades` or inject `IHttpManager` from `orionis.http.client` to call an external API. Both use the application-managed asynchronous client in Orionis. Await the terminal request method to receive a buffered `ClientResponse`.

## Configure destinations and profiles

Use the outbound destination and named profile already configured for your integration. The `http_client` section governs those calls, independently of incoming `http` policy. If the destination is new, add its origin and profile without removing existing entries. The dotenv block below is a minimal reference for a CRM integration, not a replacement for the application's current allowlist or profile map.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['https://crm.example.com']"
HTTP_CLIENT_CLIENTS="dict:{'crm': {'base_url': 'https://crm.example.com/api'}, 'crm_search': {'base_url': 'https://crm.example.com/api', 'connect_timeout': 1.0, 'deadline': 4.0, 'max_response_bytes': 262144}}"
```

No configuration generation or restart is needed when the integration is already configured. Apply deliberate policy changes through the application's existing reload/restart and [compiled configuration](/en/application/paths-and-caching) workflow. Core settings work without a local file; `bootstrap:config http_client` is only an optional helper if an editable template is genuinely missing.

`Http.client("crm")` selects a named profile. Profile declarations accept `HttpClientProfile` from `orionis.foundation.config.http_client` or a dictionary with the same keys. `base_url` is required. Optional fields are `headers`, `connect_timeout`, `read_timeout`, `write_timeout`, `pool_timeout`, `deadline`, `max_request_bytes`, and `max_response_bytes`. Omitted limits inherit the application policy, and profile limits must fit within it.

Authorization compares the normalized scheme, host, and port. The origin list authorizes the whole origin. A profile's path prefix is appended to request paths, so `crm.get("/contacts/42")` targets `https://crm.example.com/api/contacts/42`. The prefix organizes requests to that integration. An unbound call such as `Http.get("https://crm.example.com/api/contacts/42")` uses an absolute URL on an allowed origin.

Only a standalone script that owns the application lifecycle should start and close it. Here it verifies that both access paths resolve the same manager.

```python
from orionis.http.client import IHttpManager
from orionis.support.facades import Http

async def check_manager(app):
    await app.boot()
    try:
        manager = await app.make(IHttpManager)
        assert await Http.resolve() is manager
    finally:
        await app.aclose()
```

## Send requests through a service

The container can inject `IHttpManager` into an action, command, or service. Keep the injectable type available at runtime. For example, save this service as `app/services/contact_lookup.py`.

```python
from orionis.http.client import IHttpManager


class ContactLookup:
    """Read contacts from the configured CRM integration."""

    def __init__(self, http: IHttpManager) -> None:
        """Store the application-managed client.

        Parameters
        ----------
        http : IHttpManager
            Outbound HTTP manager supplied by the container.

        Returns
        -------
        None
            Retain the manager for later requests.
        """
        self._http = http

    async def find(self, token: str) -> object:
        """Fetch the example contact using its bearer credential.

        Parameters
        ----------
        token : str
            Credential issued for this integration.

        Returns
        -------
        object
            Decoded data object returned by the CRM.
        """
        crm = self._http.client("crm").withToken(token).acceptJson()
        reply = await crm.connectTimeout(2).deadline(8).get("/contacts/42")
        return reply.throw().json("data")
```

In a booted application, the facade exposes the same operations through `Http.client("crm")`. Bind the destination using a named profile or `Http.baseUrl(...)` before attaching credentials with `withToken()` or `withBasicAuth()`. Ordinary headers use `withHeaders(...)`. Keep credentials out of compiled profile headers when their lifetime belongs to a call.

In a service test, prepare a fixture per HTTP method. All requests stay inside the fake, including deletion.

```python
from orionis.support.facades import Http

async def check_methods():
    url = "https://catalog.example.com/products/42"
    verbs = ("GET", "HEAD", "OPTIONS", "QUERY", "POST", "PUT", "PATCH", "DELETE")
    fixtures = {(verb, url): Http.response(status=204) for verb in verbs}
    fixtures["GET", url] = [Http.response(status=204), Http.response(status=204)]
    async with Http.fake(fixtures) as fake:
        await Http.get(url)
        await Http.head(url)
        await Http.options(url)
        await Http.query(url, json={"fields": ["stock"]})
        await Http.post(url, json={"stock": 5})
        await Http.put(url, json={"stock": 8})
        await Http.patch(url, json={"stock": 4})
        await Http.delete(url)
        await Http.send("GET", url)
        fake.assertSentCount(9)
```

## Compose independent request builders

`PendingRequest` methods such as `acceptJson()`, `withHeaders()`, `withToken()`, `asForm()`, `timeout()`, and `deadline()` are synchronous and return a new builder. Retain that returned builder to use its changes. Deriving an authenticated builder leaves the original builder available for a different operation. A bound builder keeps its selected base URL.

<a id="response-byte-limit"></a>

`maxResponseBytes(limit: int)` returns a new `PendingRequest` with the smaller of `limit` and its current response byte ceiling. Use `Http.maxResponseBytes(limit)` for the default client or call it on a named client. Repeating the method can only lower the ceiling. A zero, negative, boolean or fractional value raises `HttpRequestException` immediately. A response **larger** than the effective limit raises `HttpSizeLimitException`. [Check both cases without a network request](/en/http-client/testing#response-byte-test).

Await `get()`, `head()`, `options()`, `query()`, `post()`, `put()`, `patch()`, `delete()`, or `send(method, url, ...)`. Terminal methods accept these request options.

| Option | Value |
| --- | --- |
| `params=` | Mapping or ordered pairs of string query names and values, including repeated names. |
| `headers=` | Additional request headers. |
| `json=` | JSON-compatible body, with its JSON media type. |
| `data=` | Mapping or pairs of strings encoded as a URL-encoded form. |
| `content=` | Raw `bytes`, with `Content-Type` supplied for the intended format. |

Select at most one body representation. With `asForm()`, supply `data=`. `query()` and `send("QUERY", ...)` require an explicit body. For raw QUERY content, supply a concrete media type and use `content=b""` when the integration defines an empty query.

Each send performs one attempt. The caller receives redirects as 3xx responses and can inspect `Location` before choosing a subsequent operation. Plan any retries in the integration according to the operation's idempotency and remaining time budget. Each request has independent cookie handling. Read repeated `Set-Cookie` fields with `headerValues(...)` when the integration needs them.

In a service, read credentials from application configuration and use them only with the trusted provider.

```python
from orionis.support.facades import Http

async def submit(user, password):
    provider = Http.baseUrl("https://catalog.example.com")
    form = provider.withBasicAuth(user, password).asForm()
    return await form.withHeaders({"X-Source": "web"}).post(
        "/search", data={"sku": "NB-42"},
    )
```

## Read and classify responses

`ClientResponse` contains a fully read, bounded body. Its transport response stream has already been released when the terminal method returns.

| Method | Result |
| --- | --- |
| `status()` | Integer HTTP status. |
| `ok()` | Whether the status is exactly `200`. |
| `successful()` | Whether the status is in the 2xx range. |
| `clientError()`, `serverError()`, `failed()` | Checks for 4xx, 5xx, or either category. |
| `throw()` | Return the response for chaining, or raise `HttpStatusException` for 4xx/5xx. |
| `body()`, `text()` | Buffered bytes or text using the declared charset, defaulting to UTF-8. |
| `json()` | Decode the JSON document. |
| `json("data.name", default=None)` | Traverse dictionary keys and use the explicit fallback for a missing key. |
| `header(name, default=None)` | First matching header value. |
| `headerValues(name)` | All matching values as a tuple. |
| `headers()` | Header pairs in wire order, including duplicates. |

A missing JSON path raises `KeyError` when `default` is omitted. Dot paths traverse object keys. Invalid JSON or an unsupported text charset raises `HttpDecodeException`. The outbound `ClientResponse` is distinct from a server `Response`. Return the selected data through `response.json(...)` when presenting an external API result to your application's caller.

Compare a normal response with two failures without calling the provider. A repeated header can have multiple values.

```python
from orionis.support.facades import Http

async def check_responses():
    url = "https://catalog.example.com/status"
    tags = [("X-Tag", "a"), ("X-Tag", "b")]
    replies = [
        Http.response("ready", headers=tags),
        Http.response(status=404),
        Http.response(status=503),
    ]
    async with Http.fake({("GET", url): replies}):
        result = await Http.get(url)
        assert result.ok() and result.successful()
        assert result.status() == 200
        assert result.text() == "ready" and result.body() == b"ready"
        assert result.headers() and result.header("X-Tag") is not None
        assert result.headerValues("X-Tag") == ("a", "b")
        missing = await Http.get(url)
        assert missing.failed() and missing.clientError()
        busy = await Http.get(url)
        assert busy.serverError()
```

## Bound time, size, and concurrency

The stock configuration reads the following variables.

| Variable | Default |
| --- | --- |
| `HTTP_CLIENT_CONNECT_TIMEOUT` | `5` seconds |
| `HTTP_CLIENT_READ_TIMEOUT` | `5` seconds of read inactivity |
| `HTTP_CLIENT_WRITE_TIMEOUT` | `5` seconds of write inactivity |
| `HTTP_CLIENT_POOL_TIMEOUT` | `2` seconds |
| `HTTP_CLIENT_DEADLINE` | `15` seconds for the complete operation |
| `HTTP_CLIENT_MAX_REQUEST_BYTES` | `1048576` bytes |
| `HTTP_CLIENT_MAX_RESPONSE_BYTES` | `4194304` bytes |
| `HTTP_CLIENT_MAX_CONNECTIONS` | `32` |
| `HTTP_CLIENT_MAX_KEEPALIVE_CONNECTIONS` | `16` |
| `HTTP_CLIENT_KEEPALIVE_EXPIRY` | `5` seconds |
| `HTTP_CLIENT_MAX_IN_FLIGHT` | `32` active operations per event loop |
| `HTTP_CLIENT_MAX_PENDING` | `64` waiting operations per event loop |

The deadline includes preparation, admission, transport, and complete response reading. `timeout(seconds)` sets each I/O phase within its configured ceiling. `connectTimeout(seconds)` and `deadline(seconds)` reject values above their ceilings. Time budgets must be positive and finite. Byte limits apply to the encoded request and collected response. Profiles can tighten their own budgets.

The existing HTTP or CLI runtime owns connection-pool startup, admitted operations and final cleanup. A controller, service or command using this integration does not call `app.boot()` or `app.aclose()` itself. Independent headless ownership is a separate integration described in [application lifecycle](/en/application/lifecycle), not setup required for this service example.

Set short timeouts for one catalog lookup and limit the payload to one MiB.

```python
from orionis.support.facades import Http

async def lookup():
    client = Http.client("catalog").connectTimeout(2).timeout(5)
    return await client.deadline(8).maxResponseBytes(1_048_576).get("/products/42")
```

## Handle client failures

Import exceptions from `orionis.http.client.exceptions` and catch the category your integration can handle.

| Exception | Meaning |
| --- | --- |
| `HttpConfigurationException` | Invalid policy or unknown profile. |
| `HttpRequestException` | Invalid request declaration or an exceeded configurable ceiling. |
| `HttpDestinationException` | Invalid or unauthorized destination. |
| `HttpCapacityException` | Admission capacity exhausted. |
| `HttpClosedException` | Work attempted after its runtime owner closed. |
| `HttpTimeoutException` | Phase or total deadline expired, identified by `phase`. |
| `HttpTransportException` | Transport failed before a complete response, identified by `category`. |
| `HttpSizeLimitException` | Request or response size exceeded, identified by `direction`. |
| `HttpStatusException` | `throw()` encountered 4xx/5xx, with the detached reply in `response`. |
| `HttpDecodeException` | Body decoding failed. |
| `HttpFakeException` | Invalid or unmatched fixture in an active fake. |

These errors inherit `HttpClientException`. Caller cancellation propagates as `asyncio.CancelledError` after cleanup. Handle transport failures and remote status failures according to your integration's public response policy. See [HTTP exceptions](/en/http/exceptions) for incoming request failure handling.

## Test an integration with Http.fake

Keep the CRM configuration above and save this test as `tests/test_contact.py`. Run it with `uv run orionis tests` so the runner initializes the application and client.

```python
from orionis.support.facades import Http
from orionis.test import TestCase


class TestContact(TestCase):
    """Verify contact lookup with an application-managed fake."""

    async def testContactName(self) -> None:
        """Read the fixture through a builder created before the fake.

        Returns
        -------
        None
            Confirm the selected contact and recorded request.
        """
        crm = Http.client("crm")
        async with Http.fake({
            ("GET", "https://crm.example.com/api/contacts/42"):
                Http.response({"data": {"name": "Ana"}}),
        }) as fake:
            reply = await crm.get("/contacts/42")
            self.assertEqual(reply.throw().json("data.name"), "Ana")
            fake.assertSentCount(1)
            fake.assertSent(lambda sent: sent.method == "GET")
```

`Http.fake()` selects a strict transport for the current execution context, including builders created earlier. Fixtures are keyed by method and complete prepared URL, including query parameters. A value can be a reusable `Http.response(...)`, an ordered sequence of outcomes, or a public client exception. Unmatched attempts raise `HttpFakeException`. Preparation, destination authorization, and limits still apply. Await child work inside the fake's lifetime before leaving its context.

Continue with [controllers](/en/http/controllers), [responses](/en/http/responses), and the [API reference](https://api.orionis-framework.com/orionis.http.client.html).
