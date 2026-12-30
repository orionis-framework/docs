---
title: "Controllers and HTML"
description: "Create views, pass variables from controllers, and generate HTML responses or the text processed by the engine."
editUrl: true
lastUpdated: false
---

A view is a template file that Orionis processes on the server using Jinja2. The controller prepares the data; the engine combines that data with the template, and the response delivers HTML to the browser. Rendering is asynchronous and integrates with the application's HTTP actions and dependency injection.

## Create and locate views

Place new templates under the application's existing `view.paths` search directories, keeping current pages. The default-path example below uses `resources/views`; adapt that filesystem prefix to your actual configuration without changing the engine. There is no `make:view` command.

```text
resources/
└── views/
    ├── layouts/
    │   └── base.html
    ├── partials/
    │   └── navigation.html
    ├── users/
    │   └── profile.html
    └── pages/
        └── about.html
```

Lookup uses the `paths` directories in [config/view.py](/en/views/configuration-and-cache), in their configured order. A relative directory is resolved from the application root. The name identifies a template within those directories; it does not include `resources/views`.

| Name passed to the engine | File looked up within the views directory |
|---|---|
| `users.profile` | `users/profile.html` |
| `users/profile` | `users/profile.html` |
| `users/profile.html` | `users/profile.html` |
| `users/profile.j2` | `users/profile.j2` |

Use dotted names **without an extension**, or a path containing `/` when writing an explicit extension. `users.profile.html` is interpreted as dot notation and looks up `users/profile/html.html`. For a root template, `welcome` looks up `welcome.html`; `./welcome.html` allows an explicit extension.

## Return a view from a controller

Create `resources/views/users/profile.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ title }}</title>
  </head>
  <body>
    <h1>{{ user.name }}</h1>
    <p>User #{{ user.id }}</p>
    {% if user.active %}
      <p>Active account</p>
    {% endif %}
    <ul>
      {% for skill in skills %}
        <li>{{ skill }}</li>
      {% else %}
        <li>No skills recorded.</li>
      {% endfor %}
    </ul>
  </body>
</html>
```

Define `app/http/controllers/profile_controller.py`:

```python
from orionis.http import HTMLResponse
from orionis.http.base import BaseController
from orionis.support.facades import View


class ProfileController(BaseController):
    """Render the requested user's profile."""

    async def show(self, user_id: int) -> HTMLResponse:
        """
        Render the profile selected by its route identifier.

        Parameters
        ----------
        user_id : int
            Identifier extracted from the route.

        Returns
        -------
        HTMLResponse
            Rendered profile page.
        """
        user = {"id": user_id, "name": "Ada", "active": True}
        return await View.make(
            "users.profile",
            title="User profile",
            user=user,
            skills=["Python", "Orionis"],
        )
```

Register the action in `routes/web.py`:

```python
from app.http.controllers.profile_controller import ProfileController
from orionis.support.facades import Route

Route.get("/users/{user_id:int}", [ProfileController, "show"]).name("users.show")
```

Opening `/users/7` converts the identifier to `int`, invokes `show(user_id=7)` through the container, and displays `Ada`, `User #7`, and both skills. Fixed data makes the example runnable; a real application can load it from services within the controller.

`View.make("users.profile", ...)` receives each variable as a keyword argument. In the template, `user.name` can access a dictionary key; you can also write `user["name"]`. Lists can be traversed using `for`, and objects can expose their attributes.

### Invokable controllers and functions

A `__call__` action returns a view in the same way. Save this controller in `app/http/controllers/welcome_controller.py`:

```python
from orionis.http import HTMLResponse
from orionis.http.base import BaseController
from orionis.support.facades import View


class WelcomeController(BaseController):
    """Render a welcome page through an invokable action."""

    async def __call__(self) -> HTMLResponse:
        """
        Render a welcome profile with an empty skills list.

        Returns
        -------
        HTMLResponse
            Rendered welcome page.
        """
        return await View.make(
            "users.profile",
            title="Welcome",
            user={"id": 7, "name": "Ada", "active": True},
            skills=[],
        )
```

Register the class directly. You can also use a function; place the following block in `routes/web.py`:

