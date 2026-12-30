---
title: "User state and form flash data"
description: "Access the session through injection or its facade, keep browser state and recover form input, errors and notices after a redirect."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


A session keeps small preferences or temporary state between requests made by the same browser. This tutorial builds a draft form, notices, and four ways of accessing its session. The cookie contains an opaque identifier; the draft is stored by the configured server-side driver, not inside that cookie. Use a database or another domain store for records that must remain permanent.

Start with [the local session application](/en/sessions#session-demo). Use its existing dependencies, key, session driver, cookie policy and WEB routing registration. These examples allow anonymous visitors: they need no `User` model, login, `auth:migrate`, or business table. Keep the browser's cookie throughout the exercise. A database session store requires its own preparation, explained in [storage](/en/sessions/stores-and-concurrency).

Integrate the files and append routes to the already registered WEB file, preserving its other routes. These operations need the automatic session and CSRF profile: do not make them `.public` or move them to API. Use the current server, origin and cookie policy; reload that process through its normal flow only when required by the changes.

Rendered forms and notices use `Cache-Control: no-store, private` because their HTML contains per-browser input, errors, or CSRF. This response-cache policy does not encrypt or otherwise protect payloads stored by the server-side session driver.

## Accessing the current session

Create `app/http/controllers/session_access_controller.py`. The controller compares the same request binding through constructor injection, method injection, the facade, and request state:

```python
from orionis.http import JSONResponse, Request, response
from orionis.http.base import BaseController
from orionis.session.contracts import ISession
from orionis.support.facades import Session


class SessionAccessController(BaseController):
    """Compare the public ways to read one request's session."""

    def __init__(self, session: ISession) -> None:
        """
        Retain the session injected for this controller invocation.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        None
            Store the request-scoped dependency.
        """
        self._session = session

    async def readConstructor(self) -> JSONResponse:
        """
        Read a preference through the constructor dependency.

        Returns
        -------
        JSONResponse
            Selected locale or the application fallback.
        """
        return response.json({"locale": self._session.get("locale", "en")})

    async def readAction(self, session: ISession) -> JSONResponse:
        """
        Compare method injection with the constructor dependency.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        JSONResponse
            Locale and confirmation that both dependencies are the same object.
        """
        return response.json({
            "locale": session.get("locale", "en"),
            "same_session": session is self._session,
        })

    async def readFacade(self) -> JSONResponse:
        """
        Read the request binding through the scoped facade.

        Returns
        -------
        JSONResponse
            Locale and confirmation of the facade binding.
        """
        return response.json({
            "locale": Session.get("locale", "en"),
            "same_session": Session.scopedInstance() is self._session,
        })

    async def readRequest(self, request: Request) -> JSONResponse:
        """
        Read the session attached by WEB middleware.

        Parameters
        ----------
        request : Request
            Current WEB request with session and CSRF state.

        Returns
        -------
        JSONResponse
            Locale and confirmation of the request-state binding.
        """
        current: ISession = request.state.session
        return response.json({
            "locale": current.get("locale", "en"),
            "same_session": current is self._session,
        })
```

### Constructor injection

The container constructs the controller inside the WEB request and supplies `ISession` to `__init__`. `readConstructor()` uses that dependency. Do not construct the session yourself, register this controller as a singleton, or retain its request dependency in a background task.

### Action injection

The `session: ISession` annotation on `readAction()` requests method injection. It receives the same object as the constructor, so `same_session` is `true`. This identity comparison is within one request; different requests have independent runtime objects even when they restore the same stored data.

### Session facade

`Session` from `orionis.support.facades` resolves the scoped binding. `get()`, `put()`, and the other state operations are synchronous; do not write `await Session.get(...)`. `Session.scopedInstance()` is also synchronous. `await Session.resolve()` is an alternative for obtaining that same object; importing the facade or booting an application alone does not create a usable session outside its request scope.

```python
from orionis.session.contracts import ISession
from orionis.support.facades import Session


async def current_draft(app):
    session = await Session.resolve()
    assert session is await app.make(ISession)
    return session.get("draft")
```

### Through Request

`StartSessionMiddleware` attaches the bound object to `request.state.session` before the controller. On these WEB routes, it is the same `ISession`; this property is not a mechanism for enabling sessions on an ordinary API route.

Append this to `routes/web.py`:

```python
from app.http.controllers.session_access_controller import SessionAccessController
from orionis.support.facades import Route


Route.group(prefix="/sessions/access", routes=[
    Route.get("/constructor", [SessionAccessController, "readConstructor"]),
    Route.get("/action", [SessionAccessController, "readAction"]),
    Route.get("/facade", [SessionAccessController, "readFacade"]),
    Route.get("/request", [SessionAccessController, "readRequest"]),
])
```

Open `/sessions/access/constructor`: expect `200` and `{"locale":"en"}` when that preference is absent. `/sessions/access/action`, `/facade`, and `/request` each return `200`, the same fallback, and `"same_session":true`. Only explicitly selected public values are returned, never the entire session or its identifier.

## Reading, writing and removing data

All these operations are synchronous. Mutators return `None`; do not chain them like response builders.

| Method | Meaning |
| --- | --- |
| `get(key, default=None)` | Read the exact key or the default. |
| `put(key, value)` | Store a changed value and activate lazy state when necessary. |
| `has(key)` | Test presence, including a key whose value is `None`. |
| `forget(key)` | Remove that key if present. |
| `all()` | Copy the outer mapping, including framework-owned values. |
| `clear()` | Remove all values without requesting identifier revocation. |

For a state-only check, execute this fragment inside an existing command's `handle()`. This owned value object does not replace the request's session, use a cookie or save to a backend:

```python
from orionis.session.session import Session as SessionState

state = SessionState()
assert state.id is None
assert not state.started
assert state.get("locale", "en") == "en"
state.put("selection", None)
assert state.has("selection")
state.put("draft", {"subject": "Start"})
assert state.get("draft.subject") is None
snapshot = state.all()
assert snapshot["draft"] is state.get("draft")
selected = state.get("selection")
state.forget("selection")
assert selected is None
assert not state.has("selection")
state.setPreviousUrl("/sessions/draft")
assert state.getPreviousUrl() == "/sessions/draft"
state.clear()
assert state.all() == {}
assert state.id is not None
assert not state.invalidated
```

Keys are literal: `get("draft.subject")` does not navigate the dictionary stored under `draft`. `all()` is shallow, so its nested dictionary remains shared. When updating a collection, make a copy, change it, and pass the replacement to `put()`. Writing an equal value does not mark a new change; mutable values can still require conservative persistence. Do not return `all()` from an endpoint: it may contain CSRF, authentication, navigation, and flash bags.

There is **no native `pull`** in Orionis. For one application key, `get()` followed by `forget()` expresses read-and-remove in the current request, as above. That is not an atomic operation across competing requests; it is unsuitable as a one-use security proof. `clear()` also removes CSRF and authentication data but does not expire the cookie. Use `Auth.logout()` for an authenticated logout, and read [rotation and invalidation](/en/sessions/configuration-and-security) before manipulating session lifecycle.

Call this from an authenticated web action.

```python
from orionis.session.contracts import ISession
from orionis.support.facades import Auth


async def sign_out(session: ISession):
    session.forget("draft")
    await Auth.logout()
```

## Flash data: this request and the next

`flash(key, value)` makes a value readable in the current request and the **next request that starts this session**. A later request removes it. Reading through `getFlash()` does not consume it, and `get()` does not search flash. An AJAX call to a WEB route or another WEB page can be that next request; flash is not tied to a particular destination URL.

Create `app/http/controllers/session_notice_controller.py`:

```python
from orionis.http import HTMLResponse, RedirectResponse, response
from orionis.http.base import BaseController
from orionis.session.contracts import ISession


class SessionNoticeController(BaseController):
    """Demonstrate one-request notices and an explicit extra redirect."""

    async def show(self) -> HTMLResponse:
        """
        Render the notice page and its CSRF-protected forms.

        Returns
        -------
        HTMLResponse
            HTML showing the current flash value when present.
        """
        return await response.view(
            "sessions.notice", current_notice=None,
            headers={"Cache-Control": "no-store, private"},
        )

    async def publish(self, session: ISession) -> RedirectResponse:
        """
        Flash a notice and redirect to its next-request display.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        RedirectResponse
            Redirect to the notice page.
        """
        session.flash("notice", "Changes saved.")
        return response.redirect("/sessions/notices", 303)

    async def viaReview(self, session: ISession) -> RedirectResponse:
        """
        Prepare a notice for a two-redirect workflow.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        RedirectResponse
            Redirect to the intermediate review action.
        """
        session.flash("notice", "Changes saved through review.")
        return response.redirect("/sessions/notices/continue", 303)

    async def continueNotice(self, session: ISession) -> RedirectResponse:
        """
        Carry one known notice across an additional redirect.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        RedirectResponse
            Redirect after flashing the selected notice again.
        """
        notice = session.getFlash("notice")
        if notice is not None:
            session.flash("notice", notice)
        return response.redirect("/sessions/notices", 303)

    async def current(self) -> HTMLResponse:
        """
        Render a message without storing it in the session.

        Returns
        -------
        HTMLResponse
            HTML containing a message scoped to this rendering only.
        """
        return await response.view(
            "sessions.notice", current_notice="Preview only.",
            headers={"Cache-Control": "no-store, private"},
        )
```

Append its routes:

```python
from app.http.controllers.session_notice_controller import SessionNoticeController
from orionis.support.facades import Route


Route.group(prefix="/sessions/notices", routes=[
    Route.get("", [SessionNoticeController, "show"]),
    Route.post("", [SessionNoticeController, "publish"]),
    Route.post("/via-review", [SessionNoticeController, "viaReview"]),
    Route.get("/continue", [SessionNoticeController, "continueNotice"]),
    Route.get("/current", [SessionNoticeController, "current"]),
])
```

Create `resources/views/sessions/notice.html`:

```jinja
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Session notices</title></head>
<body>
  <h1>Session notices</h1>
  {% if flash("notice") %}
    <p role="status">{{ flash("notice") }}</p>
  {% endif %}
  {% if current_notice %}<p>{{ current_notice }}</p>{% endif %}
  <form method="post" action="/sessions/notices">
    {% csrf %}
    <button type="submit">Publish notice</button>
  </form>
  <form method="post" action="/sessions/notices/via-review">
    {% csrf %}
    <button type="submit">Publish through review</button>
  </form>
</body>
</html>
```

Open `/sessions/notices` first to obtain the form's session cookie and CSRF value. Clicking **Publish notice** sends POST, receives `303`, and the redirected `200` page displays `Changes saved.`. Refresh that GET: the notice disappears. The template reads the flash twice, in its condition and output; reading does not consume it.

**Publish through review** adds an intermediate `303` through `/sessions/notices/continue`. That action reads one known notice and calls `flash()` again before redirecting. Without that explicit write the final page would be too late to display the original flash. Refreshing the final page still removes it.

| Familiar operation | Native Orionis behavior |
| --- | --- |
| `flash()` | Available now and on the next session request. A new value for the same key wins over the inherited one. |
| `now` | Not implemented. Pass `current_notice` as view context for a rendering-only message, as `/sessions/notices/current` does. |
| `keep` / `reflash` | Not implemented. Re-flash selected known values explicitly in the intermediate request; do not read or alter private flash bags. |

`withFlash("notice", message)` on a redirect is the equivalent response convenience: middleware writes it before persistence. Do not also call `session.flash()` for the same response. Flash is temporary presentation state, not a durable queue or permanent domain storage.

## Complete form: draft, errors and redirect

This flow deliberately stores only two non-secret text fields. It supports **explicit validation** and **automatic schema injection** with the same rules and the same bounded old-input allowlist. It saves no database model.

### Declare the form and its old-input policy

Create `app/http/schemas/session_draft.py`:

```python
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength, Pattern
from orionis.schemas.fields import Field

_SUBJECT_LIMIT = 120
_BODY_LIMIT = 2000


class SessionDraftInput(Schema):
    """Validate the two text fields accepted by the session draft form."""

    subject: Field[
        str,
        MinLength(1, message="Enter a subject."),
        MaxLength(_SUBJECT_LIMIT),
        Pattern(r"\S", message="Enter a nonblank subject."),
    ]
    body: Field[str, MaxLength(_BODY_LIMIT)] = ""


def old_draft_input(values: dict[str, object]) -> dict[str, str]:
    """
    Select bounded text fields safe to repopulate in this form.

    Parameters
    ----------
    values : dict[str, object]
        Submitted fields considered for safe form repopulation.

    Returns
    -------
    dict[str, str]
        Allowlisted subject and body values without unrelated submitted fields.
    """
    limits = {"subject": _SUBJECT_LIMIT, "body": _BODY_LIMIT}
    return {
        field: value[:limit]
        for field, limit in limits.items()
        if isinstance(value := values.get(field), str)
    }
```

The subject needs 1–120 characters and at least one non-whitespace character; body is optional text up to 2000 characters. The schema's normal behavior ignores extra fields, including the form's `_csrf`; the controller stores only declared values. `old_draft_input()` independently selects text `subject` and `body` and caps their lengths. Repeated field names arrive as lists and fail the schema's string requirement; they are not copied into old input.

Create `app/http/controllers/session_draft_controller.py`:

```python
from app.http.schemas.session_draft import SessionDraftInput, old_draft_input
from orionis.http import HTMLResponse, RedirectResponse, Request, response
from orionis.http.base import BaseController
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.validator import Schema as Validator
from orionis.session.contracts import ISession


class SessionDraftController(BaseController):
    """Store a small draft and choose an explicit form error policy."""

    def __init__(self, session: ISession) -> None:
        """
        Retain the current request session for draft actions.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        None
            Store the injected session dependency.
        """
        self._session = session

    async def edit(self) -> HTMLResponse:
        """
        Render the saved draft and any flashed form feedback.

        Returns
        -------
        HTMLResponse
            HTML form populated from stored state and old input.
        """
        draft = self._session.get("draft", {"subject": "", "body": ""})
        return await response.view(
            "sessions.draft", draft=draft,
            headers={"Cache-Control": "no-store, private"},
        )

    async def save(self, request: Request) -> RedirectResponse:
        """
        Validate selected fields explicitly and redirect with safe feedback.

        Parameters
        ----------
        request : Request
            Current WEB request with session and CSRF state.

        Returns
        -------
        RedirectResponse
            Redirect with field errors or a successful save notice.
        """
        submitted = await request.data()
        selected = {
            field: submitted[field]
            for field in ("subject", "body")
            if field in submitted
        }
        try:
            payload = await Validator.validate(selected, SessionDraftInput)
        except ValidationException as error:
            return (
                response.redirect("/sessions/draft", 303)
                .withInput(old_draft_input(submitted))
                .withErrors(error)
            )
        return self._store(payload)

    async def saveValidated(self, payload: SessionDraftInput) -> RedirectResponse:
        """
        Store the schema validated automatically before this action.

        Parameters
        ----------
        payload : SessionDraftInput
            Validated draft fields supplied by the validator.

        Returns
        -------
        RedirectResponse
            Redirect after saving the validated draft.
        """
        return self._store(payload)

    def _store(self, payload: SessionDraftInput) -> RedirectResponse:
        """
        Persist only the draft fields accepted by the schema.

        Parameters
        ----------
        payload : SessionDraftInput
            Validated draft fields supplied by the validator.

        Returns
        -------
        RedirectResponse
            Redirect carrying a one-request success notice.
        """
        self._session.put("draft", {
            "subject": payload.subject,
            "body": payload.body,
        })
        return response.redirect("/sessions/draft", 303).withFlash(
            "notice", "Draft saved.",
        )

    async def discard(self) -> RedirectResponse:
        """
        Remove this draft without clearing unrelated session values.

        Returns
        -------
        RedirectResponse
            Redirect carrying a one-request discard notice.
        """
        self._session.forget("draft")
        return response.redirect("/sessions/draft", 303).withFlash(
            "notice", "Draft discarded.",
        )
```

`save()` selects the two fields and explicitly calls `await Validator.validate(...)`, catching only a validation rejection. `saveValidated()` receives a `SessionDraftInput` already validated by the container; invalid input never reaches that action. Both successful paths use `_store()`, which writes persistent draft state and queues a success notice. The session middleware saves it; no explicit session save call is needed.

### Keep automatic validation within the same allowlist

Native WEB validation normally redirects with errors and submitted old input after filtering six standard sensitive field names. That filtering is **not a general allowlist or recursive redaction**. This form uses the following small route middleware to retain only its safe fields even when automatic validation fails before the controller. Create `app/http/middleware/session_draft_errors.py`:

```python
from app.http.schemas.session_draft import old_draft_input
from orionis.http import Request, Response, response
from orionis.http.middleware import BaseMiddleware, NextCallable
from orionis.schemas.exceptions import ValidationException


class SessionDraftErrors(BaseMiddleware):
    """Apply the draft allowlist when automatic validation rejects input."""

    async def handle(self, request: Request, call_next: NextCallable) -> Response:
        """
        Return structured errors or safely repopulate the draft form.

        Parameters
        ----------
        request : Request
            Current WEB request with session and CSRF state.
        call_next : NextCallable
            Remaining route middleware and controller invocation.

        Returns
        -------
        Response
            Controller response, JSON validation errors, or an allowlisted redirect.
        """
        try:
            return await call_next()
        except ValidationException as error:
            if request.wantsJson() or request.isAjax():
                return response.json(error.error(), status_code=422)
            return (
                response.redirect("/sessions/draft", 303)
                .withInput(old_draft_input(await request.data()))
                .withErrors(error)
            )
```

It catches `ValidationException` only. Browser errors receive the same `303` form redirect as explicit validation; JSON/AJAX errors receive `422` without flashing raw input. Body-reading failures, CSRF rejections, cancellation, and storage failures retain their own handling. This is an application policy for this form, not a change to global validation behavior.

Append to `routes/web.py`:

```python
from app.http.controllers.session_draft_controller import SessionDraftController
from app.http.middleware.session_draft_errors import SessionDraftErrors
from orionis.support.facades import Route


Route.get("/sessions/draft", [SessionDraftController, "edit"])
Route.post("/sessions/draft", [SessionDraftController, "save"])
Route.post(
    "/sessions/draft/validated", [SessionDraftController, "saveValidated"],
).middleware(SessionDraftErrors)
Route.post("/sessions/draft/discard", [SessionDraftController, "discard"])
```

Create `resources/views/sessions/draft.html`. The preview button's endpoint is added in the next section; add that file and route before using it.

```jinja
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Session draft</title></head>
<body>
  <h1>Session draft</h1>
  {% if flash("notice") %}<p role="status">{{ flash("notice") }}</p>{% endif %}
  {% if errors.any() %}
    <p role="alert">{{ errors.first() }}</p>
    <ul>
      {% for field, messages in errors.all().items() %}
        {% for message in messages %}<li>{{ field }}: {{ message }}</li>{% endfor %}
      {% endfor %}
    </ul>
  {% endif %}
  <form method="post" action="/sessions/draft">
    {% csrf %}
    <label for="subject">Subject</label>
    <input id="subject" name="subject" maxlength="120"
           value="{{ old('subject', draft.subject) }}">
    {% if errors.has("subject") %}<p>{{ errors.first("subject") }}</p>{% endif %}
    <label for="body">Body</label>
    <textarea id="body" name="body" maxlength="2000">{{ old("body", draft.body) }}</textarea>
    {% for message in errors.get("body") %}<p>{{ message }}</p>{% endfor %}
    <button type="submit">Save explicitly</button>
    <button type="submit" formaction="/sessions/draft/validated">Save by injection</button>
    <button type="submit" formaction="/sessions/draft/preview">Preview an error</button>
  </form>
  <form method="post" action="/sessions/draft/discard">
    {% csrf %}
    <button type="submit">Discard draft</button>
  </form>
  {% set current_session = session() %}
  {% if current_session %}<p>Saved draft: {{ current_session.has("draft") }}</p>{% endif %}
</body>
</html>
```

### Run the form from start to finish

1. Open `/sessions/draft`: expect `200`, empty values initially, and hidden `_csrf` fields. The browser keeps the session cookie automatically.
2. Enter body text but leave the subject empty. **Save explicitly** posts to `/sessions/draft`, returns `303`, and the next GET displays errors and the submitted body. Refresh again: those errors and old values disappear because they were flash; the stored draft has not changed.
3. Submit `Release notes` and a short body. The redirected `200` page displays `Draft saved.` and the saved text. Refresh: the notice disappears, but the draft remains.
4. Try empty or repeated fields using **Save by injection**. Schema injection rejects them before `saveValidated()` runs; the route middleware safely repopulates this form. A valid submission saves through the same `_store()` action.
5. Click **Discard draft**. Its POST forgets only `draft`, returns `303`, and the next page is empty with `Draft discarded.`. Other session preferences remain.

For JSON/AJAX validation, POST to `/sessions/draft/validated` with `Accept: application/json`, the same cookie and current `X-CSRF-Token`, and an invalid subject. Expect `422` with `message` and grouped `errors`. A missing or mismatched CSRF proof returns `419` before validation; fixing the fields cannot repair a missing cookie. These POSTs are WEB requests even when their response is JSON.

### What each method preserves

| Write | Python read | Template read |
| --- | --- | --- |
| `put("draft", values)` | `get("draft")` | `session().get("draft")` |
| `flash("notice", message)` or `withFlash(...)` | `getFlash("notice")` | `flash("notice")` |
| `flashInput(values)` or `withInput(values)` | `getOldInput("subject", "")` | `old("subject", "")` |
| `flashErrors(errors)` or `withErrors(errors)` | `getErrors()` | `errors.first("subject")` |

These direct methods can also be checked on isolated state; every flashed field is explicitly selected:

```python
from orionis.session.session import Session as SessionState

state = SessionState()
state.flashInput({"subject": "Release notes"})
state.flashInput({"body": "Short public draft"})
state.flashErrors({"subject": "Review this subject."})
assert state.getOldInput("subject") == "Release notes"
assert state.getOldInput("body") == "Short public draft"
assert state.getOldInput("password") is None
assert state.getErrors() == {"subject": ["Review this subject."]}
state.flash("notice", "Ready for review.")
assert state.getFlash("notice") == "Ready for review."
assert state.get("notice") is None
```

`withInput()` takes the mapping you supply; it does not collect the request itself. Its built-in filter drops exactly these top-level, case-sensitive names: `_csrf`, `csrf_token`, `current_password`, `new_password`, `password`, and `password_confirmation`. A secret named `api_key`, `Password`, or nested inside another object is not covered. The example's allowlist excludes unrelated fields instead of relying on that filter. Do not put secrets in the allowed draft text either.

`flashErrors()` accepts a mapping or compatible validation exception and normalizes messages to `dict[str, list[str]]`. Repeated error/input writes merge fields within the current request, replacing the value of a repeated field. They do not merge with the previous request's bag. In the template, `errors.all()`, `any()`, `has()`, `get()`, and `first()` are awaited automatically by Jinja; do not put Python `await` in template expressions.

`old()` returns `""` when the stored value and default are both `None`. Without a session binding, the template's `session()` returns `None`, `old` and `flash` return defaults, and `errors` is empty; those fallbacks do not activate persistence on API routes. Use [validation](/en/validation/controllers-and-http) for rules and [view globals](/en/views/globals) for helper contracts.

## Rendering again without a redirect

Sometimes a failed form should be returned immediately with HTTP `422`. Create `app/http/controllers/session_draft_preview_controller.py`:

```python
from app.http.schemas.session_draft import old_draft_input
from orionis.http import HTMLResponse, Request, response
from orionis.http.base import BaseController


class SessionDraftPreviewController(BaseController):
    """Demonstrate feedback visible before a view has finished rendering."""

    async def show(self, request: Request) -> HTMLResponse:
        """
        Render current-request feedback without persisting the draft.

        Parameters
        ----------
        request : Request
            Current WEB request with session and CSRF state.

        Returns
        -------
        HTMLResponse
            HTML validation preview with status 422 and immediately visible feedback.
        """
        values = old_draft_input(await request.data())
        return await (
            response.view(
                "sessions.draft", draft={"subject": "", "body": ""},
                headers={"Cache-Control": "no-store, private"},
            )
            .withInput(values)
            .withErrors({"subject": "Review the subject before saving."})
            .withFlash("notice", "The draft has not been saved.")
            .withStatusCode(422)
        )
```

Append the endpoint to `routes/web.py`:

```python
from app.http.controllers.session_draft_preview_controller import (
    SessionDraftPreviewController,
)
from orionis.support.facades import Route


Route.post("/sessions/draft/preview", [SessionDraftPreviewController, "show"])
```

Click **Preview an error** in the draft form. Expect `422` with the entered safe values, the review error, and `The draft has not been saved.` in **that same response**. The persistent draft is unchanged.

`response.view(...)` and `View.make(...)` return a `PendingView`. Attach feedback **before awaiting** it: these methods write the flash before rendering, so `old`, `errors`, and `flash` can already read it. Those flashed values also survive the next session request; this is not a `now` operation. To show a message only in this rendering, pass ordinary view context as in `current_notice` above.

By contrast, feedback attached to an already built redirect/response is queued for middleware after the action returns. Adding `withErrors()` to HTML already rendered cannot regenerate that HTML. See [views and HTML responses](/en/views/rendering-templates).

Pass the validated display name to an existing view before awaiting it.

```python
from orionis.support.facades import View

async def preview(display_name):
    pending = View.make("profile.edit", name=display_name)
    return await pending.withInput({"name": display_name})
```

## Previous page

With `track_previous_url=True`, the middleware remembers successful 2xx GET/HEAD navigations, excluding AJAX and requests wanting JSON. The value is `request.url`. POSTs, redirects and errors do not replace it; navigating to another WEB page does. This tracking itself writes session state, even when a handler only reads values.

`getPreviousUrl(default)` reads that navigation value and `setPreviousUrl(url)` writes it; the setter does not validate the destination. Native automatic browser validation uses recorded history, a local/same-origin referrer, then the current URL. This tutorial deliberately redirects to the known `/sessions/draft` route, so another page cannot change where its errors are shown. Never use arbitrary client-provided URLs as trusted destinations.

Continue with [configuration and lifecycle](/en/sessions/configuration-and-security) and [stores and concurrency](/en/sessions/stores-and-concurrency). A separate browser/cookie jar gets independent state. Neither flashes nor a sequence of `get`/`put` calls makes concurrent writes merge or provides an application transaction.
