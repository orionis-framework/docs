---
title: "Models and inference"
description: "Trace a document from HTTP validation to OpenAPI input and output schemas. Check required fields, aliases, references and multiple readers."
editUrl: true
lastUpdated: false
---

Open an operation in Swagger UI to see what to send and what to expect in return. In Orionis, an injected `Schema` parameter and the action's return type can describe both sides without having to list their properties by hand in OpenAPI.

Add the examples at module level in `routes/api.py` in an [application with documentation enabled](/en/openapi). Each example stands alone, uses the default API profile and assumes no group adds a prefix. These previews accept guests and store no data. `visibility="public"` lists them in the public contract and `security=()` describes anonymous access. Keep the [access controls](/en/openapi/security) your real operations require.

## From draft to preview

The URL identifies a folder. The client sends a draft and gets a preview that leaves out the reviewer's note. Add this block to `routes/api.py`.

```python
from orionis.schemas import Schema
from orionis.schemas.constraints import MinLength
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Description, Examples
from orionis.support.facades import Route


class DocumentOwner(Schema, rename="camel", forbid_unknown_fields=True):
    display_name: str


class DraftInput(Schema, rename="camel", forbid_unknown_fields=True):
    title: Field[str, MinLength(3), Description("Document title"), Examples(["Atlas"])]
    owner: DocumentOwner
    reviewer_note: str | None
    watermark: bool = True


class DraftPreview(Schema, rename="camel"):
    folder_id: int
    title: str
    author: str
    watermark: bool


async def preview_draft(folder_id: int, draft: DraftInput) -> DraftPreview:
    return DraftPreview(
        folder_id=folder_id,
        title=draft.title,
        author=draft.owner.display_name,
        watermark=draft.watermark,
    )


Route.post("/folders/{folder_id:int}/preview", preview_draft).document(
    summary="Preview a draft",
    visibility="public",
    security=(),
)
```

Restart the application workers after changing routes. In `/docs` open **POST /folders/{folder_id}/preview**, choose **Try it out**, enter `7` for `folder_id` and send this body with `Content-Type: application/json`.

```json
{
  "title": "Atlas",
  "owner": {"displayName": "Ana"},
  "reviewerNote": null
}
```

Expect a `200` response with this JSON.

```json
{"folderId": 7, "title": "Atlas", "author": "Ana", "watermark": true}
```

The `:int` converter supplies `folder_id` as an integer. To resolve `draft`, the container reads `await request.data()` and validates the object against `DraftInput` before calling the action. The `DraftPreview` constructor receives only the data you want to expose. Orionis also validates the output when you return a `Schema` directly. Constructing a model in Python by itself trusts the values you supply.

