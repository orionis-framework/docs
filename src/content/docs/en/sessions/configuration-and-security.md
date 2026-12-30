---
title: "Cookies, renewal and secure lifecycle"
description: "Configure every session setting, control cookies and expiration, and learn when to rotate or invalidate an HTTP session."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Declare session settings through `BootstrapSession` in the optional `config/session.py` file. Its fields inherit validation from `orionis.foundation.config.session.Session` and read environment values when the application's configuration is constructed.

Configure storage and the cookie before starting workers. The manager keeps those values throughout its lifetime; changing an environment variable does not reconfigure a request already in progress.

## Prepare configuration without confusing it with data

Use the [local session application](/en/sessions#session-demo): this walkthrough needs no user table or login. A **cookie** travels with the browser and contains an identifier; the server **store** retains the data associated with that identifier. `config/session.py` configures this mechanism; it does not contain one browser session's values.

The file is **optional**. Without it, the core builds `Session` using its `SESSION_*` environment variables. Both core and `BootstrapSession` use `memory` when `SESSION_DRIVER` is absent. An application can select `file` through `.env`, as our recipe does: that explicit value does not change the core default. Check your project's configuration before assuming its driver.

When `config/session.py` is absent and you want to edit Python configuration, run this from the application root:

```bash
uv run orionis bootstrap:config session
```

When the file already exists, edit its fields; retain one configuration class. This complete version shows all sixteen options and their variables. `SessionConfig` aliases **configuration**, distinct from the `Session` facade used below to manipulate data:

```python
from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.session import (
    SameSitePolicy,
    Session as SessionConfig,
    SessionDriver,
)


@dataclass(frozen=True, kw_only=True)
class BootstrapSession(SessionConfig):
    """Configure session storage and its browser cookie from environment values."""

    driver: str | SessionDriver = field(
        default_factory=lambda: Env.get("SESSION_DRIVER", SessionDriver.MEMORY),
    )
    lifetime: int = field(default_factory=lambda: Env.get("SESSION_LIFETIME", 120))
    expire_on_close: bool = field(
        default_factory=lambda: Env.get("SESSION_EXPIRE_ON_CLOSE", False),
    )
    track_previous_url: bool = field(
        default_factory=lambda: Env.get("SESSION_TRACK_PREVIOUS_URL", True),
    )
    renewal_interval: int = field(
        default_factory=lambda: Env.get("SESSION_RENEWAL_INTERVAL", 0),
    )
    files: str | None = field(
        default_factory=lambda: Env.get("SESSION_FILES", "storage/framework/sessions"),
    )
    connection: str | None = field(
        default_factory=lambda: Env.get("SESSION_DB_CONNECTION", None),
    )
    table: str | None = field(
        default_factory=lambda: Env.get("SESSION_DB_TABLE", "sessions"),
    )
    cache: str | None = field(
        default_factory=lambda: Env.get("SESSION_CACHE_STORE", None),
    )
    cookie: str = field(default_factory=lambda: Env.get("SESSION_COOKIE", "sessionid"))
    path: str = field(default_factory=lambda: Env.get("SESSION_PATH", "/"))
    domain: str | None = field(default_factory=lambda: Env.get("SESSION_DOMAIN", None))
    secure: bool = field(default_factory=lambda: Env.get("SESSION_SECURE", False))
    http_only: bool = field(default_factory=lambda: Env.get("SESSION_HTTP_ONLY", True))
    same_site: str | SameSitePolicy = field(
        default_factory=lambda: Env.get("SESSION_SAME_SITE", SameSitePolicy.LAX.value),
    )
    partitioned: bool = field(default_factory=lambda: Env.get("SESSION_PARTITIONED", False))
```

The flow is `.env` → `Env.get(...)` → validated entity → session manager. The application file does not need `cast()`: it does not convert runtime values. A value supplied directly in Python takes precedence over that field's environment default. When using `Application.withConfigSession(...)`, discovered local configuration for the same section takes precedence; avoid competing sources.

Restart workers after changing configuration. When using compiled configuration, also follow the [startup invalidation flow](/en/getting-started/architecture-and-lifecycle); an existing manager retains its store and cookie policy.

Merge these options into the existing bootstrap before startup. Preserve the other registrations and the single final call that creates the application.

```python
from orionis.foundation.contracts.application import IApplication



def configure(app: IApplication):
    return app.withConfigSession(lifetime=120)
```

## All configuration options

These are core and template defaults without environment overrides. Preserve the current effective policy; the local file profile below is only a configuration reference.

### Storage and duration

| Field and environment variable | Python type | Default | Purpose |
|---|---|---|---|
| `driver` · `SESSION_DRIVER` | `str` or `SessionDriver` | `"memory"` | Server store: `memory`, `file`, `database` or `cache`. Python configuration also accepts `SessionDriver` members. |
| `lifetime` · `SESSION_LIFETIME` | `int` | `120` | Record lifetime in **minutes** since its last persistence. An integer greater than zero. |
| `expire_on_close` · `SESSION_EXPIRE_ON_CLOSE` | `bool` | `False` | When `True`, omits `Max-Age` and issues a browser session cookie. The server record remains subject to `lifetime`. |
| `renewal_interval` · `SESSION_RENEWAL_INTERVAL` | `int` | `0` | Interval in **seconds** for renewing unchanged scalar data. `0` renews on every save of an active session. |
| `track_previous_url` · `SESSION_TRACK_PREVIOUS_URL` | `bool` | `True` | `SessionManager.tracksPreviousUrl` exposes this setting as a read-only boolean. The middleware remembers the URL of a GET/HEAD navigation with a 200–299 response, excluding AJAX and requests asking for JSON. |
| `files` · `SESSION_FILES` | `str` or `None` | `"storage/framework/sessions"` | Directory for the `file` driver. Relative paths resolve from the project root. Use a nonempty path when selecting that driver. |
| `connection` · `SESSION_DB_CONNECTION` | `str` or `None` | `None` | Database connection for the `database` driver; `None` uses the default connection. |
| `table` · `SESSION_DB_TABLE` | `str` or `None` | `"sessions"` | Table for the `database` driver. |
| `cache` · `SESSION_CACHE_STORE` | `str` or `None` | `None` | Store for the `cache` driver; `None` uses the default cache store. |

[`session:migrate`](/en/database/commands#session-migrate) prepares the configured SQL session table before requests arrive. It uses `SESSION_DB_CONNECTION` and `SESSION_DB_TABLE` even if another session driver is active, preserves existing sessions, and accepts no `--database`.

See [stores and concurrency](/en/sessions/stores-and-concurrency) to select a driver and prepare its dependencies.

### Cookie identity and scope

| Field and environment variable | Python type | Default | Purpose |
|---|---|---|---|
| `cookie` · `SESSION_COOKIE` | `str` | `"sessionid"` | Cookie name containing the session identifier. Must be a valid cookie name. |
| `path` · `SESSION_PATH` | `str` | `"/"` | Cookie path; must start with `/`. |
| `domain` · `SESSION_DOMAIN` | `str` or `None` | `None` | Omits `Domain` and restricts the cookie to the host issuing it. An explicit domain must be a nonempty string without leading/trailing dots or consecutive dots. |

### Security policy

| Field and environment variable | Python type | Default | Purpose |
|---|---|---|---|
| `secure` · `SESSION_SECURE` | `bool` | `False` | Adds `Secure` to restrict sending the cookie to HTTPS. |
| `http_only` · `SESSION_HTTP_ONLY` | `bool` | `True` | Adds `HttpOnly` to prevent JavaScript from reading the session cookie. |
| `same_site` · `SESSION_SAME_SITE` | `str` or `SameSitePolicy` | `"lax"` | Policy: `lax`, `strict` or `none`. Python configuration also accepts `SameSitePolicy`. `none` requires `secure=True`. |
| `partitioned` · `SESSION_PARTITIONED` | `bool` | `False` | Adds the `Partitioned` cookie attribute when enabled. Does not change the driver or partition server records. |

Boolean fields must be actual booleans in Python configuration. `renewal_interval` must be an integer between `0` and `lifetime * 60 - 1`. Driver names and SameSite policies are normalized to lowercase.

The `None` defaults in these tables are Python values: leave the default when you do not need that field. Avoid setting an empty domain or connection in the configuration file.

### Give each variable the correct type

`Env` prefixes belong to configuration, not to the final cookie value. Use `int:120` for an integer, `bool:false` for a boolean, and `null` for `None`.

The environment blocks below are configuration references for deliberate component changes, not prerequisites for these exercises. Preserve the application's current effective settings; do not copy a block over its environment or switch its default database, session or authentication policy to match a sample.

```dotenv
SESSION_LIFETIME=int:120
SESSION_RENEWAL_INTERVAL=int:300
SESSION_SECURE=bool:false
SESSION_DOMAIN=null
```

`SESSION_LIFETIME` is measured in **minutes**: `120` means two hours. `SESSION_RENEWAL_INTERVAL` is measured in **seconds**: `300` means five minutes. With a one-minute lifetime, the largest valid interval is `59`; `60` is rejected. The interval does not change the cookie's lifetime to five minutes.

For the SameSite `none` policy, write **`SESSION_SAME_SITE=str:none`**: `Env` interprets unprefixed `none` as `None`, which is not a valid policy. Similarly, when a name looks numeric, `SESSION_COOKIE=str:123` retains text; `SESSION_COOKIE=123` produces an integer and is rejected. Do not use `str:false` for a boolean option: it remains text.

| Invalid configuration | Reason |
| --- | --- |
| `SESSION_LIFETIME=int:0` | Lifetime must be greater than zero. |
| `SESSION_RENEWAL_INTERVAL=int:7200` with lifetime 120 | The interval must be shorter than the 7200-second lifetime. |
| `SESSION_SAME_SITE=str:none` with secure false | Core requires secure true for that policy. |
| Empty domain or connection string | Use `None` or a nonempty name. |
| `SESSION_FILES=null` with the `file` driver | The manager needs an actual path to construct that store; retain its default path. |

Correct type and range failures in configuration. Do not catch them and silently continue with a different cookie or store.

## Configuration example

### Practice with files and local HTTP

This block documents an optional local deployment profile; do not copy it over the existing application’s `.env` or change its current driver/cookie policy merely to run a controller. `file` retains data across process reloads on the same machine. Its directory resolves from the application root and must be writable by the process; do not publish it as static files.

```dotenv
SESSION_DRIVER=file
SESSION_FILES=storage/framework/sessions
SESSION_LIFETIME=int:120
SESSION_EXPIRE_ON_CLOSE=bool:false
SESSION_RENEWAL_INTERVAL=int:300
SESSION_TRACK_PREVIOUS_URL=bool:true
SESSION_COOKIE=orionis_session_demo
SESSION_PATH=/
SESSION_DOMAIN=null
SESSION_SECURE=bool:false
SESSION_HTTP_ONLY=bool:true
SESSION_SAME_SITE=lax
SESSION_PARTITIONED=bool:false
```

The `file` driver does not need `session:migrate`. `memory` also supports experiments, but its records belong to one process and disappear on restart; another worker does not share that dictionary. For SQL, cache, or deployments with multiple processes or hosts, choose the appropriate scope in [stores and concurrency](/en/sessions/stores-and-concurrency).

### Adjust the cookie for a site served over HTTPS

With HTTPS operational, this variant uses a host-only cookie, a 30-minute lifetime, and the corresponding attributes. Retain the store chosen for your deployment:

```dotenv
SESSION_COOKIE=__Host-sessionid
SESSION_PATH=/
SESSION_DOMAIN=null
SESSION_SECURE=bool:true
SESSION_HTTP_ONLY=bool:true
SESSION_SAME_SITE=lax
SESSION_PARTITIONED=bool:false
SESSION_LIFETIME=int:30
SESSION_RENEWAL_INTERVAL=int:300
SESSION_EXPIRE_ON_CLOSE=bool:false
```

The `__Host-` prefix requires `Secure`, `Path=/`, and no `Domain` in supporting browsers. `HttpOnly` prevents JavaScript from reading that cookie; `fetch` requests can still send it. `SameSite` controls cross-site sending. When using `Partitioned`, also configure `Secure`; emitting it does not prove browser acceptance. See [MDN's Set-Cookie attributes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).

Core validates types, names, and `SameSite=none` with secure; it does not enforce every prefix rule or enable Secure when selecting Partitioned. Check the accepted cookie in browser tools. Changing its name, domain, or path also changes which cookie each request receives: plan the transition for existing sessions.

Choose `strict` when the flow needs tighter cross-site navigation restrictions; first check incoming links and login flows. When a case needs `none`, use `SESSION_SAME_SITE=str:none` together with HTTPS and `SESSION_SECURE=bool:true`. Retain CSRF for cookie-authenticated changes. These settings also need an appropriate access policy and store; they are not an absolute security guarantee.

## How a request proceeds

Session middleware is integrated into the normal **WEB** route chain. It restores the record, ages flash data, exposes the session as `request.state.session` and registers `ISession` in the request's container. It then allows the remaining middleware and the controller to run.

When the response returns, it applies attached flash data, updates the navigation URL when eligible, and saves the session before sending the response.

```mermaid
flowchart TD
    accTitle: Orionis HTTP session lifecycle
    accDescr: A WEB route restores state, runs the controller, and persists or invalidates before sending the response.
    A["WEB request: session cookie"] --> B["Restore valid record or create lazy session"]
    B --> C["Age flash data and bind ISession to request scope"]
    C --> D["CSRF, identity, route middleware and controller"]
    D --> E["Apply response flash and record eligible navigation"]
    E --> F{"Invalidated?"}
    F -- Yes --> G["Delete record and expire cookie"]
    F -- No --> H{"Active and persistence needed?"}
    H -- No --> I["Return response without session renewal"]
    H -- Yes --> J["Rotate ID if requested, then persist"]
    J --> K["Attach session cookie"]
    G --> L["Send response"]
    I --> L
    K --> L
```

A missing cookie, malformed identifier or missing/expired record produces a new lazy session. The incoming identifier is validated before querying the store. The first write activates the session and generates its identifier.

**A controller that only reads does not imply that the request cannot create a session.** CSRF protection can store its token, and navigation tracking can write the URL. API routes do not restore or save sessions automatically; use the WEB context for this section's examples.

## Expiration and renewal

When persisting a session, Orionis sets its expiration to `now + lifetime`. With `expire_on_close=False`, the cookie receives `Max-Age=lifetime * 60`. With `True`, it omits `Max-Age`; the server record still expires, and closing the browser does not execute immediate deletion in the store.

A browser can restore session cookies with its previous session; closing a window is not reliable logout. See [MDN Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).

With `renewal_interval=0`, every response for an active session saves it and renews the cookie. With a positive interval, a restored session containing only immutable scalars can retain its expiration and skip the write and `Set-Cookie` until renewal is due. The deadline is checked when the response is ready.

New sessions, changes, flash aging and rotation requests still persist. Payloads containing lists, dictionaries or other nonscalar values are also saved conservatively because they can change through a reference without setting `dirty`. Reading a session still queries its store; the interval reduces renewals, not reads.

Tracking a different URL also changes data. The interval therefore optimizes unchanged sessions; it does not promise that every request waits that many seconds before saving.

## Rotate or invalidate from a controller

`regenerate()` requests a new identifier **while keeping the data**. The change is deferred: the manager deletes the old record, assigns another ID and persists when processing the response. Do not use `Session.id` inside the controller as though it were already the rotated identifier.

`invalidate()` clears data and requests record deletion and cookie expiration. `clear()` only clears values; it retains the session identifier and does not invalidate the session.

### Compare the four operations

| Operation | Data | Identifier and record | CSRF |
| --- | --- | --- | --- |
| Renewal during save | Retained. | Same ID; expiration moves when persistence is required. | Retained. |
| `regenerate()` | Retained, including internal values. | Requests deletion of the old ID and persistence under another when processing the response. | Retained unless other code replaces it. |
| `clear()` | All values removed, including internal ones. | Does not request revocation; retains the ID. | Removed from data; a later WEB request creates another. |
| `invalidate()` | Removed. | Requests record deletion and cookie expiration. | Removed; a later session has another proof. |

Rotation performs separate deletion and persistence operations; it is not an atomic transaction between the two IDs. The [concurrency guide](/en/sessions/stores-and-concurrency) explains simultaneous responses and why a late request must not resurrect a revoked record.

### Create a demonstration controller

Perform this exercise as a guest in the local application, without an authenticated account. Create `app/http/controllers/session_lifecycle_controller.py`. `status` receives state through `ISession`; the other actions use the `Session` facade. Both access the same request object. Responses expose only an allowed value, not the entire payload or identifier.

```python
from orionis.http import JSONResponse, Request, response
from orionis.session.contracts import ISession
from orionis.support.facades import Session


class SessionLifecycleController:
    """Demonstrate session changes without exposing session identifiers."""

    async def status(self, request: Request, session: ISession) -> JSONResponse:
        """
        Return the demonstration value and the current request's CSRF proof.

        Parameters
        ----------
        request : Request
            WEB request prepared by the session and CSRF middleware.
        session : ISession
            State bound to this request by the framework.

        Returns
        -------
        JSONResponse
            Allowlisted state and a CSRF proof for the next same-origin POST.
        """
        return response.json(
            {
                "theme": session.get("lifecycle_theme"),
                "csrf": request.csrfToken(),
                "rotation_pending": session.wantsRegenerate,
                "invalidated": session.invalidated,
            },
            headers={"Cache-Control": "no-store, private"},
        )

    async def remember(self) -> JSONResponse:
        """
        Store the theme used to observe persistence across requests.

        Returns
        -------
        JSONResponse
            Receipt for a change saved by the session middleware.
        """
        Session.put("lifecycle_theme", "dark")
        return response.json({"message": "Theme saved."})

    async def rotate(self) -> JSONResponse:
        """
        Request a new identifier while retaining the current session data.

        Returns
        -------
        JSONResponse
            Pending rotation flag and the retained demonstration value.
        """
        Session.regenerate()
        return response.json({
            "rotation_pending": Session.wantsRegenerate,
            "theme": Session.get("lifecycle_theme"),
        })

    async def clear(self) -> JSONResponse:
        """
        Clear data without requesting identifier revocation.

        Returns
        -------
        JSONResponse
            Empty demonstration value and the false invalidation flag.
        """
        Session.clear()
        return response.json({
            "theme": Session.get("lifecycle_theme"),
            "invalidated": Session.invalidated,
        })

    async def invalidate(self) -> JSONResponse:
        """
        Request record deletion and cookie expiration for this guest session.

        Returns
        -------
        JSONResponse
            Invalidation flag before middleware deletes the record.
        """
        Session.invalidate()
        return response.json({"invalidated": Session.invalidated})
```

Append these routes to `routes/web.py`, already registered in `bootstrap/app.py`. Do not mark them `.public` or move them to `routes/api.py`: they need automatic session and CSRF handling.

```python
from app.http.controllers.session_lifecycle_controller import (
    SessionLifecycleController,
)
from orionis.support.facades import Route


Route.group(prefix="/sessions/lifecycle", routes=[
    Route.get("/status", [SessionLifecycleController, "status"]),
    Route.post("/remember", [SessionLifecycleController, "remember"]),
    Route.post("/rotate", [SessionLifecycleController, "rotate"]),
    Route.post("/clear", [SessionLifecycleController, "clear"]),
    Route.post("/invalidate", [SessionLifecycleController, "invalidate"]),
])
```

Check that `uv run orionis route:list` lists five routes under `/sessions/lifecycle`. Using the current server and origin, optionally open `/sessions/lifecycle/status`: expect `200`, `theme: null`, and a `csrf` proof. The browser retains the HttpOnly cookie even though `document.cookie` cannot read it. The demonstration proof is delivered with `Cache-Control: no-store, private` for subsequent requests by the same client; do not log it.

### Test the lifecycle with a cookie-retaining client

Create `app/console/commands/docs_try_session_lifecycle_command.py`. Use the running application's origin in `BASE_URL`. The command reads its current `session.cookie` configuration; `--cookie-name` is available only for an explicit client-side override. The client retains secrets in memory and prints comparisons, not their values:

```python
"""Verify the local session lifecycle without printing cookies or CSRF values."""

from http import HTTPStatus

from http.cookiejar import CookieJar
import json
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, OpenerDirector, Request, build_opener
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from types import SimpleNamespace
from typing import ClassVar
from orionis.console import Argument
from asyncio import to_thread


BASE_URL = "http://127.0.0.1:8000"


def send(
    client: OpenerDirector,
    action: str,
    *,
    method: str = "GET",
    csrf: str | None = None,
) -> tuple[int, dict[str, object]]:
    """Send a lifecycle request and decode its JSON response.

    Parameters
    ----------
    client : OpenerDirector
        Client retaining the demonstration session cookie.
    action : str
        Lifecycle action below the configured application URL.
    method : str, optional
        HTTP method to send.
    csrf : str or None, optional
        Proof obtained through the same client's status request.

    Returns
    -------
    tuple[int, dict[str, object]]
        HTTP status and the decoded response, including expected errors.
    """
    headers = {"Accept": "application/json"}
    if csrf is not None:
        headers["X-CSRF-Token"] = csrf
    # Open only requests below the configured fixed HTTP(S) application origin.
    request = Request(  # noqa: S310
        BASE_URL + "/sessions/lifecycle/" + action,
        data=b"" if method == "POST" else None,
        headers=headers,
        method=method,
    )
    try:
        result = client.open(request, timeout=15)
    except HTTPError as error:
        result = error
    with result:
        return result.status, json.loads(result.read())


def proof(client: OpenerDirector) -> str:
    """Read a CSRF proof from the client's current session.

    Parameters
    ----------
    client : OpenerDirector
        Client retaining the cookie belonging to the requested proof.

    Returns
    -------
    str
        CSRF proof for a subsequent lifecycle POST.

    Raises
    ------
    RuntimeError
        If the status endpoint does not return a usable proof.
    """
    status, snapshot = send(client, "status")
    token = snapshot.get("csrf")
    if status != HTTPStatus.OK or not isinstance(token, str):
        message = "The WEB status route did not provide a CSRF proof."
        raise RuntimeError(message)
    return token


def identifier(jar: CookieJar, cookie_name: str) -> str | None:
    """Read the local recipe's session identifier for private comparisons.

    Parameters
    ----------
    jar : CookieJar
        Cookie jar used by this local demonstration.
    cookie_name : str
        Name configured through SESSION_COOKIE in the application.

    Returns
    -------
    str or None
        Session identifier retained only in client memory.
    """
    return next((cookie.value for cookie in jar if cookie.name == cookie_name), None)


def main(options: SimpleNamespace) -> None:
    """Compare persistence, rotation, clearing and invalidation on a local server.

    Parameters
    ----------
    options : SimpleNamespace
        Values parsed by the native application command.

    Returns
    -------
    None
        Print statuses and comparisons without exposing credential values.
    """
    cookie_name = options.cookie_name
    jar = CookieJar()
    client = build_opener(HTTPCookieProcessor(jar))
    csrf = proof(client)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Without CSRF:", send(client, "remember", method="POST")[0])  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Remember:", send(client, "remember", method="POST", csrf=csrf)[0])  # noqa: T201
    before_rotation = identifier(jar, cookie_name)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Rotate:", send(client, "rotate", method="POST", csrf=csrf)[0])  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Identifier changed:", identifier(jar, cookie_name) != before_rotation)  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("CSRF retained:", proof(client) == csrf)  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Theme retained:", send(client, "status")[1]["theme"] == "dark")  # noqa: T201
    before_clear = identifier(jar, cookie_name)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Clear:", send(client, "clear", method="POST", csrf=csrf)[0])  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Identifier retained:", identifier(jar, cookie_name) == before_clear)  # noqa: T201
    csrf = proof(client)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Theme cleared:", send(client, "status")[1]["theme"] is None)  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Invalidate:", send(client, "invalidate", method="POST", csrf=csrf)[0])  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Cookie removed:", identifier(jar, cookie_name) is None)  # noqa: T201
    proof(client)
    # Print only synthetic demonstration results through the CLI output stream.
    print("New session:", identifier(jar, cookie_name) not in (None, before_clear))  # noqa: T201


class DocsTrySessionLifecycleCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-session-lifecycle"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="--cookie-name", default=None),
    ]

    async def handle(self, app: IApplication) -> int:
        """Run the example inside the current application runtime.

        Parameters
        ----------
        app : IApplication
            Application supplying the effective session cookie name.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        options = SimpleNamespace(
            cookie_name=self.getArgument("cookie_name")
            or str(app.config("session.cookie")),
        )
        await to_thread(main, options)
        return 0
```

In another terminal, while the server remains running:

```bash
uv run orionis docs:try-session-lifecycle
```

When the application uses another name, pass `--cookie-name` with its `SESSION_COOKIE` value, for example `uv run orionis docs:try-session-lifecycle --cookie-name sessionid`. The name must match configuration; it is not the secret identifier.

Expected results:

```text
Without CSRF: 419
Remember: 200
Rotate: 200
Identifier changed: True
CSRF retained: True
Theme retained: True
Clear: 200
Identifier retained: True
Theme cleared: True
Invalidate: 200
Cookie removed: True
New session: True
```

After `clear`, the client reads `status` to obtain a new CSRF proof before invalidating. Reusing the removed proof would make the next POST fail with `419`. The `rotate` response still says `rotation_pending: true` because it was built before saving; the same response's cookie already contains the new ID. The `invalidate` response expires the cookie; the next status request creates another session.

### Distinguish session data from authenticated state

Use `await Auth.logout()` to [end authenticated access](/en/authentication/session-authentication). It coordinates session data, the request's identity context, and the remember-me cookie. `Session.clear()` and `Session.invalidate()` act on data: an already-resolved identity can remain in that request's context, and a remember-me credential may restore access later. Remove a preference with `forget("lifecycle_theme")` rather than clearing internal state.

Native login requests rotation and explicitly replaces CSRF; clients must therefore obtain a fresh proof after login. This exercise only rotates guest state and retains its CSRF. Do not implement another login flow by storing `user_id` manually.

Call this from an authenticated web action.

```python
from orionis.session.contracts import ISession
from orionis.support.facades import Auth


async def sign_out(session: ISession):
    session.forget("draft")
    await Auth.logout()
```

### Respect response and scope boundaries

- **API and `.public`:** neither has automatic WEB session handling. Booting `Application` does not establish an `ISession` binding; injecting it or using the facade outside its scope fails. Register the route as WEB when it needs session cookies.
- **Streaming and SSE:** change state before returning the controller's response. Middleware persists and sets cookies before iterating the body; mutating session state inside a streaming generator is too late and does not cause a second save. Headers cannot change once sent either.
- **WebSocket:** its connection chain does not run HTTP session middleware. Do not assume `ISession`, cookie renewal, or persistence after every message. Follow the [WebSocket profile](/en/realtime) and design authentication explicitly.
- **Background tasks:** do not capture a request's facade or session object for later use. Its binding closes with the operation; pass only required application data to an independent service.

## Failures and usage considerations

- Do not construct a new session in every controller or share an instance across requests. Use [the facade or `ISession` injection](/en/sessions/state-and-flash).
- Middleware owns `SessionManager.start()`, `save()` and `abort()`, which are asynchronous infrastructure operations. Controller data operations are synchronous; do not save a second time manually.
- A controller exception transformed into a response can still persist flash data and session changes. If the request cannot produce a response or is cancelled, `abort()` deletes identifiers marked for invalidation or replacement without issuing a new cookie.
- A restored record revoked by another request is not recreated by a late update. See [concurrency](/en/sessions/stores-and-concurrency) for the scope of this protection.
- The cookie transports the identifier, not the entire payload. Session stores do not automatically encrypt every payload; keep stored data limited to what you need.
- `HttpOnly` protects reading the cookie from scripts and does not replace CSRF protection. The session cookie and optional `XSRF-TOKEN` cookie serve different purposes.

If a session is not retained across requests, inspect `Set-Cookie`, the cookie sent by the next request, its domain/path, `Secure` and the selected driver. If a state-changing WEB request fails CSRF validation, use a token from that same session. Actual backend errors propagate; they are not hidden by issuing a cookie promising data that could not be saved.

Only test the adapter lifecycle outside automatic session middleware.

```python
from orionis.session.manager import SessionManager
from orionis.http import Request, JSONResponse


async def test_session(manager: SessionManager, request: Request):
    session = await manager.start(request)
    try:
        session.put("step", 1)
        response = JSONResponse({"step": 1})
        await manager.save(response, session)
        return response
    except Exception:
        await manager.abort(session)
        raise
```

### Inspect pending lifecycle changes

`session.isNew`, `session.invalidated`, and `session.wantsRegenerate` are synchronous boolean properties. They distinguish a session not yet persisted under its current identifier, a requested invalidation, and a requested identifier rotation. `regenerate()` and `invalidate()` schedule storage work for middleware; inspecting these flags does not persist anything. Use them when integrating custom response behavior, and let the normal WEB session layer own saving and cookie updates.
