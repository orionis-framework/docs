---
title: "Vite assets in Jinja"
description: "Configure Vite in Orionis 1.21.0, load JavaScript, styles and images in Jinja, and deploy a production manifest."
editUrl: true
lastUpdated: false
---

Orionis 1.21.0 includes the `vite` Jinja helper and the Python service that resolves browser assets. Your template names the source files. In development it can load them directly from Vite. After a build the same template uses the versioned files listed in the manifest.

Use [plain Vite](#standalone-build) to compile Jinja assets from public npm packages. Projects that already include the Orionis plugin choose the entry that matches the rendering model.

| Application | JavaScript import | Default browser build | Default URL prefix |
| --- | --- | --- | --- |
| Server-rendered Jinja views | `@orionis-framework/vite-plugin` | `storage/app/public/build/` | `/static/build/` |
| [Native Inertia pages](/en/inertia/rendering) | `@orionis-framework/vite-plugin/inertia` | `storage/app/public/build/` | `/build/` |

For native Inertia, keep the starter's plugin and its root view. Orionis already injects the client tags into that document. Adding `vite()` to the same head could load a second application entry.

Jinja looks for `.vite/manifest.json` inside its build directory. Inertia reads `storage/inertia/client/manifest.json` outside the public disk. Both use hashed files in `storage/app/public/build/assets/` by default. Keep the manifests separate and never clear a shared output directory while the other integration is serving it.

## Connect an existing view

Use an Orionis application with a working [Jinja view](/en/views/rendering-templates). Run the commands from the directory containing `reactor`. The framework registers the helper automatically. You can keep using [`asset()`](/en/views/globals) for files that you publish directly to a disk.

<a id="standalone-build"></a>

### Build with Vite from the public registry

Use Node.js 20.19 or later on the 20.x line, or Node.js 22.12 or later. If the application has no `package.json`, create one with `npm init -y`. Install the development dependencies and retain the lockfile.

```sh
npm install --save-dev --save-exact vite@8.4.1
```

Merge `"build": "vite build"` into `scripts` in `package.json`. Put a CSS rule in `resources/css/app.css` and a JavaScript statement in `resources/js/app.js`. With the default public disk, save this configuration in `vite.config.mjs`.

```js
import { defineConfig } from 'vite'

export default defineConfig({
  base: '/static/build/',
  publicDir: false,
  build: {
    outDir: 'storage/app/public/build',
    emptyOutDir: false,
    manifest: true,
    rolldownOptions: {
      input: ['resources/css/app.css', 'resources/js/app.js'],
    },
  },
})
```

Run `npm run build`, start `uv run orionis serve` and [render both entries](#template-entries). Repeat the build after editing your files. For a custom disk, match `base`, `outDir` and `manifest` to the settings shown by `uv run orionis vite:paths --json`.

### Optional integration for hot reloading

The public npm registry did not offer `@orionis-framework/vite-plugin@0.4.0` when this guide was verified. The following configuration requires an approved plugin archive. If your project already declares the local file in `package-lock.json`, keep it at that path and run `npm ci`. If you have received the archive separately, install it from its location in the project.

```sh
npm install --save-dev ./vendor/npm/orionis-framework-vite-plugin-0.4.0.tgz
```

For this option add `"dev": "vite"` alongside the build script. Replace the plain configuration with this `vite.config.mjs`. The plugin handles entries, additional assets, refresh and the development marker.

```js
import { defineConfig } from 'vite'
import orionis from '@orionis-framework/vite-plugin'

export default defineConfig({
  plugins: [
    orionis({
      input: ['resources/css/app.css', 'resources/js/app.js'],
      assets: ['resources/images/**/*.svg', 'resources/fonts/**/*.woff2'],
      refresh: true,
    }),
  ],
})
```

<a id="template-entries"></a>

### Render both entries

Put this call in the `<head>` of your [base template](/en/views/template-language). Use project-relative paths with forward slashes. Jinja awaits the helper and renders the resulting tags.

```jinja
{{ vite(['resources/css/app.css', 'resources/js/app.js']) }}
```

### Start Orionis and Vite together

The commands in this section require the Orionis plugin and the `dev` script. For the standalone build, recompile with `npm run build` and use `serve` without `--hot`.

From the application root, run `uv run orionis serve --hot` with `APP_ENV=development` and `APP_DEBUG=True`. Leave `ORIONIS_VITE_DEV_ORIGIN` unset for automatic detection. Orionis starts Vite for the Jinja project alongside `reactor`. Set `APP_HOST`, `APP_PORT` and `VITE_PORT` in `.env` to reuse local settings. If the Vite port is unset, Orionis searches for a free one starting at 5173. To override `VITE_PORT` for a single run, use the following command.

```sh
uv run orionis serve --hot --vite-port=5175
```

This keeps the application's own port unchanged. Use `--port=8080` as well to serve pages at `http://127.0.0.1:8080/`. The [serve reference](/en/console/built-in-application#command-serve) lists restrictions and defaults. Press Ctrl+C to stop both servers. To manage them independently, run `npm run dev` and `uv run orionis serve` in separate terminals.

Open your view's **Orionis URL**. Check the browser's network panel for `/@vite/client` and both source files. With `--hot`, the **Orionis HTTP Server** panel also shows the active **Vite HMR** URL. Edit a stylesheet, then edit a template in `view.paths`. The HTTP worker keeps its PID. Vite updates the styles and, with `refresh: true`, reloads the page for matching templates. Otherwise, refresh the page manually. Enable `view.auto_reload` so Jinja reads the updated template on the next request.

To use compiled assets, stop the servers, run `npm run build` and start `uv run orionis serve`. Reload the page. With the default public disk, asset URLs now start with `/static/build/`. Jinja requires a live Vite server or a completed build. Automatic production builds on local startup apply only to the [native Inertia starter](/en/inertia/configuration).

## Select entries and files

| Template expression | Result |
| --- | --- |
| `{{ vite() }}` | Select the only entry. If multiple entries exist, name the ones to load. |
| `{{ vite('resources/js/app.js') }}` | Load one entry and its static dependencies. |
| `{{ vite('resources/css/app.css', 'resources/js/app.js') }}` | Load two entries. A single flat list, as shown above, has the same effect. |
| `{{ vite([]) }}` | Return empty markup without reading a marker or manifest. |
| `{{ vite.asset('resources/images/logo.svg') }}` | Resolve a browser URL for an asset. |

Group related entries in one call. The helper deduplicates shared files within a call, orders stylesheets before scripts and generates module preloads for static imports in the production build. Use names defined by your application and keep HTML autoescaping enabled. Never feed untrusted request values into the entry list.

### Include images and fonts

For an image used only in a template, put the file at `resources/images/logo.svg`. The `assets` patterns above tell Vite to include it even if no JavaScript module imports it.

```jinja
<img src="{{ vite.asset('resources/images/logo.svg') }}" alt="Orionis">
```

During development `vite.asset()` constructs a URL relative to the configured Vite base. After a build it looks for a manifest key or a unique output matching the source path. Keep asset patterns narrow. A pattern can expose matching files to browsers.

### Enable React Refresh

For a Jinja view that mounts a React component, install and register `@vitejs/plugin-react` alongside the default Orionis plugin. Include the JSX or TSX entry in `input`. Render the preamble before the entry.

```jinja
{{ vite.react_refresh() }}
{{ vite('resources/js/app.jsx') }}
```

The preamble imports the React Refresh runtime while the development server is selected. It returns empty markup when the manifest is in use.

## Configure the plugin

| Option | Default | Behavior |
| --- | --- | --- |
| `input` | `resources/js/app.js` | Choose one entry or an array of entries. A path or array can also be passed directly to `orionis()`. |
| `assets` | None | Include additional public files by source path or glob. |
| `refresh` | `false` | Set `true` to reload after template, language file or Python route changes. An array replaces the default patterns. |
| `python` | Automatic | Select the interpreter that runs Reactor in the application root. |
| `ssr` | None | Supply a server entry for a custom `vite build --ssr`. The default export writes it to `bootstrap/ssr/`. Keep this output private and provide your own runtime. |

For example, `refresh: ['resources/views/**', 'routes/**/*.py', '!routes/generated/**']` omits generated routes. The `@` alias defaults to `resources/js`. Existing application aliases take precedence.

## Resolve paths with Orionis

The default export invokes `reactor vite:paths --json` when starting the development server and when building. It checks the project's `.venv`, then `VIRTUAL_ENV`, then the system interpreter. A build machine must be able to load the application's Python environment and bootstrap. Run this diagnostic with the same interpreter.

```sh
uv run python reactor vite:paths --json
```

The plugin reads the command's JSON output. Keep bootstrap diagnostics off standard output. Check `root`, `publicPath`, `publicUrl`, `hotFile`, `buildDirectory` and `manifestFilename` before debugging browser requests.

The [public disk](/en/storage) supplies the local path and public URL. With the standard filesystem configuration, `PUBLIC_PATH` defaults to `storage/app/public` and `PUBLIC_URL` defaults to `/static`. For a CDN, set the disk's URL to its HTTP(S) base URL and publish the files there as part of deployment.

### Override the defaults

Use the `vite` section in [typed configuration](/en/application/configuration). The following settings apply to the default plugin and Jinja.

| Field | Environment variable | Default and scope |
| --- | --- | --- |
| `build_directory` | `ORIONIS_VITE_BUILD_DIRECTORY` | `build`, relative to the public disk. |
| `manifest_filename` | `ORIONIS_VITE_MANIFEST_FILENAME` | `.vite/manifest.json`, relative to the build directory. |
| `hot_file` | `ORIONIS_VITE_HOT_FILE` | `storage/framework/vite.hot`, relative to the application root. An absolute path must remain inside the application. |
| `dev_origin` | `ORIONIS_VITE_DEV_ORIGIN` | Unset. Permit only local development hosts by default. |

Use relative paths with forward slashes and no `..` for the build and manifest settings. Keep the marker private. To change the browser prefix to `/static/frontend/` while retaining the default public disk, set these values in the application's environment.

```dotenv
ORIONIS_VITE_BUILD_DIRECTORY=frontend
ORIONIS_VITE_MANIFEST_FILENAME=.vite/assets.json
ORIONIS_VITE_HOT_FILE=storage/framework/frontend.hot
```

Alternatively, call the builder on the existing application in `bootstrap/app.py` before `app.create()`. Fields defined in `config/vite.py` take precedence over matching builder values.

```python
app.withConfigVite(
    build_directory="frontend",
    manifest_filename=".vite/assets.json",
    hot_file="storage/framework/frontend.hot",
)
```

Refresh cached application configuration if necessary, inspect the paths again and restart Vite or rebuild. This example produces `storage/app/public/frontend/.vite/assets.json`.

## Development server and trusted origins

When the Vite server starts, the plugin writes a private JSON marker. The `schema` field is `1`, `instance` identifies the server, `baseUrl` ends in `/` and `entries` lists the source paths. Orionis reads this marker only with `APP_ENV=development` and `APP_DEBUG=True`. The plugin refreshes the timestamp every five seconds. Jinja can select a valid marker for up to twenty seconds after its last refresh. It checks the marker without opening a network connection. A forced shutdown can therefore leave browsers requesting a stopped server briefly.

By default, Jinja accepts development URLs with an explicit port on `localhost`, `127.0.0.1` and `[::1]`. If you use a trusted reverse proxy, set `ORIONIS_VITE_DEV_ORIGIN` to its exact HTTP(S) origin, without a path, trailing slash, credentials, query or fragment. This restricts which origin the marker may advertise. For example, set `ORIONIS_VITE_DEV_ORIGIN=https://vite.example.test` and merge the corresponding server settings into the Vite configuration.

```js
import { defineConfig } from 'vite'
import orionis from '@orionis-framework/vite-plugin'

export default defineConfig({
  plugins: [orionis({ input: ['resources/css/app.css', 'resources/js/app.js'] })],
  server: {
    origin: 'https://vite.example.test',
    cors: { origin: 'https://app.example.test' },
  },
})
```

Use the asset server's origin for `server.origin` and the page's origin for CORS. Configure the proxy for the HMR WebSocket as well. Only allow trusted processes to write the marker. Keep credentials out of `VITE_*` variables, which can be included in browser code.

Testing, production and development without debugging use the manifest. In local debug mode, automatic discovery of a separately started server falls back to the manifest if its marker is missing, expired or invalid. With `serve --hot`, Jinja requires a fresh marker matching the managed origin. It raises `ViteError` if the marker is missing, stale or belongs to another server. Stop the competing process, check the managed URL and restart both servers. [Inertia discovery](/en/inertia/configuration) checks loopback and probes `/@vite/client`. If separate servers run in one project, choose a distinct Jinja `hot_file`.

## Access the service in Python

Import `IVite` from `orionis.vite` and declare `vite: IVite` on a controller or service. Within an active request, `await app.make(IVite)`, the alias `orionis.vite` and the Jinja helper share a scoped instance. The first asset lookup loads the request snapshot. Later lookups in that request see the same version and URLs. The next request can see a new build. Use the concrete `Vite(paths)` for explicit construction in isolated tests.

```python
from orionis.vite import IVite


async def stylesheet(vite: IVite) -> str:
    return await vite.asset("resources/css/app.css")
```

| Python call | Result |
| --- | --- |
| `await vite.tags('resources/js/app.js')` | HTML markup for the selected entries. |
| `await vite.asset('resources/images/logo.svg')` | A URL string. |
| `await vite.reactRefresh()` | The React Refresh preamble or empty markup. |
| `await vite.version()` | The SHA-256 digest of the manifest or `None` when using the development server. |

## Deploy and verify

1. Install the locked dependencies on the build machine, including the development dependencies, and run `npm run build` with the target public URL configured.
2. Deploy the manifest and emitted files from the same build. Let Orionis read the manifest. Restrict public access to browser files. Keep the marker, manifest, private server bundles and environment files inaccessible over HTTP.
3. Load the page with `APP_ENV=production` and `APP_DEBUG=False`. Confirm that the stylesheet and module URLs return the expected content and the HTML contains no `/@vite/client`. Retain earlier versioned assets during a rolling deployment.

The Vite project reader allows up to 32 MiB each for `package.json` and `package-lock.json`. The generated Vite manifest allows up to 8 MiB. Use regular files and remove duplicate JSON keys at every level. If validation fails, inspect the relevant file and regenerate it with the correct tool.

| Symptom | Check |
| --- | --- |
| Reactor cannot resolve `vite:paths` | Verify the application root, Python interpreter and Orionis version. Check the command's JSON output. |
| `ViteError` for a missing manifest | Check the resolved build directory and manifest filename. Start Vite for local development or deploy a completed build. |
| `ViteError` for an entry or image | Compare the source path, including case, with `input`, `assets` and the manifest. Rebuild after changes. |
| A generated URL returns 404 | Compare the public disk's URL with the actual web server or CDN mapping. Verify that the matching hashed file was deployed. |

## Migrate from the standalone provider

1. Upgrade the application to Orionis 1.21.0 and remove manual registration of `ViteServiceProvider` from the bootstrap. Remove the `orionis-vite` Python dependency and any local wheel reference after migrating its imports.
2. Replace imports from `orionis_vite` with the corresponding names from `orionis.vite`, including `IVite`, `Vite`, `ViteConfig`, `VitePaths` and `ViteError`. Update direct Python calls from `react_refresh()` to `reactRefresh()`. Keep `vite.react_refresh()` in Jinja. For code that used `VitePaths.from_app(app)`, inject `VitePaths` or resolve it with `await app.make(VitePaths)`. Use `asDict()` for the path dictionary.
3. Retain the default npm import for Jinja. The optional `/inertia-vue` preset supports the earlier Vue bootstrap. For a native Inertia migration, follow the [Inertia client guide](/en/inertia/rendering).
4. Stop the previous development server. Refresh cached configuration, verify the resolved paths and rebuild. Test both the development and production paths before deployment.
