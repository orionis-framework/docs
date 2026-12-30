---
title: "Locks and concurrency"
description: "Coordinate cache rebuilding and understand waiting, leases, owners, and backend differences."
editUrl: true
lastUpdated: false
---

A cache lock coordinates consumers using the same key, store, and prefix. Its scope depends on the backend: `file` coordinates tasks within one event loop; others use leases or database rows with different guarantees. It does not turn a cache sequence into a business transaction.

See [stores](/en/cache/stores-and-drivers) and [configuration](/en/cache/configuration) to choose a backend. This page explains actual lock behavior and how to reduce duplicate rebuilding.

## Obtain a lock

<a id="lock-construction"></a>
Concrete implementations expose these signatures:

```text
CacheManager.lock(key: str, timeout: float | None = None) -> CacheLock
CacheRepository.lock(key: str, timeout: float | None = None) -> CacheLock
CacheLock(backend: Any, key: str, timeout: float | None = None) -> None
```

`CacheManager.lock()` uses the default store. `CacheRepository.lock()` uses the selected store and prepends the repository key prefix. Both construct an object synchronously: **they do not acquire yet**. The `CacheLock` constructor takes an internal backend; normally you do not need to construct it directly.

Resolve the manager before obtaining a synchronous repository: `cache = await Cache.resolve()`, followed by `cache.store("file")`. This also works when the deferred provider has not resolved yet. Do not chain `Cache.store(...).lock(...)` on the assumption that the facade is already pinned. See [manager and injection](/en/cache/manager-and-injection).

Acquire and release the lock with `async with`. Both `ICacheManager` and `ICacheRepository` expose this factory.

```python
from orionis.cache.locks.lock import CacheLock
from orionis.cache.stores.memory import build


async def test_lock():
    backend = build()
    async with CacheLock(backend, key="test:counter", timeout=5):
        await backend.set("test:counter", 1)
        return await backend.get("test:counter")
```

<a id="lock-context"></a>
### Enter and leave the context

```text
async __aenter__() -> Self
async __aexit__(
    exc_type: type[BaseException] | None,
    exc_val: BaseException | None,
    exc_tb: types.TracebackType | None,
) -> None
```

`async with repository.lock(key, timeout=...) as acquired` returns the same `CacheLock` instance, not a boolean confirming distributed ownership. The block begins when its backend acquisition strategy finishes. Exit releases according to that strategy, including after an exception, without suppressing it. An entry failure prevents the block from running and does not invoke its `__aexit__()`.

### Update a value under a file lock

This controller coordinates tasks within the same event loop and cache directory. Its read/write sequence shares an application lock; other writers must use the same key to participate:

```python
from orionis.http import JSONResponse
from orionis.support.facades import Cache


class RefreshCounterController:
    """Update a synthetic counter through a local file lock."""

    async def refresh(self) -> JSONResponse:
        """Update the synthetic refresh counter under a file-store lock.

        Returns
        -------
        JSONResponse
            Result of the stated cache operation.
        """
        cache = await Cache.resolve()
        repository = cache.store("file")
        try:
            async with repository.lock("reports:refresh-counter", timeout=2.0):
                current = await repository.get("reports:refresh-count")
                updated = int(current or 0) + 1
                await repository.set("reports:refresh-count", updated, ttl=60)
                return JSONResponse({"refreshes": updated})
        except TimeoutError:
            return JSONResponse(
                {"error": "Refresh is busy; retry later"},
                status_code=503,
                headers={"Retry-After": "2"},
            )
```

Save it in `app/http/controllers/refresh_counter_controller.py` and add this registration to `routes/api.py`, preserving existing routes:

```python
"""Register the synthetic cache-counter action."""

from app.http.controllers.refresh_counter_controller import RefreshCounterController
from orionis.support.facades import Route


Route.post("/api/demo/cache/refresh-counter", [RefreshCounterController, "refresh"])
```

