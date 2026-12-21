---
title: "Vite, adapters and server-side rendering"
description: "Build Vue, React or Svelte assets, publish them for production and enable an optional private SSR service."
editUrl: true
lastUpdated: false
---

**Version requirement.** Native Inertia support requires Orionis 1.18.0 or later.

## Choose a client profile

Start from the [development setup](/en/inertia). The examples use Node 24, Vite 8.4.1, `@inertiajs/vite@3.12.0` and the corresponding 3.12.0 client adapter. Keep a single resolved copy of `@inertiajs/core` in your lockfile.

| Client | Runtime dependencies | Vite plugin | Entry and components |
| --- | --- | --- | --- |
| Vue 3 | `vue`, `@inertiajs/vue3` | `@vitejs/plugin-vue`, `vue()` | `app.ts`, `Pages/*.vue` |
| React 19 | `react`, `react-dom`, `@inertiajs/react` | `@vitejs/plugin-react`, `react()` | `app.tsx`, `Pages/*.tsx` |
| Svelte 5 | `svelte`, `@inertiajs/svelte` | `@sveltejs/vite-plugin-svelte`, `svelte()` | `app.ts`, `Pages/*.svelte` |

When switching profiles, import `createInertiaApp` from the appropriate adapter, use its plugin and keep `pages: './Pages'`. For React, also set `entry="resources/js/app.tsx"` in Orionis. During development this extension enables the React Refresh preamble. The Svelte plugin exposes a named `svelte` export.

## Deploy without a running Node process

With `dev_origin=None` and `ssr_url=None`, run `npm ci` and `npx vite build` in your build environment. Ship `public/build` with the application. During HTTP startup Orionis reads `public/build/.vite/manifest.json`, validates the entry and its files, and prepares stylesheets and modules. Only static dependencies are preloaded.

Configure your static server to serve `/build/` from `public/build/`. Deny access to `.vite`, hidden files and source maps. Cache hashed assets for a long time. Page responses must remain private and uncached. Traditional web and API applications without page routes do not need this build.

## Add SSR when the first HTML needs rendered content

The private renderer receives the authorized page data and returns hydratable HTML. Build a separate artifact for that process. For Vue, replace the tutorial's Vite configuration with the following.

```ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import inertia from '@inertiajs/vite'

const entry = 'resources/js/app.ts'
const host = '127.0.0.1'
const port = Number(process.env.VITE_PORT ?? 5173)

export default defineConfig(({ command, isSsrBuild }) => ({
  publicDir: false,
  base: command === 'serve' ? '/' : '/build/',
  plugins: [
    inertia({
      ssr: isSsrBuild ? {
        entry,
        host,
        port: Number(process.env.SSR_PORT ?? 13714),
        sourcemap: false,
        formatErrors: false,
      } : false,
    }),
    vue(),
  ],
  server: {
    host,
    port,
    strictPort: true,
    origin: `http://${host}:${port}`,
    cors: { origin: process.env.BACKEND_ORIGIN ?? 'http://127.0.0.1:8000' },
  },
  build: {
    outDir: isSsrBuild ? 'storage/inertia/ssr' : 'public/build',
    manifest: !isSsrBuild,
    sourcemap: false,
    rolldownOptions: {
      input: entry,
      output: isSsrBuild ? { entryFileNames: 'server.mjs' } : {},
    },
  },
}))
```

Build the client and server from the same source. The entry passed to the SSR command must match the Vite configuration. Ensure Node loads the package as ES modules (`"type": "module"` in `package.json`).

```shell
npx vite build
npx vite build --ssr resources/js/app.ts
```

The Inertia starter includes `ssr-production.mjs` and a `ssr` script in `package.json`. Start it with `npm run ssr`. For a manual setup, create the following file in your application root and include it in your deployment. Preloading it selects production builds of external dependencies before Node imports the renderer. It only affects this process. Leave the Vite development server unchanged.

```js
// ssr-production.mjs
process.env.NODE_ENV = 'production'
```

```shell
node --optimize-for-size --import ./ssr-production.mjs storage/inertia/ssr/server.mjs
```

On Node 24, `--optimize-for-size` asks V8 to favor lower memory use. It does not set a hard limit. Compare resident memory (RSS), CPU and latency under representative load. Check `node --v8-options` after a runtime upgrade because [V8 flags may change](https://nodejs.org/download/release/latest-v24.x/docs/api/cli.html#useful-v8-options). To use the default V8 policy, omit only `--optimize-for-size` and keep the production preload.

Supervise the Node process and provide its runtime dependencies. Keep the bundle outside the public directory. Only the supervisor should access `GET /health`. Orionis sends `POST /render`. Never expose the renderer or `/shutdown` through the public proxy.

Configure the origin in both the [HTTP client](/en/http-client) and Inertia. Merge these values with existing settings and keep any other authorized origins. If your project config files define these sections, update the corresponding fields there.

```python
renderer = "http://127.0.0.1:13714"
app.withConfigHttpClient(allowed_origins=(renderer,))
app.withConfigInertia(ssr_url=renderer, ssr_required=False)
```

Use a canonical loopback origin or a private IP with TLS. Omit paths, credentials, query strings and fragments. During development, if the plugin provides SSR and `ssr_url` matches `dev_origin`, Orionis posts to `/__inertia_ssr`. The configuration above enables SSR only for the server build.

## Check fallback behavior

Inspect the initial HTML with JavaScript disabled. Look for a root with `data-server-rendered="true"`. Enable JavaScript again and verify that hydration does not duplicate the component. A subsequent JSON visit should not call Node.

The renderer accepts up to 1 MiB per request and 2 MiB per response. Each instance admits eight concurrent calls with an 800 ms budget, including up to 100 ms to connect. Stricter HTTP client limits still apply. Orionis neither forwards user cookies nor follows redirects. If rendering fails, the browser can mount the same page data. With `ssr_required=True` the response is `503`. Test both modes before deployment.

See the [official Inertia protocol](https://laravel.com/inertia/docs/the-protocol), [SSR guide](https://laravel.com/inertia/docs/server-side-rendering) and [Vite backend integration](https://vite.dev/guide/backend-integration) for the external tools' contracts.
