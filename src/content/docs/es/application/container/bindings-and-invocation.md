---
title: "Registrar e invocar servicios"
description: "Referencia de registro y resolución del contenedor: instancias, lifetimes, alias, construcción, funciones y métodos con inyección de dependencias."
editUrl: true
lastUpdated: false
---

La aplicación implementa `IContainer`. Registra servicios en `ServiceProvider.register()` con `self.app` y utiliza la misma aplicación mediante `app: IApplication` en los componentes que necesiten resolución explícita. Las acciones habituales pueden pedir directamente sus servicios mediante anotaciones.

## Preparar servicios para los ejemplos

Guarda las siguientes clases y funciones en `app/services/container_examples.py`. Las referencias de esta página utilizan ese módulo:

```python
"""Define the container examples module."""

from abc import ABC, abstractmethod


class ICatalog(ABC):
    """Define the product catalog contract."""

    @abstractmethod
    def names(self) -> list[str]:
        """Return the available product names.

        Returns
        -------
        list[str]
            Product names in their display order.

        Raises
        ------
        NotImplementedError
            Require a concrete implementation of this contract.
        """
        raise NotImplementedError


class Catalog(ICatalog):
    """Provide the local product catalog."""

    def names(self) -> list[str]:
        """Return the available product names.

        Returns
        -------
        list[str]
            Product names in their display order.
        """
        return ["Notebook", "Pencil"]


class CatalogPresenter:
    """Format the catalog supplied through constructor injection."""

    def __init__(self, catalog: ICatalog) -> None:
        """Initialize the service with its dependencies.

        Parameters
        ----------
        catalog : ICatalog
            Catalog implementation supplied explicitly or by injection.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self._catalog = catalog

    def render(self, prefix: str = "Products") -> str:
        """Return a formatted product list.

        Parameters
        ----------
        prefix : str
            Heading to prepend to the product list.

        Returns
        -------
        str
            Heading and comma-separated product names.
        """
        return f"{prefix}: {', '.join(self._catalog.names())}"


def render_catalog(catalog: ICatalog, *, prefix: str = "Products") -> str:
    """Return product names through an injected catalog.

    Parameters
    ----------
    catalog : ICatalog
        Catalog implementation supplied explicitly or by injection.
    prefix : str
        Heading to prepend to the product list.

    Returns
    -------
    str
        Heading and comma-separated product names.
    """
    return f"{prefix}: {', '.join(catalog.names())}"


async def create_catalog() -> Catalog:
    """Create an initialized catalog asynchronously.

    Returns
    -------
    Catalog
        Initialized catalog ready for registration.
    """
    return Catalog()
```

Un proveedor publica el contrato y los ciclos de vida adicionales usados más adelante:

Guarda como `app/providers/container_examples_provider.py`:

```python
"""Define the container examples provider module."""

from app.services.container_examples import Catalog, CatalogPresenter, ICatalog
from orionis.container.providers import ServiceProvider


class CatalogProvider(ServiceProvider):
    """Register the catalog and presenter lifetimes."""

    def register(self) -> None:
        """Register the example service bindings.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self.app.singleton(ICatalog, Catalog, alias="docs.container.catalog")
        self.app.singleton(None, Catalog)
        self.app.transient(None, CatalogPresenter)
```

Con la ruta `app_providers` predeterminada, `app/providers/container_examples_provider.py` se descubre automáticamente. Conserva el bootstrap existente; para rutas personalizadas consulta [Proveedores y fachadas](/es/application/container/providers). Guarda también el proveedor de estado mostrado más adelante. Ejecuta estos comandos por separado desde la raíz de la aplicación, después de guardar sus módulos. Utilizan la misma aplicación iniciada y devuelven estado `0` si pasan sus aserciones.

```shell
uv run orionis docs:container-publish
uv run orionis docs:container-bound
uv run orionis docs:container-make
uv run orionis docs:container-build
uv run orionis docs:container-invoke
uv run orionis docs:container-call
uv run orionis docs:container-explicit
```

## Referencia de registro

Estas operaciones son síncronas y devuelven `True` al completar el registro. `abstract` es un argumento requerido: pasa `None` para utilizar como contrato la clase del servicio.

Adapta las declaraciones de `bootstrap/app.py` antes de su paso final de creación. Conserva las rutas y opciones que ya usa el proyecto.

