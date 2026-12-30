---
title: "Responses and media types"
description: "Describe HTTP status codes, JSON bodies, headers, negotiation, validation errors, redirects, downloads and streams with ResponseSpec and MediaSpec."
editUrl: true
lastUpdated: false
---

Start with what the client receives. For each branch of the action, identify the exact status code, headers and body. The contract can infer a direct JSON response from the return type. When the action builds an HTTP response, Orionis needs you to specify which variants it can return.

Add the blocks on this page at module level in `routes/api.py` in an application with [Swagger UI enabled](/en/openapi). They use fictional data available for anonymous reading. Preserve your project's access controls and adjust [`security`](/en/openapi/security) when adapting the examples.

## Decide when to declare a response

| Action result | What to publish |
| --- | --- |
| `dict`, `dict[str, T]` or a structure described by a `TypedDict` that the action returns as a dictionary | With a compatible annotation Orionis infers `200` and `application/json`. A bare `dict` gives clients little information. |
| `Schema` returned directly or through `response.schema()` | Orionis infers the JSON model for each declared success. The default is `200`. The kernel validates the returned instance. |
| Other `msgspec.Struct` | Orionis infers JSON `200` and serializes the result without schema revalidation. |
| `response.json(...)`, `response.text(...)` or another `Response` object | Declare the status codes and representations in `responses`. The return class cannot tell Orionis which arguments the factory received. |
| A list, string, bytes or `None` returned directly | Wrap the result in a supported response such as `response.json(items)` or `response.text(text)` and describe what it sends. |

The [catalog card](/en/openapi/operations) illustrates `TypedDict` inference. You can supply a description for the inferred `200` by adding `responses={200: ResponseSpec("Document card")}` to its `.document()` call. Preserve the actual type if you add a schema. The generic annotation `-> dict` allows a more precise description using a `TypedDict` or `dict[str, T]`.

<a id="schema-status"></a>

## Return a validated model with status 201

