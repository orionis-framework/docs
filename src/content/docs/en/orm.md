---
title: "Introduction to the ORM"
description: "Query an existing application model from services and controllers, and understand persistence, relationships and model lifetimes."
editUrl: true
lastUpdated: false
---

The Orionis ORM implements **Active Record**: a class represents a table and each instance represents a row. It adds attribute policies, type conversions, change tracking, relationships and events on top of [Database](/en/database). Common operations do not require handwritten SQL, but tables, constraints and transactions remain database responsibilities.

The main case uses a model already defined by the application from its current service and controller. Retain its connection and schema. Subsequent pages explain each API; reference models, data and commands are optional checks, not a new application or installation walkthrough.

## Vocabulary before the first model

| Term | Meaning |
| --- | --- |
| Model | Class declaring an entity's table, key, columns and policies. |
| Instance | Object holding row values and their original state. |
| Migration | Versioned change that creates or modifies the physical table. |
| Hydration | Construction of a persisted instance from a retrieved row. |
| Cast | Conversion between a Python value and its stored representation. |
| Builder | Query composed before it executes. |
| Dirty state | Differences since the last save or hydration. |
| Mass assignment | Construction or filling from a dictionary subject to `fillable`/`guarded`. |

<a id="orm-demo"></a>

<a id="prepare-a-sqlite-application"></a>

## Query the existing model from a service

Use the models, tables and connection your application already has. This case assumes an `app.models.article.Article` model with `id`, `title` and `published`; replace that import and those names with the equivalent model in your domain. Do not generate another model or recreate its table to add a query. If no suitable entity exists and you want to check the ORM with disposable data, the SQLite walkthrough at the end is optional.

Save `app/services/article_catalog.py`:

```python
"""Read explicitly published fields from the application's article model."""

from app.models.article import Article


PUBLISHED_STATUS = True


class ArticleCatalog:
    """Read a bounded catalog using the current model and connection."""

    async def published(self) -> list[dict[str, object]]:
        """Read at most twenty published articles without serializing private fields.

        Returns
        -------
        list of dict
            Explicit public article identifiers and titles.
        """
        articles = await (
            Article.query()
            .where("published", PUBLISHED_STATUS)
            .orderBy("id")
            .limit(20)
            .get()
        )
        return [{"id": article.id, "title": article.title} for article in articles]
```

In `app/http/controllers/article_catalog_controller.py`, or the controller already serving that resource:

```python
"""Expose a bounded catalog through the current application's HTTP runtime."""

from app.services.article_catalog import ArticleCatalog
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class ArticleCatalogController(BaseController):
    """Delegate catalog reads to the application's query service."""

    async def index(self, catalog: ArticleCatalog) -> JSONResponse:
        """Return the catalog's explicitly selected public fields.

        Parameters
        ----------
        catalog : ArticleCatalog
            Application service resolved by the current container.

        Returns
        -------
        JSONResponse
            Bounded catalog data without model-wide serialization.
        """
        return JSONResponse({"articles": await catalog.published()})
```

Integrate the action into the existing route group that already enforces your catalog’s authentication and authorization. This declaration shows the final path; retain the middleware and organization or tenant filters appropriate to your data. Do not make it public just to run the example. If the group already adds `/api`, avoid duplicating that prefix:

```python
"""Append the catalog endpoint to the application's existing route file."""

from app.http.controllers.article_catalog_controller import ArticleCatalogController
from orionis.support.facades import Route


Route.get("/api/catalog/articles", [ArticleCatalogController, "index"])
```

The current container constructs the service and resolves its dependencies from annotations imported at runtime. The service bounds the response and selects public fields; that selection does not replace authorization. Try the route using your application’s existing server, origin and credentials. An empty collection is valid and does not require seeding rows. The following sections explain the layers before presenting an isolated check.

## Architecture and lifecycle

```mermaid
flowchart TD
    C["Controller / service / command"] --> M["Model: attributes and lifecycle"]
    M --> Q["ModelQueryBuilder: query plan"]
    Q --> R["ConnectionResolver"]
    R --> D["Database connection manager"]
    D --> S["SQL compiler and driver"]
    S --> B[(Database)]
    B --> H["Rows → casts → model hydration"]
    H --> C
```

At class declaration, `ModelMeta` collects columns, table, primary key, casts, accessors, scopes and listeners. Constructing `DemoArticle({...})` only creates an in-memory instance. Saving inserts or updates; querying hydrates another persisted instance; `delete()` removes the row or performs [soft deletion](/en/orm/soft-deletes) when configured correctly.

Declarations and query composition methods are synchronous; terminals accessing data require `await`. Work inside a booted application—a controller, service, command, task or native test. The Database provider installs the connection resolver; a query without that setup raises `OrmConfigurationException`. Do not install a second global manager to run application code.

