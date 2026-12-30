---
title: "Modelos e inferencia"
description: "Sigue un documento desde su validación HTTP hasta los esquemas OpenAPI de entrada y salida. Comprueba campos requeridos, alias, referencias y varios lectores."
editUrl: true
lastUpdated: false
---

Al abrir una operación en Swagger UI verás qué datos debes enviar y qué respuesta puedes esperar. En Orionis, un parámetro `Schema` inyectado y el tipo de retorno de la acción permiten describir ambas partes sin escribir a mano sus propiedades en OpenAPI.

Los ejemplos se añaden al nivel superior de `routes/api.py` en una [aplicación con la documentación habilitada](/es/openapi). Son independientes, usan el perfil API predeterminado y suponen que ninguna agrupación añade un prefijo. Las vistas previas admiten invitados y no persisten datos. `visibility="public"` las incluye en el contrato público y `security=()` describe ese acceso anónimo. Conserva los [controles de acceso](/es/openapi/security) de tus rutas reales.

## De un borrador a su vista previa

Una carpeta está identificada en la URL. El cliente envía un borrador y recibe una vista previa sin la nota del revisor. Añade este bloque a `routes/api.py`.

```python
from orionis.schemas import Schema
from orionis.schemas.constraints import MinLength
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Description, Examples
from orionis.support.facades import Route


class DocumentOwner(Schema, rename="camel", forbid_unknown_fields=True):
    display_name: str


class DraftInput(Schema, rename="camel", forbid_unknown_fields=True):
    title: Field[str, MinLength(3), Description("Document title"), Examples(["Atlas"])]
    owner: DocumentOwner
    reviewer_note: str | None
    watermark: bool = True


class DraftPreview(Schema, rename="camel"):
    folder_id: int
    title: str
    author: str
    watermark: bool


async def preview_draft(folder_id: int, draft: DraftInput) -> DraftPreview:
    return DraftPreview(
        folder_id=folder_id,
        title=draft.title,
        author=draft.owner.display_name,
        watermark=draft.watermark,
    )


Route.post("/folders/{folder_id:int}/preview", preview_draft).document(
    summary="Preview a draft",
    visibility="public",
    security=(),
)
```

Reinicia los procesos de la aplicación después de cambiar las rutas. En `/docs` abre **POST /folders/{folder_id}/preview**, selecciona **Try it out**, escribe `7` en `folder_id` y envía este cuerpo con `Content-Type: application/json`.

```json
{
  "title": "Atlas",
  "owner": {"displayName": "Ana"},
  "reviewerNote": null
}
```

La respuesta esperada es `200` con este JSON.

```json
{"folderId": 7, "title": "Atlas", "author": "Ana", "watermark": true}
```

El convertidor `:int` entrega `folder_id` como entero. Para resolver `draft`, el contenedor lee `await request.data()` y valida el objeto con `DraftInput` antes de llamar a la acción. El constructor de `DraftPreview` recibe solo los datos que quieres exponer. Al devolver directamente un `Schema`, Orionis también valida la salida. Instanciar un modelo en Python por sí solo confía en los valores que le pasas.

