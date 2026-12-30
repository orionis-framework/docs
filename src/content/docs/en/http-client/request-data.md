---
title: "Parameters, request bodies and authentication"
description: "Build a request with URL parameters, JSON, forms or raw bytes. Choose an origin, add headers and credentials, and set time limits."
editUrl: true
lastUpdated: false
---

Use the integration already configured in your existing application. The `catalog` profile and `https://catalog.example.com` from [your first request](/en/http-client) are illustrative; map them to your authorized destination and provider paths. Add a new origin/profile only when introducing a new integration, preserving the current environment and entries. Call these functions from an existing service or controller; commands and native tests are optional checks. The facade import is:

```python
from orionis.support.facades import Http
```

## Choose a destination

### Use an absolute URL

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def product_by_url() -> object:
    """Read a product from an authorized absolute URL.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    result = await Http.get("https://catalog.example.com/products/42")
    return result.throw().json()
```

For a one-off call, pass the full authorized HTTP or HTTPS URL. Use HTTPS for remote credentials. Orionis checks the origin against `allowed_origins` and uses the global limits. The same destination works with `Http.get(url)`, `Http.head(url)`, `Http.options(url)`, `Http.query(url, json=filters)`, `Http.post(url)`, `Http.put(url)`, `Http.patch(url)` and `Http.delete(url)`. Use `Http.send(method, url)` when choosing the verb at runtime. `QUERY` requires an explicit body. Await each call.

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

### Bind an origin for several calls

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def product_on_origin() -> object:
    """Read a product through a bound destination.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    catalog = Http.baseUrl("https://catalog.example.com")
    result = await catalog.get("/products/42")
    return result.throw().json()
```

`baseUrl()` accepts an authorized HTTP or HTTPS origin, its optional port and an optional base path. For example, `baseUrl("https://catalog.example.com/v2").get("/products/42")` targets `/v2/products/42`. The prefix is appended to request paths; it does not restrict origin authorization to that prefix. Reuse `catalog` for other resources on that origin.

### Select a named integration

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def product_by_profile() -> object:
    """Read a product through its existing integration profile.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    catalog = Http.client("catalog")
    result = await catalog.get("/products/42")
    return result.throw().json()
```

`client("catalog")` loads the origin, headers and budgets from its [profile](/en/http-client/configuration). Once you select a profile or bind an origin, start each path with a single slash. Orionis rejects `products/42`, `//another-host/products` and absolute URLs on that chain.

## Add parameters to the URL

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def list_products() -> object:
    """Read one filtered page from the configured catalog.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    result = await Http.client("catalog").get(
        "/products", params={"page": "2", "sort": "name"},
    )
    return result.throw().json("data")
```

This sends `GET /products?page=2&sort=name`. For unique keys, pass a dictionary of strings in `params`. Convert numbers, dates and booleans to the text representation your provider expects.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def filter_products() -> object:
    """Read products using repeated query parameters.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    result = await Http.client("catalog").get(
        "/products?page=2", params=[("tag", "home office"), ("tag", "café")],
    )
    return result.throw().json("data")
```

The URL is `/products?page=2&tag=home+office&tag=caf%C3%A9`. Pairs preserve order, allow repeated keys and are appended to parameters already present in the URL. Pass the original text for Orionis to encode once. The final URL can be up to 8192 bytes. Combine `params=` with a body when the method allows one. [Choose a method](/en/http-client/requests)

## Send JSON

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def create_product() -> object:
    """Create a catalog product using a JSON document.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    catalog = Http.client("catalog").acceptJson()
    result = await catalog.post(
        "/products", json={"sku": "NB-42", "name": "Notebook", "stock": 8},
    )
    return result.throw().json("data.id")
```