For an optional HTTP check, send `curl -X POST http://127.0.0.1:8000/api/demo/cache/refresh-counter` to your current application server. Adapt the illustrative origin, authentication and middleware to that application. The first response has `refreshes=1`; subsequent calls increment the synthetic counter until its TTL expires. All workers must share the intended coordination scope; the file application lock does not coordinate separate event loops or processes.

 The `except` handles a `TimeoutError` from the entire context; if you introduce operations with their own timeouts inside the block, distinguish those failures when they require another response. A lock does not roll back `set()` if a later operation fails.

<a id="lock-timeouts"></a>
## What timeout means for each backend

A **waiting deadline** limits how long a consumer waits to enter. A **lease** limits an owner's reservation; after expiry, its code can continue while another consumer enters. This API uses one `timeout` argument and does not expose these controls separately.

| Store | Implementation and scope | `timeout=None` | Positive `timeout` |
| --- | --- | --- | --- |
| `file` | `asyncio.Lock` per event loop, canonical directory, and prefixed key. | Waits without a deadline; no automatic lease. | Limits `acquire` waiting, not block duration. |
| `database` | Row with unique key, owner, and expiry in the configured table. | Waits without a deadline, with a 10-second lease. | Both waiting deadline and lease after acquisition. |
| `memory` | `aiocache.RedLock` over the process's cache instance. | 10-second lease. | Lease and local-event waiting; contention expiry does not raise an error. |
| `redis` | `aiocache.RedLock` over one Redis instance. | 10-second lease. | The same RedLock strategy; not strict resource exclusion. |
| `memcached` | `aiocache.RedLock` releasing without atomic owner comparison. | 10-second lease. | The same RedLock strategy; use whole seconds accepted by its client. |

Use a strictly positive value or `None`. No shared validation normalizes all values: `0` does not portably mean “attempt without waiting.” File can raise `TimeoutError` even when free; database makes one attempt with a 10-second lease before checking its deadline; RedLock substitutes 10 seconds for `0`. Negative values also lack uniform useful meaning.

The Memcached client can reject a `float` expiration; use `timeout=5` rather than `5.0`. Redis converts floating leases into milliseconds; avoid values so small that they become zero. These timings are independent of cached-data TTL and client network-operation timeouts.

<a id="lock-file"></a>
### File: application-lock scope

Objects addressing the same resolved directory, key, and event loop share an `asyncio.Lock`. Different directories or event loops do not share that lock. The registry uses weak references so unused locks do not accumulate.

The file backend also uses internal `FileLock` objects for certain atomic file mutations. Those can coordinate processes during one operation, but **do not extend** `repository.lock()` to protect an entire block across workers. Keep these two levels distinct.

<a id="lock-database"></a>
### Database: owner and expiry

```text
async acquireLock(key: str, owner: str, lease: float) -> bool
async releaseLock(key: str, owner: str) -> None
```

Acquisition generates a UUID token and calls `DatabaseCacheBackend.acquireLock(key, owner, lease)`. The backend tries inserting a row; an existing row may be updated only if self-owned or expired. It returns `True` when acquired and `False` when still occupied. `CacheLock` retries every 0.05 seconds until success or detection of deadline expiry; it guarantees neither FIFO order nor an exact waiting bound excluding I/O time.

The lease uses the acquiring process's `time.time()`. Sharing the connection, table, and key can coordinate consumers across processes while the lease is valid; account for their clocks and operation duration. The lease does not renew automatically. The backend requires enforced unique constraints and rejects connections without them, such as Redshift.

`releaseLock(key: str, owner: str) -> None` deletes a row only while it still belongs to that owner. If a lease expired and another consumer acquired it, the first consumer's exit cannot remove the second reservation. The public object does not expose its token; do not transfer ownership through private attributes.

Both backend primitives are asynchronous. After an INSERT `QueryException`, acquisition attempts an UPDATE of a row owned by the caller or already expired. If no row changes, it checks whether a competing row exists: contention returns `False`, while an absent row re-raises the insertion error. Update, release, and connection errors can propagate. The lock row does not coordinate your business transaction.

Use a different owner token for each attempt.

```python
from orionis.cache.stores.database import DatabaseCacheBackend


async def refresh_status(backend: DatabaseCacheBackend, owner: str):
    if not await backend.acquireLock("status", owner, lease=10):
        return False
    try:
        return await backend.set("status", "ready", ttl=60)
    finally:
        await backend.releaseLock("status", owner)
```

