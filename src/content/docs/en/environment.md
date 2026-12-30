---
title: "Environment"
description: "Consume existing application settings in services and extend environment configuration only when needed."
editUrl: true
lastUpdated: false
---

The environment component interprets `.env` and process values to build application configuration. For example, `REPORTS_LIMIT=int:100` can become the integer limiting a report, instead of repeating a fixed value in every service.

This guide works with **your existing application and Python 3.14 or later**. Run commands at its root containing `pyproject.toml` and `bootstrap/app.py`. Keep its environment, dependencies, `APP_KEY`, bootstrap and current configuration. Start by consuming settings already resolved in this application. Adding a custom section, variables or a diagnostic command is optional.

## From `.env` to configuration

```mermaid
flowchart LR
    accTitle: From environment variables to application settings
    A[Selected .env file] -->|load| B[Process environment]
    A --> F[File snapshot: Env.all]
    B --> C[Env.get or env in config/*.py]
    C --> D[Resolved and validated configuration]
    D --> E[IApplication.config in services and commands]
```

Three reads have different responsibilities:

| API | Reads | Typical use |
| --- | --- | --- |
| `Env.get(key, default)` or `env(key, default)` | That key's current process value, interpreted by Orionis. | Resolve inputs when building `config/*.py`. |
| `Env.all()` | The selected file's in-memory snapshot, with interpreted values. | Controlled diagnostics concerning the file. |
| `app.config("section.field")` | This application's configuration, already resolved during startup or restored from its snapshot. | Consume settings in controllers, commands, jobs and services. |

For service settings, read the environment in `config/` and consume `app.config()` during execution. This keeps configuration consistent with compiled bootstrap. The `Env` API is also available during runtime for explicit environment operations; using it does not reconfigure services automatically. The [operations reference](/en/environment/operations-and-reference) demonstrates that use and its limits.

<a id="environment-service"></a>

## Read existing settings from a service

The application already resolves `app.name`, `app.locale` and `app.timezone`. This report service consumes those settings without editing `.env` or adding a configuration file. Save the following modules under unused names, adapting their imports if necessary:

```python title="app/services/report_context_service.py"
"""Build report metadata using the existing application settings."""

from orionis.foundation.contracts.application import IApplication


class ReportContextService:
    """Select public settings already resolved by the application."""

    def __init__(self, app: IApplication) -> None:
        """Retain the application supplied by the container.

        Parameters
        ----------
        app : IApplication
            Existing application serving this operation.

        Returns
        -------
        None
            Store the current configuration owner.
        """
        self.app = app

    def describe(self) -> dict[str, str]:
        """Build the locale and timezone context for an application report.

        Returns
        -------
        dict[str, str]
            Selected public application settings without credentials.
        """
        return {
            "application": str(self.app.config("app.name")),
            "locale": str(self.app.config("app.locale")),
            "timezone": str(self.app.config("app.timezone")),
        }
```

```python title="app/http/controllers/report_context_controller.py"
"""Expose report context through the existing HTTP application."""

from app.services.report_context_service import ReportContextService
from orionis.http import JSONResponse


class ReportContextController:
    """Read configuration through an injected application service."""

    async def show(self, service: ReportContextService) -> JSONResponse:
        """Return the selected report settings.

        Parameters
        ----------
        service : ReportContextService
            Service constructed by the existing request container.

        Returns
        -------
        JSONResponse
            Selected public settings from this deployment.
        """
        return JSONResponse(service.describe())
```

Append the action to an API route file **already registered** in this application, keeping its groups and access controls:

```python title="routes/api.py"
"""Register the report context action in the current route file."""

from app.http.controllers.report_context_controller import ReportContextController
from orionis.support.facades import Route

Route.get("/reports/context", [ReportContextController, "show"])
```

Use the current server, URL, route prefix and authorization policy to call this action. Its output reflects this deployment's current settings; it does not assume a specific name, locale or timezone. The request container constructs both concrete classes and supplies `IApplication`; no provider or bootstrap replacement is required. Do not expose arbitrary configuration or secrets through an endpoint.

<a id="reports-example"></a>

## Optional: define a custom report section

The remainder explains how to add **new application settings**, only if that is the feature you are implementing. It is not a prerequisite for the service above. Reuse an existing equivalent section when available.

## 1. Define the variables

After adding the optional `config/reports.py` module below, its defaults are limit `100` and feature disabled (`False`) when the corresponding variables are absent. A missing section by itself does not install these defaults. To customize them, add **only these keys** to the existing root `.env`, preserving its other content:

