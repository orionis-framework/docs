---
title: "Validation, errors, and integration"
description: "Run nested error examples, understand rule codes and failure paths, and handle input and operational errors correctly."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


`await Validator.validate(payload, TargetSchema)` returns a typed instance only after its conversion, constraints and rules succeed. Rejected input raises `ValidationException`; it does not return an HTTP response or a boolean. The caller or transport decides how to present the failure.

Use the [current application](/en/validation#validation-demo) and use its command directory. These application commands need no database, users or HTTP server. They report synthetic fields rather than logging complete incoming payloads.

<a id="coercion-and-empty-rules"></a>

In services, await `Validator.validate()` and handle `ValidationException` at the appropriate application boundary; in HTTP, delegate body validation to the [controller schema](/en/validation#validate-the-body-in-an-existing-controller). The commands below optionally verify results and codes; they are not a prerequisite for using the validator.

## Combine coercion and empty-value rules

Save this complete module as `app/console/commands/docs_try_schema_empty_command.py`:

```python
"""Check coercion before empty-value rules and revalidate existing records."""

from copy import deepcopy
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThan
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce
from orionis.schemas.rules import Empty, NoEmpty
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class Item(Schema):
    """Validate a non-empty name, converted quantity and reserved blank field."""

    name: Field[str, NoEmpty(message="Name is required.")]
    quantity: Field[int, Coerce(), GreaterThan(0, message="Quantity must be positive.")]
    reserved: Field[str | None, Empty()] = None


class Order(Schema):
    """Require at least one item and validate all child records."""

    items: Field[list[Item], NoEmpty()]


async def main() -> None:
    """Verify preservation, empty-value codes and existing-instance checks.

    Returns
    -------
    None
        Print accepted state and codes for individual invalid changes.
    """
    source = {"items": [{"name": "Book", "quantity": "2", "reserved": "   "}]}
    snapshot = deepcopy(source)
    order = await Validator.validate(source, Order)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"quantity={order.items[0].quantity}; unchanged={source == snapshot}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"blank_preserved={order.items[0].reserved == '   '}")  # noqa: T201
    for field, value in (
        ("name", "   "),
        ("quantity", "0"),
        ("quantity", "abc"),
        ("reserved", "text"),
    ):
        modified = deepcopy(source)
        modified["items"][0][field] = value
        try:
            await Validator.validate(modified, Order)
        except ValidationException as error:
            path = f"items[0].{field}"
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{path}={error.errors[path][0]['rule']}")  # noqa: T201
        else:
            message = "Invalid item was accepted"
            raise AssertionError(message)
    order.items[0].name = "   "
    try:
        await Validator.validate(order, Order)
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"mutated_instance={error.errors['items[0].name'][0]['rule']}")  # noqa: T201


class DocsTrySchemaEmptyCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-empty"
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

```shell
uv run orionis docs:try-schema-empty
```

```text
quantity=2; unchanged=True
blank_preserved=True
items[0].name=no_empty
items[0].quantity=gt
items[0].quantity=type
items[0].reserved=empty
mutated_instance=no_empty
```

The string quantity becomes an integer before its positive constraint runs. Invalid numeric text stays a type error. `Empty()` accepts the whitespace-only reserved field but does not strip it. A missing required field still fails requiredness. `NoEmpty()` checks a collection's own length, so an empty `items` list is rejected at `items`, independently of child fields.

The last check mutates a previously valid child instance and validates the existing root again. Existing schemas and plain `msgspec.Struct` values are expanded and revalidated, including defaults and child rules. Neither prior validation nor a schema constructor makes later mutable data permanently valid. The validator does not mutate the original containers while preparing coercion or recovering failures.

## Example: several errors in one operation

Save this complete module as `app/console/commands/docs_try_schema_errors_command.py`:

```python
"""Inspect nested failures, compatible siblings and exception details."""

from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThanOrEqual, MinLength, Pattern
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Message
from orionis.schemas.rules import Email, Lowercase
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class Contact(Schema):
    """Collect type, format and nickname errors for each child."""

    email: Field[
        str,
        Message("Email must be a string."),
        Email(message="Enter a valid email address."),
    ]
    nickname: Field[str, MinLength(3, message="Use at least 3 characters.")] = "guest"


class Order(Schema):
    """Combine parent constraints and child rules in one validation call."""

    quantity: Field[
        int,
        Message("Quantity must be an integer."),
        GreaterThanOrEqual(1, message="Quantity must be positive."),
    ]
    reference: Field[
        str,
        MinLength(6, message="Use at least 6 characters."),
        Pattern(r"^ord-", message="Start with ord-."),
        Lowercase(message="Use lowercase characters."),
    ]
    contacts: list[Contact]
    by_name: dict[str, Contact]


async def main() -> None:
    """Report every compatible failure without parsing summary messages.

    Returns
    -------
    None
        Print deterministic paths, codes and exception boundary checks.
    """
    submitted = {
        "quantity": 0,
        "reference": "ABC",
        "contacts": [
            {"email": 42},
            {"email": "invalid"},
            {"email": "ada@example.com", "nickname": "x"},
        ],
        "by_name": {"primary": {"email": "invalid"}},
    }
    try:
        await Validator.validate(submitted, Order)
    except ValidationException as error:
        for path, details in error.errors.items():
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{path}: {','.join(item['rule'] for item in details)}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"failure_count={len(error.failures)}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"first={error.failure.toDict()['field'] if error.failure else None}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"same_errors={error.error()['errors'] == error.errors}")  # noqa: T201
    else:
        message = "Invalid order was accepted"
        raise AssertionError(message)
    try:
        await Validator.validate([], Order)
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"root_path={error.failures[0].field!r}")  # noqa: T201
    empty = ValidationException([])
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"empty_summary={empty.message}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"explicit_summary={ValidationException([], message='').message!r}")  # noqa: T201


class DocsTrySchemaErrorsCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-errors"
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

```shell
uv run orionis docs:try-schema-errors
```

Expected output:

```text
quantity: ge
reference: pattern,min_length,lowercase
contacts[0].email: type
contacts[1].email: email
contacts[2].nickname: min_length
by_name['primary'].email: email
failure_count=8
first=quantity
same_errors=True
root_path=''
empty_summary=The given data was invalid.
explicit_summary=''
```

The reference has the right string type but violates two constraints and one rule. The first contact has an incompatible email type; that field does not execute its email-format rule. Other contacts and the dictionary child still contribute their own failures. Treat codes and paths as the machine interface; presentation should not depend on converting the English summary back into structured data.

## Inspect an exception

| Public member | Content |
| --- | --- |
| `error.failures` | Immutable tuple of collected `ValidationFailure` entities. |
| `error.failure` | First entity, or `None` for an explicitly empty sequence. |
| `failure.field`, `failure.rule`, `failure.message` | Field path, rule code and user-facing message for one failure. |
| `failure.toDict()` | Dictionary with `field`, `rule` and `message`. |
| `error.errors` | Each path maps to a list of `{"rule": ..., "message": ...}` dictionaries. |
| `error.message` / `str(error)` | Summary of the first failure plus remaining failure count. |
| `error.error()` | `{"message": error.message, "errors": error.errors}`. |

The signature is `ValidationException(failures, message=None)`, accepting one entity or a sequence. An explicit summary, including `""`, is preserved. With an empty sequence, `failures == ()`, `failure is None`, `errors == {}` and the fallback summary is `"The given data was invalid."`.

The suffix is `(and 1 more error)` or `(and N more errors)`: it counts failures, not fields. Two failures on one field still contribute two. Clients should consume each field's list and identify conditions by `rule`.

```python
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.validator import Schema as Validator

try:
    await Validator.validate({}, Order)
except ValidationException as error:
    print(error.message)
    for failure in error.failures:
        print(failure.field, failure.toDict()["rule"])
    print(list(error.errors))
```

## How failures are collected

1. Explicit `Coerce()` markers prepare declared values without modifying the submitted payload.
2. Native conversion checks the structure, declared types, required values and compiled constraints.
3. Compatible converted values run their field rules and child-schema traversal. Checks are awaited in order, not all launched concurrently.
4. If initial conversion fails, detailed inspection preserves conversion failures and checks compatible fields and children. Multiple constraints and rules on one compatible field can all fail.
5. Collected failures become one `ValidationException`.

