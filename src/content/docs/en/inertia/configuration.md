---
title: "Inertia routes and configuration"
description: "Separate pages from APIs and server views, publish assets and configure Inertia options for each application."
editUrl: true
lastUpdated: false
---

## The route file determines behavior

The [first page](/en/inertia) used a single file. You can separate catalog and admin routes while keeping traditional views and API endpoints in place.

```python
app.withRouting(
    api="routes/api.py",
    web="routes/web.py",
    inertia=["routes/catalog.py", "routes/admin.py"],
    health="/up",
    docs="/docs",
)
```

Choose existing project files and avoid duplicate routes. Register form POST actions in the page files as well. Page routes retain web sessions, CSRF and identity. They cannot use `.public` to bypass these controls. Guests may visit pages that do not require authentication.

An `X-Inertia` header on an API route leaves the API contract unchanged. Page routes keep web semantics and stay out of automatic API documentation. Omit `inertia` to disable the capability. Setting options alone does not start a renderer.

## Settings and precedence

In the starter, use the `INERTIA_*` variables read by `config/inertia.py`. A project configuration dataclass takes precedence over builder arguments, including its defaults. In an application without that file, you can supply overrides once before `app.create()`.

```python
app.withConfigInertia(
    entry="resources/js/app.ts",
    client_path=".",
    auto_build=True,
)
```

Keep `client_path="."` when Python and Vite share a project root. To separate your client sources, configure [a Vite subdirectory](#move-the-client-into-a-subdirectory). Rebuild any cached application configuration after changing settings.

| Field and environment variable | Type | Core | Starter | Usage |
| --- | --- | --- | --- | --- |
| `entry` · `INERTIA_ENTRY` | `str` | `resources/js/app.ts` | React → `resources/js/app.tsx` | Match the manifest key exactly. |
| `manifest` · `INERTIA_MANIFEST` | `str` | `storage/inertia/client/manifest.json` | Same | Private file relative to the application root. Use the default for automatic builds. |
| `client_path` · `INERTIA_CLIENT_PATH` | `str` | `.` | Same | Directory in this project. To move it, use `frontend` and set `appRoot` below. |
| `auto_build` · `INERTIA_AUTO_BUILD` | `bool` | `True` | Same | Set `False` for the manual catalog build. Requires a compatible locked client when enabled. |
| `dev_origin` · `INERTIA_DEV_ORIGIN` | `str / None` | `None` | Same | Explicit Vite origin such as `http://127.0.0.1:5173` in local debug mode only. Use loopback and an explicit port, without a path, credentials or query. |
| `version` · `INERTIA_VERSION` | `str / None` | `None` | Same | Derived from the manifest and entry. A fixed release ID such as `catalog-21` must have 1–256 printable ASCII characters without spaces. |
| `root_id` · `INERTIA_ROOT_ID` | `str` | `app` | Same | Match the mount ID in `createInertiaApp`. |
| `root_view` · `INERTIA_ROOT_VIEW` | `str / None` | `None` | `app` | Defaults to the built-in document. The starter uses the Jinja template `resources/views/app.html`. |
| `shared` · `INERTIA_SHARED` | `str / None` | `None` | `app.http.shared.AccountProps` | Importable class with `props(request)`. In the starter, `user` is null for guests. |
| `translations` · `INERTIA_TRANSLATIONS` | `bool` | `False` | `True` | Enable the public `i18n` property. Select at least one group. |
| `translation_groups` · `INERTIA_TRANSLATION_GROUPS` | `list / tuple` | `()` | `("ui",)` | Explicit public JSON groups under the active language directory. |
| `encrypt_history` · `INERTIA_ENCRYPT_HISTORY` | `bool` | `False` | `True` | Request history encryption from a supported browser in a secure context. Verify `encryptHistory`. |
| `preserve_big_integers` · `INERTIA_PRESERVE_BIG_INTEGERS` | `bool` | `False` | Same | Enable BigInt markers for integers outside JavaScript’s safe range. |
| `external_origins` · `INERTIA_EXTERNAL_ORIGINS` | `list / tuple` | `()` | Same | Exact HTTPS origins for `location`, without paths or wildcards. |
| `ssr_url` · `INERTIA_SSR_URL` | `str / None` | `None` | Same | Private renderer origin such as `http://127.0.0.1:13714`. Allow it in the HTTP client too. |
| `ssr_required` · `INERTIA_SSR_REQUIRED` | `bool` | `False` | Same | Requires `ssr_url`. Return 503 if rendering fails. |
| `live` · `INERTIA_LIVE` | `bool` | `False` | Same | Enable live updates for declared listeners. |
| `devtools` · `INERTIA_DEVTOOLS` | `bool` | `False` | Same | Enable local diagnostics with debugging active. |
| `max_page_bytes` · `INERTIA_MAX_PAGE_BYTES` | `int` | `1048576` | Same | Positive byte limit for the encoded JSON page. HTML adds markup. |
| `transfer_ttl` · `INERTIA_TRANSFER_TTL` | `int` | `120` | Same | Positive lifetime in seconds for form return data. |

To share only the `ui` catalog and allow one external destination, use these sample `.env` settings. `Env.get` converts lists and booleans. Remove unused origins. See [shared properties and translations](/en/inertia/properties#page-translations).

```dotenv
INERTIA_TRANSLATIONS=True
INERTIA_TRANSLATION_GROUPS="list:['ui']"
INERTIA_EXTERNAL_ORIGINS="list:['https://accounts.example']"
```

With Live and shared sessions, a browser can request the favicon while opening the event stream. The Redis test uses `SESSION_TRACK_PREVIOUS_URL=False` and `SESSION_RENEWAL_INTERVAL=60` to prevent both reads from attempting to renew the session and one returning a `409`. The interval is in seconds and must be shorter than the session lifetime. Disable tracking only if your application can do without server-side previous URL tracking. Session changes and revocations retain their concurrency checks.

Merge this into the corresponding steps of your existing bootstrap, keeping the other settings and a single application creation call.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.withConfigInertia(entry="resources/js/app.ts", client_path=".", auto_build=True)
    return app.create()
```

## Move the client into a subdirectory

Start with [the npm installation for Vue and the Orionis Vite plugin](/en/inertia#vite-plugin-install). Set `INERTIA_CLIENT_PATH=frontend` in Orionis. Move `package.json`, `package-lock.json`, `vite.config.ts`, your TypeScript configuration and your client sources into `frontend/`. Keep `resources/views/app.html` with the Python application. In `frontend/vite.config.ts`, point `appRoot` to the Orionis root.

```ts
import { defineConfig } from 'vite'
import orionis from '@orionis-framework/vite-plugin/inertia'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [orionis({ appRoot: '..' }), vue()],
})
```

`appRoot` is relative to the Vite root and must point to the same directory or an ancestor. The entry stays relative to `frontend/`, so `frontend/resources/js/app.ts` still uses `INERTIA_ENTRY=resources/js/app.ts`. For [React](/en/inertia/rendering#react), use `orionis({ appRoot: '..', entry: 'resources/js/app.tsx' })` and set `INERTIA_ENTRY=resources/js/app.tsx`.

Run `npm ci` and `npm run build` in `frontend/`, then `uv run orionis serve` at the application root. By default, browser assets, the private manifest and the development marker stay under the application root at `storage/app/public/build/assets/`, `storage/inertia/client/manifest.json` and `storage/framework/vite.hot`. If you build an SSR renderer, it goes to `frontend/storage/inertia/ssr/server.mjs` alongside the Node project that supplies its dependencies.

## Customize the HTML document

The starter’s `config/inertia.py` reads `INERTIA_ROOT_VIEW` with a default of `"app"`. Orionis resolves that view name to `resources/views/app.html` through its [view engine](/en/views/template-language). To change the document in a starter, edit that file. In a project without a configuration file, create the view first and add `root_view="app"` to your existing `app.withConfigInertia(...)` call before `app.create()`. Leave `root_view=None` to keep the built-in document.

For the [catalog example](/en/inertia), the entire root view can be as small as this.

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="application-name" content="Catalog">
    {{ inertia_head }}
  </head>
  <body>
    {{ inertia_app }}
  </body>
</html>
```

