---
title: "Joins and subqueries"
description: "Join tables, configure ON clauses, correlated subqueries, derived tables and result unions."
editUrl: true
lastUpdated: false
---

A join combines rows; a subquery supplies another query as a filter, projection or derived table. They execute as part of the composed SQL statement, not as separate Python loops. Use qualified columns and distinct output aliases when joining tables with equal column names.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

## Read the result correctly

INNER omits product 4 because it has no matching category; LEFT retains it with NULL category data. A category with no products can appear in RIGHT/FULL joins when supported by the engine. CROSS multiplies row sets; here four products and three categories produce twelve pairs. Alias equal-named projected columns explicitly to avoid ambiguous or overwritten dictionary keys.

`selectSub(query, alias)` expects a scalar projection; ensure it returns one column and a scalar-compatible row set. `whereExists` checks whether a correlated subquery has a row; use `whereColumn` to correlate outer and inner identifiers. `joinSub` aliases a derived query and joins its selected columns. Subqueries must be usable by the statement's executing connection; selecting another connection on the inner builder does not create a cross-server join.

`union()` removes duplicate projected rows; `unionAll()` retains them. Branches need compatible column counts/types and aligned projection meanings. Model subqueries apply their scopes and soft-delete policy on a prepared clone; raw-table queries have no model policy to apply.

<a id="schema-joins"></a>

## Joining tables across schemas

Pass names such as `"sales.products"` and `"catalog.categories"`, then use explicit aliases. The selected database engine must support and grant access to those existing schemas. Schema qualification does not choose a second Orionis connection or coordinate different servers. SQLite attached databases are a separate engine feature, not a portable schema-creation mechanism.

RIGHT/FULL and row-lock capabilities vary across databases. The runnable example uses INNER/LEFT and subqueries on real SQLite; it does not prove every join variant against Oracle, SQL Server or other services. SQL Server and Oracle SQL generation is discussed in [dialects](/en/database/dialects-and-production).

The following expressions use `db` inside the demonstrated command, after its fixture has been prepared. They are API reference expressions, not extra application files.

## Operation reference

<a id="api-selectsub"></a>

### `selectSub()`

```text
selectSub(query: Any, alias: str) -> Self
```

Appends an aliased scalar subquery. The database requires one column and scalar cardinality; the builder does not turn several rows into a list.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Expression inside the prepared command: `db.table("products").select("id").selectSub(db.table("products").selectRaw("MAX(price)").toPlan(), "highest_price")`


<a id="api-whereexists"></a>

### `whereExists()`

```text
whereExists(query: Any) -> Self
```

Adds AND EXISTS. Filter by related-row existence without hydrating models.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Expression inside the prepared command: `db.table("products", alias="p").whereExists(db.table("categories", alias="c").select("c.id").whereColumn("c.id", "=", "p.category_id"))`


<a id="api-orwhereexists"></a>

### `orWhereExists()`

```text
orWhereExists(query: Any) -> Self
```

Adds OR EXISTS. Filter by related-row existence without hydrating models.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Expression inside the prepared command: `db.table("products", alias="p").orWhereExists(db.table("categories", alias="c").select("c.id").whereColumn("c.id", "=", "p.category_id"))`


<a id="api-wherenotexists"></a>

### `whereNotExists()`

```text
whereNotExists(query: Any) -> Self
```

Adds AND NOT EXISTS. Filter by related-row existence without hydrating models.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Expression inside the prepared command: `db.table("products", alias="p").whereNotExists(db.table("categories", alias="c").select("c.id").whereColumn("c.id", "=", "p.category_id"))`


<a id="api-orwherenotexists"></a>

### `orWhereNotExists()`

```text
orWhereNotExists(query: Any) -> Self
```

Adds OR NOT EXISTS. Filter by related-row existence without hydrating models.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Expression inside the prepared command: `db.table("products", alias="p").orWhereNotExists(db.table("categories", alias="c").select("c.id").whereColumn("c.id", "=", "p.category_id"))`


<a id="api-join"></a>

### `join()`

```text
join(table: str | TableDefinition, first: Any=None, operator: str | None=None, second: str | None=None, *, alias: str | None=None) -> Self
```

Adds a INNER JOIN. Accepts a column condition or a JoinClause callback combining conditions.

| Parameter | Use |
| --- | --- |
| `table` | Logical table name or TableDefinition. Separate a schema with a dot and use explicit aliases in joins. |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

An incomplete condition raises InvalidQueryException. Both ON operands must be columns; JOIN-type support depends on the engine.

