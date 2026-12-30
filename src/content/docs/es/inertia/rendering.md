---
title: "Vite, adaptadores y renderizado en servidor"
description: "Instala desde npm la versión 1.0.0 del plugin de Vite para Orionis, configura Vue, React o Svelte con TypeScript y despliega el cliente y el servidor SSR."
editUrl: true
lastUpdated: false
---

**Orionis 1.21.0.** Las páginas nativas están disponibles desde la versión 1.18.0. La vista raíz opcional de Jinja, la integración con el servidor de desarrollo y los comandos SSR de esta guía requieren la versión 1.19.0.

## Elige el perfil del cliente

Parte de la [configuración de desarrollo](/es/inertia) y elige un adaptador. Los ejemplos usan Node 24, Vite 8.4.1, `@orionis-framework/vite-plugin@1.0.0` e Inertia 3.12.0. Mantén una sola versión de `@inertiajs/core` en el archivo de bloqueo.

| Cliente | Dependencias de ejecución | Complemento de Vite | Entrada y componentes |
| --- | --- | --- | --- |
| Vue 3 | `vue`, `@inertiajs/vue3` | `@vitejs/plugin-vue`, `vue()` | `app.ts`, `Pages/*.vue` |
| React 19 | `react`, `react-dom`, `@inertiajs/react` | `@vitejs/plugin-react`, `react()` | `app.tsx`, `Pages/*.tsx` |
| Svelte 5 | `svelte`, `@inertiajs/svelte` | `@sveltejs/vite-plugin-svelte`, `svelte()` | `app.ts`, `Pages/*.svelte` |

Al cambiar de adaptador, importa `createInertiaApp` del paquete elegido y conserva `pages: './Pages'`. Usa las extensiones de archivo correspondientes en las páginas y el layout. Elige una de estas configuraciones para `vite.config.ts` y conserva el mismo archivo en desarrollo y producción.

## Configura el plugin de Vite para Orionis

Desde el directorio que contiene `package.json`, instala las dependencias comunes de compilación desde npm. Después ejecuta los comandos de tu adaptador.

```shell
npm install --save-dev --save-exact vite@8.4.1 @orionis-framework/vite-plugin@1.0.0 @inertiajs/vite@3.12.0
npm install --save-dev typescript @types/node@24
```

La entrada `/inertia` registra `@inertiajs/vite`, configura las compilaciones de cliente y SSR y comunica el origen local de Vite. Llama a `orionis()` una sola vez. La entrada principal sirve para [recursos de Jinja](/es/views/vite). El preset `/inertia-vue` admite la configuración anterior de Vue con renderizado en el navegador.

