---
title: "Primera página con Inertia.js"
description: "Activa Inertia y prueba una primera visita HTML y la navegación por JSON con Vue."
editUrl: true
lastUpdated: false
---

**Orionis 1.21.0.** Las páginas nativas están disponibles desde la versión 1.18.0. La vista raíz opcional de Jinja, la integración con el servidor de desarrollo y los comandos SSR de esta guía requieren la versión 1.19.0.

Una ruta de Orionis escoge el componente y sus datos. Al abrir el enlace directamente recibes HTML. Después, `Link` solicita JSON y el adaptador actualiza la página. La sesión y los permisos siguen en el servidor.

<a id="manual-client"></a>

## Añade Inertia a una aplicación

Empieza con un [proyecto blank](/es/getting-started/installation) con Orionis 1.21.0, Python 3.14, uv y Node 24 con npm. Los tres pasos de esta guía usan Vue y paquetes disponibles en el registro público de npm. Funcionan sin el plugin de Vite de Orionis. Si tu aplicación aún no tiene frontend, ve al [paso 1](#catalog-routes).

### Si ya tienes un esqueleto de Inertia

El [instalador 1.3.0](/es/getting-started/installation#inertia-starter) no ofrece `--stack inertia` ni `--frontend`. Las indicaciones para esqueletos se aplican a proyectos de confianza que ya incluyen un cliente de Vue, React o Svelte y el archivo local del plugin. Deja `INERTIA_DEV_ORIGIN` sin definir y ejecuta este comando en la raíz de la aplicación.

```shell
uv run orionis serve
```

Abre [la portada](http://127.0.0.1:8000/) en la dirección que muestra Orionis. Como invitado, sigue el enlace a `/login` o `/sign-up`. Tras iniciar sesión puedes entrar en `/home` o `/profile`. El [ejercicio de formularios](/es/inertia/forms) añade `/reports` por separado. El primer arranque en desarrollo puede instalar las dependencias y compilar el cliente. Los siguientes reutilizan los archivos que no hayan cambiado.

Para editar componentes de Vue, React o Svelte con actualización en caliente, reinicia el servidor con `uv run orionis serve --hot`. Guarda `APP_HOST`, `APP_PORT` y `VITE_PORT` en el `.env` del proyecto para reutilizar los mismos valores en cada inicio. Consulta el ejemplo con varios proyectos en [desarrollo local](/es/inertia/rendering).

El esqueleto resuelve `@orionis-framework/vite-plugin` desde `vendor/npm/orionis-framework-vite-plugin-0.4.0.tgz`. Conserva ese archivo con `package.json` y `package-lock.json`. Usa [la configuración del adaptador](/es/inertia/rendering) que incluye tu cliente.

| Qué quieres cambiar | Dónde editarlo |
| --- | --- |
| Documento HTML, idioma y metadatos fijos | [Vista raíz](/es/inertia/configuration#personaliza-el-documento-html) en `resources/views/app.html` |
| Navegación y estructura visual compartidas entre páginas | `resources/js/Layouts/AppLayout.vue`, `AppLayout.tsx` o `AppLayout.svelte`, según el adaptador |
| Contenido de una página | Su componente en `resources/js/Pages/` |
| Estilos globales | `resources/css/app.css` |
| Inicialización del cliente | `resources/js/app.ts` para Vue y Svelte o `resources/js/app.tsx` para React |
| Adaptador y opciones de compilación | [Plugin de Orionis en `vite.config.ts`](/es/inertia/rendering) |

Orionis renderiza la vista Jinja para el documento inicial. El cliente muestra el diseño común y el componente de la página en cada visita. Si la barra de navegación depende de las propiedades de la página, colócala en `AppLayout` para que se mantenga al día durante la navegación por JSON.

El resto de la guía añade un catálogo a una aplicación existente con Vue 3. Si usas el esqueleto, conserva el [adaptador](/es/inertia/rendering), la configuración de Vite y las páginas que ya tienes. Añade solo las rutas y los componentes que falten.

<a id="catalog-routes"></a>

## 1. Declara las rutas de página

En `bootstrap/app.py` añade `inertia` a la llamada existente antes de `app.create()`. Conserva las demás opciones de tu proyecto.

```python
app.withRouting(
    web="routes/web.py",
    inertia="routes/pages.py",
)
```

Crea `routes/pages.py` o incorpora estas declaraciones al archivo existente. Estos ejemplos de lectura admiten invitados. Añade [controles de acceso](/es/inertia/forms) antes de mostrar datos privados.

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

En las rutas de `inertia=`, el despachador inyecta `IInertia` para la petición activa. La anotación con la clase concreta `orionis.inertia.Inertia` y la fachada `from orionis.support.facades import Inertia` resuelven la misma visita. En un controlador que usa esa fachada puedes escribir `return await Inertia.render("Catalog", {"title": "Catalog"})`. Usa `await` con `render`. Los métodos `flash` y `redirect` son síncronos. No guardes la instancia para reutilizarla entre peticiones.

## 2. Prepara Vue y Vite

Estos pasos presuponen un proyecto sin frontend y el disco público predeterminado. Si usas un esqueleto con frontend, conserva sus dependencias, scripts y layout y pasa al componente `Catalog.vue`. En la instalación manual, ejecuta `npm init -y` si falta `package.json` en la raíz de la aplicación. Instala allí las dependencias públicas.

```shell
npm install --save-exact @inertiajs/vue3@3.12.0 vue@3.5.46
npm install -D --save-exact @inertiajs/vite@3.12.0 @vitejs/plugin-vue@6.1.0 vite@8.4.1
```

Integra estos campos en `package.json` y conserva `package-lock.json`. Este ejemplo para el navegador usa `npm run build`. El esqueleto añade sus propias comprobaciones de tipos, integración de recarga en caliente y scripts de SSR.

```json
{
  "type": "module",
  "scripts": {
    "build": "vite build && node publish-assets.mjs"
  }
}
```

Crea `vite.config.ts`. El plugin de Inertia resuelve los componentes de página. Vite escribe en un directorio privado de uso exclusivo que puede vaciar al volver a compilar. Mantén el paquete SSR fuera de ese directorio.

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

Crea `publish-assets.mjs` junto a `package.json`. Copia al disco público solo los archivos versionados del navegador. Orionis lee `storage/inertia/client/manifest.json` de forma privada y usa `/build/assets/` en las URL del navegador. Si personalizaste el disco, usa como destino el directorio de compilación que indica `uv run orionis vite:paths --json` seguido de `assets`.

```js
import { cp, mkdir } from 'node:fs/promises'

const output = 'storage/app/public/build/assets'
await mkdir(output, { recursive: true })
await cp('storage/inertia/client/assets', output, { recursive: true })
```

En una instalación manual, crea `resources/js/Layouts/AppLayout.vue` con la estructura común. En el esqueleto conserva el layout existente.

```vue
<template>
  <main>
    <slot />
  </main>
</template>
```

Registra el layout y el directorio de páginas en `resources/js/app.ts`. La navegación por Inertia conserva el layout mientras actualiza el contenido de la página.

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

Crea `resources/js/Pages/Catalog.vue`. El nombre `Catalog` que eligió Python tiene que coincidir en mayúsculas y minúsculas con el archivo.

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

Añade `resources/js/Pages/Error.vue` para errores de las rutas resueltas. El estado HTTP se conserva. Los errores anteriores al enrutamiento pueden seguir siendo respuestas HTTP ordinarias.

```vue
<script setup lang="ts">
defineProps<{ status: number, message: string }>()
</script>

<template>
  <h1>{{ status }}</h1>
  <p>{{ message }}</p>
</template>
```

## 3. Inicia el catálogo

Para la compilación manual define `APP_ENV=development`, `APP_DEBUG=True` e `INERTIA_AUTO_BUILD=False` en `.env`. Detén cualquier servidor de Vite activo y deja `INERTIA_DEV_ORIGIN` sin definir. Ejecuta estos comandos en la raíz de la aplicación y vuelve a compilar tras editar el frontend.

```shell
npm run build
uv run orionis serve
```

Si tu esqueleto incluye el plugin de Orionis y su archivo de bloqueo, puedes permitir que el [servidor de desarrollo prepare el cliente](/es/inertia/configuration#cuándo-compila-orionis-automáticamente) con `INERTIA_AUTO_BUILD=True`.

Abre [el catálogo](http://127.0.0.1:8000/catalog) y observa la pestaña Red. La primera respuesta incluye una raíz `<div id="app">` y un bloque `script` de tipo `application/json` con `data-page="app"`. Pulsa **Archive**. Debe cambiar el título sin descargar otro documento HTML. La visita lleva `X-Inertia: true` y la respuesta JSON contiene `component: "Catalog"`, `props.title: "Archive"` y `url: "/archive"`.

Continúa con [propiedades bajo demanda](/es/inertia/properties), [validación de formularios](/es/inertia/forms) o [producción sin Vite de desarrollo](/es/inertia/rendering).
