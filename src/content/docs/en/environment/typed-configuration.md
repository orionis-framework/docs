---
title: "Variables and typed configuration"
description: "Define and convert all ten environment value types supported by Orionis from configuration files."
editUrl: true
lastUpdated: false
---

Values in `.env` are text, but `Env.get()` and `env()` can return Python values. Resolve application settings in `config/` and consume them through `app.config()` during runtime, as in the [report example](/en/environment#reports-example). This is an application configuration policy: the environment API also supports runtime reads and operational changes. Changing a process value does not rebuild configuration or reconfigure services that already captured their settings.

Consume your existing settings from a [service or controller](/en/environment#environment-service). This page explains adding new typed fields when your feature requires them; reuse an equivalent current section instead of duplicating it. The complete files below add one optional configuration section, a diagnostic command and tests; no new application or dependencies are required.

## A complete example

These optional entries in the existing application’s `.env` use all ten prefixes. They belong to the independent `report_types` section and do not replace the overview’s `reports` settings:

```dotenv
REPORT_TYPES_NAME="str:Weekly report"
REPORT_TYPES_LIMIT=int:100
REPORT_TYPES_TIMEOUT=float:2.5
REPORT_TYPES_ENABLED=bool:on
REPORT_TYPES_RECIPIENTS="list:['team@example.test', 'ops@example.test']"
REPORT_TYPES_OPTIONS="dict:{'retries': 3, 'notify': True}"
REPORT_TYPES_WINDOW="tuple:(8, 18)"
REPORT_TYPES_TAGS="set:{'daily', 'internal'}"
REPORT_TYPES_DIRECTORY=path:storage/reports
REPORT_TYPES_BANNER=base64:SGVsbG8=
```

Save this complete module as `config/report_types.py` in the existing configuration directory. It also runs with its Python defaults when none of the example variables is set:

```python
# ruff: noqa: FBT003
# Preserve positional values in the documented config and environment APIs.
"""Define the application's optional typed report settings."""

from dataclasses import dataclass, field

from orionis.environment import env


@dataclass(frozen=True, kw_only=True)
class ReportTypes:
    """Collect report settings while application configuration loads."""

    name: str = field(
        default_factory=lambda: env("REPORT_TYPES_NAME", "Weekly report"),
    )
    limit: int = field(
        default_factory=lambda: env("REPORT_TYPES_LIMIT", 100),
    )
    timeout: float = field(
        default_factory=lambda: env("REPORT_TYPES_TIMEOUT", 2.5),
    )
    enabled: bool = field(
        default_factory=lambda: env("REPORT_TYPES_ENABLED", False),
    )
    recipients: list[str] = field(
        default_factory=lambda: env("REPORT_TYPES_RECIPIENTS", []),
    )
    options: dict[str, object] = field(
        default_factory=lambda: env("REPORT_TYPES_OPTIONS", {}),
    )
    window: tuple[int, int] = field(
        default_factory=lambda: env("REPORT_TYPES_WINDOW", (8, 18)),
    )
    tags: set[str] = field(
        default_factory=lambda: env("REPORT_TYPES_TAGS", set()),
    )
    directory: str = field(
        default_factory=lambda: env("REPORT_TYPES_DIRECTORY", "storage/reports"),
    )
    banner: str | bytes = field(
        default_factory=lambda: env("REPORT_TYPES_BANNER", ""),
    )
```

Foundation discovers this frozen dataclass without arguments and uses the filename as the section name. Each factory reads the current environment when that instance is built. The annotations describe expected values; this application section has no built-in schema and the dataclass does not validate element types or coerce mismatched inputs. Add explicit validation when a service requires stricter constraints, as in the overview’s `Reports` class.

The command below consumes the resolved `report_types.limit` and `report_types.enabled` settings. It also checks pure caster values without selecting, reading or changing a dotenv file.

Save this complete command as `app/console/commands/environment_types_command.py` under the existing command discovery path. The CLI supplies the application and manages its lifecycle.

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Inspect selected application settings and pure caster conversions."""

from pathlib import Path

from orionis.console.base import BaseCommand
from orionis.environment.dynamic.caster import EnvironmentCaster
from orionis.environment.enums import EnvironmentValueType
from orionis.foundation.contracts.application import IApplication


def verify_caster_round_trips() -> int:
    """Check one serialization and parse cycle for each supported type.

    Returns
    -------
    int
        Number of checked type names.
    """
    samples: tuple[tuple[str, object, object], ...] = (
        ("str", "Weekly report", "Weekly report"),
        ("int", 100, 100),
        ("float", 2.5, 2.5),
        ("bool", True, True),
        ("list", ["daily", "weekly"], ["daily", "weekly"]),
        ("dict", {"retries": 3}, {"retries": 3}),
        ("tuple", (8, 18), (8, 18)),
        ("set", {"daily", "internal"}, {"daily", "internal"}),
        (
            "path",
            Path("storage") / "reports",
            (Path.cwd() / "storage" / "reports").as_posix(),
        ),
        ("base64", b"\xff\x00", b"\xff\x00"),
    )
    names = frozenset(hint for hint, _, _ in samples)
    assert names == EnvironmentCaster.supportedTypes()
    assert names == EnvironmentCaster.OPTIONS
    for hint, value, expected in samples:
        stored = EnvironmentCaster(value).to(hint)
        assert stored.startswith(f"{hint}:")
        assert EnvironmentCaster.parseTyped(stored) == expected
        assert EnvironmentCaster(stored).get() == expected
    assert EnvironmentCaster("yes").to(EnvironmentValueType.BOOL) == "bool:true"
    return len(samples)


class EnvironmentTypesCommand(BaseCommand):
    """Inspect application configuration and check isolated sample values."""

    signature: str = "docs:environment-types"
    description: str = "Check typed environment conversion examples."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Read selected settings and verify the converter's type catalog.

        Parameters
        ----------
        app : IApplication
            Application supplied by the native command runner.

        Returns
        -------
        int
            Zero after the sample conversions pass.
        """
        limit = app.config("report_types.limit")
        enabled = app.config("report_types.enabled")
        assert type(limit) is int
        assert type(enabled) is bool
        checked = verify_caster_round_trips()
        self.writeLine(f"limit={limit}; enabled={enabled}; caster types={checked}")
        return 0
```

Run from the application root:

```shell
uv run --no-sync orionis docs:environment-types
```

Without the optional variables, the selected values are `limit=100; enabled=False`; all ten pure caster round trips must pass. With the dotenv entries above, `enabled=True`. When command discovery or compiled configuration is stale, follow the existing application’s [compilation workflow](/en/environment/compiled-configuration).

The results described on this page are those of environment reads. Review [compiled configuration serialization](/en/environment/compiled-configuration) before relying on preservation of types such as tuples, sets or bytes through JSON storage.

<a id="env-types"></a>
## Supported prefixes

Use lowercase prefixes for consistency. Reads normalize the prefix before the first colon by stripping surrounding whitespace and lowercasing it: `int:100`, `INT:100` and `int :100` all produce `100`. Public names must match `[A-Z][A-Z0-9_]*`.

| Prefix | Result type | Example result |
|---|---|---|
| `str:` | `str` | `"Weekly report"` |
| `int:` | `int` | `100` |
| `float:` | `float` | `2.5` |
| `bool:` | `bool` | `True` |
| `list:` | `list` | `["team@example.test", "ops@example.test"]` |
| `dict:` | `dict` | `{"retries": 3, "notify": True}` |
| `tuple:` | `tuple` | `(8, 18)` |
| `set:` | `set` | `{"daily", "internal"}` |
| `path:` | `str` | `"storage/reports"` |
| `base64:` | `str` or `bytes` | `"Hello"` |

<a id="env-type-str"></a>
### `str:`: preserve text

Use it for codes, identifiers or text that might be interpreted as another type:

```dotenv
ACCOUNT_CODE=str:00125
DISPLAY_FLAG=str:false
EMPTY_LABEL=str:
```

Reading these from `config/` produces `"00125"`, `"false"` and `""`. Dotenv quotes only delimit the value: `ACCOUNT_CODE="123"` still becomes the integer `123`. The `str:` prefix prevents this conversion.

Conversion removes leading whitespace from the content after the prefix. Do not use it to preserve that leading whitespace.

<a id="env-type-int"></a>
### `int:`: integers

Use it for ports, quantities or limits:

```dotenv
REPORT_TYPES_LIMIT=int:100
REPORT_TYPES_OFFSET=int:-5
```

These produce `100` and `-5`. Surrounding whitespace and formats supported by `int(text)` with its default base are accepted. `int:many` and `int:2.5` raise `ValueError`; the read default does not replace them.

<a id="env-type-float"></a>
### `float:`: floating-point numbers

Use it for timeouts or factors:

```dotenv
REPORT_TYPES_TIMEOUT=float:2.5
REPORT_TYPES_FACTOR=float:1e-3
```

These produce `2.5` and `0.001` through `float(text)`. The decimal separator is `.`; `float:2,5` raises `ValueError`.

```python
from orionis.environment import Env

value = Env.all().get("REPORT_RATE", 1.5)
print(float(value))
```

<a id="env-type-bool"></a>
### `bool:`: boolean switches

Use it to enable or disable settings:

```dotenv
REPORT_TYPES_ENABLED=bool:on
REPORT_TYPES_NOTIFY=bool:disabled
```

`true`, `1`, `yes`, `on` and `enabled` produce `True`, ignoring case and surrounding whitespace. `false`, `0`, `no`, `off` and `disabled` produce `False`.

**Other spellings raise `ValueError`.** For example, `bool:treu` and an empty `bool:` fail in `Env.get()`, `env()`, `EnvironmentCaster.parseTyped()` and `EnvironmentCaster(...).get()`. A lookup default does not mask this failure.

<a id="env-type-list"></a>
### `list:`: ordered lists

Use it for recipients, origins or values whose order matters:

```dotenv
REPORT_TYPES_RECIPIENTS="list:['team@example.test', 'ops@example.test']"
REPORT_TYPES_EMPTY_LIST=list:[]
```

These produce a list containing two strings and an empty list. The content must be a Python list literal; `list:team,ops` does not split comma-separated text. Elements are not automatically converted either: `list:['1', 2]` preserves a string and an integer.

<a id="env-type-dict"></a>
### `dict:`: named settings

Use it to group related settings:

```dotenv
REPORT_TYPES_OPTIONS="dict:{'retries': 3, 'notify': True}"
```

This produces `{"retries": 3, "notify": True}`. The inner syntax is a safe Python literal: use `True`, `False` and `None` for those values. This is not a JSON parser; `dict:{"notify": true}` fails because `true` is not a Python literal.

<a id="env-type-tuple"></a>
### `tuple:`: positional groups

Use it when values represent specific positions, such as a time window:

```dotenv
REPORT_TYPES_WINDOW="tuple:(8, 18)"
REPORT_TYPES_SINGLE_VALUE="tuple:('daily',)"
```

These produce `(8, 18)` and `("daily",)`. A single-item tuple requires the comma. `tuple:[8, 18]` is a list and is rejected; the prefix does not convert another collection type.

<a id="env-type-set"></a>
### `set:`: unique values

Use it for collections where membership matters rather than order:

```dotenv
REPORT_TYPES_TAGS="set:{'daily', 'internal', 'daily'}"
REPORT_TYPES_EMPTY_SET=set:set()
```

These produce `{"daily", "internal"}` and `set()`. Duplicates disappear and order is not guaranteed. `set:{}` does not create an empty set: `{}` is a dictionary and is rejected. Elements must be valid Python set members.

<a id="env-type-path"></a>
### `path:`: normalized paths

Use it for settings that contain file or directory paths:

```dotenv
REPORT_TYPES_DIRECTORY=path:storage/reports
REPORT_TYPES_WINDOWS_DIRECTORY='path:storage\reports'
```

Both reads return `"storage/reports"`. The result is a string with POSIX separators, not a `Path` object. Reading `path:` does not create the directory, check its existence or turn a relative path into an absolute one.

Explicit serialization with `EnvironmentCaster(value).to("path")` expands `~` and prepends the working directory for relative values. This difference between reading and serialization matters when preparing `.env` values.

<a id="env-type-base64"></a>
### `base64:`: encoded content

Use it when a setting's format requires Base64-encoded content:

```dotenv
REPORT_TYPES_BANNER=base64:SGVsbG8=
REPORT_TYPES_BINARY=base64:/w==
```

The first read returns the string `"Hello"`; the second returns `b"\xff"` because the decoded content is not valid UTF-8 text. An empty `base64:` returns `""`. Decoding is strict: malformed payloads, including whitespace inside the encoded data, raise `ValueError`.

The component decodes this prefix on read. Base64 does not encrypt content or protect a secret.

## Unprefixed values

A read parses present process text in this order:

1. An exactly empty process string returns `None`. A string containing only spaces remains text if it reaches the process unchanged; dotenv may strip unquoted whitespace before this conversion.
2. `none`, `null`, `nan` and `nil`, ignoring case and surrounding whitespace, return `None`.
3. `true` and `false`, also ignoring case, return booleans.
4. A recognized prefix is converted using the rules above. Otherwise a Python literal is attempted through `ast.literal_eval`: numbers, quoted strings and literal collections.
5. If it is not a valid literal, the original string is preserved.

```dotenv
AUTO_LIMIT=100
AUTO_ENABLED=true
AUTO_OPTIONS="{'notify': True, 'retries': 3}"
AUTO_URL=https://example.test/reports
AUTO_WORD=yes
```

The results are `100`, `True`, a dictionary, the URL as a string and `"yes"`. Without `bool:`, words such as `yes` and `off` are not boolean switches. An unknown prefix such as `json:{}` does not add a new type and normally remains text.

Literals are evaluated safely; arbitrary expressions and calls are not executed. The component does not validate collection element types against a dataclass annotation. Dotenv removes file-level quote delimiters before inference; preserving quoted string syntax in the actual process value is different from merely quoting an assignment in `.env`.

## When the default applies

The read signatures are:

```text
env(key: str, default: object | None = None) -> Any
Env.get(key: str, default: object | None = None) -> Any
```

Given these entries:

```dotenv
REPORT_TYPES_EMPTY=
REPORT_TYPES_NULL=null
REPORT_TYPES_EMPTY_TEXT=str:
REPORT_TYPES_ZERO=int:0
REPORT_TYPES_DISABLED=bool:false
```

| Read inside `config/` | Result |
|---|---|
| `env("REPORT_TYPES_MISSING", 100)` | `100`, if the key is absent from the process. |
| `env("REPORT_TYPES_EMPTY", 100)` | `None`. |
| `env("REPORT_TYPES_NULL", 100)` | `None`. |
| `env("REPORT_TYPES_EMPTY_TEXT", "fallback")` | `""`. |
| `env("REPORT_TYPES_ZERO", 100)` | `0`. |
| `env("REPORT_TYPES_DISABLED", True)` | `False`. |
| `env("REPORT_TYPES_MISSING", "int:100")` | `"int:100"`, with no conversion of the default. |

A line containing only a name without `=` appears as `None` in the `Env.all()` snapshot but publishes no process value. If that variable was not already defined by the system, `Env.get()` returns the default.

The default is neither validation nor a correction for an invalid prefix. Supply the Python value the configuration requires, such as `100`, `False` or `[]`, rather than a prefixed string.

```python
from orionis.environment import Env, env

print(Env.get("REPORT_LIMIT", 25), env("REPORT_LIMIT", 25))
```

## Explicit conversion in configuration

`EnvironmentCaster` interprets or serializes values without accessing dotenv or the process environment. It implements `IEnvironmentCaster` from `orionis.environment.contracts.caster`, whose contract defines `get()` and `to()`. Use it in configuration when a setting needs explicit conversion, or in operational commands and tests that prepare or inspect owned values. Ordinary `Env.get()` reads do not require importing it. The complete command above demonstrates all ten round trips.

<a id="caster-construction"></a>
### Construction

```text
EnvironmentCaster(raw: object) -> None
```

It accepts any object. For a string it removes leading whitespace, recognizes a supported prefix ignoring case and surrounding whitespace, and retains its payload for `get()`. Without a recognized prefix it keeps the string without the inference performed by `Env.get()`: `EnvironmentCaster("100").get()` returns `"100"`. Non-string values remain unchanged until a conversion is requested.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

limit = EnvironmentCaster("int:25")
print(limit.get() + 5)  # 30
```

<a id="caster-options"></a>
<a id="caster-supported-types"></a>
### `OPTIONS` and `supportedTypes()`

`OPTIONS` and `supportedTypes() -> frozenset[str]` expose the same ten type names listed in the table above. `EnvironmentValueType` contains members `STR`, `INT`, `FLOAT`, `BOOL`, `LIST`, `DICT`, `TUPLE`, `SET`, `PATH` and `BASE64`, whose values are those lowercase names. The command’s `verify_caster_round_trips()` checks `OPTIONS`, `supportedTypes()`, the enum and one round trip for each type.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

print(sorted(EnvironmentCaster.supportedTypes()))
```

<a id="caster-get"></a>
### `get() -> object`

Interpret the recognized type or return the untyped value. Boolean validation is already part of normal environment reads; a separate validation path is unnecessary. Both `EnvironmentCaster("bool:off").get()` and `EnvironmentCaster.parseTyped("bool:off")` return `False`, while `bool:unexpected` raises `ValueError`.

`get()` preserves conversion errors as `ValueError` or `TypeError`, depending on the case. Invalid collection syntax is exposed as `ValueError`. A valid literal with the wrong shape raises `TypeError` for `list:` and `ValueError` for `dict:`, `tuple:` and `set:`. Empty string payloads are supported: `EnvironmentCaster("str:").get()` returns `""`.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

print(EnvironmentCaster("bool:off").get())
```

<a id="caster-parse-typed"></a>
### `parseTyped(value_str: str) -> object`

Directly interprets a string in `type:content` format. It normalizes the prefix and uses a fast conversion for `str`, `int`, `float` and `bool`; other types pass through a converter instance.

`EnvironmentCaster.parseTyped("int:100")` returns `100`; `EnvironmentCaster.parseTyped("dict:{'retries': 3}")` returns `{"retries": 3}`. A string without `:` raises `ValueError`. Pass a supported prefix: an unknown prefix delegates to the caster and remains text rather than gaining inference. Boolean spellings are validated by the same rule as `Env.get()`.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

print(EnvironmentCaster.parseTyped("int:100"))
```

<a id="caster-to"></a>
### `to(type_hint: str | EnvironmentValueType) -> str`

Serialize the object to a `type:content` string. It does not save the result to `.env`; that operation belongs to [`Env.set()`](/en/environment/operations-and-reference). The complete command uses `to()` and both parse paths for each type.

For example, `EnvironmentCaster("12").to("int")` produces `"int:12"`, and `EnvironmentCaster("yes").to(EnvironmentValueType.BOOL)` produces `"bool:true"`.

| Requested type | Python value accepted for serialization | Behavior |
|---|---|---|
| `str` | String. | Adds the prefix; does not automatically convert other objects to text. |
| `int` | Integer or value convertible with `int()`. | Can convert numeric text; converting a Python float to integer can discard its fractional part. |
| `float` | Float or value convertible with `float()`. | Returns its floating-point representation with a prefix. |
| `bool` | Boolean, recognized boolean word or another object. | Validates words; for other objects, uses Python truthiness. |
| `list`, `dict`, `tuple`, `set` | A collection of the corresponding type. | Uses its literal representation; a string containing a collection is not a replacement for the actual collection. |
| `path` | String or `Path`. | Normalizes separators, expands `~` and makes relative paths absolute using the working directory. |
| `base64` | UTF-8 encodable string or arbitrary `bytes`. | Preserves content that is already valid Base64; otherwise encodes it. |

`to()` accepts exact lowercase names or an enum member. `to("INT")`, an unknown name, an incompatible collection or another conversion failure raises `ValueError`. This differs from `Env.set()` string hints, which are case-insensitive.

Construction consumes an existing recognized prefix before serialization. Consequently, `EnvironmentCaster("int:7").to("str")` produces `"str:7"`. To preserve the whole token, use an outer `str:`: `EnvironmentCaster("str:int:7").to("str")` produces `"str:int:7"`.

For Base64, valid encoded input is preserved even when you intended plain text. For example, `"test"` is valid Base64, so `EnvironmentCaster("test").to("base64")` produces `"base64:test"`; decoding it does not return the original word. If literal text must be encoded, encode it explicitly with `base64.b64encode()` as in the test below. Arbitrary binary bytes such as `b"\xff\x00"` are supported without a UTF-8 conversion.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

print(EnvironmentCaster(100).to("int"))
```

## Verify the boundaries in the application

Save the complete module below as `tests/test_environment_types.py`. It imports the command helper above and uses the native `orionis.test.TestCase` runner. Caster checks use local sample data. The process-read test owns only `ORIONIS_DOC_TYPES_VALUE`: public mutations use `only_os=True`, raw assignments deliberately test the process parser without dotenv whitespace normalization, and `finally` restores the exact original string or absence. It does not select another dotenv file, reset the shared singleton, rewrite the application’s `.env` or rebuild configuration.

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Check environment read boundaries through the application's native runner."""

import base64
import os
from pathlib import Path

from app.console.commands.environment_types_command import verify_caster_round_trips
from orionis.environment import Env, env
from orionis.environment.dynamic.caster import EnvironmentCaster
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestEnvironmentTypes(TestCase):
    """Verify configuration access and conversions with owned sample data."""

    def testApplicationConfiguration(self, app: IApplication) -> None:
        """Read safe scalar settings from the running application's config.

        Parameters
        ----------
        app : IApplication
            Application injected by the native test runner.

        Returns
        -------
        None
            Assert the two selected scalar types.
        """
        self.assertIs(type(app.config("report_types.limit")), int)
        self.assertIs(type(app.config("report_types.enabled")), bool)

    def testCasterCatalog(self) -> None:
        """Round-trip all ten caster types using only local sample values.

        Returns
        -------
        None
            Assert the supported type count and conversion results.
        """
        self.assertEqual(verify_caster_round_trips(), 10)
        self.assertEqual(EnvironmentCaster("100").get(), "100")
        self.assertEqual(EnvironmentCaster("str:").get(), "")
        self.assertEqual(EnvironmentCaster.parseTyped("base64:"), "")
        self.assertEqual(EnvironmentCaster.parseTyped(" INT : 100"), 100)
        self.assertEqual(EnvironmentCaster("json:{}").get(), "json:{}")
        self.assertEqual(EnvironmentCaster("int:7").to("str"), "str:7")
        self.assertEqual(EnvironmentCaster("str:int:7").to("str"), "str:int:7")

    def testBooleanAndCollectionBoundaries(self) -> None:
        """Validate boolean spellings and exact collection shapes.

        Returns
        -------
        None
            Assert valid payloads and the concrete failure classes.
        """
        for expected, words in (
            (True, ("true", "1", "yes", "on", "enabled")),
            (False, ("false", "0", "no", "off", "disabled")),
        ):
            for word in words:
                entry = f"bool: {word.upper()} "
                self.assertIs(EnvironmentCaster.parseTyped(entry), expected)
                self.assertIs(EnvironmentCaster(entry).get(), expected)
        for entry in ("bool:treu", "bool:", "int:many", "float:2,5", "list:[1,"):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                EnvironmentCaster.parseTyped(entry)
        with self.assertRaises(TypeError):
            EnvironmentCaster.parseTyped("list:{'retries': 3}")
        for entry in ("dict:[]", "dict:{'notify': true}", "tuple:[8, 18]", "set:{}"):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                EnvironmentCaster.parseTyped(entry)
        self.assertEqual(EnvironmentCaster.parseTyped("list:['1', 2]"), ["1", 2])
        self.assertEqual(EnvironmentCaster.parseTyped("tuple:('daily',)"), ("daily",))
        self.assertEqual(EnvironmentCaster.parseTyped("set:set()"), set())
        for hint, value in (("INT", 1), ("dict", "{}"), ("str", 1), ("bool", "maybe")):
            with self.subTest(hint=hint), self.assertRaises(ValueError):
                EnvironmentCaster(value).to(hint)
        with self.assertRaises(ValueError):
            EnvironmentCaster.parseTyped("100")

    def testBase64AndPathBoundaries(self) -> None:
        """Check binary decoding, pre-encoded input and relative path behavior.

        Returns
        -------
        None
            Assert conversion results without reading or creating files.
        """
        self.assertEqual(EnvironmentCaster.parseTyped("base64:SGVsbG8="), "Hello")
        self.assertEqual(EnvironmentCaster.parseTyped("base64:/w=="), b"\xff")
        with self.assertRaises(ValueError):
            EnvironmentCaster.parseTyped("base64:not-base64!")
        self.assertEqual(EnvironmentCaster("test").to("base64"), "base64:test")
        encoded = base64.b64encode(b"test").decode("ascii")
        self.assertEqual(EnvironmentCaster.parseTyped(f"base64:{encoded}"), "test")
        self.assertEqual(
            EnvironmentCaster.parseTyped("path:storage/reports"), "storage/reports",
        )
        stored = EnvironmentCaster("~/orionis-doc-types").to("path")
        self.assertEqual(
            EnvironmentCaster.parseTyped(stored),
            (Path.home() / "orionis-doc-types").as_posix(),
        )

    def testProcessReadsAndDefaults(self) -> None:
        """Check inference and errors while restoring the exact owned process entry.

        Returns
        -------
        None
            Assert read behavior and restore the original raw process value.
        """
        key = "ORIONIS_DOC_TYPES_VALUE"
        previous = os.environ.get(key)
        default = object()
        try:
            Env.unset(key, only_os=True)
            self.assertIs(env(key, default), default)
            self.assertEqual(env(key, "int:100"), "int:100")
            Env.set(key, "007", "str", only_os=True)
            self.assertEqual(env(key), "007")
            samples: tuple[tuple[str, object], ...] = (
                ("", None),
                (" NuLl ", None),
                ("nan", None),
                ("nil", None),
                ("none", None),
                (" TRUE ", True),
                ("false", False),
                ("1", 1),
                ("100", 100),
                ("2.5", 2.5),
                ("yes", "yes"),
                ("off", "off"),
                (" ", " "),
                ("'007'", "007"),
                ("{'notify': True}", {"notify": True}),
                ("json:{}", "json:{}"),
                (" INT : 100", 100),
                ("str:", ""),
                ("str:  label ", "label "),
                ("str:int:7", "int:7"),
                ("int:0", 0),
                ("bool:false", False),
            )
            for raw, expected in samples:
                with self.subTest(raw=raw):
                    os.environ[key] = raw
                    self.assertEqual(Env.get(key, default), expected)
                    self.assertEqual(env(key, default), expected)
            for raw in ("bool:treu", "int:many", "base64:!"):
                os.environ[key] = raw
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    Env.get(key, default)
        finally:
            if previous is None:
                Env.unset(key, only_os=True)
            else:
                os.environ[key] = previous
```

```shell
uv run --no-sync orionis tests --start-dir tests/test_environment_types.py --no-panel
```

The runner starts the existing application and injects `IApplication` into the selected test method. No manual application construction or event-loop entry point is needed.

## Continue with the guide

See the [operations reference](/en/environment/operations-and-reference) for writing, reloading and name validation. The [compilation and persistence guide](/en/environment/compiled-configuration) explains what happens to these values when the application uses configuration stored in JSON.
