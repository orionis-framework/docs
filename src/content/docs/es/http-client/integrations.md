---
title: "Integrar el cliente HTTP en la aplicación"
description: "Reutiliza la misma consulta a un catálogo desde un controlador, un comando Reactor, un trabajo en cola y un script con su propio ciclo de vida."
editUrl: true
lastUpdated: false
---

Utiliza el cliente desde un servicio y controlador de tu aplicación Orionis existente. `IHttpManager` también se inyecta en sus comandos y workers de colas; esas entradas opcionales aparecen después del ejemplo HTTP. Conserva las anotaciones inyectables disponibles en tiempo de ejecución. La fachada `Http` de la [primera petición](/es/http-client) resuelve el mismo manager. Una función de servicio ofrece a todos los consumidores la misma interpretación de un producto inexistente.

Si necesitas el objeto que gestiona los clientes en una aplicación ya iniciada, importa `Http` con `from orionis.support.facades import Http` y usa `await Http.resolve()`. Obtendrás la misma instancia que con `await app.make(IHttpManager)`. En un método con inyección ya la tienes en el argumento `http`.

## Define el contrato con el proveedor en un solo lugar

Reutiliza el perfil y servicio del catálogo existentes. Añade la función siguiente a ese servicio o guárdala en `app/services/catalog.py` si la ruta está libre. Solo si falta la integración o el paquete, incorpora el [perfil](/es/http-client/configuration) o `app/services/__init__.py` correspondiente. Añadir código de servicio no requiere por sí mismo una cuenta del proveedor, migraciones de base de datos ni otro arranque del servidor. Este contrato devuelve `200` con `{"data":{"name":"Desk lamp"}}` o `404` si falta el producto.

```python
from http import HTTPStatus

# Keep injectable annotations available to Orionis at runtime.
from orionis.http.client import IHttpManager


class CatalogContractError(ValueError):
    """Report an unexpected response from the remote catalog."""


async def product_name(http: IHttpManager, product_id: int) -> str | None:
    """Read a product name while distinguishing a missing product.

    Parameters
    ----------
    http : IHttpManager
        Application-managed outbound HTTP client.
    product_id : int
        Identifier understood by the remote catalog.

    Returns
    -------
    str | None
        Product name, or None when the provider responds with 404.

    Raises
    ------
    CatalogContractError
        If a non-error response violates the expected provider contract.
    """
    result = await http.client("catalog").acceptJson().get(f"/products/{product_id}")
    if result.status() == HTTPStatus.NOT_FOUND:
        return None
    result.throw()
    if not result.ok():
        message = "Expected 200 from the catalog"
        raise CatalogContractError(message)
    name = result.json("data.name", default=None)
    if not isinstance(name, str):
        message = "Expected a product name"
        raise CatalogContractError(message)
    return name
```

En este catálogo, `404` tiene un significado de negocio. Los demás estados 4xx/5xx elevan una excepción. Una redirección, un estado de éxito inesperado o un documento sin un nombre válido indican que la respuesta incumple el contrato. Al tratar esos casos en el servicio, los cuatro consumidores comparten el mismo criterio.

## Expón un producto desde un controlador

Añade esta acción a un controlador existente o guarda la clase en `app/http/controllers/catalog_controller.py` si la ruta está libre. Adapta la importación del servicio a su ubicación real. Orionis obtiene el entero de la URL entrante e inyecta `IHttpManager`. El resultado saliente pertenece al catálogo: crea una respuesta de servidor independiente con los campos que promete tu API.

