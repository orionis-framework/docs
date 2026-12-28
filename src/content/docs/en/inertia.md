---
title: "Your first Inertia.js page"
description: "Enable Inertia, then verify the first HTML visit and JSON navigation using Vue."
editUrl: true
lastUpdated: false
---

**Orionis 1.21.0.** Native pages are available from 1.18.0. The optional Jinja root view, development server integration and SSR commands in this guide require 1.19.0.

An Orionis route chooses a component and its data. Opening a direct link returns HTML. Subsequent visits through `Link` request JSON to update the page. Orionis continues to handle sessions and authorization.

<a id="manual-client"></a>

## Add Inertia to an application

Start with a [blank project](/en/getting-started/installation) using Orionis 1.21.0, Python 3.14, uv and Node 24 with npm. The three steps below use Vue and packages available from the public npm registry. They work without the Orionis Vite plugin. Follow [step 1](#catalog-routes) if your application has no frontend yet.

### If you already have an Inertia starter

The [installer 1.3.0](/en/getting-started/installation#inertia-starter) does not offer `--stack inertia` or `--frontend`. The following starter-specific instructions apply to a trusted project that already includes one of the Vue, React or Svelte clients and its local plugin archive. Keep `INERTIA_DEV_ORIGIN` unset and run this command at the application root.

```shell
uv run orionis serve
```

Open [the home page](http://127.0.0.1:8000/) at the address printed by Orionis. As a guest, follow the link to `/login` or `/sign-up`. Signed-in users can open `/home` or `/profile`. The [form exercise](/en/inertia/forms) adds `/reports` separately. The first development start can install dependencies and build the client. Later starts reuse unchanged assets.

For hot module replacement in Vue, React or Svelte, restart the application with `uv run orionis serve --hot`. Save `APP_HOST`, `APP_PORT` and `VITE_PORT` in the project's `.env` to reuse the same settings on each start. See [local development](/en/inertia/rendering) for an example with multiple projects.

The starter resolves `@orionis-framework/vite-plugin` from `vendor/npm/orionis-framework-vite-plugin-0.4.0.tgz`. Keep that file with `package.json` and `package-lock.json`. Use [the matching adapter configuration](/en/inertia/rendering) for the bundled client.

| What you want to change | Where to edit |
| --- | --- |
| HTML document, language and fixed metadata | [Root view](/en/inertia/configuration#customize-the-html-document) in `resources/views/app.html` |
| Navigation and visual structure shared across pages | `resources/js/Layouts/AppLayout.vue`, `AppLayout.tsx` or `AppLayout.svelte`, depending on the adapter |
| Content of a single page | Its component under `resources/js/Pages/` |
| Global styles | `resources/css/app.css` |
| Client initialization | `resources/js/app.ts` for Vue and Svelte or `resources/js/app.tsx` for React |
| Adapter and build settings | [Orionis plugin in `vite.config.ts`](/en/inertia/rendering) |

Orionis renders the Jinja view for the initial document. The client renders the shared layout and page component on each visit. Put a navigation bar that responds to page properties in `AppLayout` so that it stays up to date during JSON navigation.

The rest of this guide adds a catalog to an existing Vue 3 application. In an existing starter keep the installed [client adapter](/en/inertia/rendering), Vite configuration and existing pages. Add only the missing routes and components.

<a id="catalog-routes"></a>

## 1. Declare page routes

Add `inertia` to the existing call in `bootstrap/app.py` before `app.create()`. Keep your other project options.

```python
app.withRouting(
    web="routes/web.py",
    inertia="routes/pages.py",
)
```

Create `routes/pages.py` or append these declarations to the existing file. These read-only examples allow guests. Add [access controls](/en/inertia/forms) before showing private data.

```python
from orionis.http import Response
from orionis.inertia import IInertia
from orionis.support.facades import Route


async def catalog(inertia: IInertia) -> Response:
    return await inertia.render("Catalog", {"title": "Catalog"})


async def archive(inertia: IInertia) -> Response:
    return await inertia.render("Catalog", {"title": "Archive"})


Route.get("/catalog", catalog)
Route.get("/archive", archive)
```

The `inertia=` route dispatcher injects the active request's `IInertia`. The concrete `orionis.inertia.Inertia` annotation and the `from orionis.support.facades import Inertia` facade resolve the same visit. In a controller using that facade you can write `return await Inertia.render("Catalog", {"title": "Catalog"})`. Await `render`. The `flash` and `redirect` methods are synchronous. Never cache the request instance across visits.

## 2. Prepare Vue and Vite

These steps assume a project without an existing frontend and the default public disk. Keep an existing starter's dependencies, build scripts and layout, and skip to the `Catalog.vue` component. For the manual setup, run `npm init -y` if the application root lacks `package.json`. Install the public dependencies there.

```shell
npm install --save-exact @inertiajs/vue3@3.12.0 vue@3.5.46
npm install -D --save-exact @inertiajs/vite@3.12.0 @vitejs/plugin-vue@6.1.0 vite@8.4.1
```

Merge these fields into `package.json` and keep `package-lock.json`. This browser-only example uses `npm run build`. The starter adds its own type checks, hot reload integration and SSR scripts.

```json
{
  "type": "module",
  "scripts": {
    "build": "vite build && node publish-assets.mjs"
  }
}
```

Create `vite.config.ts`. The upstream plugin resolves the page components. Vite writes into a dedicated private directory that it can clear on the next build. Keep the SSR bundle outside this directory.

```ts
import { defineConfig } from 'vite'
import inertia from '@inertiajs/vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [inertia({ ssr: false }), vue()],
  publicDir: false,
  base: '/build/',
  build: {
    outDir: 'storage/inertia/client',
    manifest: 'manifest.json',
    rolldownOptions: { input: 'resources/js/app.ts' },
  },
})
```

Create `publish-assets.mjs` next to `package.json`. Copy only the hashed browser files to the public disk. Orionis reads `storage/inertia/client/manifest.json` privately and uses `/build/assets/` for browser URLs. For a custom disk, change the destination to the build directory reported by `uv run orionis vite:paths --json`, followed by `assets`.

```js
import { cp, mkdir } from 'node:fs/promises'

const output = 'storage/app/public/build/assets'
await mkdir(output, { recursive: true })
await cp('storage/inertia/client/assets', output, { recursive: true })
```

In a manual installation, create `resources/js/Layouts/AppLayout.vue` for the shared structure. Keep the existing layout in the starter.

```vue
<template>
  <main>
    <slot />
  </main>
</template>
```

Register the layout and page directory in `resources/js/app.ts`. Inertia navigation keeps the layout mounted while updating the page content.

```ts
import 'vite/modulepreload-polyfill'
import { createInertiaApp } from '@inertiajs/vue3'
import AppLayout from './Layouts/AppLayout.vue'

createInertiaApp({
  id: 'app',
  pages: './Pages',
  layout: () => AppLayout,
})
```

Create `resources/js/Pages/Catalog.vue`. The component name `Catalog` chosen by Python must match the case of the filename.

```vue
<script setup lang="ts">
import { Head, Link } from '@inertiajs/vue3'

defineProps<{ title: string }>()
</script>

<template>
  <Head :title="title" />
  <h1>{{ title }}</h1>
  <Link href="/catalog">Catalog</Link>
  <Link href="/archive">Archive</Link>
</template>
```

Add `resources/js/Pages/Error.vue` for errors on matched pages. The HTTP status is preserved. Errors before routing may remain ordinary HTTP responses.

```vue
<script setup lang="ts">
defineProps<{ status: number, message: string }>()
</script>

<template>
  <h1>{{ status }}</h1>
  <p>{{ message }}</p>
</template>
```

## 3. Serve the catalog

Set `APP_ENV=development`, `APP_DEBUG=True` and `INERTIA_AUTO_BUILD=False` in `.env` for the manual build. Stop any running Vite server and keep `INERTIA_DEV_ORIGIN` unset. Run these commands at the application root and repeat the build after editing the frontend.

```shell
npm run build
uv run orionis serve
```

When working with a starter that includes the Orionis plugin and its lockfile, you can instead let the [development server prepare the client](/en/inertia/configuration#when-orionis-builds-automatically) with `INERTIA_AUTO_BUILD=True`.

Open [the catalog](http://127.0.0.1:8000/catalog) and inspect the Network tab. The first response includes a `<div id="app">` root and an `application/json` script with `data-page="app"`. Click **Archive**. The title should change without another document download. The visit sends `X-Inertia: true`. The JSON response contains `component: "Catalog"`, `props.title: "Archive"` and `url: "/archive"`.

Continue with [on-demand properties](/en/inertia/properties), [form validation](/en/inertia/forms) or [production without a Vite development server](/en/inertia/rendering).
