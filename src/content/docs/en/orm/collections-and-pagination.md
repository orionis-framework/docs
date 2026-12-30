---
title: "Collections and pagination"
description: "Collections and pagination in Orionis Framework."
editUrl: true
lastUpdated: false
---

After the [application setup](/en/orm#orm-demo), copy the complete `app/services/orm_query_demo.py` helper from [Querying models](/en/orm/querying#from-query-to-model). It defines `DemoRecord`, its SQL columns and four seed rows on a separate temporary SQLite connection. Every command below creates fresh data and disconnects during cleanup. No other chapter's command needs to run first. The helper also clears its demonstration-only event/scope registrations.

<a id="collection-alias"></a>

<a id="paginator-python-protocol"></a>

`get()` returns the framework-wide `Collection`. `from orionis.orm import Collection, ModelCollection` exports two names for the **same type**. Operations work in memory: `collection.where(...)` does not add SQL WHERE and `collection.count()` does not issue COUNT. Filter and paginate in the builder before loading large tables.

<a id="controller-example"></a>

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Read database results in batches

Query builders expose `chunks(size: int = 1000) -> AsyncIterator[Collection]`. Consume it with `async for`; do not await the iterator itself. It works on model queries and `DB.table(...)`:


The complete command above reads model batches; a raw builder such as `DB.connection("orm_query_demo").table("orm_query_demo_records").orderBy("id").chunks(500)` yields dictionaries instead. Every batch follows its builder's `get()` path. Only model batches add model casts, global scopes, retrieved events and eager loading; raw batches do not.

- `size` must be a positive integer, excluding booleans; invalid sizes raise `ValueError`.
- Supply an explicit, deterministic order, preferably ending in a unique key. Without an order, iteration raises `InvalidQueryException`.
- Existing `limit()` and `offset()` are honored; iteration clones the query and leaves its original plan unchanged.
- This uses LIMIT/OFFSET pagination, not a server-side cursor. Concurrent inserts or deletes can shift rows; use an appropriate transaction snapshot when consistency is required.
- The query releases its cursor before yielding. A caller-owned transaction still owns its connection. Close an iterator with `contextlib.aclosing()` if exiting early.

Keeping batches in a list defeats the memory benefit. Relations may add memory beyond the batch's row count. `get()` still materializes its result, while [`Collection.chunk()`](#collection-chunk) only splits data already loaded into memory.

```python
from orionis.support.facades import DB

rows = DB.connection("orm_query_demo").table("orm_query_demo_records")
async for batch in rows.orderBy("id").chunks(size=2):
    print([item["id"] for item in batch])
```

To compare with a model query, read two rows directly from an existing products table. The collection contains raw rows.

```python
from orionis.support.facades import DB

async def latest_rows():
    records = await DB.table("products").latest("id").limit(2).get()
    return records.all()
```

## Query pagination


<a id="modelquerybuilder-paginate"></a>

### `paginate`

```text
async def paginate(self, page: int=1, per_page: int=_DEFAULT_PER_PAGE) -> Paginator
```

Async terminal with `page=1`, `per_page=15` (`_DEFAULT_PER_PAGE` in source): requires positive integers excluding bool, otherwise `InvalidQueryException`. Applies OFFSET/LIMIT to the builder, counts/retrieves rows and returns `Paginator`. Inside a transaction runs both sequentially on the transactional connection; outside runs them through gather with pooled connections. No consistent snapshot between the two is guaranteed outside a transaction.


Order by a deterministic key, especially across pages. Pagination uses offset, not cursor/keyset. Out-of-range pages return empty items and keep the requested page number. COUNT and items can observe concurrent changes; use a transaction with appropriate engine isolation when a consistent view is required.

```python
page = await DemoRecord.orderBy("id").paginate(page=2, per_page=2)
print([row.id for row in page.items])  # [3, 4]
```

## Paginator API

Property examples assume `page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)`. `len(page)` is the current item count, not `total`; repr shows page/perPage/total. It is neither a builder nor a Response.


<a id="paginator---init--"></a>

### `__init__`

```text
def __init__(self, items: Collection, total: int, page: int, per_page: int) -> None
```

Wraps a `Collection` without querying SQL. `page` and `per_page` must be positive int values excluding bool (`ValueError`). `total` is converted to int and clamped to zero. Does not clamp a page above lastPage.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
```

<a id="paginator-items"></a>

### `items`

```text
items: Collection
```

Read-only property: the same page Collection; its mutators can still change it.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
items = page.items
print(items.all())  # [{"id": 1}]
```

<a id="paginator-total"></a>

### `total`

```text
total: int
```

Int property: total counted rows, not current page length.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.total == 11
```

<a id="paginator-page"></a>

### `page`

```text
page: int
```

Int property: current page starting at 1.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.page == 1
```

<a id="paginator-perpage"></a>

### `perPage`

```text
perPage: int
```

Int property: configured size even if the last page contains fewer rows.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.perPage == 10
```

<a id="paginator-lastpage"></a>

### `lastPage`

```text
lastPage: int
```

Int property: ceil(total/perPage), at least 1 even for total=0.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.lastPage == 2
```

<a id="paginator-hasnext"></a>

### `hasNext`

```text
hasNext: bool
```

Bool property: page*perPage < total. Does not build links or retrieve another page.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.hasNext is True
```

<a id="paginator-hasprevious"></a>

### `hasPrevious`

```text
hasPrevious: bool
```

Bool property: page > 1, including when the current page is out of range.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.hasPrevious is False
```

<a id="paginator-todict"></a>

### `toDict`

```text
def toDict(self) -> dict[str, Any]
```

Returns a dict with serialized items and total, page, perPage, lastPage, hasNext, hasPrevious. Does not include URLs or cursors.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.toDict()["items"] == [{"id": 1}]
```

<a id="paginator-tojson"></a>

### `toJson`

```text
def toJson(self, **kwargs: Any) -> str
```

Serializes toDict with json.dumps and default=str unless overridden in kwargs. Returns JSON text.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
text = page.toJson(indent=2, ensure_ascii=False)
```

## Complete Collection API used by ORM

The following reference expressions operate in memory; the complete command above performs the database work. Reference expressions below use already loaded values; they are not extra files to execute. Use `DemoRecord` from the helper for model values and `getRelation()` for loaded associations. Callbacks are synchronous: map/filter/each do not await coroutines. Each inline reference starts with its own collection unless it explicitly reuses `page` or `rows`; import `Collection` and `Paginator` as in the complete command.

Mutators such as `merge`, `push`, `forget`, `put`, `sort`, `reverse`, `reject`, `transform`, `each` and `random(count)` change the same collection. An explicit `random(0)` empties it. Contained models retain their identities; collection changes do not persist SQL. New collections share their elements.


<a id="collection---init--"></a>

### `__init__`

```text
def __init__(self, items: list[Any] | None=None) -> None
```

Builds an in-memory collection; `None` creates an empty list. Supplied lists or dictionaries, including empty ones, remain referenced; copy the data to isolate it. `ModelCollection` is the same type, not a persistence subclass.

```python
from orionis.orm import Collection

values = Collection([1, 2, 3])
```

<a id="collection-take"></a>

### `take`

```text
def take(self, number: int) -> Collection
```

Returns a new collection of the first `number` items; a negative value takes from the end and zero returns empty. Does not query or limit SQL.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).take(-2).all() == [2, 3]
```

<a id="collection-first"></a>

### `first`

```text
def first(self, callback: Callable | None=None) -> object
```

First item or `None`; with a callback returns the first match. Noncallable callbacks raise `ValueError`; callback exceptions propagate.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).first(lambda n: n > 1) == 2
```

