---
title: "Responses, cookies and downloads"
description: "Build HTTP responses, return schemas, configure JSON, headers and cookies, render views, and deliver files, streams and SSE events."
editUrl: true
lastUpdated: false
---

A response defines the HTTP status, headers and body received by the client. Orionis provides specific classes and the `response` factory, imported directly from `orionis.http`. The controller prepares and returns the result; the kernel and ASGI/RSGI adapters deliver it.

`response` is a shared, stateless `ResponseFactory`. Its methods are synchronous. Await the `PendingView` returned by `view()` to render a template. Use `schema()` inside an HTTP action to attach delivery options to the schema instance you return.

## Your first response from a controller

This endpoint demonstrates how to control the status, JSON body and a header. The data is illustrative; it does not save products.

```python
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
from orionis.support.facades import Route


class CreateProductController(BaseController):
    """Return the product creation example."""

    async def __call__(self) -> JSONResponse:
        """Return the created product and its location.

        Returns
        -------
        JSONResponse
            Return the created product and its location.
        """
        return response.json(
            {"id": 7, "name": "Notebook"},
            status_code=201,
            headers={"Location": "/products/7"},
        )


Route.post("/responses/products", CreateProductController)
```

Integrate this action into an appropriate existing controller or the API route file already registered by your application, commonly `routes/api.py`. Keep one registration for the example's method/path and preserve other endpoints. The existing HTTP process delivers the response; independent factory fragments can be used inside your real actions or services.

```bash
curl -i -X POST http://127.0.0.1:8000/responses/products
```

The optional curl check targets the existing application: replace the illustrative local origin with its actual origin and deployment prefix. This action returns status `201`, `Content-Type: application/json; charset=utf-8`, `Location: /products/7` and body `{"id":7,"name":"Notebook"}`. In PowerShell, use `curl.exe` when `curl` is an alias.

You can also construct the class directly: `JSONResponse(content, status_code=201, headers=...)`. The factory lets you use a single import when working with different representations.

## What an action can return

For ordinary routes, the kernel examines the actual returned value, rather than its annotation:

