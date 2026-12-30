---
title: "Parameters and request bodies"
description: "Declare path parameters, repeated filters, headers, cookies, JSON, forms and files. Try the QUERY method and diagnose differences between OpenAPI and actual requests."
editUrl: true
lastUpdated: false
---

To decide what to declare, identify **where each value comes from**. Orionis knows the URL segments and the [models injected by the container](/en/openapi/schemas). If you read a header, a filter or a body through `Request`, describe that read in `.document()`.

| Source | How the action gets the value | What to declare |
| --- | --- | --- |
| Path segment | Argument matching the segment name | Orionis infers the converter. Use `ParameterSpec` to add a description. |
| Query, header or cookie | `request.queryParams`, `request.headers`, `request.cookies` | One `ParameterSpec` per field. |
| Validated input object | `Schema` parameter without a default | Orionis infers a JSON body. Use `BodySpec` to declare other media types or examples. |
| Manually read JSON | `await request.json()` | `BodySpec` matching the actual shape, including a list or a scalar. |
| Form fields or files | `await request.formUrlEncoded()` or `await request.form()` | `BodySpec` with the appropriate form media type. |

Each block stands alone. Add it at module level in `routes/api.py` in your [application with Swagger UI enabled](/en/openapi). The examples assume unprefixed routes, the default API profile and reviewed anonymous access for these operations. Keep your project's [security requirements](/en/openapi/security). Restart the workers after editing routes. The commands use `curl` in a Bash-compatible shell with the local server at `127.0.0.1:8000`.

## Combine path, query, header and cookie

This example returns the filters it received. Use it to verify the names, types and order of the data reaching the server before connecting a real search engine.

```python
from typing import TypedDict
from orionis.http import Request
from orionis.http.openapi import ParameterSpec
from orionis.support.facades import Route


class FilterPreview(TypedDict):
    folder: int
    tags: list[str]
    view: str
    locale: str


async def preview_filters(folder_id: int, request: Request) -> FilterPreview:
    return {
        "folder": folder_id,
        "tags": list(request.queryParams.getAll("tag")),
        "view": request.headers.get("X-View", "list"),
        "locale": request.cookies.get("locale", "en"),
    }


Route.get("/folders/{folder_id:int}/filters", preview_filters).document(
    visibility="public",
    security=(),
    parameters=(
        ParameterSpec("path", "folder_id", int, required=True, description="Folder ID"),
        ParameterSpec("query", "tag", list[str], required=False),
        ParameterSpec("header", "X-View", str, required=False),
        ParameterSpec("cookie", "locale", str, required=False),
    ),
)
```

```bash
curl 'http://127.0.0.1:8000/folders/7/filters?tag=law&tag=tax' \
  -H 'X-View: grid' --cookie 'locale=es'
```

```json
{"folder": 7, "tags": ["law", "tax"], "view": "grid", "locale": "es"}
```

Open **GET /folders/{folder_id}/filters** in `/docs` and add two values for `tag`. In `/openapi.json` the query list uses `style: form` and `explode: true`. `getAll("tag")` preserves the order of repeated values. `?tag=law,tax` produces a single element `"law,tax"`. With no optional inputs you will get `{"folder":7,"tags":[],"view":"list","locale":"en"}`.

The browser controls which cookies it sends. To test `locale` in Swagger UI, a cookie that applies to the origin and path must exist. Use the command above to test independently of browser policies.

### What the converter preserves

The `{folder_id:int}` segment appears as `{folder_id}` in the OpenAPI path. Its parameter retains the router's constraints. A value that fails to match can result in `404` before reaching the action. Try `/folders/-1/filters` in an application with no other matching route.

| URL pattern | Argument type | Contract constraint |
| --- | --- | --- |
| `{name}` or `{name:str}` | `str` | Nonempty string without `/`. |
| `{slug:slug}` | `str` | Lowercase ASCII letters, digits and hyphens, pattern `^[a-z0-9-]+$`. |
| `{folder_id:int}` | `int` | Integer, minimum `0`. |
| `{document_id:uuid}` | `uuid.UUID` | String with `format: uuid`. |

The action must accept the arguments by name. If you document a segment explicitly, use its exact name, the converter's Python type and `required=True`. The declaration cannot add a new segment. See [routes and groups](/en/http/routing) for prefixes and compound paths.

### Rules for `ParameterSpec`

- The first three arguments are the location (`path`, `query`, `header` or `cookie`), the name sent by the client and the Python type. Supply `required` by keyword for every location. `description` is optional.
- A required parameter in the documentation guides the client. The action or middleware must reject missing or invalid values. An argument such as `page: int = 1` by itself does not read `?page=2`.
- Avoid duplicate location and name pairs. Header names such as `X-View` and `x-view` count as the same name. Use `security` for `Authorization`, request body content for `Content-Type` and the [response representations](/en/openapi/responses) for `Accept`.

