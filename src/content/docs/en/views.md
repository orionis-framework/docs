---
title: "Introduction to views"
description: "Create HTML pages with templates, variables, and layouts; learn Orionis asynchronous rendering, helpers, and view caching."
editUrl: true
lastUpdated: false
---

Views generate server-side HTML from a template and data supplied by your application. Orionis integrates Jinja2 with its container, HTTP responses, sessions, and framework helpers. The engine uses asynchronous rendering and can await asynchronous callables from templates without writing `await` in them.

Application templates belong in `resources/views` by default. The core supplies configuration even when `config/view.py` is absent. You can create that file to customize it, as explained in the [configuration guide](/en/views/configuration-and-cache). Prepare queries and authorization in controllers or services and pass presentation data to the template.

The built-in [Vite integration for Jinja](/en/views/vite) loads JavaScript, styles and images from a development server or a production manifest.

For a Jinja view, [install the Orionis Vite plugin from npm](/en/views/vite#install-from-npm) and choose a JavaScript, [TypeScript](/en/views/vite#typescript) or [React TSX](/en/views/vite#react-tsx) entry. For an [Inertia page](/en/inertia), Orionis already inserts the client assets into the initial document.

## Your first page

Use the web route file and view service already registered by your application. Add the page action to a suitable controller, preserving the surrounding routes and middleware. Only if this feature genuinely lacks a web context should you review its focused [route registration](/en/http/routing); a rendering example does not require regenerating bootstrap.

Add this new template under the view directory already configured in `view.paths`; `resources/views/pages/welcome.html` is its default-path illustration. Preserve an existing file at that path or choose another template name and update the action:

```jinja
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ page_title }}</title>
</head>
<body>
    <h1>{{ page_title }}</h1>
    <ul>
        {% for feature in features %}
            <li>{{ feature }}</li>
        {% endfor %}
    </ul>
</body>
</html>
```

In `app/http/controllers/welcome_page_controller.py`:

```python
from orionis.http import HTMLResponse
from orionis.http.base import BaseController
from orionis.support.facades import View


class WelcomePageController(BaseController):
    """Serve the introductory welcome page."""

    async def __call__(self) -> HTMLResponse:
        """
        Render the welcome page with prepared presentation data.

        Returns
        -------
        HTMLResponse
            HTML containing the page title and framework features.
        """
        return await View.make(
            "pages.welcome",
            page_title="Welcome to Orionis",
            features=["Async rendering", "Layouts", "Template helpers"],
        )
```

Register a route in `routes/web.py`, loaded by your existing `app.withRouting(web="routes/web.py", ...)` configuration:

```python
from app.http.controllers.welcome_page_controller import WelcomePageController
from orionis.support.facades import Route

Route.get("/welcome-page", WelcomePageController)
```

The existing HTTP process serves the new action after its usual reload. Optionally check the route inventory from the project root:

```shell
uv run orionis route:list
```

Open `/welcome-page` on your application's current origin, retaining its deployment prefix. Orionis finds the chosen `pages/welcome.html`, adds `page_title` and `features`, and returns HTML. Ordinary values are escaped with the default configuration; the application keeps its configured view settings.

`pages.welcome` is an Orionis identifier; `pages/welcome.html` is the template path. Dots become directories when the identifier has no `/`. Inside `extends`, `include`, and `import`, use template filenames. The [template guide](/en/views/template-language) explains these differences.

Merge these settings into the existing bootstrap. Keep a single application creation step.

```python
from orionis.foundation.contracts.application import IApplication


def configure(app: IApplication):
    return app.withRouting(web="routes/web.py")
```

## HTTP response or HTML text

| Need | API | Result |
| --- | --- | --- |
| Return a page to the browser | `return await View.make("pages.welcome", **data)` | `HTMLResponse` containing rendered HTML. |
| Use the HTTP builder | `return await response.view("pages.welcome", **data)` | The same view flow. |
| Obtain content for another use | `await engine.render("pages.welcome", data)` with an injected `IViewEngine` | A `str` containing HTML, without an HTTP response. |

`View.make()` and `response.view()` are synchronous and prepare a `PendingView`: rendering happens when awaited. Its `render()` method also returns `HTMLResponse`. For a string, use `IViewEngine`, imported from `orionis.view.contracts.engine`. Each await renders again. Prepare one pending view per operation and keep each request's data in its context. See [Controllers and HTML](/en/views/rendering-templates) for complete examples of variables, controllers, headers, and HTML to save.

```python
from orionis.http import response


async def welcome():
    pending = response.view("pages.welcome", name="Ada")
    return await pending.render()
```

## Organize and extend templates

A typical structure is:

```text
resources/views/
├── layouts/base.html
├── pages/welcome.html
├── partials/navigation.html
└── macros/forms.html
```

These directories organize your files; they do not automatically register components. A layout defines blocks; pages extend it, partials are included, and macros encapsulate reusable fragments. See [Templates and inheritance](/en/views/template-language).

With Jinja2 **3.1.6**, the default environment includes **56 filters** —54 standard and 2 Orionis filters—, **37 global names** —31 Orionis and 6 standard names—, and the `{% csrf %}` extension. The catalogs give an example for every filter and global and identify the required services and contexts.

- [Filters](/en/views/filters): transformations, formatting, collections, JSON, Markdown, and escaping.
- [Globals and context](/en/views/globals): routes, assets, sessions, forms, translations, and other helpers.
- [Providers and extensions](/en/views/providers-and-extensions): custom filters, globals, tests, and tags registered during startup.

## Configuration and caching

The `view` section configures template search paths, the number held in memory, the bytecode directory, source reloading, and HTML escaping. Bytecode is stored in `storage/framework/views` by default and contains compiled templates, rather than final HTML or individual users' data.

Memory and disk caches are independent. They reduce repeated loading or compilation work according to the layer; HTML still renders with each request's data. [Configuration and cache](/en/views/configuration-and-cache) explains actual options, defaults, and `uv run orionis clear:views`.

## Rendering flow

```mermaid
flowchart TD
    accTitle: View rendering in Orionis
    accDescr: The shared engine transforms templates and context into HTML; the pending view adds HTTP response options.
    A["HTTP request"] --> B["Route and controller"]
    B --> C["Prepare variables"]
    C --> D["View.make or response.view"]
    D --> E["PendingView: await rendering"]
    E --> F["Shared engine and environment"]
    F --> G["Find template and reuse or compile"]
    G --> H["Render with context, filters, and globals"]
    H --> M{"Rendering caller"}
    M -->|PendingView| I["HTMLResponse and pending mutations"]
    I --> J["Send HTML to the browser"]
    C --> K["IViewEngine.render"]
    K --> F
    M -->|IViewEngine| L["HTML string for other engine consumers"]
```

Async rendering can await asynchronous callables but does not automatically make a blocking function nonblocking. Execute queries and business work in services before rendering, and keep the shared environment stable during requests.

Use trusted templates and preserve escaping for external data. `safe`, Markdown, JSON and URL helpers have different contracts. See their limits in the filter and global guides. The `{% csrf %}` tag reads a token from an available session. HTTP middleware owns token issuance and verification.

Translation helpers remain available in templates; see [Localization](/en/localization). For HTTP formats, cookies, or downloads, see [Responses](/en/http/responses).