Keep both markers exactly once in the rendered document. Orionis inserts asset tags and any server-rendered head elements at `{{ inertia_head }}` inside `<head>`. It supplies the page data and mount element at `{{ inertia_app }}` inside `<body>`. Leave the markers unfiltered. Adding `|safe`, serializing page data yourself or writing another `<div id="app">` or `script[data-page]` is unnecessary. Even if you change `root_id`, the two markers stay the same.

Orionis passes the page properties to the Inertia component. They are not template variables. Use the root view for fixed document metadata and the client layout for elements that depend on the current page. JSON visits skip the view. With [SSR](/en/inertia/rendering), the same two markers receive the rendered head and page content.

You can also inherit from a Jinja template. If `resources/views/layouts/base.html` defines a `head` block inside `<head>` and a `content` block inside `<body>`, use this alternative for `app.html`. Keep the markers in the child only.

```html
{% extends "layouts/base.html" %}
{% block head %}{{ inertia_head }}{% endblock %}
{% block content %}{{ inertia_app }}{% endblock %}
```

## How the development server chooses the client

Run `uv run orionis serve` from a trusted project. Vite loads and executes the project's configuration and plugins. With Inertia page routes, `APP_ENV=development` and `APP_DEBUG=True`, Orionis checks the following sources in order.

