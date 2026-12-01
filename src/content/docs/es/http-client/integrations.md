---
title: "Integrar el cliente HTTP en la aplicación"
description: "Reutiliza la misma consulta a un catálogo desde un controlador, un comando Reactor, un trabajo en cola y un script con su propio ciclo de vida."
editUrl: true
lastUpdated: false
---

HTTP, Reactor y los workers de colas tienen acceso al mismo contrato `IHttpManager`. Cuando declaras ese tipo en una acción, un comando o un trabajo, Orionis le entrega el servicio que necesita. La fachada `Http` que usamos en la [primera petición](/es/http-client) resuelve ese mismo servicio. Los ejemplos comparten una función para que todos interpreten igual un producto inexistente.

Si necesitas el objeto que gestiona los clientes en una aplicación ya iniciada, importa `Http` con `from orionis.support.facades import Http` y usa `await Http.resolve()`. Obtendrás la misma instancia que con `await app.make(IHttpManager)`. En un método con inyección ya la tienes en el argumento `http`.

## Define el contrato con el proveedor en un solo lugar

Configura el perfil `catalog` como indica el capítulo de [configuración](/es/http-client/configuration). Crea `app/services/catalog.py` y asegúrate de que `app/services` sea un paquete importable (basta un archivo `__init__.py` vacío). El proveedor del ejemplo devuelve `200` con `{"data":{"name":"Desk lamp"}}` o `404` si el producto no existe.

```python
from orionis.http.client.contracts import IHttpManager


class CatalogContractError(ValueError):
    pass


async def product_name(http: IHttpManager, product_id: int) -> str | None:
    result = await http.client("catalog").acceptJson().get(f"/products/{product_id}")
    if result.status() == 404:
        return None
    result.throw()
    if not result.ok():
        raise CatalogContractError("Expected 200 from the catalog")
    name = result.json("data.name", default=None)
    if not isinstance(name, str):
        raise CatalogContractError("Expected a product name")
    return name
```

En este catálogo, `404` tiene un significado de negocio. Los demás estados 4xx/5xx elevan una excepción. Una redirección, un estado de éxito inesperado o un documento sin un nombre válido indican que la respuesta incumple el contrato. Al tratar esos casos en el servicio, los cuatro consumidores comparten el mismo criterio.

## Expón un producto desde un controlador

Guarda el ejemplo en `app/http/controllers/catalog_controller.py`. Orionis obtiene el entero de la URL entrante e inyecta `IHttpManager`. El resultado de la llamada saliente pertenece al catálogo. Construye una respuesta JSON para tu propia API y entrega solo los campos que esta promete.

```python
from app.services.catalog import CatalogContractError, product_name
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
from orionis.http.client.contracts import IHttpManager
from orionis.http.client.exceptions import (
    HttpCapacityException, HttpDecodeException, HttpSizeLimitException,
    HttpStatusException, HttpTimeoutException, HttpTransportException,
)


class CatalogController(BaseController):
    async def show(self, product_id: int, http: IHttpManager) -> JSONResponse:
        try:
            name = await product_name(http, product_id)
        except HttpTimeoutException:
            return response.json({"error": "catalog_timeout"}, status_code=504)
        except HttpCapacityException:
            return response.json({"error": "catalog_busy"}, status_code=503)
        except (
            CatalogContractError, HttpDecodeException, HttpSizeLimitException,
            HttpStatusException, HttpTransportException,
        ):
            return response.json({"error": "catalog_unavailable"}, status_code=502)
        if name is None:
            return response.json({"error": "product_not_found"}, status_code=404)
        return response.json({"id": product_id, "name": name})
```

Añade esta declaración al archivo de rutas registrado como `api` en `bootstrap/app.py`, normalmente `routes/api.py`. Para obtener la URL exacta del ejemplo, colócala fuera de los grupos de rutas existentes.

```python
from app.http.controllers.catalog_controller import CatalogController
from orionis.support.facades import Route

Route.get("/catalog/{product_id:int}", [CatalogController, "show"])
```

