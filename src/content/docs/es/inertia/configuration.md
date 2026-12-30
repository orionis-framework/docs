---
title: "Rutas y configuración de Inertia"
description: "Separa páginas de API y vistas web, controla la publicación de recursos y configura las opciones de Inertia por aplicación."
editUrl: true
lastUpdated: false
---

## El archivo de rutas determina el comportamiento

En la [primera página](/es/inertia) usaste un solo archivo. Puedes separar el catálogo y la administración sin mover las vistas clásicas ni cambiar tu API.

```python
app.withRouting(
    api="routes/api.py",
    web="routes/web.py",
    inertia=["routes/catalog.py", "routes/admin.py"],
    health="/up",
    docs="/docs",
)
```

Elige archivos de tu proyecto que existan y no dupliques rutas. Declara también los POST de formularios en los archivos de páginas. Las entradas `inertia` mantienen la sesión web, CSRF e identidad. No admiten `.public` para omitir estos controles. Un invitado puede ver una página sin middleware de autenticación obligatoria.

Una cabecera `X-Inertia` enviada a una ruta API no altera su respuesta. Las rutas de página conservan semántica web y quedan fuera de la documentación automática del API. Omite `inertia` para desactivar la capacidad. El simple hecho de configurar opciones no abre un cliente de renderizado.

## Opciones y prioridad

En el esqueleto usa las variables `INERTIA_*` que lee `config/inertia.py`. La clase de configuración del proyecto tiene prioridad sobre los argumentos del constructor, incluidos sus valores predeterminados. En una aplicación sin ese archivo puedes definir las opciones en una sola llamada antes de `app.create()`.

```python
app.withConfigInertia(
    entry="resources/js/app.ts",
    client_path=".",
    auto_build=True,
)
```

