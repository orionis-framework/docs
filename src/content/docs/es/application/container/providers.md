---
title: "Proveedores de servicios"
description: "Crea proveedores, registra servicios y coordina su inicialización inmediata o diferida con la aplicación."
editUrl: true
lastUpdated: false
---

Un proveedor de servicios conecta un componente con la **aplicación actual**. Su `register()` síncrono declara bindings; su `boot()` asíncrono los prepara antes de ejecutar los consumidores. `self.app` es el contenedor de la aplicación y permite consultar configuración mediante `self.app.config(...)`.

Usa Python 3.14 o posterior y el entorno de Orionis del proyecto. Lee primero `AGENTS.md`, `bootstrap/app.py` y la ruta de proveedores registrada. Ejecuta los comandos desde la raíz del proyecto; la CLI administra el inicio y el cierre. Lee valores de entorno en [archivos de configuración](/es/environment).

## Crear un proveedor

```shell
uv run --no-sync orionis make:provider docs_catalog
```

El generador crea `app/providers/docs_catalog_provider.py` con `DocsCatalogProvider`.

<a id="provider-generator"></a>

| Entrada | Comportamiento |
| --- | --- |
| `name` | Obligatorio; los guiones bajos conservan los límites entre palabras. Acepta subdirectorios relativos. |
| `--deferred` | Es falso por defecto; añade `DeferrableProvider` y un `provides()` inicialmente vacío. |
| `-h`, `--help` | Muestran la ayuda del comando. |

Crea los directorios intermedios. Rechaza rutas absolutas, `..` y nombres de módulo Python inválidos. Conserva los archivos existentes; no existe `--force`. Por ejemplo, usa `product_catalog` para `ProductCatalogProvider`; `ProductCatalog` produce `productcatalog_provider.py`.

<a id="provider-service-provider"></a>
<a id="provider-construction"></a>

## Responsabilidad de cada hook

`ServiceProvider(app: IApplication)` guarda `self.app`. Conserva el constructor heredado. Los proveedores inmediatos se construyen directamente con esa aplicación; no reciben inyección de dependencias obligatorias adicionales en el constructor. Los hooks no reciben argumentos inyectados: resuelve dependencias explícitamente con `await self.app.make(...)` dentro de `boot()`.

<a id="provider-register"></a>

### `register()`: declarar servicios

Declara `def register(self) -> None`. Usa `singleton`, `transient`, `scoped` o `instance` según la [duración requerida](/es/application/container/bindings-and-invocation). El cargador llama este método de forma síncrona; un `async def register()` produciría una corrutina sin esperar.

Para probar el método de forma aislada, usa una aplicación de prueba donde el proveedor aún no esté registrado. Durante el uso normal, Orionis lo invoca.

```python
from app.providers.docs_catalog_provider import DocsCatalogProvider


def check_registration(app):
    provider = DocsCatalogProvider(app)
    provider.register()
    return provider
```

```python
def register_existing(app, contract, service):
    app.instance(contract, service)
```

<a id="provider-boot"></a>

### `boot()`: inicializar servicios registrados

Declara `async def boot(self) -> None` para trabajo que necesita `await`. Los hooks asíncronos inmediatos se ejecutan después de completar el registro inmediato. El inicio de CLI y HTTP los espera antes de ejecutar los handlers. `app.create()` por sí solo establece `isCreated` y su alias de compatibilidad `isBooted` en verdadero; **no** garantiza que estos hooks hayan terminado. `areProvidersBooted` indica que finalizaron los hooks inmediatos, no que se activaron todos los proveedores diferidos ni que HTTP esté listo.

Un host que administra la integración de la aplicación puede esperar `app.boot()` para iniciar proveedores. Los comandos siguientes ya reciben una aplicación preparada. No invoques el inicio de la aplicación recursivamente desde un hook. Un `boot()` síncrono se llama de inmediato durante el recorrido de registro y puede ejecutarse antes de que otros proveedores registren sus servicios; no se espera una corrutina devuelta desde ese hook síncrono.

Para probar el método de forma aislada, usa una aplicación de prueba donde el proveedor aún no esté registrado. Durante el uso normal, Orionis lo invoca.

```python
from app.providers.docs_catalog_provider import DocsCatalogProvider


async def check_boot(provider: DocsCatalogProvider):
    await provider.boot()
    return provider.app.config("app.name")
```

```python
from app.services.provider_catalog import ProviderCatalog


async def build_catalog(app):
    return await app.build(ProviderCatalog)
```

## Ejemplo completo: contrato, implementación y consumidor