The return annotation guides contract generation. A direct `dict`, `TypedDict` or `msgspec.Struct` result is described as JSON with status `200`. The `Schema` output check applies to the instance returned directly. For a [custom status with `response.schema()`](/en/openapi/responses#schema-status), declare every success code in `responses`. Orionis derives the JSON model from the return annotation. If you construct a `JSONResponse` with a different status or format, [declare the response](/en/openapi/responses) and check what it serializes.

To perform the input step manually with the same schema, reuse the preview action and return its output with an explicit status.

```python
from orionis.http import Request, response
from orionis.schemas.validator import Schema as Validator

async def manual_preview(folder_id: int, request: Request):
    draft = await Validator.validate(await request.data(), DraftInput)
    result = await preview_draft(folder_id, draft)
    return response.schema(result, status_code=200)
```

## Required fields, nulls and aliases

OpenAPI describes three independent decisions. `requestBody.required` tells you whether to send a body. The object's `required` list identifies the keys it must contain. Each property's schema determines whether it accepts `null`.

| JSON field | Can it be omitted? | Accepts `null`? | What to check |
| --- | --- | --- | --- |
| `title` | No | No | `MinLength(3)` appears as `minLength: 3`. |
| `owner` | No | No | The object must contain the `displayName` key. |
| `reviewerNote` | No | Yes | `str \| None` allows `null` and requires the key. |
| `watermark` | Yes | No | Omitting it selects `True` on the server. Sending `false` preserves `false`. |

To allow both omission and a null value, change the note declaration to `reviewer_note: str | None = None`. The `required` list will no longer include `reviewerNote`. An empty string is still a string.

`rename="camel"` determines the names on the wire. Use `draft.owner.display_name` in Python and `owner.displayName` in JSON. Each class controls its own aliases and unknown field policy. Here both `DraftInput` and `DocumentOwner` specify `forbid_unknown_fields=True`, which appears as `additionalProperties: false`.

### Trigger validation errors

Repeat the original request with one change at a time. In each case the default API profile returns `422` before running the action.

| Change | Key in `errors` | Observed rule |
| --- | --- | --- |
| Omit `reviewerNote` | `reviewerNote` | `missing` |
| Send `{"display_name": "Ana"}` as `owner` | `owner.displayName` | `missing` |
| Send `"title": "x"` | `title` | `min_length` |
| Send `"watermark": null` | `watermark` | `type` |

The contract uses `#/components/schemas/OrionisValidationError` for the native input validation error. Malformed bodies can fail while being read, before model validation. If your application replaces the error policy, test and document the responses that it actually sends. See [validation in controllers](/en/validation/controllers-and-http).

## Follow a reference

Open `/openapi.json` and trace the example without assuming that the fields appear directly under `requestBody`.

1. Find the `/folders/{folder_id}/preview` key in `paths` and open `post`. Under `parameters` you will find `folder_id`, a required `integer` with a minimum of `0`.
2. Under `requestBody.content` choose the `application/json` key. The `$ref` in `schema` points to `#/components/schemas/DraftInput`. The `#` marks a reference within this document.
3. Open `components.schemas.DraftInput`. In `properties.owner` you will find another reference to `DocumentOwner`. In `properties.reviewerNote.anyOf` you will see the `string` and `null` alternatives.
4. Under `responses` open `200`, then `content`, `application/json` and `schema`. Follow the reference to `DraftPreview` and check that it includes `author` and `folderId`. Only the input includes the note.

Swagger UI lists these components under **Schemas**. If you generate a client, follow the references in the document. The generator shares reachable definitions and can disambiguate names. For recursive models, track the references you have already visited before descending further.

### What gets published

The description and examples declared in `Field` appear in the contract. The generator omits default values and model docstrings. If a consumer needs to know what happens when `watermark` is omitted, state the default in a public description. Use fictional examples that match the type and its constraints. Review nested models as well.

[Application rules](/en/validation/application-rules) may depend on a database lookup, permissions or several fields. The generator inspects types without executing the action. Explain the conditions a client needs to know and test a real rejection even when the JSON matches the structural schema.

## One model with two shapes

Add this independent example to the same file. It reuses `PrintPreview` to receive and return printing options.

```python
from orionis.schemas import Schema
from orionis.support.facades import Route


class PrintOptions(Schema, rename="camel"):
    include_notes: bool = False


class PrintPreview(Schema):
    options: PrintOptions


async def preview_print(payload: PrintPreview) -> PrintPreview:
    return payload


Route.post("/documents/print-preview", preview_print).document(
    visibility="public",
    security=(),
)
```

Send `{"options": {}}` to `POST /documents/print-preview`. The response contains `{"options": {"includeNotes": false}}`. A client may omit `includeNotes`, but the serializer includes it with its default value.

In this example the input references connect `PrintPreview` to `PrintOptions`. The output references connect `PrintPreviewOutput` to `PrintOptionsOutput`. Only the latter requires `includeNotes`. The difference in the child object means the parent needs a separate output reference. Both definitions are generated automatically.

If you add `omit_defaults=True` to the `PrintOptions` declaration, the serializer can omit this boolean when its value matches the default. A field that allows `msgspec.UnsetType` can also disappear when set to `msgspec.UNSET`. An absent property and a property serialized as `null` produce different JSON. Check the keys sent and received whenever you change serialization.

## Two readers of the same body

If you control the signature, it is usually clearer to inject a single model and pass its parts to the services that need them. If an existing action already accepts two distinct models, both read **the same object**. Declare a combined model for the contract.

```python
from orionis.http.openapi import BodySpec, MediaSpec
from orionis.schemas import Schema
from orionis.support.facades import Route


class DocumentKey(Schema):
    number: int


class RenderMode(Schema):
    layout: str


class RenderInput(Schema):
    number: int
    layout: str


async def preview_layout(key: DocumentKey, mode: RenderMode) -> dict[str, str]:
    return {"preview": f"{key.number}-{mode.layout}"}


Route.post("/documents/layout", preview_layout).document(
    body=BodySpec(content={"application/json": MediaSpec(RenderInput)}),
    visibility="public",
    security=(),
)
```

Send `{"number": 8, "layout": "wide"}` to `POST /documents/layout`. Expect `{"preview": "8-wide"}`. Remove `layout` and the second reader will reject the request with `422`. The keys sit at the same level because both validations start from the same body.

To check compatibility, Orionis requires one concrete struct type across every representation of the body. It must cover each reader's encoded names with matching types and include all required keys. Both readers here allow extra keys. If a reader forbids unknown fields, the shared model must also forbid them and match its fields. Tagged structs and array-shaped models fall outside this strategy.

If you replace `MediaSpec(RenderInput)` with `MediaSpec(DocumentKey)`, the description leaves out `layout`. That mismatch blocks publication of the public contract and `/openapi.json` can return `503`. Restore the combined model and check the document with the settings you plan to deploy. See [testing and troubleshooting](/en/openapi/testing).

## When to describe input manually

A parameter with a default value, a container dependency and a URL variable have other data sources. Only a model parameter the container must resolve as a `Schema` triggers body inference. A manual call to `request.json()` or `request.form()` needs its own declaration. Continue with [parameters and request bodies](/en/openapi/requests).

For manual readers, describe the matching JSON or multipart content type on each route.

```python
async def json_title(request):
    payload = await request.json()
    return payload["title"]

async def form_title(request):
    fields = await request.form()
    return fields.get("title")
```
