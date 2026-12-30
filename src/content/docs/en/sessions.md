---
title: "HTTP sessions"
description: "Keep state across web requests with server-side sessions, dependency injection, cookies and flash data."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


A session remembers small values across requests from the same browser. For example, one page stores a selected theme and another retrieves it. Data stays on the server; the browser keeps a cookie containing a random identifier used to locate that record.

Storing `theme="dark"` neither authenticates a user nor grants permissions. Sessions also support login and CSRF protection, but those tasks have their own controls. Use [session authentication](/en/authentication/session-authentication) for identities, passwords, and logout.

## Vocabulary for the walkthrough

| Concept | Meaning here |
| --- | --- |
| Request | One HTTP call, such as the GET opening the form or POST submitting it. |
| Session cookie | Identifier the browser returns to the server. It does not contain `theme`, a complete account, or a password. |
| Store or driver | Where the server retains the record: memory, files, cache, or a database. |
| Request session | The `ISession` object supplied to the controller to read and change state. |
| Persistent session value | A value read with `get()` and written with `put()`; retained while the session and store retain it. |
| Flash value | A notice or form input available during the current request and the next request loading that session. |

The example needs no user account. You will build an anonymous preferences form, submit it with CSRF, and verify which values remain and which disappear.

<a id="session-demo"></a>

<a id="prepare-the-example-project"></a>

## Use the current project

Use the current application's WEB runtime and existing session configuration. Keep its driver, store, cookie name, lifetime, renewal policy and HTTPS settings. Do not change a live application's cookie or switch its storage to follow this form example. Memory retains state within its own process; file/cache/database stores have the scope described in the driver guide.

Add the controller, template and routes below only where they are missing. Retain the existing `web` registration in `app.withRouting(...)`; use the application's configured view paths. The example needs no account or new database tables when its current store is already operational. Use the running server's origin in browser/client requests; do not start another server on an occupied port.

Merge these options into the existing bootstrap before startup. Preserve the other registrations and the single final call that creates the application.

```python
from orionis.foundation.contracts.application import IApplication



def configure(app: IApplication):
    return app.withRouting(web="routes/web.py")
```

## How sessions integrate with HTTP

Define stateful endpoints in `routes/web.py`. The WEB pipeline restores the session before route middleware and the controller, and saves it while preparing the response. The browser returns its cookie on later calls to the same host within the configured scope.

```mermaid
flowchart TD
    accTitle: Session during a web request
    accDescr: A cookie locates server-side state; the controller uses its request session and middleware persists changes before sending the response.
    A["Request and session cookie"] --> B["Restore a live record or create an empty session"]
    B --> C["Age flash and bind ISession to the request"]
    C --> D["CSRF, WEB identity and controller"]
    D --> E["Apply response flash and eligible navigation"]
    E --> F["Save or invalidate the record and update its cookie"]
    F --> G["Send the response to the browser"]
```

`StartSessionMiddleware` and `SessionManager` coordinate this work. Do not construct another `Session()`, call `save()`, or register the middleware again on an ordinary WEB route. State belongs to this request; the store lets a later request reconstruct it.

An isolated read from a new session does not generate an identifier. However, CSRF and navigation tracking can write state even when your controller only reads. The form's first GET can therefore create a session and send a cookie.

API routes do not automatically restore or save sessions. Also, `.public` skips automatic session, CSRF, and identity setup; a route allowing guests can retain the WEB profile, as this form does. Do not mark these routes `.public` or move them to API to remove a CSRF error. See [HTTP routes and profiles](/en/http/routing).

This is an adapter example. The web middleware already persists sessions for controllers.

```python
from orionis.session.manager import SessionManager


async def finish_request(manager: SessionManager, response, session):
    await manager.save(response, session)
    return response
```

## First example: remember a preference

### 1. Create the controller

Create `app/http/controllers/theme_controller.py`:

```python
from orionis.http import HTMLResponse, RedirectResponse, Request, response
from orionis.http.base import BaseController
from orionis.session.contracts import ISession
from orionis.support.facades import View


class ThemeController(BaseController):
    """Remember a browser's theme and report the result of form submissions."""

    async def show(self, session: ISession) -> HTMLResponse:
        """Render the saved theme and the current flash notice.

        Parameters
        ----------
        session : ISession
            Current WEB session supplied by the container.

        Returns
        -------
        HTMLResponse
            Theme form with a CSRF field and private response headers.
        """
        return await View.make(
            "preferences.theme",
            headers={"Cache-Control": "no-store, private"},
            theme=session.get("theme", "system"),
            notice=session.getFlash("notice"),
        )

    async def store(self, request: Request, session: ISession) -> RedirectResponse:
        """Validate the submitted theme and queue one flash notice.

        Parameters
        ----------
        request : Request
            Current WEB request containing the URL-encoded HTML form.
        session : ISession
            Current WEB session receiving the submitted preference.

        Returns
        -------
        RedirectResponse
            A 303 response whose notice is shown on the next session request.
        """
        values = await request.formUrlEncoded()
        theme = values.get("theme")
        if theme not in ("system", "light", "dark"):
            notice = "Choose a supported theme."
        else:
            session.put("theme", theme)
            notice = "Theme saved."
        result = response.redirect("/preferences/theme", 303).withFlash(
            "notice", notice,
        )
        result.setHeader("Cache-Control", "no-store, private")
        return result
```

`ISession` uses dependency injection: Orionis supplies the request session to the annotated parameter. Its data methods are **synchronous**: `session.put()` and `get()` do not use `await`, even inside an `async` action. Reading the body and rendering the view are awaited.

