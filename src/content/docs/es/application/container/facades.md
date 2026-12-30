---
title: "Fachadas síncronas y asíncronas"
description: "Expón servicios del contenedor mediante fachadas, entiende su despacho sync y async y conserva el aislamiento de los scopes."
editUrl: true
lastUpdated: false
---

Una fachada reenvía llamadas de clase a un servicio de la **aplicación actual**. Su accessor selecciona el contrato o alias; el servicio conserva sus métodos y estado. La inyección declara dependencias en la firma del consumidor; una fachada accede al mismo binding sin añadir ese parámetro. Ambas respetan la duración del binding salvo que fijes explícitamente una instancia en la fachada.

Las fachadas del framework se importan desde `orionis.support.facades`. Sigue la forma de llamada documentada por cada componente: algunos proveedores del framework fijan sus servicios de proceso. Usa las reglas generales siguientes para tus propias fachadas; no desfijes fachadas del framework para experimentar.

## Crear una fachada

Completa primero el [ejemplo del catálogo con proveedor](/es/application/container/providers#ejemplo-completo-contrato-implementación-y-consumidor): aporta `app/services/provider_catalog.py` y `DocsCatalogProvider` en la aplicación existente. Conserva su bootstrap y registros. El generador de fachadas requiere nombre y accessor:

```shell
uv run --no-sync orionis make:facade docs_provider_catalog --accessor docs.provider.catalog
```

<a id="facade-generator"></a>

| Entrada | Comportamiento |
| --- | --- |
| `name` | Obligatorio; admite subdirectorios relativos y palabras separadas por guiones bajos. |
| `--accessor`, `-a` | Clave de cadena obligatoria registrada por un proveedor. |
| `--contract` | Clase de servicio cualificada opcional, como `app.services.provider_catalog.ProviderCatalog`; genera firmas tipadas de métodos, incluidos los heredados y las sobrecargas. |
| `-h`, `--help` | Muestran la ayuda. |

Crea `app/facades/docs_provider_catalog.py` y `.pyi`, que declaran `DocsProviderCatalog`. El stub permite autocompletado y análisis de tipos; no registra ni ejecuta el servicio. Sin `--contract`, añade tú las firmas de los métodos del servicio cuando sea necesario. El generador crea directorios, rechaza rutas inseguras y nunca sobrescribe archivos. Escribe primero `.py`; si crear `.pyi` produce `OSError`, `TypeError` o `ValueError`, elimina ese `.py` recién creado y propaga el fallo. Conserva los archivos existentes. No existe `--force`.

<a id="facade-accessor"></a>

## Elegir el accessor y registrar el servicio

Reemplaza `app/facades/docs_provider_catalog.py` con esta implementación completa:

```python
"""Expose the application's catalog through its registered alias."""

from orionis.container.facades import Facade


class DocsProviderCatalog(Facade):
    """Forward calls to the provider catalog."""

    @classmethod
    def getFacadeAccessor(cls) -> str:
        """Return the alias registered by DocsCatalogProvider.

        Returns
        -------
        str
            Catalog binding alias.
        """
        return "docs.provider.catalog"
```

`getFacadeAccessor()` puede devolver un contrato de clase o un alias de cadena registrado. Debe coincidir con el binding del proveedor. Este accessor selecciona el singleton registrado como `"docs.provider.catalog"`; no crea un binding. El inicio habitual de CLI prepara el catálogo antes de ejecutar el comando siguiente.

<a id="facade-dispatch"></a>
<a id="facade-meta"></a>

## Cuándo utilizar `await`

| Acceso | Método síncrono del servicio | Método asíncrono del servicio | Atributo simple |
| --- | --- | --- | --- |
| `Facade` ordinaria sin fijar | `await MyFacade.names()` | `await MyFacade.summary()` | `await MyFacade.ready()` |
| `Facade` fijada | `MyFacade.names()` | `await MyFacade.summary()` | `MyFacade.ready` |
| `ScopedFacade` | `MyFacade.names()` | `await MyFacade.asyncMethod()` | `MyFacade.value` |

### Fachada fijada: conserva la API del servicio

`await MyFacade.pin()` resuelve y conserva una instancia en esa clase de fachada. Los miembros reenviados se comportan entonces como el acceso directo a la instancia. Fija solo un servicio compartido deliberadamente durante el proceso, después de su inicialización necesaria. Fijar un transitorio conserva una resolución; fijar un servicio de ámbito permite que escape de ese ámbito. Mantén el estado de ámbito en una `ScopedFacade`.

Para fijar la fachada, utiliza un método asíncrono del proveedor de la aplicación.

```python
from app.facades.docs_provider_catalog import DocsProviderCatalog


async def boot(self):
    await DocsProviderCatalog.pin()
```

### Fachada sin fijar: resolver al esperar la llamada

Construir `MyFacade.names()` produce un despachador diferido; el servicio se resuelve al esperarlo o entrar como gestor de contexto asíncrono. Cada despacho vuelve a resolver mediante la aplicación. Las cachés singleton y de ámbito pertenecen al contenedor; el despachador no guarda instancias del servicio. Un binding transitorio produce por tanto instancias nuevas entre llamadas separadas.

La metaclase guarda funciones de despacho para hasta 1.024 pares de clase de fachada y miembro. Esa caché no convierte el servicio en singleton. Los nombres de protocolo Python ausentes, como `__wrapped__`, producen `AttributeError`.

### Atributos y gestores de contexto

Un atributo simple sin fijar usa sintaxis de llamada, como `await DocsProviderCatalog.ready()`. Después de fijar la fachada, léelo directamente como `DocsProviderCatalog.ready`.

Para un método que **devuelve directamente** un gestor de contexto asíncrono, el despachador sin fijar permite `async with MyFacade.openReport() as resource:`. Una fábrica decorada con `@asynccontextmanager` tiene esa forma. Esta vía entra directamente en el gestor devuelto; no espera primero una corrutina que devolvería un gestor. Tras fijar la fachada, sigue la API de contexto del servicio.

<a id="facade-resolve"></a>

## `resolve()`: obtener la instancia del contenedor

`await MyFacade.resolve(*args, **kwargs)` llama `make(accessor, *args, **kwargs)` de la aplicación actual **cada vez, incluso si está fijada**. Devuelve el servicio, no la fachada. La resolución requiere una aplicación creada y produce `RuntimeError` en caso contrario. La comprobación de creación no espera el inicio de proveedores inmediatos; usa el ciclo de vida CLI/HTTP o el inicio completado del host cuando se necesite inicialización. La resolución diferida espera la inicialización de su proveedor según la [guía de proveedores](/es/application/container/providers#provider-deferred).

```python
from app.facades.docs_provider_catalog import DocsProviderCatalog


async def catalog_names():
    catalog = await DocsProviderCatalog.resolve()
    return catalog.names()
```

<a id="facade-pin"></a>

## `pin()`: fijar una instancia de proceso

El comando siguiente fija temporalmente solo la fachada personalizada del catálogo y la restaura en `finally`. Un proveedor puede fijar su singleton durante `boot()` asíncrono si todos los consumidores necesitan acceso directo; preparar ese servicio sigue siendo responsabilidad del proveedor.

```python
from app.facades.docs_provider_catalog import DocsProviderCatalog


async def start_catalog():
    await DocsProviderCatalog.pin()
    return DocsProviderCatalog.names()
```

<a id="facade-unpin"></a>

## `unpin()`: volver al despacho diferido

`MyFacade.unpin()` es síncrono y borra la referencia retenida por la fachada. No elimina el binding del contenedor, no vacía su caché singleton ni cierra el servicio. Las llamadas reenviadas posteriores vuelven a resolver de forma diferida. Se puede repetir en una fachada ordinaria que ya esté sin fijar.

```python
from app.facades.docs_provider_catalog import DocsProviderCatalog


async def release_catalog():
    DocsProviderCatalog.unpin()
    return await DocsProviderCatalog.names()
```

<a id="scoped-facade"></a>
<a id="scoped-facade-meta"></a>

## Fachadas del scope: `ScopedFacade`

`ScopedFacade` lee una instancia **ya publicada** bajo la clave exacta de su accessor en el ámbito activo actual. No llama `make()` ni busca alias globales por ti. El proveedor del catálogo registró `ProviderOperation` como servicio de ámbito; materialízalo dentro del ámbito existente del comando antes de acceder a la fachada.

Guarda `app/facades/docs_provider_operation.py`:

```python
"""Read the state already materialized in the command scope."""

from app.services.provider_catalog import ProviderOperation
from orionis.container.facades.facade import ScopedFacade


class DocsProviderOperation(ScopedFacade):
    """Expose the current command's operation state."""

    @classmethod
    def getFacadeAccessor(cls) -> type[ProviderOperation]:
        """Return the exact key stored in the current scope.

        Returns
        -------
        type[ProviderOperation]
            Scoped binding contract.
        """
        return ProviderOperation
```

Guarda `app/console/commands/docs_provider_facades_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Compare unpinned, pinned and scoped custom facades."""

from app.facades.docs_provider_catalog import DocsProviderCatalog
from app.facades.docs_provider_operation import DocsProviderOperation
from app.services.provider_catalog import IProviderCatalog, ProviderOperation
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class DocsProviderFacadesCommand(BaseCommand):
    """Use custom facades inside the existing CLI scope."""

    signature: str = "docs:provider-facades"
    description: str = "Check custom facade dispatch."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Observe each access pattern without changing framework facades.

        Parameters
        ----------
        app : IApplication
            Current application supplied by dependency injection.

        Returns
        -------
        int
            Zero after the facade assertions pass.
        """
        catalog = await app.make(IProviderCatalog)
        assert await DocsProviderCatalog.resolve() is catalog
        assert await DocsProviderCatalog.names() == ["book", "lamp"]
        assert await DocsProviderCatalog.ready() is True
        assert await DocsProviderCatalog.summary() == {"products": 2}
        try:
            await DocsProviderCatalog.pin()
            assert DocsProviderCatalog.names() == ["book", "lamp"]
            assert DocsProviderCatalog.ready is True
            assert await DocsProviderCatalog.summary() == {"products": 2}
            assert await DocsProviderCatalog.resolve() is catalog
        finally:
            DocsProviderCatalog.unpin()
        operation = await app.make(ProviderOperation)
        assert DocsProviderOperation.scopedInstance() is operation
        assert await DocsProviderOperation.resolve() is operation
        self.writeLine(DocsProviderOperation.label)
        self.writeLine(", ".join(await DocsProviderCatalog.names()))
        return 0
```

```shell
uv run --no-sync orionis docs:provider-facades
```

Salida esperada: `provider-command` y después `book, lamp`; código de salida `0`. El descubrimiento de comandos ejecuta este handler sobre la aplicación actual y abre su ámbito. El `app.make(ProviderOperation)` explícito llena la caché de ese ámbito. Declarar solo `scoped()` no publicaría una instancia preparada para la fachada.

Después de cerrar el ámbito, el acceso a la fachada produce `RuntimeError`. Un hijo asíncrono puede heredar la misma referencia al ámbito, pero el cierre de su propietario también lo vuelve inaccesible para el hijo. Termina las tareas hijas antes de finalizar el ámbito; su cierre no cierra recursos arbitrarios del servicio ni asume la propiedad de tareas externas.

```python
def register_scoped_service(app, contract, implementation):
    app.scoped(contract, implementation)
```

<a id="scoped-facade-instance"></a>

### API de `ScopedFacade`

| Método | Comportamiento |
| --- | --- |
| `scopedInstance()` | Devuelve el servicio directamente; produce `RuntimeError` sin ámbito activo y entrada no nula. |
| `await resolve(*args, **kwargs)` | Devuelve `scopedInstance()`; ignora los argumentos, no construye nada. |
| `await pin()` | Valida que existe la instancia local; no conserva una referencia global. |
| `unpin()` | Deja la duración y las entradas en manos del ámbito. |

Los atributos reenviados se devuelven directamente desde el servicio local: consume resultados síncronos directamente y espera los métodos asíncronos. Este comportamiento no necesita fijación.

## Elegir una forma de acceso

- Usa inyección por contrato para dependencias explícitas y construcción administrada por el contenedor.
- Usa una fachada sin fijar cuando el consumidor pueda esperar la resolución según el binding.
- Fija una fachada personalizada solo para una instancia compartida deliberadamente durante el proceso.
- Usa `ScopedFacade` para estado ya materializado en el ámbito activo.

Consulta [bindings e invocación](/es/application/container/bindings-and-invocation) y [ámbitos y concurrencia](/es/application/container/scopes-and-concurrency).
