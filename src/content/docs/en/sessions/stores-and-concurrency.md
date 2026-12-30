---
title: "Choosing storage and understanding concurrency"
description: "Configure the memory, file, cache and database drivers, understand session persistence, and handle expiration and concurrent requests."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


The driver decides where Orionis stores session data. The cookie holds only the identifier: the payload stays on the server. Changing drivers does not change the `ISession` API or the `Session` facade.

Keep the current driver. Consult these alternatives only when the project needs a storage change; `config/session.py` and its environment variables describe that deliberate change, not prerequisites for the controller.

| Driver | Persistence and scope | Typical use |
|---|---|---|
| `memory` | One store instance within one process; lost on restart. | Development and tests with a single process. |
| `file` | Files in the configured directory. | Keeping sessions across restarts on a server with persistent storage. |
| `cache` | A configured cache repository. Scope and retention depend on its backend. | Reuse a cache store such as Redis or Memcached. Check the [guarded session requirements](#guarded-sessions) for Inertia. |
| `database` | Rows in a table on the selected connection. | Sharing sessions among processes using the same database. |

Integrate the example into the [current application](/en/sessions#session-demo), retaining its environment, `APP_KEY`, store and registered WEB file. It only stores anonymous preferences, requiring no users, login or authentication tables. Recipe variables describe deliberate changes; do not replace the environment to try the controller. After an actual configuration change, reload processes through the project’s normal flow.

Use the controller with the current storage first. Consult the recipes only when the project needs a backend change; such a change requires planning and does not migrate existing sessions. The two-process check at the end is an optional diagnostic.

## Use data that can persist with any driver

This controller integrates with the current WEB routes and uses the store already configured. Do not change driver, database or process to copy it; later recipes are architectural reference, not preliminary steps.

Controller logic remains the same with all four drivers. For example, in `app/http/controllers/display_preferences_controller.py`:

```python
import os
from orionis.http import JSONResponse, Request
from orionis.session.contracts.session import ISession


class DisplayPreferencesController:
    """Demonstrate persistent preferences across local server processes."""

    async def compact(self, session: ISession) -> JSONResponse:
        """Store compact preferences in the current request's session.

        Parameters
        ----------
        session : ISession
            Session supplied by the WEB middleware.

        Returns
        -------
        JSONResponse
            Saved preferences and the process handling this request.
        """
        session.put("display", {
            "layout": "compact",
            "page_size": 20,
            "show_help": True,
        })
        return JSONResponse({
            "display": session.get("display"), "worker_pid": os.getpid(),
        })

    async def show(self, session: ISession) -> JSONResponse:
        """Read preferences without assuming that another process stored them.

        Parameters
        ----------
        session : ISession
            Session restored for this request, or new state on a miss.

        Returns
        -------
        JSONResponse
            Stored preferences or the default comfortable layout.
        """
        return JSONResponse({
            "display": session.get("display", {"layout": "comfortable"}),
            "worker_pid": os.getpid(),
        })

    async def csrf(self, request: Request) -> JSONResponse:
        """Return the WEB session's proof for the local test client.

        Parameters
        ----------
        request : Request
            Request prepared by session and CSRF middleware.

        Returns
        -------
        JSONResponse
            CSRF proof without allowing response caching.
        """
        return JSONResponse(
            {"csrf": request.csrfToken()},
            headers={"Cache-Control": "no-store, private"},
        )
```

Register these actions in `routes/web.py`, where middleware starts and saves the session:

```python
from app.http.controllers.display_preferences_controller import (
    DisplayPreferencesController,
)
from orionis.support.facades import Route


Route.put(
    "/sessions/storage/preferences", [DisplayPreferencesController, "compact"],
)
Route.get(
    "/sessions/storage/preferences", [DisplayPreferencesController, "show"],
)
Route.get("/sessions/storage/csrf", [DisplayPreferencesController, "csrf"])
```

These are WEB routes without `.public`: they need the session and [CSRF](/en/sessions/configuration-and-security/) profile. The modifying `PUT` requires that proof; `GET` reads preferences using the same cookie. `/sessions/storage/csrf` starts this demonstration without login; keep it under the application's origin policy rather than permissive CORS for unrelated sites. `worker_pid` identifies the process for local diagnosis; it is not a session identifier.

File and database serialize payloads as JSON through `msgspec`. The `cache` session adapter delegates serialization to its repository; native backends constructed by `CacheManager` use JSON. For an ordinary session, check the contract and serializer of a custom backend. Guarded sessions also require atomic comparison. For portable data, store strings, numbers, booleans, `None`, lists and dictionaries with string keys. A date may return as a string and a tuple as a list; transform those values explicitly if you need to reconstruct their types.

The `memory` store copies records and can retain objects that do not behave the same when serialized. Avoid storing ORM models, connections, requests or other live objects assuming they will behave identically after switching drivers.

## Memory: start without additional services

The environment blocks below are configuration references for deliberate component changes, not prerequisites for these exercises. Preserve the application's current effective settings; do not copy a block over its environment or switch its default database, session or authentication policy to match a sample.

```dotenv
SESSION_DRIVER=memory
```

This is the core configuration fallback, not an instruction to switch the application’s current store. `memory` needs no session files, Redis, or database table.

Each instance keeps its own dictionary. Two workers do not share data or revocations, even when they belong to the same application. Restarting the process removes its stored sessions; the browser may retain a cookie whose record no longer exists.

This store targets the usual single-event-loop model; it does not offer a general guarantee of safe access from multiple threads.

Choose shared storage when a user's requests can reach different processes or servers.

## File: persist on the filesystem

```dotenv
SESSION_DRIVER=file
SESSION_FILES=storage/framework/sessions
```

A relative path is resolved from the project root. Orionis creates the directory if it does not exist and saves one `<identifier>.json` file per session, containing its data and expiration date. The file records the expiration instant in UTC.

The account running the application needs permission to create, read, replace and delete files in that directory. If the deployment uses containers, preserve the directory between replacements to retain those sessions.

The store runs I/O in worker threads and publishes each write through a temporary file and an atomic replacement. Its locks coordinate reads, updates and deletion among processes accessing the same directory. This protects individual storage operations; it does not lock the entire request.

Several processes on one server can use the same directory. On different servers, identically named paths do not share files: they need a common volume with suitable locking and replacement semantics, or a network backend such as Redis or a database.

## Cache: use a cache repository

`SESSION_DRIVER=cache` selects the session adapter; `SESSION_CACHE_STORE` selects its cache repository. For a same-machine process-shared recipe **without Redis**, use cache files:

```dotenv
SESSION_DRIVER=cache
SESSION_CACHE_STORE=file
CACHE_FILE_PATH=storage/framework/session-cache
CACHE_PREFIX=session_tutorial
```

Orionis creates the directory and uses its file-cache backend. This differs from session driver `file`: that driver writes session records directly into `SESSION_FILES`, whereas `cache` wraps each record as a cache entry with its TTL. Both processes must use the same `CACHE_FILE_PATH`, prefix, and physical directory. Identical paths on different machines still refer to separate storage.

This recipe needs no SQL migrations. `CACHE_FILE_PATH` also changes the directory used by any other `Cache.store("file")` operation in the application; it does not create an independently named repository. `Cache.clear()` clears the backend, not only keys under the prefix, so coordinate its use when sessions share that backend. Selecting `SESSION_CACHE_STORE=memory` makes data process-local again.

For Redis, replace that recipe with:

```dotenv
SESSION_DRIVER=cache
SESSION_CACHE_STORE=redis

REDIS_HOST=127.0.0.1
REDIS_PORT=int:6379
REDIS_DB=int:0
```

This example uses the Redis configuration from `config/cache.py` and needs an accessible Redis server at that address. If it requires authentication, also configure `REDIS_PASSWORD`.

The session store does not encrypt its payload: files, the SQL column, and cache values contain serialized data. There is no `SESSION_ENCRYPT` setting. `REDIS_PASSWORD` authenticates access to Redis; it does not itself encrypt stored data or transport. The integrated Redis entity exposes host, port, database and password, without its own TLS option. Configure service and storage protection in the deployment and keep only necessary session data. Cookie `Secure` and `HttpOnly` settings do not encrypt the server-side payload either.

The native repository names are `memory`, `file`, `redis`, `memcached` and `database`. Their configuration and requirements belong to the [cache system](/en/cache/stores-and-drivers/). If you do not define `SESSION_CACHE_STORE`, the default cache repository is used, selected through `CACHE_STORE` in the project configuration.

With Inertia page routes enabled, the `cache` driver requires a `CacheRepository` backed by one of these five supported implementations. A custom adapter that merely exposes the same methods fails with `SessionStorageException` when Orionis prepares page delivery at HTTP startup. Select a supported cache store or a direct session driver such as `file` or `database`.

The store saves each session under `session:<identifier>` and also applies `CACHE_PREFIX` when configured. The payload records the expiration instant in UTC and the TTL uses the whole seconds remaining. Updating an existing session uses the cache's conditional replacement operation rather than unconditionally creating the key.

Truncating TTL can make a cache session unavailable up to one second before its deadline. A write with less than one second remaining removes its key; an update with that deadline returns `False`. TTL zero is not sent as though it meant a permanent session.

Scope depends on the repository: `cache` with `SESSION_CACHE_STORE=memory` remains local to the process; selecting `cache` alone does not make sessions shared. Deleting entries from that repository, including sessions, causes affected clients to start a new session.

```python
from orionis.cache.contracts import ICacheManager


def session_store(cache: ICacheManager):
    return cache.store("file")
```

Use a disposable backend for this test. Never clear the active session store.

```python
from orionis.cache import CacheRepository
from orionis.cache.stores.memory import build


async def clear_fixture():
    cache = CacheRepository(build())
    await cache.set("sample", 1)
    await cache.clear()
    return await cache.has("sample")
```

<a id="sql-session-store"></a>

## Database: share sessions through a table

To use the SQLite connection defined in `config/database.py`:

```dotenv
SESSION_DRIVER=database
SESSION_DB_CONNECTION=sqlite
SESSION_DB_TABLE=sessions

```

`SESSION_DB_CONNECTION` is the name of a configured connection, not a URL or an independent driver name. When omitted, the manager uses the default database connection. `SESSION_DB_TABLE` defaults to `sessions`; the connection's configured prefix is applied.

The store uses this structure:

| Column | Contents |
|---|---|
| `id` | String of up to 255 characters; primary key holding the session identifier. |
| `payload` | JSON text containing session data. |
| `expires_at` | Integer holding expiration as Unix seconds. |

The table is checked and created, if missing, on the store's first operation. The connection must be available and have the permissions needed for that creation when applicable. An existing table must match the expected structure; the store does not transform an incompatible schema.

Prepare the SQL table before serving requests with [`session:migrate`](/en/database/commands#session-migrate):

```bash
uv run orionis session:migrate
```

The command reads `SESSION_DB_CONNECTION` and `SESSION_DB_TABLE`, respects the SQL prefix, and creates the missing table from the framework definition even when `SESSION_DRIVER` selects another store. It accepts no `--database`, preserves existing sessions on repeated runs, and does not execute application migrations or write their history. It does not relocate data or alter incompatible existing tables; see [existing projects](/en/database/migrations#framework-storage-tables).

For SQLite, the project's `database/` directory must exist; the connection creates the file when absent. Do not use `:memory:` for shared sessions: each process would own a separate temporary database. `session:migrate` needs neither an ORM model nor a handwritten `sessions` migration; success prints `Session table migrated successfully.`. After the HTTP check below, a row holds the opaque ID in `id`, the serialized dictionary in `payload`, and Unix seconds in `expires_at`. Do not log these IDs or let clients select them.

You can repeat `uv run orionis session:migrate` without emptying rows. To use PostgreSQL, MySQL, or another supported connection, prepare its configuration and set `SESSION_DB_CONNECTION` to its name; writing a driver name alone does not create a connection. The SQLite recipe is local: changing `DB_CONNECTION` also changes the application's default connection.

The driver requires a connection with enforced unique constraints. The implementation rejects Redshift for sessions because it does not provide the required guarantee of a single row per identifier.

## Concurrent requests and revocation

Orionis distinguishes between creating a new session and updating an existing one. If another request deletes or expires the record before it is saved, the conditional update fails and the delayed request does not recreate it. Identifier rotation deletes the previous record first.

The guarantee concerns the persisted record: it does not cancel a controller already running or undo business actions it performed. Those operations need their own authorization and concurrency controls.

With the ordinary session manager, two requests can overwrite each other’s changes to a live session.

1. Two requests load the same session cart.
2. Each adds a product to its own copy.
3. Both save the entire payload.
4. The last accepted write may replace the other's changes.

File locks and conditional database/cache updates protect storage operations; they do not provide a transaction around the whole controller. For quantities that must be updated without loss, use domain data and its concurrency controls, such as a [database transaction](/en/database/transactions/).

The ordinary conditional update checks that the ID exists and is live. It does not compare the payload with the original. Reading `get("count")` followed by `put("count", count + 1)` cannot guarantee an atomic increment, even with Redis.

When a restored session update fails because its record was removed or expired, the manager invalidates that request's state and does not issue another session cookie. During rotation of a restored session, failing to delete the prior ID also prevents creating a successor. This protection uses `update` for existing sessions; manually calling `write()` is a different operation and must not bypass it. Application controllers use `ISession`; middleware handles persistence.

<a id="guarded-sessions"></a>

### Guarded sessions with Inertia

Enabling [Inertia pages](/en/inertia/configuration) also protects the shared web session middleware. When saving changes, Orionis compares the stored record with the one the request loaded. If two writers start with the same record, the first can succeed and the other can receive **409 Conflict**. If the ID was revoked, the stale write receives **401 Unauthorized**. A navigation response with `409` and `X-Inertia-Location` has a different meaning. Follow the [Inertia testing guide](/en/inertia/testing) to distinguish these cases.

A failed session save does not undo a payment or a database write made by the handler. Recheck the current user and domain state before attempting an operation again.

## Expiration, cleanup and backend changes

`SESSION_LIFETIME` sets the session lifetime in minutes. [Renewal configuration](/en/sessions/configuration-and-security/) controls when an unchanged payload is saved again and when its cookie is renewed.

An expired record is no longer valid even if it still exists physically. Memory, file and database reject expired records on read; file also discards corrupt files. Cache checks expiration and uses the repository's TTL, whose physical cleanup depends on the backend.

The `ISessionStore` contract in `orionis.session.contracts` uses async methods. `read(session_id)` returns a `SessionRecord` or `None`. `write(record)` creates or overwrites an entry, `update(record)` conditionally updates a live entry and returns a boolean, and `delete(session_id)` reports whether an entry was removed. A record carries `id`, `data` and `expires_at`. `expires_at` returns the deadline in the timezone from `config/app.py`. For example, the instant `2026-11-24T02:00:00Z` is presented as `2026-11-23T21:00:00-05:00` in `America/Bogota`. Renewal, TTL and collection compare instants and deadlines: a daylight-saving offset change does not change the instant. This is not a monotonic-clock guarantee during system-clock adjustments; keep server and backend clocks coordinated. `SessionManager` constructs the backend selected by its configured driver. Binding an `ISessionStore` in the container does not register an additional driver.

Stores provide `gc()` to collect expired records; in cache it is a no-op because expiration is delegated to the repository. The session manager does not schedule automatic bulk collection. If you need to remove expired files or rows that no longer receive reads, add explicit maintenance for the chosen storage.

Changing the driver, directory, cache repository, prefix or table changes where Orionis looks for sessions. Existing records are not migrated automatically. Plan the change knowing that existing cookies may no longer find their session.

Pass an isolated store and a session created by the test. Cleanup may affect other expired sessions.

```python
from orionis.session.contracts import ISessionStore


async def exercise_store(store: ISessionStore, session_id: str):
    record = await store.read(session_id)
    if record is None:
        return False
    updated = await store.update(record)
    await store.delete(session_id)
    await store.gc()
    return updated
```

### Check two processes with the same cookie

**Optional multi-process diagnostic.** This is not required to use sessions. Keep the current store and configuration. If the deployment already has two workers reachable in a controlled way, use them; the local ports below only illustrate an authorized diagnostic when two processes are actually needed, not another required server.

From the same project root, open two terminals. In the first, run:

```bash
uv run orionis serve --host 127.0.0.1 --port 8001 --no-reload
```

In the second:

```bash
uv run orionis serve --host 127.0.0.1 --port 8002 --no-reload
```

These are independent processes with the same configuration, like two workers for storage scope. `serve` has no `--workers` argument; separate ports direct each call to a known process. A load balancer does not guarantee alternating workers. Keep `127.0.0.1` in both URLs: using `localhost` for one changes the cookie host.

Create `app/console/commands/docs_try_session_storage_command.py` and run it from a third terminal. It keeps cookies in memory, obtains CSRF from the first process, writes and reads there, then queries the second. It prints neither the cookie nor CSRF token.

```python
"""Compare session persistence in two local Orionis processes."""

from http.cookiejar import CookieJar
import json
import sys
from typing import Any
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, OpenerDirector, Request, build_opener
from orionis.console.base import BaseCommand
from types import SimpleNamespace
from typing import ClassVar
from orionis.console import Argument
from asyncio import to_thread


def read_json(
    client: OpenerDirector,
    base: str,
    path: str,
    *,
    method: str = "GET",
    csrf: str | None = None,
) -> dict[str, Any]:
    """Send a local WEB request using the client's current cookies.

    Parameters
    ----------
    client : OpenerDirector
        Client retaining cookies in memory between both server ports.
    base : str
        Base URL of the selected local process.
    path : str
        Route to call below that base URL.
    method : str, optional
        HTTP method for this request.
    csrf : str or None, optional
        Session proof required for the modifying request.

    Returns
    -------
    dict[str, Any]
        Decoded JSON response.

    Raises
    ------
    ValueError
        If the base URL is not an HTTP or HTTPS loopback address.
    """
    target = urlsplit(base)
    if target.scheme not in {"http", "https"} or target.hostname != "127.0.0.1":
        message = "Use http://127.0.0.1 or https://127.0.0.1 and a local server port."
        raise ValueError(message)
    headers = {"Accept": "application/json"}
    if csrf is not None:
        headers["X-CSRF-Token"] = csrf
    # Restrict the scheme and host above before opening the local request.
    request = Request(  # noqa: S310
        base.rstrip("/") + path,
        headers=headers,
        method=method,
    )
    with client.open(request, timeout=15) as result:
        return json.load(result)


def main(options: SimpleNamespace) -> None:
    """Write through one process and read through both processes.

    Parameters
    ----------
    options : SimpleNamespace
        Values parsed by the native application command.

    Returns
    -------
    None
        Print preferences and process identifiers without printing credentials.
    """
    args = options
    client = build_opener(HTTPCookieProcessor(CookieJar()))
    proof = read_json(client, args.first, "/sessions/storage/csrf")
    saved = read_json(
        client,
        args.first,
        "/sessions/storage/preferences",
        method="PUT",
        csrf=proof["csrf"],
    )
    first = read_json(client, args.first, "/sessions/storage/preferences")
    second = read_json(client, args.second, "/sessions/storage/preferences")
    for label, payload in (
        ("Saved", saved),
        ("First process", first),
        ("Second process", second),
    ):
        sys.stdout.write(f"{label}: {payload}\n")


class DocsTrySessionStorageCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-session-storage"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="--first", default="http://127.0.0.1:8001"),
        Argument(name_or_flags="--second", default="http://127.0.0.1:8002"),
    ]

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        options = SimpleNamespace(
            first=self.getArgument("first"),
            second=self.getArgument("second"),
        )
        await to_thread(main, options)
        return 0
```

For an existing HTTPS setup, pass its two loopback HTTPS origins through `--first` and `--second`; the standard library verifies their certificates using the normal trust store. Keep Secure cookies enabled. The plain HTTP commands above apply to a local application whose current policy already permits HTTP.

```bash
uv run orionis docs:try-session-storage
```

`Saved` and `First process` should show `layout: compact` and the same PID; `Second process` should have a different PID. For a fresh session before expiry:

| Recipe selected in both processes | Layout read by the second |
| --- | --- |
| `memory` | `comfortable`: the first process's session is absent. |
| `file`, same physical directory | `compact`. |
| `cache` + `memory` | `comfortable`. |
| `cache` + `file`, same directory and prefix | `compact`. |
| `database`, same table in the same SQLite file | `compact`. |

Do not edit `.env` or cycle a running application’s driver to repeat the diagnostic. When evaluating an authorized storage migration, apply its deployment profile in a controlled way, prepare only missing tables and reload processes through their normal flow. Each client run uses a fresh cookie and needs no deletion of existing records. With `memory`, a cookie does not share the other process’s dictionary.