## Choosing an API

| Need | API |
| --- | --- |
| Row with attribute policies, state and events | `Model` instance and `save()`/`update()`/`delete()` |
| Entity queries and relationships | `DemoArticle.query()`; some methods also delegate from the class |
| Rows and writes without an entity lifecycle | `DB.table(...)` |
| Connections, SQL and transactions | [Database](/en/database) and `DB` |

`DB.table()` returns rows without a model's casts, accessors, scopes or events. Bulk writes through a model builder also bypass each instance's lifecycle, even though reads hydrate models. Do not rely on events as the sole guarantee for a rule that must cover bulk writes or external SQL: use suitable constraints and explicit authorization.

Builders are mutable: use `clone()` before branching a query. A scope does not replace access permissions; a relationship does not create a foreign key; enabling soft deletes requires declaring the column in both the model **and** the database. The following chapters provide focused examples.

To compare with a model query, read two rows directly from an existing products table. The collection contains raw rows.

```python
from orionis.support.facades import DB

async def latest_rows():
    records = await DB.table("products").latest("id").limit(2).get()
    return records.all()
```

## Learning path

- [Models and attributes](/en/orm/models-and-attributes): generator, columns, casts and serialization.
- [Persistence and state](/en/orm/model-api): complete class and instance API.
- [Querying](/en/orm/querying): filters, aggregates, builders and bulk operations.
- [Relationships](/en/orm/relationships), [operations](/en/orm/relationship-operations) and [eager loading](/en/orm/eager-loading).
- [Scopes](/en/orm/scopes), [events](/en/orm/events) and [soft deletes](/en/orm/soft-deletes).
- [Collections and pagination](/en/orm/collections-and-pagination).
- [Factories](/en/orm/factories), [testing](/en/orm/testing) and [type reference](/en/orm/schema-and-type-reference).

The ORM does not automatically open a transaction to group separate actions. Read [transactions](/en/database/transactions) to choose a connection, owner and error behavior. Local demonstrations use SQLite; check [production driver constraints](/en/database/dialects-and-production) before transferring DDL, locking, types or transactions to another engine.

## Optional verification with isolated SQLite

This entire walkthrough is optional. Use it only when you want an independent synthetic table to verify the exact API without business data. Review reserved aliases and paths first; retain the current default connection, models, migrations and server. The files, direct migration and commands in this block are verification fixtures, not prerequisites for the service above or deployment steps.

### Prepare the example connection in your application

Work from the root of your **existing Orionis application**, using its current environment and configuration. Inspect the installed version without changing dependencies:

```shell
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

Preserve your `.env`, `bootstrap/app.py`, models, connections and routes. This journey adds `docs_orm`, a dedicated SQLite connection; it changes neither `DB_CONNECTION` nor the default database. Choose unused names and files belonging only to these exercises. If those names or files already hold other data, choose different ones and update the references before continuing.

Save the following provider as `app/providers/documentation_database_provider.py`. If you already added it from another block, reuse it and register it only once:

```python
"""Add dedicated documentation connections without replacing application targets."""

from orionis.container.providers import ServiceProvider
from orionis.database.contracts import IConnectionManager
from orionis.foundation.config.database import SQLite


class DocumentationDatabaseProvider(ServiceProvider):
    """Register reserved SQLite names for the documentation's own tables."""

    async def boot(self) -> None:
        """Add dedicated file targets while retaining the application's default.

        Returns
        -------
        None
            Register lazy connections without applying application migrations.

        Raises
        ------
        RuntimeError
            If either reserved connection name already belongs to the application.
        """
        manager = await self.app.make(IConnectionManager)
        names = ("docs_database", "docs_orm")
        if any(manager.hasConnection(name) for name in names):
            raise RuntimeError("Choose unused names for the documentation connections")
        directory = self.app.path("storage") / "framework" / "documentation-data"
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            manager.addConnection(name, SQLite(
                database=str(directory / f"{name}.sqlite"),
                prefix="", foreign_key_constraints=True,
            ).toDict())
```

Import `DocumentationDatabaseProvider` from that module in `bootstrap/app.py` and add it to the existing `app.withProviders(...)` call, retaining current providers and routes. If application paths are customized, use the corresponding directories for the journey's files. Commands use your application's discovery and run with `uv run orionis ...`.

The provider creates only an owned resource directory under `app.path("storage")` and declares lazy connections with an empty table prefix and foreign keys enabled. The `docs_orm.sqlite` database persists so CLI and HTTP can see the same data; this flow does not use `:memory:`. Startup applies no business migrations and replaces no existing settings. The next example creates only its table through an explicit connection.

```python
from app.providers.documentation_database_provider import DocumentationDatabaseProvider