Guarda este módulo completo en `app/services/provider_catalog.py`. No necesita base de datos ni conexión de red. `prepare()` representa la inicialización asíncrona y `names()` rechaza deliberadamente el uso prematuro.

```python
"""Define catalogs and state for the provider examples."""

import asyncio
from abc import ABC, abstractmethod


class IProviderCatalog(ABC):
    """Describe the catalog consumed by application commands."""

    ready: bool

    @abstractmethod
    async def prepare(self) -> None:
        """Prepare the catalog for its consumers.

        Returns
        -------
        None
            Prepare the catalog for its consumers.
        """

    @abstractmethod
    def names(self) -> list[str]:
        """Return the available product names.

        Returns
        -------
        list[str]
            Available names after preparation.
        """
        raise NotImplementedError

    @abstractmethod
    async def summary(self) -> dict[str, int]:
        """Return the product count.

        Returns
        -------
        dict[str, int]
            Product count after preparation.
        """
        raise NotImplementedError


class ProviderCatalog(IProviderCatalog):
    """Prepare an in-memory catalog without external services."""

    def __init__(self) -> None:
        """Initialize an unprepared catalog.

        Returns
        -------
        None
            Store the initial service state.
        """
        self.ready = False

    async def prepare(self) -> None:
        """Prepare the catalog before its consumers run.

        Returns
        -------
        None
            Prepare the catalog for its consumers.
        """
        await asyncio.sleep(0)
        self.ready = True

    def names(self) -> list[str]:
        """Return product names after provider startup.

        Returns
        -------
        list[str]
            Available product names.

        Raises
        ------
        RuntimeError
            If provider startup has not completed.
        """
        if not self.ready:
            message = "Catalog is not ready"
            raise RuntimeError(message)
        return ["book", "lamp"]

    async def summary(self) -> dict[str, int]:
        """Count the prepared products.

        Returns
        -------
        dict[str, int]
            Product count.
        """
        return {"products": len(self.names())}


class IDeferredCatalog(IProviderCatalog):
    """Identify the separately registered deferred catalog."""


class DeferredCatalog(ProviderCatalog, IDeferredCatalog):
    """Implement the deferred catalog with the same preparation."""


class ProviderOperation:
    """Store state belonging to one command scope."""

    def __init__(self) -> None:
        """Initialize the operation label.

        Returns
        -------
        None
            Store the initial service state.
        """
        self.label = "provider-command"
```

Reemplaza el archivo generado `app/providers/docs_catalog_provider.py` con:

```python
"""Register and prepare the application catalog."""

from app.services.provider_catalog import (
    IProviderCatalog,
    ProviderCatalog,
    ProviderOperation,
)
from orionis.container.providers import ServiceProvider


class DocsCatalogProvider(ServiceProvider):
    """Provide a shared catalog and command-local state."""

    def register(self) -> None:
        """Declare bindings without asynchronous work.

        Returns
        -------
        None
            Register bindings on the existing application.
        """
        self.app.singleton(
            IProviderCatalog, ProviderCatalog, alias="docs.provider.catalog",
        )
        self.app.scoped(None, ProviderOperation)

    async def boot(self) -> None:
        """Prepare the registered singleton before handlers run.

        Returns
        -------
        None
            Complete provider initialization before resolution continues.
        """
        catalog = await self.app.make(IProviderCatalog)
        await catalog.prepare()
```

`IProviderCatalog` y `"docs.provider.catalog"` resuelven el mismo singleton. `ProviderOperation` se guarda por separado en cada ámbito activo. Conserva las importaciones de los tipos inyectables durante la ejecución.

Guarda `app/console/commands/docs_provider_catalog_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Read a catalog through the existing application's CLI."""

from app.services.provider_catalog import IProviderCatalog
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class DocsProviderCatalogCommand(BaseCommand):
    """Verify provider readiness and contract injection."""

    signature: str = "docs:provider-catalog"
    description: str = "Read the provider catalog."
    timestamps: bool = False

    async def handle(self, app: IApplication, catalog: IProviderCatalog) -> int:
        """Read the prepared singleton injected by the command runtime.

        Parameters
        ----------
        app : IApplication
            Current application supplied by dependency injection.
        catalog : IProviderCatalog
            Catalog prepared by the eager provider.

        Returns
        -------
        int
            Zero after verifying the binding.
        """
        assert app.areProvidersBooted
        assert catalog is await app.make("docs.provider.catalog")
        self.writeLine(", ".join(catalog.names()))
        return 0
```

