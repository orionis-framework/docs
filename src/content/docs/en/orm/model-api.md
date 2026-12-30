---
title: "Model persistence and state"
description: "Model persistence and state in Orionis Framework."
editUrl: true
lastUpdated: false
---

This reference uses `Article` from [models and attributes](/en/orm/models-and-attributes), after its table is migrated and the application booted. Fragments with `article` assume an instance of that class; SQL execution appears in async functions suitable for controllers or services. The synchronous `toSql()` inspection method does not require the table to exist.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Class, instance and builder methods

`Article.query()` and delegated entries such as `Article.where(...)` create queries. `Article.create(...)` belongs to the class; `article.update(...)` and `article.delete()` belong to an instance. `Article.query().update(...)` and `.delete()` are mass writes returning counts, without assignment policy or per-row events. `Article.update(...)` is not a static update entry: use `query()` explicitly.

```python
from orionis.http import JSONResponse
from app.models.article import Article


class ArticleController:
    """Expose a controlled title update for an existing article."""

    async def rename(self, article_id: int) -> JSONResponse:
        """Rename an existing article and return the visible result.

        Parameters
        ----------
        article_id : int
            Value used by this operation.

        Returns
        -------
        JSONResponse
            Result of the documented operation.
        """
        article = await Article.findOrFail(article_id)
        original_title = article.getOriginal("title")
        article.title = "Updated title"
        if not await article.save():
            return JSONResponse({"error": "Update rejected"}, status_code=409)
        return JSONResponse({"before": original_title, "article": article.toDict()})
```

This changes the title to a known value. Use an [input schema](/en/validation) for client-provided values. Route parameters are typed controller arguments.

## Construction, retrieval and persistence


<a id="model---init--"></a>

### `__init__`

```text
def __init__(self, attributes: dict[str, Any] | None=None) -> None
```

Builds an unsaved instance. `attributes=None` assigns nothing; a dict uses `fill` and may raise `MassAssignmentException` or cast errors. It neither queries SQL nor fills column defaults.

```python
article = Article({"title": "  First article  ", "status": "draft"})
```

<a id="model-query"></a>

### `query`

```text
def query(cls) -> ModelQueryBuilder[Self]
```

Synchronous class method: creates a fresh `ModelQueryBuilder` for the model table and connection without querying yet. Use a separate builder for each concurrent task.

```python
query = Article.query().where("published", True)
```

<a id="model-tosql"></a>

### `toSql`

```text
toSql(*, literal_binds: bool = False) -> str
```

Synchronous builder method, also delegated by the model class. `Article.toSql()` creates a fresh query; `query.toSql()` compiles the existing query's SELECT on a clone, including global scopes and soft-delete visibility. It preserves the original builder and executes no SQL. Uses the model connection's dialect and table prefix.

```python
default_sql = Article.toSql()
query = Article.where("published", True).limit(10)
sql = query.toSql()
debug_sql = query.toSql(literal_binds=True)
```

