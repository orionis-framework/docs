---
title: "Enviar peticiones"
description: "Elige entre GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS y QUERY. Copia una petición de ejemplo y comprueba qué devuelve cada operación."
editUrl: true
lastUpdated: false
---

Una petición necesita un método HTTP, un destino y, cuando la operación lo requiere, datos. Por ejemplo, para leer un producto de un catálogo se usa `GET /products/42`; para crear uno se usa `POST /products` con los datos del producto.

Estas funciones pertenecen a los servicios o controladores de tu aplicación existente. Usa su integración configurada; `catalog` y `https://catalog.example.com` son nombres ilustrativos de la [primera petición](/es/http-client). Adapta nombres y rutas sin sustituir su entorno, lock de dependencias ni configuración. Para el dominio de ejemplo, usa una comprobación simulada opcional. Copia la función del método que necesitas y llámala con `await` desde un controlador, comando o prueba de Orionis. Por ejemplo, `products = await list_products()` ejecuta la función de GET.

`throw()` lanza `HttpStatusException` en respuestas 4xx y 5xx. Los estados y documentos de éxito que se muestran a continuación corresponden al catálogo de ejemplo. Para cambiar el destino, autenticar una llamada, agregar cabeceras o enviar formularios y archivos pequeños, sigue la guía de [datos de la petición](/es/http-client/request-data). Para decidir qué hacer con un error o una redirección, consulta [Respuestas y errores](/es/http-client/responses).

## GET

Lee una página del catálogo. Usa `params=` para los filtros, el orden o la página que acepta el proveedor. Si necesitas un solo producto, usa su ruta `/products/42`.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def list_products() -> object:
    """Read one filtered page from the configured catalog.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    result = await Http.client("catalog").get("/products", params={"page": "2"})
    return result.throw().json("data")
```

Esta llamada envía `GET /products?page=2` sin cuerpo. Si el catálogo responde `200` con `{"data":[{"id":42,"name":"Notebook"}]}`, la función devuelve la lista `[{"id":42,"name":"Notebook"}]`.

## POST

Crea un producto en la colección. Pasa el documento con `json=` para que Orionis lo codifique y envíe `Content-Type: application/json`.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def create_product() -> object:
    """Create a catalog product using a JSON document.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    result = await Http.client("catalog").post(
        "/products", json={"sku": "NB-42", "name": "Notebook", "stock": 8},
    )
    return result.throw().json("data.id")
```

`POST /products` entrega en el cuerpo los tres campos. Si la API responde `201 Created` con `{"data":{"id":42}}`, la función devuelve `42`. Algunas APIs indican la nueva URL en la cabecera `Location`; puedes leerla con `result.header("Location")`.

## PUT

Reemplaza la representación del producto `42`. En esta API debes enviar todos los campos editables, incluidos los que quieres conservar.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def replace_product() -> object:
    """Replace the catalog product representation.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    product = {"sku": "NB-42", "name": "Large notebook", "stock": 12}
    result = await Http.client("catalog").put("/products/42", json=product)
    return result.throw().json("data.name")
```

`PUT /products/42` envía el documento completo. Con un `200` y `{"data":{"id":42,"name":"Large notebook"}}` en la respuesta, obtendrás `"Large notebook"`. Si tu proveedor confirma el reemplazo con `204`, lee `result.throw().status()`; ese estado no lleva cuerpo.

## PATCH

