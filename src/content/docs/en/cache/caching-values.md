---
title: "Storing and regenerating values"
description: "The complete CacheRepository API: reads, writes, cache-aside, counters, TTL, invalidation, and the default-store facade."
editUrl: true
lastUpdated: false
---

Use a cache for values that can be regenerated from a persistent source: catalog summaries, calculated reports, or configuration assembled for a request. Define the key, lifetime, and invalidation together. Updating a model does not automatically invalidate its cached representations.

The examples below run inside an Orionis application, in asynchronous services that controllers or other components can call. Import the facade from its public module:

```python
from orionis.support.facades import Cache


class CatalogCache:
    """Cache catalog representations by tenant and version."""

    async def publish(self, tenant_id: int, products: list[dict[str, object]]) -> bool:
        """Store the representation under its derived cache key.

        Parameters
        ----------
        tenant_id : int
            Authorized tenant identifier included in the cache key.
        products : list[dict[str, object]]
            Source product representation to store as JSON.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        key = f"catalog:{tenant_id}:v1"
        return await Cache.set(key, products, ttl=60)

    async def read(self, tenant_id: int) -> list[dict[str, object]] | None:
        """Read the representation using its documented cache policy.

        Parameters
        ----------
        tenant_id : int
            Authorized tenant identifier included in the cache key.

        Returns
        -------
        list[dict[str, object]] | None
            Result of the stated cache operation.
        """
        return await Cache.get(f"catalog:{tenant_id}:v1")

    async def invalidate(self, tenant_id: int) -> bool:
        """Delete the derived representation's cache entry.

        Parameters
        ----------
        tenant_id : int
            Authorized tenant identifier included in the cache key.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        return await Cache.delete(f"catalog:{tenant_id}:v1")
```

After committing a change to the source, invalidate the affected keys. Include inputs such as tenant, locale, filters, and representation format in the key when they affect the result. A prefix separates names; it does not enforce authorization.

## Choose the default store or a repository

`await Cache.get(...)` and the other asynchronous facade operations use `cache.default`. To select a store explicitly, resolve the deferred facade before calling the synchronous `store()` factory:

```python
from orionis.support.facades import Cache


class ReportCache:
    """Cache report representations through the selected repository."""

    async def publish(self, report_id: str, content: dict[str, object]) -> bool:
        """Store the representation under its derived cache key.

        Parameters
        ----------
        report_id : str
            Report identifier included in the cache key.
        content : dict[str, object]
            JSON-compatible representation to cache.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        manager = await Cache.resolve()
        repository = manager.store("memory")
        return await repository.set(f"report:{report_id}", content, ttl=30)
```

`Cache.resolve()` returns the manager and pins it for subsequent calls. The cache service can remain unresolved after application boot; do not rely on `Cache.store("memory")` being a repository on its first use. `(await Cache.resolve()).store()` selects the default store; an empty name also selects the default. The recognized names are `memory`, `file`, `database`, `redis`, and `memcached`. An unsupported name raises `CacheStoreException`.

A manager reuses its repository for each store name. Repositories selected from different stores do not share their contents. See [manager and dependency injection](/en/cache/manager-and-injection) for configuration resolution and injection.

<a id="repository-construction"></a>

## Repository, prefixes, and supported values

```text
CacheRepository(backend: Any, prefix: str = "") -> None
```

The manager constructs this wrapper automatically. `backend` supplies storage primitives such as `get`, `set`, `multi_get`, and `increment`. The constructor only retains the backend and prefix; it does not validate the complete backend interface.

A nonempty prefix transforms `report:42` into `<prefix>:report:42` for key-based operations. An empty prefix leaves the key unchanged. Callers always supply the unprefixed name. The repository does not trim names or normalize paths. `clear()` is the exception to key prefixing: it receives no key and flushes the backend.

For an isolated repository outside the manager, provide a concrete backend:

```python
from orionis.cache import CacheRepository
from orionis.cache.stores.memory import build


async def isolated_report() -> dict[str, object]:
    """Write and read one report on an owned memory backend.

    Returns
    -------
    dict[str, object]
        Result of the stated cache operation.
    """
    backend = build()
    repository = CacheRepository(backend, prefix="reports")
    try:
        await repository.set("daily", {"total": 12}, ttl=60)
        return await repository.get("daily")
    finally:
        await backend.close()
```

