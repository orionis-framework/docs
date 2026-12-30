---
title: "Cache configuration"
description: "Reference for config/cache.py: stores, drivers, prefixes, environment variables, and validation for every backend."
editUrl: true
lastUpdated: false
---

From your existing application root, see the [application context guide](/en/cache#cache-demo). All commands below run from its root. These examples do not need Redis or Memcached; external-service configuration is shown separately and requires a service you provision.

<a id="config-cache"></a>

## General configuration: Cache

| Field | Type and default | Effect |
|---|---|---|
| `default` | `Drivers \| str`; `CACHE_STORE`, default `file`. | Repository used by manager operations and `store()` without a name. |
| `prefix` | `str`; `CACHE_PREFIX`, default `""` in `BootstrapCache`. | Prepends `<prefix>:` to each key when nonempty. |
| `stores` | `Stores \| dict`; `Stores(...)` factory. | Options for each backend. Dictionaries are converted into entities. |

The base `Cache` entity defaults to the `"orionis"` prefix when constructed directly. The included `BootstrapCache` overrides that with `""`. In both cases, a value defined in `CACHE_PREFIX` takes precedence.

```dotenv
CACHE_STORE=file
CACHE_PREFIX=shop
```

With this prefix, `products:featured` reaches the backend as `shop:products:featured`. The prefix is not trimmed and no alternative separator is added: `prefix="shop:"` produces `shop::products:featured`. An empty string is valid; other types raise `TypeError`. In `.env`, use `CACHE_PREFIX=str:` for an explicit empty string: a bare `CACHE_PREFIX=` is parsed as `None` and fails this field's validation.

The prefix separates key names but **does not restrict `clear()`**. That operation receives no prefix and clears the selected backend's data. Redis affects the configured database; Memcached affects the instance. Review [scope and isolation](/en/cache/stores-and-drivers#namespace) before sharing a backend.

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

<a id="config-drivers"></a>

### Store names

`Drivers` exports `FILE`, `MEMORY`, `REDIS`, `MEMCACHED`, and `DATABASE`, with values `file`, `memory`, `redis`, `memcached`, and `database`.

`default` accepts an enum member or a string. Strings are trimmed and normalized: `" REDIS "` becomes `"redis"`. Unknown names raise `ValueError`; types other than strings or `Drivers` raise `TypeError`.

Explicit selection through `manager.store("redis")` does not apply that normalization; use canonical names. `store(None)` and `store("")` select the default. Unknown names raise `CacheStoreException` without switching to `file`.

```python
from orionis.support.facades import Cache


async def report_store():
    cache = await Cache.resolve()
    return cache.store("memory")
```

<a id="config-stores"></a>

## Stores entries

Import entities from the public module:

```python
from orionis.foundation.config.cache import Cache, Database, Drivers, File, Memcached, Memory, Redis, Stores
```

| Field | Accepted value | When omitted |
|---|---|---|
| `file` | `File \| dict`. | New `File()` entity. Does not accept `None`. |
| `memory` | `Memory \| dict \| None`. | New `Memory()` entity. |
| `redis` | `Redis \| dict \| None`. | New `Redis()` entity. |
| `memcached` | `Memcached \| dict \| None`. | New `Memcached()` entity. |
| `database` | `Database \| dict \| None`. | New `Database()` entity. |

Each dictionary is converted into its entity and validated. Factories create independent instances rather than sharing mutable configuration.

`Stores(redis=None)`, `Stores(memcached=None)`, and `Stores(database=None)` leave those entries unconfigured; selecting them raises `CacheStoreException`. `memory=None` is accepted by the entity, but the manager builds its memory backend without reading that field; it does not disable `store("memory")`.

The native manager resolves five store names. `Stores(secondary={"driver": "memory"})` retains `secondary` as an extra attribute, but `manager.store("secondary")` raises `CacheStoreException` because the manager has no backend registered under that name. Select `manager.store("memory")` to use the built-in memory backend.

<a id="config-file"></a>

## Files: File

| Field | Variable and default | Type and validation |
|---|---|---|
| `driver` | No variable; `"file"`. | Must be exactly `"file"`; other values raise `TypeError`. |
| `path` | `CACHE_FILE_PATH`; `"storage/framework/cache/data"`. | Nonempty `str`, not whitespace-only. Wrong type: `TypeError`; empty path: `ValueError`. |

Relative paths resolve from `app.basePath`; absolute paths are preserved and normalized by the backend using `resolve()`. The directory is created when constructing the backend, rather than when constructing `File(...)`.

```dotenv
CACHE_STORE=file
CACHE_FILE_PATH=storage/framework/cache/data
```

Use a dedicated cache directory. Entries are JSON files named from their keys; `clear()` deletes the directory's `.json` and `.tmp` files. The path also identifies the file-cache lock namespace within the same event loop.

<a id="config-memory"></a>

## Memory: Memory

| Field | Variable and default | Type and validation |
|---|---|---|
| `driver` | No variable; `"memory"`. | Must be exactly `"memory"`; other values raise `TypeError`. |

This entity exposes no connection parameters, capacity limit, or eviction policy. Each backend owns its in-memory data.

```dotenv
CACHE_STORE=memory
```

<a id="config-redis"></a>

## Redis: Redis

| Field | Variable and default | Type and validation |
|---|---|---|
| `driver` | No variable; `"redis"`. | Must be exactly `"redis"`; other values raise `ValueError`. |
| `endpoint` | `REDIS_HOST`; `"127.0.0.1"`. | `str \| None`. `None` or `""` resolves to `127.0.0.1` when constructing the backend. |
| `port` | `REDIS_PORT`; `6379`. | `int` from 1 to 65535; booleans and numeric strings are rejected. |
| `db` | `REDIS_DB`; `0`. | Nonnegative `int`; booleans are rejected. |
| `password` | `REDIS_PASSWORD`; `None`. | `str \| None`; an empty string reaches the client as `None`. |

Invalid types raise `TypeError`; out-of-range ports or a negative `db` raise `ValueError`. Validation checks the type of `endpoint`, rather than connectivity. Whitespace-only strings are not normalized to localhost.

```dotenv
CACHE_STORE=redis
CACHE_PREFIX=shop
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_DB=0
```

Set `REDIS_PASSWORD` when the server requires it. The native Redis builder forwards only the endpoint, port, database and password, and configures RESP 2. Extra attributes on the entity such as `tls` have no effect on that connection.

<a id="config-memcached"></a>

## Memcached: Memcached

| Field | Variable and default | Type and validation |
|---|---|---|
| `driver` | No variable; `"memcached"`. | Must be exactly `"memcached"`; other values raise `ValueError`. |
| `endpoint` | `MEMCACHED_HOST`; `"127.0.0.1"`. | `str \| None`. `None` or `""` resolves to `127.0.0.1`. |
| `port` | `MEMCACHED_PORT`; `11211`. | `int` from 1 to 65535; booleans and numeric strings are rejected. |

Wrong types raise `TypeError`; out-of-range ports raise `ValueError`. The entity exposes no authentication, TLS, server list, or separate client namespace.

```dotenv
CACHE_STORE=memcached
CACHE_PREFIX=shop
MEMCACHED_HOST=127.0.0.1
MEMCACHED_PORT=11211
```

<a id="config-database"></a>

## Database: Database

| Field | Variable and default | Type and validation |
|---|---|---|
| `driver` | No variable; `"database"`. | Must be exactly `"database"`; other values raise `ValueError`. |
| `connection` | `DB_CACHE_CONNECTION`; `None`. | `str \| None`. Connection name from the Database system. `None` uses default connection resolution. |
| `table` | `DB_CACHE_TABLE`; `"cache"`. | `str` matching `[a-z_]+`: lowercase ASCII letters and underscores only, without digits or spaces. |
| `lock_table` | `DB_CACHE_LOCK_TABLE`; `"cache_locks"`. | The same name format or `None`; the backend uses `cache_locks` when receiving `None`. |

Wrong types raise `TypeError`; invalid table names raise `ValueError`. Use **different names** for entries and locks. Although the entity does not reject matching names, the tables require different columns and cannot validly serve both purposes.

```dotenv
CACHE_STORE=database
CACHE_PREFIX=shop
DB_CACHE_TABLE=application_cache
DB_CACHE_LOCK_TABLE=application_cache_locks
```

Set `DB_CACHE_CONNECTION` to a name declared in `config/database.py` to use a specific connection. Entries and locks share that connection; there is no `lock_connection` field.

[`cache:migrate`](/en/database/commands#cache-migrate) can prepare both SQL tables before use. It reads these database-store settings even if another store is active, preserves existing data, and accepts no `--database`.

Tables are created lazily on the first I/O operation, preserving existing tables. The connection must be able to create missing tables. The backend does not migrate incompatible existing structures; reserve dedicated names with the structure described under [the database driver](/en/cache/stores-and-drivers#driver-database). It requires enforced unique keys and rejects connections such as Amazon Redshift that do not provide that guarantee.

## Customize the complete file

Only if you deliberately choose Memory as the project's default, this reference shows that configuration shape. It is not required by the application controller or optional checks. Merge the intended fields into the existing factories; otherwise keep the current default, prefixes, backend entries and paths unchanged:

```python
from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.cache import Cache, Drivers, File, Memory, Stores

@dataclass(frozen=True, kw_only=True)
class BootstrapCache(Cache):
    """Define BootstrapCache for the cache integration example."""

    default: Drivers | str = field(default_factory=lambda: Env.get('CACHE_STORE', Drivers.MEMORY))
    prefix: str = field(default_factory=lambda: Env.get('CACHE_PREFIX', 'shop'))
    stores: Stores | dict = field(default_factory=lambda: Stores(file=File(path=Env.get('CACHE_FILE_PATH', 'storage/framework/cache/data')), memory=Memory()))
```

Omitted entries retain their defaults and environment variables. Pass `redis=None` explicitly to disable Redis, for example. The manager retains constructed repositories: changing the environment later does not rebuild them or change their prefixes.

### Equivalent dictionaries

```python
from orionis.foundation.config.cache import Cache
settings = Cache(default='memory', prefix='shop', stores={'file': {'driver': 'file', 'path': 'storage/framework/cache/data'}, 'memory': {'driver': 'memory'}, 'redis': None, 'memcached': None, 'database': None})
```

The native `Cache`, `Stores` and individual store entities retain extra public attributes in `toDict()`. Declared options still undergo validation: supply actual integers for ports and `db`. An extra name must be a Python identifier and cannot be a keyword, begin with an underscore or shadow a class member such as `toDict`. The `BootstrapCache` subclass in the supplied template generates its own constructor and accepts its declared top-level fields.

See [drivers and stores](/en/cache/stores-and-drivers) to choose a scope and [facades and injection](/en/cache) to use them from your application components.

```python
from orionis.foundation.config.cache import Cache

print(Cache().toDict()["default"])
```

## Environment values and startup

Set these variables before boot. `Env` parses unprefixed integers and booleans, so the stock application configuration needs no `cast()`. Use `REDIS_PASSWORD=str:12345` for a numeric-looking password rather than letting it become an integer. Omit an optional credential or connection name when the default `None` is intended. Never print effective credentials to diagnose configuration. Changing `.env` after the manager has resolved does not rebuild clients or prefixes.

<a id="verify-settings-without-opening-a-backend"></a>

## Optional check: Verify settings without opening a backend

From your existing application root, add this complete module as `app/console/commands/cache_config_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis cache:config-demo`. The command receives services from the active container; it neither starts nor closes another application.

```python
# ruff: noqa: S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

from orionis.console.base import BaseCommand
from orionis.foundation.config.cache import Cache as CacheConfig
from orionis.foundation.config.cache import Database, File, Redis
from orionis.foundation.contracts.application import IApplication


class CacheConfigDemoCommand(BaseCommand):
    """Validate cache entities using the existing command runner."""

    signature: str = "cache:config-demo"
    description: str = "Validate cache entities using the existing command runner."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Validate cache entities using the existing command runner.

        Parameters
        ----------
        app : IApplication
            Current application supplying paths, configuration and container services.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        assert app.config("cache.default") is not None
        settings = CacheConfig(
            default=" MEMORY ",
            prefix="catalog",
            stores={
                "file": {"path": "storage/framework/cache/catalog"},
                "redis": None,
                "memcached": None,
                "database": None,
            },
        )
        assert settings.default == "memory"
        assert settings.prefix == "catalog"
        assert settings.stores.file.path == "storage/framework/cache/catalog"
        assert settings.stores.redis is None
        for constructor, arguments, expected in (
            (CacheConfig, {"default": "unknown"}, ValueError),
            (CacheConfig, {"prefix": 42}, TypeError),
            (File, {"path": " "}, ValueError),
            (Redis, {"port": "6379"}, TypeError),
            (Database, {"table": "cache-entries"}, ValueError),
        ):
            try:
                constructor(**arguments)
            except expected:
                pass
            else:
                message = "An invalid cache setting was accepted"
                raise AssertionError(message)
        print(
            "configuration: normalization, nested entities and invalid fields verified",
        )
        return 0
```


`config/cache.py` defines `BootstrapCache`, an immutable dataclass extending `Cache`. It selects the default store, key prefix, and parameters for the five built-in backends. The manager reads this configuration when constructed and builds each repository on first selection.
