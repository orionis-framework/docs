---
title: "Testing and deploying Inertia"
description: "Check HTML and JSON negotiation, troubleshoot navigation issues and rehearse a reversible upgrade."
editUrl: true
lastUpdated: false
---

## Check both representations

With the [sample catalog](/en/inertia) running, open `/catalog`. In the browser console, request the HTML page, extract its version and use it on a second visit.

```js
const html = await fetch('/catalog', { headers: { Accept: 'text/html' } })
console.assert(html.status === 200 && !html.headers.has('X-Inertia'))
const doc = new DOMParser().parseFromString(await html.text(), 'text/html')
console.assert(doc.querySelectorAll('[id="app"]').length === 1)
console.assert(doc.querySelectorAll('script[data-page="app"]').length === 1)
const el = doc.querySelector('script[data-page="app"]')
const initial = JSON.parse(el.textContent)
const visit = await fetch('/archive', {
  headers: {
    'X-Inertia': 'true',
    'X-Inertia-Version': initial.version,
    'X-Requested-With': 'XMLHttpRequest',
    'Accept': 'text/html, application/xhtml+xml',
  },
})
console.assert(visit.status === 200)
console.assert(visit.headers.get('X-Inertia') === 'true')
console.assert(visit.headers.get('content-type')?.includes('application/json'))
const page = await visit.json()
console.assert(page.component === 'Catalog')
console.assert(page.url === '/archive')
console.assert(page.props.title === 'Archive')
```

Both the initial HTML and JSON should include `Vary: X-Inertia` or a more restrictive policy, plus `Cache-Control: private, no-store`. Deliberately change the version on a test GET visit. Expect `409` with `X-Inertia-Location` and the current version, without `X-Inertia`. The official client can refresh the document on navigation.

