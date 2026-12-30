---
title: "Probar peticiones salientes"
description: "Prueba integraciones con Http.fake, inspecciona el envío preparado y simula respuestas sucesivas o fallos sin abrir una conexión."
editUrl: true
lastUpdated: false
---

Usa una simulación cuando quieras ejecutar tu controlador, comando o servicio y controlar qué devuelve la API externa. Orionis prepara y valida la petición de la forma habitual. Después la dirige a la respuesta simulada que hayas definido para el contexto asíncrono actual. Reutiliza el [perfil de integración ya configurado en la aplicación](/es/http-client/configuration), adaptando `catalog` y las URLs simuladas. Las simulaciones respetan sus orígenes y presupuestos actuales; no requieren sustituir el entorno ni el bootstrap.

## Escribir la primera prueba de integración

Como comprobación opcional, añade este módulo en una ruta libre `tests/test_catalog.py` de la aplicación existente. Desde esa raíz ejecuta `uv run orionis tests --start-dir=tests --file-pattern=test_catalog.py`. La prueba verifica que al crear un producto se envía el JSON correcto a `/products` y que la aplicación puede leer el identificador de una respuesta `201 Created`.

```python
# ruff: noqa: PT009
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

import json
from orionis.support.facades import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    """Verify the existing application's controlled HTTP integration."""

    async def testCreateProduct(self) -> None:
        """Verify the JSON request and returned product identifier.

        Returns
        -------
        None
        Complete the operation within the existing application runtime.
        """
        catalog = Http.client("catalog").acceptJson()
        url = "https://catalog.example.com/products"
        product = {"sku": "NB-42", "name": "Notebook", "stock": 8}
        fixtures = {("POST", url): Http.response({"data": {"id": 42}}, status=201)}
        async with Http.fake(fixtures) as fake:
            result = await catalog.post("/products", json=product)
            self.assertEqual(result.status(), 201)
            self.assertEqual(result.throw().json("data.id"), 42)
            fake.assertSentCount(1)
            fake.assertSent(
                lambda req: (
                    req.method == "POST"
                    and req.url == url
                    and (req.client == "catalog")
                    and (json.loads(req.body) == product)
                ),
            )
```

`Http.response(...)` prepara la respuesta simulada y `async with Http.fake(fixtures)` la activa. `await catalog.post(...)` devuelve un `ClientResponse` que puedes leer como en producción. El bloque intercepta los envíos de un cliente creado antes de entrar y también los de un `IHttpManager` inyectado por la misma aplicación.

<a id="response-byte-test"></a>

## Comprobar el límite de bytes sin descargar archivos

Ejecuta esta prueba en un módulo independiente como `tests/test_response_budget.py`. El perfil `catalog` debe admitir al menos tres bytes. Un cuerpo de tres bytes cabe justo en un límite de tres. La cadena derivada conserva el límite de dos aunque la segunda llamada indique diez, y el cliente original conserva el límite del perfil.

```python
from orionis.http.client.exceptions import HttpRequestException, HttpSizeLimitException
from orionis.support.facades import Http
from orionis.test import TestCase


class TestResponseBudget(TestCase):
    """
    Check response limits with a local fixture.
    """

    async def testResponseBudget(self) -> None:
        """
        Verify that the response limit only narrows the derived request.
        """
        catalog = Http.client("catalog")
        url = "https://catalog.example.com/products/42/label"
        restricted = catalog.maxResponseBytes(2)
        async with Http.fake({("GET", url): Http.response(b"abc")}):
            with self.assertRaises(HttpSizeLimitException):
                await restricted.maxResponseBytes(10).get("/products/42/label")
            original = await catalog.get("/products/42/label")
            exact = await catalog.maxResponseBytes(3).get("/products/42/label")
            self.assertEqual(original.body(), b"abc")
            self.assertEqual(exact.body(), b"abc")
        for value in (0, -1, True, 1.5):
            with self.assertRaises(HttpRequestException):
                catalog.maxResponseBytes(value)
```

## Identificar la petición exacta

Usa una tupla `(método, url_absoluta)` como clave. El simulador convierte el método a mayúsculas y busca la **URL final** exacta, incluidos los parámetros codificados y el orden de los que tengan claves repetidas. Una ruta relativa, otro puerto o un parámetro adicional impiden la coincidencia. Las claves no admiten comodines ni funciones. Puedes comprobar las cabeceras y el cuerpo mediante una aserción.

