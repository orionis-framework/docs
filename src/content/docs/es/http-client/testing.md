---
title: "Probar peticiones salientes"
description: "Prueba integraciones con Http.fake, inspecciona el envío preparado y simula respuestas sucesivas o fallos sin abrir una conexión."
editUrl: true
lastUpdated: false
---

Usa una simulación cuando quieras ejecutar tu controlador, comando o servicio y controlar qué devuelve la API externa. Orionis prepara y valida la petición de la forma habitual. Después la dirige a la respuesta simulada que hayas definido para el contexto asíncrono actual. Configura el [perfil del catálogo](/es/http-client/configuration) antes de arrancar Reactor, incluso si vas a simular todos los envíos.

## Escribir la primera prueba de integración

Guarda este código en `tests/test_catalog.py` en tu proyecto Orionis. Desde la raíz, con el entorno del proyecto activo, ejecuta `python -B reactor test`. La prueba envía un documento JSON de búsqueda con HTTP QUERY y pide la segunda página con un parámetro de URL. Si pasa, habrás comprobado el envío y leído el resultado sin conectarte al catálogo.

```python
import json

from orionis.support.facades import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    async def test_search(self) -> None:
        catalog = Http.client("catalog").acceptJson()
        url = "https://catalog.example.com/products?page=2"
        fixtures = {("QUERY", url): Http.response({"items": [{"id": 42}]})}

        async with Http.fake(fixtures) as fake:
            result = await catalog.query(
                "/products", params={"page": "2"}, json={"available": True}
            )
            self.assertEqual(result.throw().json("items"), [{"id": 42}])
            fake.assertSentCount(1)
            fake.assertSent(
                lambda req: req.method == "QUERY"
                and req.url == url
                and req.client == "catalog"
                and json.loads(req.body) == {"available": True}
            )
```

`Http.response(...)` crea una respuesta simulada de forma síncrona. `async with Http.fake(fixtures)` activa la simulación y `await catalog.query(...)` devuelve un `ClientResponse` normal. También se interceptan los envíos de un cliente creado antes de entrar al bloque y los que haga un `IHttpManager` inyectado por la misma aplicación.

## Identificar la petición exacta

Usa una tupla `(método, url_absoluta)` como clave. El simulador convierte el método a mayúsculas y busca la **URL final** exacta, incluidos los parámetros codificados y el orden de los que tengan claves repetidas. Una ruta relativa, otro puerto o un parámetro adicional impiden la coincidencia. Las claves no admiten comodines ni funciones. Puedes comprobar las cabeceras y el cuerpo mediante una aserción.

`fake.assertSent(predicado)` pasa la petición preparada a una función síncrona y comprueba que **al menos un intento** cumple la condición. El registro expone `method`, `url`, `client`, las cabeceras ordenadas `headers`, el cuerpo serializado `body` (bytes o `None`), `timeouts` y `max_response_bytes`. Compara los nombres de cabecera sin distinguir mayúsculas, por ejemplo `any(k.lower() == "accept" and v == "application/json" for k, v in req.headers)`. Usa credenciales ficticias porque el registro contiene las cabeceras finales. `fake.assertSentCount(n)` comprueba el número exacto de intentos. Combina ambas aserciones cuando esperes un único envío.

Una petición inesperada queda registrada y lanza `HttpFakeException` dentro del bloque. Un destino rechazado antes de llegar al transporte no deja intento registrado. Esta prueba también detecta un envío accidental.

```python
from orionis.http.client.exceptions import HttpDestinationException
from orionis.support.facades import Http
from orionis.test import TestCase


class TestDestination(TestCase):
    async def test_requires_allowed_origin(self) -> None:
        async with Http.fake({}) as fake:
            with self.assertRaises(HttpDestinationException):
                await Http.get("https://unlisted.example.com/products")
            fake.assertSentCount(0)
```

## Elegir qué debe recibir la aplicación

