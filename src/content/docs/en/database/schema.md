---
title: "Creating schemas and tables"
description: "Blueprint, Schema, connections, and versioned definitions shared with models."
editUrl: true
lastUpdated: false
---

Work from the existing application’s root and retain its current environment, connection and schema. The [introduction](/en/database) shows service-level queries. Complete verification modules use their own synthetic data and are optional; reading this reference does not require the example’s SQLite connection. Schema declarations execute no SQL until a migration or Schema operation is called.

A physical schema describes tables, columns, keys, and indexes. **Defining a model does not create its table.** `Schema` turns a `Blueprint` or `TableDefinition` into connection operations; the ORM shares those metadata for query compilation. Organize persistent changes in [migrations](/en/database/migrations).


DDL and initial data belong to the application’s controlled evolution process, not every HTTP request. Retain applied files and history. The `demo_*` examples are optional and run only on their verification connection; add a new migration or seeder only when the domain actually requires it. Before any command applying pending work, inspect its scope: it does not run only the file shown on this page.

## Creating a table

```python
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateProjects(Migration):
    """Create and remove the sample project table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("projects") as table:
            table.id()
            table.string("name", 120)
            table.string("slug", 160)
            table.boolean("active").default(True)
            table.timestamps()
            table.unique("slug", name="uq_projects_slug")
            table.index("active", name="ix_projects_active")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.drop("projects")
```

Save the class in a migration file and run migrate from the project. create() is synchronous and returns `TableCreation`: use async with, without await before `Schema.create`. Columns are collected in memory and SQL executes when the block exits without an exception. Exceptions are not suppressed. timestamps() adds nullable created_at and updated_at columns; it does not schedule their updates itself.

```mermaid
flowchart TD
    accTitle: Apply a database declaration
    accDescr: Follow the schema or data operation through its connection and history.
    A[Migration.up] --> B[Schema.create]
    B --> C[Blueprint: columns and constraints]
    C --> D{Successful context exit?}
    D -->|Yes| E[TableDefinition]
    D -->|No| F[Propagate exception without creating table]
    E --> G[Selected connection]
    G --> H[SQLCompiler: types, prefix and dialect]
    H --> I[CREATE TABLE and indexes]
    I --> J[Commit migration and history]
```

<a id="schema-init"></a>

## `Schema` API

Import the facade directly from orionis.support.facades. For injection, use `ISchema` from orionis.database.contracts.schema. Its provider registers a transient implementation because each instance retains its connection selection. The five public operations are:

<a id="schema-connection"></a>

### connection

```text
connection(name: str | None=None) -> Self
```

Select a connection and return the same instance. name=None explicitly selects the default connection. Only one selection per instance is permitted; calling again raises `ValueError` even with the same name. The facade resolves a new service per access.

```python
from orionis.support.facades import Schema


async def remove_reporting_table() -> bool:
    """Drop the demonstration table on the reporting connection.

    Returns
    -------
    bool
        Result produced by the documented database operation.
    """
    schema = await Schema.connection("reporting")
    return await schema.drop("old_reports")
```

<a id="schema-create"></a>

### create

```text
create(name: str) -> TableCreation
```

Return `TableCreation` to build a table named name or schema.table. Empty names, schema., or names containing more than one dot raise `ValueError` when the definition is processed. Unknown `Blueprint` factory names raise `AttributeError`.

```python
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateProjects(Migration):
    """Create and remove the sample project table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("projects") as table:
            table.id()
            table.string("name", 120)
            table.string("slug", 160)
            table.boolean("active").default(True)
            table.timestamps()
            table.unique("slug", name="uq_projects_slug")
            table.index("active", name="ix_projects_active")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.drop("projects")
```

<a id="schema-createfromdefinition"></a>

### createFromDefinition

```text
async createFromDefinition(definition: TableDefinition) -> bool
```

Accept a reusable `TableDefinition` and return bool after awaiting. Uses the explicit connection, migration contextual connection, or default connection, in that order. Type/DDL failures propagate as `QueryException` or from the compiler.

```python
from database.schemas.projects_v1_schema import TABLE as PROJECTS_V1
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateProjects(Migration):
    """Create and remove the sample project table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.createFromDefinition(PROJECTS_V1)

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.drop("projects")
```

