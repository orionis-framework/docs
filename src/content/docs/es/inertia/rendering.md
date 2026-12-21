---
title: "Vite, adaptadores y renderizado en servidor"
description: "Prepara Vue, React o Svelte, publica los assets de producción y habilita SSR con un servicio privado opcional."
editUrl: true
lastUpdated: false
---

**Requisito de versión.** La integración nativa de Inertia requiere Orionis 1.18.0 o posterior.

## Elige el perfil del cliente

Usa la [configuración de desarrollo](/es/inertia) como base. Los ejemplos usan Node 24, Vite 8.4.1, `@inertiajs/vite@3.12.0` y el adaptador oficial 3.12.0 que corresponda. Conserva una sola resolución de `@inertiajs/core` en el archivo de bloqueo.

| Cliente | Dependencias de ejecución | Complemento de Vite | Entrada y componentes |
| --- | --- | --- | --- |
| Vue 3 | `vue`, `@inertiajs/vue3` | `@vitejs/plugin-vue`, `vue()` | `app.ts`, `Pages/*.vue` |
| React 19 | `react`, `react-dom`, `@inertiajs/react` | `@vitejs/plugin-react`, `react()` | `app.tsx`, `Pages/*.tsx` |
| Svelte 5 | `svelte`, `@inertiajs/svelte` | `@sveltejs/vite-plugin-svelte`, `svelte()` | `app.ts`, `Pages/*.svelte` |

Al cambiar de perfil, importa `createInertiaApp` desde el adaptador correspondiente, usa su complemento y conserva `pages: './Pages'`. Para React declara `entry="resources/js/app.tsx"` también en Orionis. En desarrollo, esa extensión activa el preámbulo de React Refresh. El complemento Svelte exporta `svelte` como función nombrada.

## Publica sin depender de un proceso Node

Con `dev_origin=None` y `ssr_url=None`, ejecuta `npm ci` y `npx vite build` donde se construyen los artefactos. Distribuye `public/build` junto a tu aplicación. Al arrancar HTTP, Orionis lee `public/build/.vite/manifest.json`, valida la entrada y sus archivos y prepara enlaces de CSS y módulos. Sólo las dependencias estáticas se precargan.

Configura el servidor de archivos estáticos para publicar `/build/` desde `public/build/`. Impide el acceso a `.vite`, archivos ocultos y mapas de fuentes. Usa caché prolongada para recursos con hash. Las respuestas de página deben permanecer privadas y sin almacenamiento. Una sesión web convencional o una API sin páginas no necesita este build.

## Añade SSR cuando necesites HTML inicial con contenido

El servidor privado recibe los datos autorizados de la página y devuelve HTML para hidratar. Usa una compilación independiente para este proceso. Por ejemplo, en Vue sustituye la configuración de Vite del tutorial por la siguiente.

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

Construye el cliente y el servidor desde el mismo código. El nombre de la entrada del comando SSR debe coincidir con el de la configuración de Vite. Asegúrate de que Node trate el paquete como ES modules (`"type": "module"` en `package.json`).

```shell
npx vite build
npx vite build --ssr resources/js/app.ts
```

La plantilla Inertia incluye `ssr-production.mjs` y un script `ssr` en `package.json`. Inicia el servicio con `npm run ssr`. Para una instalación manual, crea el siguiente archivo en la raíz de la aplicación e inclúyelo en el despliegue. La precarga selecciona las versiones de producción de las dependencias externas antes de importar el renderer. Sólo afecta a este proceso. Mantén el servidor de desarrollo de Vite sin cambios.

```js
// ssr-production.mjs
process.env.NODE_ENV = 'production'
```

```shell
node --optimize-for-size --import ./ssr-production.mjs storage/inertia/ssr/server.mjs
```

En Node 24, `--optimize-for-size` indica a V8 que priorice el ahorro de memoria. No fija un límite absoluto. Compara la memoria residente (RSS), la CPU y la latencia con una carga representativa. Al actualizar Node, revisa `node --v8-options` porque [las opciones de V8 pueden cambiar](https://nodejs.org/download/release/latest-v24.x/docs/api/cli.html#useful-v8-options). Para usar la política predeterminada de V8, omite sólo `--optimize-for-size` y conserva la precarga de producción.

Ejecuta Node mediante un supervisor con las dependencias de ejecución disponibles. Mantén el bundle fuera del directorio público. Sólo el supervisor debe acceder a `GET /health`. Orionis usa `POST /render`. Nunca publiques este servicio ni `/shutdown` en el proxy web.

Configura el origen tanto en el [cliente HTTP](/es/http-client) como en Inertia. Integra estos valores con las opciones existentes, sin sustituir otros orígenes autorizados. Si tus archivos de proyecto fijan estas secciones, modifica los campos equivalentes allí.

```python
renderer = "http://127.0.0.1:13714"
app.withConfigHttpClient(allowed_origins=(renderer,))
app.withConfigInertia(ssr_url=renderer, ssr_required=False)
```

Usa un origen canónico de loopback o una IP privada con TLS y sin ruta, credenciales, consulta ni fragmento. En desarrollo, si tu complemento proporciona SSR y `ssr_url` coincide con `dev_origin`, Orionis usa `POST /__inertia_ssr`. La configuración anterior sólo habilita SSR en la compilación del servidor.

## Comprueba la degradación

Inspecciona la respuesta HTML de una visita directa con JavaScript desactivado. Debe incluir una raíz con `data-server-rendered="true"`. Vuelve a activar JavaScript y comprueba que la hidratación no duplique el componente. Una navegación JSON posterior no debe invocar Node.

El adaptador limita cada petición de render a 1 MiB de entrada y 2 MiB de respuesta, ocho llamadas simultáneas por instancia y un presupuesto de 800 ms, incluidos hasta 100 ms para conectar. Se respetan límites más estrictos del cliente HTTP. No se reenvían las cookies de usuario ni se siguen redirecciones. Si falla el renderer, Orionis puede montar en el navegador con los mismos datos. Con `ssr_required=True` devuelve `503`. Prueba ambos comportamientos antes de desplegar.

Consulta el [protocolo oficial de Inertia](https://laravel.com/inertia/docs/the-protocol), la [guía de SSR](https://laravel.com/inertia/docs/server-side-rendering) y la [integración de Vite](https://vite.dev/guide/backend-integration) para el contrato de los componentes externos.