<a id="lock-redlock"></a>
### Memory, Redis, and Memcached: RedLock behavior

The installed `aiocache.RedLock` implementation tries adding a `-lock` suffixed key, random token, and lease. If occupied, it waits for a **process-local** event. It does not retry key acquisition after that wait.

Verified consequences:

- Lease/wait expiry can admit all waiting consumers simultaneously without reacquisition. This contention timeout is absorbed instead of becoming `TimeoutError` in your controller.
- If an occupied key has no local event—for example, another process created it—waiting can finish immediately. A remote backend does not make this strict distributed exclusion.
- Memory coordinates only that instance/process. Redis atomically checks the owner token before deleting a lock; this protects release, but does not change the entry behavior above.
- Memcached deletes without atomically comparing the token; an exiting consumer can remove another owner's reservation. Do not use it where correctness requires exclusive ownership.

For Memory, Orionis prepends the backend instance identity before constructing RedLock, so separate memory backends do not collide merely because their repository key matches. For Redis and Memcached, RedLock's process-local event registry still uses the final key without distinguishing independent clients. Give independent remote clients/stores distinct namespaces and lock names: identical final keys can interfere with release and propagate `KeyError`.

This strategy reduces duplicate work when occasional recomputation is acceptable; it does not guarantee payments, record uniqueness, or other invariants. Enforce such invariants with appropriate database constraints and transactions.

## Avoid duplicate rebuilding with a double check

`remember()` alone reads, computes, and stores without calling `lock()`. Simultaneous misses can execute the resolver twice. Check first to avoid locking a cache hit; **inside** the context, call `remember()` to check again before rebuilding.

This controller summarizes local-disk files. It caches a dictionary, so the outer `None` is a valid miss indicator for this use case:

```python
from orionis.http import JSONResponse
from orionis.support.facades import Cache, Storage


class DocumentSummaryController:
    """Cache a generated summary of local documents."""

    async def show(self) -> JSONResponse:
        """Return the cached local-document summary.

        Returns
        -------
        JSONResponse
            Result of the stated cache operation.
        """
        cache = await Cache.resolve()
        repository = cache.store("file")
        key = "documents:summary"
        cached = await repository.get(key)
        if cached is not None:
            return JSONResponse(cached)

        try:
            async with repository.lock("documents:summary:build", timeout=3.0):
                value = await repository.remember(key, 60, self._build)
                return JSONResponse(value)
        except TimeoutError:
            return JSONResponse({"error": "Summary is being rebuilt"}, status_code=503)

    async def _build(self) -> dict[str, int]:
        """Summarize the example document directory through Storage.

        Returns
        -------
        dict[str, int]
            Result of the stated cache operation.
        """
        storage = await Storage.resolve()
        files = await storage.disk("local").directory("documents").allFiles()
        return {"files": len(files), "bytes": sum([await file.size() for file in files])}
```

`remember()` distinguishes a cached `None` from a missing key in all configured Orionis stores, including the aiocache-backed stores. The outer `get()` cannot make that distinction, which is harmless for this dictionary example. A synchronous resolver runs directly; use an asynchronous resolver for I/O or move blocking work to a worker thread.

```mermaid
flowchart TD
    accTitle: Rebuilding cache with a double check
    A["Read value"] --> B{"Hit?"}
    B -->|Yes| C["Return value"]
    B -->|No| D["Enter rebuild lock"]
    D --> E["remember(): second read"]
    E --> F{"Did another consumer store it?"}
    F -->|Yes| G["Return existing value"]
    F -->|No| H["Run resolver and store with TTL"]
    G --> I["Exit context"]
    H --> I
    I --> J["Release according to backend"]
```

This combination retains its backend's guarantees: file coordinates only the corresponding event loop, and lease expiry does not prevent concurrent resolvers with RedLock/database. It does not promise exactly-once execution in every scenario.

Save the controller as `app/http/controllers/document_summary_controller.py` and add this route to `routes/api.py`:

