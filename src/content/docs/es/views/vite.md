---
title: "Recursos de Vite en Jinja"
description: "Instala @orionis-framework/vite-plugin desde npm, configura JavaScript, TypeScript o React con TSX en Jinja y despliega los recursos de Vite con Orionis."
editUrl: true
lastUpdated: false
---

Orionis incluye el helper `vite` de Jinja y el servicio de Python que resuelve los recursos del navegador. En la plantilla escribes los nombres de los archivos de origen. En desarrollo puedes cargarlos directamente desde Vite. Tras la compilación, la misma plantilla usa los archivos versionados del manifiesto.

[Instala desde npm el plugin de Vite para Orionis](#instalar-desde-npm) para usar JavaScript, [TypeScript](#typescript) o [React con TSX](#react-tsx). Elige la importación según cómo renderice Orionis la página.

| Aplicación | Importación en JavaScript o TypeScript | Compilación predeterminada del cliente | Prefijo de URL predeterminado |
| --- | --- | --- | --- |
| Vistas Jinja renderizadas en el servidor | `@orionis-framework/vite-plugin` | `storage/app/public/build/` | `/static/build/` |
| [Páginas nativas de Inertia](/es/inertia/rendering) | `@orionis-framework/vite-plugin/inertia` | `storage/app/public/build/` | `/build/` |

Si usas Inertia nativo, conserva el plugin y la vista raíz del esqueleto. Orionis ya inserta las etiquetas del cliente en ese documento. Añadir `vite()` en la misma cabecera podría cargar una segunda entrada de la aplicación.

Jinja busca `.vite/manifest.json` dentro de su directorio de compilación. Inertia lee `storage/inertia/client/manifest.json` fuera del disco público. Ambos usan por defecto archivos versionados en `storage/app/public/build/assets/`. Separa los manifiestos y evita vaciar un directorio compartido mientras la otra integración lo utiliza.

## Conecta una vista existente

Utiliza una aplicación Orionis que ya tenga una [vista Jinja](/es/views/rendering-templates). Ejecuta los comandos desde el directorio que contiene `reactor`. El framework registra el helper automáticamente. Puedes seguir usando [`asset()`](/es/views/globals) para los archivos que publicas directamente en un disco.

<a id="standalone-build"></a>
<a id="compila-con-vite-del-registro-público"></a>

### Instalar desde npm

Usa Node.js 20.19 o superior de la serie 20.x, o la versión 22.12 en adelante. Los ejemplos usan Node.js 24. Si aún no tienes `package.json`, créalo con `npm init -y`. Para instalar o actualizar el plugin, ejecuta estos comandos en la raíz de la aplicación.

```sh
npm install --save-dev vite@latest @orionis-framework/vite-plugin@latest
npm ls @orionis-framework/vite-plugin
```

Comprueba que npm muestre `@orionis-framework/vite-plugin`. Integra estos campos en `package.json` y guarda en el repositorio tanto ese archivo como `package-lock.json`.

```json
{
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build"
  }
}
```

<a id="integración-opcional-con-recarga-en-caliente"></a>

### JavaScript

Añade una regla de estilo en `resources/css/app.css` y un script en `resources/js/app.js`. Guarda esta configuración en `vite.config.mjs`. El plugin obtiene de Orionis la URL pública, el directorio de salida y la ruta del manifiesto. Si prefieres una configuración tipada, usa el [ejemplo de TypeScript](#typescript).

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

### Carga ambas entradas

Coloca esta llamada en el `<head>` de la [plantilla base](/es/views/template-language). Usa rutas relativas a la raíz del proyecto y barras inclinadas `/`. Jinja espera el resultado del helper y renderiza las etiquetas HTML.

```jinja
{{ vite(['resources/css/app.css', 'resources/js/app.js']) }}
```

### Inicia Orionis y Vite juntos

Desde la raíz de la aplicación ejecuta `uv run orionis serve --hot` con `APP_ENV=development` y `APP_DEBUG=True`. Deja `ORIONIS_VITE_DEV_ORIGIN` sin definir para la detección automática. Orionis inicia Vite en el proyecto Jinja que contiene `reactor`. Define `APP_HOST`, `APP_PORT` y `VITE_PORT` en `.env` para reutilizar los valores locales. Si omites el puerto de Vite, Orionis busca uno libre a partir del 5173. Para cambiar `VITE_PORT` en una sola ejecución, usa este comando.

```sh
uv run orionis serve --hot --vite-port=5175
```

El puerto de la aplicación permanece igual. Añade `--port=8080` para servir las páginas en `http://127.0.0.1:8080/`. Consulta las condiciones de uso en la [referencia de serve](/es/console/built-in-application#command-serve). Pulsa Ctrl+C para detener ambos servidores. Para gestionarlos por separado, ejecuta `npm run dev` y `uv run orionis serve` en dos terminales.

Abre la **URL de la vista en Orionis**. Comprueba en el panel de red del navegador que se cargan `/@vite/client` y los dos archivos de origen. Con `--hot`, el panel **Orionis HTTP Server** también muestra la URL de **Vite HMR**. Edita una hoja de estilos y luego una plantilla de `view.paths`. El proceso HTTP conserva su PID. Vite actualiza los estilos y, con `refresh: true`, recarga la página si la plantilla coincide con los patrones configurados. En los demás casos, actualiza la página manualmente. Habilita `view.auto_reload` para que Jinja lea la plantilla actualizada en la siguiente solicitud.

Para usar los recursos compilados, detén ambos servidores, ejecuta `npm run build` e inicia `uv run orionis serve`. Recarga la página. Con el disco público predeterminado, las URL de los recursos ahora comienzan por `/static/build/`. Jinja requiere un servidor Vite activo o una compilación terminada. La compilación automática al arrancar en desarrollo solo se aplica al [esqueleto nativo de Inertia](/es/inertia/configuration).

## TypeScript

Empieza por la [instalación desde npm y los scripts](#instalar-desde-npm). El plugin incluye sus propias declaraciones de tipos. Instala el compilador de TypeScript y las declaraciones de Node. Comprueba que tu aplicación use solo API disponibles en la versión de Node con la que la ejecutas.

```sh
npm install --save-dev typescript@latest @types/node@latest
```

Sustituye `vite.config.mjs` por un único `vite.config.ts`. El operador `satisfies` comprueba las opciones con `OrionisOptions` y conserva los tipos literales de las rutas.

```ts
import { defineConfig } from 'vite'
import orionis, { type OrionisOptions } from '@orionis-framework/vite-plugin'

const options = {
  input: ['resources/css/app.css', 'resources/js/app.ts'],
  assets: ['resources/images/**/*.svg', 'resources/fonts/**/*.woff2'],
  refresh: true,
} as const satisfies OrionisOptions

export default defineConfig({ plugins: [orionis(options)] })
```

Conserva la hoja de estilos y crea `resources/js/app.ts`. Por ejemplo, añade un atributo al documento cuando se cargue el módulo.

```ts
const root: HTMLElement = document.documentElement
root.dataset.ready = 'true'
```

Usa las mismas rutas en la plantilla de Jinja, incluida la extensión `.ts`.

```jinja
{{ vite(['resources/css/app.css', 'resources/js/app.ts']) }}
```

Crea o actualiza `tsconfig.json`. `Bundler` resuelve las exportaciones del paquete, `paths` reproduce el alias `@/` de Vite y `jsx` permite usar el [ejemplo de React](#react-tsx).

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "strict": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "paths": { "@/*": ["./resources/js/*"] }
  },
  "include": ["vite.config.ts", "resources/js/**/*"]
}
```

Vite transpila TypeScript. Comprueba los tipos por separado antes de compilar los recursos.

```sh
npx --package=typescript@latest tsc --noEmit
npm run build
```

Para Inertia nativo, configura [`InertiaOptions`](/es/inertia/rendering) y usa las [claves de traducción tipadas](/es/inertia/properties#page-translations) del adaptador.

## Selecciona entradas y archivos

| Expresión en la plantilla | Resultado |
| --- | --- |
| `{{ vite() }}` | Selecciona la única entrada disponible. Si hay varias, indica cuáles debe cargar. |
| `{{ vite('resources/js/app.js') }}` | Carga una entrada y sus dependencias estáticas. |
| `{{ vite('resources/css/app.css', 'resources/js/app.js') }}` | Carga dos entradas. Una sola lista plana, como en el ejemplo anterior, tiene el mismo efecto. |
| `{{ vite([]) }}` | Devuelve HTML vacío sin leer el marcador ni el manifiesto. |
| `{{ vite.asset('resources/images/logo.svg') }}` | Resuelve la URL del recurso para el navegador. |

Agrupa las entradas relacionadas en una sola llamada. El helper elimina los archivos duplicados dentro de cada llamada, coloca los estilos antes de los scripts y genera etiquetas de precarga para las importaciones estáticas en producción. Usa nombres definidos por la aplicación y mantén activo el escape automático de HTML. Evita usar valores proporcionados por la petición para seleccionar las entradas.

### Incluye imágenes y fuentes

Para usar una imagen a la que solo hace referencia una plantilla, coloca el archivo en `resources/images/logo.svg`. Los patrones de `assets` del ejemplo anterior indican a Vite que debe incluirla aunque ningún módulo JavaScript la importe.

```jinja
<img src="{{ vite.asset('resources/images/logo.svg') }}" alt="Orionis">
```

En desarrollo, `vite.asset()` genera una URL a partir de la base configurada en Vite. Tras compilar, busca una clave del manifiesto o una salida única que coincida con la ruta de origen. Limita los patrones de recursos a archivos que puedas exponer al navegador.

<a id="activa-react-refresh"></a>
<a id="react-tsx"></a>

### React con TSX y React Refresh

Para montar un componente de React en Jinja, parte de la configuración de TypeScript anterior e instala React, sus tipos y el plugin de Vite.

```sh
npm install react@latest react-dom@latest
npm install --save-dev @vitejs/plugin-react@latest @types/react@latest @types/react-dom@latest
```

Usa la entrada TSX en `vite.config.ts` y registra ambos plugins.

```ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import orionis from '@orionis-framework/vite-plugin'

export default defineConfig({
  plugins: [orionis({ input: 'resources/js/app.tsx', refresh: true }), react()],
})
```

Crea `resources/js/app.tsx` con una propiedad tipada.

```tsx
import { createRoot } from 'react-dom/client'

function Greeting({ name }: { name: string }) {
  return <h1>Hello, {name}!</h1>
}

const container = document.getElementById('app')
if (container) createRoot(container).render(<Greeting name="Orionis" />)
```

En la plantilla de Jinja, añade el contenedor e inserta el código de inicialización de React Refresh antes del módulo. Tras cambiar de entrada, vuelve a ejecutar `npx --package=typescript@latest tsc --noEmit` y `npm run build`.

```jinja
<div id="app"></div>
{{ vite.react_refresh() }}
{{ vite('resources/js/app.tsx') }}
```

El código de inicialización importa React Refresh cuando se selecciona el servidor de desarrollo. Si se usa el manifiesto, devuelve HTML vacío.

## Configura el plugin

| Opción | Valor predeterminado | Comportamiento |
| --- | --- | --- |
| `input` | `resources/js/app.js` | Selecciona una entrada o un arreglo de entradas. También puedes pasar la ruta o el arreglo directamente a `orionis()`. |
| `assets` | Ninguno | Incluye archivos públicos adicionales por ruta o patrón. |
| `refresh` | `false` | Usa `true` para recargar la página tras cambiar plantillas, archivos de idioma o rutas de Python. Un arreglo sustituye los patrones predeterminados. |
| `python` | Automático | Selecciona el intérprete con el que se ejecuta Reactor en la raíz de la aplicación. |
| `ssr` | Ninguno | Define una entrada de servidor para una compilación personalizada con `vite build --ssr`. El plugin predeterminado la genera en `bootstrap/ssr/`. Mantén esa salida privada y proporciona tu propio proceso de ejecución. |

Por ejemplo, `refresh: ['resources/views/**', 'routes/**/*.py', '!routes/generated/**']` excluye las rutas generadas. El alias `@` apunta por defecto a `resources/js`. Los alias que ya definió la aplicación tienen prioridad.

## Resuelve las rutas con Orionis

La entrada predeterminada del plugin ejecuta `reactor vite:paths --json` tanto al iniciar el servidor de desarrollo como al compilar. Busca el intérprete de Python primero en `.venv` del proyecto, después en `VIRTUAL_ENV` y por último en el sistema. La máquina de compilación debe poder cargar el entorno de Python y el bootstrap de la aplicación. Para inspeccionar las rutas, usa el mismo intérprete.

```sh
uv run python reactor vite:paths --json
```

El plugin lee la salida JSON del comando. Evita escribir mensajes de diagnóstico del bootstrap en la salida estándar. Comprueba `root`, `publicPath`, `publicUrl`, `hotFile`, `buildDirectory` y `manifestFilename` antes de investigar las peticiones del navegador.

El [disco público](/es/storage) aporta la ruta local y la URL pública. Con la configuración estándar de archivos, `PUBLIC_PATH` usa `storage/app/public` y `PUBLIC_URL` usa `/static` de forma predeterminada. Si utilizas una CDN, configura la URL del disco con la base HTTP(S) de la CDN y publica allí los archivos al desplegar.

### Personaliza los valores predeterminados

Usa la sección `vite` de la [configuración tipada](/es/application/configuration). Estos ajustes se aplican al plugin predeterminado y a las vistas Jinja.

| Campo | Variable de entorno | Valor predeterminado y alcance |
| --- | --- | --- |
| `build_directory` | `ORIONIS_VITE_BUILD_DIRECTORY` | `build`, relativo al disco público. |
| `manifest_filename` | `ORIONIS_VITE_MANIFEST_FILENAME` | `.vite/manifest.json`, relativo al directorio de compilación. |
| `hot_file` | `ORIONIS_VITE_HOT_FILE` | `storage/framework/vite.hot`, relativo a la raíz de la aplicación. Una ruta absoluta debe quedar dentro de la aplicación. |
| `dev_origin` | `ORIONIS_VITE_DEV_ORIGIN` | Sin definir. Por defecto solo permite hosts locales de desarrollo. |

Usa rutas relativas con barras `/` y sin `..` para la compilación y el manifiesto. Mantén el marcador en una ubicación privada. Para cambiar el prefijo del navegador a `/static/frontend/` conservando el disco público predeterminado, define estos valores en el entorno de la aplicación.

```dotenv
ORIONIS_VITE_BUILD_DIRECTORY=frontend
ORIONIS_VITE_MANIFEST_FILENAME=.vite/assets.json
ORIONIS_VITE_HOT_FILE=storage/framework/frontend.hot
```

También puedes configurar la aplicación existente en `bootstrap/app.py` antes de llamar a `app.create()`. Los campos de `config/vite.py` tienen prioridad sobre los valores del constructor que coincidan con ellos.

```python
app.withConfigVite(
    build_directory="frontend",
    manifest_filename=".vite/assets.json",
    hot_file="storage/framework/frontend.hot",
)
```

Actualiza la caché de configuración de la aplicación si corresponde, comprueba las rutas de nuevo y reinicia Vite o vuelve a compilar. El ejemplo genera `storage/app/public/frontend/.vite/assets.json`.

Integra los ajustes en el arranque existente. Conserva una única creación de la aplicación.

```python
from orionis.foundation.contracts.application import IApplication


def configure(app: IApplication):
    app.withConfigVite(build_directory="frontend", manifest_filename=".vite/assets.json")
    return app.create()
```

## Servidor de desarrollo y orígenes de confianza

Al arrancar el servidor de Vite, el plugin escribe un marcador JSON privado. El campo `schema` vale `1`, `instance` identifica al servidor, `baseUrl` termina en `/` y `entries` contiene las rutas de origen. Orionis solo lee este marcador con `APP_ENV=development` y `APP_DEBUG=True`. El plugin actualiza la marca de tiempo cada cinco segundos. Jinja puede seleccionar un marcador válido hasta veinte segundos después de la última actualización. Comprueba el archivo sin abrir una conexión de red. Si el proceso termina de forma abrupta, el navegador podría solicitar recursos al servidor detenido durante ese intervalo.

Por defecto, Jinja acepta URL de desarrollo con un puerto explícito en `localhost`, `127.0.0.1` y `[::1]`. Si usas un proxy inverso de confianza, define `ORIONIS_VITE_DEV_ORIGIN` con su origen HTTP(S) exacto, sin ruta, barra final, credenciales, consulta ni fragmento. Así restringes el origen que puede anunciar el marcador. Por ejemplo, define `ORIONIS_VITE_DEV_ORIGIN=https://vite.example.test` e incorpora estos ajustes de servidor a la configuración de Vite.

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

Usa el origen del servidor de recursos en `server.origin` y el de la página en CORS. Configura también el proxy para el WebSocket de HMR. Permite la escritura del marcador solo a procesos de confianza. Mantén las credenciales fuera de las variables `VITE_*`, que pueden acabar en el código enviado al navegador.

En pruebas, producción y desarrollo sin depuración se usa el manifiesto. En depuración local, la detección automática de un servidor independiente recurre al manifiesto si falta el marcador, caduca o no es válido. Con `serve --hot`, Jinja exige un marcador vigente que coincida con el origen administrado. Lanza `ViteError` si falta, caducó o pertenece a otro servidor. Detén el proceso que interfiere, comprueba la URL administrada y reinicia ambos servidores. La [detección de Inertia](/es/inertia/configuration) comprueba loopback y consulta `/@vite/client`. Si ambos servidores se ejecutan por separado en el mismo proyecto, usa otro `hot_file` para Jinja.

## Accede al servicio en Python

Importa `IVite` desde `orionis.vite` y declara `vite: IVite` en un controlador o servicio. Durante una petición activa, `await app.make(IVite)`, el alias `orionis.vite` y el helper de Jinja comparten la misma instancia. La primera consulta de recursos carga una instantánea para esa petición. Las siguientes consultas comparten su versión y sus URL. Otra petición podrá detectar una nueva compilación. Usa la clase concreta `Vite(paths)` para construirla explícitamente en pruebas aisladas.

```python
from orionis.vite import IVite

async def stylesheet(vite: IVite) -> str:
    return await vite.asset("resources/css/app.css")
```

| Llamada en Python | Resultado |
| --- | --- |
| `await vite.tags('resources/js/app.js')` | Etiquetas HTML para las entradas seleccionadas. |
| `await vite.asset('resources/images/logo.svg')` | Una URL de tipo `str`. |
| `await vite.reactRefresh()` | Inicialización de React Refresh o HTML vacío. |
| `await vite.version()` | Hash SHA-256 del manifiesto o `None` si se usa el servidor de desarrollo. |

Usa la entrada de React configurada en el proyecto.

```python
from orionis.vite import IVite


async def frontend_assets(vite: IVite):
    return {
        "tags": await vite.tags("resources/js/app.js"),
        "refresh": await vite.reactRefresh(),
        "version": await vite.version(),
    }
```

## Despliega y verifica

1. Ejecuta `npm ci --include=dev` en la máquina de compilación. Si usas TypeScript, ejecuta `npx --package=typescript@latest tsc --noEmit`. Compila con `npm run build` y la URL pública de destino configurada.
2. Despliega el manifiesto y los archivos de la misma compilación. Orionis necesita leer el manifiesto. Limita el acceso público a los archivos destinados al navegador. Mantén el marcador, el manifiesto, las compilaciones privadas del servidor y los archivos de entorno fuera del alcance de las peticiones HTTP.
3. Abre la página con `APP_ENV=production` y `APP_DEBUG=False`. Comprueba que las URL de hojas de estilo y módulos devuelvan el contenido esperado y que el HTML no incluya `/@vite/client`. Durante un despliegue gradual, conserva los archivos versionados anteriores.

El lector de proyectos de Vite admite hasta 32 MiB por archivo para `package.json` y `package-lock.json`. El manifiesto generado admite hasta 8 MiB. Usa archivos regulares y elimina claves JSON duplicadas en cualquier nivel. Si la validación falla, identifica el archivo afectado y vuelve a generarlo con su herramienta.

| Síntoma | Qué revisar |
| --- | --- |
| Reactor no encuentra `vite:paths` | Verifica la raíz de la aplicación, el intérprete de Python y la versión de Orionis. Comprueba la salida JSON del comando. |
| `ViteError` por falta de manifiesto | Revisa el directorio de compilación y el nombre del manifiesto resueltos. Inicia Vite para desarrollo local o despliega una compilación terminada. |
| `ViteError` para una entrada o una imagen | Compara la ruta de origen y sus mayúsculas con `input`, `assets` y el manifiesto. Tras corregirla, vuelve a compilar. |
| Una URL generada devuelve 404 | Compara la URL del disco público con la ruta del servidor web o de la CDN. Verifica que se publicó el archivo versionado correspondiente. |

## Migra desde el proveedor independiente

1. Retira el registro manual de `ViteServiceProvider` en el bootstrap. Tras migrar las importaciones, quita la dependencia de Python `orionis-vite` y cualquier referencia a su wheel local.
2. Sustituye las importaciones de `orionis_vite` por los nombres correspondientes de `orionis.vite`, incluidos `IVite`, `Vite`, `ViteConfig`, `VitePaths` y `ViteError`. Actualiza las llamadas directas de Python de `react_refresh()` a `reactRefresh()`. Conserva `vite.react_refresh()` en Jinja. Si usabas `VitePaths.from_app(app)`, inyecta `VitePaths` o resuélvelo con `await app.make(VitePaths)`. Usa `asDict()` para obtener el diccionario de rutas.
3. [Instala el plugin más reciente desde npm](#instalar-desde-npm). Mantén la importación predeterminada de npm para Jinja. La variante opcional `/inertia-vue` admite el arranque anterior de Vue. Para migrar a Inertia nativo, sigue la [guía del cliente de Inertia](/es/inertia/rendering).
4. Detén el servidor de desarrollo anterior. Actualiza la caché de configuración, comprueba las rutas resueltas y vuelve a compilar. Prueba el funcionamiento en desarrollo y producción antes de desplegar.

```python
from orionis.vite import VitePaths


async def inspect_paths(app):
    paths = await app.make(VitePaths)
    return paths.asDict()
```
