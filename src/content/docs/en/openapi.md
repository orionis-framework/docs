---
title: "OpenAPI and Swagger UI"
description: "Enable /docs in Orionis, publish your first operation, call it from Swagger UI and verify the 200 and 422 responses in the OpenAPI contract."
editUrl: true
lastUpdated: false
---

In Orionis you can open `/docs` and send a request to your application from a browser. In this walkthrough you will build a document preview that writes nothing to storage. By the end you can check what the endpoint accepts, what it returns and why it rejects an incomplete request.

| Open | What you get | When to use it |
| --- | --- | --- |
| `GET /docs` | **Swagger UI**, the interactive interface bundled with Orionis | Browse operations, enter values, authenticate and send requests. |
| `GET /openapi.json` | **OpenAPI**, the JSON contract for the selected routes | Inspect the exact contract, validate it in CI or supply it to compatible tools. |

Swagger UI loads the JSON from the same application. Orionis builds it on demand from compiled routes and their metadata. Building the contract never calls the handlers. Clicking **Execute** does.

## 1. Enable documentation

Open your project's `bootstrap/app.py`. Add `docs="/docs"` to the existing `app.withRouting(...)` call before `app.create()`. Keep the other arguments your application uses, including its web and console files. This minimal registration includes an API and a health check.

```python
app.withRouting(api="routes/api.py", health="/up", docs="/docs")
```

Omitting `docs` or setting it to `None` disables both built-in routes. Setting `docs="/reference"` moves the interface to `/reference` and keeps the contract at `/openapi.json`. Pick an unused static path for the interface. See [configuration and route conflicts](/en/openapi/configuration) if your application already serves either path.

Once all registrations are complete, finalize bootstrap once.

```python
app.create()
```

## 2. Register an operation

Add this block to `routes/api.py` or the API module registered in your project. Use importable module names and define models outside the function. The route includes its full URL. The `api=` argument selects the HTTP context without adding an `/api` prefix.

```python
from orionis.schemas import Schema
from orionis.support.facades import Route


class PreviewInput(Schema, forbid_unknown_fields=True):
    title: str
    note: str | None


class PreviewResult(Schema):
    document_id: int
    heading: str


async def preview(document_id: int, payload: PreviewInput) -> PreviewResult:
    return PreviewResult(document_id=document_id, heading=payload.title.strip())


Route.post("/documents/{document_id:int}/preview", preview).name(
    "documents.preview"
).document(
    summary="Preview a document heading",
    tags=("Documents",),
    visibility="public",
    security=(),
)
```

- The `:int` converter supplies `document_id` as an integer. OpenAPI represents the segment as `{document_id}` and describes its type in `parameters`.
- Orionis validates `payload` before calling the function. `note` accepts `null` and is required because it has no default.
- The return annotation describes the success JSON. The example returns the title with leading and trailing spaces removed.
- `visibility="public"` includes the operation in the public contract. `security=()` documents that this example accepts guests. Use it only when the actual policy permits anonymous access. [Access controls](/en/openapi/security) remain in effect.

## 3. Try a valid request

Start the usual server from your project root. If it is already running, reload the workers and refresh any caches your application uses.

```bash
uv run orionis serve --host 127.0.0.1 --port 8000
```

1. Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Adjust the origin if your server uses a different port.
2. Under **Documents**, expand **POST /documents/{document_id}/preview** and click **Try it out**.
3. Enter `7` for `document_id`. Under **Request body**, select `application/json` and paste this object.

```json
{"title":"  Annual report  ","note":null}
```

Click **Execute**. Under **Server response**, check for status `200` and the JSON the server just returned.

```json
{"document_id":7,"heading":"Annual report"}
```

The **Responses** table describes expected results. Compare it to the response you received. Under **Schemas**, inspect `PreviewInput`, `PreviewResult` and `OrionisValidationError`.

## 4. Trigger a validation error

Run the same operation with `{"title":"Annual report"}`. Under the standard API policy the response is `422`. Look for `errors.note` and the `missing` rule. Restore `"note": null` to make the request valid. Adding an unknown property also fails because of `forbid_unknown_fields=True`.

You can reproduce the contract lookup and the valid request in Bash. Use test data only.

```bash
curl -i http://127.0.0.1:8000/openapi.json
curl -i -X POST http://127.0.0.1:8000/documents/7/preview -H "Content-Type: application/json" -d '{"title":"  Annual report  ","note":null}'
```

## 5. Read the contract

Open [/openapi.json on the local server](http://127.0.0.1:8000/openapi.json) and locate `/documents/{document_id}/preview` under `paths`. With the example configuration, the `post` object contains the following details.

| Field | What to check |
| --- | --- |
| `operationId` | `post_documents_preview`, derived from the method and route name |
| `parameters[0]` | `document_id`, a required integer in the path |
| `requestBody.required` | `true` |
| `requestBody.content.application/json.schema.$ref` | `#/components/schemas/PreviewInput` |
| `responses.200` | Reference to `PreviewResult` in the JSON content |
| `responses.422` | Reference to the native `OrionisValidationError` |
| `security` | `[]` from the explicit anonymous access declaration |

A `$ref` starting with `#/` points into this document. For example, open `components`, then `schemas`, then `PreviewInput`. Verify that `required` includes both `title` and `note`.

## Choose your next step

| If you need to… | Continue with… |
| --- | --- |
| Change the title, version, license or specification format between 3.1.0 and 3.2.1 | [Configuration and metadata](/en/openapi/configuration) |
| Organize tags and methods and keep identifiers stable | [Routes and operations](/en/openapi/operations) |
| Understand wire names, nested objects and input versus output shapes | [Models and inference](/en/openapi/schemas) |
| Document repeated filters, forms or file uploads | [Parameters and request bodies](/en/openapi/requests) |
| Describe alternative statuses, downloads or event streams | [Responses and media types](/en/openapi/responses) |
| Require credentials and separate internal and public routes | [Security and visibility](/en/openapi/security) |
| Check changes, diagnose an empty contract or resolve a `503` | [Testing, deployment and troubleshooting](/en/openapi/testing) |
