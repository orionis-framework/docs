---
title: "Connection management"
description: "Lazy resolution, names, injection, runtime registration and the ConnectionManager API."
editUrl: true
lastUpdated: false
---

Each registered name selects settings and a reusable `Connection` object, not one permanently open database session. The manager caches objects; actual engines open lazily on first database work. A successful `connection()` call is not a health check.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

## Per-operation selection

The command demonstrates three equivalent ways to select a registered target. `DB.connection(name)` returns an ORM gateway, while `manager.connection(name)` returns `IConnection`. A gateway builds row queries; the direct connection accepts SQL strings or structured plans.

| Entry | Selection |
| --- | --- |
| `DB.table("notes", connection="reporting")` | The fresh builder captures `reporting`. |
| `DB.connection("reporting").table("notes")` | A separate gateway scopes future operations to that name. |
| `await DB.select(sql, bindings, name="reporting")` | Per-call override for a raw operation. |
| `manager.connection("reporting")` | The cached direct connection object. |

Explicit names take precedence over a gateway's name, then the current migration/seeder connection, then the manager default. Do not change the shared default to route a single request or tenant. All operations in one transaction must select the same connection and remain in its owning task.

## Registering a second connection

For a durable application-owned target, create `app/providers/reporting_provider.py`:

```python
"""Register a stable named database during application startup."""

from orionis.container.providers import ServiceProvider
from orionis.database.contracts import IConnectionManager
from orionis.environment import Env
from orionis.foundation.config.database import SQLite


class ReportingProvider(ServiceProvider):
    """Register application-owned settings before requests use them."""

    async def boot(self) -> None:
        """Add the reporting database without changing the default connection.

        Returns
        -------
        None
            Publish validated settings in the application's registry.
        """
        manager = await self.app.make(IConnectionManager)
        settings = SQLite(database=Env.get("REPORTING_DB_DATABASE", "database/reporting.sqlite"))
        if manager.hasConnection("reporting"):
            raise RuntimeError("The reporting connection name is already registered")
        manager.addConnection("reporting", settings.toDict())
```

Add `ReportingProvider` to the existing `app.withProviders(...)` call before `app.create()` in `bootstrap/app.py`. Keep other providers. The parent `database` directory must exist. Optional `REPORTING_DB_DATABASE` belongs to this application example, not the stock template's native keys. Settings are published once during boot; registration does not create tables.

Alternatively, add `reporting=SQLite(...)` inside the existing `Connections(...)` factory in `config/database.py`. Additional public names survive entity `toDict()`, but the typed `Database.default` field accepts only the six built-in names. Explicitly select custom names or set a registered runtime default deliberately during startup. Runtime `addConnection()` validates the name/mapping, not every backend option; using a typed entity first supplies that validation.

```python
from app.providers.reporting_provider import ReportingProvider

app.withProviders(ReportingProvider)
app.create()
database_config = app.config("database")
```

## ConnectionManager

`ConnectionManager(app: IApplication)` consumes `app.config("database")` as a `Database` entity or dictionary. The container registers it as an `IConnectionManager` singleton. These are all its public methods:

### connection()

```text
def connection(self, name: str | None = None) -> IConnection:
```

Resolves `name` or the default and caches `Connection` on first access. No I/O yet. Unknown name: `ConnectionNotFoundException`. Invalid driver: `UnsupportedDriverException` during construction.

```python
report = manager.connection("reporting")
print(report.getName())  # reporting
```

### addConnection()

```text
def addConnection(self, name: str, config: dict[str, Any]) -> None:
```

Registers or replaces settings; empty names raise `ValueError` and non-`dict` settings raise `TypeError`. Retains the supplied dictionary. A cached connection keeps its previous copy until disposed.

```python
if not manager.hasConnection("sample_notes"):
    manager.addConnection("sample_notes", {"driver": "sqlite", "database": ":memory:"})
    print(manager.connection("sample_notes").getName())
```

### hasConnection()

```text
def hasConnection(self, name: str) -> bool:
```

Checks registration rather than connectivity. Name lookup is case-sensitive.

```python
if manager.hasConnection("reporting"):
    report = manager.connection("reporting")
    print(report.getName())
```

### getDefaultName()

```text
def getDefaultName(self) -> str:
```

Returns the configured default, preserving an exact registered name and its case. If the configured name is absent, construction tries its lowercase spelling. This does not open a physical connection.

```python
name = manager.getDefaultName()
print(name)
```

### setDefaultName()

```text
def setDefaultName(self, name: str) -> None:
```

