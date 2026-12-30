---
title: "Pruebas y despliegue de Inertia"
description: "Comprueba la negociación HTML y JSON, diagnostica problemas de navegación y ensaya una actualización reversible."
editUrl: true
lastUpdated: false
---

## Verifica las dos representaciones

Con el [catálogo de ejemplo](/es/inertia) en ejecución abre `/catalog`. Desde la consola del navegador solicita una página HTML, lee su versión y úsala en una segunda visita.

```js
const html = await fetch('/catalog', { headers: { Accept: 'text/html' } })
console.assert(html.status === 200 && !html.headers.has('X-Inertia'))
const doc = new DOMParser().parseFromString(await html.text(), 'text/html')
console.assert(doc.querySelectorAll('[id="app"]').length === 1)
console.assert(doc.querySelectorAll('script[data-page="app"]').length === 1)
const el = doc.querySelector('script[data-page="app"]')
const initial = JSON.parse(el.textContent)
const visit = await fetch('/archive', {
  headers: {
    'X-Inertia': 'true',
    'X-Inertia-Version': initial.version,
    'X-Requested-With': 'XMLHttpRequest',
    'Accept': 'text/html, application/xhtml+xml',
  },
})
console.assert(visit.status === 200)
console.assert(visit.headers.get('X-Inertia') === 'true')
console.assert(visit.headers.get('content-type')?.includes('application/json'))
const page = await visit.json()
console.assert(page.component === 'Catalog')
console.assert(page.url === '/archive')
console.assert(page.props.title === 'Archive')
```

El primer HTML y el JSON deben incluir `Vary: X-Inertia` o una política más restrictiva y `Cache-Control: private, no-store`. Cambia deliberadamente la versión en una visita GET de prueba. Debes recibir `409` con `X-Inertia-Location` y la versión vigente, sin `X-Inertia`. En el cliente oficial la navegación puede actualizar el documento.

