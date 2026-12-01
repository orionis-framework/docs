---
title: "Search with HTTP QUERY"
description: "Send structured search criteria in a QUERY body, select a media type, inspect server capabilities and test the exact request."
editUrl: true
lastUpdated: false
---

A product catalog accepts simple pages with GET and complex filters as JSON documents. Use `get("/products", params={"page": "2"})` for a page number in the URL. Use `query("/products", json=criteria)` when the upstream service explicitly supports the **HTTP QUERY method**. A single request can use both. The URL identifies the resource and its parameters, and the body carries the search document.

HTTP defines QUERY as safe and idempotent. The operation asks the server to process a search without modifying the target resource. Orionis sends the literal method through its transport and makes one attempt per call. [HTTP QUERY specification](https://www.rfc-editor.org/rfc/rfc10008.html)

## Search the catalog with JSON

Configure the [catalog profile](/en/http-client/configuration) and call the function below from a running Orionis application. The example API accepts `available` and `tags` and returns an object with a `data.items` array. Your service defines the shape of both documents.

```python
from orionis.support.facades.http import Http


async def search_products(page: int = 2):
    catalog = Http.client("catalog").acceptJson()
    result = await catalog.query(
        "/products",
        params={"page": str(page)},
        json={"available": True, "tags": ["paper", "school"]},
    )
    return result.throw().json("data.items")
```

For page `2` the request targets `QUERY /products?page=2`. Orionis supplies `Content-Type: application/json` and serializes the two criteria as the body. `acceptJson()` sets `Accept: application/json`, which expresses the preferred **response** format. A reply of `{"data":{"items":[{"id":42}]}}` makes the function return `[{"id": 42}]`.

## Use the representation the endpoint accepts

If the service advertises forms, pass `data=`. If it specifies its own text or binary syntax, provide `content=` as bytes and a concrete `Content-Type`. The two functions below are alternatives for endpoints that support those formats. `send("QUERY", ...)` applies exactly the same rules as `query(...)`.

```python
from orionis.support.facades.http import Http


async def search_by_label():
    result = await Http.client("catalog").query(
        "/products", data=[("label", "paper"), ("label", "school")]
    )
    return result.throw().json()


async def search_by_expression(expression: str):
    result = await Http.client("catalog").send(
        "QUERY",
        "/products",
        content=expression.encode("utf-8"),
        headers={"Content-Type": "text/plain; charset=utf-8"},
    )
    return result.throw().json()
```

A QUERY requires exactly one explicit body. `params=` or `asForm()` alone leaves the body missing. `json=None` sends a JSON `null`. `data=[]` sends an empty form. `content=b""` is an explicit zero-byte representation and still needs a concrete media type. Use these empty values only if the service defines their meaning. Missing, wildcard or malformed media types for raw bytes and conflicting JSON/form headers raise `HttpRequestException` before transmission.

## Check what the server supports

Inspect the API contract first. A service can return `Allow` and `Accept-Query` on an OPTIONS response or return `Accept-Query` when it rejects a format. In an async handler, use `capabilities = await Http.client("catalog").options("/products")`. Read `capabilities.header("Allow")` and `capabilities.headerValues("Accept-Query")`. An absent header leaves the capability unknown. Orionis does not initiate discovery automatically.

| What you observe | What to do next |
| --- | --- |
| `HttpRequestException` before a response | Supply one body and its matching media type. For a normal GET filter use `get(..., params=...)`. |
| HTTP `405` or `501` | Check whether the endpoint and intermediaries accept QUERY. Use another search operation if the service documents one. |
| HTTP `415` | Compare the sent `Content-Type` to the formats advertised for this endpoint. |
| HTTP `400` or `422` | Check the search document against the service's filter schema and inspect its error response. |

An HTTP error status is available on the returned response. Calling `throw()` turns a 4xx or 5xx status into `HttpStatusException`. The client preserves 3xx responses for the application to interpret. [Read responses and handle errors](/en/http-client/responses)

## Verify the method, URL and body without the catalog

Save the following as `tests/test_product_search.py` in a project with the catalog profile. Run `python -B reactor test`. The fixture covers only the exact method and final URL, so a mistaken GET or a missing page parameter fails the test.

```python
import json

from orionis.support.facades.http import Http
from orionis.test import TestCase


class TestProductSearch(TestCase):
    async def test_query_uses_body_and_url(self) -> None:
        catalog = Http.client("catalog").acceptJson()
        url = "https://catalog.example.com/products?page=2"
        criteria = {"available": True, "tags": ["paper", "school"]}
        fixture = Http.response({"data": {"items": [{"id": 42}]}})

        async with Http.fake({("QUERY", url): fixture}) as fake:
            result = await catalog.query("/products", params={"page": "2"}, json=criteria)

            self.assertEqual(result.throw().json("data.items"), [{"id": 42}])
            fake.assertSent(
                lambda request: request.method == "QUERY"
                and request.url == url
                and json.loads(request.body) == criteria
            )
            fake.assertSentCount(1)
```

For queued responses, transport failures and concurrent tasks, see [Testing an integration](/en/http-client/testing).
