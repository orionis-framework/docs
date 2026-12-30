---
title: "Dialects and production"
description: "Actual backend compatibility, Redshift, operational boundaries and Database diagnosis."
editUrl: true
lastUpdated: false
---

A shared API does not make backends equivalent. Test types, DDL, identities, locks and failures on the target backend. SQLite verifies many functional examples but does not prove PostgreSQL, MySQL, Oracle, SQL Server or Redshift semantics.

## Effective settings

Runtime applies SQLite PRAGMAs, MySQL charset/collation/SQL mode, PGSQL session/TLS settings, Oracle addressing, ODBC TLS and Redshift connector options. The [configuration catalog](/en/database/configuration) distinguishes applied fields from retained but unconsumed settings.

Specifically, `SQLite.url` does not override `database`; `MySQL.engine` and `prefix_indexes` do not control table/index creation; Oracle does not forward `encoding`/`nencoding` and SQL Server does not use `charset` as an ODBC parameter. Changing those fields does not imply server changes.

Connections do not indiscriminately forward every configuration key as an SQLAlchemy option. The template has no native `DB_POOL_*` variables or generic isolation/retry settings.

### Temporal columns

PostgreSQL, MySQL, Oracle, and Redshift sessions use the timezone configured in `config/app.py`. To use an IANA zone such as `America/Bogota` on MySQL, load the server’s timezone tables. The `UTC` setting works with the `+00:00` offset.

PostgreSQL `TIMESTAMP WITH TIME ZONE` and MySQL `TIMESTAMP` represent an instant. When you query one from an external SQL client, the displayed time depends on that client’s session timezone.

On MySQL 8.0.19 and later, a typed `StrictTimestamp(timezone=True)` column preserves both occurrences of a repeated hour and their microseconds. For example, `2026-11-01T01:30:00-04:00` and `2026-11-01T01:30:00-05:00` can be read and filtered independently in `America/New_York`. On earlier MySQL versions and MariaDB, writes use local wall time and can lose that distinction. A handwritten SQL query selecting the `TIMESTAMP` returns local time without an offset through the driver. Use `UNIX_TIMESTAMP(column)` to retrieve the instant.

The compiler emits `TIME(6)`, `DATETIME(6)`, and `TIMESTAMP(6)` on MySQL. An existing table keeps its declared precision until its schema changes.

