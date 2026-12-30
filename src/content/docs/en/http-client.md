---
title: "Orionis HTTP Client"
description: "Call an HTTPS API from Orionis. Learn the request methods, send parameters and bodies, authenticate, read responses and test your application."
editUrl: true
lastUpdated: false
---

Use the outbound HTTP client from a controller or service in your existing Orionis application. `Http` uses the client already managed by that application's runtime. The examples read and update a remote product catalog; adapt their profile and provider contract to your existing integration. No new project, application instance or event loop is required.

## Make your first request

Add this function to an existing application service, or save it as `app/services/catalog_lookup.py` if that path is available. An async controller action can import it and call `await fetch_product(42)`. Use the existing `catalog` profile; only add a destination/profile below when this integration is new. If the service package is genuinely missing, make it importable with `app/services/__init__.py`.

```python
from orionis.support.facades import Http


async def fetch_product(product_id: int) -> object:
    """Read a product from the configured catalog integration.

    Parameters
    ----------
    product_id : int
        Identifier understood by the remote catalog.

    Returns
    -------
    object
        Decoded JSON document returned by the catalog.
    """
    catalog = Http.client("catalog").acceptJson()
    reply = await catalog.get(f"/products/{product_id}")
    return reply.throw().json()
```

`client("catalog")` selects the provider and `acceptJson()` sets the `Accept` header. `get()` sends `GET /products/42`. If the API returns `200` with `{"data":{"id":42,"name":"Desk lamp"}}`, the function returns that document as a Python dictionary. `throw()` raises on a 4xx or 5xx response. [Read responses and handle failures](/en/http-client/responses)

## Choose a request method

Inside an async function, prepare the client and sample product. This catalog uses JSON Merge Patch for partial updates. Each table row is a separate call. Follow the method link for a full example of what goes on the wire and how to read the response.

```python
from orionis.support.facades import Http

catalog = Http.client("catalog")
product = {"sku": "NB-42", "name": "Notebook", "stock": 8}
merge_patch = {"Content-Type": "application/merge-patch+json"}
```

| I want to… | Method and example |
| --- | --- |
| List the second page of products | [GET](/en/http-client/requests#get) · `await catalog.get("/products", params={"page": "2"})` |
| Create a product | [POST](/en/http-client/requests#post) · `await catalog.post("/products", json=product)` |
| Replace a product | [PUT](/en/http-client/requests#put) · `await catalog.put("/products/42", json=product)` |
| Change just the stock | [PATCH](/en/http-client/requests#patch) · `await catalog.patch("/products/42", json={"stock": 5}, headers=merge_patch)` |
| Delete a product | [DELETE](/en/http-client/requests#delete) · `await catalog.delete("/products/42")` |
| Read the headers without downloading a body | [HEAD](/en/http-client/requests#head) · `await catalog.head("/products/42")` |
| Discover which operations the server advertises | [OPTIONS](/en/http-client/requests#options) · `await catalog.options("/products")` |
| Search with a body when the API supports it | [QUERY](/en/http-client/requests#query) · `await catalog.query("/products", json={"in_stock": True})` |

If your application chooses the verb at runtime, pass it explicitly, for example `await catalog.send("GET", "/products/42")`. [Use the generic sender](/en/http-client/requests#send)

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

## Choose how to send the data

Use `params=` for values in the URL, such as filters and page numbers. Use `json=` for JSON, `data=` for an HTML-style form, or `content=` for raw bytes. The server determines the format. You can combine URL parameters with one body format in the same call. [Examples of each format, headers and authentication](/en/http-client/request-data)

## Configure the destination

Keep the application's current destinations, profiles and limits. If the catalog integration is already configured, continue directly to its service. Otherwise add its origin and profile through the project's existing `http_client` configuration. The core reads environment values even without a local file. This minimal dotenv reference shows the two relevant values; merge the catalog entries into existing collections rather than replacing them.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['https://catalog.example.com']"
HTTP_CLIENT_CLIENTS="dict:{'catalog': {'base_url': 'https://catalog.example.com'}}"
```

Only if an editable `config/http_client.py` is missing and your project needs one, the optional generator is:

```shell
uv run orionis bootstrap:config http_client
```

The default allowlist is empty. `allowed_origins` authorizes a normalized HTTP or HTTPS origin; `clients` assigns the name `catalog` to a base URL on it. The examples use HTTPS. A profile can include a path prefix, such as `/v2`; keep fixtures and provider routes consistent with that prefix. Configuration does not turn the example hostname into a live provider. Apply deliberate changes through the application's existing reload and [compiled configuration](/en/application/paths-and-caching) workflow. [Profiles, ports and limits](/en/http-client/configuration)

## Run the first request without a provider account

This optional verification uses the existing application test runner and the configured example `catalog` profile. Save it as `tests/test_http_client.py` only if that filename is free, adjusting the service import if you added the function elsewhere. It supplies the catalog response without network access; destination authorization and limits still apply. A different method or prepared URL fails to match the fixture.

```python
from app.services.catalog_lookup import fetch_product
from orionis.support.facades import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    """Verify the catalog service without making a network call."""

    async def testFetchProduct(self) -> None:
        """Read the configured product through a strict fixture.

        Returns
        -------
        None
            Confirm the response document and the recorded request count.
        """
        url = "https://catalog.example.com/products/42"
        document = {"data": {"id": 42, "name": "Desk lamp"}}
        fixtures = {("GET", url): Http.response(document)}
        async with Http.fake(fixtures) as fake:
            product = await fetch_product(42)
            # Use the assertion API provided by Orionis TestCase.
            self.assertEqual(product, document)  # noqa: PT009
            fake.assertSentCount(1)
```

```shell
uv run orionis tests --start-dir tests --file-pattern test_http_client.py --no-panel
```

Expect **one passing test**. If the runner discovers zero tests, check the file and method names. For `HttpConfigurationException`, check that the profile exists. For `HttpDestinationException`, check the configured origin and that the bound path starts with `/`. [Test additional scenarios](/en/http-client/testing)

## Use the client in your application

- [Application integrations](/en/http-client/integrations) — use the same service in a controller, with optional command and queue integrations.
- [Concurrency and lifecycle](/en/http-client/runtime) — bound concurrent calls and deadlines, handle cancellation and close resources.
- [Integration recipes](/en/http-client/recipes) — paginate, use ETags, upload small files or handle rate limits.

The API reference lists signatures, accepted types and return values. [IHttpManager](https://api.orionis-framework.com/orionis.http.client.contracts.IHttpManager.html) · [PendingRequest](https://api.orionis-framework.com/orionis.http.client.PendingRequest.html) · [ClientResponse](https://api.orionis-framework.com/orionis.http.client.ClientResponse.html)

See the [consolidated client reference](/en/http-client/reference) for the complete current configuration, response and exception summary.
