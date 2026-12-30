---
title: "Respuestas y errores"
description: "Interpreta estados HTTP, redirecciones, productos inexistentes, errores de contenido y fallos de conexión o de tiempo."
editUrl: true
lastUpdated: false
---

Al esperar el envío con `await`, Orionis devuelve un `ClientResponse` si recibe la respuesta completa dentro de los límites, incluso si el servidor responde 404 o 503. Si la conexión falla antes de terminar, el propio envío lanza una excepción. Una vez recibida la respuesta, sus métodos son síncronos. Puedes leer el estado, las cabeceras y los bytes después de liberar la conexión.

## Devolver un producto o tratar un 404 esperado

Usa el [perfil de integración existente](/es/http-client/configuration) de tu aplicación; aquí `catalog` es su nombre ilustrativo. Imagina que el endpoint devuelve `{"data": {"id": 42, "name": "Notebook"}}` y responde 404 si el producto no existe. Trata ese caso de forma explícita antes de propagar otros errores.

```python
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

from http import HTTPStatus
from orionis.http.client import IHttpManager


async def product_or_none(http: IHttpManager, product_id: int) -> object:
    """Read a product or handle its expected missing status.

    Parameters
    ----------
    http : IHttpManager
    Application-managed outbound client supplied by the container.
    product_id : int
    Identifier accepted by the catalog endpoint.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    result = await http.client("catalog").get(f"/products/{product_id}")
    if result.status() == HTTPStatus.NOT_FOUND:
        return None
    return result.throw().json("data")
```

Con esos datos, al pasar el identificador 42 obtienes el diccionario del producto. Un 404 da `None`. Un 500 lanza `HttpStatusException` aunque el servicio haya respondido con HTML. Si capturas esa excepción, `error.response` conserva la respuesta original y permite consultar el estado o una cabecera como `Retry-After`.

| Qué necesitas | Método y resultado |
| --- | --- |
| Estado exacto | `status()` devuelve el entero. `ok()` solo devuelve verdadero para 200. |
| Cualquier estado de éxito | `successful()` cubre de 200 a 299, incluidos 201 Created y 204 No Content. |
| Un error del cliente o del servidor | `clientError()` cubre de 400 a 499, `serverError()` de 500 a 599 y `failed()` cualquiera de esos rangos. |
| Convertir un error HTTP en excepción | `throw()` lanza una excepción para 4xx y 5xx. Para los demás estados devuelve la misma respuesta y permite encadenar llamadas. |
| Redirección | El cliente entrega el 3xx. Consulta `status()` y `header("Location")`. Verifica que la aplicación espera ese destino antes de enviar otra petición. |

## Leer bytes, texto o JSON

- `body()` devuelve los bytes completos. Una petición HEAD y las respuestas 1xx, 204 o 304 tienen cuerpo vacío. Comprueba esos casos antes de intentar leer JSON.
- `text()` decodifica con el juego de caracteres indicado en `Content-Type`. En su ausencia usa UTF-8. Un juego de caracteres desconocido o bytes que no se puedan decodificar producen `HttpDecodeException`.
- `json()` interpreta los bytes como JSON independientemente del tipo de contenido. Un cuerpo vacío, un JSON inválido o constantes no estándar como `NaN` producen `HttpDecodeException`. Cada llamada vuelve a decodificar el cuerpo; si necesitas muchos campos, guarda el documento decodificado.
- `json("data.name")` recorre claves de diccionario. Para acceder a una posición de una lista, obtén la lista e indéxala en Python. Si falta una clave o se intenta recorrer un valor que no es un diccionario, se lanza `KeyError`. `default=` aporta un valor si falta la ruta. Un `null` presente devuelve `None` y un JSON inválido sigue produciendo una excepción.

Un punto en la ruta separa claves. Para una clave literal como `"build.id"`, decodifica el objeto completo y lee `result.json()["build.id"]`. Omitir la ruta o pasar `None` devuelve el documento completo. Pasar `""` busca una clave vacía.

Compara una respuesta normal con dos errores sin llamar al proveedor. Una cabecera repetida puede contener varios valores.

```python
from orionis.support.facades import Http

async def check_responses():
    url = "https://catalog.example.com/status"
    tags = [("X-Tag", "a"), ("X-Tag", "b")]
    replies = [
        Http.response("ready", headers=tags),
        Http.response(status=404),
        Http.response(status=503),
    ]
    async with Http.fake({("GET", url): replies}):
        result = await Http.get(url)
        assert result.ok() and result.successful()
        assert result.status() == 200
        assert result.text() == "ready" and result.body() == b"ready"
        assert result.headers() and result.header("X-Tag") is not None
        assert result.headerValues("X-Tag") == ("a", "b")
        missing = await Http.get(url)
        assert missing.failed() and missing.clientError()
        busy = await Http.get(url)
        assert busy.serverError()
```

