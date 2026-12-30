---
title: "Querying and modifying relationships"
description: "Querying and modifying relationships in Orionis Framework."
editUrl: true
lastUpdated: false
---

Apply these operations to the relations already declared by the application’s models. For the optional command below only, the complete [relationship helper](/en/orm/relationships#complete-example-models) supplies `Team`, `Profile`, `Player`, `Tag`, their temporary tables and pivot. It is a self-contained verification fixture, requiring no application `User`, existing data, overview migration or previous tutorial setup.

## `app/console/commands/orm_relation_operations_command.py`

```python
"""Verify relationship reads, child writes and pivot membership."""

from app.services.orm_relationship_demo import (
    CONNECTION,
    Player,
    Tag,
    Team,
    relation_fixture,
)
from orionis.console.base.command import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB

TAG_COUNT_AFTER_SYNC = 2
ALL_TAGS_COUNT = 3


class OrmRelationOperationsCommand(BaseCommand):
    """Exercise relationship writes with explicit transaction ownership."""

    signature = "docs:orm-relation-operations"
    description = "Verify child writes and pivot operations."

    async def handle(self, manager: IConnectionManager) -> int:
        """Verify link changes and scoped related-row updates.

        Parameters
        ----------
        manager : IConnectionManager
            Manager injected by the application.

        Returns
        -------
        int
            Zero after every assertion succeeds.
        """
        async with relation_fixture(manager):
            async with DB.transaction(CONNECTION):
                team = await Team.create({"name": "Orion"})
                other = await Team.create({"name": "Other"})
                player = (
                    await team.players()
                    .where("name", "Ignored")
                    .create(
                        {
                            "name": "Ada",
                            "team_id": other.id,
                        },
                    )
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert player.team_id == team.id  # noqa: S101
                assert player.name == "Ada"  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (  # noqa: S101
                    await team.players()
                    .where("id", player.id)
                    .update(
                        {
                            "name": "Ada Lovelace",
                        },
                    )
                    == 1
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (await Player.findOrFail(player.id)).name == "Ada Lovelace"  # noqa: S101
                python = await Tag.create({"name": "Python"})
                async_tag = await Tag.create({"name": "Async"})
                sqlite = await Tag.create({"name": "SQLite"})
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert await team.tags().attach(python, {"featured": 1}) == 1  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert await team.tags().attach({async_tag.id: {"featured": 0}}) == 1  # noqa: S101
                selected = await team.tags().wherePivot("featured", 1).get()
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert [tag.name for tag in selected] == ["Python"]  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (  # noqa: S101
                    await DB.connection(CONNECTION)
                    .table("demo_tag_team")
                    .where(
                        "team_id",
                        team.id,
                    )
                    .where("tag_id", async_tag.id)
                    .update({"featured": 1})
                    == 1
                )
                changes = await team.tags().sync([async_tag.id, sqlite.id])
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert changes == {"attached": [sqlite.id], "detached": [python.id]}  # noqa: S101
                pivot = (
                    await DB.connection(CONNECTION)
                    .table("demo_tag_team")
                    .where(
                        "team_id",
                        team.id,
                    )
                    .where("tag_id", sqlite.id)
                    .first()
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert pivot["featured"] == 0  # noqa: S101
                changes = await team.tags().toggle([async_tag.id, python.id])
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert changes == {"attached": [python.id], "detached": [async_tag.id]}  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (  # noqa: S101
                    await team.tags().wherePivot("featured", 99).detach()
                    == TAG_COUNT_AFTER_SYNC
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert await team.tags().count() == 0  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert await Tag.count() == ALL_TAGS_COUNT  # noqa: S101
            # Print only synthetic demonstration results through the CLI output stream.
            print(  # noqa: T201
                (
                    "relationship operations: child writes, pivot changes and "
                    "defaults verified"
                ),
            )
        return 0
```

```shell
uv run orionis docs:orm-relation-operations
```

```text
relationship operations: child writes, pivot changes and defaults verified
```
Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Read filters, write payloads and transaction boundaries

The child creation intentionally passes a different `team_id` and a nonmatching read filter. `hasOne`/`hasMany.create()` override the payload FK with the parent key; other query filters are **not** merged into the payload. The FK must be fillable. A save veto can return an unsaved child, just like `Model.create`; inspect persistence explicitly when listeners may veto.

For related-row writes, parent membership and `where(...)` predicates combine with AND: the update changes only Ada in this team. `insert()` is a raw related-table insertion: it does not supply a FK, run model assignment/events or add pivots. `delete()`/`forceDelete()` affect related models, whereas `detach()` affects only pivot links. On a `belongsTo` relation, `delete()` deletes the owner; it does not unlink the current model.

`wherePivot` filters membership reads and therefore the related rows considered by related-row `update`/`delete`/`forceDelete`. It does **not** restrict `attach`, `detach`, `sync` or `toggle`; the final assertion deliberately detaches both links despite `featured = 99`. Scope pivot updates explicitly with **both** keys as shown; omitting the parent key can change another team's link. Model scopes do not protect direct `DB.table` pivot writes.

`attach` accepts an ID, model, iterable, or dictionary of IDs/models to per-row attributes. Shared attributes apply only to the nonmapping form. Its two link keys always override conflicting extra attributes. It does not validate IDs in advance or ignore duplicate links; real FK/UNIQUE errors propagate. `sync` and `toggle` accept iterables of IDs/models, not per-link attribute updates. `sync` preserves attributes of retained links; new links use database defaults or fail if required columns have no default. Empty `sync([])` removes every link for this parent; `detach([])` removes none and `detach(None)` removes all.

No `updateExistingPivot`, `withPivot`, `associate`, `saveMany` or `createMany` helper is implemented. Read extra pivot fields through a scoped `DB` query; the returned `Tag` has no automatically hydrated `pivot` object.

Every multistep operation runs inside `DB.transaction(CONNECTION)` in this example. Relations and the transaction must use the same connection and task. `sync`/`toggle` themselves open no transaction, lock or cross-request coordination: use database constraints and a target-engine concurrency strategy when several writers modify the same membership. Do not move transaction work to `asyncio.gather`. A successful method call is not a commit of an enclosing transaction.

For an explicit foreign key, insert only into the fixture.

```python
inserted = await team.players().insert({"team_id": team.id, "name": "Ada"})
print(inserted.row_count)  # 1
```

## Reference context

The following signatures describe the public protocol; they are reference declarations, not additional files to paste. The executable command above demonstrates the application workflow.

## Queries and related-record writes


Relations inherit the [fluent builder API](/en/orm/querying): filters, projections, sorting, aggregates and pagination. `get()` returns a collection even for `hasOne`; use `getResults()`/`await relation` for natural cardinality. `await team.players()` delegates to `getResults()` and queries rather than automatically reading the eager-loading cache.

`where(...).update(...)` and `delete()` affect related records without individual lifecycles. For an inverse, `player.team().delete()` deletes the team: change `player.team_id` and save to unlink instead. These relations have no `saveMany`, `createMany`, `associate`, `withPivot` or `updateExistingPivot` methods.

Inherited `insert(values)` also targets the related table and returns `InsertResult`, but **does not supply the FK or add pivot rows**. Use `hasOne/hasMany.create` for linked children; for many-to-many, create the model first and then call `attach`. A filtered read does not turn INSERT into an association operation.

## Creating through hasOne and hasMany


<a id="hasoneormanyrelation-create"></a>

### `create`

```text
async def create(self, attributes: dict[str, Any]) -> TRelated
```

For `hasOne`/`hasMany`, copies attributes, sets the parent foreign key, constructs and saves the related model on the relation's selected connection. The foreign key must be fillable. It returns the model even when a save event vetoes persistence. Save the parent first; additional read filters are not copied into the payload.

```python
player = await team.players().create({"name": "Ada"})
print(player.team_id == team.id)  # True
```

## Loaded results


<a id="relationsmixin-setrelation"></a>

### `setRelation`

```text
def setRelation(self, name: str, value: Any) -> Model
```

Stores a resolved result under `name` and returns the same model. Does not query or validate `value` type. Replaces any earlier value, including with `None`.

```python
players = await team.players().get()
team.setRelation("players", players)
print(team.relationLoaded("players"))  # True
```

<a id="relationsmixin-getrelation"></a>

### `getRelation`

```text
def getRelation(self, name: str, default: Any=None) -> Any
```

Reads a loaded result without SQL; returns `default=None` when absent. Loaded `None` differs from not loaded: check `relationLoaded`.

```python
awaited = await team.players().get()
team.setRelation("players", awaited)
print([p.name for p in team.getRelation("players")])
```

<a id="relationsmixin-relationloaded"></a>

### `relationLoaded`

```text
def relationLoaded(self, name: str) -> bool
```

Checks presence in the local store even for `None` or an empty collection. Another query/write does not automatically invalidate this cache.


Loaded relations are not automatically part of `model.toDict()`. Build an explicit response from `getRelation`, as the [eager-loading command](/en/orm/eager-loading) demonstrates.

```python
if not team.relationLoaded("players"):
    team.setRelation("players", await team.players().get())
print(len(team.getRelation("players")))
```

## Many-to-many operations

Persist parents and related records before linking them. SQL, FK and UNIQUE errors propagate as query errors. Define pivot uniqueness, validate ids and use a [transaction](/en/database/transactions) on the same connection when several steps must be atomic. `sync` and `toggle` neither supply atomicity themselves nor coordinate concurrent writers.


<a id="belongstomanyrelation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> Collection
```

Equivalent to `get`: returns a `Collection` of related models. Parents without a key or links produce an empty collection.

```python
tags = await team.tags().getResults()
print([tag.name for tag in tags])
```

<a id="belongstomanyrelation-clone"></a>

### `clone`

```text
def clone(self) -> Self
```

Returns a copy with an independent plan and pivot-filter list and its own preparation lock. Does not clone the parent or related models.

```python
base = team.tags()
featured = base.clone().wherePivot("featured", 1)
print(len(await base.get()), len(await featured.get()))
```

<a id="belongstomanyrelation-get"></a>

### `get`

```text
async def get(self) -> Collection
```

Resolves the pivot then selects models, returning `Collection`. First pivot resolution is reused by that builder until its pivot filters or links change through it. Use a new relationship to observe external changes.

```python
tags = await team.tags().get()
print([tag.toDict() for tag in tags])
```

<a id="belongstomanyrelation-first"></a>

### `first`

```text
async def first(self) -> TRelated | None
```

Resolves pivot and returns the first model or `None`. Specify ordering for a deterministic first result.

```python
tag = await team.tags().where("name", "Python").first()
if tag is not None:
    print(tag.name)
```

<a id="belongstomanyrelation-update"></a>

### `update`

```text
async def update(self, values: dict[str, Any]) -> int
```

Updates **related records**, not pivot attributes; returns an affected count. Honors filters and resolved membership, without per-instance events. Propagates `QueryException`.

```python
changed = await team.tags().where("name", "Python").update({"name": "Python 3"})
print(changed)
```

<a id="belongstomanyrelation-delete"></a>

### `delete`

```text
async def delete(self) -> int
```

Deletes/soft deletes related records according to their model without automatically unlinking pivot rows. Returns a count. Unlike `detach`; SQL FKs may reject deletion or apply configured actions.

```python
removed = await team.tags().where("name", "Discarded sample").delete()
print(removed)
```

<a id="belongstomanyrelation-forcedelete"></a>

### `forceDelete`

```text
async def forceDelete(self) -> int
```

Physically deletes related records including soft-deleted ones, constrained by pivot membership. Returns a count without instance events. SQL constraints still apply.

```python
removed = await team.tags().where("name", "Discarded sample").forceDelete()
print(removed)
```

<a id="belongstomanyrelation-exists"></a>

### `exists`

```text
async def exists(self) -> bool
```

Resolves pivot and returns whether a related row exists. A pivot row alone is insufficient if the related model fails its scopes/soft deletion visibility.

```python
has_python = await team.tags().where("name", "Python").exists()
print(has_python)
```

<a id="belongstomanyrelation-wherepivot"></a>

### `wherePivot`

```text
def wherePivot(self, column: str, *args: Any) -> BelongsToManyRelation[TRelated]
```

Adds a pivot-column filter: `(column, value)` or `(column, operator, value)`. Returns the same relation and invalidates previous resolution. Affects reads/membership, **not** `attach`, `detach`, `sync` or `toggle`; those mutate by parent and ids.

```python
featured = await team.tags().wherePivot("featured", 1).get()
print([tag.name for tag in featured])
```

<a id="belongstomanyrelation-attach"></a>

### `attach`

```text
async def attach(self, ids: Any, attributes: dict[str, Any] | None=None) -> int
```

Inserts pivot links and returns the inserted count. Accepts one identity, a model, iterables, or an identity/model-to-extra-attributes mapping. `attributes` supplies common extras for non-mapping input. Extras cannot override the parent or related identity chosen by `attach()`. It does not create models or deduplicate links; enforce pivot uniqueness in the database.

```python
tag = await Tag.create({"name": "Tutorial"})
linked = await team.tags().attach(tag, {"featured": 1})
print(linked)  # 1
```

<a id="belongstomanyrelation-detach"></a>

### `detach`

```text
async def detach(self, ids: Any=None) -> int
```

Deletes pivot rows for the parent and supplied ids; `ids=None` removes all its links and an empty list returns `0`. Accepts an identity/model/iterable. Returns a count and preserves related models.

```python
removed = await team.tags().detach([python.id])
print(removed)
```

<a id="belongstomanyrelation-sync"></a>

### `sync`

```text
async def sync(self, ids: Iterable[Any]) -> dict[str, list[Any]]
```

Leaves exactly the supplied iterable of ids/models: reads existing links, removes extras and inserts missing ones. Returns `{"attached": [...], "detached": [...]}` sorted by text representation. Does not update pivot extras or open a transaction; an empty list unlinks everything.

```python
changes = await team.tags().sync([python.id, async_tag.id])
print(changes["attached"], changes["detached"])
```

<a id="belongstomanyrelation-toggle"></a>

### `toggle`

```text
async def toggle(self, ids: Iterable[Any]) -> dict[str, list[Any]]
```

Toggles supplied ids/models and returns `attached`/`detached`. Lists preserve input order; repeated inputs are not deduplicated. No transaction is opened; avoid duplicates and enforce pivot uniqueness.

```python
changes = await team.tags().toggle([python.id])
print(changes["attached"], changes["detached"])
```

## Advanced relationship protocol

Applications normally use the previous methods. This reference covers the public protocol for implementing/adapting relationships and understanding the eager loader; it does not require manual controller calls. `Relation` is awaitable through `__await__`, delegating to `getResults()`; base template methods raise `NotImplementedError`.


<a id="relation---init--"></a>

### `__init__`

```text
def __init__(self, parent: Model, related: type[TRelated]) -> None
```

Infrastructure constructor; normally use `hasOne`/`hasMany`/`belongsTo`/`belongsToMany` to supply defaults. `parent` is an instance and `related` a class; key arguments without defaults in this signature must be supplied as a name or `None`. Do not instantiate base `Relation`: its template operations raise `NotImplementedError`.


<a id="relation-addconstraints"></a>

### `addConstraints`

```text
def addConstraints(self) -> None
```

Adds the current parent restriction, automatically during ordinary construction. Null keys force empty results; many-to-many captures keys and defers pivot SQL. Do not repeat it on an already constrained relation. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
relation.addConstraints()
print(await relation.getResults())
```

<a id="relation-addeagerconstraints"></a>

### `addEagerConstraints`

```text
def addEagerConstraints(self, models: list[Model]) -> None
```

Prepares membership for the whole batch using distinct nonnull keys. Does not issue SQL; records whether keys exist and adds IN (or captures pivot keys). Used by eager loading, not on a relationship already limited to one parent. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="relation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> Any
```

Executes the query with natural cardinality: HasOne/BelongsTo return a model or `None`; HasMany returns `Collection`. A null key produces absence without SQL. The base `Relation` implementation raises `NotImplementedError`; use a concrete kind.

```python
value = await team.players().getResults()
print(value)
```

<a id="relation-geteager"></a>

### `getEager`

```text
async def getEager(self) -> Collection
```

Returns a `Collection` for the prepared batch, skipping SQL when no keys exist; otherwise reuses `get`. Does not assign results to parents by itself.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="relation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Groups/assigns results through `setRelation(name, value)` and returns `None`. One-to-one/inverse store a model or `None`; one-to-many/many-to-many store `Collection`. HasOne chooses the first match; BelongsTo uses the owner key; ManyToMany uses its resolved pivot map. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "players")
print(team.getRelation("players"))
```

<a id="relation-noconstraints"></a>

### `noConstraints`

```text
def noConstraints(cls, callback: Callable[[], Relation[Any]]) -> Relation[Any]
```

Class method running a synchronous zero-argument callback to build a relationship without its individual parent filter. Restores the setting in `finally` using isolated `ContextVar` state. Advanced eager loader tool: querying it without later restrictions can read all related records.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
relation.addConstraints()
print(await relation.getResults())
```

<a id="hasoneormanyrelation---init--"></a>

### `__init__`

```text
def __init__(self, parent: Model, related: type[TRelated], foreign_key: str | None, local_key: str | None) -> None
```

Infrastructure constructor; normally use `hasOne`/`hasMany`/`belongsTo`/`belongsToMany` to supply defaults. `parent` is an instance and `related` a class; key arguments without defaults in this signature must be supplied as a name or `None`. Do not instantiate base `Relation`: its template operations raise `NotImplementedError`.


<a id="hasoneormanyrelation-addconstraints"></a>

### `addConstraints`

```text
def addConstraints(self) -> None
```

Adds the current parent restriction, automatically during ordinary construction. Null keys force empty results; many-to-many captures keys and defers pivot SQL. Do not repeat it on an already constrained relation. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
relation.addConstraints()
print(await relation.getResults())
```

<a id="hasoneormanyrelation-addeagerconstraints"></a>

### `addEagerConstraints`

```text
def addEagerConstraints(self, models: list[Model]) -> None
```

Prepares membership for the whole batch using distinct nonnull keys. Does not issue SQL; records whether keys exist and adds IN (or captures pivot keys). Used by eager loading, not on a relationship already limited to one parent. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="hasonerelation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> TRelated | None
```

Executes the query with natural cardinality: HasOne/BelongsTo return a model or `None`; HasMany returns `Collection`. A null key produces absence without SQL. The base `Relation` implementation raises `NotImplementedError`; use a concrete kind.

```python
value = await team.profile().getResults()
print(value)
```

<a id="hasonerelation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Groups/assigns results through `setRelation(name, value)` and returns `None`. One-to-one/inverse store a model or `None`; one-to-many/many-to-many store `Collection`. HasOne chooses the first match; BelongsTo uses the owner key; ManyToMany uses its resolved pivot map. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.profile)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "profile")
print(team.getRelation("profile"))
```

<a id="hasmanyrelation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> Collection
```

Executes the query with natural cardinality: HasOne/BelongsTo return a model or `None`; HasMany returns `Collection`. A null key produces absence without SQL. The base `Relation` implementation raises `NotImplementedError`; use a concrete kind.

```python
value = await team.players().getResults()
print(value)
```

<a id="hasmanyrelation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Groups/assigns results through `setRelation(name, value)` and returns `None`. One-to-one/inverse store a model or `None`; one-to-many/many-to-many store `Collection`. HasOne chooses the first match; BelongsTo uses the owner key; ManyToMany uses its resolved pivot map. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "players")
print(team.getRelation("players"))
```

<a id="belongstorelation---init--"></a>

### `__init__`

```text
def __init__(self, parent: Model, related: type[TRelated], foreign_key: str | None, owner_key: str | None) -> None
```

Infrastructure constructor; normally use `hasOne`/`hasMany`/`belongsTo`/`belongsToMany` to supply defaults. `parent` is an instance and `related` a class; key arguments without defaults in this signature must be supplied as a name or `None`. Do not instantiate base `Relation`: its template operations raise `NotImplementedError`.


<a id="belongstorelation-addconstraints"></a>

### `addConstraints`

```text
def addConstraints(self) -> None
```

Adds the current parent restriction, automatically during ordinary construction. Null keys force empty results; many-to-many captures keys and defers pivot SQL. Do not repeat it on an already constrained relation. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(player.team)
relation.addConstraints()
print(await relation.getResults())
```

<a id="belongstorelation-addeagerconstraints"></a>

### `addEagerConstraints`

```text
def addEagerConstraints(self, models: list[Model]) -> None
```

Prepares membership for the whole batch using distinct nonnull keys. Does not issue SQL; records whether keys exist and adds IN (or captures pivot keys). Used by eager loading, not on a relationship already limited to one parent. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(player.team)
parents = [player]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="belongstorelation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> TRelated | None
```

Executes the query with natural cardinality: HasOne/BelongsTo return a model or `None`; HasMany returns `Collection`. A null key produces absence without SQL. The base `Relation` implementation raises `NotImplementedError`; use a concrete kind.

```python
value = await player.team().getResults()
print(value)
```

<a id="belongstorelation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Groups/assigns results through `setRelation(name, value)` and returns `None`. One-to-one/inverse store a model or `None`; one-to-many/many-to-many store `Collection`. HasOne chooses the first match; BelongsTo uses the owner key; ManyToMany uses its resolved pivot map. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(player.team)
parents = [player]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "team")
print(player.getRelation("team"))
```

<a id="belongstomanyrelation---init--"></a>

### `__init__`

```text
def __init__(self, parent: Model, related: type[TRelated], table: str | None, foreign_pivot_key: str | None, related_pivot_key: str | None, parent_key: str | None, related_key: str | None) -> None
```

Infrastructure constructor; normally use `hasOne`/`hasMany`/`belongsTo`/`belongsToMany` to supply defaults. `parent` is an instance and `related` a class; key arguments without defaults in this signature must be supplied as a name or `None`. Do not instantiate base `Relation`: its template operations raise `NotImplementedError`.


<a id="belongstomanyrelation-addconstraints"></a>

### `addConstraints`

```text
def addConstraints(self) -> None
```

Adds the current parent restriction, automatically during ordinary construction. Null keys force empty results; many-to-many captures keys and defers pivot SQL. Do not repeat it on an already constrained relation. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.tags)
relation.addConstraints()
print(await relation.getResults())
```

<a id="belongstomanyrelation-addeagerconstraints"></a>

### `addEagerConstraints`

```text
def addEagerConstraints(self, models: list[Model]) -> None
```

Prepares membership for the whole batch using distinct nonnull keys. Does not issue SQL; records whether keys exist and adds IN (or captures pivot keys). Used by eager loading, not on a relationship already limited to one parent. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.tags)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="belongstomanyrelation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Groups/assigns results through `setRelation(name, value)` and returns `None`. One-to-one/inverse store a model or `None`; one-to-many/many-to-many store `Collection`. HasOne chooses the first match; BelongsTo uses the owner key; ManyToMany uses its resolved pivot map. The base raises `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.tags)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "tags")
print(team.getRelation("tags"))
```

<a id="relation-python-protocol"></a>
