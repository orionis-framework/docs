---
title: "Table and type definitions"
description: "TableDefinition, ColumnOptions, composite constraints, and shared metadata."
editUrl: true
lastUpdated: false
---

`Model`, `Schema`, and the compiler share a backend independent table representation: `TableDefinition`. `Integer`, `String`, and the other types are `ColumnDefinition` objects; structured constraints complete the physical schema. This reference covers public metadata. The [type catalog](/en/database/column-types) contains all 39 logical types, their 40 factories, constructors, arguments, and examples; [modifiers](/en/database/schema-modifiers) explain every fluent operation.

Save the following complete model module as `app/models/project.py` in the [ORM application](/en/orm#orm-demo). It defines storage metadata and a model, with no SQL access at import time. The definition uses the same public `Column` factories available to migration blueprints.

```python
"""Share a stable project schema with its model."""

from typing import ClassVar

from orionis.database.schema.column import Column
from orionis.orm import Model
from orionis.orm.schema import TableDefinition
from orionis.orm.schema.constraints import TableIndex, UniqueConstraint


class ProjectsV1Schema:
    """Keep the original project schema stable for migrations."""

    table_definition: ClassVar[TableDefinition] = TableDefinition(
        name="projects",
        columns={
            "id": Column.id(),
            "name": Column.string("name", 120),
            "slug": Column.string("slug", 160),
        },
        primary_key="id",
        unique_constraints=(UniqueConstraint(("slug",), name="uq_project_slug"),),
        indexes=(TableIndex(("name",), name="ix_project_name"),),
    )


class Project(Model):
    """Map project rows with the same versioned schema definition."""

    table_definition: ClassVar[TableDefinition] = ProjectsV1Schema.table_definition
    timestamps = False
    fillable: ClassVar[list[str]] = ["name", "slug"]
```

The definition executes no DDL. A migration calls `await Schema.createFromDefinition(ProjectsV1Schema.table_definition)`; `Project` can be used once its table exists. Preserve V1 and introduce a new definition for future changes to keep history reproducible. [`Model` definitions](/en/orm/models-and-attributes) explain how inline columns and explicit metadata are integrated.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## `TableDefinition`

A dataclass with frozen=True, slots=True, eq=False. Fields accept positional or keyword arguments in this order. Frozen prevents field reassignment but **does not deeply freeze** the columns dictionary or its `ColumnDefinition` values: do not mutate a version used by historical migrations.

<a id="tabledefinition-name"></a>

### name

```text
name: str
```

Logical name without the connection prefix. Required.

<a id="tabledefinition-columns"></a>

### columns

```text
columns: dict[str, ColumnDefinition] = field(default_factory=dict)
```

A fresh, initially empty name → `ColumnDefinition` dictionary. Insertion order determines column order. The dictionary key is the SQL name used by the compiler.

<a id="tabledefinition-primary_key"></a>

### primary_key

```text
primary_key: str = 'id'
```

Single key name, default id. This neither creates a missing column nor marks an arbitrary definition as primary by itself: declare primary() on the column, or use composite_primary_key for a composite constraint.

<a id="tabledefinition-schema"></a>

### schema

```text
schema: str | None = None
```

Owning SQL schema; None uses the default. This does not create the schema automatically.

<a id="tabledefinition-comment"></a>

### comment

```text
comment: str | None = None
```

Table comment or None; storage is backend dependent.

<a id="tabledefinition-composite_primary_key"></a>

### composite_primary_key

```text
composite_primary_key: tuple[str, ...] | None = None
```

Ordered tuple or None; translated to PrimaryKeyConstraint. Takes precedence over the simple key representation for the schema. This does not turn `Model.primary_key` into a supported tuple.

<a id="tabledefinition-unique_constraints"></a>

### unique_constraints

```text
unique_constraints: tuple[UniqueConstraint, ...] = ()
```

Tuple of `UniqueConstraint` values, default (). Supports simple or composite constraints with optional names.

<a id="tabledefinition-foreign_keys"></a>

### foreign_keys

```text
foreign_keys: tuple[CompositeForeignKey, ...] = ()
```

Tuple of `CompositeForeignKey` values, default (). Aligns local and referenced columns by position.

<a id="tabledefinition-indexes"></a>

### indexes

```text
indexes: tuple[TableIndex, ...] = ()
```

Tuple of `TableIndex` values, default (). Retains each index column order, name, and uniqueness.

<a id="tabledefinition-columnnames"></a>

### columnNames

```text
columnNames() -> tuple[str, ...]
```

columnNames returns an ordered name tuple; hasColumn checks membership and returns bool. Both read metadata and do not inspect the database.

```python
from orionis.orm import Integer, String
from orionis.orm.schema import TableDefinition

table = TableDefinition(name="notes", columns={"id": Integer(), "name": String(60)})
print(table.columnNames())  # ("id", "name")
```

<a id="tabledefinition-hascolumn"></a>

### hasColumn

```text
hasColumn(name: str) -> bool
```

columnNames returns an ordered name tuple; hasColumn checks membership and returns bool. Both read metadata and do not inspect the database.

```python
definition = ProjectsV1Schema.table_definition
names = definition.columnNames()
contains_slug = definition.hasColumn("slug")
```

## Structured constraints

These are frozen/slotted dataclasses with no SQL access. Required arguments have no default; optional defaults appear in the signatures. There is no comprehensive early validation of lengths, columns, or server compatibility. Supply nonempty tuples, existing columns, and equal counts of local and referenced columns.

<a id="uniqueconstraint-init"></a>

### `UniqueConstraint`

```text
UniqueConstraint(columns: tuple[str, ...], name: str | None = None)
```

columns identifies jointly unique columns; name leaves naming to the backend when None.

```python
from orionis.orm.schema.constraints import UniqueConstraint

slug_key = UniqueConstraint(columns=("tenant_id", "slug"), name="uq_project_slug")
print(slug_key.columns)  # ("tenant_id", "slug")
```

<a id="tableindex-init"></a>

### `TableIndex`

```text
TableIndex(columns: tuple[str, ...], name: str | None = None, unique: bool = False)
```

columns preserves order; name=None produces `ix_<logical_table>_<columns>`; unique requests uniqueness.

```python
from orionis.orm.schema.constraints import TableIndex

by_status = TableIndex(columns=("tenant_id", "status"), name="ix_project_status")
print(by_status.columns, by_status.unique)  # ("tenant_id", "status") False
```

<a id="compositeforeignkey-init"></a>

### `CompositeForeignKey`

```text
CompositeForeignKey(columns: tuple[str, ...], ref_table: str, ref_columns: tuple[str, ...], name: str | None = None)
```

ref_table accepts schema.table. columns and ref_columns align by position. No ondelete, onupdate, or deferrable arguments exist.

```python
from orionis.orm.schema.constraints import CompositeForeignKey

article = CompositeForeignKey(
    columns=("tenant_id", "article_id"),
    ref_table="articles",
    ref_columns=("tenant_id", "id"),
    name="fk_comment_article",
)
print(list(zip(article.columns, article.ref_columns, strict=True)))
# [("tenant_id", "tenant_id"), ("article_id", "id")]
```

<a id="foreignreference-init"></a>

### `ForeignReference`

```text
ForeignReference(table: str, column: str)
```

Contains a single column reference. Its constructor stores values; parse validates table.column syntax.

<a id="foreignreference-parse"></a>

```text
ForeignReference.parse(reference: str) -> ForeignReference
ForeignReference.qualified() -> str
```

```python
from orionis.orm.schema.constraints import ForeignReference


reference = ForeignReference("users", "id")
assert reference == ForeignReference.parse("users.id")
assert reference.table == "users"
assert reference.column == "id"
assert reference.qualified() == "users.id"
```

parse is a classmethod requiring exactly two nonempty segments; schema.table.column, incomplete strings, or nonstrings raise `ValueError`. qualified is an instance method returning table.column. Use `CompositeForeignKey` for schema qualified targets.

### Composite key example

The articles table must exist with a compatible UNIQUE or PRIMARY KEY over (tenant_id, id). Enable foreign keys on SQLite to enforce references.

```python
from orionis.database.schema.column import Column
from orionis.orm.schema import TableDefinition
from orionis.orm.schema.constraints import CompositeForeignKey


TRANSLATIONS_V1 = TableDefinition(
    name="article_translations",
    columns={
        "tenant_id": Column.integer("tenant_id"),
        "article_id": Column.integer("article_id"),
        "locale": Column.string("locale", 10),
        "title": Column.string("title", 120),
    },
    composite_primary_key=("tenant_id", "article_id", "locale"),
    foreign_keys=(
        CompositeForeignKey(
            columns=("tenant_id", "article_id"),
            ref_table="articles",
            ref_columns=("tenant_id", "id"),
            name="fk_translation_article",
        ),
    ),
)
```

<a id="columnoptions-init"></a>

## `ColumnOptions`

A frozen=True/slots=True dataclass. Its constructor accepts all fields below, positionally or by keyword, with the displayed defaults. `ColumnDefinition` copies each option onto its own attributes; prefer concrete constructors from the [catalog](/en/database/column-types).

<a id="columnoptions-length"></a>

### length

```text
length: int | None = None
```

String-like and binary length. Concrete constructors validate their own allowed values.

<a id="columnoptions-precision"></a>

### precision

```text
precision: int | None = None
```

`Numeric` precision.

<a id="columnoptions-scale"></a>

### scale

```text
scale: int | None = None
```

Decimal scale.

<a id="columnoptions-decimal_return_scale"></a>

### decimal_return_scale

```text
decimal_return_scale: int | None = None
```

Scale for Decimal conversion.

<a id="columnoptions-as_decimal"></a>

### as_decimal

```text
as_decimal: bool = True
```

Decimal conversion; public type constructors call this asdecimal. `Float`/`Double` change it to False.

<a id="columnoptions-enum_values"></a>

### enum_values

```text
enum_values: tuple[str, ...] = ()
```

`Enum` string members.

<a id="columnoptions-enum_name"></a>

### enum_name

```text
enum_name: str | None = None
```

`Enum` type name; constructors call this name.

<a id="columnoptions-native_enum"></a>

### native_enum

```text
native_enum: bool = True
```

Request native ENUM.

<a id="columnoptions-validate_strings"></a>

### validate_strings

```text
validate_strings: bool = False
```

`Enum` string validation.

<a id="columnoptions-create_constraint"></a>

### create_constraint

```text
create_constraint: bool = False
```

CHECK for emulated booleans/enums.

<a id="columnoptions-constraint_name"></a>

### constraint_name

```text
constraint_name: str | None = None
```

`Boolean` CHECK name.

<a id="columnoptions-timezone"></a>

### timezone

```text
timezone: bool = False
```

`DateTime`/`Time` timezone support where available; `Date()` has no timezone argument.

<a id="columnoptions-collation"></a>

### collation

```text
collation: str | None = None
```

`Text` collation.

<a id="columnoptions-as_uuid"></a>

### as_uuid

```text
as_uuid: bool = True
```

Convert to uuid.UUID objects.

<a id="columnoptions-native_uuid"></a>

### native_uuid

```text
native_uuid: bool = True
```

Native UUID representation where available.

<a id="columnoptions-item_type"></a>

### item_type

```text
item_type: ColumnDefinition | None = None
```

ARRAY element type; retained but has no SQL builder.

<a id="columnoptions-dimensions"></a>

### dimensions

```text
dimensions: int | None = None
```

ARRAY dimensions; retained but not materializable.

<a id="columnoptions-as_tuple"></a>

### as_tuple

```text
as_tuple: bool = False
```

ARRAY results as tuples; retained without SQL support.

<a id="columnoptions-zero_indexes"></a>

### zero_indexes

```text
zero_indexes: bool = False
```

ARRAY index conversion; retained without SQL support.

<a id="columnoptions-none_as_null"></a>

### none_as_null

```text
none_as_null: bool = False
```

JSON None as SQL NULL instead of JSON null.

<a id="columnoptions-native"></a>

### native

```text
native: bool = True
```

Native INTERVAL where available.

<a id="columnoptions-second_precision"></a>

### second_precision

```text
second_precision: int | None = None
```

INTERVAL second precision.

<a id="columnoptions-day_precision"></a>

### day_precision

```text
day_precision: int | None = None
```

INTERVAL day precision.

<a id="columnoptions-protocol"></a>

### protocol

```text
protocol: int = 5
```

Pickle protocol; the literal default is 5.

<a id="columnoptions-pickler"></a>

### pickler

```text
pickler: object | None = None
```

Custom pickler retained; SQLCompiler does not forward it.

<a id="columnoptions-comparator"></a>

### comparator

```text
comparator: Callable[[object, object], bool] | None = None
```

Comparator retained; SQLCompiler does not use it. No concrete type constructor exposes it.

<a id="columnoptions-impl"></a>

### impl

```text
impl: object | None = None
```

Custom binary implementation retained; SQLCompiler does not forward it.

```python
from orionis.orm.schema.column import ColumnDefinition, ColumnOptions
from orionis.orm import ColumnType


column = ColumnDefinition(
    ColumnType.STRING,
    ColumnOptions(length=120),
).nullable()
column.name = "title"
```

<a id="column-definition-state"></a>

### Additional public `ColumnDefinition` state

In addition to the options above, available properties are name (initially empty string), column_type (required `ColumnType`), is_primary/is_nullable/is_unique/has_index/is_auto_increment (False), comment_text (None), and foreign_ref (None or `ForeignReference`).

`default_value` holds the value or callable set by `default()` and initially contains a private sentinel. `default_sql` holds the SQL expression set by `defaultRaw()` and initially contains `None`. Use `hasDefault()` to check for either form. [Column modifiers](/en/database/schema-modifiers#columndefinition-defaultraw)

Configure these properties through fluent methods. These metadata expose neither business data validation nor direct backend access.

```python
from orionis.orm import Integer, DateTime

stock = Integer().default(0)
created = DateTime().defaultRaw("CURRENT_TIMESTAMP")
print(stock.hasDefault(), created.hasDefault())  # True True
```

## `ColumnType`

A StrEnum with 39 identifiers. Values are logical metadata, not a promise of available native storage. ARRAY, MATCH_TYPE, NUMERIC_COMMON, and SCHEMA_TYPE translation is not registered; creating tables with them raises `QueryException`.

| Member | Value |
|---|---|
| `BIG_INTEGER` | `big_integer` |
| `BOOLEAN` | `boolean` |
| `DATE` | `date` |
| `DATETIME` | `datetime` |
| `DOUBLE` | `double` |
| `ENUM` | `enum` |
| `FLOAT` | `float` |
| `INTEGER` | `integer` |
| `INTERVAL` | `interval` |
| `LARGE_BINARY` | `large_binary` |
| `MATCH_TYPE` | `match_type` |
| `NUMERIC` | `numeric` |
| `NUMERIC_COMMON` | `numeric_common` |
| `PICKLE_TYPE` | `pickle_type` |
| `SCHEMA_TYPE` | `schema_type` |
| `SMALL_INTEGER` | `small_integer` |
| `STRING` | `string` |
| `TEXT` | `text` |
| `TIME` | `time` |
| `UNICODE` | `unicode` |
| `UNICODE_TEXT` | `unicode_text` |
| `UUID` | `uuid` |
| `ARRAY` | `array` |
| `BIGINT` | `bigint` |
| `BINARY` | `binary` |
| `BLOB` | `blob` |
| `CHAR` | `char` |
| `CLOB` | `clob` |
| `DECIMAL` | `decimal` |
| `DOUBLE_PRECISION` | `double_precision` |
| `INT` | `int` |
| `JSON` | `json` |
| `NCHAR` | `nchar` |
| `NVARCHAR` | `nvarchar` |
| `REAL` | `real` |
| `SMALLINT` | `smallint` |
| `TIMESTAMP` | `timestamp` |
| `VARBINARY` | `varbinary` |
| `VARCHAR` | `varchar` |

<a id="definitionbucket-init"></a>

## Internal objects visible from modules

`DefinitionBucket`() is an implementation accumulator, not an alternative table creation API. Its public containers columns={}, primary_columns=[], unique_constraints=[], foreign_keys=[], indexes=[], and kwargs={} group definitions while `Schema` processes a blueprint. `Schema._createTable` has a reserved prefix and is not public facade API. Use the five documented [`Schema`](/en/database/schema) operations to create tables.

## Storage types, defaults and safety

A column type describes SQL storage; it is not an input schema. Use [validation](/en/validation) for untrusted data. A fluent modifier mutates its `ColumnDefinition` and returns the same object. `.default(value)` is an insert default, not a Python model initializer: a callable runs on typed client inserts, while a non-`None` static value also produces a server default. `.defaultRaw(sql)` declares a trusted server expression; the last default declaration wins. Explicit `None` and omission are distinct. After `save()`, query again for server defaults other than the generated identity.

`PickleType` loads Python objects and requires trusted stored data. `Strict` names select concrete SQL type families, not stricter request validation. Composite schema keys do not add a composite-identity model API: use builders filtering **all** identity columns for a pivot table. Native type availability, foreign-key enforcement and DDL support depend on the [backend](/en/database/dialects-and-production). The SQLite exercise above does not validate Oracle, SQL Server or other engines.

## Verify shared metadata with SQLite

**Optional CLI verification.** The module checks the described operations using its own reference data. Running it is unnecessary to use the existing model or schema. Keep its helper and ownership rules only when choosing this exact check.

Save this complete consumer as `app/console/commands/orm_schema_demo_command.py` and run the command below. It selects an isolated named connection explicitly. The loaded model retains that connection for `save()`, despite `Project.connection` remaining `None`.

```python
"""Check a shared table definition on an owned SQLite connection."""

from pathlib import Path
from tempfile import TemporaryDirectory

from app.models.project import Project, ProjectsV1Schema
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB, Schema


class OrmSchemaDemoCommand(BaseCommand):
    """Create a versioned definition and persist a hydrated model."""

    signature: str = "orm:schema-demo"
    description: str = "Check shared ORM and database metadata."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Verify the shared definition and close the owned connection.

        Parameters
        ----------
        manager : IConnectionManager
            Registry used to own the demonstration connection.

        Returns
        -------
        int
            Zero when every check passes; one otherwise.
        """
        checks: dict[str, bool] = {}
        with TemporaryDirectory(prefix="orionis-orm-schema-") as directory:
            if manager.hasConnection("orm_schema_demo"):
                message = "The demonstration connection name is already registered"
                raise RuntimeError(
                    message,
                )
            manager.addConnection(
                "orm_schema_demo",
                {"driver": "sqlite", "database": str(Path(directory) / "demo.sqlite")},
            )
            schema = await Schema.connection("orm_schema_demo")
            definition = ProjectsV1Schema.table_definition
            try:
                checks["shared table creation"] = await schema.createFromDefinition(
                    definition,
                )
                result = (
                    await DB.connection("orm_schema_demo")
                    .table(definition)
                    .insert(
                        {"name": "Orionis", "slug": "orionis"},
                    )
                )
                project = (
                    await Project.query()
                    .adoptConnection("orm_schema_demo")
                    .findOrFail(result.last_insert_id)
                )
                checks["model hydration"] = (
                    project.name == "Orionis" and project.isClean()
                )
                project.name = "Orionis Framework"
                checks["hydrated connection retained"] = await project.save()
                checks["same physical row"] = (
                    await DB.connection("orm_schema_demo")
                    .table(definition)
                    .where("id", project.id)
                    .value("name")
                    == "Orionis Framework"
                )
                checks["definition inspection"] = definition.columnNames() == (
                    "id",
                    "name",
                    "slug",
                ) and definition.hasColumn("slug")
                checks["table removal"] = await schema.drop(definition.name)
            finally:
                await manager.disconnect("orm_schema_demo")
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis orm:schema-demo
```

The six checks print `OK` and the command exits with `0`. A real application keeps `await Schema.createFromDefinition(ProjectsV1Schema.table_definition)` in a versioned migration and queries the configured application connection. Reusing the definition keeps model and migration declarations aligned; it does not compare an existing physical table or apply schema alterations.

<a id="tabledefinition-init"></a>