<a id="collection-last"></a>

### `last`

```text
def last(self, callback: Callable | None=None) -> object
```

Last item/match or `None`. With a callback scans in order and remembers the last matching item.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).last(lambda n: n < 3) == 2
```

<a id="collection-all"></a>

### `all`

```text
def all(self) -> list[Any]
```

Returns the underlying list, not a copy or serialization. For `pluck(..., key)`/`groupBy`, returns the stored mapping despite the list annotation.

```python
from orionis.orm import Collection

raw = Collection([1, 2]).all()
assert raw == [1, 2]
```

<a id="collection-avg"></a>

### `avg`

```text
def avg(self, key: str | None=None) -> float
```

In-memory numeric average with an optional dict/attribute key; empty input or TypeError returns `0`. Not an SQL aggregate and does not load absent columns.

```python
from orionis.orm import Collection

assert Collection([{"score": 2}, {"score": 4}]).avg("score") == 3
```

<a id="collection-max"></a>

### `max`

```text
def max(self, key: str | None=None) -> object
```

In-memory maximum, optionally by key; empty input or incompatible comparison returns `0`.

```python
from orionis.orm import Collection

assert Collection([2, 4]).max() == 4
```

<a id="collection-min"></a>

### `min`

```text
def min(self, key: str | None=None) -> object
```

In-memory minimum, optionally by key; empty input or incompatible comparison returns `0`.

```python
from orionis.orm import Collection

