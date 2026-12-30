---
title: "Configure integrations"
description: "Authorize an HTTPS origin, name your first client and set limits for each service."
editUrl: true
lastUpdated: false
---

Start with the `http_client` policy already used by your existing Orionis application. Keep its destinations, profiles and budgets. A new integration needs an authorized **origin** (scheme, hostname and optional port) and may have a **profile name**. With `catalog` configured, application services can call `await Http.client("catalog").get("/products/42")`. The framework default allowlist is empty.

## Create the catalog profile

If the existing catalog profile works, no configuration generation is needed. Core defaults read the environment without a local file. Only if your project needs an editable template and `config/http_client.py` is missing, use this optional command from the project root:

```shell
uv run orionis bootstrap:config http_client
```

For a deliberately customized `config/http_client.py`, the following minimal reference keeps environment-backed fields and supplies catalog defaults. It is an alternative configuration example, not an instruction to replace your current file or collections. Merge a new destination/profile into the existing policy. The remaining values come from the framework. Use the real provider host for network calls, or the example host with the [optional fake test](/en/http-client).

```python
from dataclasses import dataclass, field

from orionis.environment import Env
from orionis.foundation.config.http_client import HttpClientConfig, HttpClientProfile


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    """Read the catalog policy from the application's environment."""

    allowed_origins: tuple[str, ...] | list[str] = field(
        default_factory=lambda: Env.get(
            "HTTP_CLIENT_ALLOWED_ORIGINS", ("https://catalog.example.com",),
        ),
    )
    clients: dict[str, HttpClientProfile | dict[str, object]] = field(
        default_factory=lambda: Env.get(
            "HTTP_CLIENT_CLIENTS",
            {"catalog": HttpClientProfile(base_url="https://catalog.example.com")},
        ),
    )
```

A request for `/products/42` using `catalog` now targets `https://catalog.example.com/products/42`. An allowed origin alone permits an absolute URL or `Http.baseUrl(...)`. Registering a profile additionally lets callers use its name and share integration settings.

- `https://catalog.example.com:8443` is a separate origin. Include it explicitly if the service listens on that port. An explicit HTTPS port `443` is equivalent to the default.
- `base_url` may include a path prefix. With `https://catalog.example.com/v2`, `.get("/products/42")` targets `https://catalog.example.com/v2/products/42`. `allowed_origins` authorizes the normalized origin, not a path boundary; a configured path there is reduced to its origin. Use origin-only entries for clarity. Subdomains have their own origins.
- Orionis accepts HTTP and HTTPS. Prefer HTTPS for encrypted provider traffic. IP-and-port shorthand such as `127.0.0.1:8080` selects HTTP. Credentials, query parameters and fragments are rejected in base/origin configuration. The allowlist is an application destination policy; configure DNS and outbound network rules for the deployment as well.
- Store non-secret defaults in profile headers. Profiles enter the application's compiled configuration. Supply API keys and tokens on a bound request at runtime. [Headers and authentication](/en/http-client/request-data)

## Give one integration a smaller budget

If product search should have a tighter budget than the existing catalog integration, add `catalog_search` to the current `clients` mapping and retain every existing entry. This field fragment illustrates only the two catalog profiles, not the complete mapping of a running project. Search callers use `Http.client("catalog_search")`, with a shorter connection timeout, a four-second total deadline and a 256 KiB response limit. These values must fit within the current application ceilings.

```python
clients: dict[str, HttpClientProfile | dict[str, object]] = field(
    default_factory=lambda: {
        "catalog": HttpClientProfile(base_url="https://catalog.example.com"),
        "catalog_search": HttpClientProfile(
            base_url="https://catalog.example.com",
            headers={"Accept": "application/json"},
            connect_timeout=1.0,
            deadline=4.0,
            max_response_bytes=262_144,
        ),
    },
)
```

`HttpClientProfile` requires only `base_url`. Pass all fields by keyword. You may also supply `headers`, `connect_timeout`, `read_timeout`, `write_timeout`, `pool_timeout`, `deadline`, `max_request_bytes` and `max_response_bytes`. Omit a timeout or byte limit to inherit the application value. An override may equal or tighten that limit. Connection counts, idle lifetime and admission limits belong to the whole application. Use a short identifier such as `catalog_search` and pass its exact spelling to `client()`.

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

## Configure profiles in .env

