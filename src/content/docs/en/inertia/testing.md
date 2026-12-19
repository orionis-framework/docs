---
title: "Testing and deploying Inertia"
description: "Check HTML and JSON negotiation, troubleshoot navigation issues and rehearse a reversible upgrade."
editUrl: true
lastUpdated: false
---

**In development.** This guide covers the Orionis `feature/inertia` branch. Published version 1.17.0 does not include this integration.

## Check both representations

With the [sample catalog](/en/inertia) running, open `/catalog`. In the browser console, request the HTML page, extract its version and use it on a second visit.

```js
const html = await fetch('/catalog', { headers: { Accept: 'text/html' } })
console.assert(html.status === 200 && !html.headers.has('X-Inertia'))
const doc = new DOMParser().parseFromString(await html.text(), 'text/html')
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
const page = await visit.json()
console.assert(page.component === 'Catalog')
console.assert(page.url === '/archive')
console.assert(page.props.title === 'Archive')
```

Both the initial HTML and JSON should include `Vary: X-Inertia` or a more restrictive policy, plus `Cache-Control: private, no-store`. Deliberately change the version on a test GET visit. Expect `409` with `X-Inertia-Location` and the current version, without `X-Inertia`. The official client can refresh the document on navigation.

## Automate critical paths

In a server test, call `assertPage` on the Orionis `Response` for `GET /archive`. The helper accepts HTML or JSON, requires a `Vary` header, checks status, page structure and component, then returns the decoded data. Pass `root_id` for a custom mount and `status` for an error page.

```python
from orionis.http import Response
from orionis.inertia.testing import assertPage


def check_archive(response: Response) -> None:
    page = assertPage(response, component="Catalog")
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
from orionis.inertia.listeners import event_payload

payload = event_payload(
    "CatalogChanged",
    props={"rows": [{"id": 1, "title": "Atlas"}]},
)
```

For local debugging enable `devtools=True` only with debugging active, a local connection and a local host. Diagnostic history is temporary and process-local. A separate session must not be able to read its entries under `/_inertia/devtools/entries`. Do not expose that route or diagnostic headers in production.

## Troubleshooting and upgrades

| Symptom | Check |
| --- | --- |
| Server fails at boot | Verify manifest entry, route collisions, active CSRF protection and session store compatibility. |
| Correct HTML but a blank page | Inspect modules, CORS, CSP and Vite origin. Check the component name, extension and root ID. |
| Only early validation fails | Verify that the action declares a single input schema and `precognition=True`. Keep CSRF protection. |
| Repeated `409` responses | Compare versions, assets and workers. Without a navigation control header, investigate a session conflict. |
| A notice never appears | Check batch expiry, origin, identity and GET destination. Redact the correlation parameter from traces. |
| SSR falls back or returns `503` | Check the allowed origin, private network, process health, payload sizes and client/server versions. |

Before migrating from an external adapter, inventory providers, redirects and assets still used by other views. Move read and write routes together. Remove duplicate providers only when no other flow needs them. Verify the shared session and let previous return data expire.

Publish hashed assets before switching the backend. Retain previous files during the transition. Deploy code, regenerated caches, manifest and SSR bundle from the same build. Drain old workers that might update sessions unconditionally. With multiple workers use shared storage with verified atomic operations. The memory driver is for one process. Rehearse the full rollback before accepting traffic.