Its physical key is `reports:daily`. Each new memory backend owns independent content. This function closes its owned backend after reading; application services should reuse an injected manager instead of rebuilding a memory backend for every request.

### JSON is a storage boundary

The native value stores encode values as JSON using `msgspec`, including the memory store. Prefer dictionaries, lists, strings, numbers, booleans, and `None`. Values are decoded from storage; there is no object identity guarantee, and a tuple is read back as a list.

A successful resolver returns its original Python result; a later cache hit decodes JSON. For example, a freshly resolved tuple containing a date can later be read as a list containing an ISO string. Overlapping `rememberOnce` callers can also share the same original result object. Return stable JSON-shaped data and avoid relying on identity or mutating a shared result.

The `Any` annotation does not promise preservation of arbitrary Python objects or classes. Unsupported values can raise serialization errors. The separate enriched `Serializer` helper is not automatically applied to repository values.

### Lifetime in seconds

`set`, `setMany`, `add`, and `replace` default to `ttl=None`. `remember` requires its `ttl` argument, which can also be `None`.

| TTL | Effect |
| --- | --- |
| `None` | The new write has no configured expiry. Deletion, eviction, restarts, or backend maintenance can still remove it. |
| Positive seconds | Expiry is established by the write. Reads and cache hits do not renew it. |
| `0` | Not portable: file/database entries expire immediately; memory and Memcached use no expiry. Redis `set`/`add`/`replace` send a zero-expiry command that is invalid, while Redis `setMany` writes without an expiry. |

Use `None` or a positive duration for portable code. There is no common TTL range validator. Fractional seconds work with memory, file, database, and Redis; Memcached requires integer expiry values. Redis converts fractional seconds to integer milliseconds.

Overwriting with `set(..., ttl=None)` or `replace(..., ttl=None)` removes an earlier expiry. A `rememberForever` hit leaves the existing entry and its original TTL untouched.

## Reading and writing

All signatures below describe `CacheRepository` methods with `self` omitted. Asynchronous methods require `await`. Backend/network/serialization errors can propagate unless a section identifies a specific return or suppression.

<a id="repository-get"></a>

### `get`: retrieve a value

```text
async get(key: str) -> Any
```

`key` is required. Returns the decoded value, or `None` for a miss or expired entry. There is no `default=` parameter. A stored JSON null also reads as `None`; do not use truthiness to distinguish a cached `0`, `False`, or empty string from a miss.

```python
from orionis.support.facades import Cache


class DashboardCache:
    """Cache dashboard values and batches."""

    async def total(self) -> int:
        """Read the cached dashboard total.

        Returns
        -------
        int
            Result of the stated cache operation.
        """
        value = await Cache.get("dashboard:total")
        return value if value is not None else 0
```

<a id="repository-set"></a>

### `set`: store or overwrite

```text
async set(key: str, value: Any, ttl: float | None = None) -> bool
```

Stores `value` under the required `key`, replacing an existing entry and applying the new TTL. Returns the backend result converted to `bool`. A `False` result is not a successful write, even if no exception was raised.

```python
from orionis.support.facades import Cache


class DashboardCache:
    """Cache dashboard values and batches."""

    async def publish(self, total: int) -> bool:
        """Store the representation under its derived cache key.

        Parameters
        ----------
        total : int
            Identifier used by this cache operation.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        return await Cache.set("dashboard:total", total, ttl=60)
```

<a id="repository-has"></a>

### `has`: test existence

```text
async has(key: str) -> bool
```

Returns whether a live entry exists, including an entry whose value is `None`. This is a separate operation from `get` or `set`: the entry can expire or change between calls. For conditional creation, use `add` instead of `has` followed by `set`.

```python
from orionis.support.facades import Cache


class ExportCache:
    """Inspect cached export availability."""

    async def isReady(self, export_id: str) -> bool:
        """Check whether the export marker exists.

        Parameters
        ----------
        export_id : str
            Export identifier used by the readiness marker.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        return await Cache.has(f"export:{export_id}")
```

<a id="repository-delete"></a>

### `delete`: invalidate one entry

```text
async delete(key: str) -> bool
```

Returns `True` if an entry was removed and `False` when none was removed. The operation applies the repository prefix. A cached value of `None` can still be deleted successfully.