assert Collection([2, 4]).min() == 2
```

<a id="collection-chunk"></a>

### `chunk`

```text
def chunk(self, size: int) -> Collection
```

New collection of subcollections of `size`; nonpositive sizes raise `ValueError`. Splits loaded results, not SQL batches.

```python
from orionis.orm import Collection

chunks = Collection([1, 2, 3]).chunk(2)
assert chunks[0].all() == [1, 2]
```

<a id="collection-collapse"></a>

### `collapse`

```text
def collapse(self) -> Collection
```

Flattens one level of lists/collections into a new collection. Noniterable scalar entries may raise `TypeError`; use `flatten` for deeply nested lists/dicts.

```python
from orionis.orm import Collection

assert Collection([[1, 2], [3]]).collapse().all() == [1, 2, 3]
```

<a id="collection-contains"></a>

### `contains`

```text
def contains(self, key: str | Callable, value: object=None) -> bool
```

Membership bool for a direct value, callback or key/value. `value=None` means no second argument; use a callback to match a null attribute.

```python
from orionis.orm import Collection

assert Collection([{"id": 2}]).contains("id", 2)
```

<a id="collection-count"></a>

### `count`

```text
def count(self) -> int
```

Count of already loaded items. Does not issue SQL COUNT.

```python
from orionis.orm import Collection

assert Collection([1, 2]).count() == 2
```

<a id="collection-diff"></a>

### `diff`

```text
def diff(self, items: list[Any] | ICollection) -> Collection
```

New collection of items absent from the compared list/collection. Uses equality; handles unhashable values through sequential comparison.

```python
from orionis.orm import Collection

assert Collection([1, 2]).diff([2]).all() == [1]
```

<a id="collection-each"></a>

### `each`

```text
def each(self, callback: Callable) -> Collection
```

**Replaces** each position with the callback's truthy return and stops at its first falsy return without replacing that position. Returns self. It is not a side-effect loop for callbacks returning None.

```python
from orionis.orm import Collection

values = Collection([1, 2, 3])
assert values.each(lambda n: n * 2).all() == [2, 4, 6]
```

<a id="collection-every"></a>

### `every`

```text
def every(self, callback: Callable) -> bool
```

Bool indicating every item satisfies the callback; empty input returns `True`. Invalid callbacks raise `ValueError`.

```python
from orionis.orm import Collection

assert Collection([2, 4]).every(lambda n: n % 2 == 0)
```

<a id="collection-filter"></a>

### `filter`

```text
def filter(self, callback: Callable) -> Collection
```

New collection of items with truthy callback results. Callback is required; invalid callbacks raise `ValueError`.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).filter(lambda n: n > 1).all() == [2, 3]
```

<a id="collection-flatten"></a>

### `flatten`

```text
def flatten(self) -> Collection
```

New collection recursively flattening lists and dictionary values. Nested tuples/Collections remain items rather than being expanded.

```python
from orionis.orm import Collection

assert Collection([1, [2, {"x": 3}]]).flatten().all() == [1, 2, 3]
```

<a id="collection-forget"></a>

### `forget`

```text
def forget(self, *keys: int | str) -> Collection
```

