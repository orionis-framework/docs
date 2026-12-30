---
title: "Vite, adapters and server-side rendering"
description: "Install the Orionis Vite plugin 1.0.0 from npm, configure Vue, React or Svelte with TypeScript and deploy client and SSR builds."
editUrl: true
lastUpdated: false
---

**Orionis 1.21.0.** Native pages are available from 1.18.0. The optional Jinja root view, development server integration and SSR commands in this guide require 1.19.0.

## Choose a client profile

Start with the [development setup](/en/inertia) and choose one adapter. The examples use Node 24, Vite 8.4.1, `@orionis-framework/vite-plugin@1.0.0` and Inertia 3.12.0. Keep a single resolved copy of `@inertiajs/core` in your lockfile.

| Client | Runtime dependencies | Vite plugin | Entry and components |
| --- | --- | --- | --- |
| Vue 3 | `vue`, `@inertiajs/vue3` | `@vitejs/plugin-vue`, `vue()` | `app.ts`, `Pages/*.vue` |
| React 19 | `react`, `react-dom`, `@inertiajs/react` | `@vitejs/plugin-react`, `react()` | `app.tsx`, `Pages/*.tsx` |
| Svelte 5 | `svelte`, `@inertiajs/svelte` | `@sveltejs/vite-plugin-svelte`, `svelte()` | `app.ts`, `Pages/*.svelte` |

When switching profiles, import `createInertiaApp` from the selected adapter and keep `pages: './Pages'`. Use the matching component and layout extensions. Choose one of the following configurations for `vite.config.ts` and keep it for both development and production.

## Configure the Orionis Vite plugin

From the directory containing `package.json`, install the shared build dependencies from npm. Then run the commands for your adapter.

```shell
npm install --save-dev --save-exact vite@8.4.1 @orionis-framework/vite-plugin@1.0.0 @inertiajs/vite@3.12.0
npm install --save-dev typescript @types/node@24
```

The `/inertia` entry registers `@inertiajs/vite` for you, configures the client and SSR builds and reports Vite's local origin. Call `orionis()` once. The main entry is for [Jinja assets](/en/views/vite). The `/inertia-vue` preset supports the earlier client-rendered Vue setup.

