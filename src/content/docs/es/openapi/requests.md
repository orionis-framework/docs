---
title: "Parámetros y cuerpos"
description: "Declara parámetros de ruta, filtros repetidos, cabeceras, cookies, JSON, formularios y archivos. Prueba el método QUERY y diagnostica diferencias entre OpenAPI y la solicitud real."
editUrl: true
lastUpdated: false
---

Para decidir qué declarar, identifica **de dónde sale cada valor**. Orionis conoce los segmentos de la URL y los [modelos que inyecta el contenedor](/es/openapi/schemas). Si lees una cabecera, un filtro o el cuerpo mediante `Request`, describe esa lectura en `.document()`.

| Fuente | Cómo obtiene el valor la acción | Qué declarar |
| --- | --- | --- |
| Segmento de la ruta | Argumento con el nombre del segmento | El convertidor se infiere. Usa `ParameterSpec` para añadir una descripción. |
| Consulta, cabecera o cookie | `request.queryParams`, `request.headers`, `request.cookies` | Un `ParameterSpec` por campo. |
| Objeto de entrada validado | Parámetro `Schema` sin valor predeterminado | Se infiere un cuerpo JSON. Usa `BodySpec` para declarar otros tipos de contenido o ejemplos. |
| JSON leído manualmente | `await request.json()` | `BodySpec` con la forma real, incluso una lista o un escalar. |
| Campos o archivos | `await request.formUrlEncoded()` o `await request.form()` | `BodySpec` con el tipo de formulario correspondiente. |

Los siguientes bloques son independientes. Añádelos al nivel superior de `routes/api.py` en la [aplicación con Swagger UI habilitada](/es/openapi). Suponen rutas sin prefijo, el perfil API predeterminado y acceso anónimo revisado para estos ejemplos. Conserva los [requisitos de seguridad](/es/openapi/security) de tu proyecto. Reinicia los procesos después de editar las rutas. Los comandos usan `curl` desde una consola compatible con Bash y el servidor local en `127.0.0.1:8000`.

## Combinar ruta, consulta, cabecera y cookie

Este ejemplo devuelve los filtros que recibió. Permite verificar el nombre, el tipo y el orden de los datos que llegan al servidor antes de conectar un buscador real.

```python
from typing import TypedDict
from orionis.http import Request
from orionis.http.openapi import ParameterSpec
from orionis.support.facades import Route


class FilterPreview(TypedDict):
    folder: int
    tags: list[str]
    view: str
    locale: str


async def preview_filters(folder_id: int, request: Request) -> FilterPreview:
    return {
        "folder": folder_id,
        "tags": list(request.queryParams.getAll("tag")),
        "view": request.headers.get("X-View", "list"),
        "locale": request.cookies.get("locale", "en"),
    }


Route.get("/folders/{folder_id:int}/filters", preview_filters).document(
    visibility="public",
    security=(),
    parameters=(
        ParameterSpec("path", "folder_id", int, required=True, description="Folder ID"),
        ParameterSpec("query", "tag", list[str], required=False),
        ParameterSpec("header", "X-View", str, required=False),
        ParameterSpec("cookie", "locale", str, required=False),
    ),
)
```

```bash
curl 'http://127.0.0.1:8000/folders/7/filters?tag=law&tag=tax' \
  -H 'X-View: grid' --cookie 'locale=es'
```

```json
{"folder": 7, "tags": ["law", "tax"], "view": "grid", "locale": "es"}
```

Abre **GET /folders/{folder_id}/filters** en `/docs` y agrega dos valores para `tag`. En `/openapi.json` la lista de consulta se describe con `style: form` y `explode: true`. `getAll("tag")` conserva el orden de los valores repetidos. `?tag=law,tax` produce un único elemento `"law,tax"`. Sin parámetros opcionales recibirás `{"folder":7,"tags":[],"view":"list","locale":"en"}`.

El navegador controla las cookies que envía. Para probar `locale` en Swagger UI debe existir una cookie aplicable al origen y a la ruta. Usa el comando anterior para aislar la prueba de las políticas del navegador.

### Qué conserva el convertidor

