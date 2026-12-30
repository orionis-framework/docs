---
title: "Routes and operations"
description: "Publish operations with .document(), group routes, keep identifiers stable and resolve HTTP method and path template conflicts in Swagger UI."
editUrl: true
lastUpdated: false
---

An operation combines an HTTP method and a path. If your application accepts `GET /catalog/7` and `PATCH /catalog/7`, Orionis describes both operations in a single contract. They share the OpenAPI path `/catalog/{document_id}` and each method has its own parameters, responses and identifier.

## Publish a document card

[Enable Swagger UI](/en/openapi) and add this block at module level in `routes/api.py`. The read-only examples on this page allow anonymous access to fictional data. If your application requires credentials, match [the security declaration](/en/openapi/security) to its actual controls.

```python
from typing import TypedDict

from orionis.support.facades import Route


class CatalogCard(TypedDict):
    id: int
    title: str


async def catalog_card(document_id: int) -> CatalogCard:
    return {"id": document_id, "title": f"Report {document_id}"}


Route.get("/catalog/{document_id:int}", catalog_card).name("catalog.show").document(
    operation_id="readCatalogCard",
    summary="Read a document card",
    description="Return the public title and catalog number.",
    tags=("Catalog", "Documents"),
    visibility="public",
    security=(),
)
```

Open `/docs`, expand **Catalog → GET /catalog/{document_id}**, select **Try it out**, enter `7` and press **Execute**. Expect `200` with `{"id":7,"title":"Report 7"}`. Check the contract that the interface loads as well.

| Where to look in `/openapi.json` | Result |
| --- | --- |
| `paths` → `/catalog/{document_id}` → `get` | The path drops the `:int` suffix and the method appears in lowercase. |
| `operationId` | `readCatalogCard` identifies the operation for client tools. |
| `parameters` | `document_id` is a required integer path parameter with a minimum of `0`. |
| `responses` → `200` → `content` → `application/json` | The schema describes the card using `CatalogCard`. Follow its `$ref` into `components.schemas`. |
| `tags` | The operation appears under both **Catalog** and **Documents**. The contract contains one operation. |
| `security` | `[]` describes the reviewed anonymous access for this example. |

The converter determines which URLs match. A request to `/catalog/report` never reaches `catalog_card`. If your application has a fallback handler, that handler may respond instead. OpenAPI preserves the router's matching rules.

## Choose which routes appear

The `api` or `web` argument to `withRouting()` sets the context for each file. Setting `api="routes/api.py"` does not add `/api` to URLs. See [routes, parameters and groups](/en/http/routing) to choose a context and prefix.

Orionis compiles routes at application startup. When a client requests `/openapi.json`, Orionis selects visible operations and inspects their actions without dispatching requests. **Only** the combination of `APP_ENV="development"` and `APP_DEBUG=True` selects the internal inventory. All other configurations use the public contract.

| HTTP action declaration | Internal | Public |
| --- | --- | --- |
| API without `.document()` or with `visibility=None` | Yes | No |
| WEB without explicit visibility, even with `summary` | No | No |
| API or WEB with `visibility="internal"` | Yes | No |
| API or WEB with `visibility="public"` | Yes | Yes |
| API or WEB with `visibility="hidden"` | No | No |

The table shows which operations enter the generation process. They still need to pass the contract checks. A public document with `"paths": {}` can be valid if all actions are internal.

- The inventory excludes views registered with `Route.view()`, built-in web authentication controllers, default system responses, health checks, the documentation endpoints themselves, the MCP controller, WebSocket and hubs.
- You can explicitly include an application action that returns HTML or JSON in a WEB file. Describe its actual responses, sessions, redirects and errors.
- Changing `visibility` leaves HTTP access intact. `.public()` affects the route's automatic layers. Avoid adding it just to appear in Swagger UI. A protected operation can be publicly documented and still require authentication and permissions.

In bootstrap/app.py keep the route files and the docs URL in one registration. Preserve other configured files.

```python
app.withRouting(web="routes/web.py", api="routes/api.py", docs="/docs")
app.create()
```

A page in routes/web.py can render an existing template without adding an operation to the API contract.

```python
Route.view("/catalog", "catalog.index")
```

In routes/api.py, use a public status action only if it exposes no private data. Declare visibility separately.

```python
Route.get("/status", status).public().document(
    summary="Service availability", visibility="public",
)
```

## Complete an operation with `.document()`

Call the method once per route using keyword arguments. It returns the same route so you can keep chaining. A second call raises `ValueError` during registration, even if it sets a different field. Add new fields to the existing call.

| Argument | Purpose |
| --- | --- |
| `summary` | A short, single-line title that identifies the action in the list. |
| `description` | Details for consumers, such as search criteria or the effects of retrying a request. Multiple lines are allowed. |
| `tags` | A sequence of labels in display order. Use `("Catalog",)` for a single tag. Repeated tags appear once. |
| `deprecated` | `True` marks an operation as deprecated. `False` explicitly clears that flag. Omit it to leave the property out. |
| `operation_id` | A unique identifier published as `operationId`. |
| `visibility` | The audience selection in the table above. |
| `parameters` and `body` | [Parameters and request bodies](/en/openapi/requests) using a sequence of `ParameterSpec` objects and a `BodySpec`. |
| `responses` | [Status codes, headers and representations](/en/openapi/responses) using `ResponseSpec`. |
| `security` | [Authentication alternatives](/en/openapi/security) or `()` for an action reviewed for anonymous access. |