```python
from app.http.controllers.welcome_controller import WelcomeController
from orionis.http import HTMLResponse
from orionis.support.facades import Route, View

Route.get("/welcome", WelcomeController)


async def guest_profile() -> HTMLResponse:
    """
    Render the guest's profile.

    Returns
    -------
    HTMLResponse
        Rendered guest page.
    """
    return await View.make(
        "users.profile",
        title="Guest profile",
        user={"id": 0, "name": "Guest", "active": False},
        skills=[],
    )


Route.get("/guest", guest_profile)
```

The view system requires no special controller structure. Constructor and action dependencies are resolved as with other [HTTP controllers](/en/http/controllers).

You can also prepare the response through the HTTP builder. Add this block to `routes/web.py`; it uses the same profile template:

```python
from orionis.http import HTMLResponse, response
from orionis.support.facades import Route


async def builder_profile() -> HTMLResponse:
    """
    Render a profile through the HTTP response builder.

    Returns
    -------
    HTMLResponse
        Rendered page with a private cache policy.
    """
    return await response.view(
        "users.profile",
        headers={"Cache-Control": "no-store"},
        title="Builder profile",
        user={"id": 7, "name": "Ada", "active": True},
        skills=["Python"],
    )


Route.get("/builder-profile", builder_profile)
```

`response.view()` returns the same pending type as `View.make()` and requires `await` to produce the response.

## Context and presentation data

You can also prepare a dictionary and expand it using `**context`. Its keys become top-level variables:

```python
from orionis.http import HTMLResponse
from orionis.support.facades import View


async def prepared_profile() -> HTMLResponse:
    """
    Render the profile using prepared presentation data.

    Returns
    -------
    HTMLResponse
        Rendered profile page.
    """
    context = {
        "title": "User profile",
        "user": {"id": 7, "name": "Ada", "active": True},
        "skills": ["Python"],
    }
    return await View.make("users.profile", **context)
```

Context is passed to Jinja as Python data. It is not automatically converted to JSON or validated as an HTTP payload. You can pass a constructed `Schema` as a variable, access its attributes, or use `schema.toDict()` to convert it to a dictionary. Preparing a presentation schema also does not validate input; see [validation](/en/validation) for that flow.

```python
from orionis.http import HTMLResponse
from orionis.schemas import Schema
from orionis.support.facades import View


class ProfileData(Schema):
    """Declare the profile's presentation fields."""

    id: int
    name: str
    active: bool


async def schema_profile() -> HTMLResponse:
    """
    Render a profile from typed presentation data.

    Returns
    -------
    HTMLResponse
        Rendered profile page.
    """
    profile = ProfileData(id=7, name="Ada", active=True)
    return await View.make(
        "users.profile",
        title="Typed profile",
        user=profile,
        skills=["Python"],
    )
```

Pass only the data a page needs and avoid naming variables after helpers such as `request`, `route`, `config`, or `errors`: local context can shadow a global with the same name. For values shared between templates, register a global in a [view provider](/en/views/providers-and-extensions); keep request-specific data in the rendering context.

The context mapping is copied when preparing the view, but its nested objects remain shared. Do not mutate them while rendering or retain request data in a global or singleton service. Use `user["name"]` to explicitly access a key: attribute notation can match an object's methods, such as a dictionary's `items` method.

Pass the presentation schema built for the profile view.

```python
from orionis.support.facades import View


async def show_profile(schema):
    return await View.make("pages.profile", profile=schema.toDict())
```

## Pending rendering and HTTP responses

`View.make()` is synchronous: it prepares a `PendingView` without loading or checking the template yet. Awaiting it creates an `HTMLResponse` with the configured status (default `200`), headers, and background task. It adds `X-Orionis-Render: SSR` only when the initial headers do not already supply that header.

```python
from orionis.http import HTMLResponse
from orionis.support.facades import View


async def private_profile() -> HTMLResponse:
    """
    Render a profile with private response settings.

    Returns
    -------
    HTMLResponse
        Rendered page with cache and cookie headers.
    """
    pending = View.make(
        "users.profile",
        title="Private profile",
        user={"id": 7, "name": "Ada", "active": True},
        skills=[],
    )
    pending.setHeader("Cache-Control", "no-store")
    pending.withCookie("theme", "dark")
    return await pending
```

