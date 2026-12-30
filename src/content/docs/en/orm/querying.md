---
title: "Querying models"
description: "Build queries, retrieve models and combine SQL language with scopes, relationships and persistence."
editUrl: true
lastUpdated: false
---

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## From query to model

`DemoRecord.query()` creates a new `ModelQueryBuilder[DemoRecord]`. Synchronous clauses assemble a plan; awaited terminals execute it. `get()` hydrates each row into a model, establishes its original state, dispatches `retrieved` and then loads requested eager relations. `DB.table(...)` instead returns dictionaries without model accessors, serialization, global scopes, lifecycle events or soft-delete visibility. A model declaration never creates a SQL table by itself.

The following CLI demonstrations are optional and independent of the introduction’s migration. If chosen, each invocation prepares four records in a temporary database under the reserved `orm_query_demo` alias and disconnects before deleting its file; it never replaces the default connection. Application code uses its existing model and connection.

To compare with a model query, read two rows directly from an existing products table. The collection contains raw rows.

```python
from orionis.support.facades import DB

async def latest_rows():
    records = await DB.table("products").latest("id").limit(2).get()
    return records.all()
```

## Querying directly from the model

This command can be copied in full after the helper. Its filters, branching, aggregation and final bulk update all use the temporary table.

Create `app/console/commands/orm_query_demo_command.py`. Orionis discovers the command and resolves `IConnectionManager` from the container; no HTTP route or `asyncio.run` is needed.

```python
"""Exercise model queries against isolated SQLite records."""

from app.services.orm_query_demo import DemoRecord, record_fixture
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB

ACTIVE_FILTER = True


class OrmQueryDemoCommand(BaseCommand):
    """Run the model query demonstration."""

    signature: str = "orm:query-demo"
    description: str = "Demonstrate isolated model queries"

    async def handle(self, manager: IConnectionManager) -> int:
        """Read models, branch queries and compare raw table results.

        Parameters
        ----------
        manager : IConnectionManager
            Native connection registry injected by the application.

        Returns
        -------
        int
            Return zero after completing the demonstration.
        """
        async with record_fixture(manager):
            base = DemoRecord.where("active", ACTIVE_FILTER)
            high = base.clone().where("score", ">", 2)
            self.writeLine(f"base={await base.count()}:high={await high.count()}")
            model = await DemoRecord.findOrFail(1)
            row = (
                await DB.connection("orm_query_demo")
                .table(
                    "orm_query_demo_records",
                )
                .where("id", 1)
                .first()
            )
            self.writeLine(f"model={type(model).__name__}:row={type(row).__name__}")
            self.writeLine(
                (
                    "cast="
                    f"{type(model.active).__name__}"
                    ":missing="
                    f"{await DemoRecord.find(999)}"
                ),
            )
            left = (
                await DemoRecord.where("tenant_id", 1)
                .orWhere(
                    "status",
                    "published",
                )
                .where("score", ">=", 4)
                .orderBy("id")
                .get()
            )
            grouped = (
                await DemoRecord.where("tenant_id", 1)
                .orWhere(
                    lambda group: group.where("status", "published").where(
                        "score",
                        ">=",
                        4,
                    ),
                )
                .orderBy("id")
                .get()
            )
            self.writeLine(f"left={[item.id for item in left]}")
            self.writeLine(f"grouped={[item.id for item in grouped]}")
            self.writeLine(
                f"wildcard={await DemoRecord.whereContains('title', '%').count()}",
            )
            literal = (
                await DemoRecord.whereRaw(
                    "title LIKE :pattern ESCAPE '!'",
                    {"pattern": "%!%%"},
                )
                .orderBy("id")
                .get()
            )
            self.writeLine(f"literal_percent={[item.id for item in literal]}")
            titles = await DemoRecord.orderBy("id").pluck("title")
            self.writeLine(f"titles={titles.all()}")
            self.writeLine(f"score_sum={await DemoRecord.sum('score')}")
            query = DemoRecord.where("id", 1)
            self.writeLine(
                f"preview={bool(query.toSql())}:predicates={len(query.toPlan().wheres)}",
            )
            adopted = DemoRecord.query().adoptPlan(query.toPlan())
            adopted.where("active", ACTIVE_FILTER)
            self.writeLine(f"shared_plan={len(query.toPlan().wheres)}")
            changed = await DemoRecord.where("id", 1).update({"score": 5})
            self.writeLine(f"bulk_changed={changed}")
        return 0
```

