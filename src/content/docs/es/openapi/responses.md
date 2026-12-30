---
title: "Respuestas y tipos de contenido"
description: "Describe estados HTTP, cuerpos JSON, cabeceras, negociación, errores de validación, redirecciones, descargas y streams con ResponseSpec y MediaSpec."
editUrl: true
lastUpdated: false
---

Empieza por lo que recibe el cliente. Para cada rama de la acción identifica el estado, las cabeceras y el cuerpo exactos. El contrato puede inferir una respuesta JSON directa a partir del tipo de retorno. Cuando la acción construye una respuesta HTTP, Orionis necesita que le indiques qué variantes puede devolver.

Los bloques de esta página se añaden al nivel superior de `routes/api.py` en una aplicación con [Swagger UI habilitada](/es/openapi). Usan datos ficticios de lectura anónima. Conserva los controles de tu proyecto y ajusta [`security`](/es/openapi/security) al adaptarlos.

## Decidir cuándo declarar una respuesta

| Resultado de la acción | Qué publicar |
| --- | --- |
| `dict`, `dict[str, T]` o una estructura descrita con `TypedDict` que la acción devuelve como diccionario | Con una anotación compatible se infiere `200` y `application/json`. Un `dict` sin tipos aporta poca información. |
| `Schema` devuelto directamente o mediante `response.schema()` | Orionis deduce el modelo JSON para cada éxito declarado. El valor predeterminado es `200`. El kernel valida la instancia devuelta. |
| Otros `msgspec.Struct` | Orionis deduce JSON `200` y serializa el resultado sin revalidar el schema. |
| `response.json(...)`, `response.text(...)` u otro objeto `Response` | Declara los estados y representaciones en `responses`. La clase de retorno no revela qué argumentos recibió la factoría. |
| Una lista, una cadena, bytes o `None` como retorno directo | Envuelve el resultado en una respuesta admitida, por ejemplo `response.json(items)` o `response.text(text)`, y describe lo que se envía. |

La [ficha de catálogo](/es/openapi/operations) muestra la inferencia de `TypedDict`. Puedes completar la descripción de un `200` inferido con `responses={200: ResponseSpec("Document card")}` en su llamada a `.document()`. Conserva el tipo real si añades un esquema. La anotación genérica `-> dict` admite una descripción más precisa mediante `TypedDict` o `dict[str, T]`.

<a id="schema-status"></a>

## Devuelve un modelo validado con estado 201

