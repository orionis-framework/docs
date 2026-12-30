---
title: "Cache"
description: "Configure caching with Orionis, reuse values, invalidate keys and understand expiration, concurrency and locks through complete examples."
editUrl: true
lastUpdated: false
---

Cache results you can reconstruct: frequent queries, summaries or expensive calculations. A **hit** reuses an existing result; a **miss** requires retrieving it from its source. Decide how long the result may remain stale and when to invalidate it. The database retains authoritative information; caching does not replace it.

The main example caches a response using the store your application already selects. Its backend keeps its normal infrastructure requirements. The optional Memory and temporary File exercises work without external cache servers or SQL tables.

## Vocabulary before the first operation

| Term | Meaning |
| --- | --- |
| Store | Selected backend: `memory`, `file`, `redis`, `memcached` or `database`. |
| Repository | Async API applying a prefix and delegating to the backend. |
| Key | Result identifier, such as `catalog:summary:v1`. |
| Prefix | Namespace added to keys; not a permission boundary or a scope for `clear()`. |
| TTL | Entry lifetime in seconds; `None` requests no expiration. |
| Resolver | Zero-argument callable that retrieves the result on a miss. |
| Lock / lease | Coordination with backend-specific scope and expiry; not a business transaction. |

<a id="cache-demo"></a>

<a id="prepare-a-reproducible-application"></a>

## Use the existing application

Use the component in your existing Orionis application, keeping its environment, dependency version, keys and registered services. The following controller consumes the application's manager directly; adapt its action to an existing route or service when that already owns the operation.

Add HTTP registrations to the route file the current bootstrap already loads, retaining its middleware and other routes. The CLI examples and `TestCase` modules later in the guide are optional checks; place them under the project's configured command/test paths only when using them. The existing server and dispatchers own startup and cleanup.

Keep `CACHE_STORE`, its prefix and existing paths. The controller calls `cache.store()` to honor that selection; choose another already configured store explicitly only when the operation requires it. A prefix separates keys but does not restrict `clear()`. The optional native exercises state when they select `memory` or `file`.


If an example file, class, command signature or route already exists in your application, retain its implementation and choose another name for the exercise; update imports and registrations consistently. Generators do not require overwriting current files. For views, add new files under the configured path and retain existing templates.

<a id="first-operation-from-a-controller"></a>

## Cache an application response

Create `app/http/controllers/cache_demo_controller.py`:

```python title="app/http/controllers/cache_demo_controller.py"
"""Read and invalidate a synthetic summary through an injected cache manager."""

from uuid import uuid4

from orionis.cache.contracts import ICacheManager
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class CacheDemoController(BaseController):
    """Expose cache hits and invalidation for one known demonstration key."""

    def __init__(self, cache: ICacheManager) -> None:
        """Retain the cache manager supplied by the application container.

        Parameters
        ----------
        cache : ICacheManager
            Singleton selecting the configured default repository.

        Returns
        -------
        None
            Store the dependency for both actions.
        """
        self._cache = cache.store()

    async def show(self) -> JSONResponse:
        """Reuse the summary or generate it on a cache miss.

        Returns
        -------
        JSONResponse
            Product count and a marker generated only when rebuilding the value.
        """
        async def load_summary() -> dict[str, int | str]:
            """Create a new marker for the synthetic source result.

            Returns
            -------
            dict of str to int or str
                Fixed count and a distinct generation identifier.
            """
            return {"products": 42, "generation": uuid4().hex}

        value = await self._cache.rememberOnce(
            "docs:intro:http:v1", 30, load_summary,
        )
        return JSONResponse(value)

    async def invalidate(self) -> JSONResponse:
        """Delete only the synthetic summary's key.

        Returns
        -------
        JSONResponse
            Whether an entry was removed by the selected backend.
        """
        removed = await self._cache.delete("docs:intro:http:v1")
        return JSONResponse({"deleted": removed})
```


Keep `api="routes/api.py"` in `bootstrap/app.py`. Add these imports and routes to `routes/api.py`, preserving existing routes:

```python
"""Register the synthetic summary and its targeted invalidation action."""

from app.http.controllers.cache_demo_controller import CacheDemoController
from orionis.support.facades import Route


Route.get("/api/demo/cache/summary", [CacheDemoController, "show"])
Route.delete("/api/demo/cache/summary", [CacheDemoController, "invalidate"])
```


