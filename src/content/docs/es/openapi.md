---
title: "OpenAPI y Swagger UI"
description: "Activa /docs en Orionis, publica tu primera operación, ejecútala desde Swagger UI y comprueba las respuestas 200 y 422 en el contrato OpenAPI."
editUrl: true
lastUpdated: false
---

En Orionis puedes abrir `/docs` y enviar una petición a tu aplicación desde el navegador. En este recorrido vas a crear una vista previa de un documento que no guarda datos. Al final podrás comprobar qué acepta el endpoint, qué devuelve y por qué rechaza una petición incompleta.

| Abre | Qué encontrarás | Cuándo usarlo |
| --- | --- | --- |
| `GET /docs` | **Swagger UI**, la interfaz interactiva incluida con Orionis | Explorar operaciones, rellenar datos, autenticarte y enviar peticiones. |
| `GET /openapi.json` | **OpenAPI**, el contrato JSON de las rutas seleccionadas | Revisar el contrato exacto, validarlo en CI o proporcionarlo a herramientas compatibles. |

Swagger UI carga el JSON desde la misma aplicación. Orionis utiliza las rutas compiladas y sus metadatos para construirlo bajo demanda. El proceso de generar el contrato no ejecuta los manejadores. El botón **Execute** sí los ejecuta.

## 1. Habilita la documentación

Abre el `bootstrap/app.py` de tu proyecto. En la llamada existente a `app.withRouting(...)`, añade `docs="/docs"` antes de `app.create()`. Conserva los argumentos de tu aplicación, incluidos los archivos web y de consola. Este es un ejemplo mínimo con API y salud.

```python
app.withRouting(api="routes/api.py", health="/up", docs="/docs")
```

Omitir `docs` o asignarle `None` desactiva las dos rutas integradas. Si eliges `docs="/referencia"`, la interfaz se mueve a `/referencia` y el contrato permanece en `/openapi.json`. Elige una ruta estática libre para la interfaz. Consulta [configuración y conflictos de rutas](/es/openapi/configuration) si ya tienes una página en alguno de esos destinos.

Con todos los registros listos, finaliza el arranque una sola vez.

```python
app.create()
```

## 2. Registra una operación

Añade el bloque a `routes/api.py`, o al módulo API registrado en tu proyecto. Usa nombres de módulo importables y declara los modelos fuera de la función. La ruta incluye su URL completa. El argumento `api=` selecciona el contexto HTTP y no añade un prefijo `/api`.

```python
from orionis.schemas import Schema
from orionis.support.facades import Route


class PreviewInput(Schema, forbid_unknown_fields=True):
    title: str
    note: str | None


class PreviewResult(Schema):
    document_id: int
    heading: str


async def preview(document_id: int, payload: PreviewInput) -> PreviewResult:
    return PreviewResult(document_id=document_id, heading=payload.title.strip())


Route.post("/documents/{document_id:int}/preview", preview).name(
    "documents.preview"
).document(
    summary="Preview a document heading",
    tags=("Documents",),
    visibility="public",
    security=(),
)
```

- El convertidor `:int` entrega `document_id` como entero. OpenAPI representa el segmento como `{document_id}` y describe el tipo en `parameters`.
- Orionis valida `payload` antes de invocar la función. `note` acepta `null` y es obligatorio porque carece de valor predeterminado.
- La anotación de retorno describe el JSON de éxito. El ejemplo devuelve el título sin espacios en los extremos.
- `visibility="public"` incluye la operación en el contrato público. `security=()` documenta que este ejemplo admite visitantes. Úsalo solo cuando la política real permita el acceso anónimo. [Los controles de acceso](/es/openapi/security) siguen activos.

## 3. Prueba una petición válida

Arranca el servidor habitual desde la raíz del proyecto. Si ya está en ejecución, recarga los procesos y actualiza las cachés que use tu aplicación.

```bash
uv run orionis serve --host 127.0.0.1 --port 8000
```

1. Abre [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Adapta el origen si tu servidor utiliza otro puerto.
2. En **Documents**, despliega **POST /documents/{document_id}/preview** y pulsa **Try it out**.
3. Introduce `7` en `document_id`. En **Request body** selecciona `application/json` y pega este objeto.

```json
{"title":"  Annual report  ","note":null}
```

Pulsa **Execute**. En **Server response** comprueba el código `200` y el JSON que acaba de enviar el servidor.

```json
{"document_id":7,"heading":"Annual report"}
```

La tabla **Responses** describe los resultados previstos. Compárala con la respuesta recibida. En **Schemas** examina `PreviewInput`, `PreviewResult` y `OrionisValidationError`.

## 4. Provoca un error de validación

Ejecuta la misma operación con `{"title":"Annual report"}`. Con la política API estándar obtendrás `422`. Busca `errors.note` y la regla `missing`. Vuelve a incluir `"note": null` para que la petición pase. Si agregas una propiedad desconocida, `forbid_unknown_fields=True` también la rechazará.

Puedes reproducir la consulta al contrato y la petición válida en una terminal Bash. Usa únicamente datos de prueba.

```bash
curl -i http://127.0.0.1:8000/openapi.json
curl -i -X POST http://127.0.0.1:8000/documents/7/preview -H "Content-Type: application/json" -d '{"title":"  Annual report  ","note":null}'
```

## 5. Lee el contrato

Abre [/openapi.json en el servidor local](http://127.0.0.1:8000/openapi.json) y busca la clave `/documents/{document_id}/preview` dentro de `paths`. En el objeto `post` verás estos datos con la configuración del ejemplo.

| Campo | Valor que puedes comprobar |
| --- | --- |
| `operationId` | `post_documents_preview`, derivado del método y el nombre de la ruta |
| `parameters[0]` | `document_id`, de tipo entero, obligatorio en la ruta |
| `requestBody.required` | `true` |
| `requestBody.content.application/json.schema.$ref` | `#/components/schemas/PreviewInput` |
| `responses.200` | Referencia al modelo `PreviewResult` en el contenido JSON |
| `responses.422` | Referencia al error nativo `OrionisValidationError` |
| `security` | `[]` por la declaración explícita de acceso anónimo |

Una referencia `$ref` que empieza por `#/` apunta al mismo documento. Por ejemplo, abre `components`, después `schemas` y finalmente `PreviewInput`. Allí puedes verificar que `required` incluye `title` y `note`.

## Elige el siguiente paso

| Si necesitas… | Continúa en… |
| --- | --- |
| Cambiar título, versión, licencia o formato 3.1.0 y 3.2.1 | [Configuración y metadatos](/es/openapi/configuration) |
| Organizar etiquetas y métodos y mantener identificadores estables | [Rutas y operaciones](/es/openapi/operations) |
| Entender nombres externos, objetos anidados y diferencias de entrada y salida | [Modelos e inferencia](/es/openapi/schemas) |
| Documentar filtros repetidos, formularios o archivos | [Parámetros y cuerpos](/es/openapi/requests) |
| Describir estados alternativos, descargas o flujos de eventos | [Respuestas y tipos de contenido](/es/openapi/responses) |
| Exigir credenciales y separar rutas internas y públicas | [Seguridad y visibilidad](/es/openapi/security) |
| Verificar cambios, detectar un contrato vacío o resolver un `503` | [Pruebas, despliegue y diagnóstico](/es/openapi/testing) |