The default keeps placeholders; `literal_binds=True` renders supported values for debugging. Call without `await`. The application or `ConnectionResolver` must be initialized, but compilation does not create an engine or open a database connection. See [model SQL inspection](/en/orm/querying#query-to-sql) and the [shared signature, limits and errors](/en/database/query-builder#api-tosql).

<a id="model-getconnection"></a>

### `getConnection`

```text
def getConnection(cls) -> IConnection
```

Resolves `IConnection` from `connection`. This is not a builder. Propagates `OrmConfigurationException` before bootstrap and `ConnectionNotFoundException` for unknown names.

```python
connection = Article.getConnection()
assert connection is not None
```

<a id="model-all"></a>

### `all`

```text
async def all(cls) -> Collection[Self]
```

Async class method: returns a possibly empty `Collection` of models, honoring scopes and soft deletes. It hydrates every result; filter or paginate large tables.

```python
async def list_articles() -> list[dict[str, object]]:
    """Serialize every article visible to the model query.

    Returns
    -------
    list[dict[str, object]]
        Result of the documented operation.
    """
    return (await Article.all()).serialize()
```

<a id="model-find"></a>

### `find`

```text
async def find(cls, key: Any) -> Self | None
```

Looks up a scalar identity with default filters and returns a model or `None`. A list is not a multiple-identity lookup API; use `whereIn` instead.

```python
async def optional_article(article_id: int) -> dict[str, object] | None:
    """Return visible article data when its identity exists.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    dict[str, object] | None
        Result of the documented operation.
    """
    article = await Article.find(article_id)
    return article.toDict() if article is not None else None
```

<a id="model-findorfail"></a>

### `findOrFail`

```text
async def findOrFail(cls, key: Any) -> Self
```

Like `find`, but absence raises `ModelNotFoundException`. SQL, configuration and cast failures remain independent errors.

```python
async def require_article(article_id: int) -> Article:
    """Retrieve an article or propagate the not-found exception.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.findOrFail(article_id)
```

<a id="model-first"></a>

### `first`

```text
async def first(cls) -> Self | None
```

Returns the first model or `None`. Without `orderBy`, which row comes first is unspecified; use `Article.orderBy(...).first()` when ordering matters.

```python
async def first_article() -> Article | None:
    """Retrieve any article or return None.

    Returns
    -------
    Article | None
        Result of the documented operation.
    """
    return await Article.first()
```

<a id="model-firstorfail"></a>

### `firstOrFail`

```text
async def firstOrFail(cls) -> Self
```

No-argument class variant raising `ModelNotFoundException` if no row exists. Chain the builder variant to apply filters.

```python
async def require_any_article() -> Article:
    """Retrieve any article or propagate the not-found exception.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.firstOrFail()
```

<a id="model-create"></a>

### `create`

```text
async def create(cls, attributes: dict[str, Any]) -> Self
```

Constructs, mass assigns and calls `save`; returns the model. Important: it returns that instance even when a listener vetoes `save`. To require a successful write, construct the instance and check the `save` boolean. SQL defaults are not reloaded.

```python
async def create_article() -> Article:
    """Return the model produced by the create convenience method.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.create({"title": "Guide", "status": "draft", "published": False})
```

<a id="model-destroy"></a>

### `destroy`

```text
async def destroy(cls, *keys: Any) -> int
```

Mass deletion by identities; no keys returns `0`. Returns the affected row count, honors scopes/soft deletes and does not hydrate or run per-instance events.

```python
async def delete_articles(ids: list[int]) -> int:
    """Delete the supplied identities using the bulk lifecycle.

    Parameters
    ----------
    ids : list[int]
        Value used by this operation.

    Returns
    -------
    int
        Result of the documented operation.
    """
    return await Article.destroy(*ids)
```

<a id="model-save"></a>

### `save`

```text
async def save(self) -> bool
```

Inserts a new instance; otherwise updates only differences against the original snapshot. Returns `False` for a before-event veto or an UPDATE matching no row, and `True` for insertion, update or no changes. Maintains declared timestamps. SQL/listener errors propagate; no transaction wraps the whole lifecycle.

```python
async def persist_article() -> Article:
    """Insert an article and require a successful save result.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    article = Article({"title": "Guide", "status": "draft", "published": False})
    if not await article.save():
        raise ValueError("The article was not saved")
    return article
```

<a id="model-update"></a>

### `update`

```text
async def update(self, attributes: dict[str, Any]) -> bool
```

Instance method: applies `fill(attributes)` then `save`. Returns a boolean, unlike `builder.update`, which returns a count. Assignment can be partial if a later key fails.

```python
async def publish(article: Article) -> bool:
    """Mass assign the publication fields and save the instance.

    Parameters
    ----------
    article : Article
        Value used by this operation.

    Returns
    -------
    bool
        Result of the documented operation.
    """
    return await article.update({"status": "published", "published": True})
```

<a id="model-delete"></a>

### `delete`

```text
async def delete(self) -> bool
```

Returns `False` for an unsaved instance or a `deleting` veto. Targets its original identity; soft deletion stamps the delete column. Physical deletion marks the instance unsaved even when SQL matched no row; other instances and loaded relationships are not automatically synchronized.

```python
async def remove_article(article_id: int) -> bool:
    """Retrieve and delete the requested article.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    bool
        Result of the documented operation.
    """
    article = await Article.findOrFail(article_id)
    return await article.delete()
```

<a id="model-freshtimestamp"></a>

### `freshTimestamp`

```text
def freshTimestamp(cls) -> datetime
```

Returns the current aware datetime in the application timezone via `DateTime.now()`. Override this classmethod to supply the instant used for automatic timestamps. The ORM writes these timestamps in the timezone configured in `config/app.py`. [Timestamp storage](/en/orm/models-and-attributes#datetime-storage).

```python
timestamp = Article.freshTimestamp()
```

```python
from datetime import datetime, timezone

instant = datetime.now(timezone.utc)
print(instant.isoformat(), Article.freshTimestamp().isoformat())
```

<a id="model-newuniqueid"></a>

### `newUniqueId`

```text
def newUniqueId(cls) -> Any
```

Generates `uuid.uuid4()`; used automatically only with `uuids=True` and a missing insertion identity. Override the classmethod for another policy; it does not query database uniqueness.

```python
identity = Article.newUniqueId()
```

## Attributes and serialization


<a id="attributesmixin-fill"></a>

### `fill`

```text
def fill(self, attributes: dict[str, Any]) -> Self
```

Assigns each declared, permitted key in order and returns the same instance. A nonempty `fillable` overrides `guarded`; both empty allow every column. Unknown/disallowed keys raise `MassAssignmentException`. An error does not undo earlier assignments.

```python
article.fill({"title": "Updated title", "status": "draft"})
```

<a id="attributesmixin-setattribute"></a>

### `setAttribute`

```text
def setAttribute(self, key: str, value: Any) -> None
```

Assigns without checking `fillable` or column membership; runs a mutator then cast when present. Returns `None`. Use trusted data: an arbitrary key can later reach SQL and fail.

```python
article.setAttribute("title", "  Trimmed title  ")
assert article.title == "Trimmed title"
```

<a id="attributesmixin-getattribute"></a>

### `getAttribute`

```text
def getAttribute(self, key: str, default: Any=None) -> Any
```

Reads the value or `default=None`, applying its accessor when present. An accessor also receives the default when the value is absent. Does not query the database or load relationships.

```python
title = article.getAttribute("title", "Untitled")
label = article.getAttribute("label")
```

<a id="attributesmixin-hasaccessor"></a>

### `hasAccessor`

```text
def hasAccessor(self, key: str) -> bool
```

Returns whether a `get<Name>Attribute` method is registered for the key; does not execute the calculation.

```python
assert article.hasAccessor("label") is True
```

<a id="attributesmixin-todict"></a>

### `toDict`

```text
def toDict(self) -> dict[str, Any]
```

Returns a dict of currently loaded attributes with accessors, `hidden` and `appends`. Preserves Python values such as datetime/UUID. **Does not include relationships stored with `setRelation`**; serialize them explicitly.

```python
visible = article.toDict()
assert "internal_token" not in visible
```

<a id="attributesmixin-serialize"></a>

### `serialize`

```text
def serialize(self) -> dict[str, Any]
```

Functional alias of `toDict`, used by `Collection.serialize` and `Paginator.toDict`. Returns a dict honoring hidden attributes; does not automatically include relationships.

```python
data = article.serialize()
assert data == article.toDict()
```

<a id="attributesmixin-tojson"></a>

### `toJson`

```text
def toJson(self, **kwargs: Any) -> str
```

Calls `json.dumps(toDict(), **kwargs)`, supplying `default=str` when omitted. Returns JSON text; kwargs may trigger standard serialization errors.

```python
text = article.toJson(ensure_ascii=False, indent=2)
```

```python
import json

article = await Article.query().orderBy("id").firstOrFail()
serialized = json.dumps(article.toDict(), default=str)
print(json.loads(serialized)["id"])
```

<a id="attributesmixin-only"></a>

### `only`

```text
def only(self, *keys: str) -> dict[str, Any]
```

Returns existing requested keys from the **raw** attribute store. Does not run accessors or apply `hidden`/`appends`. May expose secrets: select from `toDict()` for public output.

```python
raw_title = article.only("title", "status")
public_title = {k: v for k, v in article.toDict().items() if k in {"title", "label"}}
```

<a id="attributesmixin-exclude"></a>

### `exclude`

```text
def exclude(self, *keys: str) -> dict[str, Any]
```

Returns raw attributes except named keys. This is not safe serialization: it does not apply `hidden` or accessors or add computed attributes.

```python
internal_data = article.exclude("internal_token")
```

## Original state and changes

`getAttribute()`, `toDict()`, `only()` and `exclude()` do not deep-copy nested values. If an attribute contains a dict/list, changing that value can change entity state; make an explicit copy when transforming a separate representation. Snapshots returned by `getOriginal()` and `getChanges()` are deep copies.


<a id="statemixin-getdirty"></a>

### `getDirty`

```text
def getDirty(self) -> dict[str, Any]
```

Returns changed values, including newly assigned keys whose value is `None`. The original snapshot is a deep copy, so mutations inside lists and dictionaries can be detected. For an attribute holding two timezone-aware datetimes, the comparison uses their UTC instants. The two occurrences of a repeated local time count as distinct.

```python
pending = article.getDirty()
```

<a id="statemixin-isdirty"></a>

### `isDirty`

```text
def isDirty(self, *attributes: str) -> bool
```

Without names checks any change; with `*attributes` reports whether at least one changed. An unloaded key is not treated as changed.

```python
article.title = "Changed"
assert article.isDirty("title")
```

<a id="statemixin-isclean"></a>

### `isClean`

```text
def isClean(self, *attributes: str) -> bool
```

Negates `isDirty` for the same names. It does not guarantee that the database still contains those values after concurrent writes.

```python
clean = article.isClean("published", "status")
```

<a id="statemixin-waschanged"></a>

### `wasChanged`

```text
def wasChanged(self, *attributes: str) -> bool
```

Checks keys recorded by the last successful persistence, not pending changes. Without names checks any recorded change. A no-change `save` clears it; failures or vetoes do not necessarily replace an older record.

```python
async def rename(article: Article) -> tuple[bool, bool]:
    """Save the new title and report whether the title changed.

    Parameters
    ----------
    article : Article
        Value used by this operation.

    Returns
    -------
    tuple[bool, bool]
        Result of the documented operation.
    """
    saved = await article.update({"title": "New title"})
    return saved, article.wasChanged("title")
```

<a id="statemixin-getchanges"></a>

### `getChanges`

```text
def getChanges(self) -> dict[str, Any]
```

Returns a deep copy of changes recorded by the last successful INSERT/UPDATE. Includes identity and timestamps when written.

```python
changes = article.getChanges()
```

<a id="statemixin-getoriginal"></a>

### `getOriginal`

```text
def getOriginal(self, key: str | None=None, default: Any=None) -> Any
```

Without `key` returns a deep copy of the whole snapshot; with a key returns its deep-copied value or `default=None`. Does not retrieve the current database version.

```python
before = article.getOriginal("title", "Untitled")
original = article.getOriginal()
```

<a id="statemixin-syncoriginal"></a>

### `syncOriginal`

```text
def syncOriginal(self) -> Self
```

Copies current values into a new original snapshot and returns the same instance, without persistence or clearing `getChanges`. The snapshot is published only after every value copies successfully; a copy failure preserves the previous snapshot. Calling this before saving hides those changes from the next UPDATE.

```python
snapshot_only = Article({"title": "Baseline"})
snapshot_only.syncOriginal()
assert snapshot_only.isClean()
```

## Model builder retrieval terminals

These methods preserve filters, scopes and soft deletion visibility. SQL queries may raise `QueryException`. See the [shared query language](/en/orm/querying) for filters and writes, and [pagination](/en/orm/collections-and-pagination) for `paginate`.


<a id="modelquerybuilder-get"></a>

### `get`

```text
async def get(self) -> Collection[TModel]
```

Executes the plan, hydrates each row with casts, fires `retrieved` in order, then loads requested relationships. Returns `Collection`; propagates `QueryException`, cast/listener errors and `RelationNotFoundException`.

```python
from orionis.orm import Collection


async def published_articles() -> Collection[Article]:
    """Retrieve published articles in identity order.

    Returns
    -------
    Collection[Article]
        Result of the documented operation.
    """
    return await Article.where("published", True).orderBy("id").get()
```

<a id="modelquerybuilder-first"></a>

### `first`

```text
async def first(self) -> TModel | None
```

Executes a copy of the plan with limit 1 and returns a model or `None`; the original limit is unchanged. Runs retrieved/eager loading when a row exists.

```python
async def oldest_article() -> Article | None:
    """Retrieve the lowest article identity.

    Returns
    -------
    Article | None
        Result of the documented operation.
    """
    return await Article.orderBy("id").first()
```

<a id="modelquerybuilder-firstorfail"></a>

### `firstOrFail`

```text
async def firstOrFail(self) -> TModel
```

Like `first`, raising `ModelNotFoundException` for absence.

```python
async def require_published() -> Article:
    """Retrieve a published article or raise when absent.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.where("published", True).firstOrFail()
```

<a id="modelquerybuilder-find"></a>

### `find`

```text
async def find(self, key: Any) -> TModel | None
```

Adds a primary-key condition to the same builder then calls `first`; preserves previous filters and returns a model or `None`. Reusing it with another identity accumulates conditions.

```python
async def find_published(article_id: int) -> Article | None:
    """Retrieve the identity only when it is published.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    Article | None
        Result of the documented operation.
    """
    return await Article.where("published", True).find(article_id)
```

<a id="modelquerybuilder-findorfail"></a>

### `findOrFail`

```text
async def findOrFail(self, key: Any) -> TModel
```

Like `find`, raising `ModelNotFoundException` when absent. Accepts one required scalar identity.

```python
async def require_published_id(article_id: int) -> Article:
    """Require a published article with the supplied identity.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.where("published", True).findOrFail(article_id)
```

<a id="modelquerybuilder-value"></a>

### `value`

```text
async def value(self, column: str) -> Any
```

Projects one column on a clone, retrieves a model and returns its attribute (with accessor when present) or `None`. The result alone cannot distinguish an absent row from a null value.

```python
async def title_of(article_id: int) -> str | None:
    """Return the requested article value.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    str | None
        Result of the documented operation.
    """
    return await Article.where("id", article_id).value("title")
```

<a id="modelquerybuilder-pluck"></a>

### `pluck`

```text
async def pluck(self, column: str) -> Collection[Any]
```

Projects a column on a clone and returns a `Collection` of values, preserving `None`. Runs hydration/retrieved. Retain needed keys when combining projections and relationships; this does not accept Collection.pluck's second `key` argument.

```python
async def all_titles() -> list[str]:
    """Retrieve article titles in identity order.

    Returns
    -------
    list[str]
        Result of the documented operation.
    """
    return (await Article.orderBy("id").pluck("title")).all()
```

<a id="modelquerybuilder-clone"></a>

### `clone`

```text
def clone(self) -> Self
```

Clones the builder with copied plan lists and an independent eager-loading list. Existing clause objects and nested plans remain shared, so this is not a deep copy of every expression. Model class and connection remain the same; it does not turn an executed query into a database snapshot.

```python
base = Article.where("published", True)
first_page = base.clone().limit(10)
assert first_page is not base
```

<a id="model-metadata-fields"></a>

<a id="model-python-protocol"></a>

## Metadata and advanced integration

`__meta__` is `None` for abstract models. Concrete models have `ModelMetadata` containing `table_name`, `table`, `columns`, `primary_key`, `casts`, `cast_lookup`, `fillable`, `guarded`, `hidden`, `timestamps`, `incrementing`, `connection`, `created_column`, `updated_column`, `deleted_column`, `datetime_storage`, `uses_unique_ids`, `accessors`, `mutators`, `appends`, `scopes`, `global_scopes` and `events`. This is compiled class metadata; declare ordinary options on the class rather than mutating internal registries per request.



<a id="modelmetadata-isfillable"></a>

### `isFillable`

```text
def isFillable(self, key: str) -> bool
```

Inspects compiled assignment policy without assigning; a nonempty `fillable` has priority. A `True` result alone does not confirm column existence; `fill` checks both.

```python
assert Article.__meta__.isFillable("title")
```

<a id="modelmetadata-applycasts"></a>

### `applyCasts`

```text
def applyCasts(self, attributes: dict[str, Any]) -> dict[str, Any]
```

Applies casts to the supplied dict **in place** and returns it. An advanced hydration operation; does not run mutators, assignment policy or validation. Conversion errors propagate.

```python
raw = {"published": "yes"}
assert Article.__meta__.applyCasts(raw) is raw
assert raw["published"] is True
```

<a id="connectionresolver-setmanager"></a>

### `setManager`

```text
def setManager(cls, manager: IConnectionManager) -> None
```

Installs an application-wide `IConnectionManager` for ORM consumers. The provider performs this during bootstrap; isolated tests can supply their own manager. Do not change this global registry per request.

```python
from orionis.orm import ConnectionResolver

manager = ConnectionResolver.manager()
ConnectionResolver.setManager(manager)
```

<a id="connectionresolver-manager"></a>

### `manager`

```text
def manager(cls) -> IConnectionManager
```

Returns the installed manager or raises `OrmConfigurationException`.

```python
from orionis.orm import ConnectionResolver

manager = ConnectionResolver.manager()
```

<a id="connectionresolver-connection"></a>

### `connection`

```text
def connection(cls, name: str | None=None) -> IConnection
```

Returns a named or default connection. With `name=None`, an active migration context supplies its connection; an explicit name takes precedence. Manager/configuration errors propagate.

```python
from orionis.orm import ConnectionResolver

connection = ConnectionResolver.connection()
```

<a id="connectionresolver-clear"></a>

### `clear`

```text
def clear(cls) -> None
```

Clears the bridge for test isolation; does not close manager connections and leaves future queries unconfigured until reinstallation.

```python
from orionis.orm import ConnectionResolver

manager = ConnectionResolver.manager()
try:
    ConnectionResolver.clear()
finally:
    ConnectionResolver.setManager(manager)
```

## Persistence boundaries

There are no instance `refresh`/`fresh` methods or public `exists` property here. Query again to check existence, or use the write boolean and identity. Partial projection does not populate the rest of an entity: do not persist values you merely assumed were loaded. Instance update/delete targets the original PK directly without reapplying global scopes or version checks. There is no implicit optimistic locking. Discard or retrieve an object again after errors or rollback when it must reflect database state.

A no-change `save()` still runs `saving`, `updating`, `updated`, `saved`, but sends no UPDATE. When SQL affects zero rows, the boolean is `False` and successful after-events are not dispatched. See [events](/en/orm/events).

<a id="orm-exceptions"></a>

## Public exceptions

`OrmException` is the base. `OrmConfigurationException` denotes wiring/configuration; `MassAssignmentException`, disallowed assignment; `ModelNotFoundException`, OrFail absence; `InvalidQueryException`, invalid query arguments; `RelationNotFoundException`, invalid eager loading; `ScopeNotFoundException`, missing local scope. Import the last one from `orionis.orm.exceptions`; the others are also exposed by `orionis.orm`. Driver errors belong to Database (`QueryException`) rather than being converted to ModelNotFoundException.

The model protocol routes column reads/writes through attributes and repr shows class/PK. It does not provide identity-based comparison or replace SQL reloading.

## Integration helpers

These are public functions from specialized modules; applications normally use Model, its settings and the builder.

<a id="orm-helper-get-cast-handler"></a>

### `get_cast_handler`

```text
def get_cast_handler(cast: str) -> Callable[[Any], Any]
```

Returns a native cast callable, normalizing whitespace/case; unsupported names raise OrmException.

```python
from orionis.orm.attributes import get_cast_handler

assert get_cast_handler(" BOOL ")("on") is True
```

<a id="orm-helper-serialize-for-storage"></a>

### `serialize_for_storage`

```text
def serialize_for_storage(meta: ModelMetadata, values: dict[str, Any]) -> dict[str, Any]
```

Returns a values copy with dict/list or UUID converted when the target column does not store those types natively. Does not apply input casts, mutators or mass assignment.

```python
from orionis.orm.attributes import serialize_for_storage

values = serialize_for_storage(Article.__meta__, {"title": "Guide"})
```

<a id="orm-helper-snake-case"></a>

### `snake_case`

```text
def snake_case(name: str) -> str
```

Transforms CamelCase by separating each uppercase character and strips leading underscores; a simple heuristic, not an acronym parser.

```python
from orionis.orm.metaclass import snake_case

assert snake_case("UserRole") == "user_role"
```

<a id="orm-helper-pluralize"></a>

### `pluralize`

```text
def pluralize(word: str) -> str
```

Applies the English plural heuristic (consonant y→ies; s/x/z/ch/sh→es; otherwise→s), without an irregular dictionary.

```python
from orionis.orm.metaclass import pluralize

assert pluralize("category") == "categories"
```

<a id="modelquerybuilder---init--"></a>

### `ModelQueryBuilder.__init__`

```text
def __init__(self, model: type[TModel]) -> None
```

Builds a builder for a concrete model class; normally use `Article.query()`, which performs this operation. The class must have metadata rather than be abstract. No SQL executes.

```python
from orionis.orm import ModelQueryBuilder

query = ModelQueryBuilder(Article)
```

## Run the persistence exercise

**Optional CLI verification.** The module checks the described operations using its own reference data. Running it is unnecessary to use the existing model or schema. Keep its helper and ownership rules only when choosing this exact check.

Start with the [current application's ORM example](/en/orm#orm-demo). Save this complete module as `app/console/commands/model_demo_command.py`; create the directories if missing. The command creates a private named SQLite database, makes its own model table and removes the database after closing the connection. It does not depend on an `articles` table or the default database's contents.

```python
"""Verify model persistence on a command-owned SQLite database."""

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm import Boolean, Integer, Model, String
from orionis.support.facades import DB, Schema


class LifecycleArticle(Model):
    """Map the command's isolated article table."""

    table = "lifecycle_articles"
    connection = "orm_model_demo"
    id = Integer().primary().autoIncrement()
    title = String(120)
    published = Boolean().default(value=False)
    timestamps = False
    fillable: ClassVar[list[str]] = ["title", "published"]


def allow_article(article: LifecycleArticle) -> bool:
    """Reject the synthetic title used to demonstrate a write veto.

    Parameters
    ----------
    article : LifecycleArticle
        Candidate for insertion.

    Returns
    -------
    bool
        Whether insertion may continue.
    """
    return article.title != "Blocked"


class ModelDemoCommand(BaseCommand):
    """Exercise insertion, state, vetoes and deletion in isolation."""

    signature: str = "orm:model-demo"
    description: str = "Check model persistence and original state."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Run model checks and dispose the temporary connection.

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
        with TemporaryDirectory(prefix="orionis-model-demo-") as directory:
            if manager.hasConnection("orm_model_demo"):
                message = "The demonstration connection name is already registered"
                raise RuntimeError(
                    message,
                )
            manager.addConnection(
                "orm_model_demo",
                {"driver": "sqlite", "database": str(Path(directory) / "demo.sqlite")},
            )
            schema = await Schema.connection("orm_model_demo")
            try:
                await schema.createFromModel(LifecycleArticle)
                article = LifecycleArticle({"title": "Draft"})
                checks["constructor leaves SQL defaults unloaded"] = (
                    article.published is None
                )
                checks["insert and generated identity"] = (
                    await article.save() and article.id == 1
                )
                checks["insert snapshot"] = article.isClean() and article.wasChanged(
                    "id",
                    "title",
                )
                loaded = await LifecycleArticle.findOrFail(article.id)
                checks["hydrated defaults and state"] = (
                    loaded.published is False and loaded.isClean()
                )
                before = loaded.getOriginal("title")
                loaded.title = "Revised"
                checks["dirty before save"] = (
                    before == "Draft" and loaded.getDirty() == {"title": "Revised"}
                )
                saved = await loaded.save()
                checks["changes after save"] = (
                    saved
                    and loaded.getChanges() == {"title": "Revised"}
                    and loaded.isClean()
                )
                checks["clean save clears changes"] = (
                    await loaded.save() and not loaded.wasChanged()
                )
                LifecycleArticle.registerEvent("creating", allow_article)
                blocked = LifecycleArticle({"title": "Blocked"})
                checks["save veto returns false"] = not await blocked.save()
                returned = await LifecycleArticle.create({"title": "Blocked"})
                checks["create can return unsaved model"] = (
                    returned.id is None and await LifecycleArticle.query().count() == 1
                )
                await (
                    DB.connection("orm_model_demo")
                    .table("lifecycle_articles")
                    .where("id", loaded.id)
                    .delete()
                )
                loaded.title = "Missing row"
                checks["missing update returns false"] = (
                    not await loaded.save() and loaded.isDirty("title")
                )
                checks["unsaved delete returns false"] = not await blocked.delete()
                final = LifecycleArticle({"title": "Remove me", "published": False})
                checks["persist then delete"] = (
                    await final.save()
                    and await final.delete()
                    and await LifecycleArticle.find(final.id) is None
                )
            finally:
                LifecycleArticle.flushEvents()
                await manager.disconnect("orm_model_demo")
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis orm:model-demo
```

Every line must end in `OK`; exit status is `0`. The checks distinguish pending attributes (`getDirty`), the persisted snapshot (`getOriginal`) and the last successful write (`getChanges`). The missing-row update is deliberately performed after a raw delete; it returns `False` without inventing a not-found exception. `create()` returns the vetoed instance, so use an explicit `save()` boolean when successful persistence is required. This executable exercise verifies SQLite; the reference does not promise identical generated-key behavior for every driver.

The sections below are focused reference fragments using the separate `Article` mapping. They belong in an existing async controller, command or service; do not paste `await` at module scope or assume the fragments create their own schema.