Deletes indices/keys in descending order and returns self. Missing indices/keys propagate `IndexError`/`KeyError`; lists require integer indices.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).forget(0, 2).all() == [2]
```

<a id="collection-forpage"></a>

### `forPage`

```text
def forPage(self, page: int, number: int) -> Collection
```

New sliced collection: clamps `page` to at least 1 and requires `number>0` (`ValueError`). Does not produce metadata or query extra rows.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).forPage(2, 2).all() == [3]
```

<a id="collection-get"></a>

### `get`

```text
def get(self, key: int | str, default: object=None) -> object
```

Reads an index/key or default; callable defaults are called with no arguments only when missing. Catches `IndexError`/`KeyError`, not invalid index types.

```python
from orionis.orm import Collection

assert Collection([1]).get(7, lambda: "missing") == "missing"
```

<a id="collection-implode"></a>

### `implode`

```text
def implode(self, glue: str=',', key: str | None=None) -> str
```

Joins string representations using `glue=","`; `key=None` uses complete items. With objects/dicts and a key extracts that value. Empty returns `""`.

```python
from orionis.orm import Collection

assert Collection([{"name": "A"}, {"name": "B"}]).implode(" / ", "name") == "A / B"
```

<a id="collection-isempty"></a>

### `isEmpty`

```text
def isEmpty(self) -> bool
```

Length-based bool; does not query SQL existence.

```python
from orionis.orm import Collection

assert Collection().isEmpty()
```

<a id="collection-map"></a>

### `map`

```text
def map(self, callback: Callable) -> Collection
```

New collection with every callback result, including None/falsy values; does not mutate the original list.

```python
from orionis.orm import Collection

assert Collection([1, 2]).map(lambda n: n * 3).all() == [3, 6]
```

<a id="collection-mapinto"></a>

### `mapInto`

```text
def mapInto(self, cls: type, method: str | None=None, **kwargs: object) -> Collection
```

Maps through `cls(item, **kwargs)` or `cls.method`. `cls` must be a type. Missing methods or per-item `TypeError`, `AttributeError` or `ValueError` produce `None`. It does not persist models.

```python
from orionis.orm import Collection

assert Collection(["1", "bad"]).mapInto(int).all() == [1, None]
```

<a id="collection-merge"></a>

### `merge`

```text
def merge(self, items: list[Any] | ICollection) -> Collection
```

Appends a list or any `ICollection` implementation to the same object and returns it. No primary-key merging or deduplication occurs. Unsupported types raise `TypeError`.

```python
from orionis.orm import Collection

assert Collection([1]).merge([1, 2]).all() == [1, 1, 2]
```

<a id="collection-pluck"></a>

### `pluck`

```text
def pluck(self, value: str, key: str | None=None) -> Collection
```

Extracts a dict path/attribute; without `key` returns a list omitting None. With `key` returns a dict-backed Collection, overwriting duplicate keys and preserving null values. Read that mapping with `.all()`/`.get()`.

```python
from orionis.orm import Collection

assert Collection([{"id": 1, "name": "A"}]).pluck("name", "id").all() == {1: "A"}
```

<a id="collection-pop"></a>

### `pop`

```text
def pop(self) -> object
```

Removes and returns the last item; empty returns None.

```python
from orionis.orm import Collection

values = Collection([1, 2])
assert values.pop() == 2
```

<a id="collection-prepend"></a>

### `prepend`

```text
def prepend(self, value: object) -> Collection
```

Prepends to the same object and returns self.

```python
from orionis.orm import Collection

assert Collection([2]).prepend(1).all() == [1, 2]
```

<a id="collection-pull"></a>

### `pull`

```text
def pull(self, key: int | str) -> object
```

Returns and removes the selected value. Missing indices or keys return `None`.

```python
from orionis.orm import Collection

values = Collection([1, 2])
assert values.pull(0) == 1
```

<a id="collection-push"></a>

### `push`

```text
def push(self, value: object) -> Collection
```

Appends to the same object and returns self. Does not save entities.

```python
from orionis.orm import Collection

assert Collection([1]).push(2).all() == [1, 2]
```