```python
"""Register the synthetic local-document summary action."""

from app.http.controllers.document_summary_controller import DocumentSummaryController
from orionis.support.facades import Route


Route.get("/api/demo/cache/documents-summary", [DocumentSummaryController, "show"])
```

For an optional HTTP check, request `curl http://127.0.0.1:8000/api/demo/cache/documents-summary`, adapting the illustrative origin, authentication and middleware to your running application. An empty or absent `documents` directory on the configured local disk produces `{"files":0,"bytes":0}`. Files created later are reflected after expiry or explicit invalidation. Both example paths include `/api` explicitly; the route-file category does not add it. These examples do not authorize access to real application documents.

### Use dependency injection

A service can receive the real manager in its constructor and select a repository without the facade:

```python
from collections.abc import Awaitable, Callable
from orionis.cache.contracts.cache_manager import ICacheManager


class CachedSummary:
    """Coordinate an injected summary resolver through the file store."""

    def __init__(self, cache: ICacheManager) -> None:
        """Retain the injected dependency for later cache operations.

        Parameters
        ----------
        cache : ICacheManager
            Application-managed cache dependency supplied by the container.

        Returns
        -------
        None
            Result of the stated cache operation.
        """
        self.cache = cache

    async def get(self, resolver: Callable[[], Awaitable[dict[str, object]]]) -> dict[str, object]:
        """Coordinate and cache the supplied summary resolver.

        Parameters
        ----------
        resolver : Callable[[], Awaitable[dict[str, object]]]
            Zero-argument asynchronous reader for the source summary.

        Returns
        -------
        dict[str, object]
            Result of the stated cache operation.
        """
        repository = self.cache.store("file")
        async with repository.lock("summary:build", timeout=3.0):
            return await repository.remember("summary:value", 60, resolver)
```

Inject `CachedSummary` into your action and pass an awaitable resolver to `get()`.

## Exceptions, cancellation, and release

File uses `asyncio.wait_for()` when given a timeout: expiry before acquisition propagates `TimeoutError`. Database raises `TimeoutError` on detecting its deadline after a failed attempt. RedLock absorbs contention-wait expiry, but backend, validation, network, and client-operation timeout errors can still propagate.

Cancelling a task waiting for a file lock stops its wait without releasing the holder's lock. Context exit releases file ownership immediately and waits for database/RedLock release even during repeated cancellation. A cancelled database acquisition also attempts owner-checked release before propagating cancellation. Backend failures still limit successful release; remote leases remain the recovery boundary.

Do not suppress `CancelledError` and continue as though acquisition succeeded. Use one context object per participant and avoid nested acquisition of the same key: these locks provide no task reentrancy. They do not depend on destructor-based release, and process exit does not necessarily execute `__aexit__()`.

A release error propagates when the block completed normally. If the block already failed, the failure runtime observes the original error and cleanup failure while preserving the original exception. A lease does not undo work, a lock does not prevent external code writing without participation, and no context here commits or rolls back database transactions. See the [API reference](/en/cache/api-reference).

