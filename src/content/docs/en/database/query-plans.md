---
title: "SQL plans and expressions"
description: "Advanced reference for plans, clauses, enumerations and SQL language construction."
editUrl: true
lastUpdated: false
---

Builders produce plans; the connection compiles and executes them. Most application code should use the [query builder](/en/database/query-builder). These public dataclasses serve integrations and diagnostics; constructing one does not validate arbitrary data, open a connection or execute SQL. Import the native classes instead of copying their definitions.

Create `app/console/commands/query_plans_demo_command.py` in [the installed environment](/en/database#database-demo):


<a id="plan-to-sql"></a>

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

## Inspect a plan without executing it

```python
"""Inspect a real query plan without connecting to a database server."""

from orionis.console.base import BaseCommand
from orionis.database import Connection
from orionis.orm.query.expressions import (
    AggregateClause,
    AggregateFunction,
    JoinCondition,
    JoinExpression,
    JoinType,
    OrderClause,
    RawExpression,
    SelectPlan,
    SubQueryColumn,
    UnionClause,
    WhereClause,
    WhereType,
)
from orionis.orm.schema.table import TableDefinition

BRANCH_FILTER_COUNT = 2


def main() -> None:
    """Check projection, composition and the shallow plan clone.

    Returns
    -------
    None
        Print the observable plan properties without opening a connection.
    """
    table = TableDefinition(name="products")
    plan = SelectPlan(
        table=table,
        columns=("id", "name"),
        wheres=[WhereClause("stock", operator=">", value=7)],
        orders=[OrderClause("id")],
        limit_value=10,
    )
    connection = Connection("preview", {"driver": "sqlite", "prefix": "docs_"})
    sql = connection.toSql(plan)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"prefixed={'docs_products' in sql}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"values_bound={'7' not in sql}")  # noqa: T201
    branch = plan.clone()
    branch.wheres.append(WhereClause("name", value="Notebook"))
    # Print only synthetic demonstration results through the CLI output stream.
    result_clone_lists_independent = (
        len(plan.wheres) == 1 and len(branch.wheres) == BRANCH_FILTER_COUNT
    )
    print(  # noqa: T201
        (f"clone_lists_independent={result_clone_lists_independent}"),
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"clone_clause_shared={branch.wheres[0] is plan.wheres[0]}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"clone_table_shared={branch.table is plan.table}")  # noqa: T201
    total = SelectPlan(table=table, aggregate=AggregateClause(AggregateFunction.COUNT))
    projection = SubQueryColumn(total, "total_products")
    raw = RawExpression("stock + :extra", {"extra": 2}, alias="adjusted_stock")
    joined = JoinExpression(
        JoinType.LEFT,
        TableDefinition(name="categories"),
        "c",
        [JoinCondition("p.category_id", "=", "c.id")],
    )
    union = UnionClause(SelectPlan(table=table, columns=("id",)), all_rows=True)
    nested = WhereClause(
        "",
        WhereType.NESTED,
        value=[WhereClause("stock", operator=">", value=0)],
    )
    # Print only synthetic demonstration results through the CLI output stream.
    result_expression_objects = all(
        (projection.alias, raw.alias, joined.conditions, union.all_rows, nested.value),
    )
    print(  # noqa: T201
        (f"expression_objects={result_expression_objects}"),
    )


class QueryPlansDemoCommand(BaseCommand):
    """Inspect SQL compilation inside the current application runtime."""

    signature: str = "db:plans-demo"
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
uv run orionis db:plans-demo
```

All six lines print `True`. No tables or servers are required. Placeholders vary by dialect; the default preview does not inline values. `literal_binds=True` is a diagnostic option that can expose data and fail for types without a literal renderer.

## Execute a plan

For actual execution, use the complete [runtime exercise](/en/database/runtime-api). It creates its own table, declares columns, inserts data with `InsertPlan`, reads with `SelectPlan`, and uses `UpdatePlan` and `DeletePlan`. Direct reads return `list[dict]`; builder reads return `Collection`.

`query.toPlan()` exposes the live plan. Builder `toSql()` prepares a clone, including model scopes where applicable; directly compiling a live plan does not add those model policies. `Connection.toSql()` accepts SELECT plans only. To inspect other statements use the matching `SQLCompiler.compile*` method, without claiming that compilation tests a server.

```python
from app.models.user import User
from orionis.support.facades import DB

plan = User.query().select("id").toPlan().clone()
print(plan.table.name)
database = DB.connection("docs_queries")
query = database.table("products").where("active", True)
connection = manager.connection("docs_queries")
print(await connection.select(query.toPlan()))
```

## Enumerations and constants

<a id="constant-supported_operators"></a>

### `SUPPORTED_OPERATORS`

```text
SUPPORTED_OPERATORS: frozenset[str] = frozenset({'=', '==', '!=', '<>', '<', '<=', '>', '>=', 'like', 'not like', 'ilike', 'not ilike'})
```

<a id="enum-wheretype"></a>

### `WhereType`


`BASIC=basic`, `IN=in`, `NOT_IN=not_in`, `NULL=null`, `NOT_NULL=not_null`, `BETWEEN=between`, `NOT_BETWEEN=not_between`, `LIKE=like`, `NOT_LIKE=not_like`, `ILIKE=ilike`, `NOT_ILIKE=not_ilike`, `STARTS_WITH=starts_with`, `ENDS_WITH=ends_with`, `CONTAINS=contains`, `REGEXP=regexp`, `NESTED=nested`, `COLUMN=column`, `RAW=raw`, `EXISTS=exists`, `NOT_EXISTS=not_exists`.

<a id="constant-columnless_where_types"></a>

### `COLUMNLESS_WHERE_TYPES`

```text
COLUMNLESS_WHERE_TYPES: frozenset[WhereType] = frozenset({WhereType.NESTED, WhereType.RAW, WhereType.EXISTS, WhereType.NOT_EXISTS})
```

<a id="enum-lockmode"></a>

### `LockMode`


`UPDATE=update`, `SHARE=share`.

<a id="enum-sortdirection"></a>

### `SortDirection`


`ASC=asc`, `DESC=desc`.

<a id="enum-aggregatefunction"></a>

### `AggregateFunction`


`COUNT=count`, `MAX=max`, `MIN=min`, `AVG=avg`, `SUM=sum`.

<a id="enum-jointype"></a>

### `JoinType`


`INNER=inner`, `LEFT=left`, `RIGHT=right`, `FULL=full`, `CROSS=cross`.

WHERE, HAVING and ON conditions combine **left to right**: A OR B AND C is built as `(A OR B) AND C`. Use explicit groups to express different association. Enums do not guarantee support on every engine: RIGHT/FULL, regex and locks depend on the dialect.

## Public structures

<a id="plan-rawexpression"></a>

### `RawExpression`

Trusted SQL fragment with bound values. Its attributes are frozen, but its bindings dictionary remains mutable.

```text
RawExpression(sql: 'str', bindings: 'dict[str, Any]' = <factory>, alias: 'str | None' = None) -> None
```

| Field | Meaning |
| --- | --- |
| `sql` | SQL text with :name placeholders. |
| `bindings` | Names and values dictionary; a separate one is created for each instance. |
| `alias` | Source or projection alias; None retains its logical name where allowed. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
expression = RawExpression("price * :factor", {"factor": 2}, alias="double_price")
```

<a id="plan-subquerycolumn"></a>

### `SubQueryColumn`

Scalar subquery projection: it must produce one column and at most one row per evaluation. The engine determines the error if it returns several.

```text
SubQueryColumn(plan: 'SelectPlan', alias: 'str') -> None
```

| Field | Meaning |
| --- | --- |
| `plan` | SelectPlan incorporated into the outer query without executing another connection. |
| `alias` | Required scalar-column alias in the outer query. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
column = SubQueryColumn(SelectPlan(table=table, aggregate=AggregateClause(AggregateFunction.MAX, "price")), "maximum_price")
```

<a id="plan-whereclause"></a>

### `WhereClause`

WHERE or HAVING condition. Its type determines how value is interpreted; boolean connects it to the preceding condition.

```text
WhereClause(column: 'str', where_type: 'WhereType' = <WhereType.BASIC: 'basic'>, operator: 'str' = '=', value: 'Any' = None, boolean: 'str' = 'and') -> None
```

| Field | Meaning |
| --- | --- |
| `column` | Column name, optionally qualified; empty for columnless conditions. COUNT aggregates may use *. |
| `where_type` | WhereType condition kind; BASIC by default. |
| `operator` | Comparison operator; = by default. Use supported operators. |
| `value` | Scalar value; iterable for IN/BETWEEN; WhereClause list for NESTED; RawExpression for RAW; SelectPlan for EXISTS or subquery IN. |
| `boolean` | and or or, combined left to right with previous conditions. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
condition = WhereClause("price", operator=">=", value=10)
```

<a id="plan-orderclause"></a>

### `OrderClause`

One ordering column and its direction.

```text
OrderClause(column: 'str', direction: 'SortDirection' = <SortDirection.ASC: 'asc'>) -> None
```

| Field | Meaning |
| --- | --- |
| `column` | Column name, optionally qualified; empty for columnless conditions. COUNT aggregates may use *. |
| `direction` | SortDirection.ASC or DESC. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
order = OrderClause("id", SortDirection.DESC)
```

<a id="plan-aggregateclause"></a>

### `AggregateClause`

Aggregate replacing the SELECT projection. COUNT accepts *, while the others require a column.

```text
AggregateClause(function: 'AggregateFunction', column: 'str' = '*') -> None
```

| Field | Meaning |
| --- | --- |
| `function` | AggregateFunction: COUNT, MAX, MIN, AVG or SUM. |
| `column` | Column name, optionally qualified; empty for columnless conditions. COUNT aggregates may use *. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
aggregate = AggregateClause(AggregateFunction.SUM, "price")
```

<a id="plan-joincondition"></a>

### `JoinCondition`

Comparison between two column references in ON; second is not a bound value.

```text
JoinCondition(first: 'str', operator: 'str' = '=', second: 'str' = '', boolean: 'str' = 'and') -> None
```

| Field | Meaning |
| --- | --- |
| `first` | Left column reference; accepts table.column. |
| `operator` | Comparison operator; = by default. Use supported operators. |
| `second` | Right column reference, rather than a string literal value. |
| `boolean` | and or or, combined left to right with previous conditions. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
condition = JoinCondition("p.category_id", "=", "c.id")
```

### `KeyValues`

Import `KeyValues` from `orionis.orm.query.expressions`. For example, `KeyValues(("red", "blue"))` represents a one-column source of bound strings. With the join alias `requested`, use `requested.requested_key` in the join condition. This lets the database compare keys using its own collation.

<a id="plan-joinexpression"></a>

### `JoinExpression`

JOIN source, alias and ON conditions. A subquery source needs an alias. CROSS JOIN does not require ON.

```text
JoinExpression(join_type: 'JoinType', table: 'TableDefinition | SelectPlan | KeyValues', alias: 'str | None' = None, conditions: 'list[JoinCondition]' = <factory>) -> None
```

| Field | Meaning |
| --- | --- |
| `join_type` | JoinType subject to actual engine support. |
| `table` | `TableDefinition` for a table, `SelectPlan` for a derived query or `KeyValues` for a bound set of keys. Supply an alias for the last two. |
| `alias` | Source or projection alias; None retains its logical name where allowed. |
| `conditions` | JoinCondition list for ON. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
join = JoinExpression(JoinType.LEFT, TableDefinition(name="categories"), alias="c", conditions=[JoinCondition("p.category_id", "=", "c.id")])
```

<a id="plan-unionclause"></a>

### `UnionClause`

Additional SELECT, either removing duplicates or retaining them with UNION ALL.

```text
UnionClause(plan: 'SelectPlan', all_rows: 'bool' = False) -> None
```

| Field | Meaning |
| --- | --- |
| `plan` | SelectPlan incorporated into the outer query without executing another connection. |
| `all_rows` | False generates UNION; True generates UNION ALL. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
union = UnionClause(SelectPlan(table=table, columns=("id",)), all_rows=True)
```

<a id="plan-selectplan"></a>

### `SelectPlan`

Complete representation of a read. Its attributes can be inspected and modified; constructing it neither opens a connection nor executes SQL.

```text
SelectPlan(table: 'TableDefinition', alias: 'str | None' = None, joins: 'list[JoinExpression]' = <factory>, columns: 'tuple[str | SubQueryColumn | RawExpression, ...]' = (), wheres: 'list[WhereClause]' = <factory>, orders: 'list[OrderClause]' = <factory>, groups: 'list[str]' = <factory>, havings: 'list[WhereClause]' = <factory>, limit_value: 'int | None' = None, offset_value: 'int | None' = None, aggregate: 'AggregateClause | None' = None, distinct: 'bool' = False, lock: 'LockMode | None' = None, unions: 'list[UnionClause]' = <factory>) -> None
```

| Field | Meaning |
| --- | --- |
| `table` | `TableDefinition` for the target table. |
| `alias` | Source or projection alias; None retains its logical name where allowed. |
| `joins` | List of JoinExpression sources. |
| `columns` | Tuple of str, SubQueryColumn or RawExpression; empty selects all columns. |
| `wheres` | WhereClause list delimiting rows. An empty list adds no WHERE. |
| `orders` | OrderClause list applied to the read. |
| `groups` | List of GROUP BY column names. |
| `havings` | List of WhereClause conditions following grouping. |
| `limit_value` | Maximum rows; None adds no limit. |
| `offset_value` | Rows to skip; None adds no offset. |
| `aggregate` | AggregateClause, or None to retain the columns projection. |
| `distinct` | False by default; True requests SELECT DISTINCT. |
| `lock` | LockMode or None. SQLite omits row locking; Redshift rejects it. |
| `unions` | UnionClause list appended to the SELECT. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
plan = SelectPlan(table=table, columns=("id", "name"), wheres=[WhereClause("price", operator=">=", value=10)], orders=[OrderClause("id")], limit_value=10)
```

<a id="plan-insertplan"></a>

### `InsertPlan`

Table and list of rows to insert. It does not apply model configuration or events.

```text
InsertPlan(table: 'TableDefinition', values: 'list[dict[str, Any]]' = <factory>) -> None
```

| Field | Meaning |
| --- | --- |
| `table` | `TableDefinition` for the target table. |
| `values` | list[dict] in InsertPlan; column-to-value dict in UpdatePlan. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
plan = InsertPlan(table=table, values=[{"name": "Book", "price": 10}])
```

<a id="plan-updateplan"></a>

### `UpdatePlan`

Table, new values and update filters. It has no JOIN, ordering, limit or offset fields.

```text
UpdatePlan(table: 'TableDefinition', values: 'dict[str, Any]' = <factory>, wheres: 'list[WhereClause]' = <factory>) -> None
```

| Field | Meaning |
| --- | --- |
| `table` | `TableDefinition` for the target table. |
| `values` | list[dict] in InsertPlan; column-to-value dict in UpdatePlan. |
| `wheres` | WhereClause list delimiting rows. An empty list adds no WHERE. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
plan = UpdatePlan(table=table, values={"price": 12}, wheres=[WhereClause("id", value=1)])
```

<a id="plan-deleteplan"></a>

### `DeletePlan`

Table and deletion filters. An empty condition list means all rows.

```text
DeletePlan(table: 'TableDefinition', wheres: 'list[WhereClause]' = <factory>) -> None
```

| Field | Meaning |
| --- | --- |
| `table` | `TableDefinition` for the target table. |
| `wheres` | WhereClause list delimiting rows. An empty list adds no WHERE. |

Each `field(default_factory=list/dict)` creates a separate container. Other defaults and types appear in the declaration above.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
plan = DeletePlan(table=table, wheres=[WhereClause("id", value=1)])
```

<a id="plan-selectplan-clone"></a>

## `SelectPlan.clone() -> SelectPlan`

Copies joins, wheres, orders, groups, havings and unions lists; retains references to their elements and to table, columns and aggregate. Appending a clause to the clone does not change the original list, but changing a shared clause affects both. This is not a deep copy. `QueryBuilderBase.clone()` uses the same operation.

```python
from orionis.orm.query.expressions import SelectPlan, WhereClause
from orionis.orm.schema.table import TableDefinition

original = SelectPlan(
    table=TableDefinition(name="products"),
    wheres=[WhereClause("price", operator=">=", value=10)],
)
branch = original.clone()
branch.wheres.append(WhereClause("active", value=True))
assert len(original.wheres) == 1
assert len(branch.wheres) == 2
assert branch.wheres[0] is original.wheres[0]
assert branch.table is original.table
```


## Builder constructors

```text
QueryBuilderBase(table: TableDefinition | None = None) -> None
JoinClause() -> None
```

`QueryBuilderBase` creates an empty SelectPlan when no table is supplied and stores None as its connection name. It is the shared base; it does not itself provide connection resolution or row representation. Use `DB.table()` or `Model.query()` for executable queries. `JoinClause()` creates an empty ON list; its [methods](/en/database/joins-and-subqueries#api-join-on) only accumulate conditions.

```python
from orionis.orm.query.base_builder import QueryBuilderBase
from orionis.orm.query.join_clause import JoinClause
from orionis.orm.schema.table import TableDefinition

builder = QueryBuilderBase(TableDefinition(name="products"))
assert builder.toPlan().table.name == "products"
join = JoinClause().on("products.category_id", "=", "categories.id")
assert len(join.conditions()) == 1
```