Write the text for API consumers. Controller comments do not populate these fields. Keep credentials, personal data and implementation details out of names, descriptions and examples. Define functions, controllers and models in importable modules so Orionis can resolve them again when it restores a cache.

In routes/api.py, add metadata directly to the product action. Include only the operations your controller implements.

```python
from orionis.support.facades import Route

Route.get("/products/{id:int}", [ProductController, "show"]).document(
    summary="Find a product", tags=["Products"], operation_id="showProduct",
)
Route.post("/products", [ProductController, "store"])
Route.put("/products/{id:int}", [ProductController, "replace"])
Route.patch("/products/{id:int}", [ProductController, "update"])
Route.delete("/products/{id:int}", [ProductController, "destroy"])
Route.query("/products", [ProductController, "search"])
```

## Group routes and phase out an operation

Suppose that `/items/{document_id}` is moving to `/documents/{document_id}` inside each collection. Keep both routes during the migration. This independent example goes in `routes/api.py`.

```python
from orionis.http.base import BaseController
from orionis.support.facades import Route


class CollectionController(BaseController):
    async def show(self, collection_id: int, document_id: int) -> dict[str, int]:
        return {"collection": collection_id, "document": document_id}


Route.group(
    prefix="/collections/{collection_id:int}",
    routes=[
        Route.get(
            "/documents/{document_id:int}", [CollectionController, "show"]
        ).name("collection.documents.show").document(
            summary="Locate a document",
            tags=("Collections",),
            visibility="public",
            security=(),
        ),
        Route.get(
            "/items/{document_id:int}", [CollectionController, "show"]
        ).name("collection.items.show").document(
            summary="Locate an item",
            description="Use the documents path in the same collection.",
            tags=("Collections",),
            deprecated=True,
            visibility="public",
            security=(),
        ),
    ],
)
```

Try `GET /collections/3/documents/7` and `GET /collections/3/items/7`. Both return `{"collection":3,"document":7}`. Review these three points in the contract.

- Both operations require `collection_id` from the prefix and `document_id` from the individual route. The action must accept both arguments by name with compatible types.
- The derived identifiers are `get_collection_documents_show` and `get_collection_items_show`. Sharing a controller method is valid.
- Only the old route has `deprecated: true`. It keeps working until you remove the registration. Announce the replacement and the actual retirement date in `description`.

`Route.group()` combines its members' prefixes and middleware. Declare tags and other metadata on each operation. A group prefix does not create a Swagger UI tag.

## Keep identifiers stable

`.name()` assigns an Orionis route name. `operationId` identifies the OpenAPI operation. Client generators may use it as a method name, so changing it can break code even when the URL stays the same.

1. An explicit `operation_id` is preserved as written. It accepts only ASCII letters, digits, `_`, `.` and `-`. It must be unique across all operations in the contract.
2. Otherwise Orionis uses the lowercase method and the normalized route name. For example, `GET` and `.name("catalog.show")` produce `get_catalog_show`. Normalization lowercases the name, replaces runs of characters outside `a–z` and `0–9` with `_` and trims underscores at both ends.
3. If there is no usable name, Orionis uses the method, the normalized path and a ten-digit hexadecimal suffix derived from the HTTP method and OpenAPI path. The root path uses `root` as its base. Changing a prefix or renaming a path parameter can change this identifier.

If you maintain published clients, set an explicit `operation_id` for each operation and compare identifiers across releases. Give separate identifiers to the old and new routes when both are available.

## Methods and path conflicts

Use `Route.get`, `post`, `put`, `patch`, `delete` and `query` to register actions. `QUERY` is a distinct HTTP method, independent of query parameters after `?`. OpenAPI 3.2.1 represents it as `query`. In 3.1.0 it appears under the `x-query` extension, which Swagger UI cannot execute. See [configuration](/en/openapi/configuration) and [parameters and request bodies](/en/openapi/requests).

Implicit `HEAD` responses, automatic `OPTIONS` responses, CORS checks and the fallback handler do not add operations to the contract. Check their behavior directly over HTTP.

| Case | Effect and resolution |
| --- | --- |
| `GET /files/{id:int}` and `POST /files/{id:slug}` | Both share `/files/{id}` with method-specific schemas. Use an action compatible with the converter for each method. |
| `GET /files/{id:int}` and `POST /files/{slug:slug}` | Both URLs have the same shape but different placeholder names. Use a common name or give the paths different literal segments. |
| Two `GET` routes that reduce to `/files/{id}` | OpenAPI has one `get` field on this path. Avoid the overlap by using `/files/by-id/{id}` and `/files/by-slug/{slug}`, for example. |
| Two GET routes named `reports.show` and `reports-show` | Both produce `get_reports_show`. Assign distinct explicit identifiers. |
| An application `GET` at the configured Swagger UI path or at `/openapi.json` | Orionis disables both built-in documentation routes. Move the UI or the conflicting application route. |

The router can reject duplicates at startup. If a conflict surfaces during OpenAPI generation, `/openapi.json` returns a generic `503`. An internal operation can also conflict with a public one during development. Check both inventories after updating route registrations and the cache. See [testing and troubleshooting](/en/openapi/testing).
