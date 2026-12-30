---
title: "Constraints, metadata, and reference"
description: "Complete native constraint and rule reference: parameters, accepted types, examples, and verified considerations."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Use catalog declarations in schemas already validated by controllers or services. The interactive runner below is an optional check comparing accepted and rejected cases; types, rules and I/O prerequisites do not depend on creating that command.

## Reading the examples

This reference covers all **49 public names** exported by `orionis.schemas.constraints`: **10 structural constraints** and **39 executable rules**. The groups organize the catalog; they are not separate import modules. Each entry includes its declaration, accepted and rejected values, constructor options and failure code.

Start with the [current application and installed environment](/en/validation#validation-demo). The following runner needs no user model, database or HTTP server. `ActiveUrl` still uses the system resolver; the example's numeric loopback avoids a remote hostname lookup. Four upload rules need multipart objects, and `Unique` needs a booted SQL connection; those separate exercises appear below.

Use the configured application command directory. Assemble `app/console/commands/docs_try_constraint_command.py` in this order:

1. Copy the imports below.
2. Copy **one** schema block from the catalog, starting with `GreaterThanSchema`.
3. Append the runner below, changing `TARGET_SCHEMA` to the selected class name.

```python
"""Check one selected schema using synthetic JSON input."""

from orionis.console.base import BaseCommand

import json
import sys

from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.validator import Schema as Validator
```

Append this after your chosen schema:

```python
TARGET_SCHEMA: type[Schema] = GreaterThanSchema


async def main(data: object) -> int:
    """Validate decoded JSON without exposing the submitted contents.

    Parameters
    ----------
    data : object
        JSON input read before entering the asynchronous validation loop.

    Returns
    -------
    int
        Return zero for accepted input or one for validation errors.
    """
    try:
        await Validator.validate(data, TARGET_SCHEMA)
    except ValidationException as error:
        sys.stdout.write(json.dumps(error.error(), ensure_ascii=False) + "\n")
        return 1
    sys.stdout.write("VALID\n")
    return 0


class DocsTryConstraintCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-constraint"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        try:
            payload = json.loads(self.ask("JSON> "))
        except json.JSONDecodeError:
            sys.stdout.write("Invalid JSON syntax.\n")
            return 2
        return await main(payload)
```

The runner reads the synthetic JSON through the native `self.ask()` prompt. It remains a serial interactive command and does not create an event loop or a separate input worker.

Run it from the application root and paste one JSON object when prompted. These are synthetic examples: do not enter real passwords or secrets.

```shell
uv run orionis docs:try-constraint
```

With `GreaterThanSchema`, `{"value": 1}` prints `VALID` and exits with `0`. Run it again with `{"value": 0}`: it prints grouped errors containing rule `gt` and exits with `1`. Invalid JSON syntax exits with `2`. The runner does not echo accepted values. A validator does not produce an HTTP status; the HTTP adapter translates rejected input into its own response.

The examples are alternatives, not one file containing every controller or schema. Keep the schema's sibling fields: for example, `minimum`, `maximum`, `password`, `start` and `end` are required by their corresponding comparisons. The [HTTP chapter](/en/validation/controllers-and-http) shows input injection, output validation and API/WEB responses; [integrations](/en/validation/integrations) explains other entry points.

Every constructor accepts **keyword-only `message: str | None = None`**. It changes only that condition's failure text. Tables omit this common argument; `—` means there are no other options. Parameters without defaults are required; `*` marks keyword-only arguments. Variadic prefixes, suffixes, formats, forbidden values and MIME types require at least one value.

Type annotations remain necessary. Structural constraints compile into conversion checks; executable rules inspect converted values and do not transform them. Many text rules ignore non-string values, so declare `str` rather than assuming `Email()` supplies type validation. Nullable fields do not automatically skip every rule. Invalid/conflicting structural declarations raise during class creation; they are programming errors rather than rejected payloads.

### Asynchronous execution and nested schemas

All **39 executable rules** implement `async def enforce(...)`: validation always awaits their evaluation, including local checks without I/O. There is no synchronous rule variant or alternate `enforceAsync` method. An explicit [`Coerce()` marker](/en/validation/declaring-schemas#field-coercion) converts values before type and structural constraint checks; rules then run in declaration order without launching concurrent tasks per field. `ActiveUrl` awaits name resolution, `Unique` awaits the active connection's query, and rules that read files delegate that read to a worker thread.

A child schema's rules also run when it is held in lists, dictionary values, tuples, sets or frozensets supported by conversion, including nested and optional collections. No manual per-element validation is required. For example, if `ContactSchema.email` declares `Email()`, a `contacts: list[ContactSchema]` field checks every email and retains error paths such as `contacts[0].email`. The [error guide](/en/validation/validation-and-errors) explains paths and failure collection, including when another item could not be converted.

A rule unit test can call the predicate directly. In a controller the schema executor supplies the field and instance.

```python
from orionis.schemas.constraints import Lowercase, Uppercase

sample = "Orionis"
print(await Lowercase().enforce("slug", sample.lower(), None))  # True
print(await Uppercase().enforce("code", sample.upper(), None))  # True
```

## Numeric constraints

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `GreaterThan` | `gt` | An `int`/`float` strictly greater than the bound; equality fails. | `value: int \| float` | `value: Field[int, constraints.GreaterThan(0)]` |
| `GreaterThanOrEqual` | `ge` | An `int`/`float` greater than or equal to the bound. | `value: int \| float` | `value: Field[int, constraints.GreaterThanOrEqual(18)]` |
| `LessThan` | `lt` | An `int`/`float` strictly less than the bound; equality fails. | `value: int \| float` | `value: Field[float, constraints.LessThan(100)]` |
| `LessThanOrEqual` | `le` | An `int`/`float` less than or equal to the bound. | `value: int \| float` | `value: Field[int, constraints.LessThanOrEqual(100)]` |
| `MultipleOf` | `multiple_of` | An `int`/`float` divisible by a positive `value`. Use an integer divisor for an `int` field. | `value: int \| float` | `value: Field[int, constraints.MultipleOf(5)]` |

All five are structural constraints for `int` and `float`, rather than business rules applicable to arbitrary objects. These numeric metadata constraints do not support `Decimal`. `MultipleOf` requires a divisor greater than zero. Avoid incompatible bounds: do not combine `GreaterThan` with `GreaterThanOrEqual`, or `LessThan` with `LessThanOrEqual`, on the same field.

### GreaterThan

1 is greater than 0; 0 fails because equality is excluded.

```python
class GreaterThanSchema(Schema):
    """Validate inputs for ``GreaterThan``."""

    value: Field[int, constraints.GreaterThan(0)]
```

Accepted input:

```json
{"value": 1}
```

Rejected input:

```json
{"value": 0}
```

### GreaterThanOrEqual

18 meets the minimum; 17 is below it.

```python
class GreaterThanOrEqualSchema(Schema):
    """Validate inputs for ``GreaterThanOrEqual``."""

    value: Field[int, constraints.GreaterThanOrEqual(18)]
```

Accepted input:

```json
{"value": 18}
```

Rejected input:

```json
{"value": 17}
```

### LessThan

99.5 is below 100; 100.0 fails because equality is excluded.

```python
class LessThanSchema(Schema):
    """Validate inputs for ``LessThan``."""

    value: Field[float, constraints.LessThan(100)]
```

Accepted input:

```json
{"value": 99.5}
```

Rejected input:

```json
{"value": 100.0}
```

### LessThanOrEqual

100 is allowed; 101 exceeds the maximum.

```python
class LessThanOrEqualSchema(Schema):
    """Validate inputs for ``LessThanOrEqual``."""

    value: Field[int, constraints.LessThanOrEqual(100)]
```

Accepted input:

```json
{"value": 100}
```

Rejected input:

```json
{"value": 101}
```

### MultipleOf

15 is a multiple of 5; 12 is not.

```python
class MultipleOfSchema(Schema):
    """Validate inputs for ``MultipleOf``."""

    value: Field[int, constraints.MultipleOf(5)]
```

Accepted input:

```json
{"value": 15}
```

Rejected input:

```json
{"value": 12}
```


## Length and patterns

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `MinLength` | `min_length` | Inclusive minimum length for a `str`, `bytes` or collection; fewer characters, bytes or items fails. | `value: int` | `value: Field[str, constraints.MinLength(1)]` |
| `MaxLength` | `max_length` | Inclusive maximum length for a `str`, `bytes` or collection; exceeding the limit fails. | `value: int` | `value: Field[list[str], constraints.MaxLength(10)]` |
| `Pattern` | `pattern` | Searches a `str` for a regular-expression match; it does not require matching the entire text. | `regex: str` | `value: Field[str, constraints.Pattern(rr"\A[A-Z]{3}\Z")]` |

These are structural constraints. `MinLength` and `MaxLength` accept nonnegative bounds and apply to `str`, `bytes`, lists, variable-length tuples (`tuple[str, ...]`), sets, frozen sets and dictionaries. Fixed-length tuples such as `tuple[str, str]` do not support them. They count dictionary entries without independently validating their contents. `Pattern` applies only to `str`: use strict anchors such as `\A...\Z` when the entire text must match. A Python `$` anchor alone can also match before a final newline.

Each structural metadata type may appear only once per field. A minimum greater than its maximum, or a pattern attached to an incompatible type, is a definition/configuration error rather than an ordinary rejected input value.

### MinLength

Three characters meet the minimum of two; one does not.

```python
class MinLengthSchema(Schema):
    """Validate inputs for ``MinLength``."""

    value: Field[str, constraints.MinLength(2)]
```

Accepted input:

```json
{"value": "Ada"}
```

Rejected input:

```json
{"value": "A"}
```

### MaxLength

Two items meet the limit; three exceed it.

```python
class MaxLengthSchema(Schema):
    """Validate inputs for ``MaxLength``."""

    value: Field[list[str], constraints.MaxLength(2)]
```

Accepted input:

```json
{"value": ["api", "web"]}
```

Rejected input:

```json
{"value": ["api", "web", "console"]}
```

### Pattern

The anchors require three uppercase letters; the digit in AB1 fails.

```python
class PatternSchema(Schema):
    """Validate inputs for ``Pattern``."""

    value: Field[str, constraints.Pattern(r"\A[A-Z]{3}\Z")]
```

Accepted input:

```json
{"value": "ABC"}
```

Rejected input:

```json
{"value": "AB1"}
```


## Text content

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `Alpha` | `alpha` | A nonempty `str` containing Unicode letters and combining marks. With `ascii_only=True`, only ASCII letters. | `*, ascii_only: bool = False` | `value: Field[str, constraints.Alpha(ascii_only=True)]` |
| `Ascii` | `ascii` | A `str` containing only 7-bit ASCII characters; the empty string passes. | — | `value: Field[str, constraints.Ascii()]` |
| `Lowercase` | `lowercase` | A `str` equal to `value.lower()`. Digits, symbols and empty text pass; the value is not transformed. | — | `value: Field[str, constraints.Lowercase()]` |
| `Uppercase` | `uppercase` | A `str` equal to `value.upper()`. Uncased characters and empty text pass; the value is not transformed. | — | `value: Field[str, constraints.Uppercase()]` |
| `StartsWith` | `starts_with` | A `str` starting with at least one prefix; comparison is case-sensitive. | `*prefixes: str` | `value: Field[str, constraints.StartsWith("orionis-", "app-")]` |
| `EndsWith` | `ends_with` | A `str` ending with at least one suffix; comparison is case-sensitive. | `*suffixes: str` | `value: Field[str, constraints.EndsWith(".json", ".txt")]` |
| `DoesntStartWith` | `doesnt_start_with` | A `str` that starts with none of the forbidden prefixes. | `*prefixes: str` | `value: Field[str, constraints.DoesntStartWith("admin-", "root-")]` |
| `DoesntEndWith` | `doesnt_end_with` | A `str` that ends with none of the forbidden suffixes. | `*suffixes: str` | `value: Field[str, constraints.DoesntEndWith(".exe", ".bat")]` |
| `Encoding` | `encoding` | A `str` encodable with the selected codec; for files, bytes decodable with it. It does not convert the content. | `encoding: str = "utf-8"` | `value: Field[str, constraints.Encoding("ascii")]` |

Prefixes and suffixes are literals rather than regular expressions. Negative variants are also case-sensitive. An empty prefix or suffix follows Python's `str.startswith()`/`str.endswith()` semantics.

`Encoding()` defaults to `utf-8` and rejects an unknown codec name when constructed. For text, it checks representability in that codec rather than the original source encoding. For a file object, it attempts to decode the bytes returned by `read()`. Non-text values that are not file-like add no error. An unreadable file-like value fails; combine with `File()` when a nonempty upload is required.

### Alpha

With ascii_only=True, Ada passes and José fails because of é.

```python
class AlphaSchema(Schema):
    """Validate inputs for ``Alpha``."""

    value: Field[str, constraints.Alpha(ascii_only=True)]
```

Accepted input:

```json
{"value": "Ada"}
```

Rejected input:

```json
{"value": "José"}
```

### Ascii

Orionis contains only ASCII; café includes é.

```python
class AsciiSchema(Schema):
    """Validate inputs for ``Ascii``."""

    value: Field[str, constraints.Ascii()]
```

Accepted input:

```json
{"value": "Orionis"}
```

Rejected input:

```json
{"value": "café"}
```

### Lowercase

The lowercase form passes; uppercase O fails.

```python
class LowercaseSchema(Schema):
    """Validate inputs for ``Lowercase``."""

    value: Field[str, constraints.Lowercase()]
```

Accepted input:

```json
{"value": "orionis-1"}
```

Rejected input:

```json
{"value": "Orionis-1"}
```

### Uppercase

The uppercase form passes; lowercase letters fail.

```python
class UppercaseSchema(Schema):
    """Validate inputs for ``Uppercase``."""

    value: Field[str, constraints.Uppercase()]
```

Accepted input:

```json
{"value": "ORIONIS-1"}
```

Rejected input:

```json
{"value": "Orionis-1"}
```

### StartsWith

app-blog starts with an allowed prefix; blog-app does not.

```python
class StartsWithSchema(Schema):
    """Validate inputs for ``StartsWith``."""

    value: Field[str, constraints.StartsWith("orionis-", "app-")]
```

Accepted input:

```json
{"value": "app-blog"}
```

Rejected input:

```json
{"value": "blog-app"}
```

### EndsWith

The .json extension passes; .yaml is not an allowed suffix.

```python
class EndsWithSchema(Schema):
    """Validate inputs for ``EndsWith``."""

    value: Field[str, constraints.EndsWith(".json", ".txt")]
```

Accepted input:

```json
{"value": "settings.json"}
```

Rejected input:

```json
{"value": "settings.yaml"}
```

### DoesntStartWith

user-report passes; admin-report uses a forbidden prefix.

```python
class DoesntStartWithSchema(Schema):
    """Validate inputs for ``DoesntStartWith``."""

    value: Field[str, constraints.DoesntStartWith("admin-", "root-")]
```

Accepted input:

```json
{"value": "user-report"}
```

Rejected input:

```json
{"value": "admin-report"}
```

### DoesntEndWith

report.pdf passes; run.exe uses a forbidden suffix.

```python
class DoesntEndWithSchema(Schema):
    """Validate inputs for ``DoesntEndWith``."""

    value: Field[str, constraints.DoesntEndWith(".exe", ".bat")]
```

Accepted input:

```json
{"value": "report.pdf"}
```

Rejected input:

```json
{"value": "run.exe"}
```

### Encoding

cafe is representable in ASCII; café is not. The rule does not remove accents.

```python
class EncodingSchema(Schema):
    """Validate inputs for ``Encoding``."""

    value: Field[str, constraints.Encoding("ascii")]
```

Accepted input:

```json
{"value": "cafe"}
```

Rejected input:

```json
{"value": "café"}
```


## Formats and identifiers

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `Email` | `email` | A `str` matching a local ASCII email format, with a dotted domain, at most 254 characters and a local part up to 64. No DNS lookup. | — | `value: Field[str, constraints.Email()]` |
| `ActiveUrl` | `active_url` | A `str` with an extractable hostname that resolves through the system resolver. A missing host or resolution failure fails. | — | `value: Field[str, constraints.ActiveUrl()]` |
| `IpAddress` | `ip` | A `str` with an address in the selected family. Defaults to IPv4; `6` requires IPv6 and `None` allows either. | `version: int \| None = 4` | `value: Field[str, constraints.IpAddress(version=None)]` |
| `MacAddress` | `mac_address` | A `str` with six hexadecimal pairs separated by `:` or `-`, or three dotted groups of four hexadecimal digits. | — | `value: Field[str, constraints.MacAddress()]` |
| `Json` | `json` | A `str` containing syntactically valid JSON, including scalars. It does not convert the text into an object. | — | `value: Field[str, constraints.Json()]` |
| `Uuid` | `uuid` | A hexadecimal `str` in hyphenated `8-4-4-4-12` form. A specified version additionally checks its digit and the variant bits. | `version: int \| None = None` | `value: Field[str, constraints.Uuid(version=4)]` |
| `Ulid` | `ulid` | A 26-character `str` from the case-insensitive Crockford alphabet with a first character no greater than `7`. | — | `value: Field[str, constraints.Ulid()]` |

`Email` checks a specific email format: display names, quoted local parts and undotted domains are not accepted. It does not verify account existence or mail delivery.

`ActiveUrl` resolves the hostname; it does not send an HTTP request, require an HTTP/HTTPS scheme or check the remote application's response. Its result depends on resolver availability and connectivity. Validation before injection uses its asynchronous implementation, awaiting resolution through the event loop.

`IpAddress` accepts only `version=4`, `6` or `None`. `Uuid` allows selecting only `1`, `3`, `4`, `5`, `6`, `7`, `8` or `None`. With no version, `Uuid()` checks the hyphenated hexadecimal form without requiring specific version or variant bits. `Json`, `Uuid` and `Ulid` preserve a `str`; use the appropriate Python type when a different representation is required.

`Email`, `MacAddress`, `Uuid` and `Integer` require a complete match and reject a trailing newline. They do not strip whitespace or normalize the accepted value.

### Email

The dotted domain passes; the undotted domain fails.

```python
class EmailSchema(Schema):
    """Validate inputs for ``Email``."""

    value: Field[str, constraints.Email()]
```

Accepted input:

```json
{"value": "ada@example.com"}
```

Rejected input:

```json
{"value": "ada@localhost"}
```

### ActiveUrl

The resolver accepts numeric loopback without a running web server. The rejected value has no hostname. This rule does not perform an HTTP request, restrict schemes, check TLS or protect an outbound client from SSRF.

```python
class ActiveUrlSchema(Schema):
    """Validate inputs for ``ActiveUrl``."""

    value: Field[str, constraints.ActiveUrl()]
```

Accepted input:

```json
{"value": "https://127.0.0.1/"}
```

Rejected input:

```json
{"value": "not-a-url"}
```

### IpAddress

version=None allows IPv6; the second value is not a valid IP address.

```python
class IpAddressSchema(Schema):
    """Validate inputs for ``IpAddress``."""

    value: Field[str, constraints.IpAddress(version=None)]
```

Accepted input:

```json
{"value": "2001:db8::1"}
```

Rejected input:

```json
{"value": "999.1.1.1"}
```

### MacAddress

Six hexadecimal pairs pass; ZZ is not hexadecimal.

```python
class MacAddressSchema(Schema):
    """Validate inputs for ``MacAddress``."""

    value: Field[str, constraints.MacAddress()]
```

Accepted input:

```json
{"value": "00:1A:2B:3C:4D:5E"}
```

Rejected input:

```json
{"value": "00:1A:2B:3C:4D:ZZ"}
```

### Json

The first string contains valid JSON; the second is missing a value.

```python
class JsonSchema(Schema):
    """Validate inputs for ``Json``."""

    value: Field[str, constraints.Json()]
```

Accepted input:

```json
{"value": "{\"active\": true}"}
```

Rejected input:

```json
{"value": "{\"active\": }"}
```

### Uuid

The first identifier has version 4; the second has version 1.

```python
class UuidSchema(Schema):
    """Validate inputs for ``Uuid``."""

    value: Field[str, constraints.Uuid(version=4)]
```

Accepted input:

```json
{"value": "550e8400-e29b-41d4-a716-446655440000"}
```

Rejected input:

```json
{"value": "550e8400-e29b-11d4-a716-446655440000"}
```

### Ulid

The first value is in range; the second starts with 8 and exceeds it.

```python
class UlidSchema(Schema):
    """Validate inputs for ``Ulid``."""

    value: Field[str, constraints.Ulid()]
```

Accepted input:

```json
{"value": "01ARZ3NDEKTSV4RRFFQ69G5FAV"}
```

Rejected input:

```json
{"value": "81ARZ3NDEKTSV4RRFFQ69G5FAV"}
```


## Numeric representations

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `Integer` | `integer` | Accepts an `int` except `bool`, a `float` with no fractional part, or a digit `str` with an optional sign. It does not convert the value. | — | `value: Field[str, constraints.Integer()]` |
| `DecimalPlaces` | `decimal` | A finite `int`, `float`, `str` or `Decimal` with between `minimum` and `maximum` decimal places. Rejects `bool` and nonnumeric text. | `minimum: int, maximum: int \| None = None` | `value: Field[str, constraints.DecimalPlaces(2)]` |
| `MaxDigits` | `max_digits` | An `int` magnitude or signed decimal-digit `str` with at most `maximum` digits. Rejects `bool`, `float` and nondigit text. | `maximum: int` | `value: Field[int, constraints.MaxDigits(6)]` |

`Integer()` checks a representation rather than converting it to `int`. With a `str` annotation, `"+12"` remains text after validation.

`DecimalPlaces(minimum, maximum=None)` requires exactly `minimum` places when `maximum` is omitted. Bounds must be nonnegative and ordered. Counting uses `Decimal(str(value))`: text such as `"12.50"` retains two places, while a `float` may have already lost trailing zeros before reaching the rule. Infinity and `NaN` fail. Import `Decimal` from `decimal` when using that field type.

`MaxDigits` requires `maximum >= 1`. Text must contain decimal digits after an optional leading `+` or `-`; nondigit text, misplaced signs and a sign alone fail. Leading zeros count toward a string's limit. Integer values use their unsigned magnitude. The following declaration checks both the digit representation and its length:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class ReferenceSchema(Schema):
    """Validate inputs for ``Reference``."""

    reference: Field[str, constraints.MaxDigits(6)]
```

```python
from math import isfinite

value = float("nan")
print(isfinite(value))  # False
```

### Integer

The signed integer passes and remains a str; decimal text fails.

```python
class IntegerSchema(Schema):
    """Validate inputs for ``Integer``."""

    value: Field[str, constraints.Integer()]
```

Accepted input:

```json
{"value": "+12"}
```

Rejected input:

```json
{"value": "12.5"}
```

### DecimalPlaces

Omitting maximum requires exactly two decimal places.

```python
class DecimalPlacesSchema(Schema):
    """Validate inputs for ``DecimalPlaces``."""

    value: Field[str, constraints.DecimalPlaces(2)]
```

Accepted input:

```json
{"value": "12.50"}
```

Rejected input:

```json
{"value": "12.5"}
```

### MaxDigits

The sign does not count: -1234 passes and 12345 has five digits.

```python
class MaxDigitsSchema(Schema):
    """Validate inputs for ``MaxDigits``."""

    value: Field[int, constraints.MaxDigits(4)]
```

Accepted input:

```json
{"value": -1234}
```

Rejected input:

```json
{"value": 12345}
```


## Measures and field comparison

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `Between` | `between` | A measure within the inclusive bounds; below `minimum` or above `maximum` fails. | `minimum: float, maximum: float` | `value: Field[list[str], constraints.Between(1, 5)]` |
| `Size` | `size` | A measure exactly equal to a nonnegative `size`. | `size: float` | `value: Field[list[str], constraints.Size(3)]` |
| `GreaterThanOrEqualField` | `gte` | A measure greater than or equal to the named sibling field's measure. An unmeasurable operand adds no error. | `other_field: str` | `value: Field[int, constraints.GreaterThanOrEqualField("minimum")]` |
| `LessThanOrEqualField` | `lte` | A measure less than or equal to the named sibling field's measure. An unmeasurable operand adds no error. | `other_field: str` | `value: Field[int, constraints.LessThanOrEqualField("maximum")]` |

These four rules share the same measure:

- `int`, `float` and `Decimal`: their numeric value, without taking its absolute value; `bool` has no measure.
- Text and other sized objects: `len(value)`.
- File objects: `size / 1024`, in KiB, when `size` is an integer.

An unavailable measure skips the comparison. A numeric **NaN** has a measure but cannot be ordered. For `GreaterThanOrEqualField` and `LessThanOrEqualField`, either operand being `float("nan")`, `Decimal("NaN")` or `Decimal("sNaN")` makes the comparison fail validation, even with decimal traps enabled. Test these inputs directly in Python without sending them in JSON.

An unmeasurable value adds no failure for these rules; the type annotation remains necessary. `Between` requires `minimum <= maximum` and includes both endpoints. Field comparison references are schema attribute names rather than dotted paths or literal bounds:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class RangeSchema(Schema):
    """Validate inputs for ``Range``."""

    minimum: int
    maximum: int
    value: Field[
        int,
        constraints.GreaterThanOrEqualField("minimum"),
        constraints.LessThanOrEqualField("maximum"),
    ]
```

Comparison uses the measures of both fields; text is compared by length rather than alphabetical order. Separately ensure the referenced fields are required and appropriately typed.

### Between

Two items are between 1 and 3; an empty list is below the minimum.

```python
class BetweenSchema(Schema):
    """Validate inputs for ``Between``."""

    value: Field[list[str], constraints.Between(1, 3)]
```

Accepted input:

```json
{"value": ["api", "web"]}
```

Rejected input:

```json
{"value": []}
```

### Size

Exactly two items are required.

```python
class SizeSchema(Schema):
    """Validate inputs for ``Size``."""

    value: Field[list[str], constraints.Size(2)]
```

Accepted input:

```json
{"value": ["api", "web"]}
```

Rejected input:

```json
{"value": ["api"]}
```

### GreaterThanOrEqualField

The value field is compared against the minimum attribute, whose value is 10.

```python
class GreaterThanOrEqualFieldSchema(Schema):
    """Validate inputs for ``GreaterThanOrEqualField``."""

    minimum: int
    value: Field[int, constraints.GreaterThanOrEqualField("minimum")]
```

Accepted input:

```json
{"minimum": 10, "value": 10}
```

Rejected input:

```json
{"minimum": 10, "value": 9}
```

### LessThanOrEqualField

The value field is compared against the maximum attribute, whose value is 10.

```python
class LessThanOrEqualFieldSchema(Schema):
    """Validate inputs for ``LessThanOrEqualField``."""

    maximum: int
    value: Field[int, constraints.LessThanOrEqualField("maximum")]
```

Accepted input:

```json
{"maximum": 10, "value": 10}
```

Rejected input:

```json
{"maximum": 10, "value": 11}
```


## Dates, times and timezones

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `TimezoneAware` | `tz_aware` | A `datetime` or `time` field carrying timezone information. A timezone-naive value fails. | — | `value: Field[datetime, constraints.TimezoneAware()]` |
| `TimezoneNaive` | `tz_naive` | A `datetime` or `time` field without timezone information. A timezone-aware value fails. | — | `value: Field[datetime, constraints.TimezoneNaive()]` |
| `After` | `after` | A date strictly after the reference. Equality fails. | `reference: object = None` | `value: Field[date, constraints.After("2025-01-01")]` |
| `AfterOrEqual` | `after_or_equal` | A date on or after the reference. | `reference: object = None` | `value: Field[date, constraints.AfterOrEqual("start")]` |
| `Before` | `before` | A date strictly before the reference. Equality fails. | `reference: object = None` | `value: Field[date, constraints.Before("2030-01-01")]` |
| `BeforeOrEqual` | `before_or_equal` | A date on or before the reference. | `reference: object = None` | `value: Field[date, constraints.BeforeOrEqual("end")]` |
| `DateFormat` | `date_format` | A `str` parseable with at least one format accepted by the `DateTime` facade. If none works, it fails. | `*formats: str` | `value: Field[str, constraints.DateFormat("YYYY-MM-DD", "DD/MM/YYYY")]` |

`TimezoneAware` and `TimezoneNaive` are mutually exclusive structural constraints for `datetime` and `time`, rather than `date`.

`After`, `AfterOrEqual`, `Before` and `BeforeOrEqual` accept `date`, `datetime` or text parseable by `DateTime`. Their `reference` may be one of those values or a sibling field name. An existing non-`None` sibling attribute takes precedence over parsing the text as a date. `None` compares against the current moment. The strings `now`, `today`, `tomorrow` and `yesterday` are recognized; the last three mean the start of the corresponding day.

These four rules reject unparseable text and unresolvable references. Other values that cannot represent a date are left to type validation. A calendar date means midnight in `app.timezone`. A datetime without an offset uses the same zone. Comparisons use UTC instants. For example, `01:30-05:00` occurs an hour after `01:30-04:00` on the same date. Prefer a `date`/`datetime` annotation, or add `DateFormat` when retaining text. `DateFormat` uses `DateTime` tokens such as `YYYY-MM-DD`, **not** `strptime` directives such as `%Y-%m-%d`.

```python
from datetime import date
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class BookingSchema(Schema):
    """Validate inputs for ``Booking``."""

    start: date
    end: Field[date, constraints.AfterOrEqual("start")]
```

### TimezoneAware

The Z suffix converts to an aware datetime; the other value has no timezone.

```python
from datetime import datetime


class TimezoneAwareSchema(Schema):
    """Validate inputs for ``TimezoneAware``."""

    value: Field[datetime, constraints.TimezoneAware()]
```

Accepted input:

```json
{"value": "2030-06-01T12:00:00Z"}
```

Rejected input:

```json
{"value": "2030-06-01T12:00:00"}
```

### TimezoneNaive

The timezone-naive datetime passes; the Z suffix fails this constraint.

```python
from datetime import datetime


class TimezoneNaiveSchema(Schema):
    """Validate inputs for ``TimezoneNaive``."""

    value: Field[datetime, constraints.TimezoneNaive()]
```

Accepted input:

```json
{"value": "2030-06-01T12:00:00"}
```

Rejected input:

```json
{"value": "2030-06-01T12:00:00Z"}
```

### After

The following day passes; equality fails.

```python
from datetime import date


class AfterSchema(Schema):
    """Validate inputs for ``After``."""

    value: Field[date, constraints.After("2025-01-01")]
```

Accepted input:

```json
{"value": "2025-01-02"}
```

Rejected input:

```json
{"value": "2025-01-01"}
```

### AfterOrEqual

Equality with start passes; an earlier day fails.

```python
from datetime import date


class AfterOrEqualSchema(Schema):
    """Validate inputs for ``AfterOrEqual``."""

    start: date
    value: Field[date, constraints.AfterOrEqual("start")]
```

Accepted input:

```json
{"start": "2025-01-01", "value": "2025-01-01"}
```

Rejected input:

```json
{"start": "2025-01-01", "value": "2024-12-31"}
```

### Before

The preceding day passes; equality fails.

```python
from datetime import date


class BeforeSchema(Schema):
    """Validate inputs for ``Before``."""

    value: Field[date, constraints.Before("2030-01-01")]
```

Accepted input:

```json
{"value": "2029-12-31"}
```

Rejected input:

```json
{"value": "2030-01-01"}
```

### BeforeOrEqual

Equality with end passes; a later day fails.

```python
from datetime import date


class BeforeOrEqualSchema(Schema):
    """Validate inputs for ``BeforeOrEqual``."""

    end: date
    value: Field[date, constraints.BeforeOrEqual("end")]
```

Accepted input:

```json
{"end": "2030-01-01", "value": "2030-01-01"}
```

Rejected input:

```json
{"end": "2030-01-01", "value": "2030-01-02"}
```

### DateFormat

The second format accepts day/month/year; the hyphens match neither format.

```python
class DateFormatSchema(Schema):
    """Validate inputs for ``DateFormat``."""

    value: Field[str, constraints.DateFormat("YYYY-MM-DD", "DD/MM/YYYY")]
```

Accepted input:

```json
{"value": "19/10/2026"}
```

Rejected input:

```json
{"value": "19-10-2026"}
```


<a id="empty-and-no-empty"></a>

## Empty and non-empty values

These rules share one emptiness definition and are exact opposites. The full [emptiness guide](/en/validation/application-rules#empty-and-no-empty) explains whitespace, numeric zeros, collections, uploads, missing fields, and coercion.

| Rule | Condition and types | Additional parameters | Example field | Failure code |
| --- | --- | --- | --- | --- |
| `Empty` | `empty` | Accepts `None`, whitespace-only or empty strings, numeric zero, `False`, zero-length values, and zero-byte uploads. | — | `value: Field[str \| None, constraints.Empty()]` | `empty` |
| `NoEmpty` | `no_empty` | Rejects exactly the values accepted by `Empty`. | — | `value: Field[str, constraints.NoEmpty()]` | `no_empty` |

Both accept the shared `message=` argument. They do not trim text, inspect collection elements recursively, read file contents, or consume unsized iterators. Types and required fields still apply: a missing required field produces `missing`, and an incompatible type produces `type` before either rule can inspect it.

### Empty

The nullable field accepts `null` and whitespace-only strings. Non-empty text fails with `empty` and the custom message.

```python
class EmptySchema(Schema):
    """Validate inputs for ``Empty``."""

    value: Field[str | None, constraints.Empty(message="Leave this field empty.")]
```

Accepted input (), with whitespace preserved:

```json
{"value": "   "}
```

Rejected input:

```json
{"value": "text"}
```

### NoEmpty

The string `"0"` is present. A whitespace-only string fails with `no_empty` and the custom message.

```python
class NoEmptySchema(Schema):
    """Validate inputs for ``NoEmpty``."""

    value: Field[str, constraints.NoEmpty(message="Provide a value.")]
```

Accepted input:

```json
{"value": "0"}
```

Rejected input:

```json
{"value": "   "}
```

## Acceptance, values and passwords

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `Accepted` | `accepted` | Accepts `True`, integer `1`, or case-insensitive `yes`, `on`, `1`, `true` strings. Whitespace is not stripped. | — | `value: Field[bool, constraints.Accepted()]` |
| `Different` | `different` | The value must differ from every supplied literal, using Python comparison. | `*values: object` | `value: Field[str, constraints.Different("admin", "root")]` |
| `StrongPassword` | `strong_password` | A `str` of at least 8 characters with an ASCII uppercase letter, lowercase letter and digit. Symbols are not required. | — | `value: Field[str, constraints.StrongPassword()]` |
| `ConfirmPassword` | `confirm_password` | A value equal to the sibling `other_field`; place it on the confirmation field. A missing sibling adds no error. | `other_field: str = "password"` | `value: Field[str, constraints.ConfirmPassword()]` |

`Accepted` does not convert accepted representations into booleans. The field type determines which representations can reach the rule. `Different("password")` forbids that literal text rather than referencing a field.

`ConfirmPassword` reads the selected sibling attribute; an empty `other_field` raises a construction error. It neither adds the password field nor encrypts its contents. Declare that field and validate its strength separately:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class PasswordSchema(Schema):
    """Validate inputs for ``Password``."""

    password: Field[str, constraints.StrongPassword()]
    password_confirmation: Field[str, constraints.ConfirmPassword()]
```

### Accepted

Explicit acceptance passes; False fails.

```python
class AcceptedSchema(Schema):
    """Validate inputs for ``Accepted``."""

    value: Field[bool, constraints.Accepted()]
```

Accepted input:

```json
{"value": true}
```

Rejected input:

```json
{"value": false}
```

### Different

reader differs from both literal values; admin is forbidden.

```python
class DifferentSchema(Schema):
    """Validate inputs for ``Different``."""

    value: Field[str, constraints.Different("admin", "root")]
```

Accepted input:

```json
{"value": "reader"}
```

Rejected input:

```json
{"value": "admin"}
```

### StrongPassword

The first contains uppercase, lowercase and digits; the second has no uppercase letter.

```python
class StrongPasswordSchema(Schema):
    """Validate inputs for ``StrongPassword``."""

    value: Field[str, constraints.StrongPassword()]
```

Accepted input:

```json
{"value": "Orionis123"}
```

Rejected input:

```json
{"value": "orionis123"}
```

### ConfirmPassword

The confirmation must exactly match password.

```python
class ConfirmPasswordSchema(Schema):
    """Validate inputs for ``ConfirmPassword``."""

    password: str
    value: Field[str, constraints.ConfirmPassword()]
```

Accepted input:

```json
{"password": "Orionis123", "value": "Orionis123"}
```

Rejected input:

```json
{"password": "Orionis123", "value": "Other123"}
```


## Files and images

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `File` | `file` | An object with `read`, `size`, `filename` attributes and an integer `size` greater than zero. Empty files fail. | — | `value: Field[object, constraints.File()]` |
| `Image` | `image` | A file whose `read()` returns bytes with a recognizable PNG, JPEG, GIF, BMP or WebP header. | — | `value: Field[object, constraints.Image()]` |
| `MimeTypes` | `mimetypes` | A file whose declared `content_type` matches an allowed MIME type or prefix. | `*mime_types: str` | `value: Field[object, constraints.MimeTypes("image/png", "image/jpeg")]` |
| `Dimensions` | `dimensions` | A recognizable image with nonzero width and height satisfying every configured bound and ratio. | `*; see signature below` | `value: Field[object, constraints.Dimensions(min_width=100, max_width=1600)]` |

### File objects and the scope of these checks

These rules expect objects exposing `read`, `size` and `filename`; they do not accept a local path or download a URL. `File` checks those attributes and a positive size without reading the contents. `Image`, `Dimensions` and `Encoding` require a synchronous callable `read()` returning `bytes`. Internally they await `asyncio.to_thread(read)` to avoid blocking the event loop during that read; they do not await an `async def read()`. An `OSError` or a result other than `bytes` means content is unavailable. In that case `Image`, `Dimensions` and `Encoding` fail. The owner must keep the borrowed upload open until the awaited read finishes, including cancellation cleanup. Reading may change the object's position when its implementation does not restore it.

`Image` and `Dimensions` inspect headers without decoding the entire image or depending on Pillow. Recognized formats are PNG, JPEG, GIF, BMP and WebP; a filename extension or correct MIME type alone does not satisfy their check. `MimeTypes` checks only the declared `content_type`: it strips parameters such as `; charset=...`, normalizes case and surrounding whitespace, and accepts a wildcard subtype such as `image/*`. It does not detect MIME from content.

```python
from io import BytesIO
import asyncio

with BytesIO(b"sample") as upload:
    data = await asyncio.to_thread(lambda: upload.read())
    print(data.decode("utf-8"))  # sample
```

### `Dimensions` parameters

All parameters are optional and keyword-only:

```text
Dimensions(
    *,
    min_width: int | None = None,
    max_width: int | None = None,
    min_height: int | None = None,
    max_height: int | None = None,
    width: int | None = None,
    height: int | None = None,
    ratio: float | str | None = None,
    min_ratio: float | str | None = None,
    max_ratio: float | str | None = None,
    message: str | None = None,
)
```

`width` and `height` require exact pixel dimensions. `min_*` and `max_*` bounds are inclusive. `ratio`, `min_ratio` and `max_ratio` express width/height and accept numbers or strings such as `"3/2"`. An exact ratio allows a difference of `1 / max(width, height)`; ratio bounds compare directly. Every configured condition must pass. A malformed ratio or zero denominator raises `ValueError` when constructing the rule.

Combine the checks needed for an already received object:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class AvatarSchema(Schema):
    """Validate inputs for ``Avatar``."""

    avatar: Field[
        object,
        constraints.File(),
        constraints.Image(),
        constraints.MimeTypes("image/png", "image/jpeg"),
        constraints.Dimensions(min_width=100, max_width=1600, ratio="1/1"),
        constraints.Between(1, 2048),
    ]
```

`object` preserves the file object and leaves checks to the rules. `Between(1, 2048)` requires between 1 and 2048 KiB, rather than pixels or bytes. This schema does not itself process multipart data: it receives objects supplied by the [request and upload system](/en/http/requests).

```python
width, height = 640, 480
tolerance = 1 / max(width, height)
print(tolerance)  # 0.0015625
```

### Testing files through a request

The four schemas below describe received file objects, not JSON filenames. To try them over HTTP, create `app/http/controllers/upload_rule_controller.py` with this complete first example:

```python
"""Validate a received upload without serializing its contents."""

from orionis.http import JSONResponse
from orionis.http.base import BaseController
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class FileSchema(Schema):
    """Require a nonempty uploaded file."""

    value: Field[object, constraints.File()]


class UploadRuleController(BaseController):
    """Accept a file only after its schema rules pass."""

    async def __call__(self, payload: FileSchema) -> JSONResponse:
        """Return a public acknowledgement for a validated upload.

        Parameters
        ----------
        payload : FileSchema
            Received file validated before the action executes.

        Returns
        -------
        JSONResponse
            Acknowledge acceptance without returning file contents.
        """
        return JSONResponse({"accepted": True})
```

Register it in your existing `routes/api.py`; retain its bootstrap registration:

```python
"""Register the local upload-validation demonstration."""

from app.http.controllers.upload_rule_controller import UploadRuleController
from orionis.support.facades import Route


Route.post("/validation/upload", UploadRuleController)
```

Optionally check uploads against the current application server and origin. The explicit registered path is **`POST /validation/upload`**; replace the sample origin `http://127.0.0.1:8000` in the curl commands with that existing origin. For `Image`, `MimeTypes` or `Dimensions`, replace only `FileSchema` with the selected schema declaration below and change the handler's `payload` annotation to that class. The controller and route stay the same. Registering a file as `api=` selects its middleware category; it does not add `/api` to its paths. Add a prefix explicitly if your application needs one.

Create the named fixtures before each request: any nonempty local file as `notes.txt`, a genuine raster image as `avatar.png`, an 800×800 image as `square-800.png`, and an 800×400 image as `wide-800x400.png`. Run curl from their directory (on Windows PowerShell, use `curl.exe` if `curl` resolves to another command). curl generates the multipart boundary: do not supply the request `Content-Type` header manually. The parser creates and owns the upload before schema validation; the rules borrow it and never close or persist it. Copy/save content you need within the request lifetime; follow [file ownership](/en/http/requests).

Accepted requests return `200` with `{"accepted": true}`; rejected requests return the API `422` response before the action runs. Other middleware or transport limits can reject a request earlier. These checks do not scan for malware or prove a full image can be decoded. Header recognition and declared MIME checks are separate conditions.



### File

A nonempty file is accepted; a text field in its place fails.

```python
class FileSchema(Schema):
    """Validate inputs for ``File``."""

    value: Field[object, constraints.File()]
```

Valid request (200):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@document.pdf;type=application/pdf"
```

Invalid request (422):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=not-a-file"
```


### Image

Use a real PNG as avatar.png and text as notes.txt. The PNG header passes; declaring image/png for text does not make it an image.

```python
class ImageSchema(Schema):
    """Validate inputs for ``Image``."""

    value: Field[object, constraints.Image()]
```

Valid request (200):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@avatar.png;type=image/png"
```

Invalid request (422):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@notes.txt;type=image/png"
```


### MimeTypes

The same file passes with declared MIME image/png and fails with text/plain. This rule checks the declared MIME, rather than the bytes.

```python
class MimeTypesSchema(Schema):
    """Validate inputs for ``MimeTypes``."""

    value: Field[object, constraints.MimeTypes("image/png", "image/jpeg")]
```

Valid request (200):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@avatar.png;type=image/png"
```

Invalid request (422):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@avatar.png;type=text/plain"
```


### Dimensions

Use a real 800×800 image as square-800.png and an 800×400 image as wide-800x400.png. The first meets the dimensions and ratio; the second fails.

```python
class DimensionsSchema(Schema):
    """Validate inputs for ``Dimensions``."""

    value: Field[object, constraints.Dimensions(width=800, height=800, ratio="1/1")]
```

Valid request (200):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@square-800.png;type=image/png"
```

Invalid request (422):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@wide-800x400.png;type=image/png"
```


## Database

| Rule or constraint | Failure code | Condition and types | Additional parameters | Example field |
| --- | --- | --- | --- | --- |
| `Unique` | `unique` | The value must not exist in the selected column, excluding the configured `ignore` row. `None` performs no database lookup. | `table: str, column: str; see signature below` | `value: Field[str, constraints.Unique('contacts', 'email', connection='validation_demo')]` |

### `Unique` parameters and lookup

```text
Unique(
    table: str,
    column: str,
    *,
    ignore: object = None,
    ignore_column: str = "id",
    connection: str | None = None,
    message: str | None = None,
)
```

`table` is the table and `column` is compared for equality. `ignore` excludes rows whose `ignore_column` equals that value; omitting it excludes no row. `connection=None` follows the contextual/default connection; select another using its configured name. `ignore` must come from the authorized record being updated, never directly from an untrusted request. Shared rule metadata does not infer a route's identifier.

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class CreateContactSchema(Schema):
    """Validate inputs for ``CreateUser``."""

    email: Field[
        str,
        constraints.Email(),
        constraints.Unique("contacts", "email", connection="validation_demo"),
    ]


class UpdateContactSchema(Schema):
    """Validate inputs for ``UpdateUser``."""

    email: Field[
        str,
        constraints.Email(),
        constraints.Unique(
            "contacts",
            "email",
            connection="validation_demo",
            ignore=42,
            ignore_column="id",
        ),
    ]
```

Identifier `42` represents the row being updated; the rule uses its configured value rather than automatically reading a route identifier. The application must configure an existing table, column, connection and driver.

The rule performs a read-only ORM query limited to one row. Asynchronous validation before injection awaits the lookup on the current connection and preserves its transaction context. Connection or query exceptions propagate rather than becoming a simple non-unique result. This check neither creates indexes nor replaces a database uniqueness constraint.

### Unique

This schema requires a booted database and cannot use the native JSON command alone. Follow the complete [temporary SQLite exercise](/en/validation/application-rules#unique-with-sqlite), which prepares its own named `validation_demo` connection, `contacts` table and records. That command owns and removes its temporary database; it does not provision a persistent database for a later command.

The exercise seeds contact `42` with `ada@example.com`; `grace@example.com` is free. The declarations below demonstrate the same table and named connection. To reuse them outside that command, configure the connection and create that table/record in your own application first. Validation checks availability without inserting a contact; keep a database unique constraint for writes.

```python
class UniqueSchema(Schema):
    """Validate inputs for ``Unique``."""

    value: Field[
        str, constraints.Unique("contacts", "email", connection="validation_demo")
    ]
```

Accepted input (available email):

```json
{"value": "grace@example.com"}
```

Rejected input (existing email):

```json
{"value": "ada@example.com"}
```


## Metadata and aliases are not additional rules

`orionis.schemas.fields` exposes typing aliases: `Field` (`Annotated`), `Choice` (`Literal`), `Nullable` (`Optional`), `AnyOf` (`Union`), `Constant` (`Final`), `Alias` (`TypeAlias`) and `Static` (`ClassVar`). These aliases add no executable rule. Type annotations and defaults are explained in the [schema guide](/en/validation).

Import the following objects from `orionis.schemas.metadata`, rather than `constraints`:

| Metadata | Constructor | Purpose |
| --- | --- | --- |
| `Coerce` | `Coerce()` | Convert to the declared type before type, constraint, and rule checks; see [field coercion](/en/validation/declaring-schemas#field-coercion). Accepts no arguments. |
| `Title` | `Title(value: str)` | A descriptive field title. |
| `Description` | `Description(value: str)` | A field description. |
| `Examples` | `Examples(values: list[object])` | JSON-serializable JSON Schema examples. |
| `ExtraJsonSchema` | `ExtraJsonSchema(data: dict[str, object])` | Adds descriptive properties. The [contract compiler](/en/validation/declaring-schemas#schema-consumers) can reject unsupported extensions and unenforced constraints. |
| `Extra` | `Extra(data: dict[str, object])` | Additional data associated with the field. |
| `Message` | `Message(text: str)` | A custom type-error message; it does not override every rule message. |

`DocumentMetadata`, also exported by that module, is the base for descriptive metadata rather than a validation condition. `Coerce()` controls the conversion phase and is not a `Rule` or structural constraint. For a rule, use its `message` argument; for declared type errors, use `Message`:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Description, Message, Title


class QuantitySchema(Schema):
    """Validate inputs for ``Quantity``."""

    quantity: Field[
        int,
        constraints.GreaterThanOrEqual(1, message="Quantity must be positive."),
        Message("Quantity must be an integer."),
        Title("Quantity"),
        Description("Number of items requested."),
    ]
```

For `Field[int, Coerce(), constraints.GreaterThan(0, message="Quantity must be positive.")]`, input `"0"` becomes `0` and reports `gt` with the declared message. Invalid numeric input such as `"abc"` remains a `type` failure; a constraint's `message` does not replace that type error.

See [custom validation rules](/en/validation/application-rules) to extend these checks.

For controller schema arguments and responses, see [HTTP integration](/en/validation/controllers-and-http). For MCP, Realtime and other asynchronous flows, see [the other entry points](/en/validation/integrations).