Expression inside the prepared command: `db.table("products", alias="p").join("categories", "p.category_id", "=", "c.id", alias="c").select("p.id", "c.name")`


<a id="api-leftjoin"></a>

### `leftJoin()`

```text
leftJoin(table: str | TableDefinition, first: Any=None, operator: str | None=None, second: str | None=None, *, alias: str | None=None) -> Self
```

Adds a LEFT OUTER JOIN. Accepts a column condition or a JoinClause callback combining conditions.

| Parameter | Use |
| --- | --- |
| `table` | Logical table name or TableDefinition. Separate a schema with a dot and use explicit aliases in joins. |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

An incomplete condition raises InvalidQueryException. Both ON operands must be columns; JOIN-type support depends on the engine.

Expression inside the prepared command: `db.table("products", alias="p").leftJoin("categories", "p.category_id", "=", "c.id", alias="c").select("p.id", "c.name")`


<a id="api-rightjoin"></a>

### `rightJoin()`

```text
rightJoin(table: str | TableDefinition, first: Any=None, operator: str | None=None, second: str | None=None, *, alias: str | None=None) -> Self
```

Adds a RIGHT OUTER JOIN. Accepts a column condition or a JoinClause callback combining conditions.

| Parameter | Use |
| --- | --- |
| `table` | Logical table name or TableDefinition. Separate a schema with a dot and use explicit aliases in joins. |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

An incomplete condition raises InvalidQueryException. Both ON operands must be columns; JOIN-type support depends on the engine.

Expression inside the prepared command: `db.table("products", alias="p").rightJoin("categories", "p.category_id", "=", "c.id", alias="c").select("p.id", "c.name")`


<a id="api-fulljoin"></a>

### `fullJoin()`

```text
fullJoin(table: str | TableDefinition, first: Any=None, operator: str | None=None, second: str | None=None, *, alias: str | None=None) -> Self
```

Adds a FULL OUTER JOIN. Accepts a column condition or a JoinClause callback combining conditions.

| Parameter | Use |
| --- | --- |
| `table` | Logical table name or TableDefinition. Separate a schema with a dot and use explicit aliases in joins. |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

An incomplete condition raises InvalidQueryException. Both ON operands must be columns; JOIN-type support depends on the engine.

Expression inside the prepared command: `db.table("products", alias="p").fullJoin("categories", "p.category_id", "=", "c.id", alias="c").select("p.id", "c.name")`


<a id="api-crossjoin"></a>

### `crossJoin()`

```text
crossJoin(table: str | TableDefinition, *, alias: str | None=None) -> Self
```

Adds a Cartesian product without ON. The number of combinations can grow as left_rows * right_rows.

| Parameter | Use |
| --- | --- |
| `table` | Logical table name or TableDefinition. Separate a schema with a dot and use explicit aliases in joins. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Expression inside the prepared command: `db.table("products", alias="p").crossJoin("categories", alias="c").select("p.id", "c.id")`


<a id="api-joinsub"></a>

### `joinSub()`

```text
joinSub(query: Any, alias: str, first: Any=None, operator: str | None=None, second: str | None=None) -> Self
```

Adds a derived table with INNER JOIN; alias is required and projected columns must be addressable.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Accepts a builder, SelectPlan or synchronous callback. This API has no fullJoinSub.

Expression inside the prepared command: `db.table("products", alias="p").joinSub(db.table("categories").select("id", "name"), "c", "p.category_id", "=", "c.id").select("p.id", "c.name")`


<a id="api-leftjoinsub"></a>

### `leftJoinSub()`

```text
leftJoinSub(query: Any, alias: str, first: Any=None, operator: str | None=None, second: str | None=None) -> Self
```

Adds a derived table with LEFT OUTER JOIN; alias is required and projected columns must be addressable.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Accepts a builder, SelectPlan or synchronous callback. This API has no fullJoinSub.

Expression inside the prepared command: `db.table("products", alias="p").leftJoinSub(db.table("categories").select("id", "name"), "c", "p.category_id", "=", "c.id").select("p.id", "c.name")`


<a id="api-rightjoinsub"></a>

### `rightJoinSub()`

```text
rightJoinSub(query: Any, alias: str, first: Any=None, operator: str | None=None, second: str | None=None) -> Self
```

Adds a derived table with RIGHT OUTER JOIN; alias is required and projected columns must be addressable.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |
| `alias` | SQL alias for the projection or derived table, used to address its result. |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Accepts a builder, SelectPlan or synchronous callback. This API has no fullJoinSub.

Expression inside the prepared command: `db.table("products", alias="p").rightJoinSub(db.table("categories").select("id", "name"), "c", "p.category_id", "=", "c.id").select("p.id", "c.name")`


