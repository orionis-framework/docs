---
title: "Database"
description: "Query the current application connection from services and controllers, and extend its SQL schema only when the feature requires it."
editUrl: true
lastUpdated: false
---

Orionis integrates SQL queries, connections, transactions and schema evolution into the current application runtime. Use the existing engine and connection; SQLite is only an included alternative for optional isolated checks at the end.

`DB.table(...)` works with rows without requiring an ORM model. [ORM models](/en/orm) add entity state, casts, events, scopes and relationships on top of the same connection infrastructure. The primary example reads an existing catalog through an application service; the separate optional fixture creates only its own synthetic table and files.

## Vocabulary before the first query

| Term | Meaning in this block |
| --- | --- |
| Driver | Backend integration, such as SQLite, PostgreSQL or Oracle. |
| Connection name | Application registry key such as `sqlite` or `reporting`, distinct from a physical server session. |
| Table | Stored rows with declared columns, keys and constraints. |
| Database schema | A SQL namespace such as `sales`; on SQLite, the usual namespace is `main`. This is separate from an input-validation Schema. |
| Query builder | Object that describes SQL operations before execution. |
| Binding | Data supplied separately from SQL text through a parameter. |
| Migration | Versioned `up()`/`down()` step tracked on the selected database. |
| Seeder | Tracked application-data step run after its required tables exist. |
| Transaction | Unit of work on one selected connection and its owning task. |

<a id="database-demo"></a>

<a id="prepare-a-local-sqlite-project"></a>

## Query from the current service and controller

Use the connection your application already configures and inject `IQueryBuilder` into the service that needs data. This case assumes its domain already has a `products` table with `id`, `name` and `stock`; adapt those names to your existing schema. Do not run a migration or change the default connection just to copy a query. If you need disposable sample data, use only the optional SQLite check at the end.

Save `app/services/stock_catalog.py`:

```python
"""Read public inventory fields through the configured application gateway."""

from orionis.orm.contracts.query_builder import IQueryBuilder


class StockCatalog:
    """Read a bounded inventory catalog without changing its connection."""

    def __init__(self, db: IQueryBuilder) -> None:
        """Retain the query gateway supplied by the application container.

        Parameters
        ----------
        db : IQueryBuilder
            Gateway using the application's configured default connection.

        Returns
        -------
        None
            Store the dependency for later queries.
        """
        self._db = db

    async def inStock(self) -> list[dict[str, object]]:
        """Read at most twenty products with positive stock.

        Returns
        -------
        list of dict
            Explicit public product identifiers, names and stock counts.
        """
        rows = await (
            self._db.table("products")
            .select("id", "name", "stock")
            .where("stock", ">", 0)
            .orderBy("id")
            .limit(20)
            .get()
        )
        return [
            {"id": row["id"], "name": row["name"], "stock": row["stock"]}
            for row in rows
        ]
```

In `app/http/controllers/stock_catalog_controller.py`, or the controller already serving that resource:

```python
"""Expose a bounded catalog through the current application's HTTP runtime."""

from app.services.stock_catalog import StockCatalog
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class StockCatalogController(BaseController):
    """Delegate catalog reads to the application's query service."""

    async def index(self, catalog: StockCatalog) -> JSONResponse:
        """Return the catalog's explicitly selected public fields.

        Parameters
        ----------
        catalog : StockCatalog
            Application service resolved by the current container.

        Returns
        -------
        JSONResponse
            Bounded catalog data without model-wide serialization.
        """
        return JSONResponse({"products": await catalog.inStock()})
```

Integrate the action into the existing route group that already enforces your catalog’s authentication and authorization. This declaration shows the final path; retain the middleware and organization or tenant filters appropriate to your data. Do not make it public just to run the example. If the group already adds `/api`, avoid duplicating that prefix:

```python
"""Append the catalog endpoint to the application's existing route file."""

from app.http.controllers.stock_catalog_controller import StockCatalogController
from orionis.support.facades import Route


Route.get("/api/catalog/stock", [StockCatalogController, "index"])
```

The current container constructs the service and resolves its dependencies from annotations imported at runtime. The service bounds the response and selects public fields; that selection does not replace authorization. Try the route using your application’s existing server, origin and credentials. An empty collection is valid and does not require seeding rows. The following sections explain the layers before presenting an isolated check.

## Architecture