Selects a registered name or raises `ConnectionNotFoundException`. Changes future unnamed operations, not builders with a captured connection.

Use a single-task test process with the reporting connection registered.

```python
previous = manager.getDefaultName()
try:
    manager.setDefaultName("reporting")
    print(manager.connection().getName())  # reporting
finally:
    manager.setDefaultName(previous)
```

### configFor()

```text
def configFor(self, name: str | None = None) -> dict[str, Any]:
```

Returns the registered dictionary, not a copy. Unknown name: `ConnectionNotFoundException`. Copy with `dict(...)` before customization. It can contain passwords: never expose it to clients.

```python
settings = dict(manager.configFor("reporting"))
print(settings["driver"])
```

### disconnect()

```text
async def disconnect(self, name: str | None = None) -> None:
```

A name removes and disposes that cached instance; an uncached name is a no-op. `None` clears the cache and attempts every cached connection, even if an earlier disposal fails. Cancellation takes precedence; otherwise the first failure propagates and secondary failures are reported centrally. Configuration remains registered. Dispose during shutdown or controlled reconfiguration, not after each request.

```python
if manager.hasConnection("sample_notes"):
    await manager.disconnect("sample_notes")
```

## Constructor and method injection


`IConnection` represents a specific connection; there is no single automatic binding that arbitrarily chooses a name. Inject the manager or register your own binding.

After replacing cached settings, call `await manager.disconnect(name)` before resolving again. An older `Connection` reference can recreate an engine with its old settings: registration updates do not update existing references. Do not dispose shared services while other tasks use them.


## Optional CLI connection verification

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Start with [the current application's setup](/en/database#database-demo). Save the entire module below as `app/console/commands/connection_demo_command.py`, creating directories if needed. It uses temporary SQLite files, needs no migrations or external server, and leaves the application's default connection unchanged.

```python
"""Check named database connections in an isolated application command."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.foundation.config.database import SQLite
from orionis.support.facades import DB


class ConnectionDemoCommand(BaseCommand):
    """Demonstrate registration, selection and controlled reconfiguration."""

    signature: str = "database:connections-demo"
    description: str = "Check isolated SQLite connection names."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Check two temporary stores without changing the application's default.

        Parameters
        ----------
        manager : IConnectionManager
            Shared connection registry supplied by the container.

        Returns
        -------
        int
            Zero when every demonstrated behavior matches its contract.
        """
        names = ("docs_primary", "docs_reporting")
        if any(manager.hasConnection(name) for name in names):
            message = "The demonstration connection names are already registered"
            raise RuntimeError(
                message,
            )
        checks: dict[str, bool] = {}
        default = manager.getDefaultName()
        with TemporaryDirectory(prefix="orionis-connections-") as directory:
            try:
                for name, value in zip(names, ("primary", "reporting"), strict=True):
                    settings = SQLite(database=str(Path(directory) / f"{name}.sqlite"))
                    manager.addConnection(name, settings.toDict())
                    connection = manager.connection(name)
                    await connection.statement(
                        "CREATE TABLE notes (body TEXT NOT NULL)",
                    )
                    await connection.execute(
                        "INSERT INTO notes (body) VALUES (:body)",
                        {"body": value},
                    )
                first = manager.connection(names[0])
                checks["cached object"] = first is manager.connection(names[0])
                rows = await DB.select("SELECT body FROM notes", name=names[1])
                checks["raw selection"] = rows == [{"body": "reporting"}]
                row = await DB.connection(names[0]).table("notes").first()
                checks["gateway selection"] = (
                    row is not None and row["body"] == "primary"
                )
                row = await DB.table("notes", connection=names[1]).first()
                checks["builder selection"] = (
                    row is not None and row["body"] == "reporting"
                )
                replacement = SQLite(
                    database=str(Path(directory) / "replacement.sqlite"),
                )
                manager.addConnection(names[0], replacement.toDict())
                checks["replacement retains cached object"] = (
                    manager.connection(names[0]) is first
                )
                await manager.disconnect(names[0])
                checks["disconnect retains registration"] = manager.hasConnection(
                    names[0],
                )
                checks["resolve after disconnect"] = (
                    manager.connection(names[0]) is not first
                )
                checks["default unchanged"] = manager.getDefaultName() == default
            finally:
                for name in names:
                    await manager.disconnect(name)
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis database:connections-demo
```

All eight lines must end in `OK`: cached object, raw selection, gateway selection, builder selection, replacement retains cached object, disconnect retains registration, resolve after disconnect, default unchanged. Every run creates and removes its own temporary files; no account data or credentials are printed.
