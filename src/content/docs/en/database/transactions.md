---
title: "Transactions and concurrency"
description: "Commit, rollback, async contexts, savepoints, isolation, task ownership and cancellation."
editUrl: true
lastUpdated: false
---

A transaction groups SQL work on one connection in its owning asyncio task. Normal context exit commits; an exception escaping the body rolls back that level and propagates. Catch outside the context whose work must be discarded. Handling the error inside makes normal exit attempt a commit.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

## Context and manual control

`async with db.transaction() as transaction` yields the transaction context, not a query builder or SQL checkout. Keep using `db`. Do not manually commit or roll back the same level owned by the context. A root level owns a checkout; nested levels request savepoints, not independent transactions. Redshift rejects nesting.

The gateway/facade methods `beginTransaction(name=None)`, `commit(name=None)` and `rollback(name=None)` all require `await` and return `None`. A direct `IConnection` instead starts with `begin()`. Begin before the body's try block; if beginning fails there is no owned level to undo. Without an active level, settlement raises `TransactionException`. After a commit failure, do not assume another rollback level remains available.

The demonstration uses a manual `finally: rollback()` because its preview must never commit. In a committing workflow, prefer the context manager, or catch `BaseException` around the body, roll back and re-raise, with commit in `else`. Cleanup failures should not hide the original business failure.

```python
connection = manager.connection("docs_queries")
await connection.begin()
try:
    print(connection.inTransaction())  # True
    rows = await connection.select("SELECT id FROM products WHERE id = :id", {"id": 1})
    print(rows)
except BaseException:
    await connection.rollback()
    raise
else:
    await connection.commit()
```

## Same connection, same task

A named gateway scopes its own calls, not every call in the block. An unrelated unnamed `DB.table(...)` still uses its default or migration connection. Use `db` consistently or provide the same explicit name on each operation. No distributed transaction spans multiple named connections.

An asyncio child inherits context but not ownership of the active transaction. Queries in that inherited active state raise `TransactionException`; `inTransaction()` is true only in the owning task. Do not use `gather()` or `create_task()` to share that active transaction. The example deliberately demonstrates rejection; production work should await sequentially in its owning task. In-memory SQLite serializes checkouts on its single physical connection.

## Isolation and cancellation

Isolation comes from the backend/configuration; this API adds no universal isolation policy, deadlock retry, named-savepoint parameter or distributed coordinator. SQLite row-lock requests are omitted, while Redshift rejects them. Schema creation can request SQLite BEGIN IMMEDIATE when it owns a temporary transaction; ordinary work does not thereby change an existing transaction's mode.

Acquisition remains cancellable. Submitted transaction control and cleanup drain driver work before propagating cancellation, which does not imply instantly stopping SQL on the server. If COMMIT was submitted, changes can persist even when the caller receives `CancelledError`. Verify durable outcome using a stable operation identity before retrying.

## External effects and DDL

SQL rollback cannot unsend an email, undo a filesystem write or cancel an external HTTP operation. A SQL queue joins only when it uses the same connection and owning task; Redis does not share that SQL transaction. There is no general `afterCommit()` API here.

DDL may implicitly commit or have limited rollback/savepoint support on a backend. A transaction-wrapped migration is not proof of structural rollback. Test failure paths on the target database; the runnable chapter proves SQLite data transactions only. See [migrations](/en/database/migrations).

The native `Transaction(connection)` implements `ITransaction`: async entry opens a level and returns itself; async exit commits or rolls back and does not suppress the body's exception. When rollback/cleanup also fails during an escaping body error, secondary failures are reported internally with SQL/bindings redacted while the body's error stays primary.

<!-- Preserve established links to this chapter. -->
<a id="async-context-manager"></a>
<a id="equivalent-manual-control"></a>
<a id="selecting-the-connection"></a>
<a id="savepoints-and-nesting"></a>
<a id="concurrency-and-task-ownership"></a>
<a id="transaction"></a>

## Run rollback, savepoint and ownership checks

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Prepare the [isolated database helper](/en/database/db-facade#query-demo-data). This complete command creates no durable application record. It shows an inner rollback while the outer transaction succeeds, rejection of a child task, and both automatic and manual rollback.
Save `app/console/commands/transactions_demo_command.py`:

```python
"""Check db:transaction-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
import asyncio
from orionis.database import TransactionException


class DbTransactionDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:transaction-demo"
    description: str = "Run the isolated db:transaction-demo example."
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
            async with db.transaction():
                await db.table("notes").insert({"body": "outer"})
                try:
                    async with db.transaction():
                        await db.table("notes").insert({"body": "inner"})
                        message = "Discard inner preview"
                        raise ValueError(message)
                except ValueError:
                    pass
                try:
                    await asyncio.create_task(db.select("SELECT body FROM notes"))
                except TransactionException:
                    self.writeLine("child_rejected=True")
                else:
                    message = "A child used its parent's active transaction."
                    raise AssertionError(
                        message,
                    )
            self.writeLine(
                # Format diagnostic output around a bound SQL result; do not build SQL
                # here.
                f"after_savepoint={await db.select('SELECT body FROM notes')}",  # noqa: S608
            )
            try:
                async with db.transaction():
                    await db.table("products").where("id", 1).update({"stock": 0})
                    message = "Discard this stock preview"
                    raise ValueError(message)
            except ValueError:
                pass
            self.writeLine(
                (
                    "rollback_stock="
                    f"{await db.table('products').where('id', 1).value('stock')}"
                ),
            )
            await db.beginTransaction()
            try:
                await db.table("notes").insert({"body": "manual preview"})
            finally:
                await db.rollback()
            self.writeLine(f"after_manual_rollback={await db.table('notes').count()}")
        return 0
```

```shell
uv run orionis db:transaction-demo
```

Expected output:

```text
child_rejected=True
after_savepoint=[{'body': 'outer'}]
rollback_stock=5
after_manual_rollback=1
```

```mermaid
flowchart TD
    accTitle: Own and settle a transaction level
    accDescr: The owning task executes statements, then the context attempts commit on normal exit or rollback when an exception escapes.
    A["Enter transaction context"] --> B["Own checkout or savepoint"]
    B --> C["Await statements in the owning task"]
    C --> D{"Exception escapes?"}
    D -- No --> E["Await commit"]
    D -- Yes --> F["Await rollback and propagate"]
    E --> G["Release settled resources"]
    F --> G
```