```python
from orionis.support.facades import Cache


class ProfileCache:
    """Invalidate one cached profile."""

    async def invalidate(self, user_id: int) -> bool:
        """Delete the derived representation's cache entry.

        Parameters
        ----------
        user_id : int
            Identifier used by this cache operation.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        return await Cache.delete(f"profile:{user_id}")
```

### Batch operations

<a id="repository-getmany"></a>

#### `getMany`: retrieve several keys

```text
async getMany(keys: list[str]) -> dict[str, Any]
```

The required list contains unprefixed names. Returns a dictionary with those names and their decoded values; misses are `None`. Duplicate requested names collapse to one dictionary entry. A custom backend returning a different number of results triggers `ValueError` because the mapping uses strict pairing.

```python
from orionis.support.facades import Cache


class DashboardCache:
    """Cache dashboard values and batches."""

    async def read(self) -> dict[str, object]:
        """Read the representation using its documented cache policy.

        Returns
        -------
        dict[str, object]
            Result of the stated cache operation.
        """
        return await Cache.getMany(["dashboard:users", "dashboard:orders"])
```

<a id="repository-setmany"></a>

#### `setMany`: write a mapping

```text
async setMany(values: dict[str, Any], ttl: float | None = None) -> bool
```

`values` maps unprefixed keys to values. One TTL applies to the entire request. Returns the backend result converted to `bool`. A failure can leave earlier writes in place. For the [database backend](/en/cache/api-reference#backend-multiset), use an explicit transaction on the same connection if every write must roll back together. Batch reads likewise do not promise a consistent snapshot across stores.

```python
from orionis.support.facades import Cache


class DashboardCache:
    """Cache dashboard values and batches."""

    async def publish(self, users: int, orders: int) -> bool:
        """Store the representation under its derived cache key.

        Parameters
        ----------
        users : int
            Identifier used by this cache operation.
        orders : int
            Identifier used by this cache operation.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        return await Cache.setMany(
            {"dashboard:users": users, "dashboard:orders": orders},
            ttl=30,
        )
```

## Generate a value only when needed

<a id="repository-remember"></a>

### `remember`: cache-aside

```text
async remember(key: str, ttl: float | None, resolver: Callable) -> Any
```

All three arguments are required. `resolver` must be a callable receiving no arguments. On a hit, the cached value is returned without calling it or refreshing the TTL. On a miss:

1. Invoke `resolver()`.
2. Await its result when it is awaitable.
3. Store that result using the supplied TTL.
4. Return the computed value.

Pass the callable, not the result of calling it. A synchronous resolver runs directly on the event loop; use asynchronous I/O or explicitly offload blocking work.

```python
from orionis.support.facades import Cache


class PriceCache:
    """Cache calculated quotes using all pricing inputs."""

    async def quote(self, product_id: int, amount: int, unit_price: float) -> dict[str, object]:
        """Cache the calculated quote for the supplied inputs.

        Parameters
        ----------
        product_id : int
            Product identifier included in the quote key.
        amount : int
            Quantity used by the calculation.
        unit_price : float
            Unit price used by this synthetic calculation.

        Returns
        -------
        dict[str, object]
            Result of the stated cache operation.
        """
        key = f"quote:{product_id}:{amount}:{unit_price}"

        def calculate() -> dict[str, object]:
            """Compute the value supplied by this resolver.

            Returns
            -------
            dict[str, object]
                Result of the stated cache operation.
            """
            return {"total": round(amount * unit_price, 2)}

        return await Cache.remember(key, 30, calculate)
```

An async resolver follows the same API; this service receives an actual application function rather than depending on an undeclared example model:

```python
from collections.abc import Awaitable, Callable

from orionis.support.facades import Cache


class ReportCache:
    """Cache report representations through the selected repository."""

    async def read(
        self,
        report_id: str,
        load_report: Callable[[str], Awaitable[dict[str, object]]],
    ) -> dict[str, object]:
        """Read the representation using its documented cache policy.

        Parameters
        ----------
        report_id : str
            Report identifier included in the cache key.
        load_report : Callable[[str], Awaitable[dict[str, object]]]
            Asynchronous source reader called only on a cache miss.

        Returns
        -------
        dict[str, object]
            Result of the stated cache operation.
        """
        async def resolve() -> dict[str, object]:
            """Load the source value for this cache miss.

            Returns
            -------
            dict[str, object]
                Result of the stated cache operation.
            """
            return await load_report(report_id)

        return await Cache.remember(f"report:{report_id}", 60, resolve)
```

There is no automatic coalescing of concurrent misses. Several requests can compute and overwrite the same key. See [locks](/en/cache/locks) for the available coordination mechanisms and their backend-specific limits.

A resolver exception propagates before the write. A backend exception also propagates. The method awaits `set` but does not inspect its boolean result: if the backend reports `False` without raising, `remember` still returns the freshly computed value.

<a id="repository-rememberonce"></a>

## Share concurrent misses with rememberOnce

Available on `Cache`, `ICacheManager` and repositories:

```text
async rememberOnce(key: str, ttl: float | None, resolver: Callable,
                   *, wait_timeout: float = 10, lease: float | None = None) -> Any
```

Use a zero-argument synchronous or asynchronous resolver. Overlapping calls sharing the same backend instance, prefixed key and event loop share one successful result, including `None`. Later calls read the stored value with the backend's normal TTL and serialization. Existing `remember()` and `rememberForever()` remain available without this local coordination.

```python
from orionis.cache.contracts import ICacheManager


async def cached_total(cache: ICacheManager) -> int:
    """Resolve the dashboard total through the injected manager.

    Parameters
    ----------
    cache : ICacheManager
        Application-managed cache dependency supplied by the container.

    Returns
    -------
    int
        Result of the stated cache operation.
    """
    async def calculate() -> int:
        """Compute the value supplied by this resolver.

        Returns
        -------
        int
            Result of the stated cache operation.
        """
        return 42

    return await cache.rememberOnce(
        "dashboard:total", 60, calculate, wait_timeout=5,
    )
```

The example accepts an injected cache manager inside a booted application; replace `calculate()` with the application's query. On a resolver error or cancellation, ownership is released and another caller can retry. Recursively resolving the same key raises `RuntimeError` instead of waiting on itself.

`wait_timeout` must be finite and positive. It bounds each local admission phase and, when used, Redis admission and lease cleanup; it is **not a deadline for the resolver or ordinary cache I/O**. Waiting past that budget raises `TimeoutError`. Local admission means obtaining the per-key coalescing slot. With `lease` on a non-Redis backend, lock admission retains that backend's semantics: file uses `lease` as its acquisition timeout, database uses it as both the wait budget and ownership lifetime, and Memory/Memcached retain their lease-based RedLock behavior. `wait_timeout` does not replace those non-Redis lock settings.

`lease=seconds` optionally acquires the backend lock and rechecks storage before resolving. The lease must be finite and positive. Redis uses owner-checked release; other drivers retain their own lock guarantees. Lease expiry can permit overlapping work, and file/memory business locks remain process-local. Use idempotent resolvers for side effects: this API does not guarantee exactly-once execution. See [lock scope](/en/cache/locks).

<a id="repository-rememberforever"></a>

### `rememberForever`: resolve without a new expiry

```text
async rememberForever(key: str, resolver: Callable) -> Any
```

Equivalent to `remember(key, None, resolver)`, including callable handling, errors, and concurrency limits. The name means a miss is stored without an expiry; it does not guarantee permanent storage or remove an existing hit's TTL.

```python
from orionis.support.facades import Cache


class NavigationCache:
    """Cache a derived navigation list."""

    async def items(self) -> list[dict[str, object]]:
        """Cache the synthetic navigation items.

        Returns
        -------
        list[dict[str, object]]
            Result of the stated cache operation.
        """
        return await Cache.rememberForever(
            "navigation:public:v1",
            lambda: [{"label": "Home", "url": "/"}],
        )
```

### Cache a missing result portably

All configured Orionis stores preserve a cached JSON `None` as a cache hit. `remember()`, `rememberOnce()`, and `rememberForever()` reuse it without running the resolver again. `pull()` returns `None` and deletes the live entry. `get()` alone still returns `None` both for a miss and a stored null; `has()` checks existence in a separate operation.

For custom backends, preserve the distinction between missing data and serialized null. An application envelope can also carry explicit lookup status or other metadata:

```python
from collections.abc import Awaitable, Callable

from orionis.support.facades import Cache


class CustomerLookupCache:
    """Cache positive and negative customer lookups."""

    async def find(
        self,
        customer_id: int,
        lookup: Callable[[int], Awaitable[dict[str, object] | None]],
    ) -> dict[str, object] | None:
        """Cache the customer lookup with an explicit found marker.

        Parameters
        ----------
        customer_id : int
            Customer identifier included in the lookup key.
        lookup : Callable[[int], Awaitable[dict[str, object] | None]]
            Asynchronous source reader returning a customer or None.

        Returns
        -------
        dict[str, object] | None
            Result of the stated cache operation.
        """
        async def resolve() -> dict[str, object]:
            """Load the source value for this cache miss.

            Returns
            -------
            dict[str, object]
                Result of the stated cache operation.
            """
            customer = await lookup(customer_id)
            return {"found": customer is not None, "value": customer}

        result = await Cache.remember(f"customer:{customer_id}", 60, resolve)
        return result["value"] if result["found"] else None
```

The dictionary itself is never `None`, so a negative lookup does not repeatedly call the source during its TTL.

## Conditional writes and read-then-delete

<a id="repository-add"></a>

### `add`: create only when absent

```text
async add(key: str, value: Any, ttl: float | None = None) -> bool
```

Uses the backend's conditional-add primitive instead of a separate existence check. Returns `True` if the backend call completes; returns `False` when that call raises `ValueError`, conventionally because a live key already exists. The repository catches all `ValueError` instances from this call; other exceptions propagate. It does not inspect a custom backend's returned boolean.

```python
from orionis.support.facades import Cache


class NotificationCache:
    """Remember recently seen notification identifiers."""

    async def markSeen(self, notification_id: str) -> bool:
        """Create a notification marker only when absent.

        Parameters
        ----------
        notification_id : str
            Notification identifier used by the temporary marker.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        return await Cache.add(f"notification:seen:{notification_id}", True, ttl=300)
```

A conflict on an existing key leaves its value unchanged. Atomic insertion still depends on the selected backend; it is not an exactly-once guarantee for a following email, database write, or other side effect.

<a id="repository-replace"></a>

### `replace`: update only a live entry

```text
async replace(key: str, value: Any, ttl: float | None = None) -> bool
```

Returns `True` when an existing entry accepts the replacement, or `False` when it is absent or the optimistic comparison loses a race. The new TTL replaces the previous expiry. It does not create a missing key.

**This method belongs to `CacheRepository`; `CacheManager` has no `replace` proxy.** Obtain a repository explicitly:

```python
from orionis.support.facades import Cache


class ReportCache:
    """Cache report representations through the selected repository."""

    async def updateExisting(self, report_id: str, report: dict[str, object]) -> bool:
        """Replace the report only while its cached entry is live.

        Parameters
        ----------
        report_id : str
            Report identifier included in the cache key.
        report : dict[str, object]
            Identifier used by this cache operation.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        repository = (await Cache.resolve()).store()
        return await repository.replace(f"report:{report_id}", report, ttl=60)
```

The repository uses a backend-provided `replace` when present. Otherwise, aiocache backends use `OptimisticLock` and a compare-and-set operation; a detected modification returns `False`. This protects the write operation, not an earlier read performed separately by application code. A custom backend without either mechanism raises `CacheStoreException`. Other backend or serialization errors propagate.

<a id="repository-pull"></a>

### `pull`: read, then remove

```text
async pull(key: str) -> Any
```

Returns the cached value, or `None` when absent. A hit is read first and then deleted; a miss skips deletion. The two steps are separate operations. Concurrent readers can receive the same value, and an intervening writer's value can be deleted. Do not use `pull` as an exclusive job claim or payment-consumption primitive. A stored `None` is a hit and is deleted.

```python
from orionis.support.facades import Cache


class DraftPreviewCache:
    """Read and remove cached draft previews."""

    async def take(self, preview_id: str) -> dict[str, object] | None:
        """Read and delete the draft preview through separate operations.

        Parameters
        ----------
        preview_id : str
            Identifier used by this cache operation.

        Returns
        -------
        dict[str, object] | None
            Result of the stated cache operation.
        """
        return await Cache.pull(f"draft-preview:{preview_id}")
```

If deletion raises, the exception propagates instead of returning the read value.

## Counters

<a id="repository-increment"></a>

### `increment`: add an integer delta

```text
async increment(key: str, amount: int = 1) -> int
```

`key` is required; `amount` defaults to `1`. Native implementations initialize an absent counter from the delta and preserve an existing counter's TTL. There is no TTL parameter. To start with an expiry, conditionally create an integer first:

```python
from orionis.support.facades import Cache


class DownloadCounter:
    """Count disposable download events in the cache."""

    async def record(self, day: str) -> int:
        """Increment the disposable download counter.

        Parameters
        ----------
        day : str
            Identifier used by this cache operation.

        Returns
        -------
        int
            Result of the stated cache operation.
        """
        key = f"downloads:{day}"
        await Cache.add(key, 0, ttl=86400)
        return await Cache.increment(key)
```

The initialization and increment are separate operations; a deletion or expiry between them can create a new counter without an expiry. Use integer values, rather than JSON strings containing digits, for consistent behavior.

<a id="repository-decrement"></a>

### `decrement`: subtract an integer delta

```text
async decrement(key: str, amount: int = 1) -> int
```

Delegates to the same backend increment primitive with `-amount`. Negative amounts reverse the operation; the repository does not validate the sign. An absent key is initialized from the negative delta when the backend supports it.

```python
from orionis.support.facades import Cache


class RetryBudgetCache:
    """Track a disposable retry counter."""

    async def consume(self, job_id: str) -> int:
        """Decrement the disposable retry budget.

        Parameters
        ----------
        job_id : str
            Identifier used by this cache operation.

        Returns
        -------
        int
            Result of the stated cache operation.
        """
        key = f"retry-budget:{job_id}"
        await Cache.add(key, 5, ttl=300)
        return await Cache.decrement(key, 1)
```

### Counter boundaries by backend

| Backend | Relevant behavior |
| --- | --- |
| memory | Updates the in-process backend instance. It does not coordinate separate processes or separate memory backends. |
| file | Serializes a counter's read/modify/write with backend file locks. An existing expiry is preserved. |
| database | Uses conditional SQL updates and retries competing writes up to 25 times; exhausted contention raises `QueryException`. |
| Redis | Delegates to the native integer increment command. Nonnumeric stored values are rejected. |
| Memcached | Uses native increment/decrement for existing entries. Missing initialization is a separate write, and the adapter returns the delta when the SDK result is zero. |

In the current Memcached adapter, a decrement reaching zero can return `-amount` instead of the stored zero; a zero-valued increment result similarly falls back to `amount`. Read the stored value if that boundary matters, and do not make durable accounting depend on these cache return values.

Invalid counter values can raise backend errors, `TypeError`, or `ValueError`; coercion and numeric bounds are backend-specific. Cache counters do not participate automatically in the transaction that updates the source database.

<a id="repository-clear"></a>

## `clear`: flush a backend

```text
async clear() -> bool
```

Takes no arguments and returns the backend result converted to `bool`. **It does not apply the repository prefix.** Prefixes in other repositories do not protect their entries from this operation.

| Store | Scope of `clear` |
| --- | --- |
| memory | All entries in that backend instance. |
| file | Cache entry files in the configured directory, including entries from other prefixes. |
| database | Entries in the configured cache table; not the separate lock table. |
| Redis | `FLUSHDB` for the selected Redis database. |
| Memcached | `flush_all` for the selected service. |

Use this deliberately during maintenance; use `delete` for specific invalidation.

```python
from orionis.support.facades import Cache


class CacheMaintenance:
    """Demonstrate explicit store-wide maintenance."""

    async def resetMemoryStore(self) -> bool:
        """Clear the selected memory backend.

        Returns
        -------
        bool
            Result of the stated cache operation.
        """
        repository = (await Cache.resolve()).store("memory")
        return await repository.clear()
```

<a id="repository-lock"></a>

## `lock`: construct a coordination context

```text
lock(key: str, timeout: float | None = None) -> CacheLock
```

This factory is synchronous: do not `await repository.lock(...)`. It applies the prefix and returns an asynchronous context manager. `key` is required; `timeout` defaults to `None`. Its meaning and locking guarantees depend on the backend; the default is not a universal guarantee of an unlimited exclusive lock.

```python
from orionis.support.facades import Cache


class SummaryCache:
    """Coordinate rebuilding of one cached summary."""

    async def read(self) -> dict[str, object]:
        """Read the representation using its documented cache policy.

        Returns
        -------
        dict[str, object]
            Result of the stated cache operation.
        """
        repository = (await Cache.resolve()).store()
        async with repository.lock("summary:build", timeout=5):
            return await repository.remember(
                "summary:value",
                30,
                lambda: {"total": 42},
            )
```

See [locks and concurrent regeneration](/en/cache/locks) before using this to coordinate expensive work across requests or processes.

## Default-store proxies

`CacheManager` delegates its fourteen asynchronous value operations to the default store. Its synchronous `lock(key: str, timeout: float | None = None) -> CacheLock` factory returns an asynchronous context manager.

The [complete proxy map](/en/cache/manager-and-injection#manager-proxies) lists every manager signature and links to the corresponding operation here. A proxy does not add retries, fallback, or a transaction.

For the synchronous lock factory through the facade, use `manager = await Cache.resolve()` followed by `manager.lock(...)`. The asynchronous operations can be awaited directly through `Cache`.

For conditional replacement, call `await cache.store().replace(key, value, ttl)`. Both manager and repository contracts declare `lock()`. See the [contract reference](/en/cache/api-reference).

## Errors, concurrency, and invalidation

- There is no automatic cache-to-database transaction or model-event invalidation. Coordinate persistent writes and invalidation in your service.
- A `has/get/set` sequence, `pull`, `remember`, and a batch write do not become one atomic operation by being called from the same coroutine.
- `add` catches backend `ValueError`; `replace` converts optimistic conflicts to `False`. Other errors generally propagate. File reads can treat unreadable or malformed entries as misses; the database backend decodes invalid cached JSON as `None`. That database row still exists: `has` can return `True` and `remember` can reuse the decoded `None` until expiry or deletion.
- Backend availability, serialization, and counter errors do not trigger an automatic switch to another store. Decide which read failures can be regenerated from the source and which writes must fail the request.
- A `False` write result is distinct from an exception. `remember` returns its computed value even when `set` reports `False`; it does not certify that another request can read the value afterward.

Continue with [configuration and stores](/en/cache/stores-and-drivers), [locks](/en/cache/locks), or the [cache overview](/en/cache).

<a id="run-a-complete-isolated-exercise"></a>

## Optional check: Run a complete isolated exercise

From your existing application root, add this complete module as `app/console/commands/cache_values_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis cache:values-demo`. The command receives services from the active container; it neither starts nor closes another application. Application-store keys use UUIDs and are deleted individually; low-level checks calling `clear()` own separate backends and files.

```python
# ruff: noqa: S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

import asyncio
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from orionis.cache import CacheRepository
from orionis.cache.contracts import ICacheManager
from orionis.cache.stores.file import FileCacheBackend
from orionis.cache.stores.memory import build
from orionis.console.base import BaseCommand
import contextlib


async def verify_values(cache: CacheRepository, peer: CacheRepository) -> None:
    """Check JSON values, nulls, expiry and store-wide clearing.

    Parameters
    ----------
    cache : CacheRepository
        Repository with its own prefix on an example-owned backend.
    peer : CacheRepository
        Different prefix on the same backend, used to demonstrate clear scope.

    Returns
    -------
    None
        Assert the documented operations and leave the owned backend empty.
    """
    assert await cache.get("missing") is None
    assert not await cache.has("missing")
    assert await cache.setMany({"report": (date(2026, 1, 1), 4), "empty": None}, ttl=30)
    assert await cache.getMany(["report", "empty", "missing"]) == {
        "report": ["2026-01-01", 4],
        "empty": None,
        "missing": None,
    }
    assert await cache.has("empty")
    assert await cache.remember("empty", 30, lambda: "must not run") is None
    assert await cache.add("ticket", "ready", ttl=30)
    assert not await cache.add("ticket", "duplicate", ttl=30)
    assert await cache.replace("ticket", "claimed", ttl=30)
    assert not await cache.replace("absent", "value", ttl=30)
    assert await cache.pull("ticket") == "claimed"
    assert not await cache.has("ticket")
    assert await cache.increment("hits") == 1
    assert await cache.decrement("hits", 2) == -1
    await cache.set("short", "expires", ttl=0.02)
    await cache.set("retained", "old", ttl=0.02)
    await cache.set("retained", "new", ttl=None)
    await asyncio.sleep(0.05)
    assert await cache.get("short") is None
    assert await cache.get("retained") == "new"
    await peer.set("separate-prefix", "also removed")
    assert await cache.clear()
    assert await peer.get("separate-prefix") is None


async def verify_coalescing() -> None:  # noqa: C901, PLR0915
    """Share one resolver result and recover from cancellation and failure.

    Returns
    -------
    None
        Assert concurrency behavior using one owned memory backend and loop.
    """
    backend = build()
    first = CacheRepository(backend, prefix="coalescing")
    second = CacheRepository(backend, prefix="coalescing")
    count = 20
    calls = 0
    callers = 0
    arrived = asyncio.Event()

    async def resolve() -> None:
        """Wait for all callers and produce a cacheable null result.

        Returns
        -------
        None
            Cache the negative lookup rather than treating it as a miss.
        """
        nonlocal calls
        calls += 1
        await arrived.wait()

    async def request(index: int) -> object:
        """Announce a caller before requesting the shared result.

        Parameters
        ----------
        index : int
            Index selecting either wrapper around the same backend.

        Returns
        -------
        object
            Shared null result from the coordinated lookup.
        """
        nonlocal callers
        callers += 1
        if callers == count:
            arrived.set()
        repository = first if index % 2 else second
        return await repository.rememberOnce("banner", 30, resolve, wait_timeout=2)

    async def reject() -> str:
        """Raise the deliberate resolver failure.

        Returns
        -------
        str
            Never return a value.

        Raises
        ------
        ValueError
            Signal that a later caller must be allowed to retry.
        """
        message = "source unavailable"
        raise ValueError(message)

    entered = asyncio.Event()
    release = asyncio.Event()

    async def blocked() -> str:
        """Hold one resolution until released or cancelled.

        Returns
        -------
        str
            Value produced after the external event permits completion.
        """
        entered.set()
        await release.wait()
        return "finished"

    async def recursive() -> object:
        """Attempt the same active key to demonstrate recursion rejection.

        Returns
        -------
        object
            Never return because same-key recursion raises RuntimeError.
        """
        return await first.rememberOnce("recursive", 30, lambda: "nested")

    owner: asyncio.Task[object] | None = None
    try:
        results = await asyncio.wait_for(
            asyncio.gather(*(request(i) for i in range(count))),
            5,
        )
        assert results == [None] * count
        assert calls == 1
        assert await first.has("banner")
        assert await first.rememberOnce("banner", 30, lambda: "not used") is None
        try:
            await first.rememberOnce("failure", 30, reject)
        except ValueError:
            pass
        else:
            message = "Resolver errors must propagate"
            raise AssertionError(message)
        assert await first.rememberOnce("failure", 30, lambda: "retry") == "retry"
        owner = asyncio.create_task(first.rememberOnce("waiting", 30, blocked))
        await asyncio.wait_for(entered.wait(), 2)
        try:
            await first.rememberOnce("waiting", 30, lambda: "waiter", wait_timeout=0.02)
        except TimeoutError:
            pass
        else:
            message = "Admission must time out while the owner is blocked"
            raise AssertionError(message)
        owner.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await owner
        assert (
            await first.rememberOnce("waiting", 30, lambda: "after cancellation")
            == "after cancellation"
        )
        try:
            await first.rememberOnce("recursive", 30, recursive)
        except RuntimeError:
            pass
        else:
            message = "Same-key recursive resolution must fail"
            raise AssertionError(message)
        print(
            "coalescing: 20 callers, one null resolver, timeout, "
            "cancellation and retry: OK",
        )
    finally:
        if owner is not None and (not owner.done()):
            owner.cancel()
            await asyncio.gather(owner, return_exceptions=True)
        await backend.close()


class CacheValuesDemoCommand(BaseCommand):
    """Inspect application values and isolated backend boundaries."""

    signature: str = "cache:values-demo"
    description: str = "Inspect application values and isolated backend boundaries."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:
        """Inspect application values and isolated backend boundaries.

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
            await verify_values(
                CacheRepository(memory, "docs"),
                CacheRepository(memory, "peer"),
            )
            print(
                "memory: values, null, JSON, TTL, batches, counters and clear "
                "scope: OK",
            )
        finally:
            await memory.close()
        with TemporaryDirectory(prefix="orionis-cache-values-") as directory:
            backend = FileCacheBackend(Path(directory))
            await verify_values(
                CacheRepository(backend, "docs"),
                CacheRepository(backend, "peer"),
            )
            print(
                "file: values, null, JSON, TTL, batches, counters and clear scope: OK",
            )
        await verify_coalescing()
        return 0
```

Run `uv run orionis cache:values-demo`. It should exit with code zero and print the checks described in its code. The command uses the existing startup. Temporary directories contain only low-level resource fixtures and exit after their awaited operations complete; they do not contain another Orionis project.