Conserva `client_path="."` cuando Python y Vite comparten la misma raíz. Si quieres separar el código del cliente, configura [el subdirectorio de Vite](#coloca-el-cliente-en-un-subdirectorio). Regenera la configuración en caché después de cambiar opciones.

| Campo y variable de entorno | Tipo | Núcleo | Esqueleto | Uso |
| --- | --- | --- | --- | --- |
| `entry` · `INERTIA_ENTRY` | `str` | `resources/js/app.ts` | React → `resources/js/app.tsx` | Debe coincidir con la clave del manifiesto. |
| `manifest` · `INERTIA_MANIFEST` | `str` | `storage/inertia/client/manifest.json` | Igual | Archivo privado relativo a la raíz de la aplicación. Conserva el valor predeterminado para compilar automáticamente. |
| `client_path` · `INERTIA_CLIENT_PATH` | `str` | `.` | Igual | Directorio dentro del proyecto. Para moverlo, usa `frontend` y configura `appRoot` como se indica abajo. |
| `auto_build` · `INERTIA_AUTO_BUILD` | `bool` | `True` | Igual | Usa `False` en la compilación manual del catálogo. Para activarlo se requiere un cliente compatible con archivo de bloqueo. |
| `dev_origin` · `INERTIA_DEV_ORIGIN` | `str / None` | `None` | Igual | Origen explícito de Vite como `http://127.0.0.1:5173` solo en depuración local. Usa loopback y puerto explícito, sin ruta, credenciales ni parámetros. |
| `version` · `INERTIA_VERSION` | `str / None` | `None` | Igual | Se deriva del manifiesto y la entrada. Un ID fijo como `catalog-21` debe tener de 1 a 256 caracteres ASCII imprimibles sin espacios. |
| `root_id` · `INERTIA_ROOT_ID` | `str` | `app` | Igual | Usa el mismo ID de montaje en `createInertiaApp`. |
| `root_view` · `INERTIA_ROOT_VIEW` | `str / None` | `None` | `app` | Por defecto se usa el documento integrado. El esqueleto usa la plantilla Jinja `resources/views/app.html`. |
| `shared` · `INERTIA_SHARED` | `str / None` | `None` | `app.http.shared.AccountProps` | Clase importable con `props(request)`. En el esqueleto, `user` es nulo para invitados. |
| `translations` · `INERTIA_TRANSLATIONS` | `bool` | `False` | `True` | Activa la propiedad pública `i18n`. Selecciona al menos un grupo. |
| `translation_groups` · `INERTIA_TRANSLATION_GROUPS` | `list / tuple` | `()` | `("ui",)` | Grupos JSON públicos explícitos del directorio de idiomas activo. |
| `encrypt_history` · `INERTIA_ENCRYPT_HISTORY` | `bool` | `False` | `True` | Solicita el cifrado del historial a un navegador compatible en un contexto seguro. Comprueba `encryptHistory`. |
| `preserve_big_integers` · `INERTIA_PRESERVE_BIG_INTEGERS` | `bool` | `False` | Igual | Activa los marcadores BigInt para enteros fuera del rango seguro de JavaScript. |
| `external_origins` · `INERTIA_EXTERNAL_ORIGINS` | `list / tuple` | `()` | Igual | Orígenes HTTPS exactos para `location`, sin rutas ni comodines. |
| `ssr_url` · `INERTIA_SSR_URL` | `str / None` | `None` | Igual | Origen privado del renderizador como `http://127.0.0.1:13714`. Autorízalo también en el cliente HTTP. |
| `ssr_required` · `INERTIA_SSR_REQUIRED` | `bool` | `False` | Igual | Requiere `ssr_url`. Devuelve 503 si falla el renderizado. |
| `live` · `INERTIA_LIVE` | `bool` | `False` | Igual | Activa las actualizaciones en vivo de los eventos declarados. |
| `devtools` · `INERTIA_DEVTOOLS` | `bool` | `False` | Igual | Activa los diagnósticos locales en modo de depuración. |
| `max_page_bytes` · `INERTIA_MAX_PAGE_BYTES` | `int` | `1048576` | Igual | Límite positivo en bytes de la página JSON codificada. El HTML añade marcado. |
| `transfer_ttl` · `INERTIA_TRANSFER_TTL` | `int` | `120` | Igual | Duración positiva en segundos de los datos de retorno de formularios. |

Para compartir solo el catálogo `ui` y permitir un destino externo, utiliza estos valores de ejemplo en `.env`. `Env.get` convierte las listas y los booleanos. Elimina los orígenes que no utilices. Consulta [propiedades compartidas y traducciones](/es/inertia/properties#page-translations).

```dotenv
INERTIA_TRANSLATIONS=True
INERTIA_TRANSLATION_GROUPS="list:['ui']"
INERTIA_EXTERNAL_ORIGINS="list:['https://accounts.example']"
```

Si usas Live con sesiones compartidas, el navegador puede pedir el favicon y abrir el flujo de eventos al mismo tiempo. En la prueba con Redis se usan `SESSION_TRACK_PREVIOUS_URL=False` y `SESSION_RENEWAL_INTERVAL=60` para evitar que ambas lecturas intenten renovar la sesión y una reciba un `409`. El intervalo se expresa en segundos y debe ser menor que la duración de la sesión. Desactiva el seguimiento solo si tu aplicación puede prescindir del historial de URL del servidor. Los cambios de sesión y las revocaciones conservan sus controles de concurrencia.

Integra el ejemplo en los pasos correspondientes del arranque existente. Conserva los demás ajustes y una sola llamada de creación de la aplicación.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.withConfigInertia(entry="resources/js/app.ts", client_path=".", auto_build=True)
    return app.create()
```

## Coloca el cliente en un subdirectorio

Parte de la [instalación desde npm de Vue y el plugin de Vite de Orionis](/es/inertia#vite-plugin-install). Define `INERTIA_CLIENT_PATH=frontend` en Orionis. Mueve `package.json`, `package-lock.json`, `vite.config.ts`, la configuración de TypeScript y el código del cliente a `frontend/`. Conserva `resources/views/app.html` con la aplicación Python. En `frontend/vite.config.ts` señala la raíz de Orionis con `appRoot`.

```ts
import { defineConfig } from 'vite'
import orionis from '@orionis-framework/vite-plugin/inertia'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [orionis({ appRoot: '..' }), vue()],
})
```

`appRoot` se interpreta desde la raíz de Vite y debe apuntar al mismo directorio o a un antecesor. La entrada sigue siendo relativa a `frontend/`, por lo que `frontend/resources/js/app.ts` conserva `INERTIA_ENTRY=resources/js/app.ts`. Para [React](/es/inertia/rendering#react), usa `orionis({ appRoot: '..', entry: 'resources/js/app.tsx' })` y define `INERTIA_ENTRY=resources/js/app.tsx`.

Ejecuta `npm ci` y `npm run build` en `frontend/` y después `uv run orionis serve` en la raíz de la aplicación. Por defecto, los recursos del navegador, el manifiesto privado y el marcador de desarrollo siguen en `storage/app/public/build/assets/`, `storage/inertia/client/manifest.json` y `storage/framework/vite.hot` bajo la raíz de la aplicación. Si compilas el renderizador SSR, se guarda en `frontend/storage/inertia/ssr/server.mjs`, dentro del proyecto de Node que aporta sus dependencias.

## Personaliza el documento HTML

En el esqueleto, `config/inertia.py` lee `INERTIA_ROOT_VIEW` y usa `"app"` por defecto. El [motor de vistas](/es/views/template-language) de Orionis resuelve ese nombre como `resources/views/app.html`. Para cambiar el documento del esqueleto, edita ese archivo. En un proyecto sin archivo de configuración, crea la vista y añade `root_view="app"` a tu llamada a `app.withConfigInertia(...)` antes de `app.create()`. Conserva `root_view=None` para seguir usando el documento integrado.

Para el [ejemplo del catálogo](/es/inertia), basta con esta vista raíz completa.

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="application-name" content="Catalog">
    {{ inertia_head }}
  </head>
  <body>
    {{ inertia_app }}
  </body>
</html>
```