## Leer cabeceras y conservar valores repetidos

`headers()` devuelve una tupla ordenada con todos los pares nombre/valor. `header(name, default=None)` devuelve la primera coincidencia y `headerValues(name)` todas las coincidencias en orden, o una tupla vacía. Ambas búsquedas ignoran mayúsculas y minúsculas. Para varias cookies usa `headerValues("Set-Cookie")`; un diccionario perdería las repeticiones. El cliente no guarda esas cookies para futuros envíos.

Esta prueba nativa opcional proporciona una respuesta local y la inspecciona después de salir de la simulación. Añádela en una ruta de test libre de la aplicación existente y ejecuta `uv run orionis tests`. Adapta su URL simulada al perfil de integración actual.

```python
# ruff: noqa: PT009
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

from orionis.test import TestCase
from orionis.support.facades import Http


class TestResponseDetails(TestCase):
    """Verify the existing application's controlled HTTP integration."""

    async def testResponseDetails(self) -> None:
        """Inspect a detached response after its fake scope closes.

        Returns
        -------
        None
        Complete the operation within the existing application runtime.
        """
        url = "https://catalog.example.com/products/42"
        payload = {"data": {"name": "Notebook", "tags": ["paper"], "owner": None}}
        fixture = Http.response(payload, headers=[("X-Tag", "new"), ("X-Tag", "sale")])
        async with Http.fake({("GET", url): fixture}):
            result = await Http.client("catalog").get("/products/42")
        self.assertTrue(result.ok() and result.successful())
        self.assertEqual(result.json("data.tags")[0], "paper")
        self.assertIs(result.json("data.owner", default="guest"), None)
        self.assertEqual(result.json("data.currency", default="USD"), "USD")
        self.assertEqual(result.header("x-tag"), "new")
        self.assertEqual(result.headerValues("X-Tag"), ("new", "sale"))
```

## Diagnosticar el fallo por su excepción

Importa las excepciones desde `orionis.http.client.exceptions`. Todas las clases de esta tabla derivan de `HttpClientException`. Captura el tipo más específico que puedas resolver.

| Excepción | Cuándo aparece | Qué revisar |
| --- | --- | --- |
| `HttpConfigurationException` | Configuración de salida inválida o perfil desconocido. | Revisa el nombre del perfil, el origen permitido y los límites. |
| `HttpRequestException` | Argumentos, cabeceras, credenciales, combinación de cuerpos o tiempos inválidos. | Corrige la construcción o los argumentos del envío. |
| `HttpDestinationException` | Destino HTTP o HTTPS inválido o intento de usar otro origen no autorizado. Deriva de `HttpRequestException`. | Comprueba el origen del perfil y si el endpoint es una ruta relativa. |
| `HttpStatusException` | Llamaste a `throw()` en una respuesta 4xx o 5xx. | Lee `error.response.status()` y trata los estados que distinga tu integración. |
| `HttpTimeoutException` | Se agotó un plazo. Deriva de `HttpTransportException`. | `error.phase` distingue `connect`, `read`, `write`, `pool` o `deadline`. Captúrala antes de la excepción general de transporte. |
| `HttpTransportException` | Fallo de conexión, TLS, lectura, escritura o protocolo HTTP. | `error.category` distingue `connect`, `read`, `write` o `protocol`; para un timeout vale `timeout`. Tras un fallo de escritura, el resultado remoto puede ser desconocido. |
| `HttpSizeLimitException` | La petición o la respuesta supera su límite. | Lee `error.direction` (`request` o `response`). Reduce los datos enviados, selecciona menos campos o pagina los resultados. |
| `HttpDecodeException` | Codificación de contenido no admitida, texto ilegible o JSON inválido. | Una respuesta comprimida puede fallar durante el envío. Si falla `text()` o `json()`, comprueba el estado y el tipo de contenido. |
| `HttpCapacityException` | Se llenó la cola local o se agotó la capacidad de preparación. | Limita los envíos simultáneos. [Concurrencia y ciclo de vida](/es/http-client/runtime) |
| `HttpClosedException` | La tarea utiliza un ciclo de vida cerrado o heredó una simulación que ya terminó. | Espera las tareas hijas dentro del ciclo de vida o contexto de prueba que las creó. |
| `HttpFakeException` | Estado o cuerpo simulado inválido, petición inesperada o secuencia agotada. | Compara el verbo y la URL absoluta final, incluidos sus parámetros. [Probar peticiones salientes](/es/http-client/testing) |

`KeyError` al consultar una ruta JSON ausente y `asyncio.CancelledError` al cancelar una tarea quedan fuera de esta jerarquía. Deja que la cancelación llegue al llamador después de liberar los recursos. Orionis hace un intento por envío. Si falló una escritura, comprueba el resultado remoto antes de que la aplicación decida repetirla.