The paths explicitly declare `/api`; the route-file category does not add it. The container injects `ICacheManager` and resolves its deferred provider. Do not construct a manager for every request.

If you want to check the action over HTTP, use the server and origin already serving this application. The localhost URL below is illustrative; adapt its origin and existing authentication/middleware requirements.

From another terminal, run:

```shell
curl http://127.0.0.1:8000/api/demo/cache/summary
curl http://127.0.0.1:8000/api/demo/cache/summary
curl -X DELETE http://127.0.0.1:8000/api/demo/cache/summary
curl http://127.0.0.1:8000/api/demo/cache/summary
```

Each GET returns status 200 and an object containing `products: 42` and `generation`, a 32-character hexadecimal string. When both reads reach the same backend entry before its 30-second expiry, without invalidation or eviction, they reuse its generation. Memory belongs to each worker, so requests reaching different workers can observe different generations. DELETE returns `{"deleted":true}` when an entry was removed; the next GET produces another identifier. An expired entry can yield `false` if it is already absent or `true` if the backend still retains its data and removes it. That boolean does not establish that the TTL was still valid.

The marker changes only inside the resolver, making rebuilding visible without inventing a SQL query. This endpoint uses one known synthetic key, rather than client-selected keys. For protected data, perform [authorization](/en/authentication/authorization) before returning a hit and do not mix different users' data under a shared key. After a source write commits, invalidate affected results or accept the staleness permitted by the TTL.

## Expiration, errors and concurrency

Entry TTL, acquisition wait and lease duration are different clocks. Use positive TTLs for data that must expire; special or fractional values have documented [backend differences](/en/cache/stores-and-drivers). `rememberForever()` requests TTL `None`, but does not make caching permanent storage: deletion, eviction or restart can lose data.

`remember()` can run several resolvers on concurrent misses. `rememberOnce()` coordinates a local scope and accepts an optional backend-specific lease. Its `wait_timeout` is not a total bound on resolver execution or all I/O. Design resolver effects to tolerate repetition: a lease can expire while its owner is still working. A synchronous resolver runs on the calling loop; for blocking work, use an async resolver that delegates it to a worker.

There is no uniform error fallback. The File value store can treat certain unreadable or malformed entries as misses and observe those failures through the exception system. Acquisition, write, serialization, resolver and other-backend failures can propagate; define the application's failure policy. This does not mean FileBasedCache treats a truncated JSON artifact as a miss. `pull()` is not atomic consumption either: reading and deletion are separate operations. The [value guide](/en/cache/caching-values) and [lock guide](/en/cache/locks) execute cancellation, timeout and concurrency cases with precise guarantees.

Value stores use msgspec JSON. Favor simple data: tuples can become lists and other types can change or be unsupported. The enriched artifact serializer is a separate API and format.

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

```python
from orionis.support.facades import Cache


async def report_summary():
    cache = await Cache.resolve()
    async with cache.lock("report:42", timeout=5):
        name = await cache.remember("report:42:name", 60, lambda: "Invoices")
        unit = await cache.rememberForever("report:unit", lambda: "USD")
        return name, unit, await cache.pull("report:42:notice")
```

## Service architecture

```mermaid
flowchart TD
  accTitle: Accessing the Orionis cache
  Config["config/cache.py"] --> Manager["CacheManager singleton"]
  Access["Cache or ICacheManager injection"] --> Manager
  Manager --> Repo["CacheRepository: applies the prefix"]
  Repo --> Backend["Selected backend"]
  Repo --> Locks["CacheLock: backend-specific coordination"]
  Backend --> Values["Async reads and writes"]
```


The manager retains one repository per selected store. The facade and `ICacheManager` access the same service; `store()` and `lock()` synchronously construct/select objects without acquiring a lock at construction. Use a pinned facade, `manager = await Cache.resolve()` or injection for those selectors. Lock acquisition occurs on entry to `async with`.

File values can be shared by processes accessing their directory, but File `repository.lock()` coordinates an event loop, resolved directory and key. Internal operating-system locks for individual file operations form another layer. Redis, Memcached and Database use different strategies and leases; do not interchange their guarantees.

`FileBasedCache` is a separate synchronous API for **one source-derived dictionary**, invalidated by file metadata. It is not the File value store and uses neither its TTL nor its prefix. Its enriched serialization belongs to trusted local artifacts, rather than deserializing client payloads.

