---
title: "Writes and locks"
description: "Insert and modify row sets, interpret InsertResult and control the actual scope of filters and locks."
editUrl: true
lastUpdated: false
---

Writes persist changes when executed. A builder is not an individual model: raw `insert`, `update` and `delete` do not run model assignment casts, mutators, mass-assignment protection, per-instance events or soft-delete behavior. Validate and authorize input before choosing the row set and values.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

Run each fragment in an asynchronous service method using its injected gateway. For the sample results, use the [four-product catalog](/en/database/db-facade#query-demo-data) inside `async with query_demo_database(manager) as db:`. Start each write example with fresh, disposable data.

## Understand each result and its scope

`insert(dict_or_list)` returns an `InsertResult` with `.row_count` and `.last_insert_id` attributes. Read these attributes rather than treating the result as a row or tuple. A single generated ID can be unavailable; a batch does not return one ID per row. An empty list is invalid.

Heterogeneous rows in a single batch may omit different columns. An omitted column receives its default; explicit `None` writes SQL NULL. On transactional tables a failed batch rolls back its batch work. Redshift renders missing cells using DEFAULT in a single statement. Declared tables reject unknown columns, including an unknown key in a later batch row. The example demonstrates these defaults on SQLite.

`update(values)` returns the driver count and rejects an empty mapping. Without `where`, it may update the whole table. The write plan retains WHERE, not JOIN, ORDER, LIMIT or OFFSET. `delete()` physically removes matching raw-table rows, and without WHERE can remove all rows. A prior SELECT page does not restrict either write. Inspect and authorize the row-set predicate explicitly.

Model builders serialize storage values and can add an update timestamp where configured, but bulk writes do not run assignment casts, mutators, fillable or per-instance save events. Raw table operations have no model scopes, timestamp additions or soft-delete policy. See [ORM persistence](/en/orm/model-api) for individual model operations.

```python
from orionis.support.facades import DB

db = DB.connection("docs_queries")
preview = await db.table("products").orderBy("id").limit(2).get()
print([row["id"] for row in preview])  # [1, 2]
```

## Coordinate races and locks

For a concurrent stock reservation, use a database condition such as `where("stock", ">=", amount)` together with an appropriate atomic update, and check the affected-row result. Reading stock first does not reserve it. This API has no generic `upsert`, `increment`, `decrement` or returning-row helper; do not invent those fluent methods. Use an engine-supported raw statement with bindings or the documented persistence workflow when needed.

`lockForUpdate()` and `sharedLock()` request SELECT locks but do not start transactions. SQLite omits row locking and Redshift rejects these requests. SQL Server maps them to table hints; other dialects have their own support. Execute compatible locks inside the same task/connection transaction and test the real backend. A lock request does not make an unbounded write safe.

Use [transactions](/en/database/transactions) to group dependent writes. Driver row counts can reflect matched rows, and failures after COMMIT submission can leave persisted data; retries need an application idempotency policy.


## Operation reference

<a id="api-lockforupdate"></a>

### `lockForUpdate()`

```text
lockForUpdate() -> Self
```

Requests UPDATE locking for a SELECT. Does not begin a transaction.

**Result:** the same mutable builder (`Self`); does not execute SQL.

Redshift rejects these row locks with QueryException. SQLite omits FOR UPDATE and provides no row lock. On compatible engines, use inside a transaction owned by the same task.

```python
async with db.transaction():
    query = db.table("products").where("id", 1).lockForUpdate()
    item = await query.first()
    if item is not None:
        print(item["stock"])  # 5
```

<a id="api-sharedlock"></a>

### `sharedLock()`

```text
sharedLock() -> Self
```

Requests SHARE locking for a SELECT. Does not begin a transaction.

**Result:** the same mutable builder (`Self`); does not execute SQL.

Redshift rejects these row locks with QueryException. SQLite omits FOR UPDATE and provides no row lock. On compatible engines, use inside a transaction owned by the same task.

```python
async with db.transaction():
    query = db.table("products").where("id", 1).sharedLock()
    item = await query.first()
    if item is not None:
        print(item["stock"])  # 5
```

<a id="api-insert"></a>

### `insert()`

```text
async insert(values: dict[str, Any] | list[dict[str, Any]]) -> InsertResult
```

Inserts a dictionary or list of dictionaries and returns InsertResult(last_insert_id, row_count). Does not apply where filters or build models.

Rows in one `insert()` call may supply different columns. An omitted field uses its default, while an explicit `None` binds SQL `NULL`. The batch preserves input order and reports the affected row count. On transactional tables, a failure rolls back the batch. On Redshift the builder sends a single statement with `DEFAULT` for omitted cells.

| Parameter | Use |
| --- | --- |
| `values` | Values to insert/update, or iterable/subquery in membership filters; see this operation’s behavior. |

**Result:** `InsertResult`.

An empty list raises InvalidQueryException. Generated keys depend on the driver; multi-row inserts do not return a list of IDs. Model.query().insert() serializes dict/list/UUID according to column types, without running Model.casts, save(), events, fillable or mutators.

```python
result = await db.table("products").insert(
    {"name": "Pocket guide", "price": 20, "stock": 5, "category_id": 1},
)
print(result.row_count)  # 1
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-update"></a>

### `update()`

```text
async update(values: dict[str, Any]) -> int
```

Updates the matching row set and returns its count. An empty dictionary raises InvalidQueryException.

| Parameter | Use |
| --- | --- |
| `values` | Values to insert/update, or iterable/subquery in membership filters; see this operation’s behavior. |

**Result:** `int`.

Without where it can update the whole table. The write plan retains WHERE, not JOIN/ORDER/LIMIT/OFFSET. For models it applies scopes, deleted visibility and storage serialization, without Model.casts, fillable, mutators or per-instance events. Adds updated_at where configured and absent from values; an explicit value, even None, is retained.

```python
product = db.table("products").where("id", 1).where("price", 20)
changed = await product.update({"price": 25})
print(changed)  # 1
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-delete"></a>

### `delete()`

```text
async delete() -> int
```

Physically deletes matching raw-table rows and returns their count.

**Result:** `int`.

Without where it can delete the whole table; limit/offset do not limit the DELETE plan. Model builders with SoftDeletes override this behavior; see soft deletes.

```python
draft = db.table("products").where("id", 4).where("active", False)
deleted = await draft.delete()
print(deleted)  # 1
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

[DB facade](/en/database/db-facade) · [ORM queries](/en/orm/querying) · [Testing scenario](/en/orm/testing)

Insert plans targeting a declared schema reject unknown column names before writing, including unknown keys present only in later rows of a batch. They do not silently discard unrecognized values.

## Insert, update and delete isolated rows

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Prepare the [temporary database helper](/en/database/db-facade#query-demo-data). This example modifies only its synthetic records. Save the complete command below; do not run demonstration deletes against application tables.
Save `app/console/commands/query_writes_demo_command.py`:

```python
"""Check db:write-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


class DbWriteDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:write-demo"
    description: str = "Run the isolated db:write-demo example."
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
            inserted = await db.table("products").insert(
                [
                    {"id": 10, "name": "Demo A", "description": None},
                    {"id": 11, "name": "Demo B", "stock": 7},
                ],
            )
            self.writeLine(f"inserted_rows={inserted.row_count}")
            rows = (
                await db.table("products")
                .whereIn("id", [10, 11])
                .select("id", "price", "stock", "description")
                .orderBy("id")
                .get()
            )
            self.writeLine(f"defaults_and_null={rows.all()}")
            changed = await db.table("products").where("id", 10).update({"stock": 3})
            missing = await db.table("products").where("id", 999).update({"stock": 3})
            self.writeLine(f"updated={changed}:missing={missing}")
            deleted = await db.table("products").whereIn("id", [10, 11]).delete()
            self.writeLine(
                f"deleted={deleted}:remaining={await db.table('products').count()}",
            )
        return 0
```

```shell
uv run orionis db:write-demo
```

Expected output:

```text
inserted_rows=2
defaults_and_null=[{'id': 10, 'price': 0, 'stock': 0, 'description': None}, {'id': 11, 'price': 0, 'stock': 7, 'description': 'fallback'}]
updated=1:missing=0
deleted=2:remaining=4
```