app.withProviders(DocumentationDatabaseProvider)
```

### Create the table with a migration

Save this complete module as `app/console/commands/orm_prepare_demo_command.py`. Preserve existing migrations. The `Migration` class declares `up()` and `down()`; the command executes **only its `up()`**, explicitly selecting `docs_orm`, without discovering or applying other migrations:

```python
"""Create the table used by the introductory ORM example."""

from orionis.console.base import BaseCommand
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateOrmDemoArticles(Migration):
    """Create and remove only the demonstration article table."""

    async def up(self) -> None:
        """Create articles with a generated key and a unique title.

        Returns
        -------
        None
            Create the table on the migration's selected connection.
        """
        schema = await Schema.connection("docs_orm")
        async with schema.create("orm_demo_articles") as table:
            table.integer("id").primary().autoIncrement()
            table.string("title", 120).unique()
            table.boolean("published").default(value=False)

    async def down(self) -> None:
        """Remove the demonstration articles and their table.

        Returns
        -------
        None
            Drop the table when reversing this migration.
        """
        schema = await Schema.connection("docs_orm")
        await schema.drop("orm_demo_articles")


class OrmPrepareDemoCommand(BaseCommand):
    """Apply only this exercise's schema to its dedicated connection."""

    signature: str = "orm:prepare-demo"
    description: str = "Create only the documentation example table."
    timestamps: bool = False

    async def handle(self) -> int:
        """Create the owned table without discovering application migrations.

        Returns
        -------
        int
            Zero after the explicit schema declaration completes.
        """
        await CreateOrmDemoArticles().up()
        self.writeLine("documentation_schema_ready=True")
        return 0
```

```shell
uv run orionis orm:prepare-demo
```

It must print `documentation_schema_ready=True`. This direct call creates the learning table **without Migrator history**. Conditional creation preserves an existing table and does not verify matching structure: reserve this table and connection for the exercise. `down()` removes only that table and its rows; do not execute it on someone else's table.

For versioned application changes, use [the migration workflow](/en/database/migrations): `make:database-migration` generates a timestamped file and `migrate --database NAME` applies **all discovered pending migrations** on the selected connection and records history. Running that set is not a prerequisite for this exercise; first review which application migrations would be discovered and any explicit connections they use.

### Declare the model

Create `app/models/demo_article.py`:

```python
"""Map the article table used by the introductory ORM example."""

from typing import ClassVar

from orionis.orm import Boolean, Integer, Model, String


class DemoArticle(Model):
    """Represent one article with an explicit table and assignment policy."""

    table: ClassVar[str] = "orm_demo_articles"
    connection: ClassVar[str] = "docs_orm"
    timestamps: ClassVar[bool] = False
    fillable: ClassVar[list[str]] = ["title", "published"]

    id = Integer().primary().autoIncrement()
    title = String(120)
    published = Boolean().default(value=False)
```


Model columns describe how attributes are handled; **they do not create or modify the table**. The migration keeps the same types and adds a unique constraint to the title. `table` avoids relying on class-name pluralization. `timestamps=False` disables automatic timestamps because this table declares no creation or update columns.

`fillable` allows `title` and `published` during mass assignment, excluding the generated identity from input dictionaries. It does not validate permissions or replace [input validation](/en/validation). Direct attribute assignment does not pass through this list, and neither does a bulk builder write.

A column default does not mean a new constructor already contains `published=False`. The command supplies the value explicitly. `save()` adopts the generated identity but does not reload every SQL-calculated default: query again when you need them.

### Save, update and query

Create `app/console/commands/orm_demo_command.py`:

```python
"""Create, update and query one synthetic article through the ORM."""

import json

from app.models.demo_article import DemoArticle
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB

ACTIVE_FILTER = True


