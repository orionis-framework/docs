---
title: "Orionis HTTP Client"
description: "Make your first outbound HTTPS request in Orionis 1.10.0. Configure a catalog, simulate its response and check the result with Reactor."
editUrl: true
lastUpdated: false
---

Use the outbound HTTP client when your application needs to look up inventory in another system or send an invoice to a provider. In this walkthrough you will fetch product `42` from a catalog. You can verify the URL, the `200` status and the product name without a provider account, token or connection to the catalog.

## 1. Allow the catalog origin

Open a terminal at the root of an Orionis 1.10.0 application using Python 3.14 or later. If you need an application first, follow the [installation guide](/en/getting-started/installation). Run this command if `config/http_client.py` is missing. If the file already exists, keep it and edit the two fields shown below.

```shell
uv run python -B reactor bootstrap:config http_client
```

In `config/http_client.py`, the following configuration is enough for this walkthrough:

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http_client import HttpClientConfig


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    allowed_origins: tuple[str, ...] = ("https://catalog.example.com",)
    clients: dict[str, dict] = field(
        default_factory=lambda: {
            "catalog": {"base_url": "https://catalog.example.com"}
        }
    )
```

`allowed_origins` gives the application permission to contact this HTTPS origin. `clients` assigns the name `catalog` to that same origin. Orionis starts with an empty allowlist. `catalog.example.com` is a placeholder hostname that we will use with simulated responses.

## 2. Make a request and read the response

Create `tests/test_http_client.py` with the following content. `Http.client("catalog")` selects the profile and `acceptJson()` sets the `Accept` request header. Both methods are synchronous. `await catalog.get(...)` sends the request and returns a `ClientResponse` whose body has already been read.

```python
from orionis.support.facades import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    async def testProductName(self) -> None:
        catalog = Http.client("catalog").acceptJson()
        fixtures = {
            ("GET", "https://catalog.example.com/products/42"): Http.response(
                {"data": {"id": 42, "name": "Desk lamp"}}
            )
        }
        async with Http.fake(fixtures) as fake:
            result = await catalog.get("/products/42")

            self.assertEqual(result.status(), 200)
            self.assertEqual(result.throw().json("data.name"), "Desk lamp")
            fake.assertSentCount(1)
```

The client combines `/products/42` with the origin from the profile. `Http.fake` answers the exact method and URL listed in `fixtures`. `throw()` checks the status and `json("data.name")` extracts the nested field from the response document.

```shell
uv run python -B reactor test --start-dir tests --file-pattern test_http_client.py --no-panel
```

Expect **one passing test**. If Reactor discovers zero tests, check the file and method names. For `HttpConfigurationException`, check that the profile is named `catalog`. For `HttpDestinationException`, check the allowed origin and that the path starts with `/`.

## 3. Connect your application to a real API

Set both `allowed_origins` and `base_url` to your provider's HTTPS origin. Choose a path and response fields supported by its API. Restart the application process to load the configuration. In a controller or command, use the same `await catalog.get(...)` call outside `Http.fake`. If the provider requires credentials, select the profile first and add the token when building the request. [See a complete controller and route](/en/http-client/integrations)

## Choose your next task

| I want to… | Chapter |
| --- | --- |
| Connect two APIs, allow a port or change the default budgets | [Configuration and profiles](/en/http-client/configuration) |
| Send parameters, credentials, JSON, forms or bytes with the right verb | [Build requests](/en/http-client/requests) |
| Search with a document in the body using the HTTP `QUERY` method | [Queries with a body](/en/http-client/query) |
| Interpret a status, read repeated headers or diagnose a failure | [Responses and errors](/en/http-client/responses) |
| Test a call, a sequence or an unexpected response without network access | [Test integrations](/en/http-client/testing) |
| Run calls in parallel, bound their duration or shut down a process | [Concurrency and lifecycle](/en/http-client/runtime) |
| Use the client in a route, a command, a queue job or a script | [Application integrations](/en/http-client/integrations) |
| Paginate results, use ETags or files, or handle a 429 | [API integration recipes](/en/http-client/recipes) |

## Look up a method

The API reference lists exact signatures, accepted types and return values. [IHttpManager](https://api.orionis-framework.com/orionis.http.client.contracts.IHttpManager.html) · [PendingRequest](https://api.orionis-framework.com/orionis.http.client.PendingRequest.html) · [ClientResponse](https://api.orionis-framework.com/orionis.http.client.ClientResponse.html)