Si usaste la [vista raíz del catálogo](/es/inertia/configuration#personaliza-el-documento-html), comprueba que `doc.querySelector('meta[name="application-name"]').content` devuelva `"Catalog"`. Inspecciona por separado la respuesta de `/archive`. Debe incluir los datos de la nueva página en JSON. El documento inicial y sus metadatos permanecen en el navegador.

## Comprueba el servidor local de recursos

Ejecuta el catálogo en desarrollo con depuración activa, el cliente compilado y sin servidor Vite ni origen explícito. En la consola del navegador comprueba el primer módulo del HTML inicial.

```js
const asset = document.querySelector('script[type="module"][src^="/build/assets/"]').src
const head = await fetch(asset, { method: 'HEAD' })
const tag = head.headers.get('ETag')
console.assert(head.ok && tag)
const cached = await fetch(asset, {
  headers: { 'If-None-Match': tag },
  cache: 'no-store',
})
console.assert(cached.status === 304)
```

Comprueba también que el servidor público no entregue el manifiesto, los mapas de código, los archivos privados de SSR ni un archivo ajeno que coloques en un directorio de compilación de prueba. Verifica que `/static/` siga apuntando al disco público de la aplicación. Si Vite está activo, revisa que las URL de los módulos usen el puerto local detectado.

Para probar la [integración del plugin](/es/inertia/rendering), define `VITE_PORT=5175` en `.env` y reinicia la aplicación con `uv run orionis serve --hot`. Abre la URL de Orionis y verifica que el navegador cargue `http://127.0.0.1:5175/@vite/client`. En `storage/framework/vite.hot` comprueba que `schema` vale `1`, `baseUrl` es `http://127.0.0.1:5175/` y `entries` contiene la entrada configurada. El plugin actualiza la marca de tiempo cada cinco segundos.

Anota el PID y la URL de **Vite HMR** en el panel **Orionis HTTP Server**. Edita un componente y comprueba el cambio en el navegador. El PID del proceso HTTP debe mantenerse. Guarda un controlador dentro de una carpeta incluida en `app.compile(invalidation_paths=...)`. Comprueba que cambia el PID del proceso HTTP y se conservan la URL de Vite y el valor de `instance` del marcador. Repite con `--hot --no-reload` para verificar que el componente se actualiza y el proceso HTTP sigue activo al editar el controlador.

Si el esqueleto devuelve HTTP 200 pero `/login` queda en blanco, revisa la consola y el panel de red del navegador. Comprueba que `/@vite/client` y la entrada configurada se carguen como JavaScript desde el puerto esperado. Abre la URL exacta que muestra Orionis y reinicia `serve` si editaste los puertos. Mantén CORS restringido a los [orígenes admitidos de la aplicación](/es/console/built-in-application#command-serve).

Pulsa Ctrl+C. Verifica que ambos servidores se detengan y el plugin retire su marcador. Inicia `uv run orionis serve` y comprueba que la página vuelve a usar `/build/assets/`.

Integra el ejemplo en los pasos correspondientes del arranque existente. Conserva los demás ajustes y una sola llamada de creación de la aplicación.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.compile(invalidation_paths=["app/http/controllers"])
```

## Automatiza los casos críticos

En una prueba del servidor utiliza `assert_page` sobre la `Response` emitida por Orionis para `GET /archive`. El helper acepta HTML o JSON, exige la cabecera `Vary`, comprueba el estado, la estructura de la página y el componente, y devuelve los datos decodificados. Usa `root_id` si cambiaste la raíz y `status` para una página de error.

```python
from orionis.http import Response
from orionis.inertia.testing import assert_page


def check_archive(response: Response) -> None:
    page = assert_page(response, component="Catalog")
    assert page["props"]["title"] == "Archive"
    assert page["url"] == "/archive"
```

| Prueba | Condición de éxito |
| --- | --- |
| Sin rutas de página | Una API que recibe `X-Inertia` conserva estado, guard y formato. Puede arrancar sin Node ni manifiesto. |
| Documento y navegación | Hay una sola raíz y un solo bloque de datos. La visita por enlace actualiza la vista sin recargar el documento. |
| Datos privados | Autentica dos cuentas y solicita las mismas propiedades parciales. No se filtran datos entre usuarios, historial o precarga. |
| Coste de consulta | Un proveedor excluido por `only` no se invoca. Las diferidas de un grupo se resuelven juntas. |
| Validación | Al comprobar el campo la acción no se ejecuta. El envío final revalida y ejecuta el efecto una sola vez. |
| CSRF | Un envío de prueba con token inválido no modifica datos. El guard se ejecuta también en las recargas. |
| Dos pestañas | Envía dos formularios con la misma sesión y sigue sus redirecciones en orden inverso. Las bolsas y avisos corresponden a cada envío. |
| Versión obsoleta | Cambia la versión antes del GET de retorno. La recarga completa conserva el mensaje y limpia la URL. |
| Acceso revocado | Una petición tardía no reinstala una sesión cerrada. Nunca repitas una mutación a ciegas. |
| SSR | La salida válida hidrata una vez. Simula caída y timeout y revisa el comportamiento de `ssr_required`. |

## Datos en vivo y herramientas locales

Con `live=True`, declara los eventos que invalidan una propiedad. Este ejemplo ofrece un canal público para datos públicos. El cliente necesita un transporte de eventos compatible con [Live Props](https://laravel.com/inertia/docs/live-props). El descriptor por sí solo no abre conexiones.

```python
from orionis.inertia import live

rows = live(
    lambda: [{"id": 1, "title": "Atlas"}],
    listeners=[{
        "channel": {"type": "public", "name": "catalog"},
        "events": ["CatalogChanged"],
    }],
    throttle=500,
)
```

Pasa `{"rows": rows}` a `render` en una página que muestre esa colección. Comprueba la llegada del evento y la recarga parcial. Para datos privados, autoriza la suscripción, el acceso al recurso y cada actualización. No uses el identificador del socket como credencial. Cancela suscripciones al cambiar de cuenta.

Para enviar propiedades en un evento, construye el contenido con `event_payload`. Entrégalo al transporte sólo después de verificar los destinatarios. El helper prepara y comprueba la serialización del mensaje. Tu aplicación sigue a cargo de su publicación.

```python
from orionis.inertia.properties.listeners import event_payload

payload = event_payload(
    "CatalogChanged",
    props={"rows": [{"id": 1, "title": "Atlas"}]},
)
```

Para depurar en local habilita `devtools=True` sólo con depuración activa, conexión y host locales. El historial de diagnóstico es temporal y pertenece al proceso. Una segunda sesión no debe poder leer sus entradas en `/_inertia/devtools/entries`. No expongas esa ruta ni los encabezados de diagnóstico en producción.

Cada proceso conserva hasta 100 entradas. Los registros caducan a los 300 segundos. El resumen examina las primeras 128 propiedades resueltas y omite los nombres de más de 128 caracteres. Que una entrada o clave falte en DevTools no determina qué datos devolvió la página. Contrasta la respuesta en la pestaña Red de la misma sesión.

## Diagnóstico y actualización

| Síntoma | Revisión |
| --- | --- |
| El servidor falla al arrancar | Revisa la entrada del manifiesto, rutas duplicadas, CSRF activo y la compatibilidad del almacén de sesión. |
| `serve` omite la compilación | Revisa [las condiciones del arranque automático](/es/inertia/configuration#cuándo-compila-orionis-automáticamente), incluido el valor exacto de `scripts.build` y la integridad de las tres dependencias en el archivo de bloqueo. Para una integración manual, compila el cliente por separado. |
| No se renderiza el documento HTML personalizado | Revisa `root_view`, la plantilla desplegada y su plantilla base. Verifica que la cabecera y el cuerpo resultantes incluyan su marcador respectivo una sola vez. |
| HTML correcto pero la página está vacía | Inspecciona módulos, CORS, CSP y el origen de Vite. Comprueba el nombre del componente, su extensión y el ID de raíz. |
| Sólo falla la validación anticipada | Confirma que la acción declara un único esquema de entrada y `precognition=True`. No excluyas CSRF. |
| Respuestas `409` repetidas | Con `X-Inertia-Location` revisa la navegación y las versiones de los recursos. En otro caso investiga un [conflicto de sesión protegida](/es/sessions/stores-and-concurrency#guarded-sessions). Una sesión revocada puede devolver `401`. |
| No aparece un aviso | Comprueba caducidad del lote, origen, identidad y destino GET. Redacta el parámetro de correlación en las trazas. |
| SSR vuelve al cliente o devuelve `503` | Comprueba el origen autorizado, red privada, estado del proceso, tamaño y versiones del cliente y servidor. |

## Actualiza una integración existente

Vuelve a compilar antes de cambiar de versión. Configura `INERTIA_MANIFEST=storage/inertia/client/manifest.json` fuera del disco público. En la configuración predeterminada coloca los archivos versionados del navegador en `storage/app/public/build/assets/` y conserva la URL `/build/assets/`. Prueba `GET` y `HEAD` con un archivo versionado. Confirma que el cliente no pueda descargar el manifiesto ni el renderizador, tampoco desde rutas estáticas antiguas. Conserva el manifiesto independiente de Jinja si la aplicación también renderiza otras vistas.

Si mantienes una integración manual compatible, define `INERTIA_AUTO_BUILD=False` y compila antes de iniciar Orionis. Para migrar, [instala `@orionis-framework/vite-plugin` desde npm y configura tu adaptador](/es/inertia/rendering). Sustituye el registro directo de `@inertiajs/vite` por `orionis()` de `@orionis-framework/vite-plugin/inertia`. Mantén instalada la dependencia `@inertiajs/vite` y conserva el registro del plugin de Vue, React o Svelte. Traslada los ajustes personalizados a `defineConfig`, comprueba los tipos y prueba la compilación del cliente, la recarga en caliente y SSR si lo usas. Incluye `package.json` y `package-lock.json` en el mismo commit.

Las aplicaciones existentes conservan el documento HTML integrado con `root_view=None`. Para adoptar la vista raíz opcional, añade primero `resources/views/app.html`. Después establece `root_view="app"` en la configuración de la aplicación o usa `INERTIA_ROOT_VIEW="app"` si tu configuración lee esa variable. Comprueba ambas representaciones antes de activar SSR. Para volver al documento integrado asigna `None` al campo de Python. El esqueleto nuevo usa `"app"` cuando falta la variable de entorno.

Conserva el registro `inertia=` y los componentes de página actuales. Revisa primero las rutas personalizadas de `/build/assets/` porque tienen prioridad. Una vez comprobada la entrega local de recursos, retira solo el controlador redundante del esqueleto, su ruta y las llamadas de compilación del frontend en el arranque de la consola. Conserva los demás eventos del ciclo de vida. Quita el valor fijo de `INERTIA_DEV_ORIGIN` si tu integración de Vite genera el archivo de detección o prefieres el cliente compilado. Sustituye la precarga y el script anterior de SSR después de probar `inertia:start-ssr` y la hidratación.

Antes de migrar desde un adaptador externo, inventaría proveedores, redirecciones y assets que usan otras vistas. Mueve las rutas de lectura y escritura juntas. Retira proveedores duplicados sólo cuando ningún otro flujo los necesite. Valida la sesión compartida y deja expirar los datos de retorno anteriores.

Publica los assets con hash antes de cambiar el backend. Conserva los anteriores durante la transición. Despliega juntos código, cachés regeneradas, manifiesto y bundle SSR del mismo build. Drena procesos antiguos que puedan escribir la sesión sin comparar su revisión. En varios workers usa almacenamiento compartido con operaciones atómicas verificadas. El driver de memoria es para un solo proceso. Ensaya la reversión completa antes de aceptar tráfico.
