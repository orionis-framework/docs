---
title: "Cache technical reference"
description: "Contracts, backend factories, serialization, provider and cache errors."
editUrl: true
lastUpdated: false
---

For application operations, use the [facade or ICacheManager](/en/cache/manager-and-injection) and the [complete value API](/en/cache/caching-values). This reference covers contracts and lower-level components. Backends receive complete keys: using them directly does not add the configured prefix.

## Contracts and exports

`orionis.cache` exports `CacheManager`, `CacheRepository` and `FileBasedCache`. `orionis.cache.contracts` exports `ICacheManager`, `ICacheRepository` and `IFileBasedCache`.

| Contract | Public surface |
| --- | --- |
| `ICacheManager` | `store()` and the fourteen asynchronous value proxies in the [manager guide](/en/cache/manager-and-injection#manager-proxies). `store()` annotates `ICacheRepository`, while the implementation returns `CacheRepository`. |
| `ICacheRepository` | Fifteen asynchronous operations: the fourteen value proxies plus `replace()`. |
| `IFileBasedCache` | Structural surface matched by the native class, which does not inherit this ABC. Synchronous `get() -> dict \| None`, `save(data: dict) -> tuple[int, str]` and `clear() -> bool`. |

`ICacheManager` and `ICacheRepository` expose the synchronous `lock(key, timeout=None) -> CacheLock` factory. `ICacheManager.lock()` delegates to the default store. A custom repository must implement `lock()` to support it, because the base method raises `NotImplementedError`. The native provider registers `ICacheManager` for injection.

```python
from orionis.cache import FileBasedCache


def read_index(index: FileBasedCache):
    data = index.get()
    if data is None:
        data = {"routes": ["orders"]}
        index.save(data)
    return data
```

## Repository and lock construction

```text
from orionis.cache import CacheRepository
from orionis.cache.locks.lock import CacheLock

CacheRepository(backend: Any, prefix: str = "") -> None
CacheLock(backend: Any, key: str, timeout: float | None = None) -> None
async CacheLock.__aenter__() -> Self
async CacheLock.__aexit__(
    exc_type: type[BaseException] | None,
    exc_val: BaseException | None,
    exc_tb: types.TracebackType | None,
) -> None
```

`CacheRepository` wraps the supplied backend without configuring or cloning it. It adds `prefix:` only when the prefix is nonempty. `CacheLock` takes a raw backend and complete key; normal applications call `repository.lock(...)` so the repository applies its prefix. Enter it with `async with`: construction does not acquire it. Context exit releases its implementation and preserves a protected block failure when secondary cleanup also fails. Backend-specific timeouts and lease limits are described in [locks](/en/cache/locks).

```python
from orionis.cache import CacheRepository
from orionis.cache.stores.memory import build


async def guarded_update():
    repository = CacheRepository(build(), prefix="reports")
    async with repository.lock("summary", timeout=5):
        await repository.set("ready", False)
        return await repository.replace("ready", True)
```

```python
from orionis.cache.locks.lock import CacheLock
from orionis.cache.stores.memory import build


async def test_lock():
    backend = build()
    async with CacheLock(backend, key="test:counter", timeout=5):
        await backend.set("test:counter", 1)
        return await backend.get("test:counter")
```

<a id="backend-file"></a>

## FileCacheBackend

```text
from orionis.cache.stores.file import FileCacheBackend
FileCacheBackend(path: Path) -> None
```

Resolves `path`, creates its directories and prepares internal file locks. Its asynchronous methods delegate filesystem I/O to threads. It does not use the Storage disk contract: this is the internal cache backend, configured through `config/cache.py`.

<a id="backend-locknamespace"></a>

`lockNamespace` is a read-only **property** returning the absolute directory as a `Path`. `CacheLock` uses it to distinguish stores. Do not call it as a method. Internal file locks coordinate entry operations across processes; the business context `repository.lock()` has a [different scope](/en/cache/locks).

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.cache.stores.file import FileCacheBackend


def test_directory():
    with TemporaryDirectory() as root:
        store = FileCacheBackend(Path(root))
        return store.lockNamespace == Path(root).resolve()
```

<a id="backend-database"></a>

## DatabaseCacheBackend and its factory

```text
from orionis.cache.stores.database import DatabaseCacheBackend, build
DatabaseCacheBackend(connection: IConnection, table: str, lock_table: str | None = None) -> None
build(connection: IConnection, table: str, lock_table: str | None = None) -> DatabaseCacheBackend
```

`build()` only constructs the backend. The connection must enforce unique constraints; otherwise construction raises `QueryException`. The first operation needing a schema prepares entry and lock tables, defaulting `lock_table` to `cache_locks`. Keys and owner tokens use length-255 columns. Use distinct table names and grant creation permissions; direct construction does not run configuration-entity validation.

The public `async migrate() -> None` eagerly prepares both tables through the same lazy schema path; it returns no migration history. This is distinct from application schema migrations.

Normally use `cache.store("database")`, which resolves the ORM connection and applies the prefix. See [Database configuration](/en/cache/configuration#config-database).

Pass the ORM connection reserved for this cache.

```python
from orionis.cache.stores.database import build


async def prepare_tables(connection):
    backend = build(connection, "report_cache", lock_table="report_locks")
    await backend.migrate()
    return backend
```

Use a disposable database connection with permission to create these tables.

```python
from orionis.cache.stores.database import DatabaseCacheBackend


async def make_test_store(connection):
    backend = DatabaseCacheBackend(connection, "demo_entries", lock_table="demo_locks")
    await backend.migrate()
    return backend
```

## Common File and Database backend API

The following signatures exist on both implementations. Methods are asynchronous and accept `str` keys. `value`, `default` and batch elements are `Any`; content must be encodable by msgspec JSON. The return values of `delete()` and batch reads differ from repository methods.

<a id="backend-get"></a>

### get(key: str, default: Any = None) → Any

Returns the value or `default` when absent or expired. A stored `None` remains a present value. Expiration is cleaned on read; File and Database use Unix epoch wall-clock time. An ordinary File read treats I/O or decoding errors as a miss. `add` uses stricter I/O checks. Database propagates SQL errors and converts invalid stored JSON to `None`.

```python
from orionis.cache.stores.file import FileCacheBackend


async def read_total(backend: FileCacheBackend):
    return await backend.get("report:42:total", default=0)
```

<a id="backend-set"></a>

### set(key: str, value: Any, ttl: float | None = None) → bool

Stores or replaces a value and its expiration, returning `True` on completion. `None` removes the TTL; zero expires immediately. File publishes through a temporary file and rename under its file lock. Database attempts an update, then an insert when no rows were affected; on insertion conflict it attempts another update. This is not a transaction covering multiple operations.

```python
from orionis.cache.stores.file import FileCacheBackend


async def store_total(backend: FileCacheBackend):
    return await backend.set("report:42:total", 80, ttl=300)
```

<a id="backend-replace"></a>

### replace(key: str, value: Any, ttl: float | None = None) → bool

Replaces only a live entry and returns whether it was updated. File checks and publishes under the same file lock. Database performs an `UPDATE` conditioned on key and expiration. It does not recreate a missing or expired entry. Available through `CacheRepository`, without a manager proxy.

```python
from orionis.cache.stores.file import FileCacheBackend


async def update_total(backend: FileCacheBackend):
    return await backend.replace("report:42:total", 81, ttl=300)
```

<a id="backend-exists"></a>

### exists(key: str) → bool

Reads using a sentinel, distinguishing a stored `None` from a miss. May remove an expired entry during the check.

```python
from orionis.cache.stores.file import FileCacheBackend


async def is_cached(backend: FileCacheBackend):
    return await backend.exists("report:42:total")
```

<a id="backend-delete"></a>

### delete(key: str) → int

File returns `1` when removing a file, or `0` when absent; Database returns affected rows. Deletion does not first check whether the value is still live. The repository converts the count to `bool`.

```python
from orionis.cache.stores.file import FileCacheBackend


async def remove_total(backend: FileCacheBackend):
    return await backend.delete("report:42:total") == 1
```

<a id="backend-clear"></a>

### clear() → bool

File removes `*.json` entries and `*.tmp` staging files in its directory, keeping internal lock files. Database deletes every row in the entry table, retaining the lock table. Both return `True` on completion. They do not filter by prefix or globally coordinate all writers.

```python
from orionis.cache.stores.file import FileCacheBackend


async def reset_fixture():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as folder:
        backend = FileCacheBackend(Path(folder))
        await backend.set("sample", 80)
        await backend.clear()
        return await backend.exists("sample")
```

<a id="backend-multiget"></a>

### multiGet(keys: list[str], default: Any = None) → list[Any]

`multiGet([])` returns `[]`. File reads entries in sequence. Database reads batches of at most 500 requested keys, using `IN` with distinct keys in each batch. A request for 501 keys takes two batches. A batch of exact hits takes one read. Matching alternate spellings under the database collation takes at most two more reads per batch. Expired rows can require separate cleanup.

Both backends return a list in input order, including duplicates. Missing and expired entries use `default`. A stored `None` remains `None`. The repository calls the `multi_get` alias and returns a dictionary from `getMany()`, so repeated keys have a single entry.

```python
from orionis.cache.stores.file import FileCacheBackend


async def read_batch(backend: FileCacheBackend):
    return await backend.multiGet(["report:42", "report:43"], default=0)
```

<a id="backend-multiset"></a>

### multiSet(pairs: list[tuple[str, Any]], ttl: float | None = None) → bool

Applies a common TTL and returns `True` on success. File writes one pair at a time inside a single worker invocation. Database uses batches of up to 300 pairs on SQLite and PostgreSQL outside a caller-managed transaction. It falls back to ordered individual writes for other drivers, inside an explicit transaction or after a recoverable batch rejection. For repeated keys the last value wins. Earlier writes can remain after a later error. `multi_set = multiSet` is the repository alias.

```python
from orionis.cache.stores.file import FileCacheBackend


async def write_batch(backend: FileCacheBackend):
    return await backend.multiSet([("report:42", 80), ("report:43", 95)], ttl=60)
```

<a id="backend-add"></a>

### add(key: str, value: Any, ttl: float | None = None) → bool

Returns `True` on creation. A live entry raises `ValueError`, which the repository converts to `False`. File checks the entry and publishes its replacement under the same cross-process lock. An expired entry or malformed JSON can be replaced. A read failure such as `PermissionError` propagates and leaves the original file intact. Database removes an expired row first and inserts under a unique constraint. If the SQL operation fails and the key is absent, the error propagates.

```python
from orionis.cache.stores.file import FileCacheBackend


async def claim_export(backend: FileCacheBackend):
    return await backend.add("export:42", "queued", ttl=120)
```

<a id="backend-increment"></a>

### increment(key: str, delta: int = 1) → int

Adds `delta` to the stored integer; creates the counter at `delta` when absent. Negative deltas are allowed. Preserves the expiration of an existing entry. File protects reading, `int()` conversion and writing under its file lock; Database attempts up to 25 compare-and-swap updates against the previous payload. Exhausting contention raises `QueryException`. Non-convertible values raise conversion errors. Repository subtraction calls this method with `-amount`.

```python
from orionis.cache.stores.file import FileCacheBackend


async def count_batch(backend: FileCacheBackend):
    return await backend.increment("report:rows", delta=50)
```

## acquireLock(key: str, owner: str, lease: float) → bool

An asynchronous `DatabaseCacheBackend` method performing **one attempt**, without waiting. Inserts a row expiring at `time.time() + lease`; on conflict it attempts an update only if the row expired or already belongs to the same `owner`. Returns whether it acquired the row. Use a unique owner token per logical acquisition. Update errors may propagate; not every insertion failure represents legitimate contention.

```python
from orionis.cache.stores.database import DatabaseCacheBackend


async def claim_rebuild(backend: DatabaseCacheBackend):
    from uuid import uuid4
    owner = uuid4().hex
    if not await backend.acquireLock("reports", owner, lease=15):
        return False
    try:
        return await backend.set("reports:ready", True, ttl=60)
    finally:
        await backend.releaseLock("reports", owner)
```

<a id="backend-releaselock"></a>

## releaseLock(key: str, owner: str) → None

Asynchronously deletes the row only when key and owner match. Does not return a status or renew the lease. `CacheLock` manages tokens, waiting, retries and release; use its [context](/en/cache/locks) instead of repeating those details in every consumer.

Pass the owner token returned by your acquisition code.

```python
from orionis.cache.stores.database import DatabaseCacheBackend


async def finish_rebuild(backend: DatabaseCacheBackend, owner: str):
    await backend.releaseLock("reports", owner)
```

<a id="backend-memory"></a>

## memory factory

```text
from orionis.cache.stores.memory import build
build() -> SimpleMemoryCache
```

Constructs `aiocache.SimpleMemoryCache(serializer=MsgspecSerializer())`. Each call creates an independent backend; the manager provides reuse by name. Its `clear()` only clears that instance. Its methods belong to aiocache; the application API documented here is the Orionis repository.

```python
from orionis.cache.stores.memory import build


async def read_memory():
    backend = build()
    try:
        return await backend.get("report:42")
    finally:
        await backend.close()
```

<a id="backend-redis"></a>

## redis factory

```text
from orionis.cache.stores.redis import build
build(endpoint: str = "127.0.0.1", port: int = 6379, db: int = 0, password: str | None = None) -> RedisCache
```

Constructs `aiocache.RedisCache` with `MsgspecSerializer`, converts `port` and `db` through `int()`, normalizes an empty password to `None` and forces Redis protocol 2 through `connection_pool_kwargs`. No Orionis parameters expose TLS, cluster, username or Unix sockets. `clear()` reaches `FLUSHDB`, without restricting to a prefix.

```python
from orionis.cache.stores.redis import build


async def read_redis():
    backend = build(endpoint="127.0.0.1", port=6379, db=0)
    try:
        return await backend.get("report:42")
    finally:
        await backend.close()
```

<a id="backend-memcached"></a>

## memcached factory

```text
from orionis.cache.stores.memcached import build
build(endpoint: str = "127.0.0.1", port: int = 11211) -> MemcachedCache
```

Constructs `aiocache.MemcachedCache` with `MsgspecSerializer`, converting `port` to an integer. Adds no authentication or TLS options. `clear()` runs `flush_all` on the shared service. TTL is passed as `exptime`: use integers and consider the [specific limits](/en/cache/stores-and-drivers#driver-memcached).

```python
from orionis.cache.stores.memcached import build


async def read_memcached():
    backend = build(endpoint="127.0.0.1", port=11211)
    try:
        return await backend.get("report:42")
    finally:
        await backend.close()
```

<a id="msgspec-serializer"></a>

## MsgspecSerializer

Extends `aiocache.serializers.BaseSerializer`. `DEFAULT_ENCODING = None` retains bytes without an additional UTF-8 decode. Used by the three factories above; File and Database encode directly with msgspec. This is different from the enriched `Serializer` used by [artifacts](/en/cache/source-artifacts).

<a id="msgspec-dumps"></a>

### dumps(value: Any) → bytes

Calls `msgspec.json.encode(value)`. Accepts types supported by that encoder, without guaranteeing reconstruction of their original Python type identity. Unsupported objects raise encoding errors.

```python
from orionis.cache.serializers.json import MsgspecSerializer

encoded = MsgspecSerializer().dumps({"count": 3})
print(len(encoded))
```

<a id="msgspec-loads"></a>

<a id="loadsdata-bytes--str--float--none--any"></a>

### loads(data: object) → Any

Returns `None` unchanged; converts strings to bytes and decodes bytes, bytearray or memoryview as JSON. Other native values pass through, supporting memory counters bypassing `dumps()`. Invalid JSON raises a decoding error.

```python
from orionis.cache.serializers.json import MsgspecSerializer

serializer = MsgspecSerializer()
payload = serializer.dumps({"ready": True, "count": 3})
assert isinstance(payload, bytes)
assert serializer.loads(payload) == {"ready": True, "count": 3}
assert serializer.loads(None) is None
```

<a id="provider"></a>

## CacheProvider

The class method `provides() -> list[type]` returns `[ICacheManager]`. `register() -> None` binds that contract as a singleton to `CacheManager`. `async boot() -> None` runs `await CacheFacade.pin()` to pin the facade to the resolved service. The provider is included in native registration and is deferred; its lifecycle does not open every store or test external servers.

In a test that owns a fresh application, run the provider before any consumer resolves the service. Skip this step during normal startup.

```python
from orionis.cache.provider import CacheProvider


async def install_for_test(app):
    provider = CacheProvider(app)
    provider.register()
    await provider.boot()
    return provider.provides()
```

<a id="facade-accessor"></a>

## Cache.getFacadeAccessor() → type

This class method returns `ICacheManager`. It links the facade to the container, rather than reading cache values, and requires no manual invocation. Its base class provides `resolve()` and call resolution; see [facade usage](/en/cache/manager-and-injection#facade).

```python
from orionis.support.facades import Cache
from orionis.cache.contracts import ICacheManager

assert Cache.getFacadeAccessor() is ICacheManager
```

```python
from orionis.support.facades import Cache


async def check_facade():
    await Cache.pin()
    manager = await Cache.resolve()
    return manager.store()
```

<a id="exceptions"></a>

## Errors and contract limits

`CacheException` extends `Exception`; `CacheStoreException` extends it for unknown stores, missing configuration or a custom backend without atomic replacement. External errors are not universally converted to these types. File value-cache reads observe read `OSError` and malformed JSON and return a miss; unusable envelopes also return a miss; write or cleanup I/O failures can still propagate. The database value decoder observes malformed JSON and returns `None`, while SQL failures propagate. Direct `MsgspecSerializer.loads()` propagates decode errors. Artifact `FileBasedCache`/`Serializer` behavior is [separate](/en/cache/source-artifacts#serializer-loadfromfile). Timeouts, connection failures, conversion errors and `QueryException` may retain their original types.

The manager does not fall back automatically to memory if a server fails. Explicitly define how your application responds when it cannot read, compute or store an entry; do not indiscriminately catch resolver errors as if they were ordinary cache misses.

## File batch execution

`FileCacheBackend.multiGet()` and `multiSet()` perform the complete batch within one worker invocation. They preserve key order, duplicates in batch reads, missing-value defaults, per-file locks and per-key TTL. Writes remain sequential without rollback; cancellation stops between entries after the current native operation completes. Database groups `multiGet()` reads into batches of up to 500 keys and can batch [`multiSet()` writes](#backend-multiset). These backend methods return lists or booleans; repository `getMany()` still returns a dictionary.

## Optional check: inspect backend contracts

From your existing application root, add this complete module as `app/console/commands/cache_backend_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis cache:backend-demo`. The command receives services from the active container; it neither starts nor closes another application. Application-store keys use UUIDs and are deleted individually; low-level checks calling `clear()` own separate backends and files.

```python
# ruff: noqa: PLR2004, S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

import asyncio

from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from orionis.cache import CacheRepository
from orionis.cache.contracts import ICacheManager
from orionis.cache.serializers.json import MsgspecSerializer
from orionis.cache.stores.file import FileCacheBackend
from orionis.cache.stores.memory import build
from orionis.console.base import BaseCommand


class CacheBackendDemoCommand(BaseCommand):
    """Inspect isolated backend contracts from an application command."""

    signature: str = "cache:backend-demo"
    description: str = "Inspect isolated backend contracts from an application command."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:  # noqa: PLR0915
        """Inspect isolated backend contracts from an application command.

        Parameters
        ----------
        cache : ICacheManager
            Native cache manager supplied by the existing application.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        repository = cache.store("memory")
        key = f"docs-command:{uuid4().hex}"
        try:
            async with repository.lock(f"{key}:lock", timeout=5):
                await repository.set(key, {"ready": True}, ttl=30)
                assert await repository.get(key) == {"ready": True}
        finally:
            await repository.delete(key)
        memory = build()
        try:
            repository = CacheRepository(memory, prefix="docs")
            assert await repository.set("value", {"ready": True}, ttl=30)
            assert await memory.get("docs:value") == {"ready": True}
            assert await memory.get("value") is None
            serializer = MsgspecSerializer()
            assert serializer.loads(memoryview(serializer.dumps({"ready": True}))) == {
                "ready": True,
            }
            assert serializer.loads(7) == 7
            assert serializer.loads(None) is None
            with TemporaryDirectory(prefix="orionis-backend-demo-") as directory:
                backend = FileCacheBackend(Path(directory))
                assert backend.lockNamespace == (
                    await asyncio.to_thread(Path(directory).resolve)
                )
                assert await backend.set("null", None, ttl=30)
                sentinel = object()
                assert await backend.get("missing", default=sentinel) is sentinel
                assert await backend.exists("null")
                assert await backend.get("null", default=sentinel) is None
                assert await backend.multiSet([("a", 1), ("b", 2)], ttl=30)
                assert await backend.multi_get(
                    ["b", "missing", "a", "a"],
                    default="absent",
                ) == [2, "absent", 1, 1]
                assert await backend.replace("a", 3, ttl=30)
                assert not await backend.replace("missing", 3)
                assert await backend.add("new", 1)
                try:
                    await backend.add("new", 2)
                except ValueError:
                    pass
                else:
                    message = "Raw add must report an existing live key"
                    raise AssertionError(message)
                assert await backend.increment("counter", 2) == 2
                assert await backend.increment("counter", -1) == 1
                assert await backend.delete("new") == 1
                assert await backend.delete("new") == 0
                repository = CacheRepository(backend, prefix="docs")
                assert await repository.setMany({"a": 1, "b": 2}, ttl=30)
                assert await repository.getMany(["b", "missing"]) == {
                    "b": 2,
                    "missing": None,
                }
                assert await repository.replace("a", 3, ttl=30)
                assert not await repository.add("a", 4)
                assert await repository.delete("a") is True
                assert await backend.clear()
                assert await backend.multiGet(["a", "docs:b"]) == [None, None]
            print(
                "backend: raw keys, prefixes, nulls, batches, replacement and "
                "counters: OK",
            )
        finally:
            await memory.close()
        return 0
```

Run `uv run orionis cache:backend-demo`. It should exit with code zero and print the checks described in its code. The command uses the existing startup. Temporary directories contain only low-level resource fixtures and exit after their awaited operations complete; they do not contain another Orionis project.


<a id="backend-acquirelock"></a>
