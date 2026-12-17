---
title: "Schema alterations and limits"
description: "Evolving existing tables with migrations and verified explicit SQL."
editUrl: true
lastUpdated: false
---

Run the following modules as commands in the current application: save them under its configured command directory (normally `app/console/commands/`) and use the indicated `uv run orionis` signature. Temporary directories hold only exercise resources; they are not another application and replace no bootstrap, connection or disk settings.

Work from the existing application’s root and retain its current environment, connection and schema. The [introduction](/en/database) shows service-level queries. Complete verification modules use their own synthetic data and are optional; reading this reference does not require the example’s SQLite connection. Schema declarations execute no SQL until a migration or Schema operation is called.

`Schema` exposes creation and dropping. There is no general ALTER TABLE builder: `Schema.table`/alter/rename, `Column.change`, dropColumn, renameColumn, dropIndex, and fluent onDelete/cascade are absent. Declaring another `TableDefinition` does not alter an existing table: conditional creation preserves it. This guide shows existing operations for changing tables while making portability explicit.


DDL and initial data belong to the application’s controlled evolution process, not every HTTP request. Retain applied files and history. The `demo_*` examples are optional and run only on their verification connection; add a new migration or seeder only when the domain actually requires it. Before any command applying pending work, inspect its scope: it does not run only the file shown on this page.

## Adding and removing columns

The example was checked with SQLite. users must already exist. ADD COLUMN adds a nullable column; the framework does not translate this SQL for other engines. Reversing with DROP COLUMN requires an installed SQLite version supporting that syntax and a column free of incompatible indexes or constraints.

```python
from orionis.database import Migration
from orionis.support.facades import DB


class AddNicknameToUsers(Migration):
    """Add and remove a nullable nickname column on an existing table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await DB.statement("ALTER TABLE users ADD COLUMN nickname VARCHAR(80)")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await DB.statement("ALTER TABLE users DROP COLUMN nickname")
```

`DB.statement` receives SQL and value bindings, returns bool, and propagates `QueryException` for backend failures. Inside up/down it uses the migration contextual connection. Bound parameters represent **values**, never table names, column names, or DDL fragments. Use application controlled identifiers. Raw SQL must include physical table names when a connection has a prefix: no prefix is added automatically.

## Changing constraints or types on SQLite

