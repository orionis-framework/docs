---
title: "Typed configuration and runtime values"
description: "Understand configuration precedence, typed entities and their validators, and read settings through IApplication."
editUrl: true
lastUpdated: false
---

Files in `config/` describe how each installation works: connections, drivers, limits, cookies, mail and other services. Resolve deployment variables here using `Env` or `env()`. Services consume resolved options through an injected `IApplication` and `app.config(...)`. Operational code can use `Env` explicitly when it needs process or dotenv state; it does not refresh application configuration automatically.

The [Environment](/en/environment) guide covers `.env`, typed values and bootstrap JSON persistence. This page documents configuration composition, native entities and validators you can reuse in your own configuration files.

<a id="configuration-merge"></a>
## How configuration is built

```mermaid
flowchart TD
    A["Pending withConfig fields"] --> C["Top-level section merge"]
    B["Discovered frozen dataclass fields"] --> C
    C --> D["Construct and validate 20 native entities"]
    D --> E["Freeze bootstrap snapshot"]
    E --> F["Thaw mutable app.config copy"]
```

On a cold startup:

1. Bootstrap setters record keyword fields. A second call to the same setter replaces the entire pending dictionary for that section.
2. Foundation discovers locally declared frozen dataclasses in the configured `config` directory. It constructs them without arguments and derives each section name from its file stem. It uses `toDict()` when available and `dataclasses.asdict()` otherwise.
3. File fields override programmatic fields at the top level of each section. A matching nested value is replaced at this merge boundary. A native entity may then supply or normalize defaults inside that value according to its own schema.
4. `get_core_config_mapping()` constructs each registered native entity with the effective fields, validates them and supplies omitted defaults, including environment-reading factories. Unknown application sections pass through without a native schema.
5. Foundation freezes the bootstrap. `app.config()` lazily exposes a separate mutable copy.

For example, stock `config/app.py` can override `withConfigApp(debug=False)` with its own `APP_DEBUG` value. Edit the source that owns the field. A valid warm snapshot restores the effective settings without rediscovering configuration modules or rerunning native validation. Process-environment changes alone do not invalidate it. See [compiled configuration](/en/environment/compiled-configuration).

```python
from orionis.environment import env
from orionis.foundation.core_config import get_core_config_mapping

name = env("APP_NAME", "Reports")
sections = get_core_config_mapping({"app": {"name": name}})
print(sections["app"]["name"])
```

<a id="configuration-validation"></a>

## What entities validate and what setters do

Constructing a native entity runs its validation and normalization. Depending on the field, this can check ranges, strict types, enums and nested option structures. For example:

```python
# ruff: noqa: PLR2004, S101, T201
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
# Print the isolated configuration validation outcome.
"""Validate a native hashing option without changing application settings."""

from orionis.foundation.config.hashing import Bcrypt


settings = Bcrypt(rounds=12)
assert settings.rounds == 12

try:
    Bcrypt(rounds=32)
except ValueError:
    print("The rounds setting is outside the supported range.")
```

The `withConfig...(**options)` setters record dictionaries; they defer native validation to cold `create()`. Effective native sections are validated through their registered entity constructors, without constructing the `Configuration` aggregate. Invalid native fields can raise `TypeError` or `ValueError` before a snapshot is persisted. Extra public fields can survive validation, so a misspelled option may be retained without changing a service's behavior.

Discovered dataclasses are actually instantiated: when they inherit a native entity and preserve its `__post_init__()`, its checks run. An exception during that construction propagates from configuration loading as `RuntimeError`, retaining its cause. A custom dataclass's type annotations alone do not convert or validate every field.

`frozen=True` prevents attribute reassignment, but does not automatically make every internal dictionary or list immutable. Bootstrap freezing turns dictionaries into read-only mappings and lists/tuples into tuples. Thawing the runtime copy turns both lists and tuples into lists. It does not freeze or deep-copy every arbitrary object. Runtime edits and reset are local to the process.

<a id="configuration-sections"></a>

<a id="all-16-native-sections"></a>

<a id="all-17-native-sections"></a>

## All 20 native sections

Every section is optional when constructing `Configuration`: each has a default entity factory. Component-specific options, variables, drivers and restrictions are documented in their respective guides.

