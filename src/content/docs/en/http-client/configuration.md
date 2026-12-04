---
title: "Configure integrations"
description: "Authorize an HTTPS origin, name your first client and set limits for each service."
editUrl: true
lastUpdated: false
---

An Orionis application starts with an empty list of permitted destinations. To call a catalog API, authorize its **origin** (scheme, hostname and optional port) and give it a **profile name**. Your application can then use `Http.client("catalog").get("/products/42")`. Use the same profile in every environment and change its origin in the project's configuration.

## Create the catalog profile

From the application directory that contains `reactor`, run the following command in the project's Python environment. It creates the missing file and preserves an existing one.

```shell
python -B reactor bootstrap:config http_client
```

In `config/http_client.py`, set `allowed_origins` and `clients` on `BootstrapHttpClient`. Here is a complete minimal file. The remaining values come from the framework. Replace the example host with the real service before making a network call. The [first request](/en/http-client) also works with the example host and a fake.

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http_client import HttpClientConfig, HttpClientProfile


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    allowed_origins: tuple[str, ...] = ("https://catalog.example.com",)
    clients: dict[str, HttpClientProfile | dict[str, object]] = field(
        default_factory=lambda: {
            "catalog": HttpClientProfile(base_url="https://catalog.example.com"),
        },
    )
```

A request for `/products/42` using `catalog` now targets `https://catalog.example.com/products/42`. An allowed origin alone permits an absolute URL or `Http.baseUrl(...)`. Registering a profile additionally lets callers use its name and share integration settings.

- `https://catalog.example.com:8443` is a separate origin. Include it explicitly if the service listens on that port. An explicit HTTPS port `443` is equivalent to the default.
- Put version prefixes such as `/v2` in the endpoint path. Orionis accepts only the origin in `base_url` and `allowed_origins`. Subdomains also have their own origins.
- Use `https://` and a specific host. A URL containing credentials, query parameters or a fragment does not belong in the origin list. If a host has multiple addresses, configure DNS and outbound network access for your deployment as well.
- Store non-secret defaults in profile headers. Profiles enter the application's compiled configuration. Supply API keys and tokens on a bound request at runtime. [Headers and authentication](/en/http-client/request-data)

## Give one integration a smaller budget

Suppose product search is optional and a page should spend at most four seconds waiting for it. Replace **only the `clients` field** in the class above with the following. Existing callers keep their `catalog` settings. Search callers use `Http.client("catalog_search")`, which uses the same origin and gets a shorter connection timeout, a four-second overall deadline and a 256 KiB response limit.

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

## Configure profiles in .env

The generated `config/http_client.py` reads `allowed_origins` and `clients` from the environment. Keep those generated fields to manage the profiles through `.env`. These two lines configure the same catalog and search profiles as the examples above.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['https://catalog.example.com']"
HTTP_CLIENT_CLIENTS="dict:{'catalog': {'base_url': 'https://catalog.example.com'}, 'catalog_search': {'base_url': 'https://catalog.example.com', 'headers': {'Accept': 'application/json'}, 'connect_timeout': 1.0, 'deadline': 4.0, 'max_response_bytes': 262144}}"
```

Use the same field names in a dictionary as in `HttpClientProfile`. Existing Python dictionaries can share the `clients` mapping with typed profiles. Orionis validates origins, headers and limits in both forms.

## Application defaults

Use the following keys in the project’s `.env` to set the application-wide policy with the stock `config/http_client.py`. For example, `HTTP_CLIENT_READ_TIMEOUT=float:2.5` allows 2.5 seconds of inactivity while reading. Restart the application to load the new setting. Durations are in seconds. Use integers for byte and capacity limits.

| Field | Environment variable | Default | What the setting controls |
| --- | --- | --- | --- |
| `allowed_origins` | `HTTP_CLIENT_ALLOWED_ORIGINS` | `()` | Exact HTTPS origins that requests may contact. Accepts a tuple or list. |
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

## Configure in bootstrap code

If your project owns its policy in `bootstrap/app.py`, apply the same fields to its application instance **before** `app.create()`.

```python
from orionis.foundation.config.http_client import HttpClientProfile

app.withConfigHttpClient(
    allowed_origins=["https://catalog.example.com"],
    clients={"catalog": HttpClientProfile(base_url="https://catalog.example.com")},
)
```

During a cold configuration load, discovered configuration files take precedence over fields supplied through the setters. Choose one place to own the policy. For example, a discovered `BootstrapHttpClient` with an empty `allowed_origins` can override the list supplied in bootstrap code. Restart a running process after changing its configuration. If your application uses a compiled snapshot, check its configured invalidation paths. [How configuration loads](/en/application/configuration)

If you omit `base_url` or misspell a keyword when constructing an `HttpClientProfile`, Python raises `TypeError`. If the profile uses an unauthorized origin or exceeds a global limit, Orionis raises `HttpConfigurationException` when it validates the configuration. If the error occurs while Orionis loads `config/http_client.py`, it may appear as a `RuntimeError`. Check the original cause in the traceback to see which setting to fix.

If `Http.client("catalog")` raises `HttpConfigurationException`, check that `clients` contains `catalog`. If a request raises `HttpDestinationException`, check the destination for that call. [Send requests](/en/http-client/requests)