<a id="first-exercise-without-application-bootstrap"></a>

<a id="use-the-application-memory-store"></a>

## Optional check: Use the application memory store

From your existing application root, add this complete module as `app/console/commands/cache_memory_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis cache:memory-demo`. The command receives services from the active container; it neither starts nor closes another application. Application-store keys use UUIDs and are deleted individually; low-level checks calling `clear()` own separate backends and files.

```python
# ruff: noqa: S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

import asyncio
from uuid import uuid4

from orionis.cache.contracts import ICacheManager
from orionis.console.base import BaseCommand


class CacheMemoryDemoCommand(BaseCommand):
    """Coalesce requests through the application memory store."""

    signature: str = "cache:memory-demo"
    description: str = "Coalesce requests through the application memory store."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:
        """Coalesce requests through the application memory store.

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
        namespace = f"docs-memory:{uuid4().hex}"
        summary_key, null_key, missing_key = (
            f"{namespace}:{name}" for name in ("summary", "null", "missing")
        )
        calls = 0

        async def load_summary() -> dict[str, int]:
            """Produce the synthetic count once for overlapping consumers.

            Returns
            -------
            dict[str, int]
                Fixed summary used by this command.
            """
            nonlocal calls
            calls += 1
            await asyncio.sleep(0.01)
            return {"products": 42}

        try:
            results = await asyncio.gather(
                *(
                    repository.rememberOnce(summary_key, 30, load_summary)
                    for _ in range(5)
                ),
            )
            assert results == [{"products": 42}] * 5
            assert calls == 1
            await repository.set(null_key, None, ttl=30)
            assert await repository.get(null_key) is None
            assert await repository.get(missing_key) is None
            self.writeLine(f"clients={len(results)}; resolver_calls={calls}")
            self.writeLine(f"cached_null_present={await repository.has(null_key)}")
            self.writeLine(f"missing_present={await repository.has(missing_key)}")
        finally:
            for key in (summary_key, null_key, missing_key):
                await repository.delete(key)
        return 0
```

Run `uv run orionis cache:memory-demo`. It should exit with code zero and print the checks described in its code. The command uses the existing startup. Temporary directories contain only low-level resource fixtures and exit after their awaited operations complete; they do not contain another Orionis project. The five consumers share the application memory repository, key and event loop. `rememberOnce()` coalesces those misses; it does not establish a single execution across processes. The shared backend is neither closed nor cleared globally. `get()` returns `None` for a miss and a stored null; `has()` distinguishes presence at that instant, with the races inherent in two operations.

<a id="use-caching-from-a-command"></a>

## Optional check: Use caching from a command

Create `app/console/commands/cache_demo_command.py`:

```python
"""Resolve a synthetic result through the application's configured File store."""

from uuid import uuid4

from orionis.console.base import BaseCommand
from orionis.cache.contracts import ICacheManager


class CacheDemoCommand(BaseCommand):
    """Demonstrate cache-aside while owning one disposable key."""

    signature: str = "cache:demo"
    description: str = "Generate and reuse a synthetic cached summary."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:
        """Reuse the configured File repository before removing the owned key.

        Parameters
        ----------
        cache : ICacheManager
            Application cache manager selecting the configured File store.

        Returns
        -------
        int
            Zero after confirming the resolver ran only once.
        """
        repository = cache.store("file")
        key = f"docs:intro:cli:{uuid4().hex}"
        calls = 0

        async def load_summary() -> dict[str, int]:
            """Return the known synthetic product count.

            Returns
            -------
            dict of str to int
                Example data supplied instead of a database query.
            """
            nonlocal calls
            calls += 1
            return {"products": 42}

        try:
            await repository.delete(key)
            first = await repository.rememberOnce(key, 30, load_summary)
            second = await repository.rememberOnce(key, 30, load_summary)
            if first != {"products": 42} or second != first or calls != 1:
                raise RuntimeError("The cache demonstration did not match its contract.")
            self.writeLine(f"first={first}")
            self.writeLine(f"second={second}")
            self.writeLine(f"resolver_calls={calls}")
            return 0
        finally:
            await repository.delete(key)
```


```shell
uv run orionis cache:demo
uv run orionis cache:demo
```

Each execution includes:

```text
first={'products': 42}
second={'products': 42}
resolver_calls=1
```