<a id="collection-put"></a>

### `put`

```text
def put(self, key: int | str, value: object) -> Collection
```

Replaces an index/key on the same object and returns self. Does not extend a list past its range: raises IndexError.

```python
from orionis.orm import Collection

assert Collection([1]).put(0, 2).all() == [2]
```

<a id="collection-random"></a>

### `random`

```text
def random(self, count: int | None=None) -> object | Collection | None
```

Empty collections return `None`. Omitted count or `None` selects one item without mutation. Explicit nonnegative counts replace items with a sample and return the same collection; `0` empties it. Negative or oversized counts raise `ValueError`.

```python
from orionis.orm import Collection

sample = Collection([1, 2, 3]).random(2)
assert len(sample) == 2
```

<a id="collection-reduce"></a>

### `reduce`

```text
def reduce(self, callback: Callable, initial: object=0) -> object
```

Reduces with callback(accumulator, item) and initial=0. Returns a scalar/object; callback errors propagate.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).reduce(lambda total, n: total + n, 0) == 6
```

<a id="collection-reject"></a>

### `reject`

```text
def reject(self, callback: Callable) -> Collection
```

Removes items with truthy callback results from the same object and returns self. Unlike filter, mutates the original.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).reject(lambda n: n == 2).all() == [1, 3]
```

<a id="collection-reverse"></a>

### `reverse`

```text
def reverse(self) -> Collection
```

Reverses the same object and returns self.

```python
from orionis.orm import Collection

assert Collection([1, 2]).reverse().all() == [2, 1]
```

<a id="collection-serialize"></a>

### `serialize`

```text
def serialize(self) -> list[Any]
```

Returns a list of item.serialize(), otherwise to_dict(), otherwise the original item. Models honor hidden/appends; relationships are not automatically included. Dict-backed collections iterate keys: use all() to obtain the mapping.

```python
from orionis.orm import Collection

assert Collection([{"id": 1}]).serialize() == [{"id": 1}]
```

<a id="collection-shift"></a>

### `shift`

```text
def shift(self) -> object
```

Removes and returns index zero through `pull()`. An empty collection returns `None`.

```python
from orionis.orm import Collection

values = Collection([1, 2])
assert values.shift() == 1
```

<a id="collection-sort"></a>

### `sort`

```text
def sort(self, key: str | None=None) -> Collection
```

Sorts the same object ascending by optional key or complete items. Returns self; incomparable values propagate TypeError. No descending argument exists.

```python
from orionis.orm import Collection

assert Collection([3, 1, 2]).sort().all() == [1, 2, 3]
```

<a id="collection-sum"></a>

### `sum`

```text
def sum(self, key: str | None=None) -> float
```

In-memory sum, optionally by a direct key or callback. `TypeError` during summation returns `0`. Missing keys are skipped; empty extraction returns `0` without falling back to original items.

```python
from orionis.orm import Collection

assert Collection([{"points": 2}, {"points": 4}]).sum("points") == 6
```

<a id="collection-tojson"></a>

### `toJson`

```text
def toJson(self, **kwargs: object) -> str
```

json.dumps(serialize(), **kwargs); does not automatically add default=str. Supply default=str for datetime/UUID or an encoder; standard errors propagate.

```python
from orionis.orm import Collection

text = Collection([{"id": 1}]).toJson(ensure_ascii=False, default=str)
```

<a id="collection-groupby"></a>

### `groupBy`

```text
def groupBy(self, key: str) -> Collection
```

Sorts by key and returns a dict-backed Collection mapping value→list. Not SQL GROUP BY. Incomparable grouping values or unhashable keys may raise TypeError; use all() to consume groups.

```python
from orionis.orm import Collection

groups = Collection([{"kind": "a", "id": 1}]).groupBy("kind").all()
assert groups["a"][0]["id"] == 1
```

<a id="collection-transform"></a>

### `transform`

```text
def transform(self, callback: Callable) -> Collection
```

Replaces every item with callback results and returns self, including None. map creates another collection; transform mutates this one.

```python
from orionis.orm import Collection

assert Collection([1, 2]).transform(lambda n: n + 1).all() == [2, 3]
```