Version 1.0.0 includes TypeScript declarations. Use `satisfies InertiaOptions` to check a separate options object, as in the [React example](#react). Set only the values you need to override.

| Option | Type | Purpose |
| --- | --- | --- |
| `entry` | `string` | Client and SSR entry relative to the Vite root. Defaults to `resources/js/app.ts`. |
| `appRoot` | `string` | Orionis root relative to Vite. Defaults to `.`. Use `'..'` if the client lives in `frontend/`. |
| `python` | `string` | Python interpreter for `reactor vite:paths --json`. |
| `languagePath` | `string` or `false` | Catalog directory relative to the Orionis root. Defaults to `resources/lang`. Use `false` to disable reloads on catalog changes. |

### Vue

Use the default `resources/js/app.ts` entry for Vue 3.

```shell
npm install --save-exact vue@3.5.48 @inertiajs/vue3@3.12.0
npm install --save-dev --save-exact @vitejs/plugin-vue@6.1.2
```

```ts
import { defineConfig } from 'vite'
import orionis from '@orionis-framework/vite-plugin/inertia'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [orionis(), vue()],
})
```

### React

Set `INERTIA_ENTRY=resources/js/app.tsx` in the application's `.env` and use the same path in the plugin and the `build:ssr` script. If you configure Orionis directly in `config/inertia.py`, set `entry` to that path. The `.tsx` extension enables the React Refresh preamble in Orionis during development.

```shell
npm install --save-exact react@19.3.1 react-dom@19.3.1 @inertiajs/react@3.12.0
npm install --save-dev --save-exact @vitejs/plugin-react@6.4.0
npm install --save-dev @types/react@19 @types/react-dom@19
```

```ts
import { defineConfig } from 'vite'
import orionis, { type InertiaOptions } from '@orionis-framework/vite-plugin/inertia'
import react from '@vitejs/plugin-react'

const options = {
  entry: 'resources/js/app.tsx',
} satisfies InertiaOptions

export default defineConfig({
  plugins: [orionis(options), react()],
})
```

### Svelte

Use the named `svelte` export and the default `resources/js/app.ts` entry.

```shell
npm install --save-exact svelte@5.63.1 @inertiajs/svelte@3.12.0
npm install --save-dev --save-exact @sveltejs/vite-plugin-svelte@7.4.0
```

```ts
import { defineConfig } from 'vite'
import orionis from '@orionis-framework/vite-plugin/inertia'
import { svelte } from '@sveltejs/vite-plugin-svelte'

export default defineConfig({
  plugins: [orionis(), svelte()],
})
```

To type the translation keys in your layouts, see the [Vue, React and Svelte examples](/en/inertia/properties#page-translations).

## Customize local development

### Run both servers in one terminal

With `APP_ENV=development` and `APP_DEBUG=True`, leave `INERTIA_DEV_ORIGIN` unset. Save the optional address and ports in each project's `.env`. For the Vue example, use these values and run the command from the application root.

```dotenv
APP_HOST=127.0.0.1
APP_PORT=8001
VITE_PORT=5174
```

```shell
uv run orionis serve --hot
```

Open `http://127.0.0.1:8001/` in the starter. The browser loads modules from Vite on port 5174. Find the active URLs under **Service running at** and **Vite HMR** in the **Orionis HTTP Server** panel. Edit a Vue, React or Svelte component. Vite updates the browser while the HTTP worker keeps its PID. For the root template in `resources/views/app.html`, refresh the entire page to request fresh HTML with `view.auto_reload` enabled. Inertia visits that return JSON skip the template. Press Ctrl+C to stop both servers.

As a guest, follow the link to `/login`. The first document is HTML. The client requests JSON when you navigate with an Inertia link. The `/reports` route exists only after completing the [forms exercise](/en/inertia/forms).

You can run all three adapters in separate projects. For example, give each project the following settings, then use `uv run orionis serve --hot` in each terminal. Separate loopback hosts keep cookies isolated.

| Project | `APP_HOST` | `APP_PORT` | `VITE_PORT` | Browser URL |
| --- | --- | --- | --- | --- |
| Vue | `127.0.0.1` | `8001` | `5174` | `http://127.0.0.1:8001/` |
| Svelte | `127.0.0.2` | `8002` | `5175` | `http://127.0.0.2:8002/` |
| React | `127.0.0.3` | `8003` | `5176` | `http://127.0.0.3:8003/` |

`--host`, `--port` and `--vite-port` override the saved settings. A busy fixed port prevents startup. To search for a free Vite port starting at 5173, omit both `VITE_PORT` and `--vite-port`. Orionis supplies the local application origin to Vite. See [serve options](/en/console/built-in-application#command-serve) for the allowed origins and ports.

### Run Vite in a second terminal

Use `uv run orionis serve` without `--hot` if you prefer to run Vite yourself. When starting Vite manually, set `server.port` in `vite.config.ts` or provide the following process variables as needed. Keep the server on loopback.

| Variable | Default | When it applies |
| --- | --- | --- |
| `VITE_PORT` | `5173` | Port when starting the local Vite server. |
| `BACKEND_ORIGIN` | `http://127.0.0.1:8000` | CORS origin of the application open in the browser. |
| `SSR_PORT` | `13714` | Private renderer port embedded during `npm run build:ssr`. |

For example, if Orionis runs on port 8080, launch Vite in a second PowerShell terminal from the client directory.

```powershell
$env:BACKEND_ORIGIN = 'http://127.0.0.1:8080'
$env:VITE_PORT = '5174'
npm run dev
```

[Automatic discovery](/en/inertia/configuration) requires `APP_ENV=development`, `APP_DEBUG=True` and an unset `INERTIA_DEV_ORIGIN`. Open the application at `http://127.0.0.1:8080` and reload after switching between compiled assets and Vite. When using `serve --no-reload`, restart Orionis after switching.

## Build from the project root

Commit `package.json` and `package-lock.json` together. Include `tsconfig.json`, `vite.config.ts`, the adapter configuration, `resources/js`, `resources/css` and imported assets in the build. Run these commands with Node 24 and development dependencies in the directory containing `package.json`. Vite transpiles TypeScript. The starters use a separate `check` script to verify types.

```shell
npm ci
npm run check --if-present
npm run build
```

Choose the build context to match your disk configuration.

- In a frontend-only stage without `reactor` at the application root, the plugin uses `storage/app/public` and the `build` subdirectory. This stage can run without Python.
- If `reactor` is present, the plugin invokes Python with `reactor vite:paths --json`. Include the application, an interpreter with Orionis installed and the build environment's disk settings. Check `uv run orionis vite:paths --json` from the application root. Use this mode to preserve a custom public disk and build directory. If the Python application is unavailable in CI, copy the generated assets to the target disk explicitly during deployment.

Ship `resources/views/app.html` and any templates it extends with the Python application. Vite does not compile these views into the browser bundle.

## Deploy without a running Node process

With `dev_origin=None` and `ssr_url=None`, deploy the manifest and assets from the same build. At HTTP startup Orionis validates the entry and files and preloads only static dependencies.

| Artifact | Default location | Who reads it |
| --- | --- | --- |
| Client manifest | `storage/inertia/client/manifest.json` | Orionis only. Keep it outside every public disk. |
| Hashed assets | `storage/app/public/build/assets/` | Map `/build/assets/` to this directory on the static server. |
| Optional renderer | `storage/inertia/ssr/server.mjs` under `client_path` | Private Node process only when SSR is enabled. |

Publish hashed files before switching workers. Deny access to hidden files, source maps, the manifest and the renderer. Test `GET` and `HEAD` on an emitted asset. Keep page responses private and uncached. Applications without page routes do not need this build.

## Add SSR when the first HTML needs rendered content

The private renderer receives authorized page data and returns HTML for hydration. Orionis inserts the result into the same [root view](/en/inertia/configuration#customize-the-html-document) used for browser rendering. Keep `{{ inertia_head }}` and `{{ inertia_app }}` in place.

The plugin uses the client entry for both builds. If you added Inertia manually, check the `build:ssr` script in the client’s `package.json`.

| Adapter | Command for `build:ssr` |
| --- | --- |
| Vue or Svelte | `vite build --ssr resources/js/app.ts` |
| React | `vite build --ssr resources/js/app.tsx` |

Build both artifacts from the same source. If you choose a different private port, set `SSR_PORT` before building the renderer and update `INERTIA_SSR_URL` and `HTTP_CLIENT_ALLOWED_ORIGINS` to match.

```shell
npm run build
npm run build:ssr
```

Start the renderer in the foreground from the application root. The launcher looks for `storage/inertia/ssr/server.mjs` inside `client_path`. Keep Node and the runtime dependencies available on that host.

```shell
uv run orionis inertia:start-ssr
```

The launcher sets `NODE_ENV=production` for the child process before Node imports external dependencies. On Node 24, `--optimize-for-size` asks V8 to favor lower memory use without setting a hard limit. Monitor RSS, CPU and latency on representative pages. The launcher replaces the production preload used by older starters.

In a separate terminal in the same application, check the supervisor or request a stop.

```shell
uv run orionis inertia:status
uv run orionis inertia:stop-ssr
```

`inertia:status` returns `0` while the local supervisor holds its lock and `1` when stopped. Check `GET /health` separately from the private network for renderer readiness. The stop command operates on this application's local supervisor. Keep its control files private. In production, run the foreground command under a process manager. Configure it to stop the entire process tree on shutdown or restart so that Node cannot keep running if the supervisor is forcibly terminated.

Keep the server bundle outside the public directory. Orionis sends `POST /render` to a private origin. Never expose this service, its health check or `/shutdown` through the public proxy. Starting the process leaves the application's rendering policy unchanged.

Enable SSR in the application by authorizing the origin in the [HTTP client](/en/http-client) and setting `ssr_url` in Inertia. In the starter, merge these variables into the local `.env`, preserve other authorized origins and restart Orionis. Keep the renderer running when testing this configuration.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['http://127.0.0.1:13714']"
INERTIA_SSR_URL="http://127.0.0.1:13714"
INERTIA_SSR_REQUIRED=False
```

If you configure these sections in the builder, preserve all other settings in the corresponding calls.

```python
renderer = "http://127.0.0.1:13714"
app.withConfigHttpClient(allowed_origins=(renderer,))
app.withConfigInertia(ssr_url=renderer, ssr_required=False)
```

Use a canonical loopback origin or a private IP with TLS. Omit paths, credentials, query strings and fragments. The Orionis plugin prepares SSR only for the server build. Leave `INERTIA_SSR_URL` unset during hot reloading.

Discovery through `vite.hot` configures browser assets only. To send page data to a renderer, explicitly set `INERTIA_SSR_URL` and allow that origin in `HTTP_CLIENT_ALLOWED_ORIGINS`, or configure both values in the builder. The usual endpoint is `POST /render`. Only a custom development integration that explicitly sets `INERTIA_DEV_ORIGIN` and `INERTIA_SSR_URL` to the same origin needs to provide `POST /__inertia_ssr`.

## Check fallback behavior

Inspect the initial HTML with JavaScript disabled. Look for a root with `data-server-rendered="true"`. Enable JavaScript again and verify that hydration does not duplicate the component. A subsequent JSON visit should not call Node.

The renderer accepts up to 1 MiB per request and 2 MiB per response. Each instance admits eight concurrent calls with an 800 ms budget, including up to 100 ms to connect. Stricter HTTP client limits still apply. Orionis neither forwards user cookies nor follows redirects. If rendering fails, the browser can mount the same page data. With `ssr_required=True` the response is `503`. Test both modes before deployment.

See the [official Inertia protocol](https://laravel.com/inertia/docs/the-protocol), [SSR guide](https://laravel.com/inertia/docs/server-side-rendering) and [Vite backend integration](https://vite.dev/guide/backend-integration) for the external tools' contracts.