| Returned value | Handling |
| --- | --- |
| `Response` or a subclass | Preserves its status, headers and body. |
| `dict` | Converts it to `JSONResponse` with status `200`. |
| Orionis `Schema` | Validates types, constraints and rules, then sends JSON. The default status is `200`. Set HTTP options with [`response.schema()`](#validated-response). |
| Other `msgspec.Struct` | Serializes it through `JSONResponse` with status `200`. |
| `list`, `str`, `bytes`, `None` or other objects | Unsupported as direct returns: wrap them in an appropriate response. |
| `PendingView` | The action must await it with `await` and return the rendered `HTMLResponse`. |
| `ResponseTemplate` | Return `template.make()` to obtain a `Response`. |

For example, `return {"ready": True}` is valid, but use `return response.json([1, 2, 3])` for a list, `return response.text("Ready")` for text, and `return response.noContent()` for an empty body.

Annotating `-> JSONResponse` or `-> ProductSchema` does not convert the returned value. Automatic output validation activates when an actual `Schema` instance is returned. `HttpResponse` is a type alias for `Response`, useful for annotating actions that can return different responses; it is not used as a constructor or an argument to `isinstance()`.

[Fallback](/en/http/routing) handlers require an explicit `Response`: they do not receive the automatic dictionary or schema conversion available to ordinary routes.

## Response classes and factory

| Factory | Resulting class | Use |
| --- | --- | --- |
| `response.make(...)` | `Response` | Bytes or generic content with an explicit representation. |
| `response.json(...)` | `JSONResponse` | Data serialized to JSON. |
| `response.schema(...)` | Same `Schema` instance | Validated JSON with optional status, headers and background task. |
| `response.text(...)` | `PlainTextResponse` | Plain text or bytes. |
| `response.html(...)` | `HTMLResponse` | Already constructed HTML. |
| `response.view(...)` | `PendingView` → `HTMLResponse` | Asynchronous template rendering. |
| `response.redirect(...)` | `RedirectResponse` | A 3xx status and Location header. |
| `response.noContent(...)` | `Response` | An empty body, with an initial status of 204. |
| `response.stream(...)` | `StreamingResponse` | A sequence of byte chunks. |
| `response.eventStream(...)` | `EventStreamResponse` | Server events in SSE format. |
| `response.file(...)` | `FileResponse` | A local file, with an inferred or explicit MIME type. |
| `response.download(...)` | `FileResponse` | A file with attachment disposition. |

These classes, `ResponseFactory`, `ResponseTemplate`, `ServerSentEvent`, `HttpResponse` and `response` are exported from `orionis.http`. You do not need to import their internal files.

### Common arguments and defaults

| Argument | Behavior |
| --- | --- |
| `content` | Response content; required for JSON and streams. `make()` uses `None`; HTML and text use `""`. |
| `status_code` | An integer or `HTTPStatus` between 100 and 599. Defaults to `200`; redirect uses `302` and noContent uses `204`. |
| `headers` | A mapping of names to text values; defaults to `None`. Use `addHeader()` for repeated values. |
| `background` | `BackgroundTask` or `BackgroundTasks`; defaults to `None`. Awaited after successful delivery. |
| `media_type` | Available in make, stream and file; defaults to `None`. File infers it when omitted. |

`download()` uses status 200 and does not expose `chunk_size`. Use `file()` or `FileResponse` to configure these values. `view()` accepts keyword-only `status_code`, `headers`, `background`, and `context`, together with template variables.

To use the framework's status constants, import `HTTPStatus` from `orionis.http.enums`, for example `status_code=HTTPStatus.CREATED`.

The base class `Response(content=None, status_code=200, headers=None, media_type=None, background=None)` accepts text, bytes or an asynchronous source. Its rendering converts `None` to `b""`, preserves bytes, converts `bytearray` and `memoryview` to bytes, encodes text as UTF-8, and converts other values through `str(...)`. Therefore, `Response({"ok": True})` does not produce JSON.

:::note[Media type and header]
In `Response`, `response.make()` and `ResponseTemplate`, `media_type` is metadata and **does not create a Content-Type header**. Set the header explicitly. Specialized JSON, HTML, text, file and streaming responses prepare their corresponding header.
:::

## JSON and serialization options

`response.json(content, ...)` and `JSONResponse(content, ...)` accept objects, lists, simple values and `None`, which serializes as `null`. Serialization occurs when the response is constructed.

```python
import json
from orionis.http import response

result = response.json([
    {"id": 7, "name": "Notebook"},
    {"id": 8, "name": "Pen"},
])
assert result.getStatusCode() == 200
assert len(json.loads(result.getBody())) == 2
```

### JSON-specific options

All are passed by name, after the common arguments:

| Option | Default | Purpose |
| --- | --- | --- |
| `indent` | `None` | Indentation for formatted JSON. |
| `ensure_ascii` | `False` | Escape non-ASCII characters when `True`. |
| `separators` | `None` | A tuple of item and key separators. |
| `default` | `None` | A function that converts types unsupported by the serializer; when omitted, uses the framework encoder. |

```python
from orionis.http import JSONResponse, response
from orionis.support.facades import Route


class ProductCode:
    """Represent a product code for custom JSON encoding."""

    def __init__(self, value: str) -> None:
        """Store the product code.

        Parameters
        ----------
        value : str
            Product code or object supplied to the encoder.

        Returns
        -------
        None
            Store the product code.
        """
        self.value = value


def encode_product_code(value: object) -> str:
    """Encode a product code as JSON text.

    Parameters
    ----------
    value : object
        Product code or object supplied to the encoder.

    Returns
    -------
    str
        Text representation of the product code.
    """
    if isinstance(value, ProductCode):
        return value.value
    raise TypeError(f"Unsupported JSON value: {type(value).__name__}")


async def formatted_product() -> JSONResponse:
    """Return a product using the custom JSON encoder.

    Returns
    -------
    JSONResponse
        JSON payload with the endpoint status and headers.
    """
    return response.json(
        {"code": ProductCode("P-007"), "name": "Cuaderno"},
        indent=2,
        ensure_ascii=False,
        separators=(",", ": "),
        default=encode_product_code,
    )


Route.get("/responses/formatted-product", formatted_product)
```

The `default` function converts unsupported objects it receives; it does not transform every value in the document.

### Supported types and formatting differences

With `indent=None`, `ensure_ascii=False` and `separators=None`, Orionis uses `msgspec.json.encode`. This compact path supports schemas, Struct, dataclasses, dates/times, Decimal, UUID, Enum, sets and bytes; binary values are encoded as Base64.

Changing any of those three options uses `json.dumps`. The framework's default encoder converts dates/times through `isoformat()`, Decimal and UUID to text, Enum to its value, and sets to lists. It does not add support for Schema/Struct, dataclasses or bytes in that path.

Therefore, `response.json(schema)` works, but `response.json(schema, indent=2)` requires converting it first, for example with `response.json(schema.toDict(), indent=2)`. Fields that still contain bytes or other incompatible types need a conversion or a custom encoder. The two serialization paths do not guarantee identical textual representations for every type.

<a id="validated-response"></a>

## Schemas as HTTP responses

Return a `Schema` instance from your controller to validate the output before sending JSON. Use `response.schema(content, *, status_code=200, headers=None, background=None)` when you also need a different status, a header or a task after delivery.

Add this example to `routes/api.py` outside any route group in your application. The controller uses a fixed product so you can compare three response paths without writing to a database.

```python
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
from orionis.schemas import Schema
from orionis.schemas.constraints import MinLength
from orionis.schemas.fields import Field
from orionis.schemas.validator import Schema as Validator
from orionis.support.facades import Route


class ProductOutput(Schema):
    """Describe the product response fields."""

    id: int
    name: Field[str, MinLength(2)]


class ProductController(BaseController):
    """Expose product output validation examples."""

    async def show(self, product_id: int) -> ProductOutput:
        """Return a product for automatic output validation.

        Parameters
        ----------
        product_id : int
            Product identifier converted from the route parameter.

        Returns
        -------
        ProductOutput
            Return a product for automatic output validation.
        """
        return ProductOutput(id=product_id, name="Notebook")

    async def create(self) -> ProductOutput:
        """Return validated product data and the resource location."""
        product = ProductOutput(id=7, name="Notebook")
        return response.schema(
            product,
            status_code=201,
            headers={"Location": "/responses/products/7"},
        )

    async def checked(self) -> JSONResponse:
        """Validate product data before constructing its response.

        Returns
        -------
        JSONResponse
            Validate product data before constructing its response.
        """
        produced_data = {"id": 7, "name": "Notebook"}
        product = await Validator.validate(produced_data, ProductOutput)
        return response.json(product)


Route.get("/responses/products/{product_id:int}", [ProductController, "show"])
Route.post("/responses/schema-product", [ProductController, "create"])
Route.get("/responses/checked-product", [ProductController, "checked"])
```

```bash
curl -i http://127.0.0.1:8000/responses/products/7
curl -i -X POST http://127.0.0.1:8000/responses/schema-product
curl -i http://127.0.0.1:8000/responses/checked-product
```

All three return `{"id":7,"name":"Notebook"}`; `create` uses status `201`. The data is fixed to demonstrate responses, without persistence.

Distinguish these mechanisms:

- The `ProductOutput(...)` constructor does not run the validation pipeline.
- Returning the instance directly, as in `show`, validates its types, constraints, and rules before serialization. Invalid output produces a server error `500` with default handling.
- `create` calls `response.schema()` and returns that same instance. It receives the same checks as `show`. Verify `201` and `Location: /responses/products/7`. Change the name to `"N"` to trigger `MinLength(2)`. Expect `500`, no custom `Location` and no scheduled task. Restore the valid name after testing.
- `-> ProductOutput` describes the return, but does not validate or convert a dictionary.
- `await Validator.validate(data, ProductOutput)` checks types, constraints and rules asynchronously before returning the instance.

To add a wrapper after validation, serialize the schema explicitly.

```python
def product_envelope(product):
    return response.json({"data": product.toDict()})
```

### HTTP options for a validated result

- Call `response.schema()` synchronously during the request and return its result directly. Wrapping it in `response.json()` bypasses automatic validation. A new instance loses the options.
- Use a status from `200` through `599` except `204`, `205` and `304`. Use `response.noContent()` for an empty response.
- Orionis copies the headers when you call the method. Use unique names regardless of case and leave `Content-Length` and `Transfer-Encoding` to the transport. If you specify `Content-Type`, use `application/json` with an optional UTF-8 charset.
- Pass a `BackgroundTask` via `background=` for work that should run after successful delivery. Declare the status and headers in [OpenAPI](/en/openapi/responses#schema-status) as well.

Input and output schemas can be different classes. The [controller and schema guide](/en/validation/controllers-and-http) explains body injection and output validation; [other integrations](/en/validation/integrations) describe their differences from MCP and Realtime.

## Text, HTML and empty responses

`text()` produces `text/plain; charset=utf-8` and `html()` produces `text/html; charset=utf-8`. Both accept text or bytes, with an initial status of 200. A supplied Content-Type header is preserved.

```python
from orionis.http import response

text = response.text("Ready")
html = response.html("<h1>Ready</h1>")
empty = response.noContent()
assert text.getBody() == b"Ready"
assert html.getHeader("Content-Type") == ["text/html; charset=utf-8"]
assert empty.getStatusCode() == 204 and empty.getBody() == b""
```

The last endpoint returns status `204` and an empty body. `response.json(None)` is different: it produces JSON `null` and status 200 unless configured otherwise.

`html()` delivers already constructed HTML without escaping its values. To compose a page with dynamic data, use a template with the corresponding rendering.

## Generic responses: XML, MessagePack and binary data

For a format without a specialized class, serialize the content first and use `response.make()` or `Response` with an explicit Content-Type:

```python
from xml.etree.ElementTree import Element, SubElement, tostring
import msgspec
from orionis.http import response

root = Element("product")
SubElement(root, "id").text = "7"
xml = response.make(
    tostring(root, encoding="utf-8", xml_declaration=True),
    headers={"Content-Type": "application/xml; charset=utf-8"},
    media_type="application/xml",
)
packed = response.make(
    msgspec.msgpack.encode({"id": 7, "name": "Notebook"}),
    headers={"Content-Type": "application/msgpack"},
    media_type="application/msgpack",
)
binary = response.make(
    b"\x00\x01\x02",
    headers={"Content-Type": "application/octet-stream"},
    media_type="application/octet-stream",
)
```

The body is delivered in the selected format; no representation is selected automatically from `Accept`. If an endpoint offers several representations, inspect the request and explicitly construct the corresponding response.

## Render an HTML view

Create `resources/views/responses/preview.html` inside the configured views directory:

```html
<!doctype html>
<h1>{{ product.name }}</h1>
<p>Product #{{ product.id }}</p>
```

In the configured WEB routes file, usually `routes/web.py`:

```python
from orionis.http import HTMLResponse, response
from orionis.support.facades import Route


async def product_page() -> HTMLResponse:
    """Render the product preview and its HTTP options.

    Returns
    -------
    HTMLResponse
        Rendered HTML with the configured HTTP options.
    """
    return await (
        response.view(
            "responses.preview",
            status_code=201,
            headers={"Cache-Control": "no-store"},
            context={"status_code": "preview"},
            product={"id": 7, "name": "Notebook"},
        )
    )


Route.get("/responses/product-page", product_page)
```

`view(template, *, status_code=200, headers=None, background=None, context=None, **variables)` returns a `PendingView`. Awaiting it renders the template and produces `HTMLResponse` with `X-Orionis-Render: SSR`. Mutations such as `setHeader()` or `withCookie()` are queued and applied to the rendered result.

The example returns status `201` and `Cache-Control: no-store`. HTTP options are separate from template variables. Use `context` to pass a reserved name such as `status_code` to the template. Additional variables override matching `context` keys. You can chain `withStatusCode()`, `withHeaders()`, and `withBackground()` before awaiting the result. Options are validated when rendering, and queued mutations are applied in their registration order. Awaiting the same pending view twice renders it again.

See [views and rendering](/en/views/rendering-templates) for template names, configuration and form helpers.

## Redirects and flash data

`response.redirect(url, status_code=302, headers=None, background=None)` creates a `RedirectResponse`, writes `Location` and a text body of `Redirecting to ...`. The status must be between 300 and 399.

```python
from orionis.http import RedirectResponse, response
from orionis.support.facades import Route


async def go_to_product() -> RedirectResponse:
    """Redirect to the product endpoint.

    Returns
    -------
    RedirectResponse
        Redirect carrying the target location and optional flash data.
    """
    return response.redirect("/responses/products/7", status_code=303)


Route.get("/responses/go-to-product", go_to_product)
```

```bash
curl -i http://127.0.0.1:8000/responses/go-to-product
```

The client decides whether to follow the redirect; `curl -L` follows it. Prepare an application destination or one that has already been validated.

### Preserve input and errors in WEB

Flash methods are inherited from `Response` and support chaining. On a WEB route with a session, this handler prepares the data displayed when returning to a form:

```python
from orionis.http import RedirectResponse, response
from orionis.support.facades import Route


async def review_profile() -> RedirectResponse:
    """Queue form feedback for the next web request.

    Returns
    -------
    RedirectResponse
        Redirect carrying the target location and optional flash data.
    """
    return (
        response.redirect("/profile", status_code=303)
        .withFlash("notice", "Review the submitted fields.")
        .withInput({"name": "Ada", "email": "invalid"})
        .withErrors({"email": ["Use a valid email address."]})
    )


Route.post("/responses/review-profile", review_profile)
```

Register it in `routes/web.py` and use your GET `/profile` route to display the form. The POST needs the CSRF token from the WEB flow.

| Method | Purpose |
| --- | --- |
| `withFlash(key, value=None)` | Stores flash data for the next request. |
| `withInput(values)` | Preserves a mapping of values for the `old()` helper. |
| `withErrors(errors)` | Normalizes errors from a mapping or a validation exception. |
| `getFlashData()` | Reads the queued dictionary, or `None` when there is no data. |

Session middleware applies the state before delivering the response; without that session cycle, flash data does not persist. `withInput()` excludes known sensitive names at the top level, such as `password`; it does not recursively filter every possible secret. See [sessions and flash data](/en/sessions/state-and-flash).

## Response headers and status

You can pass `headers` to the constructor or modify the instance before returning it:

```python
from orionis.http import response

result = response.json({"ready": True}).withStatusCode(202)
result.setHeader("X-Service", "catalog")
result.addHeader("Vary", "Accept")
result.addHeader("Vary", "Origin")
result.removeHeader("X-Unused")
assert result.getHeader("vary") == ["Accept", "Origin"]
```

| Method or attribute | Behavior |
| --- | --- |
| `status_code` / `getStatusCode()` | Instance status. Use `withStatusCode()` to validate the range when changing it. |
| `media_type` / `getMediaType()` | Content type metadata. Changing it does not rewrite Content-Type. |
| `setHeader(key, value)` | Replaces all values for that header; returns `None`. |
| `addHeader(key, value)` | Adds a value without removing existing ones; returns `None`. |
| `getHeader(key)` | A list of values or `None`; never a single string under its contract. |
| `hasHeader(key)` | Checks presence. |
| `removeHeader(key)` | Removes the header; does not fail when absent. |
| `getStringHeaders()` | A list of text pairs, including repeated values. |
| `getRawHeaders()` | A list of `bytes` pairs encoded as Latin-1 for transport. |

Header lookups are case-insensitive. Use text names and values compatible with their encoding, without CR/LF. `setHeader()` and `addHeader()` are not fluent methods on Response: modify the variable, then return it, as in the example.

Specialized classes preserve the supplied Content-Type. `RedirectResponse` sets its own Location. Adapters also set `Server: Orionis ASGI` or `Orionis RSGI` during delivery.

Each response owns its mutable headers. Redirects and files set their metadata during construction. JSON is serialized during construction; streams are consumed during delivery.

Check both representations in a response test before choosing the format expected by your adapter.

```python
result = response.text("Ready", headers={"X-Region": "eu"})
raw = result.getRawHeaders()
readable = result.getStringHeaders()
assert raw and readable
```

### Fluent response configuration

Use `withStatusCode()`, `withHeaders()`, and `withBackground()` to adjust an existing response. Each returns that same response; these operations do not copy it. This example constructs an independent response and checks its options.

```python
from orionis.http import response

result = (
    response.json({"accepted": True})
    .withStatusCode(202)
    .withHeaders({"X-Preview": "true"})
)
assert result.getStatusCode() == 202
assert result.getHeader("x-preview") == ["true"]
```

The result is JSON with status `202` and `X-Preview: true`. `withStatusCode(status_code)` validates the range 100–599; `RedirectResponse` restricts it to 300–399. `withHeaders(mapping)` replaces supplied header names case-insensitively and preserves unrelated headers. `withBackground(task)` accepts a `BackgroundTask` or `BackgroundTasks`; `None` clears it. See [response tasks](/en/queues/background-tasks/response-tasks) for execution and error handling. Set these values before returning the response.

## Cookies

`setCookie()` adds a `Set-Cookie` header and returns `None`. `withCookie()` accepts the same arguments and returns the response itself for chaining.

| Argument | Default | Use |
| --- | --- | --- |
| `key` | Required | Cookie name. |
| `value` | `""` | Text value, encoded using percent-encoding. |
| `max_age` | `None` | Lifetime in seconds. |
| `expires` | `None` | `datetime`, text or integer; a datetime is converted to a GMT date. Other values are converted literally to text. |
| `path` | `"/"` | Path; `None` omits the attribute. |
| `domain` | `None` | Domain; omitted when not provided. |
| `secure` | `False` | Emits the Secure attribute. |
| `http_only` | `False` | Emits HttpOnly. |
| `same_site` | `"lax"` | `"lax"`, `"strict"`, `"none"`, or `None` to omit it. |
| `partitioned` | `False` | Emits the Partitioned attribute. |

After `key` and `value`, all arguments are passed by name. For relative expiration, use `max_age`; an integer `expires` is not interpreted as that interval. A `datetime` without an offset uses the timezone from `config/app.py`. For example, with `America/Bogota`, `datetime(2026, 11, 23, 21)` produces `Expires=Tue, 24 Nov 2026 02:00:00 GMT`. `same_site="none"` requires `secure=True`, or construction raises `ValueError`.

```python
from orionis.http import JSONResponse, Request, response
from orionis.support.facades import Route


async def set_preferences(request: Request) -> JSONResponse:
    """Set preferences using the current request scheme.

    Parameters
    ----------
    request : Request
        Active request supplied by the HTTP kernel.

    Returns
    -------
    JSONResponse
        JSON payload with the endpoint status and headers.
    """
    return (
        response.json({"saved": True})
        .withCookie(
            "theme",
            "dark",
            max_age=3600,
            http_only=True,
            secure=request.scheme == "https",
            same_site="lax",
        )
        .withCookies({
            "language": "es",
            "layout": {"value": "compact", "path": "/", "max_age": 3600},
        })
        .withoutCookie("obsolete", path="/")
    )


Route.post("/responses/preferences", set_preferences)
```

```bash
curl -i -X POST http://127.0.0.1:8000/responses/preferences
```

`withCookies(mapping)` accepts a text value for each name or a mapping with `setCookie` options. Each cookie produces a separate header.

`deleteCookie(key, *, path="/", domain=None)` and its fluent variant `withoutCookie(...)` emit past expiration and `Max-Age=0`. Use the path and domain with which the cookie was created. Configure `Secure` for cookies delivered over HTTPS and `HttpOnly` when client JavaScript should not read them. `Partitioned` requires `Secure` in supporting browsers. Acceptance rules depend on the browser. See [Set-Cookie on MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie) and [sessions](/en/sessions).

Update one preference and expire another on the same response.

```python
result = response.noContent()
result.setCookie("language", "es", path="/")
result.deleteCookie("old_language", path="/")
```

For a temporary preference, set an explicit expiration in UTC.

```python
from datetime import UTC, datetime, timedelta

result = response.noContent()
expires = datetime.now(UTC) + timedelta(days=7)
result.setCookie("theme", "dark", expires=expires)
```

## Files and downloads

Use the `Storage` facade to obtain files from configured disks and deliver their content through `response.stream()`. The `reports/users.csv` path is relative to the `local` disk defined in `config/filesystems.py`; see [Storage](/en/storage).

The `prepare_report()` helper creates the demonstration file. Run `await prepare_report()` from a command or asynchronous method in the booted application before trying the routes:

```python
from orionis.http import StreamingResponse, response
from orionis.support.facades import Route
from orionis.support.facades import Storage

REPORT_PATH = "reports/users.csv"


async def prepare_report() -> None:
    """Write the demonstration report to the local disk.

    Returns
    -------
    None
        Complete the operation without a return value.
    """
    await Storage.disk("local").put(REPORT_PATH, b"id,name\n1,Ada\n")


async def report_file() -> StreamingResponse:
    """Stream the stored report after checking its metadata.

    Returns
    -------
    StreamingResponse
        Lazily consumed report or CSV content.
    """
    report = Storage.disk("local").file(REPORT_PATH)
    await report.size()
    return response.stream(report.readStream(), media_type="text/csv")


async def report_download() -> StreamingResponse:
    """Stream the stored report as an attachment.

    Returns
    -------
    StreamingResponse
        Lazily consumed report or CSV content.
    """
    report = Storage.disk("local").file(REPORT_PATH)
    await report.size()
    return response.stream(
        report.readStream(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="users.csv"'},
    )


Route.get("/responses/report", report_file)
Route.get("/responses/report/download", report_download)
```

```bash
curl -i http://127.0.0.1:8000/responses/report
curl http://127.0.0.1:8000/responses/report/download --output users.csv
```

The handlers check metadata before starting the response and transmit chunks through `readStream()`, without reading the entire file into memory. The second route adds attachment disposition for downloading it.

This example uses `StreamingResponse`; the automatic range handling described below belongs to `FileResponse`. Storage paths are logical and must not be passed as physical paths to `response.file()`.

### FileResponse API for physical paths

`FileResponse` checks that the path exists and is a regular file, records its size and sets Content-Length. When `media_type` is omitted, it infers the MIME type from the path and uses `application/octet-stream` if inference fails.

| Option or method | Behavior |
| --- | --- |
| `path` | Required `str` or `Path`. |
| `media_type=None` | An explicit or inferred MIME type; text/* includes a UTF-8 charset. |
| `filename=None` | When provided in `file()`, sets `attachment` disposition with that name. |
| `chunk_size=65536` | Chunk size for `file()`; a positive integer. |
| `getPath()` | Returns the file's `Path`. |
| `getFileSize()` | Returns the recorded size in bytes. |

`file()` without filename does not add Content-Disposition. `download()` always uses attachment and takes the name from the path when filename is omitted. To control a download's status or chunk size, use `file(path, filename=..., status_code=..., chunk_size=...)`.

Resolve the path from application-controlled data or an authorized identifier. The file is opened during delivery and may become unavailable after the response is constructed.

With the initial local disk path, the previous report can also be delivered through `FileResponse`. This action receives the application through injection and resolves the physical path from its storage directory.

```python
from orionis import IApplication
from orionis.http import FileResponse, response
from orionis.support.facades import Route


async def physical_report(app: IApplication) -> FileResponse:
    """Return the local report as a file download.

    Parameters
    ----------
    app : IApplication
        Application supplying the storage directory.

    Returns
    -------
    FileResponse
        Report with attachment headers and file transport support.
    """
    return response.download(
        app.path("storage") / "app/private/reports/users.csv",
        filename="users.csv",
        media_type="text/csv",
    )


Route.get("/responses/physical-report", physical_report)
```

Use a physical file created by the test so its size is known.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    path = Path(folder) / "info.txt"
    path.write_bytes(b"Ready")
    result = response.file(path)
    assert Path(result.getPath()) == path
    assert result.getFileSize() == 5
```

### Ranges and ASGI/RSGI delivery

Adapters handle a single valid range, such as `bytes=0-1`, `bytes=4-` or `bytes=-3`. They return status `206` and adjust Content-Length, Content-Range and Accept-Ranges. An invalid, unsatisfiable or multiple range is ignored, and the complete file is delivered with its original status; it does not automatically produce `416`.

This flow does not generate ETag or Last-Modified, nor does it automatically evaluate If-None-Match, If-Modified-Since or If-Range to produce `304`. If your application needs that cache policy, implement it explicitly.

ASGI reads files through an executor. Full delivery uses FileResponse's chunk_size; ranges use 64 KiB chunks. RSGI delegates to the server through `response_file` or `response_file_range`.

## Byte streaming

`StreamingResponse` and `response.stream(content, ...)` accept a synchronous or asynchronous iterable of chunks. Delivery requests and sends each chunk without constructing a complete body.

```python
from collections.abc import AsyncIterator
from orionis.http import StreamingResponse, response
from orionis.support.facades import Route


async def csv_rows() -> AsyncIterator[bytes]:
    """Yield the product CSV rows.

    Yields
    ------
    bytes
        Yield the product CSV rows.
    """
    yield b"id,name\n"
    yield b"7,Notebook\n"


async def export_products() -> StreamingResponse:
    """Stream the product CSV as a download.

    Returns
    -------
    StreamingResponse
        Lazily consumed report or CSV content.
    """
    return response.stream(
        csv_rows(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="products.csv"'},
    )


Route.get("/responses/export", export_products)
```

```bash
curl -N http://127.0.0.1:8000/responses/export
```

A synchronous source can also produce chunks, for example `response.stream([b"one\n", b"two\n"], media_type="text/plain")`. It is iterated on the event loop: blocking I/O is not automatically moved to a thread.

Produce `bytes`; the synchronous-source wrapper also accepts `bytearray` and `memoryview`. To send text from a generator, encode each fragment. Keep the appropriate Content-Type and do not invent a length for a stream of unknown size.

Adapters attempt to close the iterator when it finishes, fails or is cancelled. Use `try/finally` when the producer owns resources. By the time iteration begins, headers and status have already been sent: a later exception cannot replace the response with another HTTP JSON body.

## Server-sent events: SSE

`EventStreamResponse` and `response.eventStream(...)` accept strings or `ServerSentEvent`. A string represents `data` content, rather than an already constructed SSE frame.

```python
from collections.abc import AsyncIterator
import json

from orionis.http import EventStreamResponse, ServerSentEvent, response
from orionis.support.facades import Route


async def progress_events() -> AsyncIterator[ServerSentEvent]:
    """Yield the demonstration progress events.

    Yields
    ------
    ServerSentEvent
        Yield the demonstration progress events.
    """
    yield ServerSentEvent(comment="Starting")
    for step in range(3):
        yield ServerSentEvent(
            event="progress",
            id=str(step),
            retry=1500,
            data=json.dumps({"step": step}),
        )


async def progress_response() -> EventStreamResponse:
    """Return the finite progress event stream.

    Returns
    -------
    EventStreamResponse
        Finite sequence of progress events.
    """
    return response.eventStream(progress_events())


Route.get("/responses/progress", progress_response)
```

```bash
curl -N http://127.0.0.1:8000/responses/progress
```

`ServerSentEvent` accepts `data=None`, `event=None`, `id=None`, `retry=None` and `comment=None`, all by name. Text fields require strings; serialize JSON objects before passing them as data. `retry` is a nonnegative integer in milliseconds, excluding booleans. Event and id must be single-line; id also rejects NUL. `encode()` returns the UTF-8 frame terminated by an empty line.

Data and comment can span multiple lines: line endings are normalized, and a separate data or comment field is emitted for each line.

The response sets `text/event-stream; charset=utf-8` and, when absent, `Cache-Control: no-cache` and `X-Accel-Buffering: no`. It excludes Content-Length, even when added later. Events are encoded as the transport requests them.

SSE observes client disconnection, cancels delivery and awaits producer cleanup. In ASGI, it takes control of the receive channel during delivery: read any request data you need in the handler before returning the stream.

The example is finite. The id and retry fields do not themselves implement storage, replay or a heartbeat producer; comments can be used to emit those messages explicitly. See [streaming and SSE](/en/realtime/streaming-and-sse) for clients and cancellation.

## Work after sending the response

The `background` argument associates short work with a response. An asynchronous function is awaited directly; a synchronous function runs through an executor.

```python
from orionis.background import BackgroundTask, BackgroundTasks
from orionis.http import JSONResponse, response
from orionis.support.facades import Route


def record_delivery(label: str) -> None:
    """Print the completed delivery label.

    Parameters
    ----------
    label : str
        Delivery marker written by the background callback.

    Returns
    -------
    None
        Complete the operation without a return value.
    """
    print(f"Response delivered: {label}")


async def single_background() -> JSONResponse:
    """Return a response with one delivery callback.

    Returns
    -------
    JSONResponse
        JSON payload with the endpoint status and headers.
    """
    task = BackgroundTask(record_delivery, "single")
    return response.json({"ready": True}, background=task)


async def multiple_background() -> JSONResponse:
    """Return a response with ordered delivery callbacks.

    Returns
    -------
    JSONResponse
        JSON payload with the endpoint status and headers.
    """
    tasks = BackgroundTasks()
    tasks.addTask(record_delivery, "first")
    tasks.addTask(record_delivery, "second")
    return response.json({"ready": True}, background=tasks)


Route.get("/responses/background", single_background)
Route.get("/responses/background/multiple", multiple_background)
```

The adapter awaits the work after successful delivery and stream closure. `BackgroundTasks` executes its tasks in order and stops if one fails. Errors occurring after delivery do not change the status the client has already received.

The work remains inside the request cycle and delays its completion. It is not a persistent queue or a detached task: an SSE disconnection, delivery failure or process crash can prevent it from running. For persistent execution, see [queues and jobs](/en/queues).

The adapter calls `await result.runBackground()`; do not call it again inside the controller if you want to preserve that execution timing.

Simulate delivery in an isolated test. In a controller, return the response and leave execution to the adapter.

```python
from orionis.background import BackgroundTask

async def check_delivery():
    events = []
    task = BackgroundTask(events.append, "sent")
    result = response.text("Ready").withBackground(task)
    assert events == []
    await result.runBackground()
    assert events == ["sent"]
```

## Reuse content with ResponseTemplate

`ResponseTemplate` stores text or bytes encoded once and a snapshot of headers. It does not render HTML templates or validate schemas.

Its constructor accepts `content=b""`, `status_code=200`, `headers=None` and `media_type=None`. Create one response per request with `make()`:

```python
from orionis.http import ResponseTemplate

ready = ResponseTemplate(
    "Ready",
    headers={"Content-Type": "text/plain; charset=utf-8", "X-Service": "catalog"},
    media_type="text/plain",
)
first = ready.make()
second = ready.make()
first.setHeader("X-Request-ID", "one")
assert first.getBody() == second.getBody() == b"Ready"
assert not second.hasHeader("X-Request-ID")
```

The template is immutable and exposes `body`, `status_code` and `media_type`. Each `make()` creates independent headers without flash, stream or background, sharing the immutable body. Do not reuse a mutable Response instance between requests.

## Inspect a response

Read methods let you check the result before delivery, for example from middleware or tests:

| Method | Result |
| --- | --- |
| `getBody()` | `bytes` for a materialized body; `None` for a stream. |
| `getStream()` | An asynchronous chunk source or `None`. |
| `hasStream()` | Indicates whether a streaming source exists. |
| `getStatusCode()`, `getMediaType()` | Status and content type metadata. |
| `getFlashData()` | Pending flash data or `None`. |
| `render(content)` | Encodes content and returns bytes; calling it does not replace the stored body. |
| `runBackground()` | An asynchronous method that executes the associated task when awaited by the adapter. |

Header and cookie operations are inherited by concrete classes. In FileResponse, `getBody()` does not read the file; use its metadata or the streaming mechanism. Avoid consuming the stream for inspection and then trying to deliver it again.

Check each capability on the appropriate response type before testing the transport.

```python
plain = response.text("Ready")
assert plain.render("New") == b"New"
stream = response.stream([b"one", b"two"], media_type="text/plain")
assert stream.hasStream()
assert stream.getStream() is not None
assert stream.getMediaType() == "text/plain"
redirect = response.redirect("/edit").withInput({"name": "Ada"})
assert redirect.getFlashData()
```

## From the controller to HTTP delivery

The flow is the same for functions and controllers:

1. The route executes the action and the kernel normalizes the return.
2. The response returns through middleware's subsequent logic, in reverse order.
3. In WEB, the session applies flash, persists its data and prepares its cookie. Endpoint policies and CORS also prepare the response before delivery.
4. The ASGI or RSGI adapter encodes the headers and delivers the body, file or stream.
5. After successful delivery and cleanup, it awaits the background work.
6. Finally, the kernel closes Request, leaves the container scope and releases the capacity for that request.

[Middleware options](/en/http/middleware) allow you to modify the response before sending it. Once delivery has started, the producer cannot replace its headers or status.

### HEAD and transport metadata

ASGI and RSGI decide whether to send a body **after** applying status changes such as `withStatusCode()`. For `1xx`, `204`, `205` and `304`, the adapters skip ranges and close streams without consuming them. They omit `Content-Length` for `1xx` and `204`, set it to `0` for `205` and retain a single valid value for `304` if supplied. For `304` use the length of the matching `200` representation.

HEAD uses the GET route and executes its handler, but adapters send an empty body. When Content-Length is absent, they calculate it for materialized bodies or files; they do not invent a length for a stream.

HEAD is handled before Range is applied: it preserves metadata for the complete file. For SSE, it does not start the producer and closes its source; background work can run after successfully sending that HEAD response.

The base class does not itself add Content-Length to every response. The transport server also participates in framing. Construct the representation and headers in the handler, and leave delivery to the adapters.
