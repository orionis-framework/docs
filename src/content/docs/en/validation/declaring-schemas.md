---
title: "Declaring schemas and converting data"
description: "Declare typed fields, control requiredness and coercion, and run complete schema examples without a server."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


A schema describes the data your application accepts. It is a Python class based on `msgspec.Struct`, not a database table or a Pydantic model. Define the type of each field, attach constraints or rules where needed, and pass untrusted values through the asynchronous validator.

Declare or extend application schemas and receive them in the [existing controller](/en/validation#validate-the-body-in-an-existing-controller). Self-contained commands are optional checks using synthetic values; declaring a class requires no model, database or prior generator run.

## Declare fields

The following application command declares several schemas and checks their behavior. Save it as `app/console/commands/docs_try_schema_declarations_command.py`; it does not use or overwrite the generated file.

```python
"""Exercise schema declarations without an HTTP server."""

from datetime import datetime
from decimal import Decimal
import msgspec
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThanOrEqual, MaxLength, MinLength
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import (
    Alias,
    AnyOf,
    Choice,
    Constant,
    Field,
    Nullable,
    Static,
)
from orionis.schemas.metadata import Description, Examples, Message, Title
from orionis.schemas.rules import Email
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


MAX_NAME: Constant[int] = 80
Identifier: Alias = AnyOf[int, str]


class Profile(Schema, forbid_unknown_fields=True):
    """Declare the accepted profile fields and optional defaults."""

    name: Field[
        str,
        MinLength(2),
        MaxLength(MAX_NAME),
        Title("Name"),
        Description("Public name."),
        Examples(["Ada"]),
    ]
    email: Field[str, Email()]
    age: Field[int, Message("Age must be an integer."), GreaterThanOrEqual(18)]
    nickname: Nullable[str] = None
    newsletter: bool = False


class Presence(Schema):
    """Separate required nullable values from omitted fields."""

    required_nullable: Nullable[str]
    optional_nullable: Nullable[str] = None
    optional_name: str = "Guest"


class Aliases(Schema):
    """Combine the supported aliases without adding payload class attributes."""

    identifier: Identifier
    # Choice is the public alias of typing.Literal, so these strings are values.
    priority: Choice["low", "normal", "high"] = "normal"  # noqa: F821
    label: Nullable[str] = None
    version: Static[int] = 1


class ExportRecord(Schema, rename="camel"):
    """Keep Python names and native leaf values distinct from wire encoding."""

    occurred_at: datetime
    amount: Decimal
    tags: tuple[str, ...] = ()


async def main() -> None:
    """Verify accepted values, strict types, defaults and serialization.

    Returns
    -------
    None
        Print deterministic checks without creating an account.
    """
    profile = await Validator.validate(
        {"name": "Ada", "email": "ada@example.com", "age": 36},
        Profile,
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"defaults={profile.nickname is None and profile.newsletter is False}")  # noqa: T201
    for label, payload, target in (
        (
            "strict_integer",
            {"name": "Ada", "email": "ada@example.com", "age": "36"},
            Profile,
        ),
        (
            "unknown_field",
            {"name": "Ada", "email": "ada@example.com", "age": 36, "admin": True},
            Profile,
        ),
        ("required_nullable", {}, Presence),
    ):
        try:
            await Validator.validate(payload, target)
        except ValidationException:
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{label}=rejected")  # noqa: T201
        else:
            message = f"{label} was accepted"
            raise AssertionError(message)
    presence = await Validator.validate({"required_nullable": None}, Presence)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"nullable_default={presence.optional_name == 'Guest'}")  # noqa: T201
    aliases = await Validator.validate({"identifier": 42}, Aliases)
    # Print only synthetic demonstration results through the CLI output stream.
    print(  # noqa: T201
        f"aliases={aliases.priority == 'normal' and 'version' not in aliases.toDict()}",
    )
    unchecked = Profile(name="x", email="invalid", age=0)
    try:
        await Validator.validate(unchecked, Profile)
    except ValidationException:
        # Print only synthetic demonstration results through the CLI output stream.
        print("constructor_is_not_validation=True")  # noqa: T201
    record = await Validator.validate(
        {"occurredAt": "2026-01-01T00:00:00Z", "amount": "12.50"},
        ExportRecord,
    )
    exported = record.toDict()
    # Print only synthetic demonstration results through the CLI output stream.
    result_native_leaves = isinstance(exported["occurred_at"], datetime) and isinstance(
        exported["amount"], Decimal,
    )
    print(  # noqa: T201
        (f"native_leaves={result_native_leaves}"),
    )
    # Print only synthetic demonstration results through the CLI output stream.
    result_wire_names = "occurredAt" in msgspec.json.decode(msgspec.json.encode(record))
    print(  # noqa: T201
        (f"wire_names={result_wire_names}"),
    )


class DocsTrySchemaDeclarationsCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-declarations"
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
uv run orionis docs:try-schema-declarations
```

Expected output:

```text
defaults=True
strict_integer=rejected
unknown_field=rejected
required_nullable=rejected
nullable_default=True
aliases=True
constructor_is_not_validation=True
native_leaves=True
wire_names=True
```

`Profile` requires a name of 2–80 characters, a valid email and an integer age of at least 18. Omitted `nickname` and `newsletter` use their defaults. `forbid_unknown_fields=True` rejects the extra `admin` key. Unknown keys are normally ignored when that class option is absent; ignoring a key does not authorize an operation or make it an available schema attribute.

The constructor deliberately accepts the unchecked profile in the script: direct construction, assignment and `toDict()` do not run the validator. Use the instance returned by `await Validator.validate(data, Profile)`. The second argument is the **class**, not a constructed instance. `Schema` from `orionis.schemas` declares fields; the separate utility aliased as `Validator` executes validation.

### Required, nullable and defaulted fields

| Declaration | May be omitted? | Accepts None? |
| --- | --- | --- |
| `value: str` | No | No |
| `value: str | None` | No | Yes |
| `value: str | None = None` | Yes | Yes |
| `value: str = "Guest"` | Yes | No |

Required fields precede defaulted fields in these declarations. Use `msgspec.field(default_factory=list)` for a fresh mutable default when needed, and choose defaults satisfying the declared contract. Nullable does not mean optional in the request, and `NoEmpty()` does not replace a required-field declaration.

## Types, constraints, rules and metadata

### Types and aliases

`orionis.schemas.fields` exposes seven standard typing aliases. The complete script above demonstrates all seven; they are not alternative validator APIs.

| Alias | Standard equivalent | Meaning |
| --- | --- | --- |
| `Field` | `typing.Annotated` | Add metadata to a type. |
| `Choice` | `typing.Literal` | Accept one of the declared literal values. |
| `Nullable` | `typing.Optional` | Permit `None` while retaining requiredness unless a default is supplied. |
| `AnyOf` | `typing.Union` | Permit supported alternative types. |
| `Constant` | `typing.Final` | Express module-level constant intent to typing tools. |
| `Alias` | `typing.TypeAlias` | Name a reusable type expression. |
| `Static` | `typing.ClassVar` | Declare a class attribute excluded from payload fields. |

#### Field

Use `name: Field[str, MinLength(2)]`; it is not `Field(default=...)`. Put a default after the annotation using normal Python syntax.

```python
class ExampleInput(Schema):
    name: Field[str, MinLength(2)]


record = await Validator.validate({"name": "Ada"}, ExampleInput)
print(record.name)
```

#### Choice

`Choice["low", "normal", "high"]` restricts values. A default of `"normal"` separately permits omission.

```python
class ExampleInput(Schema):
    priority: Choice["low", "normal", "high"] = "normal"


record = await Validator.validate({}, ExampleInput)
print(record.priority)
```

#### Nullable

`Nullable[str]` and `str | None` express the same accepted types. Add `= None` when omission is allowed.

```python
class ExampleInput(Schema):
    nickname: Nullable[str] = None


record = await Validator.validate({}, ExampleInput)
print(record.nickname)
```

#### AnyOf

`AnyOf[int, str]` preserves either supported type. Union combinations must be supported by `msgspec`; combinations such as `AnyOf[str, bytes]` are ambiguous and unsupported.

```python
class ExampleInput(Schema):
    identifier: AnyOf[int, str]


record = await Validator.validate({"identifier": "SN-8"}, ExampleInput)
print(record.identifier)
```

#### Constant

`MAX_NAME: Constant[int] = 80` is a module constant declaration, not a literal-value constraint or a runtime assignment guard. Use `Choice` to restrict input values.

```python
MAX_NAME: Constant[int] = 80

class ExampleInput(Schema):
    name: Field[str, MaxLength(MAX_NAME)]


record = await Validator.validate({"name": "Ada"}, ExampleInput)
print(record.name)
```

#### Alias

`Identifier: Alias = AnyOf[int, str]` names a reusable annotation. It does not create another conversion phase.

```python
Identifier: Alias = AnyOf[int, str]

class ExampleInput(Schema):
    identifier: Identifier


record = await Validator.validate({"identifier": 23}, ExampleInput)
print(record.identifier)
```

#### Static

`version: Static[int] = 1` is class configuration, so it is absent from `Aliases.toDict()` and from accepted payload fields.

```python
class ExampleInput(Schema):
    version: Static[int] = 1
    name: str


record = await Validator.validate({"name": "Ada"}, ExampleInput)
print(record.toDict())
```

### Structural constraints

Native bounds such as `GreaterThan`, `MinLength`, `Pattern` and timezone constraints compile during class declaration. Duplicate, contradictory or incompatible metadata can fail there: fix the declaration rather than treating it as client input. `Pattern` searches for a match; anchor its expression if the complete string must match.

Structural constraints can annotate supported collection items and nullable branches, for example `list[Field[int, GreaterThanOrEqual(1)]]` or `Nullable[Field[int, GreaterThanOrEqual(1)]]`. Executable rules inside an item or union branch are rejected. For per-item email checks, use a child schema with `email: Field[str, Email()]` and a list of that child, as in the next script.

### Rules

Rules run after values have compatible types, including on child schemas in collections. Declare `Field[str | None, Email()]` at field level if the rule must receive an allowed null value; the selected rule decides what null means. Do not place `Email()` directly in a collection-item annotation. See [custom application rules](/en/validation/application-rules).

### Documentation metadata and messages

`Title`, `Description` and `Examples` describe generated schema documentation; they do not enforce allowed values. `ExtraJsonSchema` adds properties for schema consumers and `Extra` carries application metadata. They do not make Python rules run in a JSON Schema client. `Message` customizes a **type mismatch**; set `message=` on a particular constraint or rule for its own error. It does not replace missing-field messages or every error on that field.

<a id="schema-consumers"></a>

**Check the target consumer before sharing a type.** A contract compiler checks each `ExtraJsonSchema` addition. A restriction must match the native constraint, including its value and type. For instance, adding `{"const": "only"}` to an unconstrained `str` can fail during compilation because the type accepts other values. Declare restrictions in the type or its native constraints. Arbitrary `$ref` values are rejected.

The [MCP transport](/en/mcp/http-and-clients#mirrored-region) recognizes `x-mcp-header`. The HTTP schema projection used for [OpenAPI](/en/openapi) rejects this extension. Share the underlying value type and keep transport metadata on the MCP input field.

Python 3.14 native deferred annotations, `from __future__ import annotations` and supported explicit annotation mappings are supported. Keep referenced types and metadata available when the declaration resolves them; an import hidden only under `TYPE_CHECKING` may be unavailable at runtime.

The examples use native annotations. With `from __future__ import annotations`, use the canonical `typing.ClassVar` spelling for class-only attributes instead of its `Static` alias: in the current implementation a stringized `Static[int]` can be mistaken for a payload field and fail conversion. This does not prevent ordinary string annotations from compiling constraints and rules.

<a id="field-coercion"></a>

## Convert marked fields with Coerce

Validation is strict unless a field or a containing schema/collection opts in with `Coerce()` from `orionis.schemas.metadata`. The marker follows native non-strict conversion formats, not arbitrary Python constructors. It prepares values before constraints and rules, leaves invalid values as errors, and does not mutate submitted containers.

Save this complete script as `app/console/commands/docs_try_schema_coercion_command.py`:

```python
"""Exercise explicitly marked input conversion and nested values."""

from copy import deepcopy
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThan, MinLength
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce
from orionis.schemas.rules import Email
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class QuantityInput(Schema):
    """Coerce quantity while leaving the sibling boolean strict."""

    quantity: Field[int, Coerce(), GreaterThan(0)]
    newsletter: bool = False


class Contact(Schema):
    """Run an email rule on each child record."""

    email: Field[str, Email()]
    age: int


class Batch(Schema):
    """Extend marked collection conversion to descendant fields."""

    contacts: Field[list[Contact], Coerce(), MinLength(1)]
    strict_count: int


async def main() -> None:
    """Check conversion scope without mutating submitted containers.

    Returns
    -------
    None
        Print accepted conversion and rejected error codes.
    """
    source = {"quantity": "12"}
    result = await Validator.validate(source, QuantityInput)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"quantity={result.quantity}; original={source['quantity']!r}")  # noqa: T201
    for value in ("0", "abc", "1.5", "0012"):
        try:
            await Validator.validate({"quantity": value}, QuantityInput)
        except ValidationException as error:
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{value!r}={error.errors['quantity'][0]['rule']}")  # noqa: T201
        else:
            message = "Invalid quantity was accepted"
            raise AssertionError(message)
    try:
        await Validator.validate(
            {"quantity": "2", "newsletter": "false"},
            QuantityInput,
        )
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"unmarked_sibling={error.errors['newsletter'][0]['rule']}")  # noqa: T201
    source_batch = {
        "contacts": [{"email": "ada@example.com", "age": "36"}],
        "strict_count": 1,
    }
    snapshot = deepcopy(source_batch)
    batch = await Validator.validate(source_batch, Batch)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"nested={batch.contacts[0].age}; unchanged={source_batch == snapshot}")  # noqa: T201


class DocsTrySchemaCoercionCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-coercion"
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
uv run orionis docs:try-schema-coercion
```

```text
quantity=12; original='12'
'0'=gt
'abc'=type
'1.5'=type
'0012'=type
unmarked_sibling=type
nested=36; unchanged=True
```

`"0"` becomes integer zero and then fails the positive bound. Invalid numeric text is not truncated or replaced with zero. The unmarked `newsletter` sibling remains strict; adding a marker to `quantity` does not affect it.

### Nested values and marker scope

A marker on `contacts` extends to the child records' fields. A marker on `list[Field[int, Coerce()]]` affects its items. Dictionary keys remain strict, and unrelated siblings such as `strict_count` remain strict. Nullable values retain `None`; missing required values are not manufactured. Already compatible union branches retain their types.

Coercion requires the Orionis validation pipeline. Direct constructors and direct `msgspec.convert` do not activate the marker. Automatic HTTP output validation also applies the schema's markers: use a separate unmarked output schema when output must remain strict.

## Nested schemas and data access

The `Batch` script returns actual `Contact` instances, available as `batch.contacts[0].email`. Child rules also run in supported dictionaries, tuples, sets, frozensets, compatible unions and nested collections. A set's error indices represent traversal order, not a stable list position. Cross-field rules on a child receive that child's available fields.

`toDict()` recursively expands schemas and plain structs inside supported dictionaries, lists and tuples. It preserves Python field names, keys, list/tuple containers and native leaves such as `datetime` and `Decimal`; it is not a JSON serializer. The script's `ExportRecord` accepts the wire name `occurredAt`, while its dictionary uses `occurred_at`. Revalidating an existing instance uses its wire shape and includes defaults even when wire encoding omits default values. Do not assume its Python-name dictionary can be fed back unchanged to a renamed schema.

For a wire encoding, use the codec required by the transport, such as `msgspec.json.encode(record)`. Validate before encoding. Encoding by itself does not run Orionis rules.

## Other entry points

The package has no global schema configuration or schema environment variables. Each declaration owns its fields and conversion choices; rules using databases or the application clock consume those services' configuration. For automatic input/output validation and complete requests, continue with [HTTP controllers](/en/validation/controllers-and-http). For MCP, Realtime, WebSocket, commands and explicit validation, see [integrations](/en/validation/integrations). For grouped errors and revalidation, see [validation and errors](/en/validation/validation-and-errors).

<!-- Retain historical section links. -->
<a id="generated-structure"></a>
<a id="receive-the-schema-in-an-action"></a>
<a id="try-all-seven-aliases-without-an-http-server"></a>
<a id="constraints-on-elements-and-nullable-types"></a>
<a id="validation-during-the-request"></a>
<a id="asynchronous-execution"></a>
<a id="supported-conversions"></a>
<a id="rules-inside-collections"></a>
<a id="organization-and-next-steps"></a>

## Generate a schema with the CLI

Generate only a missing file. If the project already has a schema for that resource, retain its class, fields and controller integration.

```shell
uv run orionis make:http-schema profile
uv run orionis make:http-schema --help
```

The first command creates `app/http/schemas/profile_schema.py` with `ProfileSchema`. Its empty declaration is a starting point: add your fields. Existing files are preserved; there is no overwrite flag. The required positional `name` is the command's only specific argument.

| Name | Default file | Class |
| --- | --- | --- |
| `profile` | `app/http/schemas/profile_schema.py` | `ProfileSchema` |
| `user_schema` | `app/http/schemas/user_schema.py` | `UserSchema` |
| `UserSchema` | `app/http/schemas/userschema.py` | `UserSchema` |
| `admin/create_user` | `app/http/schemas/admin/create_user_schema.py` | `CreateUserSchema` |

The generator adds `Schema` when absent, lowercases filenames and directories, and joins underscore-separated words for the class name. It does not insert underscores into CamelCase. It uses the configured `app_http_schemas` path. Relative subdirectories are allowed; absolute paths, empty segments, `.` and `..` are rejected. Schemas created there can also be imported by commands, MCP tools and Realtime methods.
