---
title: "Schemas and validation"
description: "Learn typed schemas, run a complete validation example and distinguish conversion, constraints, application rules and transport responses."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


A validation schema describes the data an application accepts: field names, types, required values and additional conditions. `Schema` builds that record on top of `msgspec.Struct`; asynchronous validation returns a typed instance or raises `ValidationException` with structured failures. This is separate from a database schema or migration.

Validation does not save records, authenticate callers or authorize operations. It checks the declared data contract. Integrate the schema into your current controller first; later CLI checks are optional. The [HTTP guide](/en/validation/controllers-and-http) extends the example with forms, responses and CSRF; [MCP and Realtime integrations](/en/validation/integrations) explain other transports.

## Vocabulary before starting

| Term | Meaning in this guide |
| --- | --- |
| Payload | Data received from a body, decoded message, import or other source. |
| Schema | Class declaring the accepted record and its fields. |
| Field | A typed attribute; `Field[T, ...]` attaches metadata to the type. |
| Constraint | Structural bound, such as a minimum length or positive number. |
| Rule | Executable condition checked after conversion, such as `Email()` or a database lookup. |
| Coercion | Explicit permission to convert selected representations, such as `"2"` into `2`. |
| Failure | Field path, machine-readable rule code and message describing a rejected value. |

`Schema(...)` constructs a record using values the program already trusts. It does **not** run the full validation pipeline. Likewise, `toDict()` converts the record's structure to a dictionary; it does not validate or automatically JSON-encode it.

<a id="validation-demo"></a>

<a id="prepare-the-example-project"></a>

## Use the current project

Work within the current application, its installed Orionis version, lockfile, environment and registered routes. The controller previews synthetic data with no database change; the optional command checks the same validation contracts without HTTP.

## Validate the body in an existing controller

Add these fields to an application schema, or save `app/http/schemas/order_input.py` if no equivalent exists. Previewing an order needs no accounts, tables or migrations:

```python
"""Declare the order preview accepted by the existing application."""

from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThan, MaxLength, MinLength
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce
from orionis.schemas.rules import Email


class OrderInput(Schema, forbid_unknown_fields=True):
    """Describe an order preview and reject undeclared fields.

    Attributes
    ----------
    product : str
        Product name containing between 2 and 80 characters.
    quantity : int
        Positive quantity accepting explicitly coercible input.
    email : str
        Syntactically valid email for this synthetic preview.
    gift_wrap : bool
        Optional wrapping preference, defaulting to false.
    """

    product: Field[
        str,
        MinLength(2, message="Product must contain at least 2 characters."),
        MaxLength(80),
    ]
    quantity: Field[int, Coerce(), GreaterThan(0, message="Quantity must be positive.")]
    email: Field[str, Email(message="Enter a valid email.")]
    gift_wrap: bool = False
```

Integrate the action into your order controller or save `app/http/controllers/order_preview_controller.py`:

```python
"""Validate order previews through the existing application's HTTP pipeline."""

from app.http.schemas.order_input import OrderInput
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class OrderPreviewController(BaseController):
    """Preview validated order data without persisting a purchase."""

    async def preview(self, order: OrderInput) -> JSONResponse:
        """Return only the fields accepted by the request schema.

        Parameters
        ----------
        order : OrderInput
            Request body converted and validated before action invocation.

        Returns
        -------
        JSONResponse
            Typed preview data without creating an order or account.
        """
        return JSONResponse({"order": order.toDict()})
```

Append the route to the API file your bootstrap already loads, retaining its groups and access controls. The `/api` prefix is explicit; omit that portion if the group already supplies it:

```python
"""Append the preview action to the application's existing API routes."""

from app.http.controllers.order_preview_controller import OrderPreviewController
from orionis.support.facades import Route


Route.post("/api/validation/order-preview", [OrderPreviewController, "preview"])
```

The container validates the body before invoking `preview()`. Using your application’s existing client, send `POST /api/validation/order-preview` with `Content-Type: application/json` and `{"product":"Notebook","quantity":"2","email":"ada@example.com"}`. It returns `200` with integer `order.quantity: 2` and `gift_wrap: false`; a one-character product, zero quantity or invalid email produces `422` without running the action. Retain the existing server, origin and credentials; this route previews data without saving an order. The following section explains the pipeline without requiring a command.

## How it works