```shell
uv run orionis orm:query-demo
```

Expected output (excluding CLI status lines):

```text
base=2:high=1
model=DemoRecord:row=dict
cast=bool:missing=None
left=[2, 3]
grouped=[1, 2, 3]
wildcard=4
literal_percent=[4]
titles=['Python Guide', 'Orionis Guide', 'Python Notes', '100% Python']
score_sum=13
preview=True:predicates=1
shared_plan=2
bulk_changed=1
```


`DemoRecord.where(...)`, `orderBy(...)`, `find(...)` and the supported class shortcuts start a fresh builder. `await DemoRecord.find(999)` returns `None`; `findOrFail(999)` raises `ModelNotFoundException`. A nullable result needs a check before accessing attributes. A web action can return `JSONResponse(model.toDict())` or `JSONResponse([model.toDict() for model in rows])`; `Collection` is not itself a JSON response. Register the action through the [router](/en/http/routing).

## Class, builder and instance methods

| Form | Meaning |
| --- | --- |
| `DemoRecord.query()` | Create a fresh model builder. |
| `DemoRecord.where("active", True)` | Class shortcut to a supported method on a fresh builder. |
| `query.where(...)`, `query.select(...)` | Change the same builder synchronously. |
| `query.toSql()` / `DemoRecord.toSql()` | Preview SELECT without database I/O. |
| `await query.get()` / `await query.update(...)` | Execute an operation over matching rows. |
| `await record.save()` / `await record.update(...)` | Persist one instance with assignment rules, dirty tracking and events. |

Use `IModelQueryBuilder[DemoRecord]` from `orionis.orm.contracts` for reusable model-query functions, as the helper does. Raw builders implement `IRawQueryBuilder` from `orionis.orm.contracts.raw_builder`; their shared clauses implement `IQueryBuilderBase` from `orionis.orm.contracts.base_builder`. See [Model API](/en/orm/model-api). Not every builder method is a class shortcut: use `DemoRecord.query().adoptPlan(plan)`. There is no `DemoRecord.factory()` API.

Use the four records in the optional exercise. Each example starts from the original data.

```python
record = await DemoRecord.where("tenant_id", 1).orderBy("id").firstOrFail()
print(record.toDict()["title"])  # Python Guide
record.score = 3
print(await record.save())
print(await record.update({"score": 4}))
changed = await DemoRecord.query().where("id", record.id).update({"score": 5})
print(changed)  # 1
```

## Shared query language

| Topic | Reference |
| --- | --- |
| Selection, ordering, grouping, aggregates and bounds | [Query Builder](/en/database/query-builder) |
| WHERE, NULL, ranges, LIKE, regex, columns, raw SQL and EXISTS | [Filters](/en/database/query-filters) |
| JOIN, subqueries and UNION | [Joins and subqueries](/en/database/joins-and-subqueries) |
| INSERT, UPDATE, DELETE and read locks | [Writes](/en/database/query-writes) |
| Plans, cloning and connection selection | [Plans](/en/database/query-plans) |

Conditions combine **left to right**. The command's first chain means `(tenant_id = 1 OR status = 'published') AND score >= 4`, producing `[2, 3]`. The synchronous group callback changes it to `tenant_id = 1 OR (status = 'published' AND score >= 4)`, producing `[1, 2, 3]`. Group policy alternatives deliberately; do not infer SQL's usual operator precedence from fluent call order. Group callbacks mutate their builder; their return is ignored.

Values are bound separately. Validate/allowlist identifiers, operators and sort directions from requests; do not interpolate them into raw SQL. `whereContains`, `whereStartsWith` and `whereEndsWith` do **not** escape `%` or `_`: the command's percent search matches all four titles. The explicit SQLite `LIKE ... ESCAPE '!'` example binds an escaped pattern and matches only ID 4. Escape the chosen escape character too when constructing patterns from arbitrary input. Verify expression and collation semantics for the production backend; regex operators are dialect dependent.

