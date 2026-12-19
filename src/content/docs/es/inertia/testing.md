---
title: "Pruebas y despliegue de Inertia"
description: "Comprueba la negociación HTML y JSON, diagnostica problemas de navegación y ensaya una actualización reversible."
editUrl: true
lastUpdated: false
---

**En desarrollo.** Esta guía corresponde a la rama `feature/inertia` de Orionis. La versión 1.17.0 publicada carece de esta integración.

## Verifica las dos representaciones

Con el [catálogo de ejemplo](/es/inertia) en ejecución abre `/catalog`. Desde la consola del navegador solicita una página HTML, lee su versión y úsala en una segunda visita.

```js
const html = await fetch('/catalog', { headers: { Accept: 'text/html' } })
console.assert(html.status === 200 && !html.headers.has('X-Inertia'))
const doc = new DOMParser().parseFromString(await html.text(), 'text/html')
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
const page = await visit.json()
console.assert(page.component === 'Catalog')
console.assert(page.url === '/archive')
console.assert(page.props.title === 'Archive')
```

El primer HTML y el JSON deben incluir `Vary: X-Inertia` o una política más restrictiva y `Cache-Control: private, no-store`. Cambia deliberadamente la versión en una visita GET de prueba. Debes recibir `409` con `X-Inertia-Location` y la versión vigente, sin `X-Inertia`. En el cliente oficial la navegación puede actualizar el documento.

## Automatiza los casos críticos

En una prueba del servidor utiliza `assertPage` sobre la `Response` emitida por Orionis para `GET /archive`. El helper acepta HTML o JSON, exige la cabecera `Vary`, comprueba el estado, la estructura de la página y el componente, y devuelve los datos decodificados. Usa `root_id` si cambiaste la raíz y `status` para una página de error.

```python
from orionis.http import Response
from orionis.inertia.testing import assertPage


def check_archive(response: Response) -> None:
    page = assertPage(response, component="Catalog")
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
from orionis.inertia.listeners import event_payload

payload = event_payload(
    "CatalogChanged",
    props={"rows": [{"id": 1, "title": "Atlas"}]},
)
```

Para depurar en local habilita `devtools=True` sólo con depuración activa, conexión y host locales. El historial de diagnóstico es temporal y pertenece al proceso. Una segunda sesión no debe poder leer sus entradas en `/_inertia/devtools/entries`. No expongas esa ruta ni los encabezados de diagnóstico en producción.

## Diagnóstico y actualización

| Síntoma | Revisión |
| --- | --- |
| El servidor falla al arrancar | Revisa la entrada del manifiesto, rutas duplicadas, CSRF activo y la compatibilidad del almacén de sesión. |
| HTML correcto pero la página está vacía | Inspecciona módulos, CORS, CSP y el origen de Vite. Comprueba el nombre del componente, su extensión y el ID de raíz. |
| Sólo falla la validación anticipada | Confirma que la acción declara un único esquema de entrada y `precognition=True`. No excluyas CSRF. |
| Varios `409` seguidos | Compara versión, artefactos y workers. Si no hay cabecera de navegación, investiga conflicto de sesión. |
| No aparece un aviso | Comprueba caducidad del lote, origen, identidad y destino GET. Redacta el parámetro de correlación en las trazas. |
| SSR vuelve al cliente o devuelve `503` | Comprueba el origen autorizado, red privada, estado del proceso, tamaño y versiones del cliente y servidor. |

Antes de migrar desde un adaptador externo, inventaría proveedores, redirecciones y assets que usan otras vistas. Mueve las rutas de lectura y escritura juntas. Retira proveedores duplicados sólo cuando ningún otro flujo los necesite. Valida la sesión compartida y deja expirar los datos de retorno anteriores.

Publica los assets con hash antes de cambiar el backend. Conserva los anteriores durante la transición. Despliega juntos código, cachés regeneradas, manifiesto y bundle SSR del mismo build. Drena procesos antiguos que puedan escribir la sesión sin comparar su revisión. En varios workers usa almacenamiento compartido con operaciones atómicas verificadas. El driver de memoria es para un solo proceso. Ensaya la reversión completa antes de aceptar tráfico.