La versión 1.0.0 incluye las declaraciones de TypeScript. Si defines las opciones en un objeto aparte, usa `satisfies InertiaOptions` para comprobar sus tipos, como en el [ejemplo de React](#react). Indica solo los valores que quieras cambiar.

| Opción | Tipo | Uso |
| --- | --- | --- |
| `entry` | `string` | Entrada de cliente y SSR relativa a la raíz de Vite. Por defecto se usa `resources/js/app.ts`. |
| `appRoot` | `string` | Raíz de Orionis relativa a Vite. El valor predeterminado es `.`. Usa `'..'` si el cliente está en `frontend/`. |
| `python` | `string` | Intérprete de Python para ejecutar `reactor vite:paths --json`. |
| `languagePath` | `string` o `false` | Directorio de catálogos relativo a la raíz de Orionis. Por defecto se usa `resources/lang`. Con `false` se desactiva la recarga al modificar los catálogos. |

### Vue

Usa la entrada predeterminada `resources/js/app.ts` para Vue 3.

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

Define `INERTIA_ENTRY=resources/js/app.tsx` en el archivo `.env` de la aplicación y usa la misma ruta en el plugin y el script `build:ssr`. Si configuras Orionis directamente en `config/inertia.py`, asigna esa ruta a `entry`. En desarrollo, la extensión `.tsx` activa en Orionis el preámbulo de React Refresh.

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

Usa la exportación nombrada `svelte` y la entrada predeterminada `resources/js/app.ts`.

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

Para tipar las claves de traducción de los layouts, consulta los [ejemplos de Vue, React y Svelte](/es/inertia/properties#page-translations).

## Personaliza el desarrollo local

### Ejecuta ambos servidores en una terminal

Con `APP_ENV=development` y `APP_DEBUG=True`, deja `INERTIA_DEV_ORIGIN` sin definir. Guarda la dirección y los puertos opcionales en el `.env` de cada proyecto. Para el ejemplo de Vue, usa estos valores y ejecuta el comando desde la raíz de la aplicación.

```dotenv
APP_HOST=127.0.0.1
APP_PORT=8001
VITE_PORT=5174
```

```shell
uv run orionis serve --hot
```

Abre `http://127.0.0.1:8001/` en el esqueleto. El navegador carga los módulos desde Vite en el puerto 5174. Consulta las URL activas en **Service running at** y **Vite HMR** dentro del panel **Orionis HTTP Server**. Edita un componente de Vue, React o Svelte. Vite actualiza el navegador y el proceso HTTP conserva su PID. Si cambias la plantilla raíz `resources/views/app.html`, recarga la página completa para solicitar el nuevo HTML con `view.auto_reload` habilitado. Las visitas de Inertia que devuelven JSON omiten la plantilla. Ctrl+C detiene ambos servidores.

Como invitado, sigue el enlace a `/login`. El primer documento es HTML. Al navegar con un enlace de Inertia el cliente solicita JSON. La ruta `/reports` aparece al completar el [ejercicio de formularios](/es/inertia/forms).

Puedes ejecutar los tres adaptadores en proyectos independientes. Por ejemplo, asigna estos valores a cada proyecto y usa `uv run orionis serve --hot` en cada terminal. Las distintas direcciones de bucle local mantienen aisladas las cookies.

| Proyecto | `APP_HOST` | `APP_PORT` | `VITE_PORT` | URL del navegador |
| --- | --- | --- | --- | --- |
| Vue | `127.0.0.1` | `8001` | `5174` | `http://127.0.0.1:8001/` |
| Svelte | `127.0.0.2` | `8002` | `5175` | `http://127.0.0.2:8002/` |
| React | `127.0.0.3` | `8003` | `5176` | `http://127.0.0.3:8003/` |

`--host`, `--port` y `--vite-port` tienen prioridad sobre los valores guardados. Si el puerto fijo está ocupado, el inicio falla. Para buscar un puerto libre de Vite desde el 5173, omite `VITE_PORT` y `--vite-port`. Orionis comunica a Vite el origen local de la aplicación. Consulta los orígenes y puertos permitidos en las [opciones de serve](/es/console/built-in-application#command-serve).

### Ejecuta Vite en una segunda terminal

Si prefieres gestionar Vite, usa `uv run orionis serve` sin `--hot`. Al iniciar Vite por separado, configura `server.port` en `vite.config.ts` o define las siguientes variables de proceso según sea necesario. Mantén el servidor en la interfaz local.

| Variable | Valor predeterminado | Cuándo se usa |
| --- | --- | --- |
| `VITE_PORT` | `5173` | Puerto al iniciar el servidor local de Vite. |
| `BACKEND_ORIGIN` | `http://127.0.0.1:8000` | Origen permitido por CORS para la aplicación abierta en el navegador. |
| `SSR_PORT` | `13714` | Puerto del renderizador privado que se incorpora al ejecutar `npm run build:ssr`. |

Por ejemplo, si Orionis escucha en el puerto 8080, inicia Vite en otra terminal de PowerShell desde el directorio del cliente.

```powershell
$env:BACKEND_ORIGIN = 'http://127.0.0.1:8080'
$env:VITE_PORT = '5174'
npm run dev
```

La [detección automática](/es/inertia/configuration) requiere `APP_ENV=development`, `APP_DEBUG=True` e `INERTIA_DEV_ORIGIN` sin definir. Abre la aplicación en `http://127.0.0.1:8080` y recarga la página al cambiar entre los recursos compilados y Vite. Si usas `serve --no-reload`, reinicia Orionis tras el cambio.

## Compila desde la raíz del proyecto

Guarda `package.json` y `package-lock.json` en el mismo commit. Incluye `tsconfig.json`, `vite.config.ts`, la configuración del adaptador, `resources/js`, `resources/css` y los recursos importados en la compilación. Ejecuta estos comandos con Node 24 y las dependencias de desarrollo en el directorio de `package.json`. Vite transpila TypeScript. Los esqueletos usan el script `check` para verificar los tipos por separado.

```shell
npm ci
npm run check --if-present
npm run build
```

Elige el contexto de compilación según la configuración del disco.

- En una etapa de frontend sin `reactor` en la raíz de la aplicación, el plugin usa `storage/app/public` y el subdirectorio `build`. Esta etapa puede ejecutarse sin Python.
- Si existe `reactor`, el plugin invoca Python con `reactor vite:paths --json`. Incluye la aplicación, un intérprete con Orionis instalado y la configuración de disco del entorno de compilación. Comprueba `uv run orionis vite:paths --json` en la raíz de la aplicación. Usa este modo para conservar un disco público y directorio de compilación personalizados. Si la aplicación Python no está disponible en CI, copia explícitamente los recursos generados al disco de destino en el despliegue.

Distribuye `resources/views/app.html` y las plantillas de las que herede junto con la aplicación Python. Vite no incluye estas vistas en la compilación del navegador.

## Publica sin depender de un proceso Node

Con `dev_origin=None` y `ssr_url=None`, despliega el manifiesto y los recursos de la misma compilación. Al arrancar HTTP, Orionis valida la entrada y los archivos y precarga solo las dependencias estáticas.

| Artefacto | Ubicación predeterminada | Quién lo lee |
| --- | --- | --- |
| Manifiesto del cliente | `storage/inertia/client/manifest.json` | Solo Orionis. Mantenlo fuera de cualquier disco público. |
| Archivos versionados | `storage/app/public/build/assets/` | Asigna `/build/assets/` a este directorio en el servidor de archivos estáticos. |
| Renderizador opcional | `storage/inertia/ssr/server.mjs` bajo `client_path` | Solo el proceso privado de Node cuando se activa SSR. |

Publica los archivos versionados antes de cambiar los procesos. Impide el acceso a archivos ocultos, mapas de código fuente, manifiesto y renderizador. Prueba `GET` y `HEAD` con un recurso generado. Mantén las respuestas de página privadas y sin caché. Las aplicaciones sin rutas de página no necesitan esta compilación.

## Añade SSR cuando necesites HTML inicial con contenido

El servidor privado de SSR recibe los datos autorizados de la página y devuelve HTML para hidratarlo en el navegador. Orionis inserta el resultado en la misma [vista raíz](/es/inertia/configuration#personaliza-el-documento-html) que usa para el renderizado en el navegador. Conserva `{{ inertia_head }}` y `{{ inertia_app }}` en su lugar.

El plugin usa la entrada del cliente para las dos compilaciones. Si incorporaste Inertia manualmente, revisa el script `build:ssr` en el `package.json` del cliente.

| Adaptador | Comando del script `build:ssr` |
| --- | --- |
| Vue o Svelte | `vite build --ssr resources/js/app.ts` |
| React | `vite build --ssr resources/js/app.tsx` |

Compila ambos artefactos desde el mismo código. Si eliges otro puerto privado, define `SSR_PORT` antes de compilar el renderizador y ajusta después `INERTIA_SSR_URL` y `HTTP_CLIENT_ALLOWED_ORIGINS` al mismo puerto.

```shell
npm run build
npm run build:ssr
```

Inicia el renderizador en primer plano desde la raíz de la aplicación. El comando busca `storage/inertia/ssr/server.mjs` dentro de `client_path`. Asegúrate de que el equipo disponga de Node y de las dependencias de ejecución.

```shell
uv run orionis inertia:start-ssr
```

El comando establece `NODE_ENV=production` en el proceso hijo antes de que Node importe las dependencias externas. En Node 24, `--optimize-for-size` pide a V8 que reduzca el uso de memoria sin imponer un límite estricto. Mide la memoria residente (RSS), la CPU y la latencia con páginas representativas. El comando sustituye la precarga de producción de los esqueletos anteriores.

En otra terminal de la misma aplicación puedes consultar el estado del supervisor o solicitar su cierre.

```shell
uv run orionis inertia:status
uv run orionis inertia:stop-ssr
```

`inertia:status` devuelve `0` mientras el supervisor local mantiene su bloqueo y `1` cuando está detenido. Comprueba `GET /health` por separado desde la red privada para verificar que el renderizador responde. El comando de parada controla el supervisor local de esta aplicación. Protege los archivos de control. En producción, usa un gestor de procesos para ejecutar el comando en primer plano. Configúralo para detener todo el árbol de procesos al apagar o reiniciar el servicio. Así evitas que Node siga activo si el supervisor termina de forma forzada.

Mantén el paquete SSR fuera del directorio público. Orionis envía `POST /render` a un origen privado. Nunca expongas ese servicio, su comprobación de salud ni `/shutdown` mediante el proxy público. El arranque del proceso conserva la política de renderizado de la aplicación.

Activa SSR en la aplicación autorizando el origen en el [cliente HTTP](/es/http-client) y definiendo `ssr_url` en Inertia. En el esqueleto integra estas variables en el archivo `.env` local, conserva los demás orígenes autorizados y reinicia Orionis. Mantén el renderizador activo durante las pruebas.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['http://127.0.0.1:13714']"
INERTIA_SSR_URL="http://127.0.0.1:13714"
INERTIA_SSR_REQUIRED=False
```

Si configuras estas secciones al construir la aplicación, conserva las demás opciones en las llamadas correspondientes.

```python
renderer = "http://127.0.0.1:13714"
app.withConfigHttpClient(allowed_origins=(renderer,))
app.withConfigInertia(ssr_url=renderer, ssr_required=False)
```

Usa un origen canónico de loopback o una IP privada con TLS y sin ruta, credenciales, consulta ni fragmento. El plugin de Orionis prepara SSR únicamente al compilar el servidor. Durante la recarga en caliente mantén `INERTIA_SSR_URL` sin definir.

La detección mediante `vite.hot` solo configura los recursos del navegador. Para enviar los datos de una página a un renderizador debes definir `INERTIA_SSR_URL` y autorizar ese origen en `HTTP_CLIENT_ALLOWED_ORIGINS`, o configurar ambos valores en el constructor. La ruta habitual es `POST /render`. Solo una integración personalizada de desarrollo que defina explícitamente el mismo origen en `INERTIA_DEV_ORIGIN` e `INERTIA_SSR_URL` debe ofrecer `POST /__inertia_ssr`.

## Comprueba la degradación

Inspecciona la respuesta HTML de una visita directa con JavaScript desactivado. Debe incluir una raíz con `data-server-rendered="true"`. Vuelve a activar JavaScript y comprueba que la hidratación no duplique el componente. Una navegación JSON posterior no debe invocar Node.

El adaptador limita cada petición de render a 1 MiB de entrada y 2 MiB de respuesta, ocho llamadas simultáneas por instancia y un presupuesto de 800 ms, incluidos hasta 100 ms para conectar. Se respetan límites más estrictos del cliente HTTP. No se reenvían las cookies de usuario ni se siguen redirecciones. Si falla el renderer, Orionis puede montar en el navegador con los mismos datos. Con `ssr_required=True` devuelve `503`. Prueba ambos comportamientos antes de desplegar.

Consulta el [protocolo oficial de Inertia](https://laravel.com/inertia/docs/the-protocol), la [guía de SSR](https://laravel.com/inertia/docs/server-side-rendering) y la [integración de Vite](https://vite.dev/guide/backend-integration) para el contrato de los componentes externos.