| Section | Main entity | Option reference |
| --- | --- | --- |
| `app` | `App` | [Identity, environment and key](#configuration-app). |
| `auth` | `Auth` | [Authentication and guards](/en/authentication/configuration-and-guards). |
| `cache` | `Cache` | [Cache stores and configuration](/en/cache/configuration). |
| `database` | `Database` | [Database connections](/en/database/configuration). |
| `filesystems` | `Filesystems` | [Storage disks and configuration](/en/storage/configuration). |
| `hashing` | `Hashing` | [Hashing and drivers](/en/cryptography/hashing/password-storage). |
| `http` | `HTTP` | [Middleware and HTTP policies](/en/http/middleware), [payloads](/en/http/requests) and [WebSocket](/en/realtime/websocket). |
| `http_client` | `HttpClientConfig` | [Outbound HTTP clients](/en/http-client/reference). |
| `inertia` | `InertiaConfig` | [Page rendering, assets and SSR](/en/inertia/configuration). |
| `logging` | `Logging` | [Logging channels](/en/logging/writing-logs) and [rotation](/en/logging/rotation-and-lifecycle). |
| `mail` | `Mail` | [Mailers and email content](/en/mail/configuration). |
| `mcp` | `McpConfig` | [MCP transport and configuration](/en/mcp/stdio-and-configuration). |
| `openapi` | `OpenAPIConfig` | [API metadata and schema versions](/en/openapi/configuration). |
| `queue` | `Queue` | [Queue connections, workers and persistence](/en/queues/configuration). |
| `realtime` | `RealtimeConfig` | [Message and invocation limits](/en/realtime/protocol-and-streaming). |
| `scheduler` | `Scheduler` | [Scheduling and persistence](/en/console/scheduler-configuration). |
| `session` | `Session` | [Lifetime, storage and cookies](/en/sessions/configuration-and-security). |
| `testing` | `Testing` | [Test execution and configuration](/en/testing/writing-and-running-tests). |
| `vite` | `ViteConfig` | [Jinja assets and the Vite manifest](/en/views/vite). |
| `view` | `View` | [View engine and extensions](/en/views/configuration-and-cache). |

The presence of a section does not register any routes. Enable pages through `withRouting(inertia=...)` and the optional reference through `withRouting(docs=...)`. For a new configuration object the core supplies all 20 sections, including defaults for files absent from the project.

<a id="configuration-container"></a>

## `Configuration`: collect entities or dictionaries

`orionis.foundation.config.startup.Configuration` is a frozen dataclass with keyword-only arguments. For each section in the table, it accepts **the corresponding entity or a `dict`**. It does not accept `None` as a replacement section; omitting the argument constructs its default.

Given a dictionary, it constructs `Entity(**options)` and runs that entity's validation. Given an instance of the expected type, it retains it; a different type produces `TypeError`. The built-in section entities accept extra public keyword attributes. Their names must be valid identifiers and must avoid Python keywords, private names and class members. Extras survive serialization. Each subsystem still reads its own supported settings, so a misspelled option can be stored without changing service behavior. Some entities normalize their substructures into entities while others retain validated dictionaries: do not assume every component has the same internal representation.

`toDict()` is inherited from `BaseEntity` and provides the data representation. Constructing `Configuration` **does not automatically configure or start `Application`**: there is no implicit step binding it to `bootstrap/app.py`. The application constructs registered native entities after merging setters and discovered dataclass fields, as described above.

Entity defaults can read the environment and `App` can generate and persist a missing key. Keep the project's existing key and configure the existing application's files; no aggregate needs to be constructed by a command or service.

```python
def describe_section(section):
    return sorted(section.toDict())
```

<a id="configuration-app"></a>

## Application options: `App`

Import `App`, `Cipher` and `Environments` from `orionis.foundation.config.app`. The following are fallback defaults; environment values read by the entity may override them.

| Field | Type and default | Purpose and validation |
| --- | --- | --- |
| `name` | `str`, `"Orionis Application"` | Non-empty application name. |
| `env` | `str \| Environments`, `"development"` | `development`, `testing` or `production`; normalized to the enum value. |
| `debug` | `bool`, `True` | Enables debugging detail; a string cannot substitute for a boolean. |
| `timezone` | `str`, `"UTC"` | Timezone recognized by `ZoneInfo`. |
| `locale` | `str`, `"en"` | Non-empty primary locale. |
| `fallback_locale` | `str`, `"en"` | Non-empty fallback locale. |
| `language_path` | `str`, `"resources/lang/"` | Non-empty translation path; see [Localization](/en/localization). |
| `cipher` | `str \| Cipher`, `"AES-256-GCM"` | Normalized algorithm used to validate key length; see [Encryption](/en/cryptography/encryption). |
| `key` | `str \| bytes \| None`, `None` | Normalized to bytes. Accepts `base64:` representation; requires the cipher's exact key length. Generates and persists a key when missing. |
| `maintenance` | `bool`, `False` | `APP_MAINTENANCE` supplies the initial setting. The `down` and `up` markers override it. See [effective state](/en/application/api). |

`Environments` contains `DEVELOPMENT`, `TESTING` and `PRODUCTION`. Application encryption accepts `AES-128-GCM` and `AES-256-GCM`. Choosing a CBC enum member here raises `ValueError`. Normalization accepts a member, its name or its textual value according to `normalize_enum()`.

Adapt the existing declarations in `bootstrap/app.py` before its final creation step. Keep the routes and options already used by the project.

```python
def configure_reports(app):
    app.withConfigApp(name="Reports")
    app.withRouting(api="routes/api.py")
    app.create()
    return app.isDebug(), app.isProduction()
```

<a id="configuration-own"></a>
## Create a custom section

For consuming current configuration from a service, start with [the existing-settings example](/en/environment#environment-service); no new section is required. The synthetic section below is an optional exercise in discovery and serialization. Use the existing application's configured `config` and command paths; the filenames below assume the stock paths. Save this complete synthetic configuration as `config/application_docs.py`. Every field has a default because discovery constructs the class without arguments. Keep one concrete dataclass per section and a unique file stem; avoid network I/O during construction.

```python
"""Declare synthetic settings for the application documentation exercise."""

from dataclasses import dataclass

from orionis.foundation.config.validation import validate_integer, validate_string


@dataclass(frozen=True, kw_only=True)
class ApplicationDocs:
    """Define the defaults owned by this exercise."""

    label: str = "Application settings demo"
    receipt_limit: int = 100
    targets: tuple[str, ...] = ("summary", "daily")

    def __post_init__(self) -> None:
        """Validate the application-specific scalar options.

        Returns
        -------
        None
            Retain the validated configuration fields.
        """
        validate_string(self.label, "label")
        validate_integer(self.receipt_limit, "receipt_limit", minimum=1)
```

This example owns only the `application_docs` section. For an environment-driven service example, see [reports settings](/en/environment#reports-example). Keep deployment secrets in their existing secure source.

Save `app/console/commands/application_settings_command.py`. The native runner discovers `BaseCommand` subclasses in the configured command directory, injects the existing application and owns CLI startup and shutdown.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Inspect synthetic settings through the application's native command runner."""

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class ApplicationSettingsCommand(BaseCommand):
    """Read and reset the settings owned by this exercise."""

    signature: str = "docs:application-settings"
    description: str = "Check application configuration reads, writes and reset."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Check the runtime copy and restore its bootstrap values.

        Parameters
        ----------
        app : IApplication
            Existing application injected by Reactor.

        Returns
        -------
        int
            Zero after verifying the synthetic settings and reset behavior.
        """
        assert app.config("application_docs.label") == "Application settings demo"
        assert app.config("application_docs.targets") == ["summary", "daily"]
        previous = app.config("application_docs")
        try:
            assert app.config("application_docs.receipt_limit", 25) == 25
            assert app.config("application_docs.optional_note", None) is None
            assert app.config("application_docs.receipt_limit") == 25
        finally:
            app.resetRuntimeConfig()
        assert app.config("application_docs.receipt_limit") == 100
        assert previous["receipt_limit"] == 25
        assert previous is not app.config("application_docs")
        self.writeLine("settings: defaults, mutable copy and reset verified")
        return 0
```

Save `tests/application_docs/test_application_settings.py`:

```python
# ruff: noqa: FBT003, PT009
# Preserve positional values in the documented config and environment APIs.
# Keep the framework's native TestCase assertions.
"""Verify configuration through the existing application and native test runner."""

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestApplicationSettings(TestCase):
    """Check the synthetic configuration without changing deployment settings."""

    async def testResolvedDefaults(self, app: IApplication) -> None:
        """Read discovered settings from the configured application.

        Parameters
        ----------
        app : IApplication
            Existing application injected into this selected test method.

        Returns
        -------
        None
            Complete the documented assertions.
        """
        self.assertEqual(
            app.config("application_docs.label"),
            "Application settings demo",
        )
        self.assertEqual(app.config("application_docs.receipt_limit"), 100)
        self.assertEqual(app.config("application_docs.targets"), ["summary", "daily"])
        self.assertIsNone(app.config("application_docs.missing"))

    async def testRuntimeReset(self, app: IApplication) -> None:
        """Restore fresh containers after writes and direct list edits.

        Parameters
        ----------
        app : IApplication
            Existing application whose exercise settings are restored in finally.

        Returns
        -------
        None
            Complete the documented assertions.
        """
        previous = app.config("application_docs")
        try:
            self.assertEqual(app.config("application_docs.receipt_limit", 25), 25)
            self.assertIsNone(app.config("application_docs.optional_note", None))
            self.assertIn("optional_note", app.config("application_docs"))
            app.config("application_docs.targets").append("monthly")
            app.config("application_docs.state", "cold")
            self.assertIsNone(app.config("application_docs.state.ready"))
            self.assertIs(app.config("application_docs.state.ready", True), True)
        finally:
            self.assertTrue(app.resetRuntimeConfig())
        self.assertEqual(app.config("application_docs.receipt_limit"), 100)
        self.assertEqual(app.config("application_docs.targets"), ["summary", "daily"])
        self.assertNotIn("optional_note", app.config("application_docs"))
        self.assertEqual(previous["receipt_limit"], 25)
        self.assertIsNot(previous, app.config("application_docs"))
```

Run from the existing application root after creating the files:

```shell
uv run --no-sync orionis docs:application-settings
uv run --no-sync orionis tests --start-dir tests/application_docs/test_application_settings.py --no-panel
```

The command prints `settings: defaults, mutable copy and reset verified`; both tests pass. If a `config` directory was absent when compilation registered inputs, add that directory to the existing watch list and invalidate the old snapshot. Do not replace the project's bootstrap or its registrations.

`config()` and nested container reads expose the live mapping. A missing key or a non-dictionary parent reads as `None`; a keyed write returns the supplied value, including explicit `None`, and replaces scalar parents with dictionaries. `resetRuntimeConfig()` returns `True` and replaces the mapping with a fresh thawed copy; references retained before reset still contain their previous values. These operations do not write files, alter the snapshot, or rebuild services that already captured settings.

`isDebug()` and `isProduction()` retain creation-time flags. `config("app.timezone", zone)` validates and applies a live IANA timezone; an invalid value raises `ValueError` before storage. Reset reapplies the bootstrap timezone. Prefer these supported APIs to direct edits of application-wide settings.

<a id="configuration-validation-helpers"></a>

## Reusable configuration validators

These functions are in `orionis.foundation.config.validation`. They validate configuration options and do not replace [payload schemas](/en/validation). The `validate_*` functions return `None` for accepted values without converting them; `normalize_enum()` and `copy_string_list()` return a result.

<a id="configuration-validate-integer"></a>

### Integers, strings and booleans

```text
validate_integer(value: object, name: str, *, minimum: int = 0, maximum: int | None = None) -> None
validate_string(value: object, name: str, *, allow_empty: bool = False) -> None
validate_boolean(value: object, name: str) -> None
```

`validate_integer()` requires `int` and rejects `bool`; bounds are inclusive. `validate_string()` requires `str` and rejects empty or whitespace-only text unless `allow_empty=True`. `validate_boolean()` requires a real boolean without converting `1` or `"true"`. Wrong types produce `TypeError`; an out-of-range value or disallowed empty string produces `ValueError`.

```python
# ruff: noqa: FBT003
# Preserve positional values in the documented config and environment APIs.
"""Validate scalar configuration options."""

from orionis.foundation.config.validation import (
    validate_boolean,
    validate_integer,
    validate_string,
)


validate_integer(25, "page_size", minimum=1, maximum=100)
validate_string("reports", "name")
validate_string("", "optional_label", allow_empty=True)
validate_boolean(False, "enabled")
```

<a id="configuration-normalize-enum"></a>
<a id="configuration-copy-string-list"></a>

### Enums and string lists

```text
normalize_enum(value: object, enum_type: type[Enum], name: str) -> object
copy_string_list(value: object, name: str) -> list[str]
```

`normalize_enum()` accepts an enum member or a string containing a member's name or value, ignoring case and surrounding whitespace. It returns `.value`. An unsuitable type produces `TypeError` and an unknown string produces `ValueError`.

`copy_string_list()` requires a list rather than a tuple, validates that all items are non-empty strings and returns an independent copy. It preserves content and order without trimming or transforming strings.

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Normalize an environment and copy string options."""

from orionis.foundation.config.app import Environments
from orionis.foundation.config.validation import copy_string_list, normalize_enum


assert normalize_enum(" PRODUCTION ", Environments, "env") == "production"
original = ["api", "reports"]
copied = copy_string_list(original, "channels")
assert copied == original
assert copied is not original
```

<a id="configuration-validate-cookie-name"></a>
<a id="configuration-validate-name"></a>

### Cookie names and identifiers

```text
validate_cookie_name(value: object, name: str) -> None
validate_name(value: object, name: str, *, table: bool = False) -> None
```

The first checks the name using the HTTP cookie serializer. The second accepts identifiers of 1 to 128 characters starting with an alphanumeric character and continuing with ASCII letters, digits, `_`, `.` or `-`. With `table=True`, it applies ASCII `[A-Za-z_]\w*` for an unqualified table name. It neither quotes SQL nor validates query data.

```python
"""Validate cookie and database table identifiers."""

from orionis.foundation.config.validation import validate_cookie_name, validate_name


validate_cookie_name("orionis_session", "cookie")
validate_name("reports-primary", "connection")
validate_name("job_results", "table", table=True)
```

Both reject non-string types with `TypeError` and invalid names with `ValueError`.

<a id="configuration-validate-seconds"></a>
<a id="configuration-validate-driver"></a>
<a id="configuration-validate-http-origin"></a>

### Durations, queue drivers and HTTP origins

```text
validate_seconds(value: object, name: str, *, positive: bool = False) -> None
validate_driver(value: object, expected: Drivers) -> None
validate_http_origin(origin: str) -> None
validate_store_table(value: object, name: str = "table", *, optional: bool = False) -> None
validate_store_port(value: object) -> None
validate_store_db(value: object) -> None
```

`validate_seconds()` accepts finite `int` and `float` values, rejects `bool` and negative numbers, and rejects zero with `positive=True`. `validate_driver()` checks a string driver against the exact expected **queue** `Drivers` member; it is not a universal validator for every enum named `Drivers`.

For a custom store, `validate_store_table()` accepts a nonempty name made of lowercase ASCII letters and underscores, or `None` with `optional=True`. `validate_store_port()` accepts integers from 1 through 65535. `validate_store_db()` accepts a nonnegative integer database index. Each returns `None` on success. A wrong type, including a boolean passed as an integer, raises `TypeError`. An invalid value raises `ValueError`.

`validate_http_origin()` accepts an explicit HTTP or HTTPS origin with a host and a valid port when supplied. It rejects wildcards, whitespace, non-ASCII characters, credentials, paths, queries and fragments. It does not change the representation; `https://app.example.test/` has a path and is not equivalent to the origin without `/` for this validator.

```python
"""Validate durations, a queue driver and an HTTP origin."""

from orionis.foundation.config.queue.enums import Drivers
from orionis.foundation.config.validation import (
    validate_driver,
    validate_http_origin,
    validate_seconds,
)


validate_seconds(0.5, "timeout", positive=True)
validate_driver("redis", Drivers.REDIS)
validate_http_origin("https://app.example.test:8443")
```

Invalid types produce `TypeError`; durations, drivers or origins outside the accepted rules produce `ValueError`.

```python
from orionis.foundation.config.validation import (
    validate_store_db,
    validate_store_port,
    validate_store_table,
)

validate_store_table("report_entries")
validate_store_port(6379)
validate_store_db(0)
```

<a id="configuration-logging-validators"></a>

## Logging-specific validators

`orionis.foundation.config.logging.validators` exports two callable objects:

```text
IsValidPath(value: str, *, suffix: bool = False) -> None
IsValidLevel(value: Level | int | str) -> None
IsValidLevel.normalize(value: Level | int | str) -> int
```

`IsValidPath` requires a non-empty string ending in `.log`; `suffix=True` also requires the literal `{suffix}` placeholder. It checks format, not file existence or permissions. `IsValidLevel` accepts `Level`, an allowed integer or a textual level name; `normalize()` returns the canonical integer and `IsValidLevel(...)` only validates. Levels are `DEBUG=10`, `INFO=20`, `WARNING=30`, `ERROR=40` and `CRITICAL=50`.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Validate log file formats and normalize levels."""

from orionis.foundation.config.logging.validators import IsValidLevel, IsValidPath


IsValidPath("storage/logs/application.log")
IsValidPath("storage/logs/application-{suffix}.log", suffix=True)
IsValidLevel("warning")
assert IsValidLevel.normalize(" INFO ") == 20
```

Wrong types produce `TypeError` and unsupported formats or levels produce `ValueError`. See [Logging](/en/logging) to choose channels, paths and rotation.

<a id="configuration-secret-key"></a>

## Secret-generation helper

```text
SecretKey.random(length: int = 32) -> str
```

`orionis.foundation.config.session.helpers.secret_key.SecretKey.random()` delegates to secure random-byte generation and returns hexadecimal text: the default produces 32 bytes and a 64-character string. `length` counts bytes, not output characters. The helper does not store the key or change configuration.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Generate an independent demonstration secret without storing it."""

from orionis.foundation.config.session.helpers.secret_key import SecretKey


generated_key = SecretKey.random()
assert len(generated_key) == 64
```

Use it when preparing a secret your component will retain in secure deployment configuration. Do not use it as a factory that changes a persistent secret on every startup or worker. Although located in `config/session/helpers`, the current session service does not use it automatically or expose a `secret_key` field connecting it: you do not need to add that setting to `config/session.py`. The helper adds no validation of `length`; invalid arguments propagate the underlying generator's errors.

<a id="configuration-type-index"></a>

## Configuration-family reference

The section table links to each component's operational configuration. Auxiliary types in those families are listed below to locate their reference; Database, mail, storage and authentication options remain in their respective guides without duplication here.

| Family and reference | Defined classes and enums |
| --- | --- |
| [app](/en/application/configuration#configuration-app) | `App`, `Cipher`, `Environments` |
| [auth](/en/authentication/configuration-and-guards) | `Auth`, `Identity`, `PasswordReset`, `RememberAuth`, `SessionAuth`, `Tokens`, `Guards` |
| [cache](/en/cache/configuration) | `Cache`, `Database`, `File`, `Memcached`, `Memory`, `Redis`, `Stores`, `Drivers` |
| [database](/en/database/configuration) | `Connections`, `Database`, `MySQL`, `Oracle`, `PGSQL`, `Redshift`, `SQLite`, `SQLServer`, `ConnectionName`, `MySQLCharset`, `MySQLCollation`, `MySQLEngine`, `OracleEncoding`, `OracleNencoding`, `PGSQLCharset`, `PGSQLCollation`, `PGSQLSSLMode`, `RedshiftSSLMode`, `SQLiteForeignKey`, `SQLiteJournalMode`, `SQLiteSynchronous`, `SQLServerCharset` |
| [filesystems](/en/storage/configuration) | `S3`, `Azure`, `Disks`, `Filesystems`, `GCS`, `Local`, `Public`, `DiskName` |
| [hashing](/en/cryptography/hashing/password-storage) | `Argon2`, `Bcrypt`, `Hashing`, `Drivers` |
| [http](/en/http/middleware) | `HTTPBodyLimits`, `Cors`, `HTTPCsrf`, `HTTP`, `HTTPProxies`, `HTTPRateLimit`, `Redis`, `HTTPSecurity`, `HTTPWebSocket` |
| [http_client](/en/http-client/reference) | `HttpClientConfig`, `HttpClientProfile` |
| [inertia](/en/inertia/configuration) | `InertiaConfig` |
| [logging](/en/logging/writing-logs) | `Channels`, `Chunked`, `Daily`, `Hourly`, `Logging`, `Monthly`, `Stack`, `Weekly`, `Level` |
| [mail](/en/mail/configuration) | `File`, `FromAddress`, `Mail`, `Mailers`, `Smtp`, `MailDriver` |
| [mcp](/en/mcp/stdio-and-configuration) | `McpConfig` |
| [openapi](/en/openapi/configuration) | `OpenAPIConfig`, `Info`, `Contact`, `License` |
| [queue](/en/queues/configuration) | `Connections`, `Database`, `Failed`, `Queue`, `Redis`, `Sync`, `Worker`, `Drivers` |
| [realtime](/en/realtime/protocol-and-streaming) | `RealtimeConfig` |
| [scheduler](/en/console/scheduler-configuration) | `Database`, `Memory`, `Redis`, `Scheduler`, `Stores`, `Drivers` |
| [session](/en/sessions/configuration-and-security) | `Session`, `SessionDriver`, `SameSitePolicy`, `SecretKey` |
| [testing](/en/testing/writing-and-running-tests) | `Testing`, `VerbosityMode` |
| [vite](/en/views/vite) | `ViteConfig` |
| [view](/en/views/configuration-and-cache) | `View` |

Continue with the [Application API](/en/application/api), [Bootstrap options](/en/application/bootstrap) and [Service providers](/en/application/container/providers).
