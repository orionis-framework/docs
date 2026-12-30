---
title: "Bootstrap and compiled configuration"
description: "Enable JSON bootstrap persistence, understand its files and invalidate configuration after environment changes."
editUrl: true
lastUpdated: false
---

Resolve service options in configuration files and consume them through `IApplication.config()`. This keeps a request, command or job on the settings selected for its process. `Env` and `env()` remain available for deliberate environment operations; a later environment read does not refresh application configuration.

Compilation lets later starts reuse the bootstrap result. It persists JSON under `storage/framework`, but **does not create a separate copy of every `.env` variable**. This guide extends the existing application and the [validated `config/reports.py` example](/en/environment#reports-example).

## Enable persistence in the bootstrap

Open the existing `bootstrap/app.py`. Keep its application instance, registrations, lifespan callbacks and `app.create()`. Adapt its existing `app.compile(...)` call before registrations and creation, preserving the project's invalidation paths. For the Blank skeleton used here, the call is:

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
app.compile(
    path="storage/framework/bootstrap",
    invalidation_paths=[
        "app",
        "bootstrap",
        "config",
        "database/factories",
        "database/migrations",
        "database/schemas",
        "database/seeders",
        "resources",
        "routes",
        ".env",
    ],
)
```

The signature is:

```text
compile(
    path: str | None = None,
    invalidation_paths: list[str] | None = None,
) -> None
```

| Parameter | Behavior |
| --- | --- |
| `path` | Persistence directory. Relative strings resolve against the application root. When omitted, it uses `storage/framework/cache`; this bootstrap selects `storage/framework/bootstrap`. The directory is created when needed. |
| `invalidation_paths` | Existing files and directories whose metadata contributes to invalidation. No project inputs are added by default. The configuration artifact also monitors the framework's `core_paths.py`, `core_config.py` and `core_providers.py`. |

`compile()` is synchronous, returns `None` and runs as a standalone statement. There is no `env=True` argument or environment compilation method. Without `app.compile()`, startup still builds and validates configuration, without this persistence. `app.compiled` means caching is enabled, including on a miss; it does not prove a snapshot was reused. `app.compiledPath` exposes the effective directory.

Include `.env` **explicitly** and ensure it exists when `compile()` runs. Paths are classified then: missing paths are not registered. Monitored directories contribute recursive `*.py` files, so watching the project root alone does not include `.env`. Add any other existing dotenv file or non-Python bootstrap input explicitly.

```python
def finish_bootstrap(app):
    return app.create()
```

## What is stored

With the bootstrap above, the files are:

| File | Contents and consumer |
| --- | --- |
| `storage/framework/bootstrap/config` | Bootstrap snapshot: resolved configuration, directory paths, provider descriptors, route files, middleware, kernels, scheduler and exception handler. Read by `Application`. |
| `storage/framework/bootstrap/commands` | Command registry metadata and argument definitions. Consumed by the Reactor loader when discovering commands. |
| `storage/framework/bootstrap/routes` | Compiled route metadata. Consumed by the route loader when required. |

These contain **JSON and have no extension**. Their names are not `config.json`, `env.json` or `commands.json`. Command and route artifacts are produced when their loaders persist the registries; enabling compilation does not immediately create every file.

| Envelope field | Meaning |
| --- | --- |
| `__meta__.version` | Cache format version. |
| `__meta__.generatedAt` | Generation time as a Unix timestamp in seconds; not an expiry time. |
| `__meta__.sourcesHash` | Fingerprint of monitored source metadata. |
| `__data__` | Serialized component data. |

The serializer tags supported types such as `Path`, bytes, tuples, sets and enums for reconstruction. Providers and other components are retained as module and class references, not live instances. Writes stage a unique sibling temporary file before replacing the destination. Decoding type references can import modules: accept artifacts only from trusted sources.

The `config` artifact stores **values that became part of configuration**, including those read from `.env`. It does not export every entry from `Env.all()` or all of `os.environ`. A variable unused by configuration is not included merely because it exists in `.env`.

Sensitive values that do participate can be present, including credentials and the application key. JSON and Base64 do not encrypt or authenticate them. Restrict read and write access, exclude artifacts from version control and public directories, and create them separately for each deployment environment. Diagnose with selected non-sensitive keys; do not print the full snapshot or environment.

```python
from orionis.support.structures.freezer import FreezeThaw


def copy_settings(section):
    frozen = FreezeThaw.freeze(section.toDict())
    return FreezeThaw.thaw(frozen)
```

## Loading lifecycle

```mermaid
flowchart TD
    accTitle: From environment values to compiled configuration
    A[Existing bootstrap calls app.compile] --> B{Valid snapshot?}
    B -->|No| C[Discover config and instantiate frozen dataclasses]
    C --> D[Merge fields and validate core sections]
    D --> E[Persist bootstrap and freeze configuration]
    B -->|Yes| F[Restore and freeze bootstrap configuration]
    E --> G[Register providers for this process]
    F --> G
    G --> H[Read app.config in application consumers]
```

On a cold start, `app.create()`:

1. Discovers and imports Python modules under the configured `config` directory. It selects frozen dataclasses declared in each module; imported dataclasses are not local declarations.
2. Instantiates each selected class without arguments. Every required field needs a default or default factory. Use one configuration dataclass per file and unique file stems: `config/reports.py` produces the `reports` section. The class name does not determine that key.
3. Obtains fields with `toDict()` when available, otherwise `dataclasses.asdict()`. File fields override programmatic bootstrap fields within the same section. This is a shallow section merge: a later nested value replaces the earlier one.
4. Constructs built-in configuration entities from the effective fields, validating core sections and filling omitted defaults. Application sections such as `reports` have no built-in schema. Annotations alone do not validate values; retain `Reports.__post_init__()` from the example. A dataclass construction or conversion error is wrapped in `RuntimeError` and prevents normal persistence of that result.
5. Gathers provider metadata, persists the assembled bootstrap when enabled, freezes it and prepares the runtime configuration copy.

On a warm start, `compile()` checks the format, source fingerprint and decoded dictionary. `Application` additionally requires the built-in configuration sections and provider descriptors. A compatible snapshot is restored and committed before later bootstrap setters, which retain cached settings. `create()` skips configuration module discovery, dataclass construction and core-entity construction. Environment reads in those skipped factories do not run again.

This **does not guarantee that no environment API runs anywhere during startup**. Other bootstrap code, imported component references, providers and lifespan callbacks can still access the environment. Providers register for the current process and lifespan callbacks must be registered per process. Keep application consumers on resolved configuration.

The `bootstrap:*` repair commands use a recovery context that skips reading and writing the configuration snapshot, preventing transient repair settings from becoming persisted normal configuration.

```python
from orionis.environment import Env

def reload_in_maintenance():
    if Env.reload():
        return Env.get("REPORT_LIMIT", 25)
    return None
```

```python
from orionis.environment import env


def compare_name(app):
    return env("APP_NAME", "Reports"), app.config("app.name")
```

<a id="runtime-configuration"></a>

## Read configuration while the application runs

Use the complete `docs:environment-report` command from the [application example](/en/environment#reports-example). It receives `IApplication` through injection and prints only `reports.limit` and `reports.enabled`. From the existing application's root, use the native CLI:

```shell
uv run --no-sync orionis docs:environment-report
```

The command uses the existing bootstrap and normal CLI lifecycle. With neither report variable defined, the defaults are `100` and `False`. The optional example assignments `REPORTS_LIMIT=int:100` and `REPORTS_ENABLED=bool:on` resolve to `100` and `True`. This depends on the resolved settings, whether or not a snapshot is used.

`app.config("section.key")` works with or without persistence and returns `None` for an absent path. Its second argument is not a lookup default: it **changes** configuration in memory. `app.config()` exposes the live mapping; avoid dumping it for diagnostics.

JSON type restoration is separate from runtime preparation. `FreezeThaw.freeze()` freezes bootstrap containers and `FreezeThaw.thaw()` creates the runtime copy: frozen sequences become lists. A tuple read through `Env` in configuration is exposed as a `list` through `app.config()`, **even without compiled caching**. Sets and bytes retain their types in this step; sets do not become `frozenset`.

Changing values through `app.config(...)` does not rewrite `.env` or the compiled snapshot. `app.resetRuntimeConfig()` restores a copy of the already loaded bootstrap values; it does not reread the environment. Services that captured earlier settings may need reconstruction or a new process.

```python
def restore_test_configuration(app):
    changed = app.resetRuntimeConfig()
    return changed, app.config("app.name")
```

<a id="refresh-compiled-configuration"></a>

## Environment changes and invalidation

The fingerprint is SHA-1 over sorted, deduplicated resolved file paths, modification times in nanoseconds and sizes. It hashes **metadata, not file contents**; edits preserving size and modification time can escape detection. Each cache object reuses its fingerprint for 0.5 seconds. This interval optimizes rescanning; it is not a configuration TTL. Fresh processes compute their own fingerprint.

| Change | Effect |
| --- | --- |
| A monitored `.env` or Python source changes detectably | The next startup that checks the artifact misses and rebuilds it. An already created application retains its settings. |
| An unmonitored dotenv file or external input changes | That input does not invalidate the artifact. Monitor the file or invalidate explicitly during deployment. |
| Only operating-system variables change | No file fingerprint change. Even a new process can reuse old resolved settings unless its artifact is invalidated. |
| `Env.set(..., only_os=True)` or `Env.unset(..., only_os=True)` runs | After environment-service initialization, it changes only the process environment. It neither invalidates the fingerprint nor reconfigures the existing application. |
| `Env.reload()` runs | It refreshes the selected dotenv snapshot and process environment according to loading rules. It does not rebuild application configuration, providers or services. |

Deploy changed settings by updating their source, invalidating the compiled artifact when monitored metadata will not change, and restarting the application processes and workers that need them. For settings provided exclusively through operating-system variables, **invalidate the old artifact as well as restarting**.

For targeted maintenance, remove the known generated `config` artifact from the effective compiled directory with affected processes stopped; the next startup reconstructs it. Remove the corresponding `commands` or `routes` artifact when changing their inputs. Follow the existing project's path and deployment procedure.

For broader optimization cleanup, run the native CLI from the project root:

```shell
uv run --no-sync orionis optimize:clear
```

`optimize:clear` removes `config`, `commands` and `routes` from the effective compiled directory and also cleans Python bytecode and build artifacts. Review its [complete scope](/en/console/built-in-application) before that broader operation. The next startup or loader access regenerates the relevant files. `optimize` validates Python sources; it is not a dedicated dotenv compilation command.

```python
from orionis.environment import Env

key = "DOCS_REPORT_LIMIT"
if Env.get(key) is None:
    try:
        Env.set(key, 50, "int", only_os=True)
        print(Env.get(key), key in Env.all())
    finally:
        Env.unset(key, only_os=True)
```

## Verify configuration and invalidation

After adding `config/reports.py` from the [application example](/en/environment#reports-example), save this complete test as `tests/environment/test_compiled_configuration.py`. It receives the existing application from the native runner. Its second case uses a separate `FileBasedCache` and owned temporary source; it never edits the application's `.env` or removes its artifacts.

```python
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify resolved settings and source-derived cache invalidation."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from orionis.cache import FileBasedCache
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestCompiledConfiguration(TestCase):
    """Verify configuration through the existing application and an owned cache."""

    def testResolvedReports(self, app: IApplication) -> None:
        """
        Keep resolved report settings independent of later process changes.

        Parameters
        ----------
        app : IApplication
            Existing application injected by the native test runner.

        Returns
        -------
        None
            Assert setting types, bounds and stability in this process.
        """
        limit = app.config("reports.limit")
        enabled = app.config("reports.enabled")
        self.assertIs(type(limit), int)
        self.assertGreaterEqual(limit, 1)
        self.assertLessEqual(limit, 1000)
        self.assertIs(type(enabled), bool)

        with patch.dict(os.environ, {"REPORTS_LIMIT": "int:250"}):
            self.assertEqual(app.config("reports.limit"), limit)
            self.assertIs(app.config("reports.enabled"), enabled)

    def testWatchedSourceInvalidatesArtifact(self) -> None:
        """
        Rebuild an owned artifact after a monitored file changes.

        Returns
        -------
        None
            Assert a warm hit, a process-only hit and a source-change miss.
        """
        with TemporaryDirectory(prefix="orionis-compiled-docs-") as directory:
            root = Path(directory)
            source = root / "reports.env"
            source.write_text("REPORTS_LIMIT=int:100\n", encoding="utf-8")
            before = {"reports": {"limit": 100, "enabled": False}}
            cache = FileBasedCache(
                root / "compiled", "config", monitored_files=[source],
            )
            cache.save(before)

            warm = FileBasedCache(
                root / "compiled", "config", monitored_files=[source],
            )
            self.assertEqual(warm.get(), before)
            with patch.dict(os.environ, {"REPORTS_LIMIT": "int:250"}):
                process_only = FileBasedCache(
                    root / "compiled", "config", monitored_files=[source],
                )
                self.assertEqual(process_only.get(), before)

            source.write_text(
                "REPORTS_LIMIT=int:250\nREPORTS_ENABLED=bool:on\n",
                encoding="utf-8",
            )
            changed = FileBasedCache(
                root / "compiled", "config", monitored_files=[source],
            )
            self.assertIsNone(changed.get())
            after = {"reports": {"limit": 250, "enabled": True}}
            changed.save(after)
            self.assertEqual(changed.get(), after)
```

Run it through the existing application:

```shell
uv run --no-sync orionis tests --start-dir=tests/environment
```

The first case checks the real section's types, bounds and independence from a later process mutation. The second proves the file-cache fingerprint behavior used by compiled configuration: a warm hit, no miss from an operating-system variable alone, then a miss and replacement after a watched file changes. It supplies the sample dictionary explicitly; it does not test configuration discovery or dotenv parsing. Fresh cache instances avoid waiting for the fingerprint rescan interval.

## Errors and operation

- The compiled directory needs creation and write permissions. Write errors or unsupported-value serialization can interrupt startup.
- An absent, empty or unreadable artifact, invalid envelope, different format version, mismatched fingerprint or incomplete core registry permits reconstruction. Malformed JSON, unknown type tags or unresolvable class references can raise decoding or import errors instead. A corrupt artifact can need targeted removal first.
- Do not edit generated files to configure the application. Change configuration sources, invalidate when necessary and restart.
- Do not share a snapshot across installations as a substitute for their bootstrap. It contains resolved paths and references to the application components that produced it.

Continue with [environment reads and types](/en/environment/typed-configuration) or the [component reference](/en/environment/operations-and-reference).