Actualiza únicamente las existencias. Este catálogo acepta el formato JSON Merge Patch; usa el tipo de contenido y la estructura que documente tu proveedor.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def update_stock() -> object:
    """Update stock through the provider's merge-patch endpoint.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    result = await Http.client("catalog").patch(
        "/products/42",
        json={"stock": 5},
        headers={"Content-Type": "application/merge-patch+json"},
    )
    return result.throw().json("data.stock")
```

`PATCH /products/42` envía `{"stock":5}`. El proveedor conserva los demás campos. Si responde `200` con `{"data":{"stock":5}}`, obtendrás el entero `5`.

## DELETE

Elimina el producto identificado en la ruta. El contrato del catálogo solo requiere el identificador para esta operación.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def delete_product() -> int:
    """Delete the product and return its HTTP status.

    Returns
    -------
    int
    HTTP status returned after rejecting error responses.
    """
    result = await Http.client("catalog").delete("/products/42")
    return result.throw().status()
```

`DELETE /products/42` se envía sin cuerpo. En este catálogo, `204 No Content` confirma la eliminación y la función devuelve `204`. Si tu aplicación debe tratar un `404` como «ya estaba eliminado», comprueba `result.status() == 404` antes de llamar a `throw()`.

## HEAD

Consulta metadatos del producto sin descargar su representación. Una etiqueta `ETag` permite al consumidor identificar una versión del contenido si el servidor la proporciona.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def product_etag() -> str | None:
    """Read the product version without downloading its body.

    Returns
    -------
    str | None
    First matching header value, or None when absent.
    """
    result = await Http.client("catalog").head("/products/42")
    return result.throw().header("ETag")
```

`HEAD /products/42` no envía cuerpo. Ante un `200` con `ETag: "v3"`, la función devuelve la etiqueta con las comillas incluidas. `header("ETag")` devuelve `None` si falta la cabecera. Para HEAD, consulta las cabeceras y el estado; `body()` devuelve `b""`.

Una respuesta HEAD permite al servicio inspeccionar los metadatos sin leer contenido.

```python
async def check_head():
    result = await Http.client("catalog").head("/products/42")
    assert result.body() == b""
```

## OPTIONS

Consulta qué operaciones permite el servidor sobre un producto. Por ejemplo, una herramienta de administración puede leer `Allow` para saber si el recurso admite modificaciones.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def product_capabilities() -> str | None:
    """Read the operations advertised by the catalog.

    Returns
    -------
    str | None
    First matching header value, or None when absent.
    """
    result = await Http.client("catalog").options("/products/42")
    return result.throw().header("Allow")
```

Si `OPTIONS /products/42` devuelve `204` y `Allow: GET, HEAD, PUT, PATCH, DELETE, OPTIONS`, la función devuelve esa lista de métodos como una cadena. Si el servidor omite la cabecera, obtendrás `None`. Consulta entonces el contrato del proveedor para conocer las operaciones disponibles.

Lee en el servicio todos los formatos anunciados para QUERY.

```python
async def query_formats():
    result = await Http.client("catalog").options("/products")
    return result.headerValues("Accept-Query")
```

## QUERY

Busca con un documento en el cuerpo cuando el proveedor admita el verbo HTTP `QUERY`. Orionis requiere un cuerpo explícito. `params=` añade parámetros a la URL y puede combinarse con `json=`, `data=` o `content=`. Con bytes en `content=`, especifica un `Content-Type` concreto que acepte el servidor. Si el proveedor anuncia los formatos de búsqueda con la cabecera opcional `Accept-Query`, puedes leerlos con `result.headerValues("Accept-Query")`.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def search_products() -> object:
    """Search the catalog with an explicit QUERY body.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    result = await Http.client("catalog").query(
        "/products", params={"page": "2"}, json={"available": True},
    )
    return result.throw().json("data")
```

La llamada envía `QUERY /products?page=2` con `{"available":true}` como cuerpo JSON. Un `200` con `{"data":[42,43]}` devuelve `[42, 43]`. Si el servidor responde `405`, revisa si esa ruta admite `QUERY`; para `415`, comprueba el tipo de contenido. Para probar este envío, registra el método `QUERY` y la URL final en la respuesta simulada. [Pruebas del cliente](/es/http-client/testing)

## send

Usa `send(method, url, **options)` cuando tu código selecciona el verbo en tiempo de ejecución. Acepta los ocho métodos de esta guía y las mismas opciones de envío.

```python
"""Use the existing application's configured outbound HTTP integration."""

from orionis.support.facades.http import Http


async def inspect_product(*, metadata_only: bool = False) -> object:
    """Read product metadata or its current name.

    Parameters
    ----------
    metadata_only : bool
    Whether to request metadata instead of the product document.

    Returns
    -------
    object
    Decoded provider value; preserve the integration's response contract.
    """
    method = "HEAD" if metadata_only else "GET"
    result = await Http.client("catalog").send(method, "/products/42")
    result.throw()
    if metadata_only:
        return result.header("ETag")
    return result.json("data.name")
```

`await inspect_product()` envía `GET /products/42` y lee el nombre de un documento como `{"data":{"name":"Notebook"}}`. `await inspect_product(metadata_only=True)` envía `HEAD` a la misma ruta y devuelve la etiqueta anunciada. En ambos casos se realiza un intento.
