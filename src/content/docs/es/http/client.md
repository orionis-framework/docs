---
title: "Cliente HTTP saliente"
description: "Consulta APIs HTTPS externas desde Orionis con clientes nombrados, plazos, HTTP QUERY y pruebas de integración sin conexiones de red."
editUrl: true
lastUpdated: false
---

Usa la fachada asíncrona `Http` o inyecta `IHttpManager` en un controlador, comando o servicio. Ambos usan la política y las conexiones de la aplicación. En esta guía, una API de catálogo recibe una consulta JSON y devuelve los artículos que coinciden.

## Configurar una integración

Desde la raíz de la aplicación, ejecuta `python -B reactor bootstrap:config http_client` si falta `config/http_client.py`. Por defecto la lista de orígenes permitidos está vacía. Edita la clase generada para permitir el origen HTTPS exacto del catálogo y asociarle un perfil.

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http_client import HttpClientConfig


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    allowed_origins: tuple[str, ...] = ("https://catalog.example.com",)
    clients: dict[str, dict] = field(
        default_factory=lambda: {
            "catalog": {"base_url": "https://catalog.example.com", "deadline": 4.0}
        }
    )
```

El origen contiene esquema, nombre de host y puerto opcional. Incluye el puerto si difiere del predeterminado. El campo `base_url` del perfil recibe el origen. Indica la ruta de cada endpoint al enviar la petición. Configura las reglas de salida y DNS según el entorno. Las cabeceras del perfil se guardan en la configuración compilada, así que proporciona las credenciales al construir la petición. Si configuras los servicios en código, puedes pasar los mismos campos a `app.withConfigHttpClient(...)` antes de crear la aplicación. Los archivos de configuración descubiertos tienen prioridad. [Carga de configuración](/es/application/configuration)

## Enviar peticiones y leer respuestas

En esta función el llamador proporciona el token. Seleccionar el cliente fija el destino antes de adjuntar las credenciales con `withToken()`. Los métodos de configuración devuelven cadenas independientes de forma síncrona. El envío requiere `await`.

```python
from orionis.http.client.contracts.manager import IHttpManager


async def find_products(http: IHttpManager, token: str) -> list:
    catalog = http.client("catalog").withToken(token).acceptJson()
    result = await catalog.query("/products", json={"available": True})
    return result.throw().json("data.items")
```

- Usa `get`, `head`, `options`, `post`, `put`, `patch`, `delete` o `query`. `send("QUERY", ...)` también envía el método literal. Para una integración sin nombre, usa `Http.baseUrl("https://catalog.example.com")` con un origen permitido.
- `params=` añade parámetros a la URL. Usa pares de cadenas para repetir claves. Elige un solo cuerpo por petición: `json=`, `data=` para formularios codificados o `content=` para bytes. `query()` envía HTTP QUERY a un servidor compatible y requiere un cuerpo explícito. Si envías bytes, indica un `Content-Type` concreto. El servidor puede anunciar los tipos que acepta en la cabecera de respuesta `Accept-Query`.
- `withToken()` y `withBasicAuth()` vinculan las credenciales al origen seleccionado. Cada operación realiza un intento. Las redirecciones se devuelven al llamador. Las cookies llegan en las cabeceras de respuesta y no se reenvían automáticamente.
- `status()` devuelve el código de estado, `ok()` comprueba el 200 y `successful()` cualquier 2xx. `headerValues(nombre)` conserva las cabeceras repetidas. Lee la respuesta acotada con `body()`, `text()` o `json()`. `json("data.items", default=[])` indica el valor para una ruta inexistente. `throw()` lanza `HttpStatusException` para respuestas 4xx y 5xx.

## Limitar el consumo de recursos

| Opción en `config/http_client.py` | Predeterminado | Qué limita |
| --- | --- | --- |
| `connect_timeout`, `read_timeout`, `write_timeout` | 5 s cada uno | Conexión e intervalos sin progreso durante la lectura o escritura |
| `pool_timeout` / `deadline` | 2 s / 15 s | Espera de conexión / operación completa, incluidas la espera y la lectura |
| `max_request_bytes` / `max_response_bytes` | 1 MiB / 4 MiB | Cuerpo codificado de la petición / cuerpo almacenado de la respuesta |
| `max_connections` / `max_keepalive_connections` / `keepalive_expiry` | 32 / 16 / 5 s | Conexiones abiertas, conexiones inactivas y tiempo que se conservan |
| `max_in_flight` / `max_pending` | 32 / 64 | Operaciones concurrentes y en espera por bucle de eventos |

Los perfiles pueden reducir los plazos por fase, el plazo total y los límites de bytes. Una cadena admite plazos más cortos con `timeout()`, `connectTimeout()` y `deadline()`. Importa las excepciones desde `orionis.http.client.exceptions`. `HttpTimeoutException.phase` identifica la fase vencida. `HttpCapacityException` indica que se llenó la cola, `HttpSizeLimitException` señala el límite de bytes y `HttpTransportException` un fallo del transporte. La cancelación se propaga como `asyncio.CancelledError`.

## Probar sin abrir una conexión

Carga el perfil anterior antes de ejecutar Reactor. Las respuestas simuladas se seleccionan por método y URL final, incluidos los parámetros. También se interceptan las llamadas de un cliente configurado antes de entrar al contexto. Si falta la respuesta esperada, se lanza `HttpFakeException`.

```python
from orionis.support.facades.http import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    async def test_available_products(self) -> None:
        catalog = Http.client("catalog")
        fixtures = {
            ("QUERY", "https://catalog.example.com/products"): Http.response(
                {"data": {"items": ["book"]}}
            )
        }
        async with Http.fake(fixtures) as fake:
            result = await catalog.query("/products", json={"available": True})
            self.assertEqual(result.throw().json("data.items"), ["book"])
            fake.assertSent(lambda request: request.method == "QUERY")
            fake.assertSentCount(1)
```

Ejecuta la prueba con `python -B reactor test`. Los ciclos HTTP y CLI gestionan sus propios recursos de salida. En un script independiente, empareja `await app.boot()` con `await app.aclose()` en un bloque `finally` y en el mismo bucle de eventos. [Ciclo de vida de la aplicación](/es/application/lifecycle)
