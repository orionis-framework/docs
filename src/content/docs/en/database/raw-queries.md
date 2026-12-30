---
title: "Parameterized SQL and results"
description: "Bindings, buffered results, affected rows, generated identities and SQL error handling."
editUrl: true
lastUpdated: false
---

The optional verification modules at the end run as commands in the current application: save them under its configured command directory (normally `app/console/commands/`) and use the indicated `uv run orionis` signature. Temporary directories hold only exercise resources; they are not another application and replace no bootstrap, connection or disk settings.

Raw SQL is useful when you need an engine-specific statement or want to write the query explicitly. Orionis still owns connection checkout, transaction participation and result mapping. It does not translate handwritten SQL between dialects.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

## The same SQL through DB

After boot, `await DB.select(sql, bindings, name=...)`, `execute` and `statement` expose the same three result shapes through the application's manager. A scoped gateway can omit `name`; it retains its own name. A direct `Connection` uses `begin()` rather than the gateway's `beginTransaction()` for manual control. See [transactions](/en/database/transactions).

```python
from orionis.support.facades import DB

connection = manager.connection("docs_queries")
await connection.begin()
try:
    print(await connection.select("SELECT 1 AS ready"))
finally:
    await connection.rollback()

await DB.beginTransaction("docs_queries")
try:
    print(await DB.select("SELECT 1 AS ready", name="docs_queries"))
finally:
    await DB.rollback("docs_queries")
```

## Bind values, control SQL structure

The text containing `DROP TABLE` remains a literal value in the example because it is supplied separately in `bindings`. Do not interpolate data with f-strings, concatenation or `%` formatting. Native examples use `:name` placeholders; do not add quotes around placeholders. Provide `None` for SQL NULL.

Bindings do not parameterize table names, column names, keywords or sort direction. Map user choices onto a fixed allowlist of identifiers and `asc`/`desc` values. SQL fragments passed to `selectRaw`, `whereRaw` or raw statements remain trusted SQL even when some of their values are bound. Keep SQL text and bindings out of public exception responses and diagnostics.

## Portability and errors

Use `select()` for rows, `execute()` for meaningful affected-row counts and `statement()` for a success flag. A driver's count can be unavailable or describe matched rather than changed rows. Raw insertion does not promise an inserted ID. Choose the builder's `InsertResult` when that contract is appropriate.

There is no arbitrary multi-statement command API here; execute distinct statements explicitly and use a transaction when they must form one unit. Identifiers are physical in handwritten SQL: table prefixes, model scopes, casts, soft deletes and temporal reflection for builder plans are not automatically applied to that SQL.

SQLite SQL in the runnable example is verified on SQLite. Placeholder adaptation does not make SQLite DDL portable to Oracle or SQL Server. Unsupported SQL and driver errors can become sanitized `QueryException`; validation, compilation and transaction errors are distinct. Do not translate every failure into an empty result or retry a possibly committed write blindly.

<!-- Preserve established links to this chapter. -->
<a id="bound-values"></a>
<a id="choosing-the-correct-result"></a>
<a id="ddl-and-maintenance-queries"></a>
<a id="handling-errors"></a>

## Run a complete isolated example

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Use the [project environment](/en/database#database-demo), save this complete module as `app/console/commands/database_raw_demo_command.py`. It uses one in-memory SQLite database and closes its own connection. The existing CLI boots the application and injects its registry; no external SQL server or migration is needed.

```python
"""Execute parameterized SQL against a disposable SQLite database."""

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


class DatabaseRawDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "db:raw-context-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Insert, read, update and delete one synthetic row with bound data.

        Parameters
        ----------
        manager : IConnectionManager
            Existing application registry used only for this owned connection.

        Returns
        -------
        int
            Print the results and close the owned connection.
        """
        if manager.hasConnection("raw_example"):
            message = "The demonstration connection name is already registered"
            raise RuntimeError(
                message,
            )
        manager.addConnection(
            "raw_example",
            {"driver": "sqlite", "database": ":memory:"},
        )
        connection = manager.connection("raw_example")
        try:
            created = await connection.statement(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)",
            )
            text = "Reader's note; DROP TABLE notes; --"
            inserted = await connection.execute(
                "INSERT INTO notes (id, body) VALUES (:id, :body)",
                {"id": 1, "body": text},
            )
            rows = await connection.select(
                "SELECT body FROM notes WHERE id = :id",
                {"id": 1},
            )
            # Print only synthetic demonstration results through the CLI output stream.
            print(  # noqa: T201
                (
                    "created="
                    f"{created}"
                    ":inserted="
                    f"{inserted}"
                    ":literal_preserved="
                    f"{rows[0]['body'] == text}"
                ),
            )
            updated = await connection.execute(
                "UPDATE notes SET body = :body WHERE id = :id",
                {"body": "Updated preview", "id": 1},
            )
            deleted = await connection.execute(
                "DELETE FROM notes WHERE id = :id",
                {"id": 1},
            )
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"updated={updated}:deleted={deleted}")  # noqa: T201
            # Format diagnostic output around a bound SQL result; do not build SQL
            # here. Print only synthetic demonstration results through the CLI output
            # stream.
            print(f"remaining={await connection.select('SELECT id FROM notes')}")  # noqa: S608, T201
        finally:
            await manager.disconnect("raw_example")
        return 0
```

```shell
uv run orionis db:raw-context-demo
```

Expected output:

```text
created=True:inserted=1:literal_preserved=True
updated=1:deleted=1
remaining=[]
```
