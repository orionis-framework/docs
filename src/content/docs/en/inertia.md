---
title: "Your first Inertia.js page"
description: "Enable Inertia, then verify the first HTML visit and JSON navigation using Vue."
editUrl: true
lastUpdated: false
---

**In development.** This guide covers the Orionis `feature/inertia` branch. Published version 1.17.0 does not include this integration.

An Orionis route chooses a component and its data. Opening a direct link returns HTML. Subsequent visits through `Link` request JSON to update the page. Orionis continues to handle sessions and authorization.

Use an existing Orionis application running the branch above, Node 24 and Vue 3. The Python adapter ships with the framework. Choose one [frontend adapter](/en/inertia/rendering) per application.

## 1. Declare page routes

Add `inertia` to the existing call in `bootstrap/app.py` before `app.create()`. Keep your other project options.

```python
app.withRouting(
    web="routes/web.py",
    inertia="routes/pages.py",
)
```

Create `routes/pages.py`. Orionis injects `Inertia` for the current request. These read-only examples allow guests. Add [access controls](/en/inertia/forms) before showing private data.

```python
from orionis.http import Response
from orionis.inertia import Inertia
from orionis.support.facades import Route


async def catalog(inertia: Inertia) -> Response:
    return await inertia.render("Catalog", {"title": "Catalog"})


async def archive(inertia: Inertia) -> Response:
    return await inertia.render("Catalog", {"title": "Archive"})


Route.get("/catalog", catalog)
Route.get("/archive", archive)
```

## 2. Prepare Vue and Vite

From the application root, add these dependencies to your npm project. Preserve any existing configuration and lockfile. These versions match the branch's test profile.

```shell
npm install --save-exact @inertiajs/vue3@3.12.0 vue@3.5.46
npm install -D --save-exact @inertiajs/vite@3.12.0 @vitejs/plugin-vue@6.1.0 vite@8.4.1
```

Use `vite.config.mts` or merge these settings into the configuration file Vite already loads. The example pins the development origin.

```ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import inertia from '@inertiajs/vite'

export default defineConfig(({ command }) => ({
  publicDir: false,
  base: command === 'serve' ? '/' : '/build/',
  plugins: [inertia({ ssr: false }), vue()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    origin: 'http://127.0.0.1:5173',
    cors: { origin: 'http://127.0.0.1:8000' },
  },
  build: {
    outDir: 'public/build',
    manifest: true,
    rolldownOptions: { input: 'resources/js/app.ts' },
  },
}))
```

Enable the Inertia plugin's page resolution in `resources/js/app.ts`.

```ts
import 'vite/modulepreload-polyfill'
import { createInertiaApp } from '@inertiajs/vue3'

createInertiaApp({ id: 'app', pages: './Pages' })
```

Create `resources/js/Pages/Catalog.vue`. The component name `Catalog` chosen by Python must match the case of the filename.

```vue
<script setup lang="ts">
import { Head, Link } from '@inertiajs/vue3'

defineProps<{ title: string }>()
</script>

<template>
  <Head :title="title" />
  <main>
    <h1>{{ title }}</h1>
    <Link href="/catalog">Catalog</Link>
    <Link href="/archive">Archive</Link>
  </main>
</template>
```

Add `resources/js/Pages/Error.vue` for errors on matched pages. The HTTP status is preserved. Errors before routing may remain ordinary HTTP responses.

```vue
<script setup lang="ts">
defineProps<{ status: number, message: string }>()
</script>

<template>
  <main><h1>{{ status }}</h1><p>{{ message }}</p></main>
</template>
```

## 3. Start both processes in development

With a local development environment and debugging enabled, set the Vite origin before `app.create()`. If `config/inertia.py` exists, check [configuration precedence](/en/inertia/configuration).

```python
app.withConfigInertia(dev_origin="http://127.0.0.1:5173")
```

Run `npx vite` in one terminal. In another, activate the Python environment and run the usual development server.

```shell
python reactor serve --host 127.0.0.1 --port 8000
```

Open [the catalog](http://127.0.0.1:8000/catalog) and inspect the Network tab. The first response includes a `<div id="app">` root and an `application/json` script with `data-page="app"`. Click **Archive**. The title should change without another document download. The visit sends `X-Inertia: true`. The JSON response contains `component: "Catalog"`, `props.title: "Archive"` and `url: "/archive"`.

Continue with [on-demand properties](/en/inertia/properties), [form validation](/en/inertia/forms) or [production without a Vite development server](/en/inertia/rendering).
