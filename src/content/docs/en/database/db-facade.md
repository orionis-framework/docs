---
title: "DB facade"
description: "All eleven DB gateway methods: signatures, parameters, results, errors and examples."
editUrl: true
lastUpdated: false
---

The `DB` facade is the application's model-less query entry point. It resolves a gateway backed by the registered connection manager. It does not represent an ORM model or a physical SQL checkout. Use it after application startup, for example inside a command or controller invoked by Orionis.

Start with the [existing application](/en/database#database-demo). This chapter creates its own temporary SQLite file and named connection. It needs no user model, migration or pre-existing table and does not modify the default database.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

## Distinguish gateway, builder and connection

| Entry | Object / result |
| --- | --- |
| `await DB.resolve()` or injected `IQueryBuilder` | Application singleton gateway. |
| `DB.connection(name)` | New gateway scoped to a registered name; no global default mutation. |
| `DB.table(name, alias=None, connection=None)` | Fresh `IRawQueryBuilder`, with no SQL execution yet. |
| `manager.connection(name)` | Cached native `IConnection` with engine checkout and transaction ownership. |
| `await db.select(sql, bindings)` | Materialized `list[dict]` for handwritten SQL. |
| `await db.execute(sql, bindings)` | Driver row count; not a new record or portable inserted-ID API. |
| `await db.statement(sql, bindings)` | Success `bool` when the result can be discarded. |

For application code, inject `IQueryBuilder` from `orionis.orm.contracts.query_builder` or use `DB`; no custom provider is needed. Inject `IConnectionManager` when connection registry/lifecycle operations are genuinely required. Direct Python calls do not inject dependencies automatically.

```python
from orionis.support.facades import DB

gateway = await DB.resolve()
print(gateway.getDefaultName())
```

## Connection precedence

Raw `select(sql, bindings=None, name=None)`, `execute(...)` and `statement(...)` accept an explicit `name` that overrides the gateway. `table(name, *, alias=None, connection=None)` uses `connection`. Without it, a table builder captures the gateway name, active migration connection or manager default **when constructed**. Later changing the default does not retarget that existing builder.

Entering a named transaction does not change the connection of unrelated unnamed `DB` calls. Keep the named gateway for every participating query. `setDefaultName(name)` changes the manager's default for other consumers; do not use it for per-request tenant routing. `connection(name)` returns a scoped gateway instead.

`DB.getDefaultName() -> str` reads the current default name. `DB.setDefaultName(name: str) -> None` changes it globally for the manager. `DB.connection("missing")` can construct a gateway before registration is checked; resolution by an operation then raises `ConnectionNotFoundException`. Query construction can raise `InvalidQueryException`; SQL failures can become sanitized `QueryException`, while transaction ownership/control failures use `TransactionException`. Do not expose SQL, bindings or credentials in public responses.

Only change a shared default during isolated initialization, before serving requests.

```python
original = DB.getDefaultName()
try:
    DB.setDefaultName("docs_queries")
    print(await DB.table("products").count())
finally:
    DB.setDefaultName(original)
```

## Table names and typed columns

`table()` accepts a logical name, including `"sales.products"`, or a `TableDefinition` with declared columns. The compiler preserves the schema and applies configured prefixes to the table component. SQL written by hand uses the physical identifiers you supply. SQL aliases are separate; qualify references consistently.

Named-table builders reflect physical temporal types on the executing connection. SQLite `DATE`, `TIME`, `DATETIME` and `TIMESTAMP` declarations can return Python dates, times or application-local datetimes. Text/untyped expressions retain their native representation. A standalone date/time keeps its civil value; an untyped Python datetime binding uses offset-less application-local time. Handwritten SQL follows the engine's own rules.

An explicit `TableDefinition` supplies column types without relying on a named table's catalog inference. On a booted application, this complete helper can be saved as `app/services/event_queries.py`; it assumes an existing `events(occurred_at)` table and does not create it:

```python
"""Query an existing event table with an explicit datetime column type."""

from datetime import datetime

from orionis.orm import DateTime
from orionis.orm.schema import TableDefinition
from orionis.support.facades import DB
from orionis.support.types.collection import Collection

EVENTS = TableDefinition(name="events", columns={"occurred_at": DateTime()})


async def events_from(start: datetime) -> Collection[dict[str, object]]:
    """Return events at or after an application datetime.

    Parameters
    ----------
    start : datetime
        Lower bound for the existing event table.

    Returns
    -------
    Collection[dict[str, object]]
        Matching typed rows for the caller.
    """
    return await DB.table(EVENTS).where("occurred_at", ">=", start).get()
```

Catalog metadata is reused on a checked-out connection until catalog/search-path changes invalidate it. A wildcard follows visible catalog columns; an engine-accessible hidden column may be requested explicitly. The final SQL can differ from a logical preview. A binary column read by name is not implicitly unpickled; only decode explicitly typed, trusted pickle storage.

## Transaction control

`transaction(name=None)` → `ITransaction`; `await beginTransaction(name=None)`, `await commit(name=None)`, `await rollback(name=None)` → `None`.

Keep the same connection and task. See the complete [transaction example](/en/database/transactions). Do not dispose the application singleton after a request; dispose only connections/resources you own.

<!-- Preserve established links to this chapter. -->

```python
async with DB.transaction("docs_queries"):
    count = await DB.connection("docs_queries").table("products").count()
    print(count)

await DB.beginTransaction("docs_queries")
try:
    await DB.connection("docs_queries").table("notes").insert({"body": "Draft"})
except BaseException:
    await DB.rollback("docs_queries")
    raise
else:
    await DB.commit("docs_queries")
```

<a id="connection-and-table-selection"></a>
<a id="connection"></a>
<a id="table"></a>
<a id="getdefaultname"></a>
<a id="setdefaultname"></a>
<a id="parameterized-sql"></a>
<a id="select"></a>
<a id="execute"></a>
<a id="statement"></a>
<a id="transaction"></a>
<a id="begintransaction"></a>
<a id="commit"></a>
<a id="rollback"></a>
<a id="injection-and-construction"></a>
<a id="db"></a>
<a id="querybuilder"></a>

## Prepare reusable example data

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Create `app/services/query_demo.py` with this complete module. The later query chapters reuse it. Its fixed connection name is reserved for the demonstration; it refuses to replace an existing registration. Run each command through a fresh CLI invocation.

<a id="query-demo-data"></a>

```python
"""Prepare isolated SQLite data for the database query chapters."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.database.contracts import IConnectionManager
from orionis.orm.contracts.query_builder import IQueryBuilder
from orionis.support.facades import DB


@asynccontextmanager
async def query_demo_database(
    manager: IConnectionManager,
) -> AsyncIterator[IQueryBuilder]:
    """Yield a named gateway with synthetic tables and dispose its database.

    Parameters
    ----------
    manager : IConnectionManager
        Application registry supplied by the container.

    Yields
    ------
    IQueryBuilder
        Gateway restricted to the temporary demonstration connection.
    """
    name = "docs_queries"
    if manager.hasConnection(name):
        message = "The demonstration connection name is already registered."
        raise ValueError(message)
    with TemporaryDirectory(prefix="orionis-query-demo-") as directory:
        manager.addConnection(
            name,
            {
                "driver": "sqlite",
                "database": str(Path(directory) / "queries.sqlite"),
                "prefix": "",
            },
        )
        connection = manager.connection(name)
        try:
            await connection.statement(
                (
                    "CREATE TABLE categories (id INTEGER PRIMARY KEY, name TEXT "
                    "NOT NULL, parent_id INTEGER)"
                ),
            )
            await connection.statement(
                (
                    "CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT "
                    "NOT NULL, price INTEGER NOT NULL DEFAULT 0, stock INTEGER "
                    "NOT NULL DEFAULT 0, reserved INTEGER NOT NULL DEFAULT 0, "
                    "active BOOLEAN NOT NULL DEFAULT 1, category_id INTEGER, "
                    "description TEXT DEFAULT 'fallback', created_at DATETIME)"
                ),
            )
            await connection.statement(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)",
            )
            for category in (
                {"id": 1, "name": "Books", "parent_id": None},
                {"id": 2, "name": "Accessories", "parent_id": 1},
                {"id": 3, "name": "Unused", "parent_id": None},
            ):
                await connection.execute(
                    (
                        "INSERT INTO categories (id, name, parent_id) VALUES (:id, "
                        ":name, :parent_id)"
                    ),
                    category,
                )
            records = (
                (1, "Orionis kit", 20, 5, 1, True, 1, None),
                (2, "Python guide", 15, 0, 0, True, 1, "paper"),
                (3, "Orionis pro", 100, 8, 2, False, 2, "digital"),
                (4, "Plain pack", 5, 2, 3, False, None, None),
            )
            for (
                identifier,
                title,
                price,
                stock,
                reserved,
                active,
                category_id,
                description,
            ) in records:
                await connection.execute(
                    (
                        "INSERT INTO products (id, name, price, stock, reserved, "
                        "active, category_id, description, created_at) VALUES (:id, "
                        ":name, :price, :stock, :reserved, :active, :category_id, "
                        ":description, :created_at)"
                    ),
                    {
                        "id": identifier,
                        "name": title,
                        "price": price,
                        "stock": stock,
                        "reserved": reserved,
                        "active": active,
                        "category_id": category_id,
                        "description": description,
                        "created_at": "2026-01-01 12:00:00",
                    },
                )
            yield DB.connection(name)
        finally:
            await manager.disconnect(name)
```

The temporary file contains only the synthetic tables below. It is removed after the owned connection is disposed; application databases are not dropped or truncated. This is a learning fixture, not an application connection-management pattern.

Save `app/console/commands/db_facade_demo_command.py`:

```python
"""Check db:facade-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from datetime import datetime
from orionis.support.facades import DB

ACTIVE_FILTER = True


class DbFacadeDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:facade-demo"
    description: str = "Run the isolated db:facade-demo example."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Execute the documented example with an application-managed connection.

        Parameters
        ----------
        manager : IConnectionManager
            Native connection registry supplied by the application container.

        Returns
        -------
        int
            Return zero after completing the demonstration.
        """
        async with query_demo_database(manager) as db:
            before = DB.getDefaultName()
            rows = await db.select(
                "SELECT id FROM products WHERE stock > :minimum ORDER BY id",
                {"minimum": 0},
            )
            self.writeLine(f"raw_ids={[row['id'] for row in rows]}")
            items = (
                await db.table("products")
                .where("active", ACTIVE_FILTER)
                .orderBy("id")
                .get()
            )
            self.writeLine(f"builder_ids={[row['id'] for row in items]}")
            self.writeLine(
                (
                    "gateway_is_not_connection="
                    f"{db is not manager.connection('docs_queries')}"
                ),
            )
            self.writeLine(f"default_unchanged={before == DB.getDefaultName()}")
            typed = await db.table("products").where("id", 1).first()
            self.writeLine(
                f"reflected_datetime={isinstance(typed['created_at'], datetime)}",
            )
        return 0
```

```shell
uv run orionis db:facade-demo
```

Expected output:

```text
raw_ids=[1, 3, 4]
builder_ids=[1, 2]
gateway_is_not_connection=True
default_unchanged=True
reflected_datetime=True
```