First complete the versioned `database/schemas/projects_v1_schema.py` module shown under [shared definitions](#schema-generator), then save this complete model as `app/models/project.py`:

```python
"""Map the versioned project definition without creating its SQL table."""

from database.schemas.projects_v1_schema import TABLE as PROJECTS_V1
from orionis.orm import Model


class Project(Model):
    """Map the columns declared by the stable project definition."""

    table_definition = PROJECTS_V1
    timestamps = False
    fillable = ("name",)
```

<a id="schema-createfrommodel"></a>

### createFromModel

```text
async createFromModel(model: type[Model]) -> bool
```

Accept a concrete `Model` class, never an instance or the abstract base; otherwise `TypeError` is raised. Connection selection is explicit > model declared connection > migration contextual connection > default. Returns bool. Uses current metadata: appropriate for bootstrap and testing, not for freezing migration history.

```python
from app.models.project import Project
from orionis.support.facades import Schema


async def prepare_test_table() -> bool:
    """Create the table described by the current project model.

    Returns
    -------
    bool
        Result produced by the documented database operation.
    """
    return await Schema.createFromModel(Project)
```

<a id="schema-drop"></a>

### drop

```text
async drop(name: str) -> bool
```

Drop a table and return bool. Accepts schema.table and splits the schema from the name before passing it to the connection. The underlying operation uses if_exists=True; `Schema` exposes no argument for changing that flag. Table contents are removed.

```python
from orionis.support.facades import Schema


async def remove_projects() -> bool:
    """Drop the sample project table and its stored rows.

    Returns
    -------
    bool
        Result produced by the documented database operation.
    """
    return await Schema.drop("projects")
```

<a id="schema-generator"></a>

## Shared versioned definitions

Generate the module with either command below. `name` is required; the `Schema` suffix is appended to the normalized filename when absent. `catalog/projects_v1` creates `database/schemas/catalog/projects_v1_schema.py`. the stub declares a module constant named `TABLE`:

```shell
uv run orionis make:database-schema projects_v1
```

```python
from typing import Final
from orionis.orm.schema import TableDefinition

TABLE: Final[TableDefinition | None] = None
```

Replace `None` with the complete definition before using it:

```python
from typing import Final
from orionis.database.schema.column import Column
from orionis.orm.schema import TableDefinition


TABLE: Final[TableDefinition] = TableDefinition(
    name="projects",
    columns={
        "id": Column.id(),
        "name": Column.string("name", 120),
    },
    primary_key="id",
)
```

Save the example in `database/schemas/projects_v1_schema.py`. `TableDefinition` contains the logical name, columns, and constraints. Import `TABLE` with a descriptive alias such as `PROJECTS_V1`, and pass it to `Schema.createFromDefinition()` in the migration above. A model can also assign `table_definition = PROJECTS_V1`. `Final` expresses the intent not to reassign the constant; it neither executes DDL nor makes its contents immutable. Freeze V1: introduce V2 and another migration to evolve the schema instead of changing an applied migration. Nested directories are created automatically; an existing file raises `FileExistsError` and there is no `--force`. Names, relative paths, suffixes, and rejections follow the [migration generator](/en/database/migrations#generating-a-migration).

<a id="blueprint-api"></a>

## `Blueprint` and direct access

`Blueprint`() starts an empty collector. All 40 `Column` factories become blueprint methods automatically and register their result; calling `Column.string` separately does not register it on a blueprint. columns() -> tuple[`ColumnDefinition`, ...] returns a column snapshot. definitions() -> tuple[`SchemaDefinition`, ...] returns columns followed by constraints, preserving order within each group. `SchemaDefinition` is the union of `ColumnDefinition`, `Comment`, `ForeignKey`, `Index`, `PrimaryKey`, and `Unique`.

```python
from orionis.database.schema.blueprint import Blueprint


table = Blueprint()
table.id()
table.string("name", 120)
table.unique("name")
columns = table.columns()
definitions = table.definitions()
```

Creation preserves an existing table using checkfirst=True and returns True; it neither compares columns nor updates the structure. `IConnection.createTable`(definition, if_not_exists=False) is the lower level exposing strict creation. The connection prefix applies to structured tables and references; do not duplicate it in name. Raw SQL receives no such transformation.

The code exposes no `Schema.table`, alter, rename, hasTable, or dropIfExists. [Alterations](/en/database/schema-alterations) require explicit backend SQL. See [all types](/en/database/column-types), [modifiers and keys](/en/database/schema-modifiers), and [`TableDefinition`](/en/orm/schema-and-type-reference) to complete a declaration.

Repeated column names raise `ValueError` before DDL executes. This includes collisions with generated timestamp columns. An empty `primaryKey()` also raises `ValueError`. A table-creation context rejects overlapping entries and consumes each successful declaration once.

```python
async with Schema.create("sample_memberships") as table:
    table.integer("team_id")
    table.integer("member_id")
    table.primaryKey("team_id", "member_id")
```

<a id="tablecreation-init"></a>

### Direct service and context construction

```text
Schema(conn_manager: IConnectionManager)
TableCreation(schema: Schema, name: str)
```

The container constructs `Schema` with `IConnectionManager`. `TableCreation` is the context returned by create: __aenter__ yields `Blueprint` and __aexit__ creates only when no exception occurred, returns False, and propagates failures. To select a connection through the facade, await the service first: schema = await `Schema.connection`("reporting"); then use schema.create or await schema.drop. Selection is synchronous on an `ISchema` instance, but facade dispatch resolves through await.

Use a fresh exercise connection and the injected manager. Closing this context creates a table.

```python
from orionis.database.schema.schema import Schema
from orionis.database.schema.table_creation import TableCreation

schema = Schema(manager).connection("docs_database")
async with TableCreation(schema, "sample_labels") as table:
    table.id()
    table.string("name", 80).unique()
```

## Run the complete creation exercise

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Save this complete module as `app/console/commands/schema_demo_command.py`. The command creates its own temporary named SQLite connection, independently of the main example's tables.

```python
"""Exercise schema creation against an owned temporary SQLite database."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.database.schema import Column
from orionis.orm.schema import TableDefinition
from orionis.support.facades import DB, Schema


class SchemaDemoCommand(BaseCommand):
    """Check physical table creation without modifying application tables."""

    signature: str = "db:schema-demo"
    description: str = "Check isolated schema definitions."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Create, inspect and remove tables on a temporary named connection.

        Parameters
        ----------
        manager : IConnectionManager
            Application registry used to own the temporary connection.

        Returns
        -------
        int
            Zero when the checks pass; one otherwise.
        """
        checks: dict[str, bool] = {}
        with TemporaryDirectory(prefix="orionis-schema-demo-") as directory:
            if manager.hasConnection("schema_demo"):
                message = "The demonstration connection name is already registered"
                raise RuntimeError(
                    message,
                )
            manager.addConnection(
                "schema_demo",
                {"driver": "sqlite", "database": str(Path(directory) / "demo.sqlite")},
            )
            connection = manager.connection("schema_demo")
            schema = await Schema.connection("schema_demo")
            try:
                async with schema.create("products") as table:
                    table.id()
                    table.string("name", 100).unique()
                    table.integer("stock").default(0)
                await (
                    DB.connection("schema_demo")
                    .table("products")
                    .insert({"name": "Notebook"})
                )
                row = await DB.connection("schema_demo").table("products").first()
                checks["generated key and default"] = row == {
                    "id": 1,
                    "name": "Notebook",
                    "stock": 0,
                }
                async with schema.create("products") as table:
                    table.id()
                    table.string("different_column")
                columns = await connection.select("PRAGMA table_info(products)")
                checks["creation does not alter"] = [
                    column["name"] for column in columns
                ] == ["id", "name", "stock"]
                try:
                    async with schema.create("discarded") as table:
                        table.id()
                        message = "Discard the incomplete declaration."
                        raise ValueError(message)
                except ValueError:
                    checks[
                        "failed declaration discarded"
                    ] = not await connection.select(
                        (
                            "SELECT name FROM sqlite_master WHERE type='table' AND "
                            "name=:name"
                        ),
                        {"name": "discarded"},
                    )
                definition = TableDefinition(
                    name="versions",
                    columns={"id": Column.id(), "label": Column.string("label", 40)},
                    primary_key="id",
                )
                checks["versioned definition"] = await schema.createFromDefinition(
                    definition,
                )
                checks["drop existing"] = await schema.drop("versions")
                checks["drop absent"] = await schema.drop("versions")
            finally:
                await manager.disconnect("schema_demo")
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis db:schema-demo
```

```text
generated key and default: OK
creation does not alter: OK
failed declaration discarded: OK
versioned definition: OK
drop existing: OK
drop absent: OK
```

The command closes its connection before removing its temporary directory. It keeps the default connection unchanged. A second creation that describes different columns preserves the existing table; it does not apply an alteration. A failed declaration creates no table. `True` from creation or dropping is success, not evidence of a changed schema. This test verifies SQLite only.