Keep the two `Schema` imports distinct:

| Import | Purpose |
| --- | --- |
| `from orionis.schemas import Schema` | Base class used to declare records. |
| `from orionis.schemas.validator import Schema as Validator` | Validation utility exposing `await Validator.validate(payload, SchemaClass)`. |
| `from orionis.schemas.fields import Field` | Alias for `typing.Annotated`; use brackets, not `Field(default=...)`. |
| `orionis.schemas.constraints` | Native bounds and re-exports of the built-in rules. |
| `orionis.schemas.rules` | Executable rules, separated explicitly in this example. |
| `orionis.schemas.metadata` | Coercion, documentation and type-error metadata. |

Pass the schema **class**, not an instance, as the second argument to `validate()`. Always await it, including when no external I/O is involved. Await directly inside the native command or request action; Orionis owns the event loop.

```mermaid
flowchart TD
    accTitle: Validate an untrusted payload
    accDescr: Prepare explicitly coercible values, check structure, await application rules, and return a typed record or structured failures.
    A["Payload and schema class"] --> B["Prepare explicitly marked coercions"]
    B --> C["Check types, required fields and constraints"]
    C --> D["Await rules for compatible values and nested schemas"]
    D --> E{"Any failures?"}
    E -- Yes --> F["Raise ValidationException"]
    E -- No --> G["Return validated instance"]
```

The diagram shows the public phases, not separate user calls. Invalid input also receives a detailed field inspection: compatible siblings and collection items can still run their rules when another value fails conversion. The validator accumulates failures without treating missing or incompatible values as valid rule inputs. An asynchronous API does not imply parallel execution of every rule.

### Conversion and errors