El segmento `{folder_id:int}` aparece como `{folder_id}` en la ruta OpenAPI. El parámetro mantiene las restricciones del router. Un valor que no coincide puede producir `404` antes de llegar a la acción. Prueba `/folders/-1/filters` en una aplicación sin otra ruta que coincida.

| Patrón en la URL | Tipo del argumento | Restricción en el contrato |
| --- | --- | --- |
| `{name}` o `{name:str}` | `str` | Cadena no vacía sin `/`. |
| `{slug:slug}` | `str` | Letras minúsculas ASCII, dígitos y guiones, patrón `^[a-z0-9-]+$`. |
| `{folder_id:int}` | `int` | Entero, mínimo `0`. |
| `{document_id:uuid}` | `uuid.UUID` | Cadena con `format: uuid`. |

Los nombres de los argumentos deben admitir la llamada por nombre. Si documentas explícitamente el segmento, usa su nombre exacto, el tipo Python del convertidor y `required=True`. La declaración no crea un segmento adicional. Consulta [rutas y grupos](/es/http/routing) para los prefijos y rutas compuestas.

### Reglas de `ParameterSpec`

- Los tres primeros argumentos son la ubicación (`path`, `query`, `header` o `cookie`), el nombre enviado por el cliente y el tipo Python. Indica `required` por nombre en todas las ubicaciones. `description` es opcional.
- Un parámetro obligatorio en la documentación orienta al cliente. La acción o un middleware deben rechazar los valores ausentes o inválidos. Un argumento `page: int = 1` por sí solo no lee `?page=2`.
- Evita duplicar una combinación de ubicación y nombre. En cabeceras, `X-View` y `x-view` se consideran iguales. Usa `security` para `Authorization`, el contenido del cuerpo para `Content-Type` y las [representaciones de respuesta](/es/openapi/responses) para `Accept`.

## Un objeto enviado como JSON o formulario

En `routes/api.py`, este ejemplo recibe un título por dos vías. En ambas, el contenedor inyecta la misma clase `TitleInput`. La acción elimina los espacios de los extremos.

```python
from orionis.http.openapi import BodySpec, MediaSpec, ResponseSpec
from orionis.schemas import Schema
from orionis.support.facades import Route


class TitleInput(Schema):
    title: str


async def normalize_title(data: TitleInput) -> dict[str, str]:
    return {"title": data.title.strip()}


Route.post("/documents/normalize-title", normalize_title).document(
    visibility="public",
    security=(),
    responses={415: ResponseSpec("Unsupported media type")},
    body=BodySpec(
        content={
            "application/json": MediaSpec(TitleInput, examples={
                "draft": {"title": "  Atlas  "},
            }),
            "application/x-www-form-urlencoded": MediaSpec(TitleInput),
        },
    ),
)
```

```bash
curl http://127.0.0.1:8000/documents/normalize-title \
  -H 'Content-Type: application/json' -d '{"title":"  Atlas  "}'
curl http://127.0.0.1:8000/documents/normalize-title \
  --data-urlencode 'title=  Atlas  '
```

Ambas respuestas contienen `{"title":"Atlas"}`. En Swagger UI selecciona el tipo de contenido antes de editar el cuerpo. El ejemplo `draft` corresponde únicamente a JSON. Para probar un rechazo, envía `{}` como JSON o repite `title` en el formulario. En ambos casos recibirás `422`. Con dos valores, `request.data()` entrega una lista y el modelo exige una cadena.

### Cómo funciona `BodySpec`

1. Usa `content=` con al menos un tipo de contenido y un `MediaSpec` por representación. Escribe `application/json`, sin parámetros como `charset`. Los nombres se normalizan a minúsculas y no pueden repetirse.
2. `required` vale `True` por defecto. Indica `required=False` solo si la acción tolera un cuerpo ausente. Un modelo inyectado exige un cuerpo. `description` permite explicar cómo usarlo.
3. El primer argumento de `MediaSpec` es el tipo Python. Si hay un único modelo inyectado, puedes omitir ese argumento y dejar que Orionis lo complete. Declarar otro tipo incompatible impide generar el contrato.
4. `examples=` asocia nombres con valores JSON. Para una lectura manual, declara un esquema si publicas ejemplos. Usa claves de texto y números finitos. La validación comprueba la forma de los ejemplos y la aplicación sigue siendo responsable de las reglas de negocio.

