---
title: "Defining models and attributes"
description: "Defining models and attributes in Orionis Framework."
editUrl: true
lastUpdated: false
---

A model is a Python object mapped to one SQL table. Its declaration describes columns and behavior; a migration creates the actual table. Instantiating it changes memory, and `await model.save()` writes to the database. Apply these definitions to the [model already used by your application](/en/orm#query-the-existing-model-from-a-service). No installation, fixture or first migration is required when its model and table already exist; the command at the end is an optional assignment check.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Inline columns and conventional tables

```python
from typing import ClassVar
from orionis.orm import Boolean, DateTime, Integer, Model, String


class Article(Model):
    """Map an article with explicit input and output policies."""

    id = Integer().primary().autoIncrement()
    title = String(180)
    status = String(30).default("draft")
    internal_token = String(80).nullable()
    published = Boolean().default(False)
    created_at = DateTime()
    updated_at = DateTime()
    fillable: ClassVar[list[str]] = ["title", "status", "published"]
    hidden: ClassVar[list[str]] = ["internal_token"]
    casts: ClassVar[dict[str, str]] = {"published": "bool"}
    appends: ClassVar[list[str]] = ["label"]

    def setTitleAttribute(self, value: str) -> str:
        """Trim the supplied title.

        Parameters
        ----------
        value : str
            Incoming title.

        Returns
        -------
        str
            Title without surrounding whitespace.
        """
        return value.strip()

    def getLabelAttribute(self, value: object = None) -> str:
        """Return a computed title label.

        Parameters
        ----------
        value : object, optional
            Stored value, unused for this computed attribute.

        Returns
        -------
        str
            Uppercase title.
        """
        return (self.title or "").upper()
```

This is a separate mapping from `DemoArticle` in the overview: save it as `app/models/article.py` for the reference snippets. It requires an `articles` table with **all** these columns before SQL execution; the native assignment command above does not. Use a migration or [a shared definition](/en/orm/schema-and-type-reference).

`Article` resolves to `articles`. `Article.table` remains the declared setting (`None`); the resolved name is `Article.__meta__.table_name`. Column declarations are removed from the class and served through instance attributes. An unloaded declared column returns `None`; an unknown name raises `AttributeError`.

Column defaults are SQL defaults: `Article({"title": "Guide"})` does not automatically populate `status` or `published`. Database-generated values other than the identity are not reloaded after INSERT; query again to retrieve them. Python annotations alone do not declare columns either.

Run after migrating the article table.

```python
from orionis.support.facades import DB

article = Article({"title": "Guide", "status": "draft", "published": False})
if await article.save():
    query = Article.query().select("id", "title")
    stored = await query.findOrFail(article.id)
    row = await DB.table("articles").where("id", stored.id).first()
    print(stored.title, row["title"] if row else None)
```

## Shared definitions and explicit tables

```python
from typing import ClassVar
from orionis.orm import Integer, Model, String
from orionis.orm.schema import TableDefinition


articles_v1 = TableDefinition(
    name="content_articles",
    columns={
        "id": Integer().primary().autoIncrement(),
        "title": String(180),
    },
)


class SharedArticle(Model):
    """Map the versioned article table without duplicating columns."""

    table_definition: ClassVar[TableDefinition] = articles_v1
    timestamps = False
    fillable: ClassVar[list[str]] = ["title"]
```

Reuse the definition in migrations. Alternatively keep inline columns and set `table = "content_articles"`. Do not combine the approaches. Invalid definitions, own columns alongside a shared definition, or conflicting table/PK settings raise `OrmConfigurationException`. Configuring a table does not execute DDL.

<a id="schema-table"></a>

## Model for a table inside a schema

To query `sales.products` through a model, declare `name="products"` and `schema="sales"` in a `TableDefinition`. Assign that definition to the model's `table_definition`. This example assumes the table already exists with the listed columns on the default connection:

```python
from typing import ClassVar
from orionis.orm import Boolean, Integer, Model, String
from orionis.orm.schema import TableDefinition


class SalesProduct(Model):
    """Map products belonging to the sales schema."""

    table_definition: ClassVar[TableDefinition] = TableDefinition(
        name="products",
        schema="sales",
        columns={
            "id": Integer().primary().autoIncrement(),
            "name": String(180),
            "active": Boolean(),
        },
        primary_key="id",
    )
    timestamps = False
    fillable: ClassVar[list[str]] = ["name", "active"]


async def active_sales_products() -> list[dict[str, object]]:
    """Retrieve active products from the existing sales schema.

    Returns
    -------
    list of dict
        Visible product attributes.
    """
    products = await SalesProduct.where("active", True).orderBy("id").get()
    return [product.toDict() for product in products]
```

`SalesProduct.where(...)` creates a fresh builder, just like `SalesProduct.query().where(...)`, and `get()` returns models. Add `connection = "reporting"` to the class body if the table belongs to that registered connection. `timestamps = False` matches this example table, which declares neither `created_at` nor `updated_at`.

In model configuration, `table = "sales.products"` does not separate the schema from the name: use `TableDefinition(schema="sales", name="products", ...)`. The `"schema.table"` shorthand is interpreted by `DB.table()` and joins accepting table names. Do not combine a shared definition with inline columns. Defining the model does not create the schema or table.

## Configuration options

Options are read when the class is created. Set them in the class body; changing a configuration list later does not automatically rebuild metadata.

<a id="model-option-table"></a>

### `table`

`table: ClassVar[str | None] = None`. Explicit name; otherwise snake case of the class and a simple English pluralization. `Category` → `categories`; specify irregular plurals yourself.

<a id="model-option-table-definition"></a>

### `table_definition`

`table_definition: ClassVar[TableDefinition | None] = None`. Shared versioned definition; an alternative to inline columns. It cannot be combined with own inline columns or conflicting `table`/`primary_key` settings.

<a id="model-option-connection"></a>

### `connection`

`connection: ClassVar[str | None] = None`. Name registered in Database; `None` uses the default and respects an active migration connection context.

<a id="model-option-fillable"></a>

### `fillable`

`fillable: ClassVar[list[str]] = []`. Allowlist for construction, `fill`, `update` and `create`. A nonempty list takes precedence over `guarded`.

<a id="model-option-guarded"></a>

### `guarded`

`guarded: ClassVar[list[str]] = []`. Blocklist when `fillable` is empty; `"*"` blocks all mass assignment. Both empty allow declared columns.

<a id="model-option-hidden"></a>

### `hidden`

`hidden: ClassVar[list[str]] = []`. Omits keys from `toDict`, `serialize` and `toJson`; neither encrypts them nor changes SELECT. `only` and `exclude` bypass this policy.

<a id="model-option-casts"></a>

### `casts`

`casts: ClassVar[dict[str, str]] = {}`. Conversions on assignment and hydration; merged from ancestors. Unsupported casts raise `OrmException` at class declaration.

<a id="model-option-primary-key"></a>

### `primary_key`

`primary_key: ClassVar[str | None] = None`. Single identity column: explicit setting, first `.primary()` column or `"id"`. Entity operations do not represent composite identities.

<a id="model-option-incrementing"></a>

### `incrementing`

`incrementing: ClassVar[bool] = True`. Adopts INSERT `last_insert_id`. Use `False` for client-generated or nonincrementing identities.

<a id="model-option-timestamps"></a>

### `timestamps`

`timestamps: ClassVar[bool] = True`. Maintains only creation/update columns actually declared. It does not add columns.

<a id="model-option-soft-deletes"></a>

### `soft_deletes`

`soft_deletes: ClassVar[bool] = False`. Enables soft deletion only when the `DELETED_AT` column exists. See its guide for queries and restoration.

<a id="model-option-uuids"></a>

### `uuids`

`uuids: ClassVar[bool] = False`. Generates `newUniqueId()` before INSERT when identity is absent. Also configure `incrementing=False` and a matching column type.

<a id="model-option-appends"></a>

### `appends`

`appends: ClassVar[list[str]] = []`. Accessors added to visible output unless hidden. They are not columns or `fill` fields.

<a id="model-option-created-at"></a>

### `CREATED_AT`

`CREATED_AT: ClassVar[str] = "created_at"`. Creation column name. Filled on insert only when not supplied.

<a id="model-option-updated-at"></a>

### `UPDATED_AT`

`UPDATED_AT: ClassVar[str] = "updated_at"`. Update column name. Refreshed on writes with changes unless explicitly supplied.

<a id="model-option-deleted-at"></a>

### `DELETED_AT`

`DELETED_AT: ClassVar[str] = "deleted_at"`. Soft deletion column name; it must support `None`.

<a id="datetime-storage"></a>

## How timestamp columns store an instant

The ORM uses `timezone` from `config/app.py` when reading and writing datetimes. This applies to automatic timestamps (`created_at`, `updated_at`, and `deleted_at`) and to business columns declared with `DateTime` or `StrictTimestamp`. The model converts offset-aware inputs to the configured zone and interprets offset-less values as local time in that zone.

For example, with `timezone` set to `America/Bogota`, the instant `2026-11-24T02:00:00+00:00` is `2026-11-23T21:00:00-05:00`. Both a `created_at` column and an `appointment_at` column declared with `DateTime()` store `2026-11-23 21:00:00`. Reading either through the model returns the datetime with offset `-05:00`.

An offset-less SQL column preserves only local wall time. In zones with a daylight saving transition, two instants can share that time. To distinguish them, use a type and backend that preserve the instant.

Model filters such as `where`, `whereIn`, and `whereBetween` use the same rule for model columns, including qualified names and aliases. `DB.table(name)` looks up physical temporal types on the executing connection. `DB.table(definition)` uses the supplied column types for bindings and results. On SQLite, text and untyped result columns keep their native representation. Handwritten SQL follows the database engine’s rules. [`DB.table()` parameters and example](/en/database/db-facade#table).

```python
identifier = Article.newUniqueId()
print(str(identifier))
```

<a id="native-casts-all-seven-supported-names"></a>

## Native casts

The model infers `datetime` for `DateTime` and `StrictTimestamp`, `date` for `Date`, and `time` for `Time`. A cast declared in `casts` takes precedence. A calendar date or time of day retains its civil value. When you assign a `datetime` to a `Date` or `Time` column, the ORM first converts it to the configured zone and then extracts the date or time.

Save this complete command as `app/console/commands/import_cast_demo_command.py`. Unlike the first assignment-only exercise, temporal casts need the booted application to resolve `app.timezone`. Run `uv run orionis orm:cast-demo`; it prints `Native casts: OK` and returns `0`.

```python
"""Check native casts within an initialized application."""

from datetime import date, datetime, time
from uuid import UUID
from typing import ClassVar

from orionis.console.base import BaseCommand
from orionis.orm import Integer, Model, String, Text

EXPECTED_UNITS = 3
EXPECTED_PRICE = 9.5


class ImportRow(Model):
    """Convert trusted imported values using the native cast registry."""

    id = Integer().primary().autoIncrement()
    quantity = Integer()
    price = String(30)
    active = String(10)
    occurred_at = String(60)
    day = String(30)
    opens_at = String(30)
    metadata = Text()
    external_id = String(36)
    timestamps = False
    casts: ClassVar[dict[str, str]] = {
        "quantity": "int",
        "price": "float",
        "active": "bool",
        "occurred_at": "datetime",
        "day": "date",
        "opens_at": "time",
        "metadata": "json",
        "external_id": "uuid",
    }


class ImportCastDemoCommand(BaseCommand):
    """Verify every native cast using synthetic imported values."""

    signature: str = "orm:cast-demo"
    description: str = "Check attribute casts in the booted application."
    timestamps: bool = False

    async def handle(self) -> int:
        """Check the converted attributes against their Python types.

        Returns
        -------
        int
            Zero after all cast assertions pass.
        """
        row = ImportRow(
            {
                "quantity": "3",
                "price": "9.5",
                "active": "yes",
                "occurred_at": "2026-01-15T10:00:00+00:00",
                "day": "2026-01-15",
                "opens_at": "09:30:00",
                "metadata": '{"source":"import"}',
                "external_id": "12345678-1234-5678-1234-567812345678",
            },
        )
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert row.quantity == EXPECTED_UNITS  # noqa: S101
        assert row.price == EXPECTED_PRICE  # noqa: S101
        assert row.active is True  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert isinstance(row.occurred_at, datetime)  # noqa: S101
        assert isinstance(row.day, date)  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert row.opens_at == time(9, 30)  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert row.metadata == {"source": "import"}  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert isinstance(row.external_id, UUID)  # noqa: S101
        self.writeLine("Native casts: OK")
        return 0
```

`int` and `float` call Python conversions. `bool` treats strings `1`, `true`, `yes`, `on` as true, ignoring whitespace and case; other strings are false. `datetime` accepts a datetime, ISO text, or a POSIX timestamp. `date` and `time` accept their corresponding Python type, its ISO representation, or a datetime. `json` decodes str/bytes/bytearray and preserves already decoded structures. `uuid` keeps UUID instances or converts text. `None` always stays `None`. Invalid input propagates conversion errors (`ValueError`, `TypeError` or JSON errors); this does not replace [validation](/en/validation).

On persistence, dict/list in non-JSON/Pickle columns are encoded as JSON text; UUID values in other columns become text. SQL serialization does not arbitrarily convert every type. Mass builder writes do not run mutators or the instance assignment lifecycle.

For text columns with a `date`, `time`, or `datetime` cast, the model stores the ISO representation. A `datetime` includes the application timezone offset, for example `2026-11-23T21:00:00-05:00`.

## Accessors, mutators and inheritance

`setTitleAttribute(value)` returns the stored value; its cast runs afterwards. `getLabelAttribute(value)` receives the stored value or `None` and returns the exposed value. Use synchronous methods. `appends=["label"]` includes that calculation in `toDict`; it does not make it a mass assignable column.

A base with `__abstract__ = True` defers columns and metadata to concrete descendants. Columns are inherited and replaced by same-named child declarations; casts are merged and behaviors follow the MRO. Other settings use normal class resolution. An explicit `table` is inherited: override it when a subclass needs another table. Discriminator-based polymorphic persistence and inheritance-based table creation are not implemented.

See the [attribute and serialization API](/en/orm/model-api) for `fill`, `getAttribute`, `only`, `exclude` and original state.

A model hydrated through a selected connection retains that exact connection for later instance writes. New instances use their model connection policy. Reusing one inline column declaration across attributes or models is safe: class creation copies the definition before assigning its column name. Explicit `TableDefinition` objects still contain mutable builders; keep compiled definitions stable.

A failed `fill()` is not atomic: keys assigned before a later invalid key remain changed. Validate the complete input before filling it. Class options are compiled when the class is defined; there is no per-request reconfiguration API. Never use `hidden` as authorization or accept a user-supplied column name without an allowlist.

Hydration is a database read: it casts loaded values, captures the original snapshot and fires `retrieved`; it does not call your constructor or assignment mutators. A partial `select()` leaves other declared columns unloaded (`None` when accessed), rather than fetching them lazily. Query again with the required columns before depending on a complete record. Accessors and mutators are synchronous transformations, not places for database I/O.

`StrictTimestamp` preserves byte values such as a SQL Server rowversion. It is not an automatic optimistic-lock field: instance writes still filter by the original primary key. The ORM does not add a version comparison or retry concurrent edits.

## Check assignment before connecting

**Optional CLI verification.** The module checks the described operations using its own reference data. Running it is unnecessary to use the existing model or schema. Keep its helper and ownership rules only when choosing this exact check.

Save this complete module as `app/console/commands/attribute_demo_command.py` and run `uv run orionis orm:attribute-demo` from the existing application root. The native CLI owns startup and execution; the checks construct an unsaved model without creating a table or issuing SQL.

```python
"""Check model input and output without opening a database connection."""

from typing import ClassVar

from orionis.console.base import BaseCommand

from orionis.orm import Boolean, Integer, MassAssignmentException, Model, String


class DraftArticle(Model):
    """Describe an article whose public fields are explicitly allowlisted."""

    id = Integer().primary().autoIncrement()
    title = String(120)
    published = Boolean().default(value=False)
    internal_token = String(80).nullable()
    timestamps = False
    fillable: ClassVar[list[str]] = ["title", "published"]
    guarded: ClassVar[list[str]] = ["*"]
    hidden: ClassVar[list[str]] = ["internal_token"]
    casts: ClassVar[dict[str, str]] = {"published": "bool"}
    appends: ClassVar[list[str]] = ["label"]

    def setTitleAttribute(self, value: str) -> str:
        """Trim the supplied title before storing it.

        Parameters
        ----------
        value : str
            Incoming title.

        Returns
        -------
        str
            Title without surrounding whitespace.
        """
        return value.strip()

    # Retain the parameter names required by the native hook or accessor contract.
    def getLabelAttribute(self, value: object = None) -> str:  # noqa: ARG002
        """Return a label derived from the current title.

        Parameters
        ----------
        value : object, optional
            Stored label, unused for this computed attribute.

        Returns
        -------
        str
            Uppercase title.
        """
        return (self.title or "").upper()


class AttributeDemoCommand(BaseCommand):
    """Verify assignment and serialization inside the current application."""

    signature: str = "orm:attribute-demo"
    description: str = "Check model assignment and public serialization."
    timestamps: bool = False

    async def handle(self) -> int:
        """Check model input and output without issuing SQL.

        Returns
        -------
        int
            Zero after every assignment and serialization check passes.
        """
        article = DraftArticle({"title": " Orionis "})
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.id is None  # noqa: S101
        assert article.published is None  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.title == "Orionis"  # noqa: S101
        assert article.isDirty("title")  # noqa: S101
        article.fill({"published": "yes"})
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.published is True  # noqa: S101
        try:
            article.fill({"internal_token": "synthetic-secret"})
        except MassAssignmentException:
            # Print only synthetic demonstration results through the CLI output stream.
            print("Mass assignment blocked: OK")  # noqa: T201
        else:
            message = "The hidden field must not be mass assignable."
            raise AssertionError(message)
        article.setAttribute("internal_token", "synthetic-secret")
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.toDict() == {  # noqa: S101
            "title": "Orionis",
            "published": True,
            "label": "ORIONIS",
        }
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.only("internal_token") == {"internal_token": "synthetic-secret"}  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.getOriginal() == {}  # noqa: S101
        # Print only synthetic demonstration results through the CLI output stream.
        print("Input, casts and visible output: OK")  # noqa: T201
        return 0
```

Expected output: `Mass assignment blocked: OK` and `Input, casts and visible output: OK`. `fillable` wins over `guarded=["*"]`, while `hidden` controls public serialization separately. The storage default is still absent in memory. Direct `setAttribute()` is a trusted internal write and bypasses the allowlist; `only()` exposes the hidden value, so it is unsuitable for building a public response.

## Generating and completing a model

**Optional generation.** Create a file only when the model for a new domain entity is missing. If `Article` already exists, retain its definition and use its current attributes; do not overwrite it to follow the reference.

```bash
uv run orionis make:model Article
```

The required `name` determines file and class; the generator uses `app_models` (normally `app/models`), snake case for the filename and PascalCase for the class. Subdirectories are supported and created when missing; existing files are rejected and no overwrite flag is exposed. The template generates exactly:

```python
from typing import ClassVar
from orionis.orm import Model
from orionis.orm.schema import TableDefinition

class Article(Model):
    """
    Represent a database record managed by the application.

    Define the table mapping and model metadata when the database schema is
    ready. Mass assignment, hidden fields, casts and appended values start
    empty so each model can declare only its own behavior.
    """

    fillable: ClassVar[list[str]] = []
    guarded: ClassVar[list[str]] = []
    hidden: ClassVar[list[str]] = []
    casts: ClassVar[dict[str, str]] = {}
    appends: ClassVar[list[str]] = []

    # Assign a TableDefinition when the model's schema is ready.
    table_definition: ClassVar[TableDefinition | None] = None
```

This starting point does not discover columns from an existing table. Declare inline columns or assign a `TableDefinition` before persistence or mass assignment.