Qualify joined column names. A partial model projection only hydrates selected attributes: include its primary key before saving it, and the relevant foreign/local keys before [eager loading](/en/orm/eager-loading). Casts/accessors apply to loaded attributes; omitted columns are not automatically fetched. Use table builders for report rows that should not be saved as model instances. Model subqueries prepare global scopes and deletion visibility on a clone and preserve explicit exclusions.

```python
query = DemoRecord.query().select("id", "title").where("tenant_id", 1)
matches = await query.whereStartsWith("title", "Python").orderBy("id").limit(5).get()
print([item.title for item in matches])  # ["Python Guide"]
guides = await DemoRecord.query().whereEndsWith("title", "Guide").count()
statuses = await DemoRecord.query().select("status").distinct().get()
print(guides, len(statuses))  # 2 2
```

<a id="query-to-sql"></a>

## Inspect model SQL

`toSql(*, literal_binds=False) -> str` synchronously compiles the current SELECT using the selected connection's dialect and prefix. Application bootstrap or `ConnectionResolver` configuration is required; the table need not exist. No engine is created and no connection is opened by this preview. The command demonstrates that inspection does not append the automatic deletion predicate to the original plan.

Scopes and soft-delete predicates are prepared on a clone. The preview does not include subsequent changes by `first()` or aggregates, write statements, eager queries or the count/read pair used by pagination. Default output keeps parameter placeholders. `literal_binds=True` embeds values for diagnostics, can expose secrets and may raise `QueryException` for unsupported literals; it does not replace bound execution. See [SQL inspection](/en/database/query-builder#api-tosql).

```python
preview = DemoRecord.query().where("active", True)
print(preview.toSql())
```

## Reuse a query

Every fluent clause changes its builder. In the command, `base.clone().where(...)` retains two active rows in `base` while narrowing `high` to one. Clone copies plan lists, not all nested objects recursively; treat existing clauses/nested plans as shared. `toPlan()` exposes the live plan and `adoptPlan(plan)` stores that same plan: the command's `adopted.where(...)` therefore adds a predicate visible through `query`. Use `adoptPlan(source.toPlan().clone())` to isolate the plan lists when adopting.

Keep builders local to one operation/task. Global scopes and deletion visibility are applied once before execution; changing an exemption afterwards does not remove an incorporated filter. Start a fresh builder for a different policy, even when its SQL preview previously left the plan untouched.

```python
tenant = DemoRecord.query().where("tenant_id", 1)
drafts = tenant.clone().where("status", "draft")
copy = DemoRecord.query().adoptPlan(tenant.toPlan().clone())
print(await drafts.count(), await copy.count())  # 1 2
```

## Results, scalars and pagination

| Awaited terminal | Result |
| --- | --- |
| `get()` | `Collection` of models, possibly empty |
| `first()` / `find(key)` | Model or `None` |
| `firstOrFail()` / `findOrFail(key)` | Model or `ModelNotFoundException` |
| `value(column)` | First model attribute or `None` |
| `pluck(column)` | Collection of model attributes |
| `count(column="*")`, `exists()`, `doesntExist()` | Integer / boolean / boolean |
| `sum(column)` | SQL sum or `0` for no rows |
| `min(column)`, `max(column)`, `avg(column)` | SQL result or `None` for no rows |
| `paginate(page=1, per_page=15)` | Paginator with items and metadata |

`value` and `pluck` hydrate selected attributes, so casts and accessors apply. `first()` respects the offset and returns `None` for `limit(0)` without changing the builder. Aggregates run in SQL without per-row retrieval events. They and `exists()` ignore the outer ordering and bounds. A query with grouping, `distinct()` or a union aggregates its [projected rows](/en/database/query-builder#aggregate-rows). Each appended union branch keeps its own ordering and bounds.

Model pagination runs its count and read concurrently outside a transaction and sequentially on the owning connection inside one. Raw pagination runs sequentially. Neither ordering nor concurrency gives an atomic snapshot: use the intended connection and appropriate [transaction isolation](/en/database/transactions) when needed. See the complete [page and batch command](/en/orm/collections-and-pagination), including exact metadata, invalid inputs and deterministic ordering.

```python
active = DemoRecord.where("active", True)
first = await active.clone().orderBy("id").first()
if first is not None:
    print(first.title)  # Python Guide
print(await DemoRecord.find(999))  # None
print((await DemoRecord.findOrFail(2)).title)  # Orionis Guide
print((await active.clone().orderBy("id").firstOrFail()).id)  # 1
print(await active.clone().orderBy("id").value("score"))  # 1
print((await active.clone().orderBy("id").pluck("score")).all())  # [1, 4]
print(await active.clone().count(), await active.clone().exists())  # 2 True
print(await active.clone().doesntExist())  # False
print(await active.clone().sum("score"))  # 5
print(await active.clone().min("score"), await active.clone().max("score"))  # 1 4
print(await active.clone().avg("score"))  # 2.5
page = await DemoRecord.orderBy("id").paginate(page=2, per_page=2)
print([record.id for record in page.items])  # [3, 4]
async for batch in DemoRecord.orderBy("id").chunks(size=2):
    print([row.id for row in batch])  # [1, 2], [3, 4]
```

## Individual persistence versus bulk writing

The command's `where("id", 1).update(...)` returns an affected-row count. It serializes model-aware values and can add the update timestamp, but skips instance `fillable`/`guarded`, mutators, validators and events. `await record.update({...})` instead assigns attributes and runs the instance lifecycle; check its boolean result for vetoes or a missing stored row.

Builder `insert(dict_or_list)` returns `InsertResult` (`row_count`, optional `last_insert_id`), not models. It performs storage conversions but does not generate instance UUIDs/timestamps or apply query filters to inserted rows. `insert([])` and `update({})` raise `InvalidQueryException`; `insert({})` instead attempts a default-valued row and can fail on SQL constraints. Read JOINs, ordering, limit and offset do **not** constrain bulk update/delete; use explicit predicates or primary keys. Global model scopes and soft-delete policy still affect the model update/delete paths. `destroy(*keys)` is a bulk deletion without instance events. See [writes and locks](/en/database/query-writes).

Use an explicit transaction on `orm_query_demo` for several writes to this demo model; a transaction on another default connection does not wrap them. Execute transactional work in its owning task. Locks such as `lockForUpdate()` and `sharedLock()` require a suitable backend and transaction; SQLite does not prove production locking behavior.

Use only the disposable fixture. SQLite omits row locks. On supported servers the transaction holds them until it finishes.

```python
from orionis.support.facades import DB

async with DB.transaction("orm_query_demo"):
    row = await DemoRecord.where("id", 1).lockForUpdate().firstOrFail()
    peer = await DemoRecord.where("id", 2).sharedLock().firstOrFail()
    inserted = await DemoRecord.query().insert({
        "title": "Temporary", "status": "draft", "tenant_id": row.tenant_id,
        "score": peer.score, "active": False,
    })
    print(inserted.row_count)  # 1
    print(await DemoRecord.destroy(row.id))  # 1
```

## Loading, errors and next steps

`withRelations(*names)`/`load(*names)` schedule direct model relations. Relations are not selected columns or automatically part of `toDict()`; read them with `getRelation(name)`. See [relationships](/en/orm/relationships), [eager loading](/en/orm/eager-loading), [scopes](/en/orm/scopes), [soft deletes](/en/orm/soft-deletes) and [events](/en/orm/events).

Composition errors raise `InvalidQueryException`; explicitly missing scopes raise `ScopeNotFoundException`; missing relations raise `RelationNotFoundException`; SQL failures propagate as database exceptions. A global scope is not authorization and raw queries bypass it. [ORM testing](/en/orm/testing) shows isolated assertions. For large reads, consume [`chunks()`](/en/orm/collections-and-pagination#query-chunks) with deterministic ordering and close the iterator when leaving early.

For a model with relations, use the saved teams in the relationship fixture.

```python
from app.services.orm_relationship_demo import Team

teams = await Team.withRelations("players").get()
for team in teams:
    print(team.name, [person.name for person in team.getRelation("players")])
profiles = await Team.query().load("profile").get()
print([team.relationLoaded("profile") for team in profiles])
```

## Optional verification with the DemoRecord fixture

Copy this helper only to run reference commands with their exact four records. Integrate the preceding queries directly into the service with its current model.

Create `app/services/orm_query_demo.py` (create the `services` directory if necessary). The helper declares the model, creates its matching SQL table through `Schema.createFromModel`, seeds it and releases its resources even when the command fails. `Schema.createFromModel` is appropriate for this disposable fixture; use [versioned migrations](/en/database/migrations) for application tables. The schema operation uses the model's explicit connection.

```python
"""Prepare isolated records for the ORM query and lifecycle demonstrations."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar

from orionis.database.contracts import IConnectionManager
from orionis.orm import Boolean, DateTime, Integer, Model, String
from orionis.orm.contracts import IModelQueryBuilder
from orionis.support.facades import Schema


class DemoRecord(Model):
    """Map the records used by the independent demonstration commands."""

    table = "orm_query_demo_records"
    connection = "orm_query_demo"
    timestamps = False
    soft_deletes = True
    fillable: ClassVar[list[str]] = ["title", "status", "tenant_id", "score", "active"]

    id = Integer().primary().autoIncrement()
    title = String(120)
    status = String(20)
    tenant_id = Integer()
    score = Integer()
    active = Boolean()
    deleted_at = DateTime().nullable()

    @staticmethod
    def scopePublished(query: IModelQueryBuilder["DemoRecord"]) -> None:
        """Keep published records in the supplied builder.

        Parameters
        ----------
        query : IModelQueryBuilder[DemoRecord]
            Builder to constrain synchronously.

        Returns
        -------
        None
            Modify the existing builder.
        """
        query.where("status", "published")

    @staticmethod
    def scopeForTenant(
        query: IModelQueryBuilder["DemoRecord"],
        tenant_id: int,
    ) -> None:
        """Keep records owned by the supplied tenant.

        Parameters
        ----------
        query : IModelQueryBuilder[DemoRecord]
            Builder to constrain synchronously.
        tenant_id : int
            Tenant already validated by the application.

        Returns
        -------
        None
            Modify the existing builder.
        """
        query.where("tenant_id", tenant_id)


@asynccontextmanager
async def record_fixture(manager: IConnectionManager) -> AsyncIterator[None]:
    """Create and release a dedicated SQLite database for one command.

    Parameters
    ----------
    manager : IConnectionManager
        Connection registry injected by the booted application.

    Yields
    ------
    None
        Keep the temporary database available during the context.

    Raises
    ------
    RuntimeError
        If the demonstration connection name is already registered.
    """
    name = "orm_query_demo"
    if manager.hasConnection(name):
        message = "The orm_query_demo connection name is reserved"
        raise RuntimeError(message)
    with TemporaryDirectory(prefix="orionis-query-demo-") as directory:
        manager.addConnection(
            name,
            {
                "driver": "sqlite",
                "database": str(Path(directory) / "records.sqlite"),
            },
        )
        try:
            await Schema.createFromModel(DemoRecord)
            rows = [
                ("Python Guide", "draft", 1, 1, True),
                ("Orionis Guide", "published", 1, 4, True),
                ("Python Notes", "published", 2, 8, False),
                ("100% Python", "draft", 2, 0, False),
            ]
            for title, status, tenant_id, score, active in rows:
                await DemoRecord.create(
                    {
                        "title": title,
                        "status": status,
                        "tenant_id": tenant_id,
                        "score": score,
                        "active": active,
                    },
                )
            yield
        finally:
            DemoRecord.flushEvents()
            DemoRecord.removeGlobalScope("published_only")
            await manager.disconnect(name)
```


| ID | Title | Status | Tenant | Score | Active |
| --- | --- | --- | --- | --- | --- |
| 1 | Python Guide | draft | 1 | 1 | True |
| 2 | Orionis Guide | published | 1 | 4 | True |
| 3 | Python Notes | published | 2 | 8 | False |
| 4 | 100% Python | draft | 2 | 0 | False |