Strict conversion is the default. For example, an unmarked `int` does not accept `"2"`, while types such as dates or UUIDs support their native encoded representations. [`Coerce()`](/en/validation/declaring-schemas#field-coercion) selectively enables supported conversions; it does not trim passwords, truncate numbers or make every field permissive. Metadata order does not change the validation phases.

`errors[path]` contains a list of `{rule, message}` objects. Use stable codes such as `gt` or `email` for client logic; do not parse the summary or assume one failure per field. Nested errors preserve paths such as `contacts[0].email`. Root failures can use an empty path. The [error guide](/en/validation/validation-and-errors) explains `failure`, `failures`, `errors`, custom messages and revalidation.

`toDict()` uses Python field names and preserves native leaves such as dates and decimals. It is distinct from wire-name conversion and JSON serialization. The explicit `json.dumps()` in this exercise works because these particular values are JSON-compatible. See [schema declarations](/en/validation/declaring-schemas) for aliases, defaults, nullable fields and nested records.

## First schema in a controller

For a complete HTTP example, follow [input and output validation](/en/validation/controllers-and-http). It provides every schema, controller, route and request, plus an HTML form with CSRF and flashed errors. Loading `routes/api.py` selects API behavior, not an automatic URL prefix. The registered path and any explicitly configured route-group prefix determine the public URL.

An injected schema validates the HTTP request body before the action runs. A directly returned `Schema` instance is validated before automatic JSON output. A return annotation alone does not turn a dictionary into a schema, and explicitly wrapping data in `JSONResponse` does not activate that automatic output check. Invalid input and invalid server output have different transport consequences.

## Guide learning path

1. [Declaring schemas and converting data](/en/validation/declaring-schemas): the generator, types, aliases, required fields, defaults, nesting and explicit coercion.
2. [Schemas across HTTP, MCP, and Realtime](/en/validation/integrations): each adapter's actual data source and validation boundary.
3. [Constraints, metadata, and reference](/en/validation/constraints-and-reference): every native constraint and rule, with accepted/rejected cases and prerequisites.
4. [Application rules and validation with I/O](/en/validation/application-rules): custom asynchronous rules, sibling fields, database checks and resource ownership.
5. [Validation, errors, and integration](/en/validation/validation-and-errors): collections, partial failures, codes, messages and instance revalidation.
6. [Validation in controllers and responses](/en/validation/controllers-and-http): runnable API and WEB examples and their responses.

## Choosing an entry point

| Context | Validation boundary |
| --- | --- |
| HTTP controller or routed function | Schema parameter receives decoded request-body data through the container. Query strings and headers are separate request inputs. |
| MCP tool | Typed tool declarations control argument and structured-output validation; the adapter also handles schemas nested in supported containers. |
| Realtime remote method | Remote binding validates declared parameters against invocation arguments. |
| Raw WebSocket, service, imported file, job or console input | Decode the actual data source and explicitly call `await Validator.validate(data, YourSchema)`. A Python annotation alone does not identify that source. |

The adapter owns status codes, redirects or protocol errors. `Validator.validate()` itself returns a record or raises an exception, never an HTTP response. See the [integration examples](/en/validation/integrations) before applying one transport's behavior to another.

There is no global `config/schemas.py` or `SCHEMA_*` environment switch for this module. Declare validation policy on fields and rules. Database, network and upload checks use the services and resources explicitly described by their examples. Keep validation separate from authorization, durable database constraints and persistence.

When an action receives raw data, validate it before using the order.

```python
from orionis.schemas.validator import Schema as Validator

payload = await request.data()
order = await Validator.validate(payload, OrderInput)
print(order.toDict().keys())
```

## Run the first validation

**Optional CLI verification.** This self-contained module compares accepted and rejected cases; it neither replaces nor precedes the controller above.

Save **all** of the following code in the application's command directory as `app/console/commands/docs_try_validation_command.py`:

```python
"""Validate synthetic order data without an HTTP server or database."""

import json
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThan, MaxLength, MinLength
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce
from orionis.schemas.rules import Email
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class OrderInput(Schema, forbid_unknown_fields=True):
    """Describe an order preview and reject undeclared fields.

    Attributes
    ----------
    product : str
        Product name containing between 2 and 80 characters.
    quantity : int
        Positive quantity accepting explicitly coercible input.
    email : str
        Syntactically valid email for this synthetic preview.
    gift_wrap : bool
        Optional wrapping preference, defaulting to false.
    """

    product: Field[
        str,
        MinLength(2, message="Product must contain at least 2 characters."),
        MaxLength(80),
    ]
    quantity: Field[int, Coerce(), GreaterThan(0, message="Quantity must be positive.")]
    email: Field[str, Email(message="Enter a valid email.")]
    gift_wrap: bool = False


async def main() -> None:
    """Validate one accepted payload and report three rejected fields.

    Returns
    -------
    None
        Print the typed preview and structured validation errors.
    """
    source = {"product": "Notebook", "quantity": "2", "email": "ada@example.com"}
    order = await Validator.validate(source, OrderInput)
    # Print only synthetic demonstration results through the CLI output stream.
    print("validated=" + json.dumps(order.toDict(), sort_keys=True))  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"quantity_type={type(order.quantity).__name__}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"source_quantity={source['quantity']!r}")  # noqa: T201

    invalid = {"product": "x", "quantity": "0", "email": "invalid"}
    try:
        await Validator.validate(invalid, OrderInput)
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(json.dumps(error.error(), indent=2, sort_keys=True))  # noqa: T201
    else:
        message = "Invalid input was accepted."
        raise AssertionError(message)


class DocsTryValidationCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-validation"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main()
        return 0
```

Run it in the project's environment:

```shell
uv run orionis docs:try-validation
```

Expected output:

```text
validated={"email": "ada@example.com", "gift_wrap": false, "product": "Notebook", "quantity": 2}
quantity_type=int
source_quantity='2'
{
  "errors": {
    "email": [
      {
        "message": "Enter a valid email.",
        "rule": "email"
      }
    ],
    "product": [
      {
        "message": "Product must contain at least 2 characters.",
        "rule": "min_length"
      }
    ],
    "quantity": [
      {
        "message": "Quantity must be positive.",
        "rule": "gt"
      }
    ]
  },
  "message": "Product must contain at least 2 characters. (and 2 more errors)"
}
```

The accepted input produces an `OrderInput`, converts only the marked quantity, supplies the omitted `gift_wrap=False` default and leaves the original `source` dictionary unchanged. `forbid_unknown_fields=True` also rejects undeclared fields; without that option, unknown fields are normally ignored.

The rejected input reports three failures. `"0"` becomes the integer zero and then fails the positive constraint. `gift_wrap` has no `Coerce()` marker: a string `"false"` would not be accepted as its Boolean value. `Email()` checks the address's format; it neither proves ownership nor sends an email. This exercise returns normally after catching the expected failure; it creates no order.
