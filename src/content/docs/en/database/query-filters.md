---
title: "Filters and conditions"
description: "Combine conditions, logical groups, NULL, ranges, patterns and bound SQL without interpolating user values."
editUrl: true
lastUpdated: false
---

Filters describe a row set. The two-argument form `where("stock", 5)` means equality; `where("stock", ">", 0)` supplies an operator. Values become bindings. Identifiers and raw SQL remain application-controlled SQL structure.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

Run each fragment in an asynchronous service method using its injected gateway. For the sample results, use the [four-product catalog](/en/database/db-facade#query-demo-data) inside `async with query_demo_database(manager) as db:`. Start each write example with fresh, disposable data.

## Group alternatives deliberately

The callback in the example produces `active = true AND (stock > 0 OR price < 20)`. Without grouping, `AND`/`OR` precedence can admit inactive products. Conditions combine in the declared order: `A OR B AND C` becomes `(A OR B) AND C`. The callback must be synchronous; it configures conditions and its return value is ignored. It cannot await another service.

`whereColumn` compares two identifiers, not an identifier and a literal. `whereIn` accepts an iterable or compatible subquery; an empty IN set matches nothing and an empty NOT IN excludes nothing. `whereBetween` uses exactly two inclusive endpoints. NULL needs `whereNull`/`whereNotNull`; SQL's three-valued logic means negation is not always the complement of a positive predicate.

An empty grouped callback is a true condition: `orWhere(lambda group: None)` can widen the result to every row. Do not generate empty OR groups from optional filters; an empty `where({})` adds no conditions.

```python
from orionis.support.facades import DB

db = DB.connection("docs_queries")
preview = await db.table("products").orderBy("id").limit(2).get()
print([row["id"] for row in preview])  # [1, 2]
```

## Text, raw SQL and HAVING

`whereLike` takes an SQL pattern where `%` and `_` are wildcards; `whereStartsWith`, `whereEndsWith` and `whereContains` add their own pattern boundaries without escaping `%` or `_` in the supplied value. These characters still act as SQL wildcards; use an engine-appropriate explicit escape strategy when literal matching is required. Case behavior depends on the operator, dialect and collation; `whereILike` requests case-insensitive matching. Regex syntax and availability are backend-dependent; do not assume one portable regex engine.

`whereRaw(sql, bindings)` and `havingRaw(...)` bind values only. Their SQL text and identifiers remain trusted application code. For aggregate filters, `WHERE` selects rows before grouping; `HAVING` filters the groups. Grouped projections should select grouped columns or aggregates, as in the runnable example.

Use fresh builders for separate alternatives. Before an update/delete, inspect that the condition actually identifies the intended row set; a `limit()` on a SELECT is not a safety cap for these writes. See [writes](/en/database/query-writes).


## Operation reference

<a id="api-where"></a>

### `where()`

```text
where(column: Any, *args: Any) -> Self
```

Adds AND conditions. Supports equality, explicit operator, equality dictionary and grouped callback.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `args` | One value for equality, or two arguments (operator, value). Dictionary and callback forms need neither. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Supported operators: =, ==, !=, <>, <, <=, >, >=, like, not like, ilike and not ilike. An unsupported operator or wrong arity raises InvalidQueryException. With None, only =/== become IS NULL and !=/<> become IS NOT NULL. Other operators are not converted and may fail compilation.

```python
query = db.table("products").where("active", True).where("stock", ">", 0)
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwhere"></a>

### `orWhere()`

```text
orWhere(column: Any, *args: Any) -> Self
```

Adds OR conditions. Supports equality, explicit operator, equality dictionary and grouped callback.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `args` | One value for equality, or two arguments (operator, value). Dictionary and callback forms need neither. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Supported operators: =, ==, !=, <>, <, <=, >, >=, like, not like, ilike and not ilike. An unsupported operator or wrong arity raises InvalidQueryException. With None, only =/== become IS NULL and !=/<> become IS NOT NULL. Other operators are not converted and may fail compilation.

```python
query = db.table("products").where("active", True).orWhere("stock", ">", 0)
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherein"></a>

### `whereIn()`

```text
whereIn(column: str, values: Any) -> Self
```

Filters by membership in an iterable or subquery, combined with AND.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `values` | Values to insert/update, or iterable/subquery in membership filters; see this operation’s behavior. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The iterable is materialized when configuring the clause; a Collection is unwrapped. IN([]) matches no rows and NOT IN([]) excludes none, including NULL columns. None is not an empty iterable: it raises TypeError while constructing the clause.

```python
query = db.table("products").where("active", True).whereIn("id", [1, 2, 3])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherein"></a>

### `orWhereIn()`

```text
orWhereIn(column: str, values: Any) -> Self
```

Filters by membership in an iterable or subquery, combined with OR.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `values` | Values to insert/update, or iterable/subquery in membership filters; see this operation’s behavior. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The iterable is materialized when configuring the clause; a Collection is unwrapped. IN([]) matches no rows and NOT IN([]) excludes none, including NULL columns. None is not an empty iterable: it raises TypeError while constructing the clause.

```python
query = db.table("products").where("active", True).orWhereIn("id", [1, 2, 3])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotin"></a>

### `whereNotIn()`

```text
whereNotIn(column: str, values: Any) -> Self
```

Filters by exclusion from an iterable or subquery, combined with AND.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `values` | Values to insert/update, or iterable/subquery in membership filters; see this operation’s behavior. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The iterable is materialized when configuring the clause; a Collection is unwrapped. IN([]) matches no rows and NOT IN([]) excludes none, including NULL columns. None is not an empty iterable: it raises TypeError while constructing the clause.

```python
query = db.table("products").where("active", True).whereNotIn("id", [1, 2, 3])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherenotin"></a>

### `orWhereNotIn()`

```text
orWhereNotIn(column: str, values: Any) -> Self
```

Filters by exclusion from an iterable or subquery, combined with OR.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `values` | Values to insert/update, or iterable/subquery in membership filters; see this operation’s behavior. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The iterable is materialized when configuring the clause; a Collection is unwrapped. IN([]) matches no rows and NOT IN([]) excludes none, including NULL columns. None is not an empty iterable: it raises TypeError while constructing the clause.

```python
query = db.table("products").where("active", True).orWhereNotIn("id", [1, 2, 3])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenull"></a>

### `whereNull()`

```text
whereNull(column: str) -> Self
```

Adds IS NULL with AND; checks SQL absence, not an empty string.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").where("active", True).whereNull("description")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherenull"></a>

### `orWhereNull()`

```text
orWhereNull(column: str) -> Self
```

Adds IS NULL with OR; checks SQL absence, not an empty string.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").where("active", True).orWhereNull("description")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotnull"></a>

### `whereNotNull()`

```text
whereNotNull(column: str) -> Self
```

Adds IS NOT NULL with AND; checks SQL absence, not an empty string.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").where("active", True).whereNotNull("description")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherenotnull"></a>

### `orWhereNotNull()`

```text
orWhereNotNull(column: str) -> Self
```

Adds IS NOT NULL with OR; checks SQL absence, not an empty string.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").where("active", True).orWhereNotNull("description")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherebetween"></a>

### `whereBetween()`

```text
whereBetween(column: str, bounds: Iterable[Any]) -> Self
```

Adds BETWEEN with two inclusive bounds.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `bounds` | Iterable of exactly two bounds, lower and upper, included by BETWEEN. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Any number of bounds other than two raises InvalidQueryException while constructing the clause.

```python
query = db.table("products").whereBetween("price", [10, 100])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotbetween"></a>

### `whereNotBetween()`

```text
whereNotBetween(column: str, bounds: Iterable[Any]) -> Self
```

Adds NOT BETWEEN with two inclusive bounds.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `bounds` | Iterable of exactly two bounds, lower and upper, included by BETWEEN. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Any number of bounds other than two raises InvalidQueryException while constructing the clause.

```python
query = db.table("products").whereNotBetween("price", [10, 100])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherelike"></a>

### `whereLike()`

```text
whereLike(column: str, pattern: str) -> Self
```

Adds the LIKE pattern. % and _ retain wildcard meaning.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `pattern` | LIKE/ILIKE or engine regular-expression pattern; bound as a value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Case sensitivity depends on operator, dialect and collation. The compiler adapts ILIKE through SQLAlchemy; it does not promise identical collation across engines.

```python
query = db.table("products").whereLike("name", "%orionis%")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotlike"></a>

### `whereNotLike()`

```text
whereNotLike(column: str, pattern: str) -> Self
```

Adds the NOT LIKE pattern. % and _ retain wildcard meaning.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `pattern` | LIKE/ILIKE or engine regular-expression pattern; bound as a value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Case sensitivity depends on operator, dialect and collation. The compiler adapts ILIKE through SQLAlchemy; it does not promise identical collation across engines.

```python
query = db.table("products").whereNotLike("name", "%orionis%")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-whereilike"></a>

### `whereILike()`

```text
whereILike(column: str, pattern: str) -> Self
```

Adds the ILIKE pattern. % and _ retain wildcard meaning.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `pattern` | LIKE/ILIKE or engine regular-expression pattern; bound as a value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Case sensitivity depends on operator, dialect and collation. The compiler adapts ILIKE through SQLAlchemy; it does not promise identical collation across engines.

```python
query = db.table("products").whereILike("name", "%orionis%")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotilike"></a>

### `whereNotILike()`

```text
whereNotILike(column: str, pattern: str) -> Self
```

Adds the NOT ILIKE pattern. % and _ retain wildcard meaning.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `pattern` | LIKE/ILIKE or engine regular-expression pattern; bound as a value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Case sensitivity depends on operator, dialect and collation. The compiler adapts ILIKE through SQLAlchemy; it does not promise identical collation across engines.

```python
query = db.table("products").whereNotILike("name", "%orionis%")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherestartswith"></a>

### `whereStartsWith()`

```text
whereStartsWith(column: str, value: str) -> Self
```

Finds text that starts with the literal value; the compiler uses LIKE with the corresponding prefix/suffix.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `value` | Option value or literal filter text. Limits/offsets must be nonnegative integers and cannot be bool. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Autoescape is not enabled: % and _ within the value retain wildcard semantics.

```python
query = db.table("products").whereStartsWith("name", "Orionis")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-whereendswith"></a>

### `whereEndsWith()`

```text
whereEndsWith(column: str, value: str) -> Self
```

Finds text that ends with the literal value; the compiler uses LIKE with the corresponding prefix/suffix.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `value` | Option value or literal filter text. Limits/offsets must be nonnegative integers and cannot be bool. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Autoescape is not enabled: % and _ within the value retain wildcard semantics.

```python
query = db.table("products").whereEndsWith("name", "kit")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherecontains"></a>

### `whereContains()`

```text
whereContains(column: str, value: str) -> Self
```

Finds text that contains the literal value; the compiler uses LIKE with the corresponding prefix/suffix.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `value` | Option value or literal filter text. Limits/offsets must be nonnegative integers and cannot be bool. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Autoescape is not enabled: % and _ within the value retain wildcard semantics.

```python
query = db.table("products").whereContains("name", "pro")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-whereregexpmatch"></a>

### `whereRegexpMatch()`

```text
whereRegexpMatch(column: str, pattern: str) -> Self
```

Matches a regular expression using the dialect’s regexp_match operation.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `pattern` | LIKE/ILIKE or engine regular-expression pattern; bound as a value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

Regex language and availability depend on the engine. Compilable syntax does not guarantee server support.

```python
query = db.table("products").whereRegexpMatch("name", "^Orionis")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherecolumn"></a>

### `whereColumn()`

```text
whereColumn(first: str, operator: str, second: str) -> Self
```

Compares two column references with AND; the second operand is not a bound value.

| Parameter | Use |
| --- | --- |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The operator is validated against SUPPORTED_OPERATORS; column names must come from the application.

```python
query = db.table("products").whereColumn("stock", ">=", "reserved")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherecolumn"></a>

### `orWhereColumn()`

```text
orWhereColumn(first: str, operator: str, second: str) -> Self
```

Compares two column references with OR; the second operand is not a bound value.

| Parameter | Use |
| --- | --- |
| `first` | Left ON column, or synchronous callback receiving JoinClause. |
| `operator` | Comparison operator. Basic conditions validate it against SUPPORTED_OPERATORS. |
| `second` | Right-hand column reference, not a user value. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The operator is validated against SUPPORTED_OPERATORS; column names must come from the application.

```python
query = db.table("products").where("active", True).orWhereColumn("stock", ">=", "reserved")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-whereraw"></a>

### `whereRaw()`

```text
whereRaw(sql: str, bindings: dict[str, Any] | None=None) -> Self
```

Adds a trusted SQL expression with AND, keeping named parameters separate.

| Parameter | Use |
| --- | --- |
| `sql` | Developer-authored SQL fragment; variable values go through bindings. |
| `bindings` | Dictionary of named :name parameters. None adds no bindings. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The builder copies the bindings dictionary. SQL fragment syntax remains the developer’s responsibility.

```python
query = db.table("products").whereRaw("price >= :minimum", {"minimum": 10})
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwhereraw"></a>

### `orWhereRaw()`

```text
orWhereRaw(sql: str, bindings: dict[str, Any] | None=None) -> Self
```

Adds a trusted SQL expression with OR, keeping named parameters separate.

| Parameter | Use |
| --- | --- |
| `sql` | Developer-authored SQL fragment; variable values go through bindings. |
| `bindings` | Dictionary of named :name parameters. None adds no bindings. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

The builder copies the bindings dictionary. SQL fragment syntax remains the developer’s responsibility.

```python
query = db.table("products").where("active", True).orWhereRaw("price >= :minimum", {"minimum": 10})
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-having"></a>

### `having()`

```text
having(column: Any, *args: Any) -> Self
```

Adds a post-grouping AND filter. Shares where() calling forms.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `args` | One value for equality, or two arguments (operator, value). Dictionary and callback forms need neither. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

A callback collects its where conditions into a HAVING group; it does not add a subquery.

```python
query = db.table("products").select("category_id")
query.selectRaw("COUNT(*)", alias="total").groupBy("category_id")
query.having("category_id", ">", 0)
rows = await query.get()
print([(row["category_id"], row["total"]) for row in rows])
```

<a id="api-orhaving"></a>

### `orHaving()`

```text
orHaving(column: Any, *args: Any) -> Self
```

Adds a post-grouping OR filter. Shares where() calling forms.

| Parameter | Use |
| --- | --- |
| `column` | Operation column; where/having also accept an equality dictionary or grouping callback. |
| `args` | One value for equality, or two arguments (operator, value). Dictionary and callback forms need neither. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

A callback collects its where conditions into a HAVING group; it does not add a subquery.

```python
query = db.table("products").select("category_id")
query.selectRaw("COUNT(*)", alias="total").groupBy("category_id")
query.having("category_id", "=", 1)
query.orHaving("category_id", ">", 0)
rows = await query.get()
print([(row["category_id"], row["total"]) for row in rows])
```

<a id="api-havingraw"></a>

### `havingRaw()`

```text
havingRaw(sql: str, bindings: dict[str, Any] | None=None) -> Self
```

Adds a HAVING condition with trusted SQL and named bindings; combined with AND.

| Parameter | Use |
| --- | --- |
| `sql` | Developer-authored SQL fragment; variable values go through bindings. |
| `bindings` | Dictionary of named :name parameters. None adds no bindings. |

**Result:** the same mutable builder (`Self`); does not execute SQL.

```python
query = db.table("products").select("category_id")
query.selectRaw("COUNT(*)", alias="total").groupBy("category_id")
query.havingRaw("COUNT(*) > :minimum", {"minimum": 1})
rows = await query.get()
print([(row["category_id"], row["total"]) for row in rows])
```

[DB facade](/en/database/db-facade) · [ORM queries](/en/orm/querying) · [Testing scenario](/en/orm/testing)

## Execute grouped and typed filters

**Optional isolated verification.** This command and helper only reproduce reference data. Use the preceding operations directly from services with their current connection. Do not change the default connection, run business migrations or prepare another project for this check.

Prepare the [isolated example data](/en/database/db-facade#query-demo-data) first. This command uses only that temporary database. Save the complete module below.
Save `app/console/commands/query_filters_demo_command.py`:

```python
"""Check db:filter-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager

ACTIVE_FILTER = True


class DbFilterDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:filter-demo"
    description: str = "Run the isolated db:filter-demo example."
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
            query = (
                db.table("products")
                .where("active", ACTIVE_FILTER)
                .where(
                    lambda group: group.where("stock", ">", 0).orWhere(
                        "price",
                        "<",
                        20,
                    ),
                )
            )
            self.writeLine(
                f"grouped={[row['id'] for row in await query.orderBy('id').get()]}",
            )
            queries = {
                "null": db.table("products").whereNull("description"),
                "range": db.table("products").whereBetween("price", [15, 20]),
                "contains": db.table("products").whereContains("name", "pro"),
                "empty_in": db.table("products").whereIn("id", []),
                "column": db.table("products").whereColumn("stock", ">", "reserved"),
                "bound_raw": db.table("products").whereRaw(
                    "price >= :minimum",
                    {"minimum": 20},
                ),
            }
            for label, selected in queries.items():
                self.writeLine(
                    (
                        f"{label}"
                        "="
                        f"{[row['id'] for row in await selected.orderBy('id').get()]}"
                    ),
                )
            grouped = (
                await db.table("products")
                .select("category_id")
                .selectRaw("COUNT(*)", alias="total")
                .groupBy("category_id")
                .havingRaw("COUNT(*) > :minimum", {"minimum": 1})
                .get()
            )
            self.writeLine(f"having={grouped.all()}")
        return 0
```

```shell
uv run orionis db:filter-demo
```

Expected output:

```text
grouped=[1, 2]
null=[1, 4]
range=[1, 2]
contains=[3]
empty_in=[]
column=[1, 3]
bound_raw=[1, 3]
having=[{'category_id': 1, 'total': 2}]
```