`show` reads the theme or uses `system` when no value exists. `store` accepts only `system`, `light`, or `dark`; invalid values retain the previous theme and prepare a different notice. `withFlash()` attaches the notice to the response for middleware to write once. Do not repeat `session.flash()` for the same notice.

### 2. Register WEB routes

Append to `routes/web.py`, without duplicating existing declarations:

```python
from app.http.controllers.theme_controller import ThemeController
from orionis.support.facades import Route


Route.get("/preferences/theme", [ThemeController, "show"])
Route.post("/preferences/theme", [ThemeController, "store"])
```

The GET route displays the form. POST changes state and returns 303 so the browser performs a GET afterward. Neither requires authentication: each visitor can choose a theme in their own session.

### 3. Create the template and form

Create `resources/views/preferences/theme.html`:

```jinja
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Theme preference</title>
</head>
<body>
    <h1>Theme preference</h1>
    {% if notice %}
        <p role="status">{{ notice }}</p>
    {% endif %}
    <form method="post" action="/preferences/theme">
        {% csrf %}
        <label for="theme">Theme</label>
        <select id="theme" name="theme">
            {% for value in ["system", "light", "dark"] %}
                <option value="{{ value }}"
                        {% if theme == value %}selected{% endif %}>{{ value }}</option>
            {% endfor %}
        </select>
        <button type="submit">Save</button>
    </form>
</body>
</html>
```

`View.make("preferences.theme", ...)` finds `preferences/theme.html` under the views directory. `show` supplies `theme` and `notice`. `{% csrf %}` adds the field validated by the WEB pipeline on POST; it is not an authentication cookie. The HTML form sends `application/x-www-form-urlencoded`, read by `request.formUrlEncoded()`.

### 4. Run and verify each step

**Optional verification.** Use the existing server and origin. Trying the form requires no restart, store change or additional port. Only when the server is stopped, the following invocation illustrates normal startup; retain the project’s command and TLS.

```bash
uv run orionis serve
```

Visit `/preferences/theme` on the current application’s origin. `http://127.0.0.1:8000` is only a sample origin, not a required listener or port.

| Step | Expected result |
| --- | --- |
| Open the page in a new browser | HTTP 200, `system` selected, no notice. The browser can receive its configured session cookie. |
| Select `dark` and press **Save** | POST 303 and GET 200; `dark` remains selected and `Theme saved.` appears. |
| Reload the page | `dark` remains selected; the notice is gone. |
| Open another tab in that browser | It shares the selection because it shares the cookie. A tab is not an independent session. |
| Open a private window without that cookie | Starts with `system`; the two browsers do not share preferences. |
| Optional controlled restart, only when appropriate for your environment | With `file`, the same cookie, and a still-live record, `dark` returns. A new `memory` process does not retain its record. |

Keep the same host during the exercise: `localhost` and `127.0.0.1` have different cookies. Inspect 303/200 statuses and `Set-Cookie` in the browser developer tools Network panel without sharing or copying the cookie value. An HttpOnly cookie not being readable through `document.cookie` is expected.

Reading `getFlash()` does not consume a notice: advancing requests expires it. An additional request to another WEB route loading the session can also advance that lifecycle. A session is neither a notification queue nor permanent business storage.

## Access the current session

The `ISession` annotation, the `Session` facade from `orionis.support.facades`, and `request.state.session` access the same request session. The [state and flash guide](/en/sessions/state-and-flash) provides complete files and routes for each alternative, plus forms with old input and errors.

Do not resolve `ISession` at provider boot or keep it in a singleton. Commands, jobs, MCP servers, and WebSocket connections do not automatically receive this HTTP session lifecycle. A unit test can construct `orionis.session.session.Session`, but that alone neither loads a cookie nor persists data.

```python
from orionis.session.contracts import ISession


def save_notice(session: ISession):
    session.flash("notice", "Saved")
    return "draft" in session.all()
```

## Choose where each value belongs

| Need | Mechanism |
| --- | --- |
| Share information during one request | `request.state`. |
| Remember a browser preference across requests | `ISession.put()` and `ISession.get()`. |
| Display a notice or repopulate a form after a redirect | Flash values and form helpers. |
| Keep business information permanently | Your database or domain service. |
| Identify the authenticated user | Authentication guards and services. |

Store small values supported by the driver: strings, numbers, booleans, lists, and simple dictionaries. Avoid passwords, secrets, and complete ORM models. Session payloads are not automatically encrypted, and `all()` includes internal state: do not return its complete contents to clients.

## Diagnose the first example

| Problem | What to check |
| --- | --- |
| `/preferences/theme` returns 404 | The declarations are in `routes/web.py`, the file is registered, and the process loaded the changes. |
| `preferences.theme` cannot be found | `resources/views/preferences/theme.html` exists and its directory is configured for views. |
| POST 419 | The cookie and CSRF belong to the same browser, the generated field was submitted, and the host did not change. A Secure cookie needs the HTTPS context required by its client. |
| Always returns to `system` | The client retains and resends its cookie, and the process uses the same store and path. Check directory permissions, expiration, and driver selection. |
| Notice disappears before being displayed | Another WEB request could have loaded the session; flash lasts until the next lifecycle advance, not a particular read. |
| `ISession` is unavailable | The call runs within an ordinary WEB route and scope, not API, `.public`, boot, or later background work. |

Continue with these guides:

- [Data and form flash](/en/sessions/state-and-flash): public state operations, DI/facade/Request access, and complete forms.
- [Storage](/en/sessions/stores-and-concurrency): driver configuration, SQL preparation, and behavior across processes and concurrent requests.
- [Configuration and lifecycle](/en/sessions/configuration-and-security): all sixteen settings, cookies, expiration, renewal, rotation, and invalidation.