Core defaults and the stock `config/http_client.py` read `allowed_origins` and `clients` from the environment. Keep those environment-backed fields to manage profiles this way. The following minimal reference contains the catalog and search profiles; when using it in an existing application, merge them into its current values rather than overwriting unrelated origins or clients.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['https://catalog.example.com']"
HTTP_CLIENT_CLIENTS="dict:{'catalog': {'base_url': 'https://catalog.example.com'}, 'catalog_search': {'base_url': 'https://catalog.example.com', 'headers': {'Accept': 'application/json'}, 'connect_timeout': 1.0, 'deadline': 4.0, 'max_response_bytes': 262144}}"
```

Use the same field names in a dictionary as in `HttpClientProfile`. Existing Python dictionaries can share the `clients` mapping with typed profiles. Orionis validates origins, headers and limits in both forms.

## Application defaults

The following environment keys control the application-wide policy through core defaults or stock configuration. Change only settings required by the integration. For example, `HTTP_CLIENT_READ_TIMEOUT=float:2.5` permits 2.5 seconds of read inactivity. Apply deliberate changes through the project's existing reload and compiled-configuration workflow; no restart is needed merely to use an already configured client. Durations are in seconds. Use integers for byte and capacity limits.

| Field | Environment variable | Default | What the setting controls |
| --- | --- | --- | --- |
| `allowed_origins` | `HTTP_CLIENT_ALLOWED_ORIGINS` | `()` | Normalized HTTP or HTTPS origins that requests may contact. Accepts a tuple or list. |
| `clients` | `HTTP_CLIENT_CLIENTS` | `{}` | Named profiles, keyed by the name passed to `client()`. |
| `connect_timeout` | `HTTP_CLIENT_CONNECT_TIMEOUT` | `5.0` | Time available to establish a connection. |
| `read_timeout` | `HTTP_CLIENT_READ_TIMEOUT` | `5.0` | Maximum inactivity while waiting for response data. |
| `write_timeout` | `HTTP_CLIENT_WRITE_TIMEOUT` | `5.0` | Maximum inactivity while sending request data. |
| `pool_timeout` | `HTTP_CLIENT_POOL_TIMEOUT` | `2.0` | Time to acquire a connection from the pool. |
| `deadline` | `HTTP_CLIENT_DEADLINE` | `15.0` | Total time for the call, including admission, preparation and reading the response. |
| `max_request_bytes` | `HTTP_CLIENT_MAX_REQUEST_BYTES` | `1_048_576` (1 MiB) | Maximum encoded request body. |
| `max_response_bytes` | `HTTP_CLIENT_MAX_RESPONSE_BYTES` | `4_194_304` (4 MiB) | Maximum buffered response body. |
| `max_connections` | `HTTP_CLIENT_MAX_CONNECTIONS` | `32` | Maximum connections per event loop. |
| `max_keepalive_connections` | `HTTP_CLIENT_MAX_KEEPALIVE_CONNECTIONS` | `16` | Number of idle connections to retain, from zero to `max_connections`. |
| `keepalive_expiry` | `HTTP_CLIENT_KEEPALIVE_EXPIRY` | `5.0` | Maximum idle lifetime of a reusable connection. |
| `max_in_flight` | `HTTP_CLIENT_MAX_IN_FLIGHT` | `32` | Maximum active operations per event loop. |
| `max_pending` | `HTTP_CLIENT_MAX_PENDING` | `64` | Maximum operations waiting for admission. Zero rejects overflow immediately. |

Both byte limits, `max_connections` and `max_in_flight` must be at least one. For per-call adjustments, use `timeout()`, `connectTimeout()` or `deadline()` on a chain. [Concurrency and deadlines](/en/http-client/runtime)

For a smaller response budget on one request, call [`maxResponseBytes(limit)`](/en/http-client/reference#response-byte-limit) on the builder. The application and profile limits still apply.

Set short timeouts for one catalog lookup and limit the payload to one MiB.

```python
from orionis.support.facades import Http

async def lookup():
    client = Http.client("catalog").connectTimeout(2).timeout(5)
    return await client.deadline(8).maxResponseBytes(1_048_576).get("/products/42")
```

## Configure in bootstrap code

If your project already owns this policy in `bootstrap/app.py`, the same fields can be supplied to its existing application instance **before** `app.create()`. This is an alternative to environment-backed configuration, not an extra setup step for a controller or service. Preserve other entries in the existing policy:

```python
from orionis.foundation.config.http_client import HttpClientProfile

app.withConfigHttpClient(
    allowed_origins=["https://catalog.example.com"],
    clients={"catalog": HttpClientProfile(base_url="https://catalog.example.com")},
)
```

During a cold configuration load, discovered configuration files take precedence over fields supplied through the setters. Choose one place to own the policy. For example, a discovered `BootstrapHttpClient` with an empty `allowed_origins` can override the list supplied in bootstrap code. Apply intentional changes through the running application's normal reload process. If it uses a compiled snapshot, check its configured invalidation paths. [How configuration loads](/en/application/configuration)

If you omit `base_url` or misspell a keyword when constructing an `HttpClientProfile`, Python raises `TypeError`. If the profile uses an unauthorized origin or exceeds a global limit, Orionis raises `HttpConfigurationException` when it validates the configuration. If the error occurs while Orionis loads `config/http_client.py`, it may appear as a `RuntimeError`. Check the original cause in the traceback to see which setting to fix.

If `Http.client("catalog")` raises `HttpConfigurationException`, check that `clients` contains `catalog`. If a request raises `HttpDestinationException`, check the destination for that call. [Send requests](/en/http-client/requests)

Finish bootstrap after setting all options on the existing builder.

```python
app.create()
```