El lector de modelos inyectados usa `request.data()`. Admite `application/json`, `application/msgpack`, `application/x-www-form-urlencoded` y `multipart/form-data`. JSON y MessagePack deben decodificar un objeto en el nivel superior. El documento anuncia las representaciones que describes. Si necesitas restringir los formatos aceptados, aplica esa política en el servidor.

Los formularios transmiten los campos de texto como cadenas. Revisa la [conversión explícita de tipos](/es/validation/controllers-and-http) para números o booleanos. Si en tu acción usas `await request.formUrlEncoded()` directamente, obtendrás el último valor de cada nombre. Para conservar valores repetidos, elige el lector adecuado antes de documentar una lista.

Elige un lector por acción. Declara un objeto como cuerpo para la primera acción y un formulario codificado en URL para la segunda.

```python
from orionis.http import Request

async def preview(request: Request):
    fields = await request.data()
    return {"title": fields.get("title")}

async def search(request: Request):
    fields = await request.formUrlEncoded()
    return {"term": fields.get("term", "")}
```

## Una lista JSON y el método QUERY

`QUERY` es un método HTTP independiente. Una petición `GET` con `?tag=law` sigue siendo `GET`. Este ejemplo de `routes/api.py` cuenta elementos en una lista JSON enviada por `QUERY`. Como la raíz es una lista, la acción la lee con `request.json()` y comprueba su estructura explícitamente.

```python
from typing import TypedDict
from orionis.http import JSONResponse, Request, response
from orionis.http.openapi import BodySpec, MediaSpec, ResponseSpec
from orionis.support.facades import Route


class TagCount(TypedDict):
    count: int


class TagProblem(TypedDict):
    message: str


async def count_tags(request: Request) -> JSONResponse:
    try:
        tags = await request.json()
    except ValueError:
        return response.json({"message": "Invalid JSON"}, status_code=400)
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        return response.json({"message": "Expected a list of strings"}, status_code=422)
    return response.json({"count": len(tags)})


problem = {"application/json": MediaSpec(TagProblem)}
Route.query("/documents/tag-count", count_tags).document(
    visibility="public",
    security=(),
    body=BodySpec(content={
        "application/json": MediaSpec(list[str], examples={"two": ["law", "tax"]}),
    }),
    responses={
        200: ResponseSpec("Tag count", content={"application/json": MediaSpec(TagCount)}),
        400: ResponseSpec("Invalid JSON", content=problem),
        415: ResponseSpec("Unsupported media type"),
        422: ResponseSpec("Unexpected shape", content=problem),
    },
)
```

```bash
curl -i -X QUERY http://127.0.0.1:8000/documents/tag-count \
  -H 'Content-Type: application/json' -d '["law","tax"]'
```

| Prueba | Resultado esperado |
| --- | --- |
| `["law","tax"]` | `200` con `{"count":2}`. |
| `["law",8]` o un objeto en lugar de una lista | `422` con el mensaje definido en la acción. |
| `[` como JSON incompleto | `400` porque la acción intercepta el error de lectura. |
| `[]` con `Content-Type: text/plain` | `415` con el perfil predeterminado. |
| Sustituir `QUERY` por `GET` sin otra ruta para ese método | `405`. |

`BodySpec` describe el arreglo. El código que lee la solicitud realiza la validación y elige el estado HTTP. No extrapoles estos mensajes ni estos estados a un cuerpo inyectado. Si tu API también acepta y anuncia un tipo como `application/vnd.example+json`, `request.json()` puede leerlo. Añade su propio `MediaSpec` a `content` y prueba ese tipo.

### Compatibilidad con clientes

OpenAPI `3.2.1` representa la operación mediante `query`. En `3.1.0` Orionis la conserva como extensión `x-query`, que Swagger UI no puede ejecutar en ese formato. Usa un cliente compatible y comprueba que el proxy admita el verbo.