Native ALTER support depends on the SQLite version: 3.53.0 added `ALTER COLUMN SET/DROP NOT NULL`. Check the deployed version before choosing direct SQL or a rebuild. The framework still has no general alteration builder. [SQLite ALTER TABLE reference](https://www.sqlite.org/lang_altertable.html)

When the backend cannot perform the required ALTER, create a new table, copy and transform data, then replace the old one. This example changes flags.name from nullable to NOT NULL; the sample tables have no foreign keys or external indexes and the connection has no prefix. up transforms NULL into unnamed: down restores the **structure**, but cannot reconstruct which rows originally contained NULL.

```python
from orionis.database import Migration
from orionis.support.facades import DB, Schema


class RequireFlagName(Migration):
    """Rebuild flags with required names and explicit lossy conversion."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("flags_new") as table:
            table.id()
            table.string("name", 80)
        await DB.statement(
            "INSERT INTO flags_new (id, name) "
            "SELECT id, COALESCE(name, 'unnamed') FROM flags",
        )
        await Schema.drop("flags")
        await DB.statement("ALTER TABLE flags_new RENAME TO flags")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("flags_old") as table:
            table.id()
            table.string("name", 80).nullable()
        await DB.statement(
            "INSERT INTO flags_old (id, name) SELECT id, name FROM flags",
        )
        await Schema.drop("flags")
        await DB.statement("ALTER TABLE flags_old RENAME TO flags")
```

If foreign keys, SQL views, triggers, or indexes exist, design a rebuild specific to that schema and explicitly restore them. The example does not automatically reconstruct external dependencies. Avoid reusing an index name while it still belongs to the previous table. Test up/down against representative copied data.

## Indexes, keys, and other operations

For new tables, use [primaryKey, unique, index, and foreignKey](/en/database/schema-modifiers), or [`TableDefinition`](/en/orm/schema-and-type-reference) for composite foreign keys. Existing tables need backend SQL for CREATE/DROP INDEX, ALTER CONSTRAINT, type changes, and referential actions. Orionis adds no API automatically checking compatibility.

Creation SQL uses types from the [catalog](/en/database/column-types); types without builders also fail during a rebuild. Key/unique enforcement and indexing differ between SQLite, traditional engines, and Redshift. A physical composite key also does not expand `Model.primary_key` capabilities.

## History and transactions

Add a new migration for every change. An existing table does not prove that its structure matches `TableDefinition`, and `Schema` exposes no reflection to compare them. Each file and its history share a transaction; actual DDL atomicity and locking depend on the backend. An exception following DDL with implicit commit may require manual repair even though the migration record was never committed.

See [migrations](/en/database/migrations) for batches, connection selection, and failures, and [testing](/en/orm/factories) to verify evolution without touching real application databases.

## Run an isolated alteration and rebuild

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Save the complete module as `app/console/commands/schema_alterations_demo_command.py`. It creates its own in-memory database and closes it; no application table is assumed. The ADD/DROP example requires SQLite supporting `DROP COLUMN` (3.35 or newer) and the simple unconstrained column shown here.

```python
"""Exercise SQLite schema changes in a disposable in-memory database."""

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


from orionis.database.schema import Column
from orionis.orm.schema import TableDefinition


class SchemaAlterationsDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "db:alter-context-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Change a temporary table while making data loss explicit.

        Parameters
        ----------
        manager : IConnectionManager
            Existing application registry used only for this owned connection.

        Returns
        -------
        int
            Print checks and disconnect the private SQLite database.
        """
        if manager.hasConnection("alter_demo"):
            message = "The demonstration connection name is already registered"
            raise RuntimeError(
                message,
            )
        manager.addConnection(
            "alter_demo",
            {"driver": "sqlite", "database": ":memory:"},
        )
        connection = manager.connection("alter_demo")
        try:
            await connection.statement(
                "CREATE TABLE flags (id INTEGER PRIMARY KEY, name VARCHAR(80))",
            )
            await connection.execute(
                "INSERT INTO flags (id, name) VALUES (:id, :name)",
                {"id": 1, "name": None},
            )
            await connection.execute(
                "INSERT INTO flags (id, name) VALUES (:id, :name)",
                {"id": 2, "name": "enabled"},
            )
            await connection.statement("ALTER TABLE flags ADD COLUMN note VARCHAR(80)")
            columns = await connection.select("PRAGMA table_info(flags)")
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"column_added={any(column['name'] == 'note' for column in columns)}")  # noqa: T201
            await connection.statement("ALTER TABLE flags DROP COLUMN note")
            columns = await connection.select("PRAGMA table_info(flags)")
            # Print only synthetic demonstration results through the CLI output stream.
            print(  # noqa: T201
                f"column_removed={all(column['name'] != 'note' for column in columns)}",
            )
            replacement = TableDefinition(
                name="flags_new",
                columns={"id": Column.id(), "name": Column.string("name", 80)},
                primary_key="id",
            )
            async with connection.transaction():
                await connection.createTable(replacement, if_not_exists=False)
                await connection.statement(
                    "INSERT INTO flags_new (id, name) "
                    "SELECT id, COALESCE(name, 'unnamed') FROM flags",
                )
                await connection.dropTable("flags")
                await connection.statement("ALTER TABLE flags_new RENAME TO flags")
            rows = await connection.select("SELECT id, name FROM flags ORDER BY id")
            # Print only synthetic demonstration results through the CLI output stream.
            result_rows_preserved = rows == [
                {"id": 1, "name": "unnamed"},
                {"id": 2, "name": "enabled"},
            ]
            print(  # noqa: T201
                (f"rows_preserved={result_rows_preserved}"),
            )
            columns = await connection.select("PRAGMA table_info(flags)")
            # Print only synthetic demonstration results through the CLI output stream.
            result_name_not_null = (
                next(

                        column["notnull"]
                        for column in columns
                        if column["name"] == "name"

                )
                == 1
            )
            print(  # noqa: T201
                (f"name_not_null={result_name_not_null}"),
            )
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"original_null_recoverable={rows[0]['name'] is None}")  # noqa: T201
        finally:
            await manager.disconnect("alter_demo")
        return 0
```

```shell
uv run orionis db:alter-context-demo
```

```text
column_added=True
column_removed=True
rows_preserved=True
name_not_null=True
original_null_recoverable=False
```

The final false value is intentional: replacing NULL with `unnamed` loses information. A reverse migration can restore a nullable column without reconstructing the original NULL values. This controlled rebuild has no foreign keys, dependent views, triggers or external indexes. Inventory and recreate those dependencies for a real schema. Raw DDL is specific to the selected engine and does not automatically apply a connection prefix.