The command removes only its demonstration key before and after the exercise. The resolver produces synthetic data without a table. In an application, replace it with an async read from your authorized source; include arguments, tenant, locale and version in keys when they change the result.

The command receives `ICacheManager` from the existing container and selects `file` explicitly. The native provider is already registered. Async operations such as `await Cache.get(...)` can also resolve the deferred service when awaited; importing `Cache` alone does not start it. The CLI already owns the active event loop.

<a id="test-without-touching-application-caches"></a>

## Optional check: Test without touching application caches

Create `tests/cache/test_cache_intro.py`:

```python
# ruff: noqa: PT009
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Verify cache behavior with owned Memory and temporary File backends."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.cache import CacheRepository
from orionis.cache.stores.file import FileCacheBackend
from orionis.cache.stores.memory import build
from orionis.test import TestCase


class TestCacheIntro(TestCase):
    """Check cache contracts without clearing the application's stores."""

    async def testCachedNullAndMiss(self) -> None:
        """Distinguish stored null from missing data through entry existence.

        Returns
        -------
        None
            Assert the read values and their different existence results.
        """
        backend = build()
        cache = CacheRepository(backend)
        try:
            await cache.set("nullable", None, ttl=30)
            self.assertIsNone(await cache.get("nullable"))
            self.assertIsNone(await cache.get("missing"))
            self.assertTrue(await cache.has("nullable"))
            self.assertFalse(await cache.has("missing"))
        finally:
            await cache.clear()
            await backend.close()

    async def testJsonRoundTripAndExpiration(self) -> None:
        """Observe JSON conversion and a short-lived memory entry.

        Returns
        -------
        None
            Assert tuple conversion and absence after expiration.
        """
        backend = build()
        cache = CacheRepository(backend)
        try:
            await cache.set("pair", (1, 2), ttl=30)
            self.assertEqual(await cache.get("pair"), [1, 2])
            await cache.set("short", "value", ttl=0.05)
            await asyncio.sleep(0.1)
            self.assertFalse(await cache.has("short"))
        finally:
            await cache.clear()
            await backend.close()

    async def testPrefixDoesNotScopeClear(self) -> None:
        """Show backend-wide clearing only on a test-owned backend.

        Returns
        -------
        None
            Assert distinct prefixed values and removal across both prefixes.
        """
        backend = build()
        first = CacheRepository(backend, prefix="first")
        second = CacheRepository(backend, prefix="second")
        try:
            await first.set("key", "one", ttl=30)
            await second.set("key", "two", ttl=30)
            self.assertEqual(await first.get("key"), "one")
            self.assertEqual(await second.get("key"), "two")
            await first.clear()
            self.assertFalse(await second.has("key"))
        finally:
            await first.clear()
            await backend.close()

    async def testFileValuesAcrossBackendInstances(self) -> None:
        """Read one stored value through two independent File backend objects.

        Returns
        -------
        None
            Assert shared directory data without implying a distributed lock.
        """
        with TemporaryDirectory(prefix="orionis-cache-intro-") as directory:
            path = Path(directory)
            first = CacheRepository(FileCacheBackend(path), prefix="docs")
            second = CacheRepository(FileCacheBackend(path), prefix="docs")
            await first.set("summary", {"products": 42}, ttl=30)
            self.assertEqual(await second.get("summary"), {"products": 42})
            self.assertTrue(await first.delete("summary"))
            self.assertIsNone(await second.get("summary"))
```


```shell
uv run orionis tests --start-dir tests/cache --file-pattern test_cache_intro.py --no-panel
```

All four tests must pass. They use native `TestCase`, owned memory backends and a separate temporary File directory. They do not call `clear()` against the application's configured store or contact external services. If the application registers its own `tests` command, use `uv run orionis test` for the built-in runner.

## Continue with the guides

- [Stores and dependencies](/en/cache/stores-and-drivers): scope, requirements and differences across all five backends.
- [Configuration](/en/cache/configuration): properties, environment variables, validation and defaults.
- [Storing and regenerating values](/en/cache/caching-values): complete API, nulls, TTL, batches and counters.
- [Locks and concurrency](/en/cache/locks): contexts, waiting, leases and failures.
- [Source-derived artifacts](/en/cache/source-artifacts): fingerprints and enriched serialization.
- [Facade and injection](/en/cache/manager-and-injection): service, providers and deferred resolution.
- [Technical reference](/en/cache/api-reference): contracts, constructors, backends and errors.
