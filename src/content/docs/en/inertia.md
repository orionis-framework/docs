---
title: "Your first Inertia.js page"
description: "Enable Inertia, then verify the first HTML visit and JSON navigation using Vue."
editUrl: true
lastUpdated: false
---

An Orionis route chooses a component and its data. Opening a direct link returns HTML. Subsequent visits through `Link` request JSON to update the page. Orionis continues to handle sessions and authorization.

<a id="manual-client"></a>

## Add Inertia to an application

Start with a [blank project](/en/getting-started/installation) using Python 3.14, uv and Node 24 with npm. This guide builds a Vue 3 catalog with TypeScript and the Orionis Vite plugin. If your application has no frontend yet, start with [the page routes](#catalog-routes).

### Use an Inertia starter

To start with a complete application, choose Vue in the [installer](/en/getting-started/installation#inertia-starter). Run these commands from the parent directory. Use `react` or `svelte` instead of `vue` for the other adapters.

```shell
orionis new shop --stack inertia --frontend vue --migrate --no-interaction
cd shop
```

If your project already includes a Vue, React or Svelte client, keep its adapter and pages. To upgrade the plugin, run this command in the directory containing `package.json`.

```shell
npm install --save-dev vite@latest @orionis-framework/vite-plugin@latest @inertiajs/vite@latest
```

Check [your adapter’s Vite configuration](/en/inertia/rendering) and commit both `package.json` and `package-lock.json`. In a trusted project, leave `INERTIA_DEV_ORIGIN` unset and start Orionis from the application root.

```shell
uv run orionis serve
```

Open [the home page](http://127.0.0.1:8000/) at the address printed by Orionis. As a guest, follow the link to `/login` or `/sign-up`. Signed-in users can open `/home` or `/profile`. The [form exercise](/en/inertia/forms) adds `/reports` separately. The first development start can install dependencies and build the client. Later starts reuse unchanged assets.

For hot module replacement in Vue, React or Svelte, restart the application with `uv run orionis serve --hot`. Save `APP_HOST`, `APP_PORT` and `VITE_PORT` in the project's `.env` to reuse the same settings on each start. See [local development](/en/inertia/rendering) for an example with multiple projects.

| What you want to change | Where to edit |
| --- | --- |
| HTML document, language and fixed metadata | [Root view](/en/inertia/configuration#customize-the-html-document) in `resources/views/app.html` |
| Navigation and visual structure shared across pages | `resources/js/Layouts/AppLayout.vue`, `AppLayout.tsx` or `AppLayout.svelte`, depending on the adapter |
| Content of a single page | Its component under `resources/js/Pages/` |
| Global styles | `resources/css/app.css` |
| Client initialization | `resources/js/app.ts` for Vue and Svelte or `resources/js/app.tsx` for React |
| Adapter and build settings | [Orionis plugin in `vite.config.ts`](/en/inertia/rendering) |

Orionis renders the Jinja view for the initial document. The client renders the shared layout and page component on each visit. Put a navigation bar that responds to page properties in `AppLayout` so that it stays up to date during JSON navigation.

To follow the catalog example in an existing Vue 3 starter, add only the missing routes and components.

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

Merge this into the corresponding steps of your existing bootstrap, keeping the other settings and a single application creation call.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.withRouting(web="routes/web.py", inertia="routes/pages.py")
    return app.create()
```

<a id="vite-plugin-install"></a>

## 2. Prepare Vue and Vite

If your Vue starter already uses the Orionis plugin, skip to [`Catalog.vue`](#catalog-component). Otherwise, run `npm init -y` at the application root if `package.json` is missing. Install the Vue adapter and the build tools from npm.

```shell
npm install @inertiajs/vue3@latest vue@latest
npm install --save-dev vite@latest @orionis-framework/vite-plugin@latest @inertiajs/vite@latest @vitejs/plugin-vue@latest
```

Merge these fields into `package.json` and keep `package-lock.json`. If your previous build copied assets into the public disk manually, remove that step. The Orionis plugin writes them directly.

```json
{
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build"
  }
}
```

Create `vite.config.ts`. The `/inertia` entry point registers `@inertiajs/vite` for you. Keep it installed as a direct dependency and call only `orionis()` and `vue()` in `plugins` to avoid applying the Inertia transform twice.

```ts
import { defineConfig } from 'vite'
import orionis, { type InertiaOptions } from '@orionis-framework/vite-plugin/inertia'
import vue from '@vitejs/plugin-vue'

const options: InertiaOptions = { entry: 'resources/js/app.ts' }

export default defineConfig({
  plugins: [orionis(options), vue()],
})
```

The plugin includes TypeScript declarations for `.ts` and `.tsx` projects. The `InertiaOptions` type lets your editor check the configuration. Vite transpiles TypeScript during the build. If your Vue project uses `vue-tsc`, run `npx vue-tsc@latest --noEmit` separately to check types.

`entry` defaults to `resources/js/app.ts`. Keep the path relative to the Vite project and match `INERTIA_ENTRY` in Orionis.

With the default public disk, `npm run build` writes the browser files to `storage/app/public/build/assets/`. Orionis reads `storage/inertia/client/manifest.json` privately and serves the files under `/build/assets/`. To inspect custom paths, run `uv run orionis vite:paths --json`.

Create `resources/js/Layouts/AppLayout.vue` for the shared layout.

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

<a id="catalog-component"></a>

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

With the build script and lockfile above, you can set `INERTIA_AUTO_BUILD=True` to let the [development server prepare the client](/en/inertia/configuration#when-orionis-builds-automatically) at startup.

Open [the catalog](http://127.0.0.1:8000/catalog) and inspect the Network tab. The first response includes a `<div id="app">` root and an `application/json` script with `data-page="app"`. Click **Archive**. The title should change without another document download. The visit sends `X-Inertia: true`. The JSON response contains `component: "Catalog"`, `props.title: "Archive"` and `url: "/archive"`.

Continue with [on-demand properties](/en/inertia/properties), [form validation](/en/inertia/forms) or [production without a Vite development server](/en/inertia/rendering).
