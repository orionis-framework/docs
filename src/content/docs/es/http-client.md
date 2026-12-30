---
title: "Cliente HTTP de Orionis"
description: "Llama a una API HTTPS desde Orionis. Aprende a elegir el método, enviar parámetros y cuerpos, autenticar peticiones, leer respuestas y probar la integración."
editUrl: true
lastUpdated: false
---

Usa el cliente HTTP saliente desde un controlador o servicio de tu aplicación Orionis existente. `Http` utiliza el cliente que ya administra su runtime. Los ejemplos consultan y actualizan un catálogo remoto; adapta el perfil y el contrato del proveedor a tu integración. No necesitas otro proyecto, otra instancia de aplicación ni otro bucle de eventos.

## Hacer la primera petición

Añade esta función a un servicio de la aplicación o guárdala en `app/services/catalog_lookup.py` si la ruta está disponible. Una acción asíncrona de tu controlador puede importarla y ejecutar `await fetch_product(42)`. Utiliza el perfil `catalog` existente; añade el destino y perfil de más abajo solo si la integración es nueva. Si realmente falta el paquete de servicios, hazlo importable con `app/services/__init__.py`.

```python
from orionis.support.facades import Http


async def fetch_product(product_id: int) -> object:
    """Read a product from the configured catalog integration.

    Parameters
    ----------
    product_id : int
        Identifier understood by the remote catalog.

    Returns
    -------
    object
        Decoded JSON document returned by the catalog.
    """
    catalog = Http.client("catalog").acceptJson()
    reply = await catalog.get(f"/products/{product_id}")
    return reply.throw().json()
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

En una prueba del servicio, prepara una respuesta por método HTTP. Todas las peticiones quedan dentro de la simulación, incluida la eliminación.

```python
from orionis.support.facades import Http

async def check_methods():
    url = "https://catalog.example.com/products/42"
    verbs = ("GET", "HEAD", "OPTIONS", "QUERY", "POST", "PUT", "PATCH", "DELETE")
    fixtures = {(verb, url): Http.response(status=204) for verb in verbs}
    fixtures["GET", url] = [Http.response(status=204), Http.response(status=204)]
    async with Http.fake(fixtures) as fake:
        await Http.get(url)
        await Http.head(url)
        await Http.options(url)
        await Http.query(url, json={"fields": ["stock"]})
        await Http.post(url, json={"stock": 5})
        await Http.put(url, json={"stock": 8})
        await Http.patch(url, json={"stock": 4})
        await Http.delete(url)
        await Http.send("GET", url)
        fake.assertSentCount(9)
```

## Elegir cómo enviar los datos

Usa `params=` para los valores de la URL, como filtros o números de página. Para el cuerpo, elige el formato que recibe la API: `json=` para JSON, `data=` para formularios o `content=` para bytes. En una llamada puedes combinar parámetros de URL con un formato de cuerpo. [Ejemplos de cada formato, cabeceras y autenticación](/es/http-client/request-data)

## Configurar el destino

Conserva los destinos, perfiles y límites actuales. Si la integración ya está configurada, continúa con el servicio. En caso contrario, añade su origen y perfil mediante la configuración `http_client` que utiliza el proyecto. El core lee las variables de entorno aunque no exista un archivo local. Esta referencia dotenv mínima muestra los dos valores relevantes: incorpora las entradas del catálogo a las colecciones existentes sin reemplazarlas.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['https://catalog.example.com']"
HTTP_CLIENT_CLIENTS="dict:{'catalog': {'base_url': 'https://catalog.example.com'}}"
```

Solo si falta un `config/http_client.py` editable y el proyecto necesita uno, puedes usar el generador opcional:

```shell
uv run orionis bootstrap:config http_client
```

La lista de orígenes empieza vacía. `allowed_origins` autoriza un origen HTTP o HTTPS normalizado; `clients` asigna el nombre `catalog` a una URL base en ese origen. Los ejemplos utilizan HTTPS. El perfil puede incluir un prefijo como `/v2`; mantén las fixtures y rutas del proveedor coherentes con ese prefijo. La configuración no convierte el dominio de ejemplo en un proveedor real. Aplica los cambios deliberados mediante el flujo actual de recarga y [configuración compilada](/es/application/paths-and-caching) de la aplicación. [Perfiles, puertos y límites](/es/http-client/configuration)

## Ejecutar la primera petición sin una cuenta del proveedor

Esta comprobación opcional utiliza el runner de la aplicación existente y el perfil de ejemplo `catalog` ya configurado. Guárdala en `tests/test_http_client.py` solo si ese nombre está libre y adapta la importación si añadiste la función a otro servicio. Entrega la respuesta del catálogo sin acceder a la red; se siguen aplicando la autorización del destino y los límites. Un método o una URL preparada distintos no coinciden con la fixture.

```python
from app.services.catalog_lookup import fetch_product
from orionis.support.facades import Http
from orionis.test import TestCase


class TestCatalog(TestCase):
    """Verify the catalog service without making a network call."""

    async def testFetchProduct(self) -> None:
        """Read the configured product through a strict fixture.

        Returns
        -------
        None
            Confirm the response document and the recorded request count.
        """
        url = "https://catalog.example.com/products/42"
        document = {"data": {"id": 42, "name": "Desk lamp"}}
        fixtures = {("GET", url): Http.response(document)}
        async with Http.fake(fixtures) as fake:
            product = await fetch_product(42)
            # Use the assertion API provided by Orionis TestCase.
            self.assertEqual(product, document)  # noqa: PT009
            fake.assertSentCount(1)
```

```shell
uv run orionis tests --start-dir tests --file-pattern test_http_client.py --no-panel
```

El resultado esperado es **una prueba aprobada**. Si el runner descubre cero pruebas, comprueba los nombres del archivo y del método. Ante `HttpConfigurationException`, revisa que el perfil exista. Ante `HttpDestinationException`, comprueba el origen configurado y que la ruta del cliente comience con `/`. [Probar otros escenarios](/es/http-client/testing)

## Usar el cliente en la aplicación

- [Integración en la aplicación](/es/http-client/integrations) — utiliza el mismo servicio desde un controlador, con integraciones opcionales de consola y colas.
- [Concurrencia y ciclo de vida](/es/http-client/runtime) — limita las llamadas simultáneas y su duración, gestiona cancelaciones y cierra los recursos.
- [Recetas de integración](/es/http-client/recipes) — recorre páginas, usa ETags, sube archivos pequeños o gestiona límites de frecuencia.

La referencia de la API reúne las firmas exactas, los tipos aceptados y los valores de retorno. [IHttpManager](https://api.orionis-framework.com/orionis.http.client.contracts.IHttpManager.html) · [PendingRequest](https://api.orionis-framework.com/orionis.http.client.PendingRequest.html) · [ClientResponse](https://api.orionis-framework.com/orionis.http.client.ClientResponse.html)

Consulta la [referencia consolidada del cliente](/es/http-client/reference) para conocer la configuración, las respuestas y las excepciones actuales.
