---
title: "Primera página con Inertia.js"
description: "Activa Inertia y prueba una primera visita HTML y la navegación por JSON con Vue."
editUrl: true
lastUpdated: false
---

Una ruta de Orionis escoge el componente y sus datos. Al abrir el enlace directamente recibes HTML. Después, `Link` solicita JSON y el adaptador actualiza la página. La sesión y los permisos siguen en el servidor.

<a id="manual-client"></a>

## Añade Inertia a una aplicación

Empieza con un [proyecto Blank](/es/getting-started/installation) con Python 3.14, uv y Node 24 con npm. En esta guía crearás un catálogo en Vue 3 con TypeScript y el plugin de Vite de Orionis. Si tu aplicación aún no tiene frontend, empieza por [las rutas de página](#catalog-routes).

### Usa un esqueleto de Inertia

Para empezar con una aplicación completa, elige Vue en el [instalador](/es/getting-started/installation#inertia-starter). Ejecuta estos comandos desde el directorio padre. Sustituye `vue` por `react` o `svelte` para usar otro adaptador.

```shell
orionis new shop --stack inertia --frontend vue --migrate --no-interaction
cd shop
```

Si tu proyecto ya incluye un cliente de Vue, React o Svelte, conserva el adaptador y las páginas. Para actualizar el plugin, ejecuta este comando en el directorio que contiene `package.json`.

```shell
npm install --save-dev vite@latest @orionis-framework/vite-plugin@latest @inertiajs/vite@latest
```

Revisa la [configuración de Vite del adaptador](/es/inertia/rendering) e incluye `package.json` y `package-lock.json` en el mismo commit. En un proyecto de confianza, deja `INERTIA_DEV_ORIGIN` sin definir e inicia Orionis desde la raíz de la aplicación.

```shell
uv run orionis serve
```

Abre [la portada](http://127.0.0.1:8000/) en la dirección que muestra Orionis. Como invitado, sigue el enlace a `/login` o `/sign-up`. Tras iniciar sesión puedes entrar en `/home` o `/profile`. El [ejercicio de formularios](/es/inertia/forms) añade `/reports` por separado. El primer arranque en desarrollo puede instalar las dependencias y compilar el cliente. Los siguientes reutilizan los archivos que no hayan cambiado.

Para editar componentes de Vue, React o Svelte con actualización en caliente, reinicia el servidor con `uv run orionis serve --hot`. Guarda `APP_HOST`, `APP_PORT` y `VITE_PORT` en el `.env` del proyecto para reutilizar los mismos valores en cada inicio. Consulta el ejemplo con varios proyectos en [desarrollo local](/es/inertia/rendering).

| Qué quieres cambiar | Dónde editarlo |
| --- | --- |
| Documento HTML, idioma y metadatos fijos | [Vista raíz](/es/inertia/configuration#personaliza-el-documento-html) en `resources/views/app.html` |
| Navegación y estructura visual compartidas entre páginas | `resources/js/Layouts/AppLayout.vue`, `AppLayout.tsx` o `AppLayout.svelte`, según el adaptador |
| Contenido de una página | Su componente en `resources/js/Pages/` |
| Estilos globales | `resources/css/app.css` |
| Inicialización del cliente | `resources/js/app.ts` para Vue y Svelte o `resources/js/app.tsx` para React |
| Adaptador y opciones de compilación | [Plugin de Orionis en `vite.config.ts`](/es/inertia/rendering) |

Orionis renderiza la vista Jinja para el documento inicial. El cliente muestra el diseño común y el componente de la página en cada visita. Si la barra de navegación depende de las propiedades de la página, colócala en `AppLayout` para que se mantenga al día durante la navegación por JSON.

Para seguir el ejemplo del catálogo en un esqueleto de Vue 3, añade solo las rutas y los componentes que falten.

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

Integra el ejemplo en los pasos correspondientes del arranque existente. Conserva los demás ajustes y una sola llamada de creación de la aplicación.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.withRouting(web="routes/web.py", inertia="routes/pages.py")
    return app.create()
```

<a id="vite-plugin-install"></a>

## 2. Prepara Vue y Vite

Si tu esqueleto de Vue ya usa el plugin de Orionis, pasa a [`Catalog.vue`](#catalog-component). En caso contrario, ejecuta `npm init -y` en la raíz de la aplicación si falta `package.json`. Instala desde npm el adaptador de Vue y las herramientas de compilación.

```shell
npm install @inertiajs/vue3@latest vue@latest
npm install --save-dev vite@latest @orionis-framework/vite-plugin@latest @inertiajs/vite@latest @vitejs/plugin-vue@latest
```

Incorpora estos campos en `package.json` y conserva `package-lock.json`. Si antes copiabas los recursos al disco público al terminar la compilación, elimina ese paso. El plugin de Orionis los escribe directamente.

```json
{
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build"
  }
}
```

Crea `vite.config.ts`. El punto de entrada `/inertia` registra `@inertiajs/vite` automáticamente. Conserva esa dependencia directa y usa solo `orionis()` y `vue()` en `plugins` para evitar aplicar dos veces la transformación de Inertia.

```ts
import { defineConfig } from 'vite'
import orionis, { type InertiaOptions } from '@orionis-framework/vite-plugin/inertia'
import vue from '@vitejs/plugin-vue'

const options: InertiaOptions = { entry: 'resources/js/app.ts' }

export default defineConfig({
  plugins: [orionis(options), vue()],
})
```

El plugin incluye declaraciones de TypeScript para proyectos con archivos `.ts` y `.tsx`. El tipo `InertiaOptions` permite que el editor compruebe la configuración. Vite transpila TypeScript durante la compilación. Si tu proyecto de Vue usa `vue-tsc`, ejecuta `npx vue-tsc@latest --noEmit` por separado para comprobar los tipos.

El valor predeterminado de `entry` es `resources/js/app.ts`. Usa una ruta relativa al proyecto de Vite que coincida con `INERTIA_ENTRY` en Orionis.

Con el disco público predeterminado, `npm run build` escribe los archivos del navegador en `storage/app/public/build/assets/`. Orionis lee el manifiesto privado `storage/inertia/client/manifest.json` y sirve los archivos en `/build/assets/`. Si personalizaste las rutas, consúltalas con `uv run orionis vite:paths --json`.

Crea `resources/js/Layouts/AppLayout.vue` para el diseño compartido.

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

<a id="catalog-component"></a>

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

Con el script de compilación y el archivo de bloqueo anteriores, puedes definir `INERTIA_AUTO_BUILD=True` para que el [servidor de desarrollo prepare el cliente](/es/inertia/configuration#cuándo-compila-orionis-automáticamente) al arrancar.

Abre [el catálogo](http://127.0.0.1:8000/catalog) y observa la pestaña Red. La primera respuesta incluye una raíz `<div id="app">` y un bloque `script` de tipo `application/json` con `data-page="app"`. Pulsa **Archive**. Debe cambiar el título sin descargar otro documento HTML. La visita lleva `X-Inertia: true` y la respuesta JSON contiene `component: "Catalog"`, `props.title: "Archive"` y `url: "/archive"`.

Continúa con [propiedades bajo demanda](/es/inertia/properties), [validación de formularios](/es/inertia/forms) o [producción sin Vite de desarrollo](/es/inertia/rendering).