Suppose `POST /editions` returns the edition it created. This example simulates the write with a fixed result. Add the following code to `routes/api.py`. [`response.schema()`](/en/http/responses#validated-response) sets the actual status and headers while preserving validation. `.document()` describes them for clients.

```python
from orionis.http import response
from orionis.http.base import BaseController
from orionis.http.openapi import ResponseSpec
from orionis.schemas import Schema
from orionis.support.facades import Route


class EditionOutput(Schema):
    number: int
    title: str


class EditionController(BaseController):
    async def create(self) -> EditionOutput:
        edition = EditionOutput(number=7, title="Field notes")
        return response.schema(
            edition,
            status_code=201,
            headers={"Location": f"/editions/{edition.number}"},
        )


Route.post("/editions", [EditionController, "create"]).document(
    visibility="public",
    security=(),
    responses={201: ResponseSpec("Edition created", headers={"Location": str})},
)
```

Open `/docs` and execute `POST /editions`. Check for `201`, `Location: /editions/7` and `{"number":7,"title":"Field notes"}`. The next example implements the GET at that location.

In `/openapi.json`, inspect `paths → /editions → post → responses → 201`. The generator reads `-> EditionOutput` to infer the `application/json` body when `content` is omitted. It never calls the controller. If the handler can return both `200` and `201`, declare both. Returning a plain dictionary always produces `200`. For a manually constructed `response.json(...)` declare the status and content explicitly.

## Describe a success and an error

Edition `7` exists in this sample data. Any other number returns a JSON error produced by the action.

```python
from typing import TypedDict

from orionis.http import JSONResponse, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


class Edition(TypedDict):
    number: int
    title: str


class EditionError(TypedDict):
    detail: str


async def edition(number: int) -> JSONResponse:
    if number != 7:
        return response.json({"detail": "Edition not found"}, status_code=404)
    return response.json(
        {"number": 7, "title": "Field notes"},
        headers={"X-Revision": "3"},
    )


Route.get("/editions/{number:int}", edition).document(
    visibility="public",
    security=(),
    responses={
        200: ResponseSpec(
            "Published edition",
            headers={"X-Revision": int},
            content={
                "application/json": MediaSpec(
                    Edition, examples={"published": {"number": 7, "title": "Field notes"}}
                ),
            },
        ),
        404: ResponseSpec(
            "Unknown edition",
            content={"application/json": MediaSpec(EditionError)},
        ),
    },
)
```

Under **Try it out**, test `7` and then `8`. Compare **Server response** with the documented responses.

| Request | Expected result |
| --- | --- |
| `GET /editions/7` | `200`, header `X-Revision: 3` and body `{"number":7,"title":"Field notes"}`. |
| `GET /editions/8` | `404` and `{"detail":"Edition not found"}`. The action omits `X-Revision` in this case. |

`Edition` and `EditionError` describe the objects the action already builds. If you change a key in `response.json(...)` without updating the model, this code will still send the new key. Verify both branches with [HTTP tests](/en/openapi/testing).

### Rules for `ResponseSpec`

- `responses` maps integer status codes from `100` through `599` to `ResponseSpec` instances. Use `200` in Python. The JSON key will appear as `"200"`. The Python keys `"200"` and `"2XX"` are invalid.
- The special key `"default"` describes unlisted status codes. For example, `"default": ResponseSpec("Other application error")` leaves the representation open. A public operation with a manually built success still needs a specific success response.
- The first argument is a nonempty description. Pass `content` and `headers` by name. Specify each header's value type in `headers`. The action sends `"3"` over HTTP and the contract tells clients they can interpret it as an integer.
- Use valid header names that are unique even when compared case-insensitively. Declare the media type in `content`. A `Content-Type` entry in `headers` creates a conflict during generation.

### Examples clients can reproduce

In `MediaSpec(Edition, examples=...)`, the key `published` names the example. The value is the JSON object itself. Orionis adds the `value` wrapper in the document. Use the encoded field names and check the shape of [output models](/en/openapi/schemas).

Examples require a schema and must conform to it. Use finite JSON values and text keys. Model instances, unencoded dates, circular references and numbers such as `NaN` cannot serve as examples. Keep credentials and personal data out. An incompatible or sensitive example can block publication of the entire contract.

## Distinguish an empty body, JSON null and content without a schema

| Declaration in `ResponseSpec` | Meaning |
| --- | --- |
| `content={}` | The response has no body. |
| `content={"application/json": MediaSpec(type(None))}` | The body is the JSON value `null`. |
| `content={"application/json": MediaSpec(list[Edition])}` | The body is a JSON array. An empty array `[]` is still a body. |
| `content={"text/csv": MediaSpec()}` | The media type is known and the internal format has no schema. |
| Omit `content` or set `content=None` | The representation remains unspecified. This works for negotiated errors or to supplement an inferred response. A manual success in the public contract requires more detail. |

Explicitly use `content={}` for `1xx`, `204`, `205` and `304`. A `304` alone cannot describe a normal resource retrieval. Also include the status that sends the content when appropriate.

```python
from orionis.http import Response, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


async def pending_changes() -> Response:
    return response.noContent()


async def last_revision() -> Response:
    return response.json(None)


Route.get("/pending-changes", pending_changes).document(
    visibility="public",
    security=(),
    responses={204: ResponseSpec("No pending changes", content={})},
)
Route.get("/last-revision", last_revision).document(
    visibility="public",
    security=(),
    responses={
        200: ResponseSpec(
            "No revision yet",
            content={"application/json": MediaSpec(type(None))},
        ),
    },
)
```

`GET /pending-changes` returns `204` and zero bytes. `GET /last-revision` returns `200` with `Content-Type: application/json` and the four bytes of `null`. In `/openapi.json` the `204` response has no `content`. The `200` response contains a schema of type `null`. A client that tries to parse both responses as JSON will fail on the first one.

## Offer multiple representations for one status

When clients can choose between JSON and plain text, put both representations under the same `200`. The action chooses which one to send. In this example only an `Accept` value equal to `text/plain` after trimming surrounding whitespace and lowercasing selects text. All other values receive JSON.

```python
from orionis.http import Request, Response, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


async def cover(request: Request) -> Response:
    headers = {"Vary": "Accept"}
    if request.headers.get("accept", "").strip().lower() == "text/plain":
        return response.text("Field notes", headers=headers)
    return response.json({"title": "Field notes"}, headers=headers)


Route.get("/cover", cover).document(
    visibility="public",
    security=(),
    responses={
        200: ResponseSpec(
            "Cover title",
            headers={"Vary": str},
            content={
                "application/json": MediaSpec(dict[str, str]),
                "text/plain": MediaSpec(str),
            },
        ),
    },
)
```

```bash
curl -i -H "Accept: text/plain" http://127.0.0.1:8000/cover
curl -i -H "Accept: application/json" http://127.0.0.1:8000/cover
```

The first body is `Field notes` and the second is `{"title":"Field notes"}`. Both include `Vary: Accept`. Use your application origin and use `curl.exe` if PowerShell maps `curl` to another command.

This example uses a simple rule. If your application weighs `q` preferences, handles wildcards or returns `406` when nothing matches, test those branches and document their results. `Accept` is a reserved header in parameter declarations. Use names such as `text/plain` without `charset` or other parameters in `content`. Keys are normalized to lowercase.

## Document a redirect

Add this block alongside the earlier editions route. By default `response.redirect()` uses `302`, includes `Location` and sends plain text.

```python
from orionis.http import RedirectResponse, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


async def current_edition() -> RedirectResponse:
    return response.redirect("/editions/7")


Route.get("/current-edition", current_edition).document(
    visibility="public",
    security=(),
    responses={
        302: ResponseSpec(
            "Go to the published edition",
            headers={"Location": str},
            content={"text/plain": MediaSpec(str)},
        ),
    },
)
```

Run `curl -i http://127.0.0.1:8000/current-edition` without `-L`. Check for `Location: /editions/7` and the text `Redirecting to /editions/7`. A browser can follow the redirect and show you the final `200`. If you build a different redirect that actually sends zero bytes, declare it with `content={}`.

## Stream a file in chunks

The endpoint below emits a small CSV in two chunks. The client receives a download and can read it without knowing how the bytes are produced.

```python
from orionis.http import StreamingResponse, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


async def document_index() -> StreamingResponse:
    return response.stream(
        [b"number,title\r\n", b"7,Field notes\r\n"],
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="index.csv"'},
    )


Route.get("/index.csv", document_index).document(
    visibility="public",
    security=(),
    responses={
        200: ResponseSpec(
            "CSV with a header row",
            headers={"Content-Disposition": str},
            content={"text/csv": MediaSpec()},
        ),
    },
)
```

Check `GET /index.csv`. Expect `200`, the `text/csv` media type, a download header and two lines, `number,title` and `7,Field notes`. `MediaSpec()` preserves the media type without inventing a JSON structure. Document the columns, encoding and format in the description when consumers need them.

| If your code uses | What to include in the contract |
| --- | --- |
| `response.file(...)` or `response.download(...)` | The actual media type, for example `"application/pdf": MediaSpec()`, and `Content-Disposition` if sent. Test missing files and denied access according to your policy. |
| `response.eventStream(...)` | `"text/event-stream": MediaSpec()`. Describe events and reconnection if implemented. Verify incremental delivery with a streaming client such as `curl -N`. |
| `response.stream(...)` | The media type of the emitted bytes. Use `application/octet-stream` only where it matches your response. |

Contract generation never consumes the stream or reads the file. Test the download and client disconnection. Close any resources the generator owns. See [responses, cookies and downloads](/en/http/responses).

For an existing physical report, choose inline delivery or a download. Use a separate event stream for progress and declare its text/event-stream content type.

```python
from pathlib import Path
from orionis.http import response

def report(path: Path, *, download: bool):
    if download:
        return response.download(path, filename="report.pdf")
    return response.file(path, media_type="application/pdf")

def progress():
    return response.eventStream(["started", "ready"])
```

## Include validation and error policies

- **API with an injected `Schema` and native policy.** Orionis adds `422` with a reference to `#/components/schemas/OrionisValidationError`. The body contains `message` and `errors` with lists of violations by field. Each violation includes `rule` and `message`. You can change the description with `422: ResponseSpec("Invalid document")`. Avoid replacing the schema or media type.
- **Manual `Request` reads.** Documenting a `BodySpec` alone does not add model validation. Include the status codes your code returns when it rejects data.
- **WEB with automatic layers and an injected model.** Document both the `302` redirect and the `422` error according to how the request is handled. Include the action's success separately. Test a browser request and one that asks for JSON.
- **Custom error policy.** For injected model validation, declare the applicable `4xx` error or `"default"`. Actions sharing a path can share the policy across methods, even if one is hidden. Review any authorization errors that policy produces too.

Before publishing, compare every documented status with a real request in a test environment. An unknown representation can remain unspecified in the internal inventory. The same uncertainty in the public contract can cause a `503` when downloading the document. Check success responses from actions returning `Response` objects, validation errors and examples first.