You can write `await pending.render()` instead of `await pending`; both return an `HTMLResponse`. Chained response methods are queued and applied after HTML generation. Use `setHeader()` to replace a header and `addHeader()` to append another value. Each method's real signature belongs to [HTTP responses](/en/http/responses).

Pass response options directly when preparing the view. Use `context` when a template itself needs a variable named `template`, `status_code`, `headers`, `background`, or `context`; ordinary keyword variables override matching entries in that mapping.

```python
from orionis.http import HTMLResponse
from orionis.support.facades import View


async def created_profile() -> HTMLResponse:
    """
    Render a profile with a created response status.

    Returns
    -------
    HTMLResponse
        Rendered page with HTTP status 201.
    """
    return await View.make(
        "users.profile",
        status_code=201,
        headers={"Cache-Control": "no-store"},
        context={"status_code": "created"},
        title="Profile created",
        user={"id": 7, "name": "Ada", "active": True},
        skills=[],
    )
```

`make(template, *, status_code=200, headers=None, background=None, context=None, **variables)` accepts `HTTPStatus | int`, a header mapping, and `BackgroundTask | None` for its response options. `context` must be a mapping or `None`, otherwise construction raises `TypeError`. Response-option validation and chained mutations happen when awaited.

The fluent methods `withStatusCode(status_code)`, `withHeaders(headers)`, and `withBackground(background)` return the same pending view. They run after initial options, in call order; `withBackground(None)` clears a configured task. For example, `return await View.make("errors.denied").withStatusCode(403).withHeaders({"Cache-Control": "no-store"})` requires a `resources/views/errors/denied.html` template and returns HTTP 403. Use the same options with `response.view(...)`.

`withHeaders()` merges the supplied names with existing headers, replacing matches case-insensitively while retaining unrelated headers. A `background` task is attached to the response for execution after HTTP delivery; awaiting rendering alone does not run it.

Create a pending view per operation. Awaiting the same object twice renders again and replays its mutations; it does not cache a computed response. An action must return the response obtained with `await`, not an unawaited pending view or a bare `str`.

```python
from orionis.support.facades import View
from orionis.background import BackgroundTask


async def preview_page(task: BackgroundTask):
    pending = View.make("pages.welcome", name="Ada")
    pending.withHeaders({"Cache-Control": "private"})
    pending.addHeader("X-Preview", "1")
    pending.withBackground(task)
    return await pending.render()
```

### Form errors and flash

`withInput()`, `withErrors()`, and `withFlash()` prepare session data before rendering. This fragment shows how an action can redisplay permitted fields and their errors:

```python
from orionis.http import HTMLResponse
from orionis.support.facades import View


async def invalid_login() -> HTMLResponse:
    """
    Redisplay permitted login fields and validation errors.

    Returns
    -------
    HTMLResponse
        Rendered form fragment with HTTP status 422.
    """
    rendered = await (
        View.make("auth.login")
        .withInput({"email": "ada@example.com"})
        .withErrors({"email": "Unknown account"})
        .withFlash("status", "Please review the form")
        .setHeader("Cache-Control", "no-store")
    )
    rendered.withStatusCode(422)
    return rendered
```

Create `resources/views/auth/login.html`; this fragment displays messages and fields that you can then integrate into your authentication form:

```html
{% if flash('status') %}
  <p role="status">{{ flash('status') }}</p>
{% endif %}
<label>
  Email
  <input name="email" value="{{ old('email', '') }}">
</label>
{% if errors.has('email') %}
  <p role="alert">{{ errors.first('email') }}</p>
{% endif %}
```

This data needs an active session, normally supplied by WEB routes. Without a session, the pending view skips flash writes. `withInput()` filters known credential names; select the fields to retain. Flash is applied before rendering, so a later template failure does not roll back that write. Helpers are covered in [globals and context](/en/views/globals), and CSRF in [providers and extensions](/en/views/providers-and-extensions).

## Obtain processed HTML as text

Inject `IViewEngine` when you need HTML for an email, a fragment, or a service. Its asynchronous `render(template, context)` method returns `str` without creating a response, applying flash, or adding HTTP headers.

This controller, saved as `app/http/controllers/profile_preview_controller.py`, demonstrates constructor and method injection. Both alternatives use the engine configured by the application:

