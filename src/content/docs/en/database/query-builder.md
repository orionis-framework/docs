---
title: "Query Builder: selection and results"
description: "Build model-less queries, project columns, order, paginate and retrieve aggregates through the shared ORM API."
editUrl: true
lastUpdated: false
---

A builder composes a query before executing it. `db.table(...)` returns a fresh mutable builder; methods such as `where`, `select` and `orderBy` are synchronous. Await terminals such as `get`, `first` and `count`. A table query returns dictionaries; a model query returns model instances.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

Run each fragment in an asynchronous service method using its injected gateway. For the sample results, use the [four-product catalog](/en/database/db-facade#query-demo-data) inside `async with query_demo_database(manager) as db:`. Start each write example with fresh, disposable data.

## Mutation, results and pagination

Every clause mutates the same builder and returns `Self`. Clone before branching; do not share a builder between concurrent tasks. `toPlan()` exposes its live plan, not a detached snapshot; `clone()` copies it, while `adoptPlan(plan)` adopts the supplied plan object, so clone it first when isolation is required. `toSql(literal_binds=False)` is a synchronous preview; `literal_binds=True` can expose input data and belongs only in controlled diagnostics.

`get()` returns a `Collection[dict]`, `first()` a dictionary or `None`, `value(column)` a scalar or `None`, and `pluck(column)` a `Collection` of values. `count()` returns an integer; empty `sum()` returns `0`, whereas empty `min`, `max` and `avg` return `None`. A collection is already materialized; iterating it does not run another query. It has no automatic model behavior.

`paginate(page=1, per_page=15)` requires positive integer page/size values and returns `Paginator` with `items`, `total`, `page`, `perPage`, `lastPage`, `hasNext` and `hasPrevious`. Counting and reading are separate SQL operations, not one guaranteed snapshot outside an explicit transaction. The raw paginator applies page limit/offset to its mutable builder. `chunks(size=1000)` is an async iterator using offset-based batches; use deterministic ordering, and account for concurrent writes or avoid changing the rows being traversed.

`DB.table()` accepts a name or `TableDefinition`. A named table reflects its temporal column types when executing; an explicit definition supplies types. The executed projection can differ from `toSql()` after catalog reflection. See [typed columns and reflection](/en/database/db-facade).

To use a named connection in a service, start with its configured name and build the same read query.

```python
from orionis.support.facades import DB

async def product_ids(connection_name):
    db = DB.connection(connection_name)
    return await db.table("products").orderBy("id").pluck("id")
```

## Schema-qualified tables and model differences

Use `"sales.products"` as the logical table name and a separate alias such as `p`; reference `p.id` consistently. The schema must exist and be supported by the selected engine. SQLite does not create PostgreSQL schemas by accepting dotted text; its attached-database model is different. The [joins guide](/en/database/joins-and-subqueries#schema-joins) describes cross-schema references.

`Model.query()` returns models and applies its own model scopes/hydration rules; `DB.table()` returns dictionaries. Neither an arbitrary table name nor `TableDefinition` turns a raw query into a model query. Binary columns read by name retain their native representation; only explicitly typed trusted pickle storage should be deserialized with `PickleType`.

Compare the same application table through its model and a raw gateway.

```python
from app.models.user import User
from orionis.support.facades import DB

models = await User.query().orderBy("id").limit(5).get()
rows = await DB.table("users").orderBy("id").limit(5).get()
print([user.id for user in models], [row["id"] for row in rows])
```

<a id="api-chunks"></a>

### `chunks()`

```text
async chunks(size: int = 1000) -> AsyncIterator[Collection]
```

Iterate bounded, offset-based result batches with `async for`; `size` must be a positive integer. Ordering must be deterministic.

```python
batches = db.table("products").orderBy("id").chunks(size=2)
async for batch in batches:
    product_ids = [row["id"] for row in batch]
    print(product_ids)  # [1, 2], [3, 4]
```

## Operation reference

<a id="api-tosql"></a>

### `toSql()`

```text
toSql(*, literal_binds: bool = False) -> str
```

Compiles the current SELECT into a string for debugging. This method is synchronous: call it **without `await`** on a `DB.table()` or model builder. It does not execute SQL, create an engine or open a database connection. Builders require a booted application or a configured `ConnectionResolver` to resolve their connection settings; the table does not need to exist.

Inspect the query from an application service with its existing `db` gateway.

```python
query = (
    db.table("products")
    .select("id", "name", "price")
    .where("active", True)
    .whereIn("id", [1, 2])
    .orderBy("id")
    .limit(10)
)
sql = query.toSql()
debug_sql = query.toSql(literal_binds=True)
```


| Option | Output |
| --- | --- |
| `literal_binds=False` (default) | SQL with the selected dialect's placeholders; expanding parameters such as `IN` lists are rendered. |
| `literal_binds=True` | SQL with supported values rendered and escaped by the dialect for inspection. |

Both forms respect the selected connection's dialect and table prefix, including schemas and aliases. Placeholder spelling, quoting and pagination syntax can therefore differ between engines. The result is a `str`, not a SQL-and-bindings pair.

Compilation uses a clone, preserving the original builder and its plan. [Model queries](/en/orm/querying#query-to-sql) also apply their global scopes and soft-delete visibility to that clone. `DB.table()` has no model scopes or soft-delete policy to apply.

The string describes the **current SELECT**. It does not anticipate a later terminal's changes, such as the limit added by `first()` or the projection used by `count()`, include additional eager-loading or pagination queries, or compile inserts, updates or deletes.

Literal output can contain sensitive values. Keep it in controlled debugging output and continue using parameterized queries for execution. Some types, including JSON or custom values without a dialect literal renderer, cannot be rendered with `literal_binds=True`.

**Errors:** `InvalidQueryException` when no table is selected; `QueryException` for SQL or literal compilation failures; `MissingDatabaseDependencyException` when a required dialect is unavailable. Connection resolution can also raise `OrmConfigurationException` before initialization or `ConnectionNotFoundException` for an unknown connection name.

<a id="api-toplan"></a>

### `toPlan()`

```text
toPlan() -> SelectPlan
```

Returns the live SelectPlan without compiling or executing SQL. Inspect filters, projection and limits.

**Result:** `SelectPlan`.

Mutating the returned object changes the query; it is not a snapshot.

```python
query = db.table("products").where("active", True)
plan = query.toPlan()
print(plan.table.name, len(plan.wheres))  # products 1
```

<a id="api-clone"></a>

### `clone()`

```text
clone() -> Self
```

Copies plan lists to branch a query. Existing clauses, the table and nested plans retain shared references; this is not a deep copy.

**Result:** a new builder (`Self`) with copied plan lists; does not execute SQL.

```python
active = db.table("products").where("active", True)
available = active.clone().where("stock", ">", 0)
print(await active.count(), await available.count())  # 2 1
```

<a id="api-adoptplan"></a>

### `adoptPlan()`

```text
adoptPlan(plan: SelectPlan) -> Self
```

Replaces the complete builder plan and returns the same instance. Does not execute or validate table existence.

| Parameter | Use |
| --- | --- |
| `plan` | SelectPlan becoming the builder’s live plan; clone first when independence is needed. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Shares that plan: use plan.clone() to detach it.

```python
in_stock = db.table("products").where("stock", ">", 0)
copy = db.table("products").adoptPlan(in_stock.toPlan().clone())
names = await copy.orderBy("id").pluck("name")
print(names.all())  # ["Orionis kit", "Orionis pro", "Plain pack"]
```

<a id="api-adoptconnection"></a>

### `adoptConnection()`

```text
adoptConnection(name: str | None) -> Self
```

Selects this builder’s connection. None returns to the default; does not change global configuration.

| Parameter | Use |
| --- | --- |
| `name` | Name of a registered application connection. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").adoptConnection("docs_queries")
print(await query.count())  # 4
```

<a id="api-select"></a>

### `select()`

```text
select(*columns: str) -> Self
```

Replaces the projection with the given columns. select() selects all; missing columns fail during compilation or execution.

| Parameter | Use |
| --- | --- |
| `columns` | Column names as separate arguments, optionally qualified by table or alias. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").select("id", "name")
rows = await query.orderBy("id").get()
print([(row["id"], row["name"]) for row in rows])
```

<a id="api-addselect"></a>

### `addSelect()`

```text
addSelect(*columns: str) -> Self
```

Appends columns to the current projection without removing earlier entries. Does not deduplicate names.

| Parameter | Use |
| --- | --- |
| `columns` | Column names as separate arguments, optionally qualified by table or alias. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").select("id").addSelect("name")
rows = await query.orderBy("id").get()
print([(row["id"], row["name"]) for row in rows])
```

<a id="api-selectraw"></a>

### `selectRaw()`

```text
selectRaw(sql: str, bindings: dict[str, Any] | None=None, alias: str | None=None) -> Self
```

Appends a trusted SQL expression and its bindings. alias makes the result addressable in a derived table.

| Parameter | Use |
| --- | --- |
| `sql` | Developer-authored SQL fragment; variable values go through bindings. |
| `bindings` | Dictionary of named :name parameters. None adds no bindings. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").select("id")
query.selectRaw("price * :factor", {"factor": 2}, alias="double_price")
row = await query.where("id", 1).first()
if row is not None:
    print(row["double_price"])  # 40
```

<a id="api-distinct"></a>

### `distinct()`

```text
distinct() -> Self
```

Requests SELECT DISTINCT over the complete projection. Accepts no column names and does not implement DISTINCT ON.

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
groups = db.table("products").select("category_id").distinct()
rows = await groups.get()
print(len(rows))  # 3
```

<a id="api-orderby"></a>

### `orderBy()`

```text
orderBy(column: str, direction: str='asc') -> Self
```

Appends ascending or descending ordering. Retains earlier ordering rules; an invalid direction raises InvalidQueryException.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |
| `direction` | asc or desc; whitespace is trimmed and case normalized. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
ranked = db.table("products").orderBy("price", "desc").orderBy("id")
print((await ranked.pluck("id")).all())  # [3, 1, 2, 4]
```

<a id="api-latest"></a>

### `latest()`

```text
latest(column: str | None=None) -> Self
```

Orders newest first. Without a column uses created_at for raw tables and the configured creation timestamp for models.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Does not create the column; specify an appropriate column when it is absent.

```python
query = db.table("products").latest("id")
ids = await query.pluck("id")
print(ids.all())  # [4, 3, 2, 1]
```

<a id="api-oldest"></a>

### `oldest()`

```text
oldest(column: str | None=None) -> Self
```

Orders oldest first. Without a column uses created_at for raw tables and the configured creation timestamp for models.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Does not create the column; specify an appropriate column when it is absent.

```python
query = db.table("products").oldest("id")
ids = await query.pluck("id")
print(ids.all())  # [1, 2, 3, 4]
```

<a id="api-groupby"></a>

### `groupBy()`

```text
groupBy(*columns: str) -> Self
```

Appends grouping columns. Projections and aggregates must satisfy GROUP BY rules of the selected engine.

| Parameter | Use |
| --- | --- |
| `columns` | Column names as separate arguments, optionally qualified by table or alias. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").select("active")
query.selectRaw("COUNT(*)", alias="total").groupBy("active")
rows = await query.get()
print([row["total"] for row in rows])  # [2, 2]
```

<a id="api-limit"></a>

### `limit()`

```text
limit(value: int) -> Self
```

Sets maximum number of rows; accepts zero. Replaces the previous value of this option.

| Parameter | Use |
| --- | --- |
| `value` | Option value or literal filter text. Limits/offsets must be nonnegative integers and cannot be bool. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Rejects negative values, bool and non-int types with InvalidQueryException.

```python
query = db.table("products").orderBy("id").limit(2)
ids = await query.pluck("id")
print(ids.all())  # [1, 2]
```

<a id="api-take"></a>

### `take()`

```text
take(value: int) -> Self
```

Sets maximum number of rows (limit alias); accepts zero. Replaces the previous value of this option.

| Parameter | Use |
| --- | --- |
| `value` | Option value or literal filter text. Limits/offsets must be nonnegative integers and cannot be bool. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Rejects negative values, bool and non-int types with InvalidQueryException.

```python
query = db.table("products").orderBy("id").take(2)
ids = await query.pluck("id")
print(ids.all())  # [1, 2]
```

<a id="api-offset"></a>

### `offset()`

```text
offset(value: int) -> Self
```

Sets rows to skip; accepts zero. Replaces the previous value of this option.

| Parameter | Use |
| --- | --- |
| `value` | Option value or literal filter text. Limits/offsets must be nonnegative integers and cannot be bool. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Rejects negative values, bool and non-int types with InvalidQueryException.

```python
query = db.table("products").orderBy("id").offset(2).limit(2)
ids = await query.pluck("id")
print(ids.all())  # [3, 4]
```

<a id="api-skip"></a>

### `skip()`

```text
skip(value: int) -> Self
```

Sets rows to skip (offset alias); accepts zero. Replaces the previous value of this option.

| Parameter | Use |
| --- | --- |
| `value` | Option value or literal filter text. Limits/offsets must be nonnegative integers and cannot be bool. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Rejects negative values, bool and non-int types with InvalidQueryException.

```python
query = db.table("products").orderBy("id").skip(2).limit(2)
ids = await query.pluck("id")
print(ids.all())  # [3, 4]
```

<a id="api-forpage"></a>

### `forPage()`

```text
forPage(page: int, per_page: int=15) -> Self
```

Sets limit=per_page and offset=(page-1)*per_page without executing a query.

| Parameter | Use |
| --- | --- |
| `page` | Page number, integer >=1, excluding bool. |
| `per_page` | Page size, integer >=1; default 15. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Page and size must be positive integers; does not return a Paginator.

```python
query = db.table("products").orderBy("id").forPage(2, 2)
ids = await query.pluck("id")
print(ids.all())  # [3, 4]
```

<a id="aggregate-rows"></a>

## Aggregate grouped, distinct or combined rows

An aggregate or `exists()` ignores the outer order, limit and offset. Appended `union()` and `unionAll()` branches keep their own ordering and bounds. With `distinct()`, `groupBy()`, `having()` or a union, an aggregate works on the projected rows.

- `count()` counts those rows. `count("name")` skips rows where `name` is null.
- With grouping and no explicit projection, only the grouping columns are available. A missing aggregate input raises `QueryException`.
- To compute one total per group, use `selectRaw("SUM(price)", alias="total")` and await `get()`. To average those totals, call `await query.avg("total")` instead.
- For a union, project compatible columns in every branch. Use the projected name for the aggregate.

The [complete command](#building-and-executing-a-query) groups products by `active`. The two groups cost 35 and 105, so the mean of the two totals is 70. Averaging the four individual prices would give 35.

```python
grouped = db.table("products").select("category_id").groupBy("category_id")
groups = await grouped.having("category_id", ">", 0).get()
print([row["category_id"] for row in groups])

active = db.table("products").select("name").where("active", True)
stocked = db.table("products").select("name").where("stock", ">", 0)
unique_rows = await active.clone().union(stocked).get()
all_rows = await active.clone().unionAll(stocked).get()
print(len(unique_rows), len(all_rows))  # 4 5
```

<a id="api-count"></a>

### `count()`

```text
async count(column: str='*') -> int
```

Counts matching rows; column="*" counts all and a column counts non-NULL values.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** `int`.

See [how projections and bounds affect the result](#aggregate-rows).

```python
active_count = await db.table("products").where("active", True).count()
print(active_count)  # 2
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-exists"></a>

### `exists()`

```text
async exists() -> bool
```

Checks existence with a SELECT limited to one row.

**Result:** `bool`.

See [how projections and bounds affect the result](#aggregate-rows).

```python
has_active = await db.table("products").where("active", True).exists()
print(has_active)  # True
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-doesntexist"></a>

### `doesntExist()`

```text
async doesntExist() -> bool
```

Negates exists().

**Result:** `bool`.

See [how projections and bounds affect the result](#aggregate-rows).

```python
empty = await db.table("products").where("active", True).doesntExist()
print(empty)  # False
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-max"></a>

### `max()`

```text
async max(column: str) -> Any
```

Returns the maximum; returns None without values.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** `Any`.

See [how projections and bounds affect the result](#aggregate-rows).

```python
highest = await db.table("products").where("active", True).max("price")
print(highest)  # 20
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-min"></a>

### `min()`

```text
async min(column: str) -> Any
```

Returns the minimum; returns None without values.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** `Any`.

See [how projections and bounds affect the result](#aggregate-rows).

```python
lowest = await db.table("products").where("active", True).min("price")
print(lowest)  # 15
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-avg"></a>

### `avg()`

```text
async avg(column: str) -> float | None
```

Returns the average converted to float, or None without values.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** `float | None`.

See [how projections and bounds affect the result](#aggregate-rows).

```python
mean = await db.table("products").where("active", True).avg("price")
print(mean)  # 17.5
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-sum"></a>

### `sum()`

```text
async sum(column: str) -> Any
```

Returns the sum; returns 0 without values.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** `Any`.

See [how projections and bounds affect the result](#aggregate-rows).

```python
total = await db.table("products").where("active", True).sum("price")
print(total)  # 35
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-raw-connection"></a>

### `connection()`

```text
connection(name: str) -> Self
```

Selects a registered connection for this builder without altering the shared DB gateway.

| Parameter | Use |
| --- | --- |
| `name` | Name of a registered application connection. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Terminals require a selected table and a booted application. Query errors propagate; paginate needs positive integers and uses two queries, not an atomic snapshot.

```python
catalog = db.table("products").connection("docs_queries")
print(await catalog.count())  # 4
```

<a id="api-raw-table"></a>

### `table()`

```text
table(name: str | TableDefinition, *, alias: str | None=None) -> Self
```

Replaces the table and alias while retaining existing clauses.

| Parameter | Use |
| --- | --- |
| `name` | Table name (`products` or `sales.products`) or a `TableDefinition` with column types. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Terminals require a selected table and a booted application. Query errors propagate; paginate needs positive integers and uses two queries, not an atomic snapshot.

```python
query = db.table("products").where("active", True)
rows = await query.table("products", alias="p").select("p.name").get()
print(len(rows))  # 2
```

<a id="api-raw-get"></a>

### `get()`

```text
async get() -> Collection
```

Executes SELECT and returns a Collection of dictionaries. Does not hydrate models or apply their events, scopes or casts.

**Result:** `Collection`.

Terminals require a selected table and a booted application. Query errors propagate; paginate needs positive integers and uses two queries, not an atomic snapshot.

```python
rows = await db.table("products").orderBy("id").get()
print([row["id"] for row in rows])  # [1, 2, 3, 4]
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-raw-first"></a>

### `first()`

```text
async first() -> dict[str, Any] | None
```

Reads at most one row from a clone, respecting the offset. Returns `None` when the limit is zero or no row matches. The original builder keeps its bounds.

**Result:** `dict[str, Any] | None`.

Terminals require a selected table and a booted application. Query errors propagate; paginate needs positive integers and uses two queries, not an atomic snapshot.

```python
product = await db.table("products").orderBy("id").first()
if product is not None:
    print(product["name"])  # Orionis kit
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-raw-value"></a>

### `value()`

```text
async value(column: str) -> Any
```

Selects one column on a clone and returns its first value or None. None may also represent SQL NULL.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** `Any`.

Terminals require a selected table and a booted application. Query errors propagate; paginate needs positive integers and uses two queries, not an atomic snapshot.

```python
name = await db.table("products").where("id", 1).value("name")
print(name)  # Orionis kit
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-raw-pluck"></a>

### `pluck()`

```text
async pluck(column: str) -> Collection
```

Selects one column and returns a Collection of its values in query order.

| Parameter | Use |
| --- | --- |
| `column` | Column name, optionally qualified by table or alias. |

**Result:** `Collection`.

Terminals require a selected table and a booted application. Query errors propagate; paginate needs positive integers and uses two queries, not an atomic snapshot.

```python
names = await db.table("products").orderBy("id").pluck("name")
print(names.all())  # ["Orionis kit", "Python guide", "Orionis pro", "Plain pack"]
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

<a id="api-raw-paginate"></a>

### `paginate()`

```text
async paginate(page: int=1, per_page: int=15) -> Paginator
```

Configures the page and executes count followed by get to build a dictionary Paginator.

| Parameter | Use |
| --- | --- |
| `page` | Page number, integer >=1, excluding bool. |
| `per_page` | Page size, integer >=1; default 15. |

**Result:** `Paginator`.

Terminals require a selected table and a booted application. Query errors propagate; paginate needs positive integers and uses two queries, not an atomic snapshot.

```python
page = await db.table("products").orderBy("id").paginate(page=2, per_page=2)
print(page.total, page.lastPage, page.hasNext)  # 4 2 False
print([row["id"] for row in page.items])  # [3, 4]
```

**Errors:** `QueryException` on compilation/execution failure; the connection layer sanitizes messages and suppresses chained driver causes.

[DB facade](/en/database/db-facade) · [ORM queries](/en/orm/querying) · [Testing scenario](/en/orm/testing)

<!-- Preserve established links to this chapter. -->
<a id="building-and-executing-a-query"></a>
<a id="querying-a-table-inside-a-schema"></a>
<a id="table-and-model-results"></a>

## Build and execute a complete query

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Prepare `app/services/query_demo.py` from the [DB facade example](/en/database/db-facade#query-demo-data). Its four products, categories and isolated named connection are the context for this chapter. Save the following complete command module.
Save `app/console/commands/query_builder_demo_command.py`:

```python
"""Check db:read-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager

ACTIVE_FILTER = True


class DbReadDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:read-demo"
    description: str = "Run the isolated db:read-demo example."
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
            base = db.table("products").where("active", ACTIVE_FILTER)
            stocked = base.clone().where("stock", ">", 0).orderBy("id")
            self.writeLine(f"base_count={await base.count()}")
            self.writeLine(f"stocked_ids={[row['id'] for row in await stocked.get()]}")
            self.writeLine(
                f"name={await db.table('products').where('id', 1).value('name')}",
            )
            self.writeLine(
                f"missing={await db.table('products').where('id', 999).first()}",
            )
            self.writeLine(
                f"names={list(await db.table('products').orderBy('id').pluck('name'))}",
            )
            page = await db.table("products").orderBy("id").paginate(page=2, per_page=2)
            self.writeLine(
                (
                    "page="
                    f"{page.page}"
                    "/"
                    f"{page.lastPage}"
                    ":total="
                    f"{page.total}"
                    ":ids="
                    f"{[row['id'] for row in page.items]}"
                ),
            )
            self.writeLine(f"sum={await db.table('products').sum('price')}")
            totals = db.table("products").groupBy("active").selectRaw(
                "SUM(price)", alias="total",
            )
            self.writeLine(f"mean_group_total={await totals.avg('total')}")
            chunks = [
                [row["id"] for row in group]
                async for group in db.table("products").orderBy("id").chunks(size=3)
            ]
            self.writeLine(f"chunks={chunks}")
        return 0
```

```shell
uv run orionis db:read-demo
```

Expected output:

```text
base_count=2
stocked_ids=[1]
name=Orionis kit
missing=None
names=['Orionis kit', 'Python guide', 'Orionis pro', 'Plain pack']
page=2/2:total=4:ids=[3, 4]
sum=140
mean_group_total=70.0
chunks=[[1, 2, 3], [4]]
```