Missing or incompatible fields do not run conditions that require their converted value. Their compatible siblings can still run. A rule returning false does not cancel later rules. A rule raising an unexpected exception interrupts validation; it is not silently added as another client-input failure.

There are no `bail`, `max_errors` or first-error flags on `validate(payload, schema)`. Do not call internal collectors, plans or parsers to add such a policy.

### Multiple constraints on the same field

The script's `reference` shows `Pattern`, `MinLength` and `Lowercase` together. A string of sufficient length beginning with `ord-` and written in lowercase satisfies them. The integer `42` instead produces `type`; string constraints do not execute on that integer. The declared semantic code is preserved even when native conversion uses a different internal equivalent, such as an integer `gt` bound compiled into `ge`.

## Schemas in collections

Paths combine object attributes and actual selectors:

| Shape | Example path |
| --- | --- |
| Direct child | `contact.email` |
| Child in a list or tuple | `contacts[0].email` |
| Child in a dictionary | `by_name['primary'].email` |
| Nested collections | `contacts[0]['main'][1].email` |
| Root input failure | `""` |

Dictionary keys use Python `repr`, which can contain punctuation and either quote style. Set/frozenset positions reflect iteration order rather than a stable index. Do not split arbitrary keys on every dot or bracket. A collection-level constraint and its child failures can appear together. Supported tagged unions select the member matching the tag, including that member's messages.

In partial child conversion, a cross-field rule receives that child's available fields; it may receive only a subset. Use defensive sibling reads as in [custom rules](/en/validation/application-rules#inspect-other-fields).

## Customize messages

| Declaration | What it customizes |
| --- | --- |
| `Message("Quantity must be an integer.")` | That field's type mismatch, not missing requiredness or all rule errors. |
| `GreaterThanOrEqual(1, message="Quantity must be positive.")` | Its `ge` failure. |
| `Email(message="Enter a valid email address.")` | Its `email` failure. |
| Custom rule `__code__`, `__message__` | Stable rule identifier and default message. |

The message can be localized by the application, but the code is what clients should branch on. Preserve the supplied custom message without parsing backend exception text.

## Use results and handle application errors

Catch `ValidationException` where rejected input is expected. Declaration mistakes, missing services, SQL/network outages and programming exceptions need their own handling; converting all exceptions into validation errors hides operational failures. Cancellation of an awaited rule propagates as cancellation, including while collecting nested failures.

Direct `msgspec.convert` can raise `msgspec.ValidationError` and does not await Python rules. Direct schema construction and encoding do not activate Orionis validation. Revalidation of existing instances retains wire names, tags, array-like shapes and default-valued fields; `toDict()` uses Python attribute names and is not necessarily an equivalent wire payload for a renamed schema.

## Explicit validation as an alternative

The scripts explicitly import `Schema as Validator` from `orionis.schemas.validator` and await it. They own their presentation, such as printing synthetic error codes. In an HTTP action with `payload: MySchema`, injection validates **before the action begins**, so a `try/except` inside that action cannot catch the injection failure. Use the framework's HTTP handler, or explicitly read and validate data when the action needs to own that boundary.

## HTTP integration

API/JSON input rejection normally becomes HTTP `422`; WEB forms can redirect with flashed errors and permitted old input. Invalid directly returned schema output is a server-side failure, normally `500`. Wrapping an object in `JSONResponse`, returning a dictionary with a schema return annotation, or serializing it manually does not activate that automatic schema-output validation. The [HTTP controller guide](/en/validation/controllers-and-http) supplies complete routes, payloads and form handling. Other transports have [their own response semantics](/en/validation/integrations).

Do not log secrets, passwords or complete untrusted payloads while reporting validation errors. Return only fields and messages appropriate to the caller.

<a id="validation-plan-cache"></a>

## Bounded validation plans

Rule plans use a process-local LRU with capacity for **1,024 schema types**. An evicted type's plan can be rebuilt; validation is not skipped when the cache is full. Recursive preparation and concurrent compilation are guarded. Declare reusable schema classes instead of creating types per request, and keep per-request state out of shared rule objects. The fast path retains native conversion; detailed error collection is reserved for rejected input. This optimization does not remove the CPU, memory or I/O cost of a rule.