## Send one object as JSON or a form

In `routes/api.py`, this example accepts a title in two formats. The container injects the same `TitleInput` class in both cases. The action removes leading and trailing whitespace.

```python
from orionis.http.openapi import BodySpec, MediaSpec, ResponseSpec
from orionis.schemas import Schema
from orionis.support.facades import Route


class TitleInput(Schema):
    title: str


async def normalize_title(data: TitleInput) -> dict[str, str]:
    return {"title": data.title.strip()}


Route.post("/documents/normalize-title", normalize_title).document(
    visibility="public",
    security=(),
    responses={415: ResponseSpec("Unsupported media type")},
    body=BodySpec(
        content={
            "application/json": MediaSpec(TitleInput, examples={
                "draft": {"title": "  Atlas  "},
            }),
            "application/x-www-form-urlencoded": MediaSpec(TitleInput),
        },
    ),
)
```

```bash
curl http://127.0.0.1:8000/documents/normalize-title \
  -H 'Content-Type: application/json' -d '{"title":"  Atlas  "}'
curl http://127.0.0.1:8000/documents/normalize-title \
  --data-urlencode 'title=  Atlas  '
```

Both responses contain `{"title":"Atlas"}`. In Swagger UI select the media type before editing the body. The `draft` example applies only to JSON. To test rejection, send `{}` as JSON or repeat `title` in the form. Both produce `422`. With two values, `request.data()` provides a list and the model requires a string.

### How `BodySpec` works

1. Use `content=` with at least one media type and one `MediaSpec` per representation. Write `application/json` without parameters such as `charset`. Media type names are normalized to lowercase and must be unique.
2. `required` defaults to `True`. Use `required=False` only when the action accepts a missing body. An injected model requires a body. Use `description` to explain how to supply it.
3. The first argument to `MediaSpec` is the Python type. With a single injected model, you can omit this argument and let Orionis fill it in. A conflicting type prevents contract generation.
4. `examples=` maps names to JSON values. For a manual read, supply a schema if you publish examples. Use string keys and finite numbers. The validator checks the shape of examples and the application remains responsible for business rules.

The injected model reader uses `request.data()`. It accepts `application/json`, `application/msgpack`, `application/x-www-form-urlencoded` and `multipart/form-data`. JSON and MessagePack must decode to a top-level object. The document advertises the representations you describe. If you need to limit accepted formats, enforce that policy on the server.

Forms transmit text fields as strings. Check [explicit coercion](/en/validation/controllers-and-http) for numbers and booleans. If your action calls `await request.formUrlEncoded()` directly, you get the last value for each name. To preserve repeated values, choose the appropriate reader before documenting a list.

Choose one reader per action. Declare an object body for the first action and a URL-encoded form for the second.

```python
from orionis.http import Request

async def preview(request: Request):
    fields = await request.data()
    return {"title": fields.get("title")}

async def search(request: Request):
    fields = await request.formUrlEncoded()
    return {"term": fields.get("term", "")}
```

## A JSON array and the QUERY method

`QUERY` is a separate HTTP method. A `GET` request with `?tag=law` is still a `GET`. This example in `routes/api.py` counts entries in a JSON array sent with `QUERY`. Because the root is an array, the action reads it with `request.json()` and explicitly checks its structure.

```python
from typing import TypedDict
from orionis.http import JSONResponse, Request, response
from orionis.http.openapi import BodySpec, MediaSpec, ResponseSpec
from orionis.support.facades import Route


class TagCount(TypedDict):
    count: int


class TagProblem(TypedDict):
    message: str


async def count_tags(request: Request) -> JSONResponse:
    try:
        tags = await request.json()
    except ValueError:
        return response.json({"message": "Invalid JSON"}, status_code=400)
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        return response.json({"message": "Expected a list of strings"}, status_code=422)
    return response.json({"count": len(tags)})


problem = {"application/json": MediaSpec(TagProblem)}
Route.query("/documents/tag-count", count_tags).document(
    visibility="public",
    security=(),
    body=BodySpec(content={
        "application/json": MediaSpec(list[str], examples={"two": ["law", "tax"]}),
    }),
    responses={
        200: ResponseSpec("Tag count", content={"application/json": MediaSpec(TagCount)}),
        400: ResponseSpec("Invalid JSON", content=problem),
        415: ResponseSpec("Unsupported media type"),
        422: ResponseSpec("Unexpected shape", content=problem),
    },
)
```