`json=` serializes the object as UTF-8 and adds `Content-Type: application/json`. `acceptJson()` sends `Accept: application/json` to request JSON in the **response**. This example expects an object such as `{"data":{"id":42}}` from the API.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def change_stock() -> int:
    """Change stock using the provider's JSON media type.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    result = await Http.client("catalog").patch(
        "/products/42",
        json={"stock": 4},
        headers={"Content-Type": "application/merge-patch+json"},
    )
    return result.throw().status()
```

If the endpoint requires a specific JSON media type, pass it in `headers=`. The encoder accepts `application/json` and `application/…+json`. A `Content-Type: text/plain` or an explicit charset other than UTF-8 with `json=` raises `HttpRequestException` before sending.

Supported values are dictionaries with string keys, lists, strings, finite numbers, booleans and `None`. Convert dates, decimals and application models to those types. Alongside the profile’s byte limit, the client checks nesting depth (64 levels) and the number of visited values (65,536).

## Omit the body, send JSON null or send zero bytes

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def trigger_refresh() -> int:
    """Submit a refresh without a request body.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    result = await Http.client("catalog").post("/refresh")
    return result.throw().status()


async def unset_preference() -> int:
    """Send an explicit JSON null preference.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    result = await Http.client("catalog").put("/preferences/default", json=None)
    return result.throw().status()


async def clear_note() -> int:
    """Replace the product note with zero bytes.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    result = await Http.client("catalog").put(
        "/products/42/note", content=b"", headers={"Content-Type": "text/plain"},
    )
    return result.throw().status()
```

The first function requests an action without supplying a body. The second sends the four bytes of `null` with a JSON media type. The third explicitly supplies zero bytes as plain text. An omitted body and an empty body can have the same wire length. Choose the representation your provider accepts. Supply one body argument per send. `GET` and `HEAD` reject explicit bodies. `QUERY` requires an explicit body and a concrete media type.

## Send a form

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def submit_form() -> int:
    """Submit a URL-encoded subscription form.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    result = await Http.client("catalog").post(
        "/subscriptions", data={"email": "reader@example.com", "list": "stock alerts"},
    )
    return result.throw().status()
```

`data=` encodes the form as `application/x-www-form-urlencoded`. Here the body is `email=reader%40example.com&list=stock+alerts`. Both dictionary keys and values are strings.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def replace_tags() -> int:
    """Replace product tags using repeated form fields.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    form = Http.client("catalog").asForm()
    result = await form.put("/products/42/tags", data=[("tag", "new"), ("tag", "sale")])
    return result.throw().status()
```

`asForm()` reserves that chain for form data. The pairs send `tag=new&tag=sale` in order. Using `json=` or `content=` on an `asForm()` chain raises `HttpRequestException`. If you set the form media type explicitly, use `application/x-www-form-urlencoded` and UTF-8 if you specify a charset.

## Send text, upload bytes and download files

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def save_note(text: str) -> int:
    """Save a UTF-8 product note through the existing integration.

    Parameters
    ----------
    text : str
    Note text encoded as UTF-8 for the provider.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    result = await Http.client("catalog").put(
        "/products/42/note",
        content=text.encode("utf-8"),
        headers={"Content-Type": "text/plain; charset=utf-8"},
    )
    return result.throw().status()
```

`content=` sends a `bytes` object as supplied. For text, choose an encoding and declare that encoding to the service. For XML, for example, encode the document and use the provider’s required media type.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http
from http import HTTPStatus


async def upload_label(pdf: bytes) -> int:
    """Send the supplied PDF bytes as the entire request body.

    Parameters
    ----------
    pdf : bytes
    Complete PDF bytes within the existing request budget.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    result = await Http.client("catalog").put(
        "/products/42/label", content=pdf, headers={"Content-Type": "application/pdf"},
    )
    return result.throw().status()


async def download_label() -> bytes:
    """Read a bounded PDF after checking its media type.

    Returns
    -------
    bytes
    Complete PDF body within the configured response budget.
    """
    result = await Http.client("catalog").get(
        "/products/42/label", headers={"Accept": "application/pdf"},
    )
    result.throw()
    media = (result.header("Content-Type") or "").split(";", 1)[0].strip().lower()
    if result.status() != HTTPStatus.OK or media != "application/pdf":
        message = "Expected a PDF document"
        raise ValueError(message)
    return result.body()
```