<a id="api-union"></a>

### `union()`

```text
union(query: Any) -> Self
```

Combines results with UNION removing duplicates.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Both queries must have projections compatible in count and type; final validation belongs to the engine.

Expression inside the prepared command: `db.table("products").select("name").union(db.table("categories").select("name"))`


<a id="api-unionall"></a>

### `unionAll()`

```text
unionAll(query: Any) -> Self
```

Combines results with UNION ALL preserving duplicates.

| Parameter | Use |
| --- | --- |
| `query` | Builder, SelectPlan or synchronous callback configuring a fresh builder. A coroutine is not awaited. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Both queries must have projections compatible in count and type; final validation belongs to the engine.

Expression inside the prepared command: `db.table("products").select("name").unionAll(db.table("categories").select("name"))`


<a id="api-join-on"></a>

### `on()`

```text
on(first: str, operator: str, second: str) -> Self
```

Appends an AND-combined column comparison.

| Parameter | Use |
| --- | --- |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The first/second arguments are column references. For a bound value use a filter outside ON; JoinClause has no where().

Expression inside the prepared command: `JoinClause().on("p.category_id", "=", "c.id")`


<a id="api-join-oron"></a>

### `orOn()`

```text
orOn(first: str, operator: str, second: str) -> Self
```

Appends an OR-combined column comparison.

| Parameter | Use |
| --- | --- |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The first/second arguments are column references. For a bound value use a filter outside ON; JoinClause has no where().

Expression inside the prepared command: `JoinClause().on("p.category_id", "=", "c.id").orOn("p.category_id", "=", "c.parent_id")`


<a id="api-join-conditions"></a>

### `conditions()`

```text
conditions() -> list[JoinCondition]
```

Returns the live ON-condition list in order. Does not execute SQL or copy the list.

**Result:** `list[JoinCondition]`.

The first/second arguments are column references. For a bound value use a filter outside ON; JoinClause has no where().

Expression inside the prepared command: `JoinClause().on("p.category_id", "=", "c.id").conditions()`


[DB facade](/en/database/db-facade) · [ORM queries](/en/orm/querying) · [Testing scenario](/en/orm/testing)

## Join the prepared products and categories

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Prepare the [temporary products and categories](/en/database/db-facade#query-demo-data). They include a product without a category and a category without products, so the difference between an inner and outer join is observable. Save this complete command module.
Save `app/console/commands/joins_and_subqueries_demo_command.py`:

```python
"""Check db:join-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm.query.join_clause import JoinClause


class DbJoinDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:join-demo"
    description: str = "Run the isolated db:join-demo example."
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
            joined = (
                await db.table("products", alias="p")
                .join("categories", "p.category_id", "=", "c.id", alias="c")
                .select("p.id")
                .selectRaw("c.name", alias="category")
                .orderBy("p.id")
                .get()
            )
            self.writeLine(f"inner={joined.all()}")
            left = (
                await db.table("products", alias="p")
                .leftJoin("categories", "p.category_id", "=", "c.id", alias="c")
                .select("p.id")
                .selectRaw("c.name", alias="category")
                .orderBy("p.id")
                .get()
            )
            self.writeLine(f"left_ids={[row['id'] for row in left]}")
            sub = (
                db.table("categories", alias="c")
                .select("c.id")
                .whereColumn("c.id", "=", "p.category_id")
            )
            existing = (
                await db.table("products", alias="p")
                .whereExists(sub)
                .select("p.id")
                .orderBy("p.id")
                .get()
            )
            self.writeLine(f"exists_ids={[row['id'] for row in existing]}")
            highest = (
                await db.table("products")
                .select("id")
                .selectSub(db.table("products").selectRaw("MAX(price)"), "highest")
                .where("id", 1)
                .first()
            )
            self.writeLine(f"scalar_subquery={highest['highest']}")
            names = (
                await db.table("products")
                .select("name")
                .unionAll(db.table("categories").select("name"))
                .get()
            )
            self.writeLine(f"union_all_count={len(names)}")
            conditions = JoinClause().on("p.category_id", "=", "c.id").conditions()
            self.writeLine(f"join_conditions={len(conditions)}")
        return 0
```

```shell
uv run orionis db:join-demo
```

Expected output:

```text
inner=[{'id': 1, 'category': 'Books'}, {'id': 2, 'category': 'Books'}, {'id': 3, 'category': 'Accessories'}]
left_ids=[1, 2, 3, 4]
exists_ids=[1, 2, 3]
scalar_subquery=100
union_all_count=7
join_conditions=1
```