Cada marcador debe aparecer exactamente una vez en el documento renderizado. Orionis inserta las etiquetas de los recursos y los elementos de cabecera renderizados en el servidor en `{{ inertia_head }}` dentro de `<head>`. En `{{ inertia_app }}` dentro de `<body>` coloca los datos de la página y el elemento de montaje. Usa los marcadores sin filtros. Evita añadir `|safe`, serializar los datos manualmente o escribir otro `<div id="app">` o `script[data-page]`. Los marcadores se mantienen aunque cambies `root_id`.

Orionis entrega las propiedades de la página al componente Inertia. La plantilla no las recibe como variables. Usa la vista raíz para los metadatos fijos del documento y el diseño compartido del cliente para los elementos que dependen de la página actual. Las visitas JSON omiten la vista. Con [SSR](/es/inertia/rendering), los mismos marcadores reciben la cabecera y el contenido renderizados.

También puedes heredar de una plantilla Jinja. Si `resources/views/layouts/base.html` define un bloque `head` dentro de `<head>` y otro `content` dentro de `<body>`, usa esta alternativa en `app.html`. Deja los marcadores únicamente en la plantilla hija.

```html
{% extends "layouts/base.html" %}
{% block head %}{{ inertia_head }}{% endblock %}
{% block content %}{{ inertia_app }}{% endblock %}
```

## Cómo elige el cliente el servidor de desarrollo

Ejecuta `uv run orionis serve` desde un proyecto de confianza. Vite carga y ejecuta la configuración del proyecto y sus complementos. Con rutas de página Inertia, `APP_ENV=development` y `APP_DEBUG=True`, Orionis consulta estas fuentes en orden.

1. **Origen explícito.** Si defines `INERTIA_DEV_ORIGIN`, inicia Vite en esa dirección local exacta. Por ejemplo, usa `INERTIA_DEV_ORIGIN="http://127.0.0.1:5173"` en una integración personalizada sin archivo de detección. Incluye el puerto y ajusta la política CORS de Vite al origen del navegador. El origen configurado tiene prioridad aunque su servidor esté inactivo.
2. **Servidor Vite detectado.** Deja `INERTIA_DEV_ORIGIN` sin definir. Inicia ambos servidores con `uv run orionis serve --hot` desde la raíz de la aplicación. Para fijar el puerto de Vite, define `VITE_PORT=5174` en `.env`. Cámbialo con `--vite-port=5175` para una ejecución. Para gestionar Vite por separado, usa `uv run orionis serve` y ejecuta `npm run dev` en el directorio del cliente tras instalar las dependencias. El [plugin de Orionis](/es/inertia/rendering) escribe `storage/framework/vite.hot` como un objeto JSON con `schema`, `instance`, `baseUrl` y `entries`. Inertia nativo espera `http://127.0.0.1:<puerto>/` y un único valor en `entries` que coincida con `INERTIA_ENTRY`. Comprueba que `/@vite/client` devuelva JavaScript. También admite el origen local en texto plano de versiones anteriores. Si gestionas Vite por separado y el marcador falta, es inválido o ha caducado, se usan los recursos compilados. Con `--hot`, Orionis espera un marcador válido y un cliente que responda antes de servir páginas. La [integración con Jinja](/es/views/vite) comparte el formato JSON y tiene su propia política de orígenes.
3. **Cliente compilado.** Orionis valida el manifiesto configurado, su entrada y los recursos del navegador. Puede preparar una compilación faltante o desactualizada antes de iniciar los procesos HTTP.

El origen explícito solo es válido en desarrollo con la depuración activada. Elimina esa variable en los demás entornos. El origen detectado de Vite solo selecciona los recursos del navegador. Para [renderizar en el servidor](/es/inertia/rendering) debes configurar por separado el origen del renderizador y autorizarlo en el cliente HTTP.