```bash
curl -i -X QUERY http://127.0.0.1:8000/documents/tag-count \
  -H 'Content-Type: application/json' -d '["law","tax"]'
```

| Test | Expected result |
| --- | --- |
| `["law","tax"]` | `200` with `{"count":2}`. |
| `["law",8]` or an object instead of an array | `422` with the message defined in the action. |
| `[` as incomplete JSON | `400` because the action catches the decoding error. |
| `[]` with `Content-Type: text/plain` | `415` under the default profile. |
| Change `QUERY` to `GET` with no other route for that method | `405`. |

`BodySpec` describes the array. The code reading the request validates it and selects the HTTP status. Other readers, including injected models, can produce different statuses and messages. If your API also accepts and advertises a type such as `application/vnd.example+json`, `request.json()` can read it. Add its own `MediaSpec` to `content` and test that media type.

### Client compatibility

OpenAPI `3.2.1` represents the operation under `query`. In `3.1.0` Orionis preserves it under the `x-query` extension, which Swagger UI cannot execute in that format. Use a compatible client and check that your proxy allows the method.

For `GET` or `DELETE` with a body, declare `body=BodySpec(...)` explicitly in `.document()` and confirm that the action actually reads it. Model inference alone leaves an ambiguity that blocks the public contract. Some clients reject or discard these bodies. Test the entire trip to the server and consider `POST` or `QUERY` when the body is essential to the operation.

## Inspect one file and repeated labels

Add this block to `routes/api.py`. The action requires one file under `attachment` and accepts repeated `label` text fields. The goal is to check what the application received without storing the file.

```python
from typing import NotRequired, TypedDict
from orionis.http import JSONResponse, Request, response
from orionis.http.openapi import BodySpec, MediaSpec, ResponseSpec
from orionis.http.payload.uploaded_file import UploadedFile
from orionis.support.facades import Route


class AttachmentInput(TypedDict):
    attachment: UploadedFile
    label: NotRequired[list[str]]


class AttachmentDetails(TypedDict):
    size: int
    labels: list[str]


class AttachmentProblem(TypedDict):
    message: str


async def inspect_attachment(request: Request) -> JSONResponse:
    with await request.form() as form:
        uploads = form.files.get("attachment", [])
        if len(uploads) != 1:
            return response.json({"message": "Send exactly one file"}, status_code=422)
        return response.json({
            "size": uploads[0].size,
            "labels": form.fields.get("label", []),
        })


Route.post("/documents/inspect", inspect_attachment).document(
    visibility="public",
    security=(),
    body=BodySpec(content={"multipart/form-data": MediaSpec(AttachmentInput)}),
    responses={
        200: ResponseSpec("File details", content={
            "application/json": MediaSpec(AttachmentDetails),
        }),
        415: ResponseSpec("Expected multipart/form-data"),
        422: ResponseSpec("Wrong file count", content={
            "application/json": MediaSpec(AttachmentProblem),
        }),
    },
)
```

Create a three-byte test file and send two labels.

```bash
sample=$(mktemp)
printf ABC > "$sample"
curl http://127.0.0.1:8000/documents/inspect \
  -F "attachment=@$sample" -F 'label=law' -F 'label=tax'
rm -- "$sample"
```

Expect `{"size":3,"labels":["law","tax"]}`. In **Try it out**, select `multipart/form-data` and choose a local test file. Let the client generate the `boundary` delimiter. The `Content-Type: multipart/form-data` header alone lacks the delimiter needed to separate the parts.

- `TypedDict` describes the shape of the parts. `NotRequired` makes `label` optional. The `len(uploads) != 1` check produces `422` when you send only labels or two files under the same field name.
- `UploadedFile` belongs in a `multipart/form-data` body. The contract represents it with `contentMediaType: application/octet-stream`. To return information about a file, expose the necessary fields in a separate model.
- `form.files` and `form.fields` group values by name into lists. The `with` block closes resources on exit. If a queued job will need the bytes later, first save an authorized copy in durable storage.
- Check the application's size, part count and memory limits. To retain a file, check its content and use a server-controlled storage name. The name and type supplied by the client cannot establish whether the bytes are safe.

## When the UI and server disagree

Check `/openapi.json` first and then inspect the actual request. Review `parameters`, `requestBody.content` and the `required` key for the body or the object. If an input is missing, identify which reader consumes it. If the document returns `503`, look for duplicate parameters, a conflicting path type, an upload declared as JSON or an example that violates its schema. See [HTTP requests](/en/http/requests) and [documentation tests](/en/openapi/testing).