```mermaid
flowchart TD
    accTitle: From application query to SQL database
    accDescr: Configuration selects named connections; DB, models and schema definitions reach the compiler and an engine, which performs I/O on the selected database.
    A["Environment and typed database configuration"] --> B["ConnectionManager"]
    C["DB row builder or ORM model query"] --> D["Query plan"]
    E["Schema blueprint or versioned table definition"] --> F["SQLCompiler"]
    D --> F
    B --> G["Named Connection"]
    F --> G
    G --> H["Async engine or worker-backed driver"]
    H --> I["SQLite file or database server"]
```

`DB` is a facade for the model-less query gateway. `DB.connection(name)` selects a gateway, while `IConnectionManager.connection(name)` resolves the lower-level cached `Connection`. They have different method contracts. `Schema` imported from `orionis.support.facades` manages SQL tables; `Schema` imported from `orionis.schemas` describes validation records. See [connection management](/en/database/connections), [facade methods](/en/database/db-facade) and [runtime APIs](/en/database/runtime-api).

## Tables inside a schema

A connection name selects a configured database target; a SQL schema is a namespace inside that target. For an existing server-side table, `DB.connection("reporting").table("sales.products")` selects both. It requires a registered `reporting` connection and that table; this expression does not create either. The [query-builder guide](/en/database/query-builder) explains qualified names and aliases. The initial SQLite exercise uses its default namespace.

## Lifecycle

1. Application startup loads and validates settings without proving connectivity or credentials.
2. Resolving a connection name creates and caches a `Connection`; its engine opens lazily when I/O is needed.
3. Outside an explicit transaction, each SQL operation owns a checkout and temporary transaction, settles it and releases it after buffering its results.
4. Inside a transaction, sequential operations in its owning task reuse its checkout. Starting child tasks does not share the parent's transaction safely.
5. After successful commit, a later process can read the persisted SQLite file. A memory database has a different lifetime.
6. The lifetime owner disconnects resources when finished. Disposing a shared connection during another operation is not a readiness or per-request cleanup mechanism.

The [transaction guide](/en/database/transactions) covers savepoints, backend DDL differences and cancellation after commit submission. Other engines require real infrastructure tests before relying on a SQLite observation.

## Guides and reference

| Next goal | Guide |
| --- | --- |
| Select an engine and install its dependencies | [Drivers](/en/database/drivers) |
| Set all environment options and named targets | [Configuration](/en/database/configuration) and [connections](/en/database/connections) |
| Use DB or execute parameterized SQL | [Facade](/en/database/db-facade) and [raw queries](/en/database/raw-queries) |
| Read rows, filter and combine tables | [Builder](/en/database/query-builder), [filters](/en/database/query-filters), [joins and subqueries](/en/database/joins-and-subqueries) |
| Write data and group operations | [Writes](/en/database/query-writes) and [transactions](/en/database/transactions) |
| Define and evolve tables | [Schemas](/en/database/schema), [column types](/en/database/column-types), [modifiers](/en/database/schema-modifiers), [alterations](/en/database/schema-alterations) |
| Deploy versioned changes and initial data | [Migrations](/en/database/migrations), [seeders](/en/database/seeders) and [commands](/en/database/commands) |
| Inspect supported behavior and lower-level contracts | [Dialects](/en/database/dialects-and-production), [runtime API](/en/database/runtime-api), [plans](/en/database/query-plans) |

These database guides describe rows and SQL infrastructure. Continue with [ORM](/en/orm) for model attributes, events, scopes, relationships and factories.

## Optional verification with isolated SQLite

This entire walkthrough is optional. Use it only when you want an independent synthetic table to verify the exact API without business data. Review reserved aliases and paths first; retain the current default connection, models, migrations and server. The files, direct migration and commands in this block are verification fixtures, not prerequisites for the service above or deployment steps.

### Prepare a dedicated SQLite connection

Work from the root of your **existing Orionis application**, using its current environment and configuration. Inspect the installed version without changing dependencies:

```shell
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

Preserve your `.env`, `bootstrap/app.py`, models, connections and routes. This journey adds `docs_database`, a dedicated SQLite connection; it changes neither `DB_CONNECTION` nor the default database. Choose unused names and files belonging only to these exercises. If those names or files already hold other data, choose different ones and update the references before continuing.

Save the following provider as `app/providers/documentation_database_provider.py`. If you already added it from another block, reuse it and register it only once:

```python
"""Add dedicated documentation connections without replacing application targets."""

from orionis.container.providers import ServiceProvider
from orionis.database.contracts import IConnectionManager
from orionis.foundation.config.database import SQLite


