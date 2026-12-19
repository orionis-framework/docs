---
title: "Inertia routes and configuration"
description: "Separate pages from APIs and server views, publish assets and configure Inertia options for each application."
editUrl: true
lastUpdated: false
---

**In development.** This guide covers the Orionis `feature/inertia` branch. Published version 1.17.0 does not include this integration.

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

Choose existing project files and avoid duplicate routes. Register form POST actions in the page files as well. Page routes retain web sessions, CSRF and identity. They cannot use `.public()` to bypass these controls. Guests may visit pages that do not require authentication.

An `X-Inertia` header on an API route leaves the API contract unchanged. Page routes keep web semantics and stay out of automatic API documentation. Omit `inertia` to disable the capability. Setting options alone does not start a renderer.

## Settings and precedence

Use one call to `app.withConfigInertia(...)` before `app.create()`. A project configuration dataclass takes precedence over builder settings, including values provided by the dataclass defaults. Check the effective settings after rebuilding deployment caches.

```python
from orionis.environment import Env

app.withConfigInertia(
    entry=Env.get("INERTIA_ENTRY", "resources/js/app.ts"),
    dev_origin=Env.get("INERTIA_DEV_ORIGIN", "") or None,
    version=Env.get("INERTIA_VERSION", "") or None,
)
```

These variables work because the example reads them from the environment. If the template already supplies `config/inertia.py`, edit that file's settings and avoid a second reader. Leave `INERTIA_DEV_ORIGIN` empty in production.

| Setting | Default | When to change it |
| --- | --- | --- |
| `entry` | `resources/js/app.ts` | Must match the Vite entry exactly. Use `resources/js/app.tsx` for React. |
| `manifest` | `public/build/.vite/manifest.json` | Project-relative path. Build outputs belong in `public/build`. |
| `dev_origin` | `None` | Local development origin with port, without path, credentials or query. |
| `version` | `None` | Derived from the manifest and entry. To distribute a common ID use 1 to 256 printable ASCII characters without spaces. |
| `root_id` | `app` | Use the same identifier in `createInertiaApp` and on the server. |
| `shared` | `None` | Importable class providing [shared data](/en/inertia/properties). |
| `encrypt_history` | `False` | Ask the client to encrypt new history entries in a secure context. |
| `preserve_big_integers` | `False` | Enable BigInt for integers beyond JavaScript's safe range. |
| `external_origins` | `()` | Exact HTTPS origins allowed for `location`. |
| `ssr_url`, `ssr_required` | `None`, `False` | Set up [private rendering](/en/inertia/rendering) and its failure policy. |
| `live`, `devtools` | `False`, `False` | Independently enable live data and developer diagnostics. |
| `max_page_bytes` | `1048576` | Largest encoded JSON page. The HTML document adds markup. |
| `transfer_ttl` | `120` | Seconds for which form return data remains valid. |

## Redirects

After a mutation use `inertia.redirect("/catalog")` to return with a GET. `inertia.back(fallback="/catalog")` prefers a verified local referrer. `inertia.fragment("/catalog#results")` targets a section. Set `preserve_fragment=True` on render to retain the original fragment.

To open a separate document use `inertia.location("https://accounts.example/login")` and set `external_origins=("https://accounts.example",)`. Keep destinations under application control. Never pass user input directly to a redirect.