If you have a PDF as bytes, `upload_label` sends it as the entire body. `download_label` checks the status and media type before returning the bytes. Keep uploads and downloads within the profile’s request and response budgets. Orionis buffers the full body in memory. Its public API has no multipart encoder (`files=`) or streaming download iterator. For a size-limited read from disk, see [integration recipes](/en/http-client/recipes).

## Share headers and override them for one request

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def translated_products() -> tuple[object, object]:
    """Read translated and original names using independent headers.

    Returns
    -------
    tuple[object, object]
    Translated and original provider values, respectively.
    """
    english = Http.client("catalog").acceptJson().withHeaders({"Accept-Language": "en"})
    spanish = await english.get("/products/42", headers={"accept-language": "es"})
    original = await english.get("/products/42")
    return (spanish.throw().json("data.name"), original.throw().json("data.name"))
```

The first call sends `Accept-Language: es` and the second sends `Accept-Language: en`. Both request JSON and read the `data.name` field from the catalog response. Precedence runs from profile headers, to chain methods, to per-call `headers=`. Header names are case-insensitive. Each builder such as `withHeaders()` returns an independent chain, so you can reuse the original.

Use valid HTTP field names and printable ASCII string values without leading or trailing spaces. Before an origin is bound, `withHeaders()` accepts `Accept` and `Content-Type`. The combined header budget is 16 KiB, including generated fields. Reserved names are `Authorization`, `Cookie`, `Cookie2`, `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Keep-Alive`, `Proxy-Authorization`, `Proxy-Authenticate`, `Proxy-Connection`, `TE`, `Trailer`, `Upgrade`, `Accept-Encoding` and `Expect`.

## Authenticate requests

Select the profile or bind an origin with `baseUrl()` before attaching credentials. Obtain secrets at runtime, for example from your application’s secret store. Headers declared in profile configuration are included in the configuration cache.

### Bearer token

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def private_product(token: str) -> object:
    """Read a private product with a runtime bearer credential.

    Parameters
    ----------
    token : str
    Raw bearer credential obtained for this integration.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    catalog = Http.client("catalog").withToken(token)
    result = await catalog.get("/products/42")
    return result.throw().json()
```

`withToken` builds `Authorization: Bearer …`. Pass only the token value from your provider, as printable ASCII without spaces.

### Basic authentication

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def supplier_product(username: str, password: str) -> object:
    """Read a supplier product with Basic authentication.

    Parameters
    ----------
    username : str
    Basic-authentication username without a colon.
    password : str
    Runtime password obtained for this integration.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    catalog = Http.client("catalog").withBasicAuth(username, password)
    result = await catalog.get("/products/42")
    return result.throw().json()
```

Orionis encodes `username:password` as UTF-8 and Base64 and builds `Authorization: Basic …`. The username must be free of colons. Supply both credentials as printable text.

### API key in a header

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def partner_product(api_key: str) -> object:
    """Read a partner product using its API-key header.

    Parameters
    ----------
    api_key : str
    Runtime API-key value accepted by the provider.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    catalog = Http.client("catalog").withHeaders({"X-API-Key": api_key})
    result = await catalog.get("/products/42")
    return result.throw().json()
```

Use the field name specified by the provider. The key belongs to the derived chain and its requests. Keep secrets out of URLs and authentication headers out of logs.

## Set time limits for a request

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades import Http


async def check_stock() -> object:
    """Read stock within the selected profile's time ceilings.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    catalog = Http.client("catalog").timeout(2).connectTimeout(1).deadline(4)
    result = await catalog.get("/products/42/stock")
    return result.throw().json("stock")
```

Values are positive seconds. `timeout(2)` applies up to 2 s to connecting, reading, writing and waiting for a pool connection, respecting each phase ceiling. `connectTimeout(1)` then sets the connect phase to 1 s. `deadline(4)` caps the complete operation, including waiting, at 4 s. The latter two setters reject values above their profile ceilings. See [concurrency and cancellation](/en/http-client/runtime) and [examples for each HTTP method](/en/http-client/requests#get).
