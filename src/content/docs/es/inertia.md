---
title: "Primera página con Inertia.js"
description: "Activa Inertia y prueba una primera visita HTML y la navegación por JSON con Vue."
editUrl: true
lastUpdated: false
---

**En desarrollo.** Esta guía corresponde a la rama `feature/inertia` de Orionis. La versión 1.17.0 publicada carece de esta integración.

Una ruta de Orionis escoge el componente y sus datos. Al abrir el enlace directamente recibes HTML. Después, `Link` solicita JSON y el adaptador actualiza la página. La sesión y los permisos siguen en el servidor.

Usa una aplicación Orionis configurada con la rama indicada, Node 24 y Vue 3. El adaptador Python forma parte del framework. Elige un solo [adaptador frontend](/es/inertia/rendering) por aplicación.

## 1. Declara las rutas de página

En `bootstrap/app.py` añade `inertia` a la llamada existente antes de `app.create()`. Conserva las demás opciones de tu proyecto.

```python
app.withRouting(
    web="routes/web.py",
    inertia="routes/pages.py",
)
```

Crea `routes/pages.py`. Orionis inyecta `Inertia` en el ámbito de cada petición. Estos ejemplos de lectura admiten invitados. Añade [controles de acceso](/es/inertia/forms) antes de mostrar datos privados.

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

## 2. Prepara Vue y Vite

Desde la raíz de la aplicación integra estas dependencias en el proyecto npm. Conserva los archivos de configuración y bloqueo existentes. Las versiones corresponden al perfil de prueba de esta rama.

```shell
npm install --save-exact @inertiajs/vue3@3.12.0 vue@3.5.46
npm install -D --save-exact @inertiajs/vite@3.12.0 @vitejs/plugin-vue@6.1.0 vite@8.4.1
```

Usa `vite.config.mts` o incorpora estos ajustes en el archivo de configuración que Vite ya carga. El ejemplo fija el origen de desarrollo.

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

En `resources/js/app.ts` habilita la resolución de páginas del complemento de Inertia.

```ts
import 'vite/modulepreload-polyfill'
import { createInertiaApp } from '@inertiajs/vue3'

createInertiaApp({ id: 'app', pages: './Pages' })
```

Crea `resources/js/Pages/Catalog.vue`. El nombre `Catalog` que eligió Python tiene que coincidir en mayúsculas y minúsculas con el archivo.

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

Añade `resources/js/Pages/Error.vue` para errores de las rutas resueltas. El estado HTTP se conserva. Los errores anteriores al enrutamiento pueden seguir siendo respuestas HTTP ordinarias.

```vue
<script setup lang="ts">
defineProps<{ status: number, message: string }>()
</script>

<template>
  <main><h1>{{ status }}</h1><p>{{ message }}</p></main>
</template>
```

## 3. Arranca ambos procesos en desarrollo

Con entorno de desarrollo y depuración habilitada, declara el origen de Vite antes de `app.create()`. Si existe `config/inertia.py`, revisa [qué valores tienen prioridad](/es/inertia/configuration).

```python
app.withConfigInertia(dev_origin="http://127.0.0.1:5173")
```

Ejecuta `npx vite` en una terminal. En otra activa tu entorno de Python y ejecuta el servidor habitual.

```shell
python reactor serve --host 127.0.0.1 --port 8000
```

Abre [el catálogo](http://127.0.0.1:8000/catalog) y observa la pestaña Red. La primera respuesta incluye una raíz `<div id="app">` y un bloque `script` de tipo `application/json` con `data-page="app"`. Pulsa **Archive**. Debe cambiar el título sin descargar otro documento HTML. La visita lleva `X-Inertia: true` y la respuesta JSON contiene `component: "Catalog"`, `props.title: "Archive"` y `url: "/archive"`.

Continúa con [propiedades bajo demanda](/es/inertia/properties), [validación de formularios](/es/inertia/forms) o [producción sin Vite de desarrollo](/es/inertia/rendering).