1. **Explicit origin.** If you set `INERTIA_DEV_ORIGIN`, start Vite yourself at that exact loopback address. For example, use `INERTIA_DEV_ORIGIN="http://127.0.0.1:5173"` for a custom Vite setup without a marker. Include the port and match Vite's CORS policy to the browser origin. A configured origin takes priority even if its server is down.
2. **Detected Vite server.** Leave `INERTIA_DEV_ORIGIN` unset. Start both servers with `uv run orionis serve --hot` from the application root. To pin the Vite port, set `VITE_PORT=5174` in `.env`. Override it with `--vite-port=5175` for a single run. To manage Vite separately, use `uv run orionis serve` and run `npm run dev` from the client directory after installing dependencies. The [Orionis plugin](/en/inertia/rendering) publishes `storage/framework/vite.hot` as a JSON object with `schema`, `instance`, `baseUrl` and `entries`. Native Inertia expects `http://127.0.0.1:<port>/` and a single `entries` value matching `INERTIA_ENTRY`. It checks that `/@vite/client` returns JavaScript. It can also read a legacy plain-text loopback origin. With a separately managed server, a missing, invalid or stale marker falls through to compiled assets. With `--hot`, Orionis waits for a valid marker and a working client before serving pages. The [Jinja integration](/en/views/vite) uses the same JSON format with its own origin policy.
3. **Compiled client.** Orionis validates the configured manifest, entry and browser assets. It can prepare a missing or outdated build before starting the HTTP workers.

An explicit development origin is valid only in development with debugging enabled. Remove it in all other environments. A detected Vite origin selects browser assets only. [Server-side rendering](/en/inertia/rendering) requires a separately configured renderer origin and explicit HTTP client permission.

### When Orionis builds automatically

Without an active Vite origin, the development server prepares a client only when all of these conditions hold.

- Inertia page routes are registered, `APP_ENV=development`, `APP_DEBUG=True` and `auto_build=True`.
- The manifest path is `storage/inertia/client/manifest.json`.
- The client's `package.json` declares `scripts.build` as exactly `vite build`. It lists `vite`, `@inertiajs/vite` and `@orionis-framework/vite-plugin` as direct dependencies in `dependencies` or `devDependencies`.
- The `packages` section of `package-lock.json` has a `node_modules/<name>` entry with `integrity` for each of these three packages. Linked entries do not qualify.

When diagnosing a failed startup, check the size and structure of each JSON file. The Vite project reader allows 32 MiB each for `package.json` and `package-lock.json`. The output manifest has an 8 MiB limit. Use regular files with unique keys, including inside nested objects.

Orionis can reuse a valid build without running Node. It rebuilds when the manifest is invalid or missing, a required file is missing or tracked inputs have changed since the last recorded build. If dependencies need installation, Orionis runs `npm ci` with development dependencies included and install scripts disabled, then invokes the local Vite binary. It refreshes only dependency trees it installed. If you manage `node_modules` yourself, keep it synchronized with the lockfile.

Automatic reload tracks client sources and configuration files, including `vite.config.*` and `svelte.config.*`. While Vite is running it handles client edits through hot module replacement (HMR). With `uv run orionis serve --no-reload`, the startup checks still run. Restart Orionis after source or mode changes.

During automatic setup, only npm inherits registry credentials. The browser build inherits public `VITE_*` variables from the process. If you change one, restart `serve` with the new value to refresh the build. The SSR renderer managed by Orionis inherits neither group. Plugins can still read local files, including `.env`. Keep secrets out of `VITE_*`.

### Manage builds yourself

If you use a custom build script, a different package manager, a nonstandard manifest path or a setup without the native plugin, build the client before starting Orionis. Set `INERTIA_AUTO_BUILD=False` to choose this explicitly. Orionis can still load a compatible manifest and serve its assets in local development. A missing or invalid build must be repaired by your own build process.

## Local file delivery

With no active Vite origin, the development kernel handles `GET` and `HEAD` for supported JavaScript, CSS, images and fonts declared in the manifest under `/build/assets/`. Application routes take precedence. The kernel keeps `/static/` available for the public disk. You do not need an asset controller or a lifespan hook.

The manifest, hidden files, source maps and SSR output stay outside this service. In [production](/en/inertia/rendering), publish only the public assets through your web server.

## Redirects

After a mutation use `inertia.redirect("/catalog")` to return with a GET. `inertia.back(fallback="/catalog")` prefers a verified local referrer. `inertia.fragment("/catalog#results")` targets a section. Set `preserve_fragment=True` on render to retain the original fragment.

To open a separate document use `inertia.location("https://accounts.example/login")` and set `external_origins=("https://accounts.example",)`. Keep destinations under application control. Never pass user input directly to a redirect.

```python
from orionis.inertia import Inertia


def after_update(inertia: Inertia, invalid: bool, show_results: bool):
    if invalid:
        return inertia.back(fallback="/catalog")
    if show_results:
        return inertia.fragment("/catalog#results")
    return inertia.redirect("/catalog")
```

Configure this exact external origin first.

```python
from orionis.inertia import Inertia


def open_login(inertia: Inertia):
    return inertia.location("https://accounts.example/login")
```