### Cuándo compila Orionis automáticamente

Sin un origen de Vite activo, el servidor de desarrollo prepara el cliente únicamente si se cumplen todas estas condiciones.

- Hay rutas de página Inertia registradas, `APP_ENV=development`, `APP_DEBUG=True` y `auto_build=True`.
- La ruta del manifiesto es `storage/inertia/client/manifest.json`.
- En el `package.json` del cliente, `scripts.build` vale exactamente `vite build`. Allí se declaran `vite`, `@inertiajs/vite` y `@orionis-framework/vite-plugin` como dependencias directas en `dependencies` o `devDependencies`.
- La sección `packages` de `package-lock.json` incluye una entrada `node_modules/<nombre>` con `integrity` para cada uno de esos tres paquetes. Las entradas enlazadas quedan excluidas.

Si falla el arranque, revisa el tamaño y la estructura de cada archivo JSON. El lector de proyectos de Vite admite hasta 32 MiB por archivo para `package.json` y `package-lock.json`. El límite del manifiesto generado es de 8 MiB. Usa archivos regulares con claves únicas, también en objetos anidados.

Orionis puede reutilizar una compilación válida sin ejecutar Node. Vuelve a compilar si falta el manifiesto, si es inválido, si falta un archivo requerido o si cambian los archivos supervisados desde la última compilación registrada. Cuando necesita instalar dependencias, ejecuta `npm ci` con las dependencias de desarrollo incluidas y los scripts de instalación desactivados. Después ejecuta el binario local de Vite. Solo actualiza las dependencias que instaló. Si gestionas `node_modules` por tu cuenta, mantenlo sincronizado con el archivo de bloqueo.

La recarga automática observa el código del cliente y archivos de configuración como `vite.config.*` y `svelte.config.*`. Cuando Vite está activo se ocupa de la recarga en caliente (HMR). Con `uv run orionis serve --no-reload` se mantienen las comprobaciones iniciales. Reinicia Orionis tras cambiar el código o el modo de desarrollo.

Durante la preparación automática, solo npm recibe las variables de acceso al registro. La compilación hereda las variables públicas `VITE_*` del proceso. Si cambias una de ellas, reinicia `serve` con el nuevo valor para actualizar la compilación. El renderizador SSR administrado por Orionis omite ambos grupos de variables. Los plugins siguen teniendo acceso a los archivos locales, incluido `.env`. Mantén los secretos fuera de `VITE_*`.

### Gestiona la compilación por tu cuenta

Si usas un script de compilación personalizado, otro gestor de paquetes, una ruta de manifiesto distinta o una integración sin el plugin nativo, compila el cliente antes de iniciar Orionis. Define `INERTIA_AUTO_BUILD=False` para elegir esta modalidad explícitamente. Orionis puede seguir leyendo un manifiesto compatible y sirviendo sus recursos en desarrollo local. Si la compilación falta o es inválida, corrígela con tu propio proceso de compilación.

## Entrega de archivos locales

Sin un origen Vite activo, el kernel de desarrollo responde a `GET` y `HEAD` en `/build/assets/` para los archivos JavaScript, CSS, imágenes y fuentes compatibles declarados en el manifiesto. Las rutas de la aplicación tienen prioridad y el disco público conserva `/static/`. Puedes prescindir del controlador de recursos y de los eventos de arranque personalizados.

El manifiesto, los archivos ocultos, los mapas de código y la salida SSR quedan fuera de este servicio. En [producción](/es/inertia/rendering) publica solo los recursos públicos con tu servidor web.

## Redirecciones

Después de mutar usa `inertia.redirect("/catalog")` para volver con GET. `inertia.back(fallback="/catalog")` prefiere una referencia local válida. `inertia.fragment("/catalog#results")` selecciona una sección y `preserve_fragment=True` conserva el fragmento original durante un render.

Para abrir otro documento usa `inertia.location("https://accounts.example/login")` y declara `external_origins=("https://accounts.example",)`. Mantén los destinos bajo tu control. Nunca introduzcas un valor enviado por el visitante directamente en una redirección.

```python
from orionis.inertia import Inertia


def after_update(inertia: Inertia, invalid: bool, show_results: bool):
    if invalid:
        return inertia.back(fallback="/catalog")
    if show_results:
        return inertia.fragment("/catalog#results")
    return inertia.redirect("/catalog")
```

Configura primero ese origen externo exacto.

```python
from orionis.inertia import Inertia


def open_login(inertia: Inertia):
    return inertia.location("https://accounts.example/login")
```