```python
from http import HTTPStatus

from app.services.catalog import CatalogContractError, product_name
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
# Keep the action's injectable annotation available at runtime.
from orionis.http.client import IHttpManager
from orionis.http.client.exceptions import (
    HttpCapacityException,
    HttpDecodeException,
    HttpSizeLimitException,
    HttpStatusException,
    HttpTimeoutException,
    HttpTransportException,
)


class CatalogController(BaseController):
    """Expose selected catalog fields through the existing application."""

    async def show(self, product_id: int, http: IHttpManager) -> JSONResponse:
        """Read a catalog product and translate expected integration failures.

        Parameters
        ----------
        product_id : int
            Product identifier converted from the route parameter.
        http : IHttpManager
            Outbound client supplied by the application container.

        Returns
        -------
        JSONResponse
            Product data or the controller's public error representation.
        """
        try:
            name = await product_name(http, product_id)
        except HttpTimeoutException:
            return response.json(
                {"error": "catalog_timeout"}, status_code=HTTPStatus.GATEWAY_TIMEOUT,
            )
        except HttpCapacityException:
            return response.json(
                {"error": "catalog_busy"}, status_code=HTTPStatus.SERVICE_UNAVAILABLE,
            )
        except (
            CatalogContractError,
            HttpDecodeException,
            HttpSizeLimitException,
            HttpStatusException,
            HttpTransportException,
        ):
            return response.json(
                {"error": "catalog_unavailable"}, status_code=HTTPStatus.BAD_GATEWAY,
            )
        if name is None:
            return response.json(
                {"error": "product_not_found"}, status_code=HTTPStatus.NOT_FOUND,
            )
        return response.json({"id": product_id, "name": name})
```

Añade una ruta sin colisiones al archivo de rutas API ya registrado por la aplicación, normalmente `routes/api.py`, adaptando la importación del controlador. La declaración es literal: el loader no añade el prefijo `/api`. Conserva los grupos, middleware y autenticación actuales; considera sus prefijos al elegir la URL.

```python
from app.http.controllers.catalog_controller import CatalogController
from orionis.support.facades import Route

Route.get("/catalog/{product_id:int}", [CatalogController, "show"])
```

Para una comprobación real opcional, utiliza el servidor y origen actuales de la aplicación, añade la ruta registrada y los prefijos de sus grupos, y autentícate como exija el middleware. Con un proveedor real configurado y el documento de ejemplo, `/catalog/42` devuelve `{"id":42,"name":"Desk lamp"}`. No arranques otro servidor para esta guía. Los estados `502`, `503` y `504` representan la política pública de este controlador. Los errores de configuración/destino siguen siendo fallos de configuración de la aplicación y la cancelación se propaga. [Controladores HTTP](/es/http/controllers)

## Ejecuta una comprobación desde la terminal

Si necesitas comprobarlo desde la terminal, añade esta clase al directorio de descubrimiento de comandos del proyecto; por ejemplo, `app/console/commands/catalog_check_command.py` si la ruta está libre. El runtime del comando proporciona la dependencia de `handle()`. La comprobación opcional reutiliza el servicio y no es un requisito del controlador.

```python
from app.services.catalog import product_name
from orionis.console.base import BaseCommand
# Keep the command's injectable annotation available at runtime.
from orionis.http.client import IHttpManager


class CatalogCheckCommand(BaseCommand):
    """Check the existing catalog integration from the application CLI."""

    signature: str = "catalog:check"
    description: str = "Check that the catalog can return product 42."

    async def handle(self, http: IHttpManager) -> int:
        """Print the selected product name using the configured integration.

        Parameters
        ----------
        http : IHttpManager
            Outbound client supplied by the application container.

        Returns
        -------
        int
            Zero for an existing product, or one for a missing product.
        """
        name = await product_name(http, 42)
        if name is None:
            self.error("Product 42 was not found.")
            return 1
        self.info(name)
        return 0
```

```shell
uv run orionis catalog:check
```

Si el proveedor encuentra el producto, el comando imprime su nombre y termina con código `0`. Si el producto falta, imprime el mensaje y devuelve `1`. Los fallos de transporte o del proveedor llegan al manejador de errores del comando. El CLI de la aplicación se encarga del arranque y del cierre. [Crear un comando](/es/console/creating-commands)

## Consulta la API desde un trabajo en cola

