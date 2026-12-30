---
title: "Rutas y operaciones"
description: "Publica operaciones con .document(), agrupa rutas, mantén identificadores estables y resuelve conflictos de métodos y plantillas en Swagger UI."
editUrl: true
lastUpdated: false
---

Una operación combina un método HTTP y una ruta. Si tu aplicación admite `GET /catalog/7` y `PATCH /catalog/7`, Orionis describe ambas operaciones en un solo contrato. En OpenAPI comparten la ruta `/catalog/{document_id}` y cada método tiene sus propios parámetros, respuestas e identificador.

## Publicar una ficha de documento

[Activa Swagger UI](/es/openapi) y añade este bloque a `routes/api.py`, en el nivel superior del módulo. Los ejemplos de esta página usan rutas de lectura con datos ficticios de acceso anónimo. Si tu aplicación exige credenciales, adapta [la declaración de seguridad](/es/openapi/security) a sus controles reales.

```python
from typing import TypedDict

from orionis.support.facades import Route


class CatalogCard(TypedDict):
    id: int
    title: str


async def catalog_card(document_id: int) -> CatalogCard:
    return {"id": document_id, "title": f"Report {document_id}"}


Route.get("/catalog/{document_id:int}", catalog_card).name("catalog.show").document(
    operation_id="readCatalogCard",
    summary="Read a document card",
    description="Return the public title and catalog number.",
    tags=("Catalog", "Documents"),
    visibility="public",
    security=(),
)
```

Abre `/docs`, despliega **Catalog → GET /catalog/{document_id}**, selecciona **Try it out**, escribe `7` y pulsa **Execute**. El resultado esperado es `200` con `{"id":7,"title":"Report 7"}`. Comprueba también el contrato que consume la interfaz.

| Dónde mirar en `/openapi.json` | Resultado |
| --- | --- |
| `paths` → `/catalog/{document_id}` → `get` | La ruta pierde el sufijo `:int` y el método se escribe en minúsculas. |
| `operationId` | `readCatalogCard` identifica esta operación para las herramientas cliente. |
| `parameters` | `document_id` es un parámetro de ruta obligatorio, entero y con mínimo `0`. |
| `responses` → `200` → `content` → `application/json` | El esquema describe la ficha a partir de `CatalogCard`. Sigue su `$ref` en `components.schemas`. |
| `tags` | La operación aparece en **Catalog** y **Documents**. Hay una sola operación en el contrato. |
| `security` | `[]` describe el acceso anónimo revisado para este ejemplo. |

El convertidor controla qué direcciones coinciden con la ruta. `/catalog/report` no llega a `catalog_card`. Si tienes un manejador de rutas no encontradas, la aplicación puede responder por esa otra vía. La declaración de OpenAPI conserva las reglas del enrutador.

## Elegir qué rutas se muestran

El argumento `api` o `web` de `withRouting()` establece el contexto de cada archivo. `api="routes/api.py"` no añade `/api` a las URL. Consulta [rutas, parámetros y grupos](/es/http/routing) para elegir el contexto y el prefijo.

Orionis compila las rutas al iniciar la aplicación. Al solicitar `/openapi.json` selecciona las operaciones visibles e inspecciona sus acciones sin ejecutar las peticiones. **Solo** la combinación `APP_ENV="development"` y `APP_DEBUG=True` selecciona el inventario interno. El resto de las configuraciones usa el contrato público.

| Declaración de una acción HTTP | Interno | Público |
| --- | --- | --- |
| API sin `.document()` o con `visibility=None` | Sí | No |
| WEB sin visibilidad explícita, incluso con `summary` | No | No |
| API o WEB con `visibility="internal"` | Sí | No |
| API o WEB con `visibility="public"` | Sí | Sí |
| API o WEB con `visibility="hidden"` | No | No |

La tabla indica qué operaciones se seleccionan para la generación. Todavía deben superar las comprobaciones del contrato. Un documento público con `"paths": {}` puede ser válido si todas las acciones son internas.