```shell
uv run --no-sync orionis docs:provider-catalog
```

Salida esperada: `book, lamp`, código de salida `0`. El comando usa el bootstrap, el descubrimiento de comandos y el inicio de proveedores existentes en la aplicación.

<a id="provider-registration"></a>

## Descubrimiento y registro en `bootstrap/app.py`

La ruta predeterminada `app_providers` es `app/providers`. El descubrimiento registra subclases concretas de `ServiceProvider` **definidas en cada módulo descubierto**; omite allí las clases importadas o reexportadas. Con esa ruta, basta guardar los módulos anteriores.

Si la aplicación usa otro directorio de proveedores, amplía su registro existente antes de su `app.create()` actual. Importa `DocsCatalogProvider` desde `app.providers.docs_catalog_provider` y añade `DocsCatalogProvider,` a los argumentos actuales de `app.withProviders(...)`. Conserva `AppServiceProvider` y todos los proveedores, rutas, middleware y registros de ciclo de vida existentes.

`withProviders(*providers: type[IServiceProvider]) -> Self` acepta clases, devuelve la aplicación y rechaza instancias o clases incompatibles con `TypeError`. Una clase inmediata se identifica por módulo y nombre; repetirla reposiciona sus metadatos en lugar de crear una entrada duplicada.

Adapta las declaraciones de `bootstrap/app.py` antes de su paso final de creación. Conserva las rutas y opciones que ya usa el proyecto.

```python
from app.providers.docs_catalog_provider import DocsCatalogProvider


def configure_catalog(app):
    app.withProviders(DocsCatalogProvider)
    return app.create()
```

<a id="provider-order"></a>

## Orden real e inicialización concurrente

La inserción de metadatos antepone los proveedores inmediatos: `withProviders(FirstProvider, SecondProvider)` coloca inicialmente `SecondProvider` primero. El descubrimiento ordena los módulos por nombre y puede reposicionar clases; los proveedores del núcleo se añaden con prioridad. La lista de argumentos registra proveedores, no es una API para ordenar dependencias.

Cada `register()` inmediato se ejecuta una vez al crear la aplicación. Los hooks asíncronos pendientes se esperan secuencialmente según el registro resultante. El inicio concurrente comparte un bloqueo. Un hook se retira solo después de terminar correctamente; un fallo o una cancelación lo deja pendiente para reintento. Diseña una inicialización que pueda repetirse y evita dependencias cíclicas de inicio.

<a id="provider-deferred"></a>

## Proveedores diferidos

Un proveedor diferido pospone su construcción, registro e inicio hasta que una clave publicada necesita resolverse. Sigue participando en el descubrimiento de metadatos. Este segundo proveedor usa claves distintas y puede coexistir con el ejemplo inmediato.

```shell
uv run --no-sync orionis make:provider docs_deferred_catalog --deferred
```

Reemplaza `app/providers/docs_deferred_catalog_provider.py` con:

```python
"""Register a catalog only when its published key is resolved."""

from app.services.provider_catalog import DeferredCatalog, IDeferredCatalog
from orionis.container.providers import DeferrableProvider, ServiceProvider


class DocsDeferredCatalogProvider(ServiceProvider, DeferrableProvider):
    """Defer the second catalog until a consumer requests it."""

    @classmethod
    def provides(cls) -> list[type | str]:
        """List every key that can activate this provider.

        Returns
        -------
        list[type | str]
            Contract and alias advertised during bootstrap.
        """
        return [IDeferredCatalog, "docs.provider.deferred"]

    def register(self) -> None:
        """Declare a binding that survives the activating command scope.

        Returns
        -------
        None
            Register bindings on the existing application.
        """
        self.app.singleton(
            IDeferredCatalog, DeferredCatalog, alias="docs.provider.deferred",
        )

    async def boot(self) -> None:
        """Prepare the catalog before external resolution returns.

        Returns
        -------
        None
            Complete provider initialization before resolution continues.
        """
        catalog = await self.app.make(IDeferredCatalog)
        await catalog.prepare()
```

Guarda `app/console/commands/docs_provider_deferred_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Exercise concurrent resolution of a deferred provider."""

import asyncio

from app.services.provider_catalog import IDeferredCatalog
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class DocsProviderDeferredCommand(BaseCommand):
    """Resolve both advertised keys through the running application."""

    signature: str = "docs:provider-deferred"
    description: str = "Resolve the deferred catalog."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Await deferred startup through independent concurrent resolvers.

        Parameters
        ----------
        app : IApplication
            Current application supplied by dependency injection.

        Returns
        -------
        int
            Zero after verifying one ready singleton.
        """
        assert app.areProvidersBooted
        before = app.bound("docs.provider.deferred")
        first, second = await asyncio.gather(
            app.make(IDeferredCatalog), app.make("docs.provider.deferred"),
        )
        assert first is second
        assert first.ready
        self.writeLine(f"bound before resolution: {before}")
        self.writeLine(", ".join(first.names()))
        return 0
```