If you used the [catalog root view](/en/inertia/configuration#customize-the-html-document), check that `doc.querySelector('meta[name="application-name"]').content` is `"Catalog"`. Inspect the response to `/archive` separately. It should contain the new page data as JSON. The original document and its metadata remain in the browser.

## Verify the local asset server

Run the catalog in development with debugging on, a compiled build and no Vite server or explicit origin. In the browser console use the first module in the initial HTML.

```js
const asset = document.querySelector('script[type="module"][src^="/build/assets/"]').src
const head = await fetch(asset, { method: 'HEAD' })
const tag = head.headers.get('ETag')
console.assert(head.ok && tag)
const cached = await fetch(asset, {
  headers: { 'If-None-Match': tag },
  cache: 'no-store',
})
console.assert(cached.status === 304)
```

Also check that the public server does not return the manifest, source maps, private SSR files or an unrelated file you place in a disposable build directory. Confirm that `/static/` still reaches your application's public disk. With Vite active, check the module URLs against the detected loopback port instead.

To test the [plugin integration](/en/inertia/rendering), set `VITE_PORT=5175` in `.env` and restart the application with `uv run orionis serve --hot`. Open the Orionis URL and verify that the browser loads `http://127.0.0.1:5175/@vite/client`. In `storage/framework/vite.hot`, check that `schema` is `1`, `baseUrl` is `http://127.0.0.1:5175/` and `entries` contains the configured entry. The plugin refreshes the timestamp every five seconds.

Check the PID and **Vite HMR** URL in the **Orionis HTTP Server** panel. Edit a component and verify the browser update. The HTTP PID should stay the same. Then save a controller under a directory listed in `app.compile(invalidation_paths=...)`. Confirm a new HTTP PID and the same Vite URL and marker `instance`. Repeat with `--hot --no-reload` to verify that the component still updates and the controller edit leaves the HTTP worker running.

If the starter returns HTTP 200 but `/login` is blank, inspect the browser console and network panel. Confirm that `/@vite/client` and the configured entry load as JavaScript from the expected port. Open the exact URL printed by Orionis and restart `serve` after editing the ports. Keep CORS restricted to the [supported application origins](/en/console/built-in-application#command-serve).

Press Ctrl+C. Check that both servers exit and the plugin removes its marker. Start `uv run orionis serve` and verify that the page uses `/build/assets/` again.

Merge this into the corresponding steps of your existing bootstrap, keeping the other settings and a single application creation call.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.compile(invalidation_paths=["app/http/controllers"])
```

## Automate critical paths

In a server test, call `assert_page` on the Orionis `Response` for `GET /archive`. The helper accepts HTML or JSON, requires a `Vary` header, checks status, page structure and component, then returns the decoded data. Pass `root_id` for a custom mount and `status` for an error page.

```python
from orionis.http import Response
from orionis.inertia.testing import assert_page


def check_archive(response: Response) -> None:
    page = assert_page(response, component="Catalog")
    assert page["props"]["title"] == "Archive"
    assert page["url"] == "/archive"
```

| Test | Expected result |
| --- | --- |
| No page routes | An API receiving `X-Inertia` keeps its status, guard and format. It can start without Node or a manifest. |
| Document and navigation | There is one root and one data script. A link updates the view without a full document reload. |
| Private data | Sign in to two accounts and request the same partial properties. Check for leakage across users, history and prefetch. |
| Query work | A provider excluded by `only` is never invoked. Deferred items in a group load together. |
| Validation | Checking a field does not execute the action. Final submission validates again and performs the effect once. |
| CSRF | A test submission with an invalid token does not change data. Reloads still apply the guard. |
| Two tabs | Submit two forms in the same session and follow their redirects in reverse order. Bags and notices match each submission. |
| Old version | Change the version before the return GET. The document reload preserves the notice and cleans the URL. |
| Revoked access | A late request cannot reinstall a logged-out session. Never retry a mutation blindly. |
| SSR | Valid output hydrates once. Simulate timeouts and outages under each `ssr_required` mode. |

## Live data and local tools

With `live=True`, declare which events invalidate a property. This example uses a public channel for public data. The client needs an event transport compatible with [Live Props](https://laravel.com/inertia/docs/live-props). The descriptor alone opens no connections.

```python
from orionis.inertia import live

rows = live(
    lambda: [{"id": 1, "title": "Atlas"}],
    listeners=[{
        "channel": {"type": "public", "name": "catalog"},
        "events": ["CatalogChanged"],
    }],
    throttle=500,
)
```

Pass `{"rows": rows}` to `render` on a page displaying that collection. Verify event delivery and the partial reload. For private data, authorize subscriptions, resource access and each update. Do not treat the socket ID as a credential. Unsubscribe when the account changes.

To include property updates in an event, build the payload with `event_payload`. Send it through your transport only after verifying the recipients. The helper prepares the message and checks serialization. Your application handles publication.

```python
from orionis.inertia.properties.listeners import event_payload

payload = event_payload(
    "CatalogChanged",
    props={"rows": [{"id": 1, "title": "Atlas"}]},
)
```

For local debugging enable `devtools=True` only with debugging active, a local connection and a local host. Diagnostic history is temporary and process-local. A separate session must not be able to read its entries under `/_inertia/devtools/entries`. Do not expose that route or diagnostic headers in production.

Each worker keeps up to 100 entries. Records expire after 300 seconds. The property summary examines the first 128 resolved properties and omits names longer than 128 characters. A missing entry or key in DevTools does not establish what a page returned. Compare the Network response from the same session.

## Troubleshooting and upgrades

| Symptom | Check |
| --- | --- |
| Server fails at boot | Verify manifest entry, route collisions, active CSRF protection and session store compatibility. |
| `serve` skips the build | Review the [automatic build requirements](/en/inertia/configuration#when-orionis-builds-automatically), including the exact `scripts.build` value and integrity entries for all three packages in the lockfile. For a manual integration, build the client separately. |
| The custom HTML document fails to render | Check `root_view`, the deployed template and its parent. Verify that the rendered head and body contain their respective markers exactly once. |
| Correct HTML but a blank page | Inspect modules, CORS, CSP and Vite origin. Check the component name, extension and root ID. |
| Only early validation fails | Verify that the action declares a single input schema and `precognition=True`. Keep CSRF protection. |
| Repeated `409` responses | With `X-Inertia-Location`, check navigation and asset versions. Otherwise investigate a [protected session conflict](/en/sessions/stores-and-concurrency#guarded-sessions). A revoked session can return `401`. |
| A notice never appears | Check batch expiry, origin, identity and GET destination. Redact the correlation parameter from traces. |
| SSR falls back or returns `503` | Check the allowed origin, private network, process health, payload sizes and client/server versions. |

## Update an existing integration

Rebuild before switching releases. Configure `INERTIA_MANIFEST=storage/inertia/client/manifest.json` outside the public disk. Place the hashed browser files under `storage/app/public/build/assets/` by default and keep the URL `/build/assets/`. Check `GET` and `HEAD` on a versioned file. Confirm that clients cannot retrieve the manifest or renderer, including from old static mappings. Keep the separate Jinja manifest if the application also renders independent views.

If you keep a compatible manual integration, set `INERTIA_AUTO_BUILD=False` and build before starting Orionis. To migrate, [install `@orionis-framework/vite-plugin` from npm and configure your adapter](/en/inertia/rendering). Replace the direct `@inertiajs/vite` registration with `orionis()` from `@orionis-framework/vite-plugin/inertia`. Keep `@inertiajs/vite` installed and keep the Vue, React or Svelte plugin registered. Transfer custom settings to `defineConfig`, check types and test the client build, SSR if enabled and hot reloading. Commit `package.json` and `package-lock.json` together.

Existing applications keep their built-in HTML document with `root_view=None`. To adopt the optional root view, add `resources/views/app.html` first. Then set `root_view="app"` in the application configuration or use `INERTIA_ROOT_VIEW="app"` if your configuration reads it. Verify both representations before enabling SSR. You can restore the built-in document by setting the Python field back to `None`. The new starter defaults to `"app"` when the environment variable is absent.

Keep the existing `inertia=` registration and the page components. Review any custom `/build/assets/` routes first, since they take precedence. Once local asset delivery is verified, remove only the redundant starter controller, its route and the frontend build calls in CLI startup callbacks. Keep unrelated lifecycle hooks. Remove a fixed `INERTIA_DEV_ORIGIN` only if your Vite integration writes the hot marker or you want the compiled client. Replace the old SSR preload and launch script only after testing `inertia:start-ssr` and hydration.

Before migrating from an external adapter, inventory providers, redirects and assets still used by other views. Move read and write routes together. Remove duplicate providers only when no other flow needs them. Verify the shared session and let previous return data expire.

Publish hashed assets before switching the backend. Retain previous files during the transition. Deploy code, regenerated caches, manifest and SSR bundle from the same build. Drain old workers that might update sessions unconditionally. With multiple workers use shared storage with verified atomic operations. The memory driver is for one process. Rehearse the full rollback before accepting traffic.