```python
def register_provider(app, provider_type):
    app.withProviders(provider_type)
    return app.create()
```

<a id="container-instance"></a>

### `instance()` — publicar un objeto existente

```text
instance(abstract: type[Any] | None, instance: object, *,
         alias: str | None = None, override: bool = False) -> bool
```

`instance` debe ser un objeto inicializado; pasar una clase produce `TypeError`. Con un contrato explícito, el objeto debe cumplir `isinstance(objeto, contrato)`.

Fuera de un scope activo registra un singleton ya creado. Dentro del scope publica el objeto únicamente allí y rechaza un `alias`, porque los alias solo se registran globalmente. `override=True` sustituye una entrada con el mismo contrato en el destino correspondiente.

Guarda como `app/console/commands/container_publish_command.py`:

```python
"""Define the container publish command module."""

from app.services.container_examples import Catalog, ICatalog
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def publish_for_work(app: IApplication) -> list[str]:
    """Publish a catalog for one owned unit of work.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    list[str]
        Product names read inside the owned scope.
    """
    async with app.beginScope():
        app.instance(ICatalog, Catalog())
        catalog = await app.make(ICatalog)
        return catalog.names()


class PublishCommand(BaseCommand):
    """Run the publish checks through the native console."""

    signature = "docs:container-publish"
    description = "Check container publish behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await publish_for_work(app)
        self.writeLine(str(value))
        return 0
```