`fake.assertSent(predicado)` pasa la petición preparada a una función síncrona y comprueba que **al menos un intento** cumple la condición. El registro expone `method`, `url`, `client`, las cabeceras ordenadas `headers`, el cuerpo serializado `body` (bytes o `None`), `timeouts` y `max_response_bytes`. Compara los nombres de cabecera sin distinguir mayúsculas, por ejemplo `any(k.lower() == "accept" and v == "application/json" for k, v in req.headers)`. Usa credenciales ficticias porque el registro contiene las cabeceras finales. `fake.assertSentCount(n)` comprueba el número exacto de intentos. Combina ambas aserciones cuando esperes un único envío.

Una petición inesperada queda registrada y lanza `HttpFakeException` dentro del bloque. Un destino rechazado antes de llegar al transporte no deja intento registrado. Esta prueba también detecta un envío accidental.

La prueba siguiente se omite si su origen ilustrativo ya está autorizado; selecciona uno ausente de la allowlist actual para comprobar el rechazo. También comprueba que una petición rechazada antes del transporte no registra intentos.

```python
# ruff: noqa: PT027
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

from orionis.foundation.contracts.application import IApplication
from orionis.http.client.exceptions import HttpDestinationException
from orionis.support.facades import Http
from orionis.test import TestCase


class TestDestination(TestCase):
    """Verify the existing application's controlled HTTP integration."""

    async def testRequiresAllowedOrigin(self, app: IApplication) -> None:
        """Verify rejection before an unlisted destination reaches transport.

        Parameters
        ----------
        app : IApplication
        Existing application injected by the native test runner.

        Returns
        -------
        None
        Complete the operation within the existing application runtime.
        """
        if "https://unlisted.example.com" in app.config("http_client.allowed_origins"):
            self.skipTest(
                "Choose an origin absent from the current application allowlist.",
            )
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

Verifica la cabecera Accept saliente y dos etiquetas de respuesta sin enviar una petición de red.

```python
from orionis.support.facades import Http

async def check_tags():
    url = "https://catalog.example.com/status"
    tags = [("X-Tag", "a"), ("X-Tag", "b")]
    async with Http.fake({("GET", url): Http.response("ready", headers=tags)}) as fake:
        result = await Http.acceptJson().get(url)
        assert result.text() == "ready"
        assert result.headerValues("X-Tag") == ("a", "b")
        fake.assertSent(
            lambda req: any(
                k.lower() == "accept" and v == "application/json" for k, v in req.headers
            )
        )
```

## Simular una secuencia y comprobar los fallos

Un resultado único se puede reutilizar en cada envío con esa clave. Una lista o tupla proporciona un resultado por intento, en orden. Si se agota, se lanza `HttpFakeException`. Estas tres llamadas **explícitas** representan un timeout, una recuperación y un envío extra inesperado. Usa un estado HTTP si el servicio respondió y una excepción si necesitas que el llamador no reciba respuesta.

```python
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

from orionis.http.client.exceptions import HttpFakeException, HttpTimeoutException
from orionis.support.facades import Http
from orionis.test import TestCase


class TestAvailability(TestCase):
    """Verify the existing application's controlled HTTP integration."""

    async def testTwoSeparateCalls(self) -> None:
        """Verify explicit attempts, a timeout and sequence exhaustion.

        Returns
        -------
        None
        Complete the operation within the existing application runtime.
        """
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
# ruff: noqa: PT009
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

from orionis.test import TestCase
from orionis.support.facades import Http


class TestNestedPrices(TestCase):
    """Verify the existing application's controlled HTTP integration."""

    async def testIsolatedPrices(self) -> None:
        """Verify nested fixtures restore the outer fake's history.

        Returns
        -------
        None
        Complete the operation within the existing application runtime.
        """
        key = ("GET", "https://catalog.example.com/products/42")
        catalog = Http.client("catalog")
        async with Http.fake({key: Http.response({"price": 8})}) as outer:
            async with Http.fake({key: Http.response({"price": 10})}) as inner:
                self.assertEqual((await catalog.get("/products/42")).json("price"), 10)
                inner.assertSentCount(1)
            self.assertEqual((await catalog.get("/products/42")).json("price"), 8)
            outer.assertSentCount(1)
```

Las tareas hijas heredan la simulación activa. Dos tareas concurrentes pueden abrir simulaciones independientes para mantener separados sus historiales. Espera dentro del bloque a las tareas que deban usarlo. Si una tarea intenta enviar después de que termine el contexto heredado, recibe `HttpClosedException`. Puedes comprobar los intentos registrados después de salir. [Respuestas y errores](/es/http-client/responses) · [Concurrencia y ciclo de vida](/es/http-client/runtime)