On Oracle, `StrictTimestamp(timezone=True)` preserves the instant, microseconds, and the application’s numeric offset on that date. Typed operations interpret offset-less inputs in the application timezone and return local time with its offset for that date. An Oracle `DateTime` column uses `DATE`, with second precision. [Model timestamp storage](/en/orm/models-and-attributes#datetime-storage).

SQLite and SQL Server have no equivalent session timezone. Native SQL functions and server-side defaults follow the database’s rules. For example, SQLite’s `CURRENT_TIMESTAMP` produces UTC.

## Amazon Redshift

Uses `redshift-connector` and `sqlalchemy-redshift` through a Core engine and reserved checkout worker. It is not PostgreSQL through `asyncpg`. Each physical connection retains its thread during a transaction; independent connections can use distinct workers. Rows are buffered on that worker before returning Python results.

| Capability | Actual behavior |
|---|---|
| Savepoints | Unsupported; nesting raises `TransactionException`. |
| SELECT row locks | `lockForUpdate()` and `sharedLock()` raise `QueryException`, including nested/aggregate plans. |
| DML `RETURNING` | Disabled; omitted generated identities are not returned. |
| `IDENTITY(1,1)` | Can be compiled from autoincrement; supply a client-generated key if a model immediately needs it. |
| Traditional indexes | Unsupported; do not declare them as if using PostgreSQL. |
| PK/unique/FK | Informational declarations without uniqueness/reference enforcement. |
| `supportsUniqueConstraints()` | `False`. |

Database cache, database sessions, database queues, tracked seeders and database scheduler stores reject Redshift because they require enforced uniqueness and/or indexes. Analytical queries and compatible models remain available.

### IAM and Serverless

```dotenv
DB_CONNECTION=redshift
DB_HOST=warehouse.example.test
DB_PORT=5439
DB_DATABASE=dev
DB_REDSHIFT_SSL=true
DB_REDSHIFT_SSLMODE=verify-full
DB_REDSHIFT_TIMEOUT=30
DB_REDSHIFT_IAM=true
DB_REDSHIFT_REGION=us-east-1
DB_REDSHIFT_CLUSTER_IDENTIFIER=example-cluster
DB_REDSHIFT_DB_USER=app_user
```

The connector receives `iam`, `region`, `cluster_identifier`, `db_user` and optional `profile`. Without a profile it uses its credential resolution. Serverless adds `is_serverless`, `serverless_work_group` and `serverless_acct_id`. Fields are validated and forwarded; Orionis does not provision AWS resources or grant account permissions.

TLS defaults to `ssl=True` and `sslmode=verify-full`; `verify-ca` is also accepted. `timeout=None` leaves socket timeout unset. The [configuration table](/en/database/configuration#redshift) lists variables, types and defaults.

## Identities and batches

A single-row insert may report its first primary-key value depending on the driver. A batch does not guarantee keys. Parameterized PostgreSQL uses `RETURNING 1` to count actual rows, including trigger-skipped entries; SQL Server uses OUTPUT rows when driver counts are negative. Oracle preserves batch row counts before results close.

Distinguish the integer from `DB.execute("INSERT...")` from the `InsertResult` returned by `DB.table(...).insert(...)` or `Connection.insert(plan)`. Read the available identity from `result.last_insert_id`; this API has no `insertGetId()`. Submitted batch length alone does not prove every entry was inserted.

Use a disposable catalog on a driver that supports both locking modes. Use the same registered target throughout.

```python
from orionis.support.facades import DB

connection = manager.connection("reporting")
catalog = DB.connection("reporting")
print(connection.supportsUniqueConstraints())
async with connection.transaction():
    result = await catalog.table("notes").insert({"body": "Review"})
    print(result.row_count)
    item = await catalog.table("products").where("id", 1).lockForUpdate().first()
    categories = await catalog.table("categories").sharedLock().get()
    if item is not None and categories:
        changed = await connection.execute(
            "UPDATE products SET stock = :stock WHERE id = :id",
            {"stock": 2, "id": item["id"]},
        )
        print(changed)
```

## Resources, cancellation and diagnosis

Engines are lazy. Temporary operations release checkouts after buffering results and settling transaction control; explicit transactions retain them until their final level settles. Do not dispose shared services midway through requests.

[Cancellation](/en/database/transactions#isolation-and-cancellation) drains sensitive work and cleanup; immediate SQL cancellation is not promised. Commit may complete despite consumer cancellation. Retry only with a known outcome or idempotency.

All reads buffer complete results: filter, select columns, paginate and split batches. Do not assume streaming cursors. Record business operation, connection name, latency and counts without credentials or bindings. SQL errors are sanitized and there are no general automatic retries.

`db:show`, `db:table` and `db:wipe` inspect catalogs including Redshift. Redshift size metrics use allocated 1 MB blocks; empty tables or limited permissions can leave size unknown. Displayed constraints are declarations, not proof of enforcement.

## Compare compilation locally

Save `app/console/commands/database_dialects_demo_command.py` in [the installed environment](/en/database#database-demo). This exercise uses five built-in SQLAlchemy dialects without opening sockets. It tests compilation only; Redshift's separate optional dialect is intentionally outside it.

```python
"""Compare dialect compilation without contacting external database servers."""

from orionis.console.base import BaseCommand
from orionis.database import Connection
from orionis.orm.query.expressions import LockMode, SelectPlan, WhereClause
from orionis.orm.schema.table import TableDefinition


def main() -> None:
    """Verify placeholders, prefixes and supported SQL Server lock hints.

    Returns
    -------
    None
        Print compiler results without requiring optional DBAPI connectors.
    """
    for driver in ("sqlite", "mysql", "pgsql", "oracle", "sqlserver"):
        connection = Connection("preview", {"driver": driver, "prefix": "app_"})
        plan = SelectPlan(
            table=TableDefinition(name="jobs"),
            columns=("id",),
            wheres=[WhereClause("status", value="private-pending-value")],
        )
        sql = connection.toSql(plan)
        # Print only synthetic demonstration results through the CLI output stream.
        print(  # noqa: T201
            (
                f"{driver}"
                ":prefix="
                f"{'app_jobs' in sql}"
                ",bound="
                f"{'private-pending-value' not in sql}"
            ),
        )
    plan.lock = LockMode.UPDATE
    sql = connection.toSql(plan)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"sqlserver_update_lock={'WITH (UPDLOCK, ROWLOCK)' in sql}")  # noqa: T201


class DatabaseDialectsDemoCommand(BaseCommand):
    """Inspect SQL compilation inside the current application runtime."""

    signature: str = "db:dialects-demo"
    description: str = "Check SQL compilation without executing database statements."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the synchronous preview checks without opening a connection.

        Returns
        -------
        int
            Zero after the compilation checks complete.
        """
        main()
        return 0
```

```shell
uv run orionis db:dialects-demo
```

Each driver prints `prefix=True,bound=True`; the final SQL Server line prints `True`. SQLite silently omits a row lock, while SQL Server compiles `UPDLOCK`/`ROWLOCK` (or `HOLDLOCK`/`ROWLOCK` for a shared lock). Only a target-server transaction test can establish locking behavior.

## Oracle modes and SQL Server row counts

Oracle Thin is native async. With `DB_ORACLE_THICK_MODE=bool:true`, Orionis initializes Oracle Client and uses a blocking Core engine with one worker reserved for each checkout. All Oracle connections in the process must agree on the mode. This is separate from Redshift's connector, although both use the thread-backed adapter.

Planned SQL Server UPDATE/DELETE obtain the affected count on the same connection immediately after the statement; this adds a round trip and handles `NOCOUNT` and trigger-related driver counts. A raw `execute()` still exposes that raw driver's result rather than this planned-write guarantee. SQL Server `StrictTimestamp` is a native TIMESTAMP/rowversion, not a calendar timestamp; use `DateTime` for dates and times.

## Deployment checks

Validate the actual connector and system libraries, certificate trust, migrations, identities, constraints, locks, temporal precision and cancellation on an identified test instance. Check read/write permissions with application credentials and verify recovery from a failed transaction. Back up and test recovery before destructive operational commands. Keep credentials, literal SQL previews and compiled configuration out of published logs. None of the local examples in this block is evidence of live Oracle, SQL Server or Redshift validation.
