---
title: "Send requests"
description: "Choose a destination and HTTP method, append URL parameters, authenticate a request and encode JSON, forms or raw bytes."
editUrl: true
lastUpdated: false
---

The following examples use the `catalog` profile from [Configure integrations](/en/http-client/configuration). A controller, command or job calls these functions inside Orionis's running async application. Import `Http` from `orionis.support.facades.http`. Calling `client()` or a builder such as `acceptJson()` prepares a new chain synchronously. Use `await` on the method that sends the request.

## Choose the destination

| Starting point | Example | When to use it |
| --- | --- | --- |
| Named integration | `await Http.client("catalog").get("/products/42")` | Reuse its origin, headers and limits. |
| Origin selected in code | `await Http.baseUrl("https://catalog.example.com").get("/products/42")` | Use application defaults and bind a trusted origin before adding credentials. |
| Absolute URL | `await Http.get("https://catalog.example.com/products/42")` | Send a one-off request to an allowed origin without a profile. |

With a profile or `baseUrl()`, supply a path starting with a **single slash**, such as `/v2/products`. A bound client rejects a full URL, a path like `products` and a host-relative reference beginning with `//`. Without a bound origin, supply a full HTTPS URL. This rule also applies to URLs found in pagination or redirect responses. Before following one, verify its origin against the integration you intended to call. A named chain stays bound to its original origin.

## Read a list and pass URL parameters

The catalog below returns `{"data":{"items":[{"name":"Notebook"}]}}`. It accepts more than one `tag` in its URL. This function returns `["Notebook"]`.

```python
from orionis.support.facades.http import Http


async def product_names() -> list[str]:
    catalog = Http.client("catalog").acceptJson()
    response = await catalog.get(
        "/products?page=2",
        params=[("tag", "books"), ("tag", "music")],
    )
    return [item["name"] for item in response.throw().json("data.items")]
```

The final request is `GET /products?page=2&tag=books&tag=music`. For unique keys, `params={"page": "2", "sort": "name"}` is enough. For repeated keys or a specific order, use a list of string pairs. Orionis appends new parameters after any existing query. Give it the original text so it can escape spaces, accents and punctuation once. Convert numbers and booleans into the strings expected by the API. The final URL is limited to 8192 bytes. For a large structured filter, see [Search with HTTP QUERY](/en/http-client/query).

## Choose the method the API expects

All calls below use an already selected `catalog = Http.client("catalog")` inside an async function. Substitute the path and payload from the upstream API's contract.

| Intent | Example | How to use the result |
| --- | --- | --- |
| Read one product | `await catalog.get("/products/42")` | Read the representation with `throw().json()`. |
| Check metadata without downloading a body | `await catalog.head("/products/42")` | Inspect `status()` and `header("ETag")`. |
| Discover endpoint capabilities | `await catalog.options("/products")` | Look for response headers such as `Allow` or `Accept-Query` when the service supplies them. |
| Search with a body | `await catalog.query("/products", json={"available": True})` | Read the search results from a compatible endpoint. |
| Create a product | `await catalog.post("/products", json={"name": "Notebook"})` | The API may return `201` and a `Location` header. |
| Replace a product | `await catalog.put("/products/42", json={"name": "Notebook", "quantity": 5})` | Send the complete representation required by the service. |
| Update selected fields | `await catalog.patch("/products/42", json={"quantity": 6})` | Use the media type and patch format supported by the service. |
| Delete a product | `await catalog.delete("/products/42")` | A successful `204` has no body. Read the status. |

For code that chooses between supported methods at runtime, `await catalog.send("HEAD", "/products/42")` uses the same policy and response API. `send()` accepts the eight methods above. `GET` and `HEAD` reject an explicit body. For other methods, the upstream endpoint determines which payloads it accepts. Each awaited send makes one attempt. [Read responses and handle errors](/en/http-client/responses)

## Select a body encoder

Per-call options are `params=`, `headers=` and one of `json=`, `data=` or `content=`. You may omit the body when the method allows it. Pick the encoder from the service's documentation.

```python
from orionis.support.facades.http import Http


async def create_product():
    response = await Http.client("catalog").post(
        "/products", json={"name": "Notebook", "quantity": 2}
    )
    return response.throw().json()


async def update_labels():
    response = await Http.client("catalog").asForm().patch(
        "/products/42", data=[("label", "new"), ("label", "paper")]
    )
    return response.throw().status()


async def replace_document(document: bytes):
    response = await Http.client("catalog").put(
        "/products/42",
        content=document,
        headers={"Content-Type": "application/octet-stream"},
    )
    return response.throw().status()
```

- **JSON.** Pass dictionaries with string keys, lists, strings, finite numbers, booleans or `None`. For example, `json=None` sends the literal bytes `null`. Omitting `json` leaves the body absent. Convert dates, decimals and custom objects to the representation expected by the service. Orionis encodes UTF-8 JSON and supplies `application/json` by default. A compatible `application/*+json` format, such as the concrete type `application/merge-patch+json`, can be set explicitly.
- **Forms.** `data=` chooses `application/x-www-form-urlencoded` automatically. `asForm()` also selects that format for a reusable chain. A form accepts a mapping of strings or a sequence of string pairs. The example sends `label=new&label=paper`. The JSON and form encoders reject a conflicting `Content-Type` or an explicitly declared charset other than UTF-8.
- **Raw bytes.** Pass `bytes` to `content=` and choose `Content-Type` for the actual representation. For plain UTF-8 text, for example, use `content=message.encode("utf-8")` with `text/plain; charset=utf-8`. The v1 client accepts a bounded byte string. File objects, streaming iterators and a `files=` multipart option are outside this interface.

The byte ceiling applies to the encoded payload. Deep or very large JSON structures also have fixed limits of 64 nested levels and 65,536 visited values. Read the response using its reported format, for example, avoid `json()` on an empty `204`.

## Authenticate and add headers

Use a bound client for credentials. In this example the caller obtains a token at runtime, and the correlation ID applies only to a single GET.

```python
from orionis.support.facades.http import Http


async def private_product(token: str, request_id: str):
    catalog = Http.client("catalog").acceptJson()
    private = catalog.withToken(token)
    result = await private.get("/products/42", headers={"X-Request-ID": request_id})
    return result.throw().json()
```

For Basic authentication, replace `catalog.withToken(token)` with `catalog.withBasicAuth(username, password)`. A bearer token must be printable ASCII without spaces. Basic credentials accept printable text, including Unicode. The username cannot contain a colon. For a service that uses its own API-key header, use `catalog.withHeaders({"X-API-Key": api_key})` on the bound client. Neither tokens nor API keys belong in a URL or the compiled profile.

Profile headers provide defaults. `withHeaders({...})` and `acceptJson()` return new chains. Passing `headers={...}` on a send overrides the same name for that call. Matching is case-insensitive. The original `catalog` can be reused without the token from `private`. Before binding an origin, `withHeaders()` permits only `Accept` and `Content-Type`. Name headers using HTTP tokens and supply printable ASCII string values without surrounding spaces. The merged headers have a 16 KiB budget, including generated host and framing headers.

Orionis reserves the headers `Authorization`, `Cookie`, `Cookie2`, `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Keep-Alive`, `Proxy-Authorization`, `Proxy-Authenticate`, `Proxy-Connection`, `TE`, `Trailer`, `Upgrade`, `Accept-Encoding`, `Expect`. Use the authentication builders for `Authorization`. A received `Set-Cookie` is available on the response. Each new request gets its own explicitly selected credentials.