```shell
uv run --no-sync orionis docs:provider-deferred
```

En un proceso CLI nuevo sin otros consumidores de este catálogo, la salida es `bound before resolution: False` y después `book, lamp`; código de salida `0`. `bound()` solo inspecciona bindings instalados y entradas del ámbito. No activa el proveedor. Una dependencia diferida inyectada puede activarlo antes de entrar en `handle()`; por eso este comando lo resuelve explícitamente.

<a id="provider-provides"></a>

### `provides()` y sus límites

Devuelve todas las clases y alias que lo activan en `list[type | str]`. Las clases se convierten en identificadores de módulo y clase; las cadenas no cambian. Los tipos de entrada inválidos producen `TypeError`; el método base produce `NotImplementedError`. Una lista vacía o un alias omitido no activa la carga de esa clave. El framework valida tipos, no la coincidencia con `register()`; un alias anunciado que nunca se registra termina en `ValueError`.

`provides()` se ejecuta al construir el registro, aunque el servicio nunca se use. Evita inicialización y consultas de servicios allí. Asigna cada clave diferida a un proveedor: los metadatos posteriores de la misma clave sustituyen la entrada anterior. Un binding ya presente puede satisfacer la resolución antes de activar el proveedor diferido.

```python
from app.providers.docs_deferred_catalog_provider import DocsDeferredCatalogProvider

print(DocsDeferredCatalogProvider.provides())
```

### Qué sucede en la primera resolución

1. La resolución encuentra una clave anunciada sin un binding que la satisfaga.
2. El contenedor importa y construye el proveedor mediante `build()`.
3. Llama `register()` de forma síncrona y conserva esa instancia del proveedor.
4. Espera el `boot()` asíncrono antes de entregar el servicio a un consumidor independiente.
5. Marca todo el proveedor como completo, incluidas sus claves anunciadas.

Las resoluciones concurrentes independientes de claves distintas comparten el bloqueo del proveedor y esperan su inicialización. El propio hook puede resolver servicios registrados sin esperarse a sí mismo; esos servicios aún pueden estar sin preparar **dentro del hook**. Mantén el trabajo hijo que necesita servicios preparados fuera de la cadena de inicio hasta que finalice el hook.

Si `boot()` falla o se cancela después de registrar correctamente, el consumidor falla y una resolución posterior reintenta el hook con el mismo proveedor y bindings. Un fallo de `register()` no revierte los bindings ya publicados. La activación diferida puede ocurrir dentro del ámbito de un comando o petición: `instance()` escribe entonces localmente y rechaza alias. Usa bindings de clase para servicios que deben seguir disponibles después de cerrar ese ámbito, como en el ejemplo.

<a id="provider-cache"></a>

## Proveedores y caché de arranque

Los [metadatos compilados del bootstrap](/es/application/paths-and-caching) guardan identificadores de módulo y clase de proveedores, no instancias de servicios, conexiones ni resultados de inicio. Un snapshot válido puede omitir el descubrimiento y `withProviders()` no modifica un registro compilado ya cargado. Cada proceso sigue creando sus servicios y ejecutando los hooks necesarios. Incluye los cambios de proveedores y bootstrap en las rutas de invalidación de la aplicación; usa su procedimiento habitual para reconstruir la caché después de cambiar registros.

## Errores que conviene revisar

| Síntoma | Revisión |
| --- | --- |
| Falta el proveedor | `app_providers`, clase concreta, módulo de definición y metadatos en caché. |
| Faltan argumentos en un hook | Conserva el constructor estándar y hooks sin parámetros; resuelve servicios dentro de `boot()`. |
| El catálogo no está preparado | Deja finalizar el inicio CLI/HTTP; `isBooted` solo confirma la creación. |
| La clave diferida es desconocida | Haz coincidir `provides()` con `register()`, incluidos los alias. |
| El binding ya existe | Revisa su responsable; usa `override=True` solo para una sustitución intencionada. |

Continúa con el [despacho de fachadas](/es/application/container/facades) y la [duración de los ámbitos](/es/application/container/scopes-and-concurrency).
