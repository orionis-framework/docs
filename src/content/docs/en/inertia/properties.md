---
title: "Properties and partial reloads"
description: "Control the data each request computes with optional, deferred, shared and mergeable props."
editUrl: true
lastUpdated: false
---

**Compatibility.** These page APIs are available from Orionis 1.18.0. This guide uses the [1.21.0 development setup](/en/inertia).

## Compute only authorized, selected data

The first argument to `render` is the final component. Each property can be a JSON value or a synchronous or asynchronous zero-argument function. Pass `load_rows` to postpone the work. Calling `load_rows()` while constructing the dictionary bypasses selection and may leave an unawaited coroutine.

```python
from orionis.http import Response
from orionis.inertia import Inertia, always, defer, once, optional


async def load_rows() -> list[dict]:
    return [{"id": "1", "title": "Atlas"}]


async def catalog(inertia: Inertia) -> Response:
    inertia.share({"site": {"name": "Library"}})
    return await inertia.render("Catalog", {
        "title": "Catalog",
        "rows": load_rows,
        "language": always("en"),
        "help": optional(lambda: "Search by title"),
        "summary": defer(lambda: {"count": 1}, group="stats"),
        "formats": once(["pdf", "csv"], key="formats.v1"),
    })
```

Replace the `catalog` action in the [first example](/en/inertia). Treat `help` and `summary` as optional in the component. On the first load `summary` appears under `deferredProps.stats` and the client makes a second visit for the data. The page does not advertise `help`. Request it with a button in the Vue page.

```vue
<script setup lang="ts">
import { router } from '@inertiajs/vue3'

defineProps<{ title: string, help?: string, summary?: { count: number } }>()
</script>

<template>
  <main>
    <h1>{{ title }}</h1>
    <p v-if="summary">{{ summary.count }}</p>
    <button @click="router.reload({ only: ['help'] })">Help</button>
    <p v-if="help">{{ help }}</p>
  </main>
</template>
```

`only` selects branches and `except` removes excluded paths. `always` wins and `errors` is always present. An exclusion-only visit can include optional properties. Filters apply only when the final component matches. A redirect to a login component drops the old selection.

Declare separate leaves in `{"profile": {"name": get_name, "photo": get_photo}}` so a request for `profile.name` can skip the photo. A provider returning a complete object is evaluated as a unit. Authorize and limit every field in the projection before returning it.

## Shared, deferred and remembered values

To share data across pages, create `app/http/page_data.py` and set `shared="app.http.page_data.SharedPageData"`. Orionis builds the class for the request and accepts a synchronous or asynchronous `props` method. Use unique names. Validation owns `errors`. If you register `site` here, remove it from `inertia.share` in the example above.

```python
from orionis.http import Request


class SharedPageData:
    def props(self, request: Request) -> dict:
        return {"site": {"name": "Library"}}
```

Each `defer` group starts a separate request with its own permission and session checks. `rescue=True` allows a provider connection failure or timeout to appear in `rescuedProps`. Access denials, cancellations and serialization failures still propagate. Avoid blocking work on the event loop.

`once` lets the client remember a value. Use `expires_at` in Unix milliseconds, a new key or `fresh=True` to refresh it. An explicit partial reload can also force evaluation. Prefer stable public data such as supported file formats. Never authorize users from remembered state.

<a id="page-translations"></a>

## Share public translations

The [configuration guide](/en/inertia/configuration) distinguishes project defaults. The core uses `translations=False` and `translation_groups=()`. The Vue, React and Svelte starters enable the catalog and select the `ui` group. To enable it in another project, set `INERTIA_TRANSLATIONS=True` and `INERTIA_TRANSLATION_GROUPS="list:['ui']"`. Enabling translations without explicit groups fails validation.

To test fallback, put `{"nav":{"skip":"Skip to content","home":"Home"}}` in `resources/lang/en/ui.json` and `{"nav":{"skip":"Saltar al contenido"}}` in `resources/lang/es/ui.json`. With `APP_LOCALE=es` and `APP_FALLBACK_LOCALE=en`, `ui.nav.skip` appears in Spanish and `ui.nav.home` in English. The [translator](/en/localization) resolves fallback before sending messages. Keep private text outside public groups.

When enabled, Orionis reserves `page.props.i18n` and its child keys. It contains the active `locale`, the `locales` with public groups and the flat key-to-text map `messages`. HTML, SSR and partial visits use the same catalog, which counts toward `max_page_bytes`. A restricted `Error` page may include it even before authentication. If loading fails, that page omits the catalog and preserves the HTTP status. It also omits application shared props.

The [Orionis Vite plugin 1.0.0](/en/inertia/rendering) includes TypeScript declarations for each adapter. Pass a union of public keys to `useTranslations<NavigationKey>()` to check calls to `__`, `trans` and `choice`. Use `useTranslations()` for dynamic keys. Type checking cannot guarantee a message exists in the active language, so keep a fallback and render translations as text.

**Vue**

```vue
<script setup lang="ts">
import { useTranslations } from '@orionis-framework/vite-plugin/i18n/vue'

type NavigationKey = 'ui.nav.skip' | 'ui.nav.home'
const { __ } = useTranslations<NavigationKey>()
</script>

<template>
  <a href="#content">{{ __('ui.nav.skip', {}, 'Skip to content') }}</a>
</template>
```

**React**

```tsx
import { useTranslations } from '@orionis-framework/vite-plugin/i18n/react'

type NavigationKey = 'ui.nav.skip' | 'ui.nav.home'

export default function SkipLink() {
  const { __ } = useTranslations<NavigationKey>()
  return <a href="#content">{__('ui.nav.skip', {}, 'Skip to content')}</a>
}
```

**Svelte**

```svelte
<script lang="ts">
  import { useTranslations } from '@orionis-framework/vite-plugin/i18n/svelte'

  type NavigationKey = 'ui.nav.skip' | 'ui.nav.home'
  const { __ } = useTranslations<NavigationKey>()
  const label = $derived(__('ui.nav.skip', {}, 'Skip to content'))
</script>

<a href="#content">{label}</a>
```

Outside a component, import `createTranslator` from `@orionis-framework/vite-plugin/i18n`. Use `createTranslator<NavigationKey>(() => page.props.i18n)` with a callback that reads the latest page. You can also read `page.props.i18n?.messages?.['ui.nav.skip']` directly.

## Combine batches of collection data

Inside an authorized action, pass these descriptors to `render`. The server returns just the new batch and the client combines the entries.

```python
from orionis.inertia import deepMerge, merge, scroll

props = {
    "updates": merge([{"id": "8", "title": "Atlas"}], match_on="id"),
    "notes": merge(["new"], prepend=True),
    "settings": deepMerge({"view": {"size": 10}}),
    "files": scroll({
        "data": [{"id": "7", "title": "Maps"}],
        "previousPage": None,
        "currentPage": "first",
        "nextPage": "second",
    }, page_name="files", match_on="id"),
}
```

`merge(..., path="data", match_on="id")` addresses an inner collection. Each item must have a distinct identity within its batch. `scroll` also accepts a native `Paginator` with items already projected to public JSON. Use different page names for independent lists. After changing a filter, `router.reload({ reset: ['files'] })` replaces the previous results.

## Data boundaries

Project entities, dates, monetary amounts and files to explicit data before returning them. Output supports string-keyed objects, lists, strings, finite numbers, booleans and `None`. Use strings for IDs outside ±`(2^53 − 1)`. Enabling `preserve_big_integers=True` reserves the `$bigint` key and the client sends those integers back as decimal strings. Keep secrets out of history and the SSR service.