```python
from orionis.http import HTMLResponse, response
from orionis.http.base import BaseController
from orionis.view.contracts.engine import IViewEngine


class ProfilePreviewController(BaseController):
    """Render profile HTML through the injected engine."""

    def __init__(self, engine: IViewEngine) -> None:
        """
        Store the configured view engine.

        Parameters
        ----------
        engine : IViewEngine
            Configured engine supplied by the application container.

        Returns
        -------
        None
            Retain the engine for subsequent rendering.
        """
        self.engine = engine

    async def preview(self) -> HTMLResponse:
        """
        Render profile HTML using the constructor's engine.

        Returns
        -------
        HTMLResponse
            HTML response with the preview header.
        """
        html = await self.engine.render(
            "users.profile",
            {
                "title": "Profile preview",
                "user": {"id": 7, "name": "Ada", "active": True},
                "skills": ["Python"],
            },
        )
        return response.html(html, headers={"X-Preview": "true"})

    async def fragment(self, engine: IViewEngine) -> HTMLResponse:
        """
        Render profile HTML using an action dependency.

        Parameters
        ----------
        engine : IViewEngine
            Configured engine supplied by the application container.

        Returns
        -------
        HTMLResponse
            HTML response containing the rendered profile.
        """
        html = await engine.render(
            "users.profile",
            {
                "title": "Profile fragment",
                "user": {"id": 7, "name": "Ada", "active": True},
                "skills": [],
            },
        )
        return response.html(html)
```

```python
from app.http.controllers.profile_preview_controller import ProfilePreviewController
from orionis.support.facades import Route

Route.get("/profile-preview", [ProfilePreviewController, "preview"])
Route.get("/profile-fragment", [ProfilePreviewController, "fragment"])
```

In a service, you can keep `html`, pass it to another operation, or return it to its caller. In HTTP, `response.html(html)` explicitly turns it into a response. It does not reinterpret the text as a template or add the SSR header supplied by `PendingView`.

You can also inject `IViewFactory` if you prefer `await factory.make("users.profile", ...)` to the facade. Choose an operation according to the result you need:

| Operation | Result |
|---|---|
| `View.make(name, **context)` | A `PendingView` that prepares rendering. |
| `await View.make(name, **context)` | An `HTMLResponse` with HTML and the SSR header. |
| `await pending.render()` | The same response type as awaiting the pending view. |
| `await engine.render(name, context)` | A `str` containing the processed HTML. |
| `response.html(html)` | An `HTMLResponse` from previously prepared text. |

## A route that only needs a template

For content without controller-specific data, create `resources/views/pages/about.html`:

```html
<!doctype html>
<html lang="en">
  <head><title>About</title></head>
  <body><h1>About this application</h1></body>
</html>
```

Register it in `routes/web.py`:

```python
from orionis.support.facades import Route

Route.view("/about", "pages.about").name("pages.about")
```

`Route.view(path, view)` registers a GET rendered by the kernel. It accepts no third context argument and does not turn route parameters into template variables. Use an action when you need to prepare data, dependencies, or a customized response. Environment globals remain available.

## Rendering errors and boundaries

- A template missing from the configured directories raises `ViewTemplateNotFoundException`. Check the normalized name and `paths`.
- Jinja errors during loading or rendering raise `ViewRenderException`, preserving their cause. `PendingView` also wraps other ordinary failures propagated by the engine; a direct `engine.render()` call wraps only Jinja errors.
- Saturated loading workers raise `WorkQueueFullError`, which retains its type when awaiting the pending view. This is an admission failure, separate from an invalid template.
- HTTP options and queued mutations are validated after rendering. Their `TypeError` or `ValueError` exceptions do not become `ViewRenderException`; HTML may already have been generated when the response is rejected. Accessing an unknown queued operation or a noncallable attribute raises `AttributeError` immediately.
- The environment uses `jinja2.Undefined`: a missing variable can appear empty, and some operations can fail. Explicitly pass all data required by a page's contract.
- HTML is fully generated before `PendingView` returns the response; this is not a streaming response.
- Do not render a user-supplied template name without deciding which views the user may select.

Continue with [templates and inheritance](/en/views/template-language) to compose layouts, or [configuration and cache](/en/views/configuration-and-cache) to configure the environment.