La anotación de retorno guía la generación del contrato. Un `dict`, un `TypedDict` o una estructura `msgspec.Struct` devueltos directamente se describen como JSON `200`. La comprobación de salida de `Schema` se aplica a la instancia devuelta directamente. Para [personalizar el estado con `response.schema()`](/es/openapi/responses#schema-status), declara cada código de éxito en `responses`. Orionis deduce el modelo JSON a partir de la anotación de retorno. Si construyes una `JSONResponse` con otro estado o formato, [declara la respuesta](/es/openapi/responses) y comprueba los datos que serializa.

Para validar la entrada manualmente con el mismo esquema, reutiliza la acción de vista previa y devuelve su resultado con un estado explícito.

```python
from orionis.http import Request, response
from orionis.schemas.validator import Schema as Validator

async def manual_preview(folder_id: int, request: Request):
    draft = await Validator.validate(await request.data(), DraftInput)
    result = await preview_draft(folder_id, draft)
    return response.schema(result, status_code=200)
```

## Campos requeridos, valores nulos y alias

En OpenAPI hay tres decisiones independientes. `requestBody.required` indica si hace falta enviar el cuerpo. La lista `required` del objeto indica qué claves debe contener. El esquema de cada propiedad determina si acepta `null`.

| Campo en el JSON | ¿Puede faltar? | ¿Admite `null`? | Qué comprobar |
| --- | --- | --- | --- |
| `title` | No | No | `MinLength(3)` se publica como `minLength: 3`. |
| `owner` | No | No | Debe ser un objeto con la clave `displayName`. |
| `reviewerNote` | No | Sí | `str \| None` permite enviar `null` y exige la clave. |
| `watermark` | Sí | No | La omisión activa `True` en el servidor. Enviar `false` conserva `false`. |

Para permitir tanto la omisión como el valor nulo, cambia la declaración de la nota por `reviewer_note: str | None = None`. Verás que `reviewerNote` sale de la lista `required`. Una cadena vacía sigue siendo una cadena.

`rename="camel"` determina los nombres en la red. Usa `draft.owner.display_name` en Python y `owner.displayName` en el JSON. Cada clase controla sus propios alias y su política de claves desconocidas. En este ejemplo tanto `DraftInput` como `DocumentOwner` declaran `forbid_unknown_fields=True`, lo que se refleja en `additionalProperties: false`.

### Provocar errores de validación

Repite la petición original cambiando una sola cosa cada vez. El perfil API predeterminado devuelve `422` antes de ejecutar la acción en estos casos.

| Cambio | Clave en `errors` | Regla observada |
| --- | --- | --- |
| Quitar `reviewerNote` | `reviewerNote` | `missing` |
| Usar `{"display_name": "Ana"}` como `owner` | `owner.displayName` | `missing` |
| Enviar `"title": "x"` | `title` | `min_length` |
| Enviar `"watermark": null` | `watermark` | `type` |

El contrato usa `#/components/schemas/OrionisValidationError` para el error nativo de entrada. Un cuerpo mal codificado puede fallar durante la lectura, antes de validar el modelo. Si la aplicación sustituye la política de errores, prueba las variantes que realmente entrega y documéntalas. Consulta [validación en controladores](/es/validation/controllers-and-http).

## Cómo seguir una referencia

Abre `/openapi.json` y recorre el ejemplo sin asumir que los campos están directamente bajo `requestBody`.

1. Busca la clave `/folders/{folder_id}/preview` en `paths` y abre `post`. En `parameters` aparece `folder_id`, obligatorio, con tipo `integer` y mínimo `0`.
2. En `requestBody.content` elige la clave `application/json`. El `$ref` de `schema` apunta a `#/components/schemas/DraftInput`. El signo `#` indica una referencia dentro del mismo documento.
3. Abre `components.schemas.DraftInput`. En `properties.owner` encontrarás otra referencia a `DocumentOwner`. En `properties.reviewerNote.anyOf` verás las alternativas `string` y `null`.
4. En `responses` abre `200`, luego `content`, `application/json` y `schema`. Sigue la referencia a `DraftPreview` y comprueba que allí aparecen `author` y `folderId`. La nota pertenece solo a la entrada.

Swagger UI presenta estos componentes en **Schemas**. Si generas un cliente, sigue las referencias emitidas por el documento. El generador comparte definiciones alcanzables y puede desambiguar nombres. Para modelos recursivos, registra las referencias ya visitadas antes de recorrer los descendientes.

### Qué información se publica

La descripción y los ejemplos declarados en `Field` aparecen en el contrato. Los valores predeterminados y los docstrings de los modelos se omiten. Si un consumidor necesita conocer el valor aplicado al omitir `watermark`, indícalo expresamente en una descripción pública. Usa ejemplos ficticios, válidos para el tipo y sus restricciones. Revisa también los modelos anidados.

Las [reglas de aplicación](/es/validation/application-rules) pueden depender de una consulta, de permisos o de varios campos. El generador examina los tipos sin ejecutar la acción. Explica las condiciones que el cliente debe conocer y prueba un rechazo real, aunque el JSON cumpla el esquema estructural.

## Un mismo modelo con dos formas

Añade al mismo archivo este ejemplo independiente. Se reutiliza `PrintPreview` al recibir y devolver las opciones de impresión.

```python
from orionis.schemas import Schema
from orionis.support.facades import Route


class PrintOptions(Schema, rename="camel"):
    include_notes: bool = False


class PrintPreview(Schema):
    options: PrintOptions


async def preview_print(payload: PrintPreview) -> PrintPreview:
    return payload


Route.post("/documents/print-preview", preview_print).document(
    visibility="public",
    security=(),
)
```

Envía `{"options": {}}` por `POST /documents/print-preview`. La respuesta contiene `{"options": {"includeNotes": false}}`. Un cliente puede omitir `includeNotes`, pero el serializador lo incluye con su valor predeterminado.

En este ejemplo las referencias de entrada enlazan `PrintPreview` con `PrintOptions`. Las de salida enlazan `PrintPreviewOutput` con `PrintOptionsOutput`. Solo el último exige `includeNotes`. La diferencia en el objeto hijo hace que el padre necesite una referencia de salida distinta. Ambas definiciones se generan automáticamente.

Si añades `omit_defaults=True` a la declaración de `PrintOptions`, se puede omitir ese booleano cuando coincide con el valor predeterminado. Un campo que admite `msgspec.UnsetType` también puede desaparecer al recibir `msgspec.UNSET`. Una propiedad ausente y una propiedad serializada como `null` producen JSON diferente. Vuelve a comprobar las claves enviadas y recibidas cuando cambies el serializador.

## Dos lectores del mismo cuerpo

Si controlas la firma, suele ser más claro inyectar un único modelo y pasar sus partes a los servicios que las necesitan. Si una acción existente ya recibe dos modelos distintos, ambos leen **el mismo objeto**. Declara un modelo conjunto para el contrato.

```python
from orionis.http.openapi import BodySpec, MediaSpec
from orionis.schemas import Schema
from orionis.support.facades import Route


class DocumentKey(Schema):
    number: int


class RenderMode(Schema):
    layout: str


class RenderInput(Schema):
    number: int
    layout: str


async def preview_layout(key: DocumentKey, mode: RenderMode) -> dict[str, str]:
    return {"preview": f"{key.number}-{mode.layout}"}


Route.post("/documents/layout", preview_layout).document(
    body=BodySpec(content={"application/json": MediaSpec(RenderInput)}),
    visibility="public",
    security=(),
)
```

Envía `{"number": 8, "layout": "wide"}` por `POST /documents/layout`. Recibirás `{"preview": "8-wide"}`. Quita `layout` y el segundo lector rechazará la solicitud con `422`. Las claves están al mismo nivel porque ambas validaciones parten del mismo cuerpo.

Para comprobar la compatibilidad, Orionis exige un único tipo de estructura concreto en todas las representaciones del cuerpo. Debe cubrir los nombres codificados de cada lector, con los mismos tipos y con todas sus claves obligatorias. Los lectores de este ejemplo admiten claves adicionales. Si uno rechaza campos desconocidos, el modelo compartido también debe rechazarlos y coincidir en sus campos. Los modelos etiquetados o representados como arreglos quedan fuera de esta estrategia.

Si sustituyes `MediaSpec(RenderInput)` por `MediaSpec(DocumentKey)`, la descripción deja fuera `layout`. Esta incompatibilidad impide publicar el contrato público y `/openapi.json` puede devolver `503`. Restaura el modelo conjunto y comprueba el documento con la configuración de publicación que vas a usar. Consulta [pruebas y diagnóstico](/es/openapi/testing).

## Cuándo declarar la entrada a mano

Un parámetro con valor predeterminado, una dependencia del contenedor y una variable de URL tienen otras fuentes de datos. Solo un parámetro de modelo que el contenedor deba resolver como `Schema` activa la inferencia del cuerpo. Una llamada manual a `request.json()` o `request.form()` necesita su propia declaración. Continúa con [parámetros y cuerpos](/es/openapi/requests).

Si lees el cuerpo manualmente, describe el tipo de contenido JSON o multipart correspondiente en cada ruta.

```python
async def json_title(request):
    payload = await request.json()
    return payload["title"]

async def form_title(request):
    fields = await request.form()
    return fields.get("title")
```