Supón que `POST /editions` devuelve la edición que creó. El ejemplo simula la escritura con un resultado fijo. Añade el siguiente código en `routes/api.py`. [`response.schema()`](/es/http/responses#validated-response) define el estado real y las cabeceras y conserva la validación. `.document()` los describe para los clientes.

```python
from orionis.http import response
from orionis.http.base import BaseController
from orionis.http.openapi import ResponseSpec
from orionis.schemas import Schema
from orionis.support.facades import Route


class EditionOutput(Schema):
    number: int
    title: str


class EditionController(BaseController):
    async def create(self) -> EditionOutput:
        edition = EditionOutput(number=7, title="Field notes")
        return response.schema(
            edition,
            status_code=201,
            headers={"Location": f"/editions/{edition.number}"},
        )


Route.post("/editions", [EditionController, "create"]).document(
    visibility="public",
    security=(),
    responses={201: ResponseSpec("Edition created", headers={"Location": str})},
)
```

Abre `/docs` y ejecuta `POST /editions`. Comprueba el estado `201`, la cabecera `Location: /editions/7` y el cuerpo `{"number":7,"title":"Field notes"}`. El siguiente ejemplo implementa el GET de esa ubicación.

En `/openapi.json`, revisa `paths → /editions → post → responses → 201`. Cuando omites `content`, el generador lee `-> EditionOutput` para deducir el cuerpo `application/json` sin ejecutar el controlador. Si la acción puede devolver tanto `200` como `201`, declara ambos. Devolver un diccionario directamente siempre produce `200`. Para una respuesta construida con `response.json(...)` declara explícitamente el estado y el contenido.

## Describir una respuesta correcta y un error

La edición `7` existe en estos datos de prueba. Cualquier otro número devuelve un error JSON propio de la acción.

```python
from typing import TypedDict

from orionis.http import JSONResponse, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


class Edition(TypedDict):
    number: int
    title: str


class EditionError(TypedDict):
    detail: str


async def edition(number: int) -> JSONResponse:
    if number != 7:
        return response.json({"detail": "Edition not found"}, status_code=404)
    return response.json(
        {"number": 7, "title": "Field notes"},
        headers={"X-Revision": "3"},
    )


Route.get("/editions/{number:int}", edition).document(
    visibility="public",
    security=(),
    responses={
        200: ResponseSpec(
            "Published edition",
            headers={"X-Revision": int},
            content={
                "application/json": MediaSpec(
                    Edition, examples={"published": {"number": 7, "title": "Field notes"}}
                ),
            },
        ),
        404: ResponseSpec(
            "Unknown edition",
            content={"application/json": MediaSpec(EditionError)},
        ),
    },
)
```

En **Try it out**, prueba `7` y después `8`. Compara **Server response** con las respuestas documentadas.

| Petición | Resultado esperado |
| --- | --- |
| `GET /editions/7` | `200`, cabecera `X-Revision: 3` y cuerpo `{"number":7,"title":"Field notes"}`. |
| `GET /editions/8` | `404` y `{"detail":"Edition not found"}`. La acción no envía `X-Revision` en este caso. |

`Edition` y `EditionError` describen los objetos que ya construye la acción. Si se cambia una clave en `response.json(...)` sin cambiar el modelo, este código seguirá enviando la nueva clave. Verifica las dos ramas mediante [pruebas HTTP](/es/openapi/testing).

### Reglas de `ResponseSpec`

- `responses` relaciona códigos enteros del `100` al `599` con instancias de `ResponseSpec`. Usa `200` en Python. En JSON la clave se verá como `"200"`. Las claves de Python `"200"` y `"2XX"` no se aceptan.
- La clave especial `"default"` permite describir estados no enumerados. Por ejemplo, `"default": ResponseSpec("Other application error")` deja abierta su representación. Una operación pública con éxito manual necesita también una respuesta de éxito concreta.
- El primer argumento es una descripción no vacía. `content` y `headers` se pasan por nombre. En `headers` indica el tipo de cada valor. La acción envía `"3"` por HTTP y el contrato indica que el cliente puede interpretarlo como un entero.
- Usa nombres de cabecera válidos y únicos, incluso al ignorar mayúsculas. Declara el tipo de contenido en `content`. Una cabecera `Content-Type` añadida a `headers` provoca un conflicto al generar el documento.

### Ejemplos que puede reproducir el cliente

En `MediaSpec(Edition, examples=...)` la clave `published` da nombre al ejemplo. El valor es directamente el objeto JSON. Orionis añade la envoltura `value` en el documento. Usa los nombres de campo codificados y comprueba la forma de [los modelos de salida](/es/openapi/schemas).

Los ejemplos requieren un esquema y deben respetarlo. Usa valores JSON finitos y claves de texto. Los modelos instanciados, fechas sin codificar, referencias circulares y números como `NaN` no sirven como ejemplos. Mantén fuera credenciales y datos personales. Un ejemplo incompatible o sensible puede impedir publicar todo el contrato.

## Diferenciar cuerpo vacío, JSON nulo y contenido sin esquema

| Declaración en `ResponseSpec` | Significado |
| --- | --- |
| `content={}` | La respuesta no lleva cuerpo. |
| `content={"application/json": MediaSpec(type(None))}` | El cuerpo es el valor JSON `null`. |
| `content={"application/json": MediaSpec(list[Edition])}` | El cuerpo es una lista JSON. La lista vacía `[]` también es un cuerpo. |
| `content={"text/csv": MediaSpec()}` | Se conoce el tipo de contenido y se deja el formato interno sin esquema. |
| Omitir `content` o usar `content=None` | No se especifica la representación. Es útil para errores negociados o para completar una respuesta inferida. No basta para un éxito manual del contrato público. |

Usa `content={}` de forma explícita para `1xx`, `204`, `205` y `304`. Un `304` por sí solo no describe la respuesta normal al recuperar el recurso. Incluye también el estado que devuelve el contenido cuando corresponde.

```python
from orionis.http import Response, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


async def pending_changes() -> Response:
    return response.noContent()


async def last_revision() -> Response:
    return response.json(None)


Route.get("/pending-changes", pending_changes).document(
    visibility="public",
    security=(),
    responses={204: ResponseSpec("No pending changes", content={})},
)
Route.get("/last-revision", last_revision).document(
    visibility="public",
    security=(),
    responses={
        200: ResponseSpec(
            "No revision yet",
            content={"application/json": MediaSpec(type(None))},
        ),
    },
)
```

`GET /pending-changes` devuelve `204` y cero bytes. `GET /last-revision` devuelve `200` con `Content-Type: application/json` y los cuatro bytes de `null`. En `/openapi.json` la respuesta `204` carece de `content`. La de `200` contiene un esquema de tipo `null`. Un cliente que intenta decodificar ambas respuestas como JSON fallará con la primera.

## Ofrecer varias representaciones del mismo estado

Si el cliente puede elegir entre JSON y texto plano, incluye ambas representaciones dentro del mismo `200`. La acción decide cuál enviar. En este ejemplo solo un valor `Accept` exactamente igual a `text/plain` tras normalizar espacios exteriores y mayúsculas selecciona texto. El resto recibe JSON.

```python
from orionis.http import Request, Response, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


async def cover(request: Request) -> Response:
    headers = {"Vary": "Accept"}
    if request.headers.get("accept", "").strip().lower() == "text/plain":
        return response.text("Field notes", headers=headers)
    return response.json({"title": "Field notes"}, headers=headers)


Route.get("/cover", cover).document(
    visibility="public",
    security=(),
    responses={
        200: ResponseSpec(
            "Cover title",
            headers={"Vary": str},
            content={
                "application/json": MediaSpec(dict[str, str]),
                "text/plain": MediaSpec(str),
            },
        ),
    },
)
```

```bash
curl -i -H "Accept: text/plain" http://127.0.0.1:8000/cover
curl -i -H "Accept: application/json" http://127.0.0.1:8000/cover
```

El primer cuerpo es `Field notes` y el segundo es `{"title":"Field notes"}`. Ambos incluyen `Vary: Accept`. Usa el origen de tu aplicación y `curl.exe` si PowerShell asigna otro comando a `curl`.

Este ejemplo tiene una regla simple. Si tu aplicación pondera preferencias `q`, procesa comodines o devuelve `406` cuando no hay coincidencia, comprueba esas ramas y documenta sus resultados. `Accept` es una cabecera reservada en la descripción de parámetros. En `content` utiliza nombres como `text/plain` sin `charset` ni otros parámetros. Las claves se normalizan en minúsculas.

## Documentar una redirección

Añade este bloque junto con la ruta de ediciones anterior. `response.redirect()` usa `302` por defecto, incluye `Location` y envía texto plano.

```python
from orionis.http import RedirectResponse, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


async def current_edition() -> RedirectResponse:
    return response.redirect("/editions/7")


Route.get("/current-edition", current_edition).document(
    visibility="public",
    security=(),
    responses={
        302: ResponseSpec(
            "Go to the published edition",
            headers={"Location": str},
            content={"text/plain": MediaSpec(str)},
        ),
    },
)
```

Ejecuta `curl -i http://127.0.0.1:8000/current-edition` sin `-L`. Comprueba `Location: /editions/7` y el texto `Redirecting to /editions/7`. Un navegador puede seguir la redirección y enseñarte el `200` final. Si construyes otra redirección que realmente envía cero bytes, declárala con `content={}`.

## Entregar un archivo por fragmentos

El siguiente endpoint emite un CSV pequeño en dos fragmentos. El cliente recibe una descarga y puede leerla sin conocer cómo se producen los bytes.

```python
from orionis.http import StreamingResponse, response
from orionis.http.openapi import MediaSpec, ResponseSpec
from orionis.support.facades import Route


async def document_index() -> StreamingResponse:
    return response.stream(
        [b"number,title\r\n", b"7,Field notes\r\n"],
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="index.csv"'},
    )


Route.get("/index.csv", document_index).document(
    visibility="public",
    security=(),
    responses={
        200: ResponseSpec(
            "CSV with a header row",
            headers={"Content-Disposition": str},
            content={"text/csv": MediaSpec()},
        ),
    },
)
```

Comprueba `GET /index.csv`. Debe devolver `200`, el tipo `text/csv`, la cabecera de descarga y dos líneas, `number,title` y `7,Field notes`. `MediaSpec()` conserva el tipo de contenido sin inventar una estructura JSON. Indica columnas, codificación y formato en la descripción si el consumidor los necesita.

| Si tu código usa | Qué reflejar en el contrato |
| --- | --- |
| `response.file(...)` o `response.download(...)` | El tipo real, por ejemplo `"application/pdf": MediaSpec()`, y `Content-Disposition` si lo envías. Prueba archivos ausentes y accesos denegados según tu política. |
| `response.eventStream(...)` | `"text/event-stream": MediaSpec()`. Describe los eventos y la reconexión si se implementan. Verifica la entrega progresiva con un cliente de streaming como `curl -N`. |
| `response.stream(...)` | El tipo de los bytes emitidos. Usa `application/octet-stream` solo si corresponde a tu respuesta. |

La generación del contrato no consume el flujo ni lee el archivo. Prueba la descarga y la desconexión del cliente. Cierra los recursos que sean responsabilidad del generador. Consulta [respuestas, cookies y descargas](/es/http/responses).

Para un informe físico existente, elige entre mostrarlo o descargarlo. Usa un flujo de eventos independiente para el progreso y declara su tipo text/event-stream.

```python
from pathlib import Path
from orionis.http import response

def report(path: Path, *, download: bool):
    if download:
        return response.download(path, filename="report.pdf")
    return response.file(path, media_type="application/pdf")

def progress():
    return response.eventStream(["started", "ready"])
```

## Incluir validación y políticas de error

- **API con un `Schema` inyectado y política nativa.** Orionis añade `422` con una referencia a `#/components/schemas/OrionisValidationError`. El cuerpo contiene `message` y `errors`, con listas de infracciones por campo. Cada infracción incluye `rule` y `message`. Puedes cambiar la descripción con `422: ResponseSpec("Invalid document")`. Evita reemplazar su esquema o su tipo de contenido.
- **Lectura manual de `Request`.** Describir un `BodySpec` no añade por sí solo la validación del modelo. Incluye los estados que devuelve tu código al rechazar datos.
- **WEB con capas automáticas e inyección de un modelo.** Documenta tanto la redirección `302` como el error `422` según el tratamiento de la petición. Incluye el éxito de la acción por separado. Prueba una petición del navegador y una que solicite JSON.
- **Política de errores personalizada.** Para la validación de un modelo inyectado declara el error `4xx` aplicable o `"default"`. Las acciones de la misma ruta pueden compartir la política aunque pertenezcan a distintos métodos o una esté oculta. Revisa también los errores de autorización que produce esa política.

Antes de publicar, compara cada estado documentado con una petición real en un entorno de pruebas. En el inventario interno una representación desconocida puede quedar sin especificar. En el público esa misma incertidumbre puede producir `503` al descargar el contrato. Revisa primero los éxitos de las acciones que devuelven objetos `Response`, los errores de validación y los ejemplos.