```dotenv
REPORTS_LIMIT=int:100
REPORTS_ENABLED=bool:on
```

These entries produce configuration values `100` and `True`. API names must match `[A-Z][A-Z0-9_]*`: `REPORTS_LIMIT` is valid; `reports_limit`, `1REPORT` and `REPORTS-LIMIT` are not. `int:` and `bool:` belong to the value.

Document the new keys with sample values in the project's existing reference file: `.env.reference` in the stock skeleton, or `.env.example` if your application uses that name. Each deployment's `.env` may contain secrets: keep it out of Git and avoid printing the complete file. Orionis includes `python-dotenv`; this feature needs no additional dependency installation.

## 2. Read values from `config/`

The public import is `from orionis.environment import Env, env`. Both forms perform the same lookup: `env()` delegates to `Env.get()`.

Add this complete module as `config/reports.py`, or under your application's registered `config` path. If that section already exists, merge fields while preserving its settings, or choose another name and update consumers:

```python
# ruff: noqa: FBT003, PLR2004
# Preserve positional values in the documented config and environment APIs.
# Keep expected fixture values visible in documentation assertions.
"""Resolve and validate the application's report settings."""

from dataclasses import dataclass, field

from orionis.environment import Env, env


@dataclass(frozen=True, kw_only=True)
class Reports:
    """Define the report limits consumed by application services."""

    limit: int = field(default_factory=lambda: Env.get("REPORTS_LIMIT", 100))
    enabled: bool = field(default_factory=lambda: env("REPORTS_ENABLED", False))

    def __post_init__(self) -> None:
        """Reject invalid types and limits before publishing configuration.

        Returns
        -------
        None
            Keep the validated immutable settings.

        Raises
        ------
        TypeError
            If the limit is not an integer or enabled is not a boolean.
        ValueError
            If the limit is outside 1 through 1000.
        """
        if type(self.limit) is not int:
            message = "REPORTS_LIMIT must resolve to an integer."
            raise TypeError(message)
        if not 1 <= self.limit <= 1000:
            message = "REPORTS_LIMIT must be between 1 and 1000."
            raise ValueError(message)
        if type(self.enabled) is not bool:
            message = "REPORTS_ENABLED must resolve to a boolean."
            raise TypeError(message)
```

Orionis discovers frozen dataclasses declared in configuration modules and constructs them without arguments. Keep one dataclass per section, with defaults for its fields. The module name determines the section: `reports.py` produces `reports.limit` and `reports.enabled`. Fields become a dictionary; `app.config()` does not return the `Reports` instance.

`default_factory` defers each lookup until instance construction. An `int` or `bool` annotation **does not validate or convert by itself**: `Env` interprets the input and `__post_init__()` validates this custom section's rules. A boolean limit is rejected even though Python treats `bool` as an `int` subtype. Invalid values are not hidden behind defaults.

A default covers only an absent key. `REPORTS_LIMIT=` or `REPORTS_LIMIT=null` resolve to `None` and this example rejects them. `REPORTS_LIMIT=int:many` fails conversion. See [typed configuration](/en/environment/typed-configuration) for the ten prefixes, blank values, collections, paths and Base64.

<a id="3-consume-resolved-configuration"></a>

## 3. Optionally inspect the custom section with a command