- Quedan fuera las vistas registradas con `Route.view()`, los controladores integrados de autenticación web, las respuestas predeterminadas del sistema, la ruta de salud, la propia documentación, el controlador MCP, WebSocket y los hubs.
- Una acción de aplicación que devuelve HTML o JSON en un archivo WEB sí puede incluirse con visibilidad explícita. Describe sus respuestas, sesiones, redirecciones y errores reales.
- Cambiar `visibility` deja intacto el acceso HTTP. `.public()` afecta a las capas automáticas de la ruta. No lo añadas para que aparezca en Swagger UI. Una operación protegida puede estar documentada públicamente y seguir exigiendo autenticación y permisos.

En bootstrap/app.py conserva los archivos de rutas y la URL de documentación en un solo registro. Mantén los demás archivos configurados.

```python
app.withRouting(web="routes/web.py", api="routes/api.py", docs="/docs")
app.create()
```

Una página en routes/web.py puede renderizar una plantilla existente sin añadir una operación al contrato de la API.

```python
Route.view("/catalog", "catalog.index")
```

En routes/api.py, usa una acción pública de estado solo si no expone información privada. Declara la visibilidad por separado.

```python
Route.get("/status", status).public().document(
    summary="Service availability", visibility="public",
)
```

## Completar una operación con `.document()`

Usa una sola llamada por ruta, con argumentos por nombre. Devuelve la misma ruta para continuar la cadena. Una segunda llamada produce `ValueError` durante el registro, incluso si intentas añadir un campo distinto. Integra los cambios en la llamada existente.

| Argumento | Uso |
| --- | --- |
| `summary` | Título corto y de una línea que identifica la acción en la lista. |
| `description` | Detalles para el consumidor, por ejemplo el criterio de búsqueda o los efectos de repetir la petición. Admite varias líneas. |
| `tags` | Secuencia de etiquetas en orden de aparición. Usa `("Catalog",)` para una sola. Las repetidas se conservan una vez. |
| `deprecated` | `True` marca una operación obsoleta. `False` expresa lo contrario. Si lo omites, no se emite la propiedad. |
| `operation_id` | Identificador único que se publica como `operationId`. |
| `visibility` | Selección de audiencia de la tabla anterior. |
| `parameters` y `body` | [Parámetros y cuerpos](/es/openapi/requests) mediante una secuencia de `ParameterSpec` y un `BodySpec`. |
| `responses` | [Estados, cabeceras y representaciones](/es/openapi/responses) con `ResponseSpec`. |
| `security` | [Alternativas de autenticación](/es/openapi/security) o `()` para una acción revisada de acceso anónimo. |

Escribe el texto para quien consume la API. Los comentarios del controlador no completan estos campos. Mantén credenciales, datos personales y detalles internos fuera de nombres, descripciones y ejemplos. Declara funciones, controladores y modelos en módulos importables para que Orionis pueda volver a resolverlos al restaurar la caché.

En routes/api.py, añade metadatos directamente a la acción del producto. Incluye solo las operaciones que implemente tu controlador.

```python
from orionis.support.facades import Route

Route.get("/products/{id:int}", [ProductController, "show"]).document(
    summary="Find a product", tags=["Products"], operation_id="showProduct",
)
Route.post("/products", [ProductController, "store"])
Route.put("/products/{id:int}", [ProductController, "replace"])
Route.patch("/products/{id:int}", [ProductController, "update"])
Route.delete("/products/{id:int}", [ProductController, "destroy"])
Route.query("/products", [ProductController, "search"])
```

## Agrupar rutas y retirar una operación gradualmente

Supón que `/items/{document_id}` cambia a `/documents/{document_id}` dentro de cada colección. Mantén ambas rutas durante la migración. Este ejemplo independiente va en `routes/api.py`.

```python
from orionis.http.base import BaseController
from orionis.support.facades import Route


class CollectionController(BaseController):
    async def show(self, collection_id: int, document_id: int) -> dict[str, int]:
        return {"collection": collection_id, "document": document_id}


Route.group(
    prefix="/collections/{collection_id:int}",
    routes=[
        Route.get(
            "/documents/{document_id:int}", [CollectionController, "show"]
        ).name("collection.documents.show").document(
            summary="Locate a document",
            tags=("Collections",),
            visibility="public",
            security=(),
        ),
        Route.get(
            "/items/{document_id:int}", [CollectionController, "show"]
        ).name("collection.items.show").document(
            summary="Locate an item",
            description="Use the documents path in the same collection.",
            tags=("Collections",),
            deprecated=True,
            visibility="public",
            security=(),
        ),
    ],
)
```