class DocumentationDatabaseProvider(ServiceProvider):
    """Register reserved SQLite names for the documentation's own tables."""

    async def boot(self) -> None:
        """Add dedicated file targets while retaining the application's default.

        Returns
        -------
        None
            Register lazy connections without applying application migrations.

        Raises
        ------
        RuntimeError
            If either reserved connection name already belongs to the application.
        """
        manager = await self.app.make(IConnectionManager)
        names = ("docs_database", "docs_orm")
        if any(manager.hasConnection(name) for name in names):
            message = "Choose unused names for the documentation connections"
            raise RuntimeError(message)
        directory = self.app.path("storage") / "framework" / "documentation-data"
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            manager.addConnection(
                name,
                SQLite(
                    database=str(directory / f"{name}.sqlite"),
                    prefix="",
                    foreign_key_constraints=True,
                ).toDict(),
            )
```

Import `DocumentationDatabaseProvider` from that module in `bootstrap/app.py` and add it to the existing `app.withProviders(...)` call, retaining current providers and routes. If application paths are customized, use the corresponding directories for the journey's files. Commands use your application's discovery and run with `uv run orionis ...`.

The provider creates only an owned resource directory under `app.path("storage")` and declares lazy connections with an empty table prefix and foreign keys enabled. The `docs_database.sqlite` database persists so CLI and HTTP can see the same data; this flow does not use `:memory:`. Startup applies no business migrations and replaces no existing settings. The next example creates only its table through an explicit connection.

```python
from app.providers.documentation_database_provider import DocumentationDatabaseProvider

app.withProviders(DocumentationDatabaseProvider)
```

### Create the table with a migration

Save this complete module as `app/console/commands/database_prepare_demo_command.py`. Preserve existing migrations. The `Migration` class declares `up()` and `down()`; the command executes **only its `up()`**, explicitly selecting `docs_database`, without discovering or applying other migrations:

```python
"""Create the product table used by the introductory database example."""

from orionis.console.base import BaseCommand
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateDemoProducts(Migration):
    """Create and remove only the demonstration product table."""

    async def up(self) -> None:
        """Create products with a generated key and unique name.

        Returns
        -------
        None
            Create the table on the migration's selected connection.
        """
        schema = await Schema.connection("docs_database")
        async with schema.create("demo_products") as table:
            table.id()
            table.string("name", 100).unique()
            table.integer("stock").default(0)

    async def down(self) -> None:
        """Remove the demonstration products and their table.

        Returns
        -------
        None
            Drop the table when reversing this migration.
        """
        schema = await Schema.connection("docs_database")
        await schema.drop("demo_products")


class DatabasePrepareDemoCommand(BaseCommand):
    """Apply only this exercise's schema to its dedicated connection."""

    signature: str = "db:prepare-demo"
    description: str = "Create only the documentation example table."
    timestamps: bool = False

    async def handle(self) -> int:
        """Create the owned table without discovering application migrations.

        Returns
        -------
        int
            Zero after the explicit schema declaration completes.
        """
        await CreateDemoProducts().up()
        self.writeLine("documentation_schema_ready=True")
        return 0
```

```shell
uv run orionis db:prepare-demo
```

It must print `documentation_schema_ready=True`. This direct call creates the learning table **without Migrator history**. Conditional creation preserves an existing table and does not verify matching structure: reserve this table and connection for the exercise. `down()` removes only that table and its rows; do not execute it on someone else's table.

For versioned application changes, use [the migration workflow](/en/database/migrations): `make:database-migration` generates a timestamped file and `migrate --database NAME` applies **all discovered pending migrations** on the selected connection and records history. Running that set is not a prerequisite for this exercise; first review which application migrations would be discovered and any explicit connections they use.

### Store and query a product

Create the command file:

```shell
uv run orionis make:console-command database_demo --signature db:demo --description "Store and read the demonstration product."
```

Replace all of `app/console/commands/database_demo_command.py` with:

```python
"""Persist and query one synthetic product through the application database."""

import json

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB


class DatabaseDemoCommand(BaseCommand):
    """Store and read the introductory product without creating a model."""

    signature: str = "db:demo"
    description: str = "Store and read the demonstration product."
    timestamps: bool = False

    async def handle(self, connections: IConnectionManager) -> int:
        """Reset and update the synthetic product in one owned transaction.

        Parameters
        ----------
        connections : IConnectionManager
            Application registry used to close only this exercise's named connection.

        Returns
        -------
        int
            Zero after the transaction commits and the results are printed.
        """
        try:
            async with DB.transaction("docs_database"):
                existing = await (
                    DB.connection("docs_database")
                    .table("demo_products")
                    .where("name", "Notebook")
                    .first()
                )
                if existing is None:
                    await (
                        DB.connection("docs_database")
                        .table("demo_products")
                        .insert(
                            {
                                "name": "Notebook",
                                "stock": 3,
                            },
                        )
                    )
                else:
                    await (
                        DB.connection("docs_database")
                        .table("demo_products")
                        .where("name", "Notebook")
                        .update({"stock": 3})
                    )
                before = await (
                    DB.connection("docs_database")
                    .table("demo_products")
                    .where("name", "Notebook")
                    .first()
                )
                if before is None:
                    message = "The demonstration product is missing."
                    raise RuntimeError(message)
                changed = await (
                    DB.connection("docs_database")
                    .table("demo_products")
                    .where("name", "Notebook")
                    .update({"stock": 5})
                )
                products = await (
                    DB.connection("docs_database")
                    .table("demo_products")
                    .select("name", "stock")
                    .where("name", "Notebook")
                    .orderBy("id")
                    .get()
                )
            self.writeLine(f"stock_before={before['stock']}")
            self.writeLine(f"updated={changed}")
            self.writeLine("products=" + json.dumps(products.all(), sort_keys=True))
            return 0
        finally:
            await connections.disconnect("docs_database")
```

Run it, then run it again in a fresh process:

```shell
uv run orionis db:demo
uv run orionis db:demo
```

Both invocations produce this SQLite result:

```text
stock_before=3
updated=1
products=[{"name": "Notebook", "stock": 5}]
```

Each invocation finds or inserts the synthetic `Notebook`, resets only that record's stock to 3, updates it to 5, reads it back and commits before printing. Other records are not reset. The unique name is enforced by the database. The initial read-and-insert branch is **not** a native atomic upsert or a concurrency-safe creation recipe: run this introductory command as one operator. The [write guide](/en/database/query-writes) and [transactions](/en/database/transactions) explain concurrent persistence and backend-specific results.

The command receives `IConnectionManager` by dependency injection and disconnects only `docs_database` in `finally`. A server or long-lived worker should manage its connection-manager lifetime at shutdown. The HTTP action below uses that server lifetime.

| Operation in the example | Result | Await? |
| --- | --- | --- |
| `DB.connection("docs_database").table("demo_products")` | Fresh mutable row-query builder. | No. |
| `.where(...)`, `.select(...)`, `.orderBy(...)` | Extend that query's clauses. | No. |
| `.first()` | One dictionary or `None`. | Yes. |
| `.insert({...})` | `InsertResult`, carrying affected rows and an optional generated key. | Yes. |
| `.update({...})` | Driver row count; this SQLite update affects one row. | Yes. |
| `.get()` | `Collection` of row dictionaries. | Yes. |
| `.all()` on that collection | Materialized list of its rows. | No. |

Keep data values in builder arguments or SQL bindings. Identifiers such as table names, column names and sort directions must be application-controlled or allowlisted. A binding does not turn an arbitrary identifier into safe SQL.

### First query from a controller

Create `app/http/controllers/demo_product_controller.py`:

```python
"""Read demonstration products through a routed HTTP action."""

from orionis.http import JSONResponse
from orionis.http.base import BaseController
from orionis.support.facades import DB


class DemoProductController(BaseController):
    """Publish a bounded preview of the synthetic product table."""

    async def index(self) -> JSONResponse:
        """Read at most twenty products using the configured database.

        Returns
        -------
        JSONResponse
            Selected product fields from the shared SQLite file.
        """
        products = await (
            DB.connection("docs_database").table("demo_products")
            .select("name", "stock")
            .orderBy("id")
            .limit(20)
            .get()
        )
        return JSONResponse({"products": products.all()})
```

Append to the existing `routes/api.py`:

```python
"""Register the read-only demonstration product endpoint."""

from app.http.controllers.demo_product_controller import DemoProductController
from orionis.support.facades import Route


Route.get("/api/demo/products", [DemoProductController, "index"])
```

The API category does not add `/api`; the path declares it explicitly. To check this optional fixture, use the current server and origin. Only when that server is stopped, the following invocation illustrates local startup; retain its normal command, TLS and port.

```shell
uv run orionis serve --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/api/demo/products`. After the command above, the response is `200` with `{"products":[{"name":"Notebook","stock":5}]}`. The read happens in a different process using the same SQLite file. It selects explicit columns and at most twenty rows; it does not return a model or manage accounts. For real application data, add the [required authorization](/en/authentication/authorization).