Save this complete command as `app/console/commands/environment_report_command.py`, under the configured command directory. If you need to enable that context, see [bootstrap:console](/en/console/built-in-bootstrap#command-bootstrap-console) and retain current registrations:

```python
"""Inspect selected report settings from the existing application's CLI."""

from json import dumps

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class EnvironmentReportCommand(BaseCommand):
    """Print only the two non-secret report settings."""

    signature: str = "docs:environment-report"
    description: str = "Show the resolved report configuration."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Read report settings from the application configuration.

        Parameters
        ----------
        app : IApplication
            Existing application injected by the console dispatcher.

        Returns
        -------
        int
            Zero after displaying the selected report settings.
        """
        settings = {
            "limit": app.config("reports.limit"),
            "enabled": app.config("reports.enabled"),
        }
        self.writeLine(dumps(settings, sort_keys=True))
        return 0
```

```shell
uv run orionis docs:environment-report
```

Without the two example variables it prints `{"enabled": false, "limit": 100}`; with the `.env` fragment above it prints `{"enabled": true, "limit": 100}`. The command receives `IApplication` through injection and selects only two non-secret settings. It does not access `Env`, expose credentials or generate a business report. The same reading pattern works in an injected controller or job.

Start a new process after adding the module or editing its inputs. If the application uses compiled configuration, check its invalidation paths; changes must participate in the fingerprint to rebuild the snapshot. The [compilation guide](/en/environment/compiled-configuration) distinguishes file changes from external process variables.

<a id="test-the-example-in-the-application"></a>

## Optional: test the custom section and diagnostic command

Only after adding the optional `Reports` section and its diagnostic command, save `tests/environment_docs/test_reports_config.py` with this content. It checks real configuration without assuming another deployment's values or changing its `.env`:

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Verify report configuration through the application's native runner."""

from contextlib import redirect_stdout
from io import StringIO
from json import loads

from config.reports import Reports
from orionis.console.core.contracts.reactor import IReactor
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestReportsConfiguration(TestCase):
    """Verify typed settings, validation and the registered consumer."""

    def testResolvedSettings(self, app: IApplication) -> None:
        """Inspect only the report section resolved by bootstrap.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native runner.

        Returns
        -------
        None
            Assert actual types and the configured report range.
        """
        limit = app.config("reports.limit")
        self.assertIs(type(limit), int)
        self.assertGreaterEqual(limit, 1)
        self.assertLessEqual(limit, 1000)
        self.assertIs(type(app.config("reports.enabled")), bool)

    def testRejectedSettings(self) -> None:
        """Reject invalid custom settings without changing the environment.

        Returns
        -------
        None
            Assert both type validation and the allowed numeric range.
        """
        with self.assertRaises(TypeError):
            Reports(limit=True, enabled=False)
        with self.assertRaises(ValueError):
            Reports(limit=0, enabled=False)
        with self.assertRaises(TypeError):
            Reports(limit=100, enabled="on")

    async def testConsumer(self, app: IApplication, reactor: IReactor) -> None:
        """Dispatch the command against the current resolved configuration.

        Parameters
        ----------
        app : IApplication
            Existing application supplying the expected report section.
        reactor : IReactor
            Dispatcher using the application's command registry.

        Returns
        -------
        None
            Assert the exit code and the two selected JSON fields.
        """
        output = StringIO()
        with redirect_stdout(output):
            status = await reactor.call("docs:environment-report")
        self.assertEqual(status, 0)
        self.assertEqual(loads(output.getvalue()), {
            "limit": app.config("reports.limit"),
            "enabled": app.config("reports.enabled"),
        })
```

```shell
uv run orionis tests --start-dir tests/environment_docs/test_reports_config.py --no-panel
```

The native runner starts the project context and injects its services. If your application declares its own `tests` signature, use `uv run orionis test` with the same options. You do not need to construct another `Application` or manage its event loop.

## How `.env` is selected and loaded

The first successful `DotEnv` construction, including a facade call, selects one file for the process:

1. By default it resolves `.env` in the working directory at that moment. Run the CLI at the application root for that reason.
2. If the file is absent it attempts to create an empty one; its parent must exist and permit writing.
3. It loads assignments into the process, overwriting matching keys. If a name exists in both the system and file, **the `.env` assignment takes precedence**.
4. It keeps a separate snapshot for `Env.all()`. `Env.get()` consults the process on each read.

System-only variables can also be read. See [operations](/en/environment/operations-and-reference) for `${NAME}` interpolation, entries without `=`, `PYTHON_DOTENV_DISABLED`, writes and reloads. Changing directory or later calling `DotEnv(another_path)` does not switch the selected file. Do not attempt to redirect an active application's singleton to test another file.

```python
from orionis.environment import Env

def reload_in_maintenance():
    if Env.reload():
        return Env.get("REPORT_LIMIT", 25)
    return None
```

## Defaults and changes

The second argument to `Env.get()` or `env()` is returned unchanged only when the key is absent. A blank or null entry can return `None`; invalid typed input raises its error. Use `str:` to preserve text resembling a literal, for example `str:false` or `str:007`.

Editing `.env`, calling `Env.set()` or calling `Env.reload()` does not automatically rebuild `app.config()` or services that already captured their options. Changing `app.config()` also does not persist to `.env` or update every existing instance. To deploy new settings, apply invalidation and restart the processes consuming them.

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

## Continue with the guide

- [Variables and typed configuration](/en/environment/typed-configuration): inference, ten prefixes and value validation.
- [Compilation and persistence](/en/environment/compiled-configuration): existing bootstrap, snapshots and invalidation.
- [Operations and reference](/en/environment/operations-and-reference): reads, mutations, file selection, reloads and keys.
