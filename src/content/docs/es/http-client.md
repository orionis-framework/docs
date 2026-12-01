---
title: "Cliente HTTP de Orionis"
description: "Envía tu primera petición HTTPS desde una aplicación Orionis 1.10.0. Configura un catálogo, simula su respuesta y comprueba el resultado con Reactor."
editUrl: true
lastUpdated: false
---

Cuando tu aplicación necesita consultar el inventario de una tienda o enviar una factura a otro sistema, usa el cliente HTTP saliente. En esta primera práctica leerás el producto `42` de un catálogo. Podrás comprobar la URL, el estado `200` y el nombre del producto sin cuenta de proveedor, token ni conexión al catálogo.

## 1. Autoriza el catálogo

Abre una terminal en la raíz de una aplicación Orionis 1.10.0 con Python 3.14 o superior. Si aún necesitas una aplicación, sigue la [guía de instalación](/es/getting-started/installation). Ejecuta este comando si te falta `config/http_client.py`. Si ya existe, consérvalo y edita los dos campos del ejemplo.

```shell
uv run python -B reactor bootstrap:config http_client
```

En `config/http_client.py`, la configuración mínima de esta práctica es:

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http_client import HttpClientConfig


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    allowed_origins: tuple[str, ...] = ("https://catalog.example.com",)
    clients: dict[str, dict] = field(
        default_factory=lambda: {
            "catalog": {"base_url": "https://catalog.example.com"}
        }
    )
```

`allowed_origins` da permiso a la aplicación para contactar ese origen HTTPS. `clients` asigna el nombre `catalog` a ese mismo origen. Orionis empieza con la lista de permisos vacía. `catalog.example.com` es un dominio de ejemplo que usaremos con respuestas simuladas.

## 2. Haz una petición y lee la respuesta

Crea `tests/test_http_client.py` con este contenido. `Http.client("catalog")` selecciona el perfil y `acceptJson()` prepara la cabecera `Accept`. Ambas llamadas son síncronas. `await catalog.get(...)` envía la petición y entrega un `ClientResponse` con el cuerpo ya leído.

```python
from orionis.support.facades import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    async def testProductName(self) -> None:
        catalog = Http.client("catalog").acceptJson()
        fixtures = {
            ("GET", "https://catalog.example.com/products/42"): Http.response(
                {"data": {"id": 42, "name": "Desk lamp"}}
            )
        }
        async with Http.fake(fixtures) as fake:
            result = await catalog.get("/products/42")

            self.assertEqual(result.status(), 200)
            self.assertEqual(result.throw().json("data.name"), "Desk lamp")
            fake.assertSentCount(1)
```

En este caso, la ruta `/products/42` se combina con el origen del perfil. `Http.fake` responde al método y la URL exactos definidos en `fixtures`. `throw()` comprueba el estado y `json("data.name")` extrae el campo anidado del documento recibido.

```shell
uv run python -B reactor test --start-dir tests --file-pattern test_http_client.py --no-panel
```

El resultado esperado es **una prueba aprobada**. Si Reactor descubre cero pruebas, comprueba el nombre del archivo y del método. Si aparece `HttpConfigurationException`, revisa que el perfil se llame `catalog`. Ante `HttpDestinationException`, comprueba el origen permitido y que hayas pasado una ruta que comience con `/`.

## 3. Conecta tu aplicación a una API real

Pon el origen HTTPS de tu proveedor en `allowed_origins` y en `base_url`, y usa una ruta y campos que existan en su API. Reinicia el proceso de la aplicación para que cargue la configuración. En el controlador o comando utiliza la misma llamada `await catalog.get(...)` fuera del bloque `Http.fake`. Si tu proveedor requiere credenciales, configura el perfil primero y añade el token al construir la petición. [Ver un controlador completo y su ruta](/es/http-client/integrations)

## Elige tu siguiente tarea

| Necesito… | Capítulo |
| --- | --- |
| Conectar dos APIs, autorizar un puerto o cambiar los límites predeterminados | [Configuración y perfiles](/es/http-client/configuration) |
| Enviar parámetros, credenciales, JSON, formularios o bytes con el verbo adecuado | [Construir peticiones](/es/http-client/requests) |
| Buscar con un documento en el cuerpo usando el método HTTP `QUERY` | [Consultas con cuerpo](/es/http-client/query) |
| Interpretar un estado, leer cabeceras repetidas o diagnosticar un error | [Respuestas y errores](/es/http-client/responses) |
| Probar una llamada, una secuencia o una respuesta inesperada sin red | [Pruebas de integraciones](/es/http-client/testing) |
| Hacer varias llamadas en paralelo, limitar su duración o cerrar un proceso | [Concurrencia y ciclo de vida](/es/http-client/runtime) |
| Usar el cliente desde una ruta, un comando, una cola o un script | [Integración en la aplicación](/es/http-client/integrations) |
| Paginar resultados, trabajar con ETags o archivos y gestionar un 429 | [Recetas de integración](/es/http-client/recipes) |

## Consultar la firma de un método

La referencia de la API muestra las firmas exactas, los tipos aceptados y los valores de retorno. [IHttpManager](https://api.orionis-framework.com/orionis.http.client.contracts.IHttpManager.html) · [PendingRequest](https://api.orionis-framework.com/orionis.http.client.PendingRequest.html) · [ClientResponse](https://api.orionis-framework.com/orionis.http.client.ClientResponse.html)