Para `GET` o `DELETE` con cuerpo, declara explícitamente `body=BodySpec(...)` en `.document()` y confirma que la acción realmente lo lea. La inferencia de un modelo por sí sola deja una ambigüedad que bloquea el contrato público. Algunos clientes rechazan o descartan esos cuerpos. Prueba el recorrido completo hasta el servidor y considera `POST` o `QUERY` si el cuerpo es fundamental para la operación.

## Inspeccionar un archivo y etiquetas repetidas

Añade este bloque a `routes/api.py`. La acción requiere un archivo en `attachment` y permite repetir el campo de texto `label`. El objetivo es comprobar qué recibió la aplicación sin guardar el archivo.

```python
from typing import NotRequired, TypedDict
from orionis.http import JSONResponse, Request, response
from orionis.http.openapi import BodySpec, MediaSpec, ResponseSpec
from orionis.http.payload.uploaded_file import UploadedFile
from orionis.support.facades import Route


class AttachmentInput(TypedDict):
    attachment: UploadedFile
    label: NotRequired[list[str]]


class AttachmentDetails(TypedDict):
    size: int
    labels: list[str]


class AttachmentProblem(TypedDict):
    message: str


async def inspect_attachment(request: Request) -> JSONResponse:
    with await request.form() as form:
        uploads = form.files.get("attachment", [])
        if len(uploads) != 1:
            return response.json({"message": "Send exactly one file"}, status_code=422)
        return response.json({
            "size": uploads[0].size,
            "labels": form.fields.get("label", []),
        })


Route.post("/documents/inspect", inspect_attachment).document(
    visibility="public",
    security=(),
    body=BodySpec(content={"multipart/form-data": MediaSpec(AttachmentInput)}),
    responses={
        200: ResponseSpec("File details", content={
            "application/json": MediaSpec(AttachmentDetails),
        }),
        415: ResponseSpec("Expected multipart/form-data"),
        422: ResponseSpec("Wrong file count", content={
            "application/json": MediaSpec(AttachmentProblem),
        }),
    },
)
```

Crea un archivo de prueba de tres bytes y envía dos etiquetas.

```bash
sample=$(mktemp)
printf ABC > "$sample"
curl http://127.0.0.1:8000/documents/inspect \
  -F "attachment=@$sample" -F 'label=law' -F 'label=tax'
rm -- "$sample"
```

La respuesta esperada es `{"size":3,"labels":["law","tax"]}`. En **Try it out**, selecciona `multipart/form-data` y elige un archivo local de prueba. Deja que el cliente genere el delimitador `boundary`. El encabezado `Content-Type: multipart/form-data` escrito sin ese delimitador resulta insuficiente para separar las partes.

- `TypedDict` describe la forma de las partes. `NotRequired` hace opcional `label`. La comprobación `len(uploads) != 1` produce `422` al enviar solo etiquetas o dos archivos con el mismo nombre de campo.
- `UploadedFile` debe aparecer dentro de un cuerpo `multipart/form-data`. En el contrato se representa con `contentMediaType: application/octet-stream`. Para devolver datos sobre un archivo, expón los campos necesarios en un modelo aparte.
- `form.files` y `form.fields` agrupan los valores por nombre en listas. El bloque `with` cierra los recursos al salir. Si un trabajo en cola necesita los bytes más tarde, guarda primero una copia autorizada en almacenamiento duradero.
- Verifica los límites de tamaño, número de partes y memoria de la aplicación. Para conservar el archivo, comprueba su contenido y usa un nombre de almacenamiento controlado por el servidor. El nombre o el tipo enviados por el cliente no demuestran que los bytes sean seguros.

## Si la interfaz y el servidor difieren

Comprueba primero `/openapi.json` y después la solicitud real. Revisa `parameters`, `requestBody.content` y la clave `required` que corresponde al cuerpo o al objeto. Si falta una entrada, verifica qué lector la consume. Si el documento devuelve `503`, busca parámetros duplicados, un tipo de ruta incompatible, un archivo declarado como JSON o un ejemplo que no cumpla el esquema. Consulta [solicitudes HTTP](/es/http/requests) y [pruebas de la documentación](/es/openapi/testing).