For cache-miss coordination, [`rememberOnce(..., lease=...)`](/en/cache/caching-values#repository-rememberonce) adds separate bounded admission and Redis owner-checked cleanup. Its Redis polling behavior does not change the existing `repository.lock()`/RedLock contract described above.

```python
from orionis.cache.contracts import ICacheManager


async def cached_count(cache: ICacheManager):
    return await cache.rememberOnce("reports:count", 60, lambda: 42, wait_timeout=2)
```

<a id="run-local-concurrency-checks"></a>

## Optional check: Run local concurrency checks

From your existing application root, add this complete module as `app/console/commands/cache_locks_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis cache:locks-demo`. The command receives services from the active container; it neither starts nor closes another application. Application-store keys use UUIDs and are deleted individually; low-level checks calling `clear()` own separate backends and files.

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
from orionis.cache.stores.file import FileCacheBackend
from orionis.cache.stores.memory import build
from orionis.console.base import BaseCommand


async def verify_file_lock(directory: Path) -> None:
    """Coordinate two file backends sharing one directory and event loop.

    Parameters
    ----------
    directory : Path
        Owned temporary directory for every cache entry in this exercise.

    Returns
    -------
    None
        Assert serialized updates, admission timeout and release after failure.
    """
    first = CacheRepository(FileCacheBackend(directory), prefix="docs")
    second = CacheRepository(FileCacheBackend(directory), prefix="docs")
    await first.set("total", 0)

    async def increment(index: int) -> None:
        """Read and write the synthetic counter under a shared file lock.

        Parameters
        ----------
        index : int
            Index selecting a wrapper around the same canonical directory.

        Returns
        -------
        None
            Persist one increment before releasing the application lock.
        """
        repository = first if index % 2 else second
        async with repository.lock("total:update", timeout=5):
            current = await repository.get("total")
            await asyncio.sleep(0)
            await repository.set("total", int(current) + 1)

    await asyncio.gather(*(increment(index) for index in range(20)))
    assert await first.get("total") == 20
    async with first.lock("occupied", timeout=1):
        try:
            async with second.lock("occupied", timeout=0.02):
                message = "A waiter must not enter the held file lock"
                raise AssertionError(message)
        except TimeoutError:
            pass
    async with second.lock("occupied", timeout=1):
        pass
    try:
        async with first.lock("failure", timeout=1):
            await first.set("written-before-error", value=True)
            message = "application failed"
            raise ValueError(message)
    except ValueError:
        pass
    assert await first.get("written-before-error") is True
    async with second.lock("failure", timeout=1):
        pass
    print(
        "file: shared directory/loop lock, total=20, timeout and "
        "release without rollback: OK",
    )


async def verify_memory_lease() -> None:
    """Show that lease expiry can admit a waiter while the first body runs.

    Returns
    -------
    None
        Assert overlap after expiry without treating memory locks as mutexes.
    """
    backend = build()
    other_backend = build()
    repository = CacheRepository(backend, prefix="docs")
    independent = CacheRepository(other_backend, prefix="docs")
    first_entered = asyncio.Event()
    overlap = asyncio.Event()
    release = asyncio.Event()

    async def holder() -> None:
        """Keep the first protected body active beyond its lease.

        Returns
        -------
        None
            Leave only after the waiter demonstrates admission.
        """
        async with repository.lock("lease", timeout=0.03):
            first_entered.set()
            await release.wait()

    async def waiter() -> None:
        """Enter after the local RedLock wait expires without reacquisition.

        Returns
        -------
        None
            Signal overlap while the holder is still inside its body.
        """
        await first_entered.wait()
        async with repository.lock("lease", timeout=0.03):
            overlap.set()
            release.set()

    tasks = [asyncio.create_task(holder()), asyncio.create_task(waiter())]
    try:
        await asyncio.wait_for(asyncio.gather(*tasks), 2)
        assert overlap.is_set()
        async with (
            repository.lock("independent", timeout=1),
            independent.lock("independent", timeout=1),
        ):
            pass
        print(
            "memory: expiry permits overlap; independent backends keep "
            "distinct lock identities: OK",
        )
    finally:
        release.set()
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await backend.close()
        await other_backend.close()


class CacheLocksDemoCommand(BaseCommand):
    """Inspect application locks and isolated lease boundaries."""

    signature: str = "cache:locks-demo"
    description: str = "Inspect application locks and isolated lease boundaries."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:
        """Inspect application locks and isolated lease boundaries.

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
        with TemporaryDirectory(prefix="orionis-cache-locks-") as directory:
            await verify_file_lock(Path(directory))
        await verify_memory_lease()
        return 0
```

Run `uv run orionis cache:locks-demo`. It should exit with code zero and print the checks described in its code. The command uses the existing startup. Temporary directories contain only low-level resource fixtures and exit after their awaited operations complete; they do not contain another Orionis project.

Only clear an isolated backend. This example creates its own in-memory store.

```python
from orionis.cache import CacheRepository
from orionis.cache.stores.memory import build


async def reset_test_store():
    store = CacheRepository(build())
    await store.set("report:42", "sample")
    await store.clear()
    return await store.has("report:42")
```
