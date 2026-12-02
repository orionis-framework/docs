---
title: "Cliente HTTP de Orionis"
description: "Llama a una API HTTPS desde Orionis. Aprende a elegir el método, enviar parámetros y cuerpos, autenticar peticiones, leer respuestas y probar la integración."
editUrl: true
lastUpdated: false
---

Usa `Http` cuando tu aplicación necesite leer datos de otro sistema, crear un recurso, actualizarlo o eliminarlo. Elige el destino, espera la respuesta con `await` y lee el resultado. Los ejemplos usan un catálogo de productos.

## Hacer la primera petición

Guarda esta función en `app/services/catalog_lookup.py` dentro de tu proyecto. Si estás creando el paquete `services`, añade un `app/services/__init__.py` vacío. Desde un controlador o comando podrás llamar a `await fetch_product(42)` una vez configurado el perfil `catalog` que encontrarás más abajo.

```python
from orionis.support.facades import Http


async def fetch_product(product_id: int):
    catalog = Http.client("catalog").acceptJson()
    response = await catalog.get(f"/products/{product_id}")
    return response.throw().json()
```

`client("catalog")` selecciona el proveedor y `acceptJson()` prepara la cabecera `Accept`. `get()` envía `GET /products/42`. Si la API devuelve `200` con `{"data":{"id":42,"name":"Desk lamp"}}`, la función devuelve ese documento como diccionario de Python. `throw()` lanza una excepción si el estado es 4xx o 5xx. [Leer la respuesta y tratar los errores](/es/http-client/responses)

## Elegir el método según la operación

Dentro de una función asíncrona, prepara el cliente y el producto de ejemplo. El catálogo de esta guía usa JSON Merge Patch para las actualizaciones parciales. Cada fila de la tabla es una llamada independiente. Sigue el enlace del método para ver qué se envía y cómo leer la respuesta.

```python
from orionis.support.facades import Http

catalog = Http.client("catalog")
product = {"sku": "NB-42", "name": "Notebook", "stock": 8}
merge_patch = {"Content-Type": "application/merge-patch+json"}
```

| Quiero… | Método y ejemplo |
| --- | --- |
| Listar la segunda página de productos | [GET](/es/http-client/requests#get) · `await catalog.get("/products", params={"page": "2"})` |
| Crear un producto | [POST](/es/http-client/requests#post) · `await catalog.post("/products", json=product)` |
| Reemplazar un producto | [PUT](/es/http-client/requests#put) · `await catalog.put("/products/42", json=product)` |
| Cambiar solo el inventario | [PATCH](/es/http-client/requests#patch) · `await catalog.patch("/products/42", json={"stock": 5}, headers=merge_patch)` |
| Eliminar un producto | [DELETE](/es/http-client/requests#delete) · `await catalog.delete("/products/42")` |
| Consultar las cabeceras sin descargar el cuerpo | [HEAD](/es/http-client/requests#head) · `await catalog.head("/products/42")` |
| Consultar las operaciones que anuncia el servidor | [OPTIONS](/es/http-client/requests#options) · `await catalog.options("/products")` |
| Buscar con un cuerpo si la API admite el método | [QUERY](/es/http-client/requests#query) · `await catalog.query("/products", json={"in_stock": True})` |

Si tu aplicación elige el verbo en tiempo de ejecución, pásalo explícitamente. Por ejemplo, `await catalog.send("GET", "/products/42")`. [Usar el envío genérico](/es/http-client/requests#send)

## Elegir cómo enviar los datos

Usa `params=` para los valores de la URL, como filtros o números de página. Para el cuerpo, elige el formato que recibe la API: `json=` para JSON, `data=` para formularios o `content=` para bytes. En una llamada puedes combinar parámetros de URL con un formato de cuerpo. [Ejemplos de cada formato, cabeceras y autenticación](/es/http-client/request-data)

## Configurar el destino

Abre una terminal en la raíz de una aplicación Orionis 1.10.3 con Python 3.14 o superior. Si te falta `config/http_client.py`, créalo con el siguiente comando. Si ya existe, edita los campos correspondientes. [Instalar Orionis](/es/getting-started/installation)

```shell
uv run python -B reactor bootstrap:config http_client
```

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http_client import HttpClientConfig, HttpClientProfile


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    allowed_origins: tuple[str, ...] = ("https://catalog.example.com",)
    clients: dict[str, HttpClientProfile | dict[str, object]] = field(
        default_factory=lambda: {
            "catalog": HttpClientProfile(base_url="https://catalog.example.com"),
        },
    )
```

`allowed_origins` contiene los orígenes HTTPS que la aplicación puede contactar. `clients` asigna el nombre `catalog` a uno de ellos. La lista de orígenes empieza vacía. Usa el dominio del ejemplo para la prueba siguiente. Para una llamada real, pon en ambos campos el origen de tu proveedor, elige una ruta de su API y reinicia el proceso de la aplicación. [Perfiles, puertos y límites](/es/http-client/configuration)

## Ejecutar la primera petición sin una cuenta del proveedor

Guarda esta prueba en `tests/test_http_client.py`. La prueba ejecuta la misma función que escribiste arriba y le entrega la respuesta que daría el catálogo. Si te equivocas en el método o en la URL, la prueba falla.

```python
from app.services.catalog_lookup import fetch_product
from orionis.support.facades import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    async def test_fetch_product(self) -> None:
        url = "https://catalog.example.com/products/42"
        fixtures = {("GET", url): Http.response({"data": {"id": 42, "name": "Desk lamp"}})}

        async with Http.fake(fixtures) as fake:
            product = await fetch_product(42)
            self.assertEqual(product["data"]["name"], "Desk lamp")
            fake.assertSentCount(1)
```

```shell
uv run python -B reactor test --start-dir tests --file-pattern test_http_client.py --no-panel
```

El resultado esperado es **una prueba aprobada**. Si Reactor descubre cero pruebas, comprueba los nombres del archivo y del método. Ante `HttpConfigurationException`, revisa que el perfil exista. Ante `HttpDestinationException`, comprueba el origen HTTPS y que la ruta del cliente comience con `/`. [Probar otros escenarios](/es/http-client/testing)

## Usar el cliente en la aplicación

- [Integración en la aplicación](/es/http-client/integrations) — utiliza el mismo servicio desde un controlador, un comando, un trabajo en cola o un script.
- [Concurrencia y ciclo de vida](/es/http-client/runtime) — limita las llamadas simultáneas y su duración, gestiona cancelaciones y cierra los recursos.
- [Recetas de integración](/es/http-client/recipes) — recorre páginas, usa ETags, sube archivos pequeños o gestiona límites de frecuencia.

La referencia de la API reúne las firmas exactas, los tipos aceptados y los valores de retorno. [IHttpManager](https://api.orionis-framework.com/orionis.http.client.contracts.IHttpManager.html) · [PendingRequest](https://api.orionis-framework.com/orionis.http.client.PendingRequest.html) · [ClientResponse](https://api.orionis-framework.com/orionis.http.client.ClientResponse.html)