Si esta operación pertenece al flujo de colas existente, añade el trabajo en una ruta disponible como `app/jobs/save_product_name_job.py`. Solo el identificador del producto pertenece al mensaje. Utiliza un disco ya configurado; este ejemplo lo llama `local`. El worker carga su propia configuración y resuelve los servicios HTTP y de almacenamiento al ejecutar el trabajo.

```python
from app.services.catalog import product_name
# Keep the job's injectable annotations available at runtime.
from orionis.http.client import IHttpManager
from orionis.queues import BaseJob
from orionis.storage.contracts.manager import IStorageManager


class SaveProductNameJob(BaseJob):
    """Save a catalog product name through the configured storage disk."""

    __slots__ = ("product_id",)
    product_id: int

    def __init__(self, product_id: int) -> None:
        """Store the serializable product identifier.

        Parameters
        ----------
        product_id : int
            Identifier understood by the remote catalog.

        Returns
        -------
        None
            Retain only the identifier in the queued job.
        """
        self.product_id = product_id

    async def handle(self, http: IHttpManager, storage: IStorageManager) -> None:
        """Fetch the product and save its name when it exists.

        Parameters
        ----------
        http : IHttpManager
            Outbound HTTP client resolved by the worker.
        storage : IStorageManager
            Storage manager resolved by the worker.

        Returns
        -------
        None
            Update the application-owned catalog file when a name is available.
        """
        name = await product_name(http, self.product_id)
        if name is not None:
            await storage.disk("local").put(f"catalog/{self.product_id}.txt", name)
```

Envía el trabajo desde un comando o controlador asíncrono que ya haya arrancado. Orionis devuelve un identificador de trabajo. Si existe el producto `42`, el worker guardará su nombre en `catalog/42.txt` del disco `local`.

```python
from app.jobs.save_product_name_job import SaveProductNameJob
from orionis.support.facades import Queue


async def queue_product(product_id: int) -> str:
    """Submit a catalog lookup through the application's configured queue.

    Parameters
    ----------
    product_id : int
        Identifier to serialize into the queued job.

    Returns
    -------
    str
        Identifier assigned by the queue manager.
    """
    return await Queue.dispatch(SaveProductNameJob(product_id))
```

Con la conexión de cola `sync`, el trabajo se ejecuta durante el envío. Con una cola persistente existente, utiliza su worker actual. Solo si incorporas ese backend por primera vez, completa su preparación condicional en [trabajos y despacho](/es/queues/jobs-and-dispatch). Este trabajo lee el catálogo y sobrescribe un archivo conocido. Si en su lugar vas a escribir en una API remota, ten en cuenta los reintentos del worker y las entregas duplicadas. [Escrituras y reintentos](/es/http-client/recipes)

## Gestiona el ciclo de vida en un script independiente

Los controladores, servicios, comandos y trabajos en cola ya se ejecutan bajo el runtime de su aplicación. No importes `bootstrap.app`, no llames a `boot()`/`aclose()` ni crees un bucle de eventos desde esos componentes. Para una comprobación local repetible, utiliza el comando opcional `catalog:check` anterior o las [pruebas nativas con respuestas simuladas](/es/http-client/testing).

Un host realmente independiente que integre Orionis tiene un contrato de ciclo de vida separado, con arranque y cierre final en el bucle propietario. Esa integración no es un requisito de estos ejemplos: consulta el [ciclo de vida de la aplicación](/es/application/lifecycle) y la [gestión de conexiones](/es/http-client/runtime).

Solo un script independiente que administra el ciclo de vida de la aplicación debe iniciarla y cerrarla. Aquí verifica que ambos accesos resuelven el mismo gestor.

```python
from orionis.http.client import IHttpManager
from orionis.support.facades import Http

async def check_manager(app):
    await app.boot()
    try:
        manager = await app.make(IHttpManager)
        assert await Http.resolve() is manager
    finally:
        await app.aclose()
```