Prueba `GET /collections/3/documents/7` y `GET /collections/3/items/7`. Ambas devuelven `{"collection":3,"document":7}`. Revisa estos tres puntos en el contrato.

- Las dos operaciones requieren `collection_id`, heredado del prefijo, y `document_id`, propio de cada ruta. La acción debe aceptar ambos argumentos por nombre con tipos compatibles.
- Los identificadores derivados son `get_collection_documents_show` y `get_collection_items_show`. Compartir el método del controlador es válido.
- Solo la ruta antigua tiene `deprecated: true`. Sigue operativa hasta que retires su registro. Comunica el reemplazo y el plazo real en `description`.

`Route.group()` compone prefijos y middleware de sus miembros. Las etiquetas y los demás metadatos se declaran en cada operación. Un prefijo de grupo tampoco crea una etiqueta en Swagger UI.

## Mantener identificadores estables

`.name()` asigna un nombre de ruta a Orionis. `operationId` identifica la operación en OpenAPI. Las herramientas que generan clientes pueden usarlo como nombre de método, por lo que cambiarlo puede romper código aun si la URL sigue igual.

1. Si declaras `operation_id`, se conserva tal cual. Solo se permiten letras ASCII, dígitos, `_`, `.` y `-`. Debe ser único entre todas las operaciones del contrato.
2. En su ausencia se usa el método en minúsculas y el nombre de ruta normalizado. Por ejemplo, `GET` y `.name("catalog.show")` producen `get_catalog_show`. La normalización pasa a minúsculas, convierte grupos de caracteres distintos de `a–z` y `0–9` en `_` y elimina los guiones bajos de los extremos.
3. Si falta un nombre aprovechable, Orionis usa el método, la ruta normalizada y un sufijo de diez caracteres hexadecimales derivado del método y la ruta de OpenAPI. Para la raíz usa `root` como base. Cambiar el prefijo o renombrar un parámetro puede cambiar ese identificador.

Si mantienes clientes publicados, fija un `operation_id` por operación y compara los identificadores en cada versión. Al conservar la ruta antigua y la nueva, da a cada una un identificador diferente.

## Métodos y conflictos de rutas

Usa `Route.get`, `post`, `put`, `patch`, `delete` y `query` para registrar las acciones. `QUERY` es un método HTTP distinto de los parámetros que aparecen después de `?`. OpenAPI 3.2.1 lo representa como `query`. Con 3.1.0 aparece bajo la extensión `x-query`, que Swagger UI no puede ejecutar. Consulta [configuración](/es/openapi/configuration) y [parámetros y cuerpos](/es/openapi/requests).

Las respuestas implícitas a `HEAD`, las respuestas automáticas a `OPTIONS`, las verificaciones CORS y el manejador de rutas no encontradas no añaden operaciones al contrato. Comprueba su comportamiento directamente por HTTP.

| Caso | Consecuencia y solución |
| --- | --- |
| `GET /files/{id:int}` y `POST /files/{id:slug}` | Comparten `/files/{id}` con esquemas por método. Usa una acción compatible con el convertidor de cada verbo. |
| `GET /files/{id:int}` y `POST /files/{slug:slug}` | La forma de la URL coincide, pero los marcadores cambian de nombre. Usa el mismo nombre o separa las rutas con segmentos literales. |
| Dos `GET` que se reducen a `/files/{id}` | OpenAPI solo tiene una entrada `get` en esa ruta. Evita el solapamiento, por ejemplo con `/files/by-id/{id}` y `/files/by-slug/{slug}`. |
| Dos rutas GET llamadas `reports.show` y `reports-show` | Ambos nombres producen `get_reports_show`. Asigna identificadores explícitos distintos. |
| `GET` propio en la ruta configurada para Swagger UI o en `/openapi.json` | Se desactiva la pareja de rutas de documentación integrada. Cambia la URL de la interfaz o mueve la ruta de aplicación que entra en conflicto. |

El enrutador puede rechazar duplicados durante el arranque. Si el conflicto aparece al construir OpenAPI, `/openapi.json` devuelve un `503` genérico. Una operación interna también puede entrar en conflicto con una pública durante el desarrollo. Comprueba los dos inventarios después de actualizar los registros y la caché. Consulta [pruebas y diagnóstico](/es/openapi/testing).