Dentro de este ámbito, resolver `ICatalog` o su alias registrado devuelve el catálogo local. Al salir, el contenedor vuelve a resolver el singleton original. Consulta la [resolución en ámbitos anidados](/es/application/container/scopes-and-concurrency#scope-precedence).

<a id="container-transient"></a>

### `transient()` — crear en cada resolución

```text
transient(abstract: type[Any] | None, concrete: type[Any], *,
          alias: str | None = None, override: bool = False) -> bool
```

`concrete` debe ser una clase. Si proporcionas `abstract`, debe ser una clase base de `concrete`. El registro guarda la relación; la construcción sucede con `make()`.

En `CatalogProvider.register()` puedes elegir `self.app.transient(ICatalog, Catalog)` en lugar de `singleton`. Cada resolución obtiene otro `Catalog`; las dependencias del constructor conservan sus propios ciclos de vida.

```python
from app.services.container_examples import Catalog, ICatalog


def register_catalog(app):
    app.transient(ICatalog, Catalog)


async def independent(app):
    return await app.make(ICatalog) is not await app.make(ICatalog)
```

<a id="container-singleton"></a>

### `singleton()` — reutilizar en el contenedor

```text
singleton(abstract: type[Any] | None, concrete: type[Any], *,
          alias: str | None = None, override: bool = False) -> bool
```

La primera resolución construye y conserva el objeto; las siguientes devuelven su identidad. Los valores explícitos del constructor solo influyen en la primera construcción. La reutilización es local al contenedor y al proceso, sin intercambio de objetos entre workers.

En el proveedor anterior, `await app.make(ICatalog)` y `await app.make("docs.container.catalog")` recuperan el mismo singleton. El registro adicional de `Catalog` tiene su propia clave singleton; utilizar la misma clase concreta bajo dos contratos no fusiona sus objetos cacheados.

```python
from app.services.container_examples import Catalog, ICatalog


def register_catalog(app):
    app.singleton(ICatalog, Catalog)


async def shared(app):
    return await app.make(ICatalog) is await app.make(ICatalog)
```

<a id="container-scoped"></a>

### `scoped()` — reutilizar en una unidad de trabajo

```text
scoped(abstract: type[Any] | None, concrete: type[Any], *,
       alias: str | None = None, override: bool = False) -> bool
```

El binding se registra globalmente, pero su instancia se crea y guarda en cada scope. Debe existir un `async with app.beginScope()` activo al resolverlo; fuera de él se lanza `RuntimeError`. Las solicitudes HTTP y las llamadas a Reactor ya delimitan sus propios ámbitos.

Guarda como `app/providers/container_work_provider.py`:

```python
"""Define the container work provider module."""

from orionis.container.providers import ServiceProvider


class WorkState:
    """Keep mutable state for one unit of work."""

    def __init__(self) -> None:
        """Initialize empty state for one unit of work.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self.visited: list[str] = []


class WorkProvider(ServiceProvider):
    """Register state with a scoped lifetime."""

    def register(self) -> None:
        """Register the example service bindings.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self.app.scoped(None, WorkState)
```

La [guía de scopes](/es/application/container/scopes-and-concurrency) muestra cómo compartir `WorkState` dentro de una ejecución y aislarlo de la siguiente.

<a id="container-lifetime"></a>

### `Lifetime`

`orionis.container.enums.lifetimes.Lifetime` contiene `TRANSIENT`, `SINGLETON` y `SCOPED`. Los métodos anteriores seleccionan ese valor por ti. `instance()` no añade un cuarto miembro: almacena un objeto preparado globalmente o en el scope.

### Alias, contratos y reemplazos

Un alias debe ser un `str` no vacío. El registro elimina espacios al principio y al final; la resolución utiliza la clave exacta registrada. El alias apunta al contrato y comparte su ciclo de vida.

Los contratos y alias duplicados producen `ValueError` salvo `override=True`. Los contratos incompatibles, clases inválidas o alias que no sean texto producen `TypeError`.

Reasignar un alias existente con `override=True` puede dirigirlo a otro contrato. Una instancia local puede ocultar el contrato global sin `override=True` si ese scope todavía no tiene entrada. Reemplazar un binding elimina el singleton cacheado de ese contrato. No modifica objetos ya entregados, ni borra las instancias de scopes activos, ni elimina automáticamente alias anteriores. Registra los servicios durante el bootstrap; evita cambiar bindings mientras se procesan peticiones.

<a id="container-bound"></a>

### `bound()` — consultar un registro

```text
bound(key: type[Any] | str) -> bool
```

Comprueba el alias global y la presencia del contrato en el scope actual, los bindings o la caché singleton. No construye el servicio ni activa un proveedor diferido. Por eso `False` no significa que `make()` vaya a fallar: una clase concreta puede autoconstruirse y un proveedor diferido puede registrar su contrato al resolverlo. En cambio, `bound()` puede devolver `True` para un registro scoped aunque no exista un scope activo donde resolverlo.

Guarda como `app/console/commands/container_bound_command.py`:

```python
"""Define the container bound command module."""

from app.services.container_examples import ICatalog
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def catalog_status(app: IApplication) -> dict[str, bool]:
    """Report the installed contract and alias registrations.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    dict[str, bool]
        Whether the contract and alias are installed.
    """
    return {
        "contract": app.bound(ICatalog),
        "alias": app.bound("docs.container.catalog"),
    }


class BoundCommand(BaseCommand):
    """Run the bound checks through the native console."""

    signature = "docs:container-bound"
    description = "Check container bound behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await catalog_status(app)
        self.writeLine(str(value))
        return 0
```

## Resolver, construir e invocar

Estas cuatro operaciones se esperan con `await`, incluso cuando el constructor o la función final son síncronos.

<a id="container-make"></a>

### `make()` — resolver por contrato o alias

```text
async make[T](key: type[T], *args: object, **kwargs: object) -> T
async make(key: str, *args: object, **kwargs: object) -> Any
```

Respeta el lifetime del binding. Sin registro, intenta activar un proveedor diferido y, para una clase concreta, autoconstruirla. Una resolución independiente espera al `boot()` del proveedor diferido activado antes de devolver su servicio; el propio hook puede resolver sus servicios registrados. `bound()` por sí solo no establece disponibilidad. Una cadena representa un alias; no importa arbitrariamente una clase por su ruta de módulo. Un alias desconocido produce `ValueError`.

`*args` y `**kwargs` se entregan al constructor cuando necesita crearse el objeto; no reconfiguran una instancia ya cacheada.

Guarda como `app/console/commands/container_make_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Define the container make command module."""

from app.services.container_examples import ICatalog
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def names(app: IApplication) -> list[str]:
    """Return the available product names.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    list[str]
        Product names in their display order.
    """
    catalog = await app.make(ICatalog)
    by_alias = await app.make("docs.container.catalog")
    assert catalog is by_alias
    return catalog.names()


class MakeCommand(BaseCommand):
    """Run the make checks through the native console."""

    signature = "docs:container-make"
    description = "Check container make behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await names(app)
        self.writeLine(str(value))
        return 0
```

El resultado es el objeto del servicio. Resolver una instancia callable no ejecuta su `__call__`.

<a id="container-build"></a>

### `build()` — construir una clase concreta

```text
async build[T](type_: type[T], *args: object, **kwargs: object) -> T
```

Pasa una clase concreta. Una función o una instancia que no sea una clase produce `TypeError`. Construye esa clase directamente, con inyección recursiva en `__init__`; no sustituye el target por el binding de su contrato ni recupera su instancia singleton. Sus dependencias sí se resuelven mediante `make()`.

Guarda como `app/console/commands/container_build_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Define the container build command module."""

from app.services.container_examples import Catalog, CatalogPresenter
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def present(app: IApplication) -> str:
    """Build independent presenters with injected dependencies.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    str
        Product list returned by the first presenter.
    """
    shared = await app.make(Catalog)
    assert await app.make(Catalog) is shared
    assert await app.build(Catalog) is not shared
    first = await app.build(CatalogPresenter)
    second = await app.build(CatalogPresenter)
    assert first is not second
    return first.render()


class BuildCommand(BaseCommand):
    """Run the build checks through the native console."""

    signature = "docs:container-build"
    description = "Check container build behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await present(app)
        self.writeLine(str(value))
        return 0
```

`build()` puede activar o esperar un proveedor diferido antes de construir la clase recibida, pero siempre construye esa clase exacta. Las clases abstractas o no construibles son rechazadas por la reflexión. Una excepción lanzada por un constructor se propaga al llamador.

<a id="container-invoke"></a>

### `invoke()` — ejecutar una función

```text
async invoke(fn: Callable[..., Any], *args: object,
             **kwargs: object) -> Any
```

Admite funciones Python, funciones asíncronas, lambdas y métodos enlazados que puedan inspeccionarse. La reflexión rechaza built-ins, `functools.partial` y objetos callable ordinarios; utiliza una función envolvente Python o un método enlazado. Rechaza clases y valores no callable con `TypeError`. La reflexión no acepta cualquier objeto únicamente por implementar `__call__`; utiliza `call(objeto, "__call__", ...)` en ese caso.

Guarda como `app/console/commands/container_invoke_command.py`:

```python
"""Define the container invoke command module."""

from app.services.container_examples import render_catalog
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def present_function(app: IApplication) -> str:
    """Invoke a function with an explicit display prefix.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    str
        Product list prefixed with Available.
    """
    return await app.invoke(render_catalog, prefix="Available")


class InvokeCommand(BaseCommand):
    """Run the invoke checks through the native console."""

    signature = "docs:container-invoke"
    description = "Check container invoke behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await present_function(app)
        self.writeLine(str(value))
        return 0
```

Devuelve el resultado de la función. Espera las funciones declaradas con `async def`; una función síncrona se ejecuta directamente en el hilo actual, sin enviarla a un thread pool. Si una función síncrona devuelve una coroutine, el resultado sigue siendo esa coroutine y debes esperarla explícitamente.

<a id="container-call"></a>

### `call()` — ejecutar un método

```text
async call(instance: object, method_name: str,
           *args: object, **kwargs: object) -> Any
```

Busca el atributo del objeto, comprueba que sea callable y lo ejecuta con las mismas reglas de inyección que `invoke()`. Un método inexistente produce `AttributeError`; un atributo no callable produce `TypeError`.

Guarda como `app/console/commands/container_call_command.py`:

```python
"""Define the container call command module."""

from app.services.container_examples import CatalogPresenter
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def present_method(app: IApplication) -> str:
    """Invoke a method on an existing presenter.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    str
        Product list prefixed with Available.
    """
    presenter = await app.build(CatalogPresenter)
    return await app.call(presenter, "render", prefix="Available")


class CallCommand(BaseCommand):
    """Run the call checks through the native console."""

    signature = "docs:container-call"
    description = "Check container call behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await present_method(app)
        self.writeLine(str(value))
        return 0
```

Un controlador invokable utiliza el mismo mecanismo con `"__call__"`. Los métodos de instancia, estáticos y de clase conservan el comportamiento normal de sus descriptores Python.

## Clases, funciones y factories

`transient()`, `singleton()` y `scoped()` registran clases, no factories. Para construir un servicio mediante una función, ejecútala con `invoke()` y publica su resultado inicializado:

Guarda como `app/services/container_factory_provider.py`:

```python
"""Define the container factory provider module."""

from app.services.container_examples import ICatalog, create_catalog
from orionis.container.providers import ServiceProvider


class FactoryCatalogProvider(ServiceProvider):
    """Publish a catalog created by an asynchronous factory."""

    def register(self) -> None:
        """Leave catalog publication to the asynchronous boot hook.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """

    async def boot(self) -> None:
        """Create and publish the initialized catalog.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        catalog = await self.app.invoke(create_catalog)
        self.app.instance(ICatalog, catalog)
```

Esta alternativa vive fuera del descubrimiento de proveedores para poder comparar su hook de forma aislada. Para elegirla en el arranque habitual, retira `app/providers/container_examples_provider.py`, importa `FactoryCatalogProvider` desde `app.services.container_factory_provider` y añade esa clase a la llamada existente `app.withProviders(...)` antes de `app.create()`. Esta alternativa reemplaza al proveedor del primer ejemplo; no registres los dos para el mismo contrato. Al ejecutarse fuera de un scope, `instance()` publica el objeto globalmente. No pases una coroutine sin esperar a `instance()`: la resolución ordinaria del contenedor no convierte ese objeto en el resultado de la factory.

Para una factory síncrona, `await app.invoke(factory)` devuelve su resultado inmediato. Para una factory `async def`, espera la función y devuelve el resultado final. La creación de recursos y su cierre siguen siendo responsabilidad del servicio o de los [hooks de la aplicación](/es/application).

<a id="container-arguments"></a>

## Cómo se resuelven los parámetros

El contenedor recorre los parámetros en orden y aplica estas reglas:

1. Conserva un valor posicional explícito o el keyword correspondiente, incluido `None`.
2. Para un parámetro pendiente, activa el proveedor diferido que corresponda.
3. Si es un schema, valida los datos del `Request` HTTP activo.
4. Resuelve un binding por el tipo reconocido del parámetro.
5. Utiliza el valor predeterminado o autoconstruye una clase concreta; si no puede hacerlo, lanza un error.

Los parámetros keyword-only participan en la inyección. Los valores restantes de `*args` y `**kwargs` se entregan al callable; los parámetros variádicos no generan por sí mismos dependencias.

Los parámetros anteriores a `/` solo admiten valores explícitos por posición. Por ejemplo, si `def load(limit: int = 3, /, **options)` recibe `await app.invoke(load, limit=9)`, la función ve el valor predeterminado `limit=3` y `options={"limit": 9}` cuando no se ha registrado un binding para `int`. Sin `**options`, Python lanza `TypeError` por el argumento nombrado inesperado.

Guarda como `app/console/commands/container_explicit_command.py`:

```python
"""Define the container explicit command module."""

from app.services.container_examples import Catalog, CatalogPresenter
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def explicit_values(app: IApplication) -> str:
    """Build a presenter with an explicitly supplied catalog.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    str
        Product list produced with the supplied catalog.
    """
    custom = Catalog()
    presenter = await app.build(CatalogPresenter, catalog=custom)
    return await app.call(presenter, "render", prefix="Selected")


class ExplicitCommand(BaseCommand):
    """Run the explicit checks through the native console."""

    signature = "docs:container-explicit"
    description = "Check container explicit behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await explicit_values(app)
        self.writeLine(str(value))
        return 0
```

El objeto explícito tiene prioridad sobre un binding y evita resolver ese parámetro, incluso si habría activado un proveedor diferido. Las anotaciones no convierten ni validan automáticamente esos valores explícitos.

```python
def load(limit: int = 3, /, **options):
    return limit, options


async def inspect_forwarding(app):
    return await app.invoke(load, limit=9)
```

### Tipos, defaults y referencias adelantadas

Un parámetro requerido como `limit: int` necesita un valor explícito o un registro adecuado; el contenedor no inventa un entero. Utiliza `limit: int = 20` para un valor predeterminado normal.

Cuando existe un default, la metainformación toma el tipo de ese valor. Por tanto, `service: ICatalog | None = None` no es una petición de inyección de `ICatalog`: normalmente conserva `None`. Para inyección obligatoria declara `service: ICatalog` sin default. Un registro del tipo reconocido del default puede tener prioridad sobre el valor predeterminado.

Importa las clases necesarias en runtime. Las referencias adelantadas que pueden resolverse en el módulo se reconocen, y los constructores también contemplan referencias a su propia clase. Un nombre no disponible produce `TypeError` al intentar inyectarlo; un import bajo `TYPE_CHECKING` no proporciona esa clase durante la ejecución.

### Payloads HTTP y otros puntos de entrada

En el contenedor general, un parámetro schema pendiente lee `Request.data()` y ejecuta la validación asíncrona. Necesita el `Request` que el flujo HTTP publicó en el scope. Un schema proporcionado explícitamente evita esa lectura.

MCP, Realtime y otros componentes pueden preparar sus propios argumentos antes de invocar el contenedor. No presupongas que una solicitud HTTP existe en un comando o worker. Consulta [Schemas y validación](/es/validation), [Controladores](/es/http/controllers), [MCP](/es/mcp) y [Consola](/es/console) para sus reglas concretas.

```python
async def read_label(request):
    body = await request.data()
    return body.get("label")
```

<a id="container-errors"></a>

## Errores de resolución

| Situación | Resultado |
|---|---|
| Contrato o alias duplicado, sin `override=True`. | `ValueError`. |
| Clase u objeto incompatible con el contrato; target inválido. | `TypeError` o rechazo de reflexión para clases no construibles. |
| Alias desconocido. | `ValueError`. |
| Parámetro requerido que no puede resolverse. | `TypeError`. |
| Binding scoped sin scope o intentando publicar en uno cerrado. | `RuntimeError`. |
| Método ausente o atributo no callable. | `AttributeError` o `TypeError`, respectivamente. |
| Dependencias circulares. | `CircularDependencyException`. |
| Constructor, función, validación o proveedor falla. | Se propaga la excepción correspondiente. |

`CircularDependencyException` se importa desde `orionis.container.exceptions`. El contenedor detecta ciclos de construcción en el contexto de la tarea y restaura ese estado aunque la resolución falle. No convierte por sí mismo estas excepciones en respuestas HTTP o códigos CLI; ese manejo corresponde al flujo que lo invocó.

Guarda las pruebas integradas siguientes como `tests/container_docs/test_container_examples.py`:

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Check container examples through the application's native test runner."""

from app.services.container_examples import (
    Catalog,
    CatalogPresenter,
    ICatalog,
    create_catalog,
    render_catalog,
)
from app.services.container_factory_provider import FactoryCatalogProvider
from typing import TYPE_CHECKING
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


if TYPE_CHECKING:
    from orionis.container.contracts.container import IContainer


class TestContainerExamples(TestCase):
    """Verify registration, explicit arguments, and native injection."""

    async def testApplicationIdentity(self, app: IApplication) -> None:
        """Use the injected application through its container interface.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Check identity and the singleton's alias.
        """
        container: IContainer = app
        self.assertIs(app, container)
        self.assertIs(
            await app.make(ICatalog), await container.make("docs.container.catalog"),
        )
        shared = await app.make(Catalog)
        self.assertIs(await app.make(Catalog), shared)
        self.assertIsNot(await app.build(Catalog), shared)
        self.assertIsNot(
            await app.make(CatalogPresenter), await app.make(CatalogPresenter),
        )

    async def testInvocationAndFactories(self, app: IApplication) -> None:
        """Invoke functions, methods, and an asynchronous factory.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Check values and reject unsupported targets.
        """
        presenter = await app.build(CatalogPresenter, catalog=Catalog())
        expected = "Available: Notebook, Pencil"
        self.assertEqual(await app.invoke(render_catalog, prefix="Available"), expected)
        self.assertEqual(
            await app.call(presenter, "render", prefix="Available"), expected,
        )
        created = await app.invoke(create_catalog)
        self.assertIsInstance(created, Catalog)
        async with app.beginScope():
            app.instance(ICatalog, created)
            self.assertIs(await app.make("docs.container.catalog"), created)
            with self.assertRaises(ValueError):
                app.instance(ICatalog, Catalog())
            replacement = Catalog()
            app.instance(ICatalog, replacement, override=True)
            self.assertIs(await app.make(ICatalog), replacement)
            with self.assertRaises(ValueError):
                app.instance(ICatalog, Catalog(), alias="docs.container.local")
        with self.assertRaises(ValueError):
            await app.make("docs.container.missing")
        with self.assertRaises(TypeError):
            await app.invoke(len, [1])

    async def testAlternativeFactoryHook(self, app: IApplication) -> None:
        """Exercise the alternative hook inside a test-owned scope.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Verify factory output without replacing global registrations.
        """
        original = await app.make(ICatalog)
        async with app.beginScope():
            provider = FactoryCatalogProvider(app)
            provider.register()
            await provider.boot()
            current = await app.make(ICatalog)
            self.assertIsInstance(current, Catalog)
            self.assertIsNot(current, original)
        self.assertIs(await app.make(ICatalog), original)
```

Ejecuta `uv run orionis tests --start-dir=tests/container_docs/test_container_examples.py --no-panel`. Estas comprobaciones usan el runner nativo y la aplicación existente; el hook alternativo se prueba únicamente en un scope propio de la prueba.

<a id="container-binding"></a>

## Metadatos de bindings

`orionis.container.entities.binding.Binding` es una entidad inmutable, con argumentos keyword-only:

```text
Binding(*, contract: type | None = None, concrete: type | None = None,
        instance: object | None = None, lifetime: Lifetime = Lifetime.TRANSIENT,
        alias: str | None = None)
```

Describe el contrato, la implementación, un campo opcional de instancia, el lifetime y el alias. Valida que `lifetime` sea un miembro de `Lifetime`, o lanza `TypeError`. La API de registro hace además las comprobaciones de compatibilidad. Crear un `Binding` directamente no lo registra en la aplicación; utiliza sus métodos públicos de registro.

```python
from orionis.container.entities.binding import Binding
from app.services.container_examples import Catalog, ICatalog

metadata = Binding(contract=ICatalog, concrete=Catalog, alias="reports.catalog")
print(metadata.alias, metadata.lifetime)
```

<a id="container-invocation-plan"></a>

## Planes de invocación

Los planes evitan repetir el análisis de firmas. Son metadatos en memoria y no almacenan los controladores ni sus dependencias. Un plan precalentado sigue consultando los bindings actuales al resolver una llamada.

Las utilidades de `orionis.container.entities.invocation` son útiles al integrar un nuevo despachador:

| Utilidad | Firma y resultado |
|---|---|
| `InvocationPlan` | `InvocationPlan(arguments: tuple[Argument, ...], is_async: bool)`: dataclass inmutable con los parámetros ordenados y el carácter asíncrono. |
| `callable_plan()` | `callable_plan(target: Callable) -> InvocationPlan`: analiza una función o método, sin retener el receptor enlazado. |
| `constructor_plan()` | `constructor_plan(target: type, constructor: object) -> InvocationPlan`: analiza y valida la clase y su constructor. |
| `warm_controller_plan()` | `warm_controller_plan(target: type, method_name: str) -> None`: prepara los descriptores habituales de constructor y acción sin crear un controlador. |

`InvocationPlan.has_keyword_only` es un campo calculado de solo lectura, no un parámetro del constructor. El contenedor utiliza esa forma cacheada en llamadas posicionales y sigue resolviendo los bindings actuales transient, singleton y scoped. Reemplazar un callable o constructor selecciona nuevos metadatos. Usa [`@threaded`](/es/utilities/helpers/concurrency) para ejecutar explícitamente un callable síncrono bloqueante en un worker; cachear su firma no mueve por sí mismo el trabajo fuera del event loop.

Los cachés de planes están limitados a 1.024 entradas por función cacheada. Los descriptores personalizados permanecen bajo análisis diferido. Las utilidades propagan errores de firma o reflexión y no ejecutan la acción. Para construir o invocar servicios de aplicación utiliza `build()`, `invoke()` y `call()`.

Continúa con [Proveedores y fachadas](/es/application/container/providers) y [Scopes, aislamiento y concurrencia](/es/application/container/scopes-and-concurrency).

```python
from orionis.container.entities.invocation import (
    InvocationPlan,
    callable_plan,
    constructor_plan,
    warm_controller_plan,
)


class ReportController:
    def __init__(self, limit: int = 10):
        self.limit = limit

    async def show(self, label: str):
        return label, self.limit


warm_controller_plan(ReportController, "show")
init = constructor_plan(ReportController, ReportController.__init__)
action = callable_plan(ReportController.show)
snapshot = InvocationPlan(arguments=action.arguments, is_async=action.is_async)
print(len(init.arguments), snapshot.is_async, snapshot.has_keyword_only)
```