| Valor simulado | Qué recibe la aplicación |
| --- | --- |
| `Http.response({"id": 42}, status=201)` | JSON en UTF-8, estado 201 y cabecera predeterminada `Content-Type: application/json`. Las listas, números JSON finitos, booleanos y `None` también se serializan como JSON. |
| `Http.response("ready", headers={"Content-Type": "text/plain"})` | Texto UTF-8 para leer con `text()`. Una cadena se codifica tal como la escribes. Para representar una cadena JSON, pasa sus bytes serializados, por ejemplo `b'"ready"'`. |
| `Http.response(b"\xff", headers={"Content-Type": "application/octet-stream"})` | Esos mismos bytes para `body()`. Usa bytes para probar JSON inválido, binarios o texto con otra codificación. |
| `Http.response(status=204)` | Respuesta satisfactoria vacía. El estado predeterminado es 200. Puedes simular estados entre 100 y 599. |
| `Http.response(headers=[("X-Tag", "a"), ("X-Tag", "b")])` | Dos cabeceras separadas en el mismo orden. `headerValues("x-tag")` devuelve ambas. |
| `Http.response({"error": "busy"}, status=503)` | Respuesta HTTP 503 normal. Tu aplicación puede consultar el estado o llamar a `throw()`. |
| `HttpTimeoutException("read")` como resultado | El envío lanza esa excepción. Puedes simular cualquier instancia de `HttpClientException`. |

El lector habitual de respuestas también procesa los datos simulados. Por ejemplo, `Http.response(b"ab", headers={"Content-Length": "4"})` en un GET produce `HttpTransportException` con categoría `protocol`. Si el cuerpo supera el límite de bytes también se rechaza. La simulación permite probar tu lógica de integración. Para comprobar DNS, TLS, reutilización de sockets o tiempos reales de red necesitas un endpoint controlado.

## Simular una secuencia y comprobar los fallos

Un resultado único se puede reutilizar en cada envío con esa clave. Una lista o tupla proporciona un resultado por intento, en orden. Si se agota, se lanza `HttpFakeException`. Estas tres llamadas **explícitas** representan un timeout, una recuperación y un envío extra inesperado. Usa un estado HTTP si el servicio respondió y una excepción si necesitas que el llamador no reciba respuesta.

```python
from orionis.http.client.exceptions import HttpFakeException, HttpTimeoutException
from orionis.support.facades import Http
from orionis.test import TestCase


class TestAvailability(TestCase):
    async def test_two_separate_calls(self) -> None:
        key = ("GET", "https://catalog.example.com/products/42")
        catalog = Http.client("catalog")
        outcomes = [HttpTimeoutException("read"), Http.response({"id": 42})]

        async with Http.fake({key: outcomes}) as fake:
            with self.assertRaises(HttpTimeoutException) as first:
                await catalog.get("/products/42")
            self.assertEqual(first.exception.phase, "read")

            result = await catalog.get("/products/42")
            self.assertEqual(result.json("id"), 42)
            with self.assertRaises(HttpFakeException):
                await catalog.get("/products/42")
            fake.assertSentCount(3)
```

## Aislar simulaciones anidadas y tareas hijas

Cada simulación tiene sus propias respuestas e historial. Al entrar en otro contexto, ese contexto sustituye al exterior para la tarea actual. Al salir, el mismo cliente vuelve a usar las respuestas exteriores.

```python
from orionis.support.facades import Http


async def check_isolated_prices() -> None:
    key = ("GET", "https://catalog.example.com/products/42")
    catalog = Http.client("catalog")
    async with Http.fake({key: Http.response({"price": 8})}) as outer:
        async with Http.fake({key: Http.response({"price": 10})}) as inner:
            assert (await catalog.get("/products/42")).json("price") == 10
            inner.assertSentCount(1)
        assert (await catalog.get("/products/42")).json("price") == 8
        outer.assertSentCount(1)
```

Las tareas hijas heredan la simulación activa. Dos tareas concurrentes pueden abrir simulaciones independientes para mantener separados sus historiales. Espera dentro del bloque a las tareas que deban usarlo. Si una tarea intenta enviar después de que termine el contexto heredado, recibe `HttpClosedException`. Puedes comprobar los intentos registrados después de salir. [Respuestas y errores](/es/http-client/responses) · [Concurrencia y ciclo de vida](/es/http-client/runtime)