class OrmDemoCommand(BaseCommand):
    """Run the introductory article lifecycle in an owned transaction."""

    signature: str = "orm:demo"
    description: str = "Persist and query the demonstration article."
    timestamps: bool = False

    async def handle(self, connections: IConnectionManager) -> int:
        """Reset, publish and reload the synthetic article.

        Parameters
        ----------
        connections : IConnectionManager
            Application registry used to close only this exercise's named connection.

        Returns
        -------
        int
            Zero after the transaction commits and the results are printed.
        """
        try:
            async with DB.transaction("docs_orm"):
                article = await (
                    DemoArticle.query().where("title", "First ORM article").first()
                )
                if article is None:
                    article = DemoArticle(
                        {
                            "title": "First ORM article",
                            "published": False,
                        },
                    )
                else:
                    article.published = False
                if not await article.save():
                    message = "The article could not be saved."
                    raise RuntimeError(message)

                article.published = True
                dirty_before_save = article.isDirty("published")
                if not await article.save():
                    message = "The article could not be published."
                    raise RuntimeError(message)
                clean_after_save = article.isClean()

                stored = await DemoArticle.find(article.id)
                if stored is None:
                    message = "The stored article is missing."
                    raise RuntimeError(message)
                articles = await (
                    DemoArticle.query()
                    .where("published", ACTIVE_FILTER)
                    .orderBy("id")
                    .limit(20)
                    .get()
                )
            self.writeLine(f"dirty_before_save={dirty_before_save}")
            self.writeLine(f"clean_after_save={clean_after_save}")
            self.writeLine("stored=" + json.dumps(stored.toDict(), sort_keys=True))
            self.writeLine(
                "articles="
                + json.dumps(
                    [item.toDict() for item in articles],
                    sort_keys=True,
                ),
            )
            return 0
        finally:
            await connections.disconnect("docs_orm")
```


Your application's CLI discovers commands in that directory; do not add another entry point. Run:

```shell
uv run orionis orm:demo
uv run orionis orm:demo
```

On the reserved demonstration database, both executions include these results:

```text
dirty_before_save=True
clean_after_save=True
stored={"id": 1, "published": true, "title": "First ORM article"}
articles=[{"id": 1, "published": true, "title": "First ORM article"}]
```

The identifier can differ if rows already existed. The command reuses its unique title, resets its state and publishes it; it does not delete other rows. This is a sequential exercise, **not an atomic upsert**: simultaneous first executions can compete for the title and one receives a uniqueness exception. The table constraint prevents the duplicate.

`save()` returns a boolean: `False` can indicate an event veto or an update that did not find its row. The example checks it and triggers rollback on failure. `Model.create(...)` also saves, but can return an unsaved instance when a listener vetoes the write; receiving an object alone does not establish success.

`find(id)` returns a model or `None`; `get()` returns a `Collection` of models. The second `save()` writes dirty attributes and synchronizes original state. The transaction covers all command operations on the same connection and task; rollback does not automatically restore Python objects. Retrieve another instance before reusing them.

The `finally` block disconnects only `docs_orm`, including on failure. Do not copy that cleanup into every HTTP request: the server owns its connection lifecycle.

Compare the two APIs on the temporary article table after running the example.

```python
from orionis.support.facades import DB

articles = DemoArticle.query().where("published", True)
article = await articles.clone().orderBy("id").first()
if article is not None:
    print(article.only("id", "title"))
    print(article.exclude("published"))
rows = await DB.connection("docs_orm").table("orm_demo_articles").get()
print(len(rows))
draft = await DemoArticle.create({"title": "Temporary title", "published": False})
await draft.update({"title": "Revised draft"})
print(await draft.delete())
```

### Query from HTTP

Create `app/http/controllers/demo_article_controller.py`:

```python
"""Read demonstration articles through a routed HTTP action."""

from app.models.demo_article import DemoArticle
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class DemoArticleController(BaseController):
    """Publish a bounded preview of the synthetic article table."""

    async def index(self) -> JSONResponse:
        """Read at most twenty published articles from the shared database.

        Returns
        -------
        JSONResponse
            Explicitly serialized article attributes.
        """
        articles = await (
            DemoArticle.query()
            .where("published", True)
            .orderBy("id")
            .limit(20)
            .get()
        )
        return JSONResponse({"articles": [article.toDict() for article in articles]})
```


Add these imports and this route to `routes/api.py`, preserving existing routes:

```python
"""Register the read-only demonstration article endpoint."""

from app.http.controllers.demo_article_controller import DemoArticleController
from orionis.support.facades import Route


Route.get("/api/demo/articles", [DemoArticleController, "index"])
```

The API category does not add `/api`; the path declares it explicitly. To check this optional fixture, use the current server and origin. Only when that server is stopped, the following invocation illustrates local startup; retain its normal command, TLS and port.

```shell
uv run orionis serve --host 127.0.0.1 --port 8000
```

From another terminal, visit `http://127.0.0.1:8000/api/demo/articles` or run:

```shell
curl http://127.0.0.1:8000/api/demo/articles
```

```json
{"articles":[{"id":1,"title":"First ORM article","published":true}]}
```

Before inserting rows, the response is `{"articles":[]}`; without applying the migration, querying the table fails. This endpoint exposes only synthetic exercise data. A real API needs authorization, public-field selection, write validation and a [pagination](/en/orm/collections-and-pagination) strategy. `toDict()` applies `hidden`, accessors and `appends`; the `only()`/`exclude()` helpers do not apply that policy and need care with sensitive fields.