<a id="collection-unique"></a>

### `unique`

```text
def unique(self, key: str | Callable | None=None) -> Collection
```

With a field name or callable selector, keep the first representative, including equal unhashable selected values. Without a key, hashable items use a set with no order guarantee. A dict-backed collection with a truthy key returns itself. See [uniqueness semantics](/en/utilities/helpers/collection#collection-unique-performance).

```python
from orionis.orm import Collection

assert sorted(Collection([1, 1, 2]).unique().all()) == [1, 2]
```

<a id="collection-where"></a>

### `where`

```text
def where(self, key: str, *args: object) -> Collection
```

In-memory filter: (key,value) or (key,operator,value), operators <, <=, ==, !=, >, >=. Missing values raise ValueError; unsupported operators skip items as per-item errors are caught. SQL "=" is not equivalent. Incompatible comparisons attempt text.

```python
from orionis.orm import Collection

assert Collection([{"id": 1}, {"id": 2}]).where("id", ">", 1).count() == 1
```

<a id="collection-wherein"></a>

### `whereIn`

```text
def whereIn(self, key: str, values: list[Any] | Collection) -> Collection
```

New collection by key membership in list/Collection. Also compares str representations, so 1 may match "1". Not strict SQL comparison.

```python
from orionis.orm import Collection

assert Collection([{"id": 1}]).whereIn("id", ["1"]).count() == 1
```

<a id="collection-wherenotin"></a>

### `whereNotIn`

```text
def whereNotIn(self, key: str, values: list[Any] | Collection) -> Collection
```

Complement of whereIn including its text comparison; returns a new collection.

```python
from orionis.orm import Collection

assert Collection([{"id": 1}, {"id": 2}]).whereNotIn("id", [1]).count() == 1
```

<a id="collection-zip"></a>

### `zip`

```text
def zip(self, items: list[Any] | ICollection) -> Collection
```

New collection of pairs up to the shorter length. Only list/Collection is accepted; other types raise TypeError.

```python
from orionis.orm import Collection

assert Collection([1, 2]).zip(["a"]).all() == [[1, "a"]]
```

<a id="collection-setappends"></a>

### `setAppends`

```text
def setAppends(self, appends: list[str]) -> Collection
```

Adds names to item serialization without changing class appends. The reference below adds the existing title attribute; a derived attribute needs an accessor declared on its model. Returns self; models use getAttribute and honor hidden. Does not calculate or query relationships.

```python
from orionis.orm import Collection
from app.services.orm_query_demo import DemoRecord

rows = Collection([DemoRecord({"title": "Guide"})]).setAppends(["title"])
assert rows.serialize()[0]["title"] == "Guide"
```

<a id="collection-addrelation"></a>

### `addRelation`

```text
def addRelation(self, relation_data: dict[str, Any]) -> Collection
```

For each item exposing setRelation, stores all supplied mapping pairs and returns self. Neither executes eager loading nor automatically adds those relations to toDict.

```python
from orionis.orm import Collection
from app.services.orm_query_demo import DemoRecord

rows = Collection([DemoRecord({"title": "Guide"})])
rows.addRelation({"players": Collection()})
assert rows[0].relationLoaded("players")
```

<a id="collection-python-protocol"></a>

## Python protocol

Iterate with `for`, use `len`, compare collections/lists, read negative indices and slices (`rows[:10]` makes a new Collection), assign with `rows[0] = value` and delete with `del rows[0]`. Index/read/write/delete propagate underlying list/dict errors. Ordering comparisons use element lexicographic order, not PKs or SQL order. `hash(rows)` only works when every element is hashable; do not use a mutable collection as a key and subsequently change it.

`groupBy` and keyed `pluck` create dictionary-backed collections, including `{}` for empty keyed results. Iteration yields keys. Read the mapping through `all()` rather than treating it as a model list.

```python
from orionis.orm import Collection

numbers = Collection([1, 2, 3])
print(numbers[-1], numbers[:2].all())  # 3 [1, 2]
print(hash(numbers))
record = DemoRecord({"title": "Guide"})
record.setRelation("players", Collection())
print(record.getRelation("players").isEmpty())  # True
```

## Complete command

**Optional CLI verification.** The module checks the described operations using its own reference data. Running it is unnecessary to use the existing model or schema. Keep its helper and ownership rules only when choosing this exact check.

This CLI example runs without HTTP routes. In a controller, await the same ordered `paginate(...)` query and return `JSONResponse(page.toDict())`; validate page/size and impose an application limit before passing request input. `Paginator` is data rather than a response object.

Create `app/console/commands/orm_page_demo_command.py`. Orionis discovers the command and resolves `IConnectionManager` from the container; no HTTP route or `asyncio.run` is needed.

```python
"""Exercise collections, pagination and bounded SQLite batches."""

from contextlib import aclosing

from app.services.orm_query_demo import DemoRecord, record_fixture
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm import Collection, ModelCollection, Paginator
from orionis.orm.exceptions import InvalidQueryException

MINIMUM_SCORE = 4


class OrmPageDemoCommand(BaseCommand):
    """Run the collection and pagination demonstration."""

    signature: str = "orm:page-demo"
    description: str = "Demonstrate isolated pagination and batches"

    async def handle(self, manager: IConnectionManager) -> int:
        """Read pages and distinguish SQL work from collection operations.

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
            page = (
                await DemoRecord.select("id", "title")
                .orderBy("id")
                .paginate(
                    page=2,
                    per_page=3,
                )
            )
            self.writeLine(f"metadata={page.toDict()}")
            self.writeLine(f"length={len(page)}:total={page.total}")
            outside = await DemoRecord.orderBy("id").paginate(page=8, per_page=3)
            self.writeLine(
                f"outside={outside.page}:items={len(outside)}:last={outside.lastPage}",
            )
            query = DemoRecord.orderBy("id").offset(1).limit(3)
            batches = [
                [item.id for item in batch] async for batch in query.chunks(size=2)
            ]
            self.writeLine(f"batches={batches}")
            async with aclosing(DemoRecord.orderBy("id").chunks(size=2)) as iterator:
                first = await anext(iterator, None)
                self.writeLine(
                    f"first_batch={[item.id for item in first] if first else []}",
                )
            loaded = await DemoRecord.orderBy("id").get()
            filtered = loaded.filter(lambda item: item.score >= MINIMUM_SCORE)
            self.writeLine(
                f"loaded={len(loaded)}:filtered={filtered.pluck('id').all()}",
            )
            values = Collection([1, 2, 3])
            mapped = values.map(lambda value: value * 2)
            values.push(4)
            self.writeLine(f"original={values.all()}:mapped={mapped.all()}")
            self.writeLine(f"same_type={Collection is ModelCollection}")
            empty = Paginator(Collection(), total=0, page=1, per_page=3)
            self.writeLine(f"empty_last={empty.lastPage}")
            try:
                await DemoRecord.query().paginate(page=True, per_page=3)
            except InvalidQueryException:
                self.writeLine("invalid_page=InvalidQueryException")
            try:
                async for _batch in DemoRecord.orderBy("id").chunks(size=0):
                    pass
            except ValueError:
                self.writeLine("invalid_chunk=ValueError")
            try:
                async for _batch in DemoRecord.query().chunks(size=2):
                    pass
            except InvalidQueryException:
                self.writeLine("unordered_chunk=InvalidQueryException")
        return 0
```

```shell
uv run orionis orm:page-demo
```

Expected output (excluding CLI status lines):

```text
metadata={'items': [{'id': 4, 'title': '100% Python'}], 'total': 4, 'page': 2, 'perPage': 3, 'lastPage': 2, 'hasNext': False, 'hasPrevious': True}
length=1:total=4
outside=8:items=0:last=2
batches=[[2, 3], [4]]
first_batch=[1, 2]
loaded=4:filtered=[2, 3]
original=[1, 2, 3, 4]:mapped=[2, 4, 6]
same_type=True
empty_last=1
invalid_page=InvalidQueryException
invalid_chunk=ValueError
unordered_chunk=InvalidQueryException
```

<a id="query-chunks"></a>
