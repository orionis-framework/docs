---
title: "Buscar con HTTP QUERY"
description: "Envía criterios de búsqueda en el cuerpo de una petición QUERY, elige su formato, consulta las capacidades del servidor y prueba lo enviado."
editUrl: true
lastUpdated: false
---

Un catálogo de productos permite pedir una página con GET y recibir filtros complejos como documentos JSON. Usa `get("/products", params={"page": "2"})` para enviar el número de página en la URL. Usa `query("/products", json=criteria)` cuando el servicio externo admita expresamente el **método HTTP QUERY**. Puedes combinar ambos argumentos en una sola petición. La URL identifica el recurso y sus parámetros, y el cuerpo transporta el documento de búsqueda.

HTTP define QUERY como un método seguro e idempotente. La operación pide al servidor que procese una búsqueda sin modificar el recurso consultado. Orionis envía el método literal a través de su transporte y realiza un intento por llamada. [Especificación de HTTP QUERY](https://www.rfc-editor.org/rfc/rfc10008.html)

## Buscar en el catálogo con JSON

Configura el [perfil del catálogo](/es/http-client/configuration) e invoca la siguiente función desde la aplicación Orionis en ejecución. La API del ejemplo acepta los campos `available` y `tags` y devuelve un objeto con una lista en `data.items`. Cada servicio define los campos que admite y la forma de su respuesta.

```python
from orionis.support.facades.http import Http


async def search_products(page: int = 2):
    catalog = Http.client("catalog").acceptJson()
    result = await catalog.query(
        "/products",
        params={"page": str(page)},
        json={"available": True, "tags": ["paper", "school"]},
    )
    return result.throw().json("data.items")
```

Para la página `2`, la petición es `QUERY /products?page=2`. Orionis asigna `Content-Type: application/json` y serializa los dos criterios en el cuerpo. `acceptJson()` indica `Accept: application/json`, el formato que se prefiere para la **respuesta**. Si el servidor devuelve `{"data":{"items":[{"id":42}]}}`, la función entrega `[{"id": 42}]`.

## Usar el formato que acepta la ruta

Si la ruta acepta formularios, pasa `data=`. Si el servicio especifica una sintaxis de texto o un formato binario propio, usa `content=` con bytes y un `Content-Type` concreto. Las dos funciones siguientes son alternativas para servicios que admitan esos formatos. `send("QUERY", ...)` aplica las mismas reglas que `query(...)`.

```python
from orionis.support.facades.http import Http


async def search_by_label():
    result = await Http.client("catalog").query(
        "/products", data=[("label", "paper"), ("label", "school")]
    )
    return result.throw().json()


async def search_by_expression(expression: str):
    result = await Http.client("catalog").send(
        "QUERY",
        "/products",
        content=expression.encode("utf-8"),
        headers={"Content-Type": "text/plain; charset=utf-8"},
    )
    return result.throw().json()
```

QUERY requiere exactamente un cuerpo explícito. Con solo `params=` o `asForm()` sigue faltando ese cuerpo. `json=None` envía `null` en JSON. `data=[]` envía un formulario vacío. `content=b""` representa un cuerpo explícito de cero bytes y también requiere un tipo de contenido concreto. Usa estos valores vacíos solo cuando el servicio defina su significado. Una cabecera de tipo ausente, con comodines o mal formada para bytes, o una cabecera incompatible con el codificador JSON o de formulario, produce `HttpRequestException` antes de transmitir la petición.

## Averiguar qué admite el servidor

Consulta primero la documentación de la API. Un servicio puede devolver `Allow` y `Accept-Query` al responder a OPTIONS, o incluir `Accept-Query` si rechaza un formato. En un manejador asíncrono, usa `capabilities = await Http.client("catalog").options("/products")`. Consulta `capabilities.header("Allow")` y `capabilities.headerValues("Accept-Query")`. Si falta una cabecera, esa respuesta no confirma las capacidades del servicio. Orionis permite hacer esta consulta de forma explícita.

| Qué observas | Qué comprobar |
| --- | --- |
| `HttpRequestException` sin haber recibido respuesta | Proporciona un cuerpo y el tipo correspondiente. Para filtrar con un GET convencional usa `get(..., params=...)`. |
| HTTP `405` o `501` | Comprueba si la ruta y los intermediarios admiten QUERY. Usa otra operación de búsqueda si el servicio la documenta. |
| HTTP `415` | Compara el `Content-Type` enviado con los formatos que anuncia esa ruta. |
| HTTP `400` o `422` | Revisa los campos del filtro y consulta los detalles de la respuesta de error. |

Puedes leer el código de error HTTP en la respuesta. Al llamar a `throw()`, un estado 4xx o 5xx genera `HttpStatusException`. El cliente entrega también las respuestas 3xx para que la aplicación decida qué hacer con ellas. [Leer respuestas y gestionar errores](/es/http-client/responses)

## Comprobar el método, la URL y el cuerpo sin acceder al catálogo

Guarda el siguiente código en `tests/test_product_search.py` en un proyecto que ya tenga el perfil del catálogo. Ejecuta `python -B reactor test`. La simulación solo acepta el método y la URL final registrados. Si se envía un GET por error o se pierde el parámetro de página, la prueba falla.

```python
import json

from orionis.support.facades.http import Http
from orionis.test import TestCase


class TestProductSearch(TestCase):
    async def test_query_uses_body_and_url(self) -> None:
        catalog = Http.client("catalog").acceptJson()
        url = "https://catalog.example.com/products?page=2"
        criteria = {"available": True, "tags": ["paper", "school"]}
        fixture = Http.response({"data": {"items": [{"id": 42}]}})

        async with Http.fake({("QUERY", url): fixture}) as fake:
            result = await catalog.query("/products", params={"page": "2"}, json=criteria)

            self.assertEqual(result.throw().json("data.items"), [{"id": 42}])
            fake.assertSent(
                lambda request: request.method == "QUERY"
                and request.url == url
                and json.loads(request.body) == criteria
            )
            fake.assertSentCount(1)
```

Para simular respuestas sucesivas, fallos de transporte o tareas concurrentes, consulta [Probar una integración](/es/http-client/testing).