Con el proveedor real configurado, inicia `uv run python -B reactor serve` y abre `/catalog/42` en la dirección que indique la terminal. Para el documento de ejemplo, la ruta devuelve `{"id":42,"name":"Desk lamp"}`. Los estados `502`, `503` y `504` son decisiones de este controlador sobre qué comunicarle al consumidor. [Controladores HTTP](/es/http/controllers)

## Ejecuta una comprobación desde la terminal

Guarda la clase en `app/console/commands/catalog_check_command.py`. Reactor descubre el comando y le entrega la dependencia declarada en `handle()`.

```python
from app.services.catalog import product_name
from orionis.console.base import BaseCommand
from orionis.http.client.contracts import IHttpManager


class CatalogCheckCommand(BaseCommand):
    signature = "catalog:check"
    description = "Check that the catalog can return product 42."

    async def handle(self, http: IHttpManager) -> int:
        name = await product_name(http, 42)
        if name is None:
            self.error("Product 42 was not found.")
            return 1
        self.info(name)
        return 0
```

```shell
uv run python -B reactor catalog:check
```

Si el proveedor encuentra el producto, el comando imprime su nombre y termina con código `0`. Si el producto falta, imprime el mensaje y devuelve `1`. Los fallos de transporte o del proveedor llegan al manejador de errores del comando. El proceso de Reactor se encarga del arranque y del cierre. [Crear un comando](/es/console/creating-commands)

## Consulta la API desde un trabajo en cola

Guarda `app/jobs/save_product_name_job.py`. En el mensaje de la cola basta con enviar el identificador del producto. El worker carga su propia configuración y resuelve los servicios HTTP y de almacenamiento al ejecutar el trabajo.

```python
from app.services.catalog import product_name
from orionis.http.client.contracts import IHttpManager
from orionis.queues import BaseJob
from orionis.storage.contracts.manager import IStorageManager


class SaveProductNameJob(BaseJob):
    __slots__ = ("product_id",)
    product_id: int

    def __init__(self, product_id: int) -> None:
        self.product_id = product_id

    async def handle(self, http: IHttpManager, storage: IStorageManager) -> None:
        name = await product_name(http, self.product_id)
        if name is not None:
            await storage.disk("local").put(f"catalog/{self.product_id}.txt", name)
```

Envía el trabajo desde un comando o controlador asíncrono que ya haya arrancado. Orionis devuelve un identificador de trabajo. Si existe el producto `42`, el worker guardará su nombre en `catalog/42.txt` del disco `local`.

```python
from app.jobs.save_product_name_job import SaveProductNameJob
from orionis.support.facades import Queue


async def queue_product(product_id: int) -> str:
    return await Queue.dispatch(SaveProductNameJob(product_id))
```

Con la conexión de cola `sync`, el trabajo se ejecuta durante el envío. Con una cola de base de datos configurada, ejecuta sus migraciones e inicia el worker como se explica en [trabajos y despacho](/es/queues/jobs-and-dispatch). Este trabajo lee el catálogo y sobrescribe un archivo conocido. Si en su lugar vas a escribir en una API remota, ten en cuenta los reintentos del worker y las entregas duplicadas. [Escrituras y reintentos](/es/http-client/recipes)

## Gestiona el ciclo de vida en un script independiente

Guarda `check_catalog.py` en la raíz del proyecto. Un proceso de Python independiente llama a `boot()` antes de resolver servicios y a `aclose()` al terminar, dentro del mismo bucle de eventos. En controladores, comandos y trabajos esa responsabilidad ya le corresponde al framework.

```python
import asyncio

from app.services.catalog import product_name
from bootstrap.app import app
from orionis.http.client.contracts import IHttpManager


async def main() -> None:
    await app.boot()
    try:
        http = await app.make(IHttpManager)
        print(await product_name(http, 42))
    finally:
        await app.aclose()


if __name__ == "__main__":
    asyncio.run(main())
```

```shell
uv run python check_catalog.py
```

El script imprime el nombre o `None` si el producto no existe. Para una comprobación local reproducible, conserva el dominio de ejemplo y usa [respuestas simuladas](/es/http-client/testing). Para una consulta real, configura el origen de tu proveedor. [Conexiones y cierre de la aplicación](/es/http-client/runtime)
