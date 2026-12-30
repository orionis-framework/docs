---
title: "Scopes, aislamiento y concurrencia"
description: "Ciclo de vida de los servicios scoped, ámbitos HTTP y CLI, contextos anidados, concurrencia asíncrona y cierre de recursos."
editUrl: true
lastUpdated: false
---

Un scope delimita una unidad de trabajo y conserva sus propias instancias. Dos solicitudes pueden utilizar el mismo contrato `scoped` y recibir objetos diferentes; dentro de una solicitud, resolver ese contrato varias veces devuelve el mismo objeto.

Los kernels HTTP y Reactor ya administran estos ámbitos. Utiliza un scope manual al implementar una unidad de trabajo que todavía no tenga uno; los controladores habituales no necesitan abrir otro.

<a id="container-begin-scope"></a>

## Abrir un scope

```text
beginScope() -> ScopeManager
```

Devuelve un administrador nuevo, todavía sin activar. La entrada en `async with` publica ese ámbito en un `ContextVar`; la salida limpia sus referencias, lo marca cerrado y restaura el contexto anterior, incluso si hubo una excepción.

Instala primero `container_examples.py` y `container_work_provider.py` de [Registro e invocación](/es/application/container/bindings-and-invocation). Guarda este comando nativo:

Guarda como `app/console/commands/container_scopes_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Check owned scopes inside the application command scope."""

from app.providers.container_work_provider import WorkState
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class ContainerScopesCommand(BaseCommand):
    """Check service identity within the native command and nested units."""

    signature = "docs:container-scopes"
    description = "Check scoped service identity."
    timestamps = False

    async def handle(self, app: IApplication, state: WorkState) -> int:
        """Check owned units and restore the scope provided by Reactor.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the console.
        state : WorkState
            State resolved in the command's active scope.

        Returns
        -------
        int
            Zero after confirming independent scope state.
        """
        command_scope = app.getCurrentScope()
        assert command_scope is not None
        assert command_scope.isActive
        assert await app.make(WorkState) is state
        async with app.beginScope():
            first = await app.make(WorkState)
            first.visited.append("catalog")
            assert await app.make(WorkState) is first
            assert first is not state
        async with app.beginScope():
            second = await app.make(WorkState)
            assert second is not first
            assert second.visited == []
        assert app.getCurrentScope() is command_scope
        assert await app.make(WorkState) is state
        self.writeLine("independent scopes; command scope restored")
        return 0
```

Ejecuta `uv run orionis docs:container-scopes`; imprime `independent scopes; command scope restored`. El comando ya tiene un scope de Reactor; los dos scopes explícitos representan unidades anidadas separadas con instancias independientes. Conserva datos simples como resultado de la operación; evita que una dependencia que pertenece al scope siga utilizándose tras su cierre.

<a id="container-current-scope"></a>

## Consultar el contexto actual

```text
getCurrentScope() -> ScopeManager | None
```

Devuelve el administrador asociado al contexto actual o `None` cuando no existe uno. En un contexto normal, salir del scope restaura el exterior, que puede ser otro scope o `None`.

Una tarea hija puede conservar una referencia al administrador de un scope ya cerrado. Comprueba también `scope.isActive` si trabajas con contextos de bajo nivel; `getCurrentScope()` no convierte automáticamente esa referencia heredada en `None`. Resolver un servicio scoped nuevo en ese ámbito cerrado produce `RuntimeError`.

```python
async def owns_scope(app):
    async with app.beginScope() as scope:
        return scope is app.getCurrentScope()
```

<a id="scope-http"></a>

## Scope de una solicitud HTTP

Los dos transportes, ASGI y RSGI, siguen el mismo límite de resolución:

```mermaid
flowchart TD
    A[Solicitud ASGI o RSGI] --> B[Política inicial y admisión]
    B -->|Respuesta temprana| C[Enviar respuesta]
    B -->|Admitida| D[Abrir scope y marcar contexto HTTP]
    D --> E[Controles globales y resolución de ruta]
    E -->|Ruta HTTP resuelta| F[Crear y publicar Request en el scope]
    F --> G[Middleware y acción con DI]
    E -->|Respuesta temprana o error| H[Preparar respuesta]
    G --> H
    H --> I[Esperar el envío mediante el adaptador]
    I --> J[Cerrar Request si fue creado]
    J --> K[Cerrar scope y liberar admisión]
```

El scope incluye la ejecución de la acción y el envío esperado por el adaptador, también cuando la respuesta transmite contenido progresivamente. El `finally` del kernel cierra el `Request` si llegó a crearlo; el administrador después libera sus referencias.

No toda respuesta temprana dispone de `Request`: algunas políticas y rechazos de capacidad ocurren antes de abrir el ámbito, y los controles previos a resolver la ruta utilizan el adaptador de transporte. Las dependencias de la solicitud deben pedirse en el punto del flujo donde ya existen.

Los middleware HTTP pueden construirse durante el arranque y reutilizarse. No almacenes un `Request` o servicio scoped en sus constructores; recibe el `request` del método `handle()` o resuelve el contexto durante la ejecución correspondiente. Consulta [Middleware](/es/http/middleware).

### Conexiones WebSocket

El kernel abre un scope propio para cada conexión admitida y publica `WebSocket`. El ámbito permanece abierto durante el manejador de conexión; el kernel intenta cerrar el socket en su `finally` y libera después el scope y la admisión. No hay un `Request` HTTP ordinario que deba asumirse disponible en ese contexto. Consulta [WebSocket](/es/realtime/websocket).

<a id="scope-cli"></a>

## Scope de un comando CLI

Cada `Reactor.call()` abre un ámbito nuevo, incluida la ejecución programática:

```mermaid
flowchart TD
    A[Reactor.call] --> B[Abrir scope y marcar contexto CONSOLE]
    B --> C[Buscar comando y analizar argumentos]
    C --> D[Construir el comando con DI]
    D --> E[BaseCommand: asignar valores CLI]
    E --> F[Invocar método con DI]
    F --> G[Resultado o manejo de excepción]
    G --> H[Cerrar scope y restaurar contexto anterior]
```

Para un `BaseCommand`, los valores CLI se guardan con `setArguments()` y se consultan con `getArgument()`; los parámetros del método sirven para dependencias. Un manejador de ruta de consola que no es `BaseCommand` recibe los valores analizados como argumentos nombrados. Ambas formas utilizan el mismo contenedor.

Si un comando llama a otro mediante Reactor, la ejecución interior recibe un scope distinto y al terminar se restaura el exterior. No hereda las instancias del scope padre. Un `Exception` gestionado por Reactor normalmente produce el código `1`; una salida del parser o una cancelación conserva sus reglas propias. El cierre del administrador no suprime esas excepciones. Consulta [ejecución programática](/es/console/reactor-and-injection).

```python
async def inspect_command(reactor, command):
    command.setArguments({"mode": "summary"})
    print(command.getArgument("mode"))
    return await reactor.call("list")
```

<a id="scope-precedence"></a>

## Precedencia de resolución y scopes anidados

Una instancia publicada con `app.instance()` en el ámbito actual tiene prioridad sobre el singleton global del mismo contrato, aunque ya esté creado. Ocurre al resolver por tipo, al usar el alias global existente y al inyectar el servicio en una función. El primer registro local admite el valor predeterminado `override=False`. Para sustituir una entrada que ya existe **en ese mismo ámbito**, usa `override=True`.

Con el [proveedor del catálogo](/es/application/container/bindings-and-invocation) instalado, ejecuta `uv run orionis docs:container-nested`; imprime `nested scope restored`.

Guarda como `app/console/commands/container_nested_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Check nested local instances using the existing application."""

from app.services.container_examples import Catalog, ICatalog
from orionis import IApplication
from orionis.console.base import BaseCommand


async def check_catalog(app: IApplication) -> None:
    """Check local shadowing and restoration across nested scopes.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    None
        Complete the operation without returning a value.
    """
    original = await app.make(ICatalog)
    local = Catalog()
    async with app.beginScope():
        app.instance(ICatalog, local)
        assert await app.make("docs.container.catalog") is local
        async with app.beginScope():
            assert await app.make(ICatalog) is original
        assert await app.make(ICatalog) is local
    assert await app.make("docs.container.catalog") is original


class NestedCommand(BaseCommand):
    """Run the nested checks through the native console."""

    signature = "docs:container-nested"
    description = "Check container nested behavior."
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
        await check_catalog(app)
        self.writeLine("nested scope restored")
        return 0
```

- Un scope interior tiene su propio diccionario; no consulta el diccionario del exterior. Los bindings y singletons globales siguen disponibles.
- Salir del interior restaura el scope exterior y sus objetos.
- `transient()`, `singleton()` y `scoped()` siempre modifican el registro global, aunque los llames desde un scope. `instance()` es el registro que selecciona el ámbito activo como destino.

El contexto es compartido por las instancias de contenedor que se ejecutan en la misma tarea; no representa un almacén distinto por cada objeto `Container`. En una aplicación utiliza la instancia de `IApplication` existente.

```python
def register_lifetimes(app, formatter, repository, request_state):
    app.transient(formatter, formatter)
    app.singleton(repository, repository)
    app.scoped(request_state, request_state)
```

<a id="scope-concurrency"></a>

## Tareas concurrentes e identidad

Las tareas hijas heredan el contexto de creación. Si se crean dentro de un scope y no abren otro, comparten el mismo administrador y sus servicios scoped. Un `TaskGroup` permite esperar su finalización antes de cerrar la unidad de trabajo:

Guarda como `app/console/commands/container_shared_command.py`:

```python
"""Join child tasks while their inherited scope remains active."""

import asyncio
from app.providers.container_work_provider import WorkState
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def shared_work(app: IApplication) -> bool:
    """Resolve the same scoped service from two joined child tasks.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    bool
        Whether both child tasks resolved the same instance.
    """
    async with app.beginScope():
        async with asyncio.TaskGroup() as tasks:
            first = tasks.create_task(app.make(WorkState))
            second = tasks.create_task(app.make(WorkState))
        return first.result() is second.result()


class SharedCommand(BaseCommand):
    """Run the shared checks through the native console."""

    signature = "docs:container-shared"
    description = "Check container shared behavior."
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
        value = await shared_work(app)
        self.writeLine(str(value))
        return 0
```

Ejecuta `uv run orionis docs:container-shared`; imprime `True`. Para unidades independientes, cada tarea debe entrar en un nuevo `beginScope()`. Compartir el administrador no vuelve seguro cualquier estado mutable: tu servicio debe coordinar sus propias operaciones concurrentes.

La primera construcción de un singleton se serializa por contrato dentro del mismo event loop. Los servicios scoped usan un lock por contrato y por scope; los proveedores diferidos también coordinan su inicialización. Una construcción fallida o cancelada libera su lock y una resolución posterior puede reintentarlo. Si el boot diferido falla tras el registro, se reintenta con el mismo registro; consulta [Proveedores y fachadas](/es/application/container/providers). Una tarea hija creada durante la construcción también hereda la cadena de dependencias; reentrar en ella produce `CircularDependencyException` antes de esperar el propio lock de creación.

La creación del propio contenedor utiliza un lock de hilos y devuelve una única instancia por subclase. El registro de bindings modifica diccionarios sin coordinación adicional. Los locks de construcción de singletons y proveedores se sustituyen al cambiar de event loop: no existe una garantía de construcción única entre loops concurrentes en hilos distintos.

<a id="scope-cleanup"></a>

## Cierre de recursos y dependencias retenidas

Reemplazar una entrada, vaciar el scope o salir de él cierra las coroutines nativas descartadas que nunca se iniciaron; asignar el mismo objeto lo conserva. Salir del scope elimina sus referencias; no llama automáticamente a `close()` o `aclose()` de todos los servicios, no cancela tareas arbitrarias y no espera tareas que creaste por tu cuenta. Utiliza el context manager del recurso o `try/finally` en el componente que lo posee.

Una tarea hija que continúa después del cierre conserva el contexto heredado, pero el administrador está cerrado. No puede publicar nuevas instancias y una resolución en curso que intenta guardarlas termina con `RuntimeError`. Espera las tareas que dependen del scope antes de salir.

El contenedor no impide que un singleton almacene un servicio scoped: esa referencia podría sobrevivir a la solicitud y filtrar estado entre usuarios. Evita esa dependencia de duración incompatible. Los objetos ya entregados no se destruyen por arte de magia al vaciar el scope.

```python
async def release_owned_resources(stream, client):
    try:
        stream.close()
    finally:
        await client.aclose()
```

<a id="scope-manager"></a>

## Referencia de `ScopeManager`

Se obtiene normalmente con `beginScope()`. Su constructor público `ScopeManager()` crea un administrador vacío y de un solo uso.

| Miembro | Firma y comportamiento |
|---|---|
| `isActive` | Propiedad `bool`: `False` antes de entrar y después de salir. |
| `__aenter__` | `async __aenter__() -> Self`: publica el contexto y devuelve el administrador. Reentrar o reutilizar uno cerrado produce `RuntimeError`. |
| `__aexit__` | `async __aexit__(exc_type: type[BaseException] | None, exc_val: BaseException | None, exc_tb: types.TracebackType | None) -> None`: limpia y restaura el contexto; no suprime la excepción. |
| Lectura por clave | `__getitem__(key: object) -> object | None`: devuelve el valor guardado o `None`. |
| Escritura por clave | `__setitem__(key: object, value: object) -> None`: guarda o reemplaza; falla si está cerrado. |
| Pertenencia | `__contains__(key: object) -> bool`: comprueba si la clave existe. |
| `set()` | `set(key: object, value: Any) -> None`: equivalente a guardar por clave, con la misma comprobación de cierre. |
| `get()` | `async get(key: object) -> Any | None`: devuelve el valor; si es coroutine, la convierte en `Task`, la espera y guarda el resultado. También espera un `asyncio.Task` ya guardado. |
| `resolve()` | `async resolve(key: object) -> Any`: utiliza `get()`; lanza `KeyError` si no encuentra un valor o el resultado es `None`. |
| `clear()` | `clear() -> None`: vacía las referencias guardadas, sin cerrar ni restaurar el contexto. |
| `creationLock()` | `creationLock(key: object) -> asyncio.Lock`: obtiene el lock por clave; un administrador cerrado produce `RuntimeError`. |

Si se reemplaza una entrada o se ejecuta `clear()` mientras `get()` espera una tarea, el cambio se conserva: quien espera recibe el resultado original sin sobrescribir la entrada nueva. Una finalización correcta después de salir del scope produce `RuntimeError`. Cancelar a quien espera solicita cancelar la tarea compartida; una tarea fallida o cancelada permanece guardada hasta reemplazarla o vaciarla.

Las claves deben poder utilizarse en un diccionario. `get()` no ejecuta funciones almacenadas ni espera automáticamente cualquier tipo de `Future`. Una excepción de la coroutine se propaga.

El tratamiento asíncrono de `ScopeManager.get()` es explícito. `app.make()` consulta la entrada scoped directamente; no utiliza ese método para esperar una coroutine guardada. Publica servicios ya inicializados para consumirlos mediante la inyección normal.

Guarda estas pruebas de integración como `tests/container_docs/test_scope_ownership.py`:

```python
# ruff: noqa: PT009, PT027, S101
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Check scope inheritance and explicitly owned coroutine lifecycles."""

import asyncio
import inspect
import io
from app.providers.container_work_provider import WorkState
from orionis.container.context.manager import ScopeManager
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


async def delayed_value(entered: asyncio.Event, release: asyncio.Event) -> str:
    """Return a value after the owner releases the operation.

    Parameters
    ----------
    entered : asyncio.Event
        Signal that the owned coroutine has started.
    release : asyncio.Event
        Signal that permits the owned coroutine to finish.

    Returns
    -------
    str
        Original value supplied to all waiters.
    """
    entered.set()
    await release.wait()
    return "original"


async def isolated_state(app: IApplication) -> WorkState:
    """Resolve state inside a child task's independent unit.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the test runner.

    Returns
    -------
    WorkState
        Object retained only to compare identity in the test.
    """
    async with app.beginScope():
        return await app.make(WorkState)


async def observe_closed_scope(app: IApplication, release: asyncio.Event) -> bool:
    """Check an inherited manager after its owner has closed it.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the test runner.
    release : asyncio.Event
        Signal that the owner has left its scope.

    Returns
    -------
    bool
        Whether the inherited manager is closed and resolution was rejected.
    """
    await release.wait()
    scope = app.getCurrentScope()
    assert scope is not None
    try:
        await app.make(WorkState)
    except RuntimeError:
        return not scope.isActive
    return False


class TestScopeOwnership(TestCase):
    """Verify child context, resource ownership, and stored coroutine cleanup."""

    async def testChildTaskIdentity(self, app: IApplication) -> None:
        """Share parent state and isolate independent child units.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Check both inherited and independently created managers.
        """
        async with app.beginScope():
            parent = await app.make(WorkState)
            async with asyncio.TaskGroup() as group:
                shared = group.create_task(app.make(WorkState))
                first = group.create_task(isolated_state(app))
                second = group.create_task(isolated_state(app))
            self.assertIs(shared.result(), parent)
            self.assertIsNot(first.result(), parent)
            self.assertIsNot(first.result(), second.result())

    async def testClosedInheritedContext(self, app: IApplication) -> None:
        """Reject scoped resolution from a child retaining a closed manager.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Join the deliberately delayed child before the test finishes.
        """
        release = asyncio.Event()
        async with asyncio.TaskGroup() as group:
            async with app.beginScope():
                child = group.create_task(observe_closed_scope(app, release))
            release.set()
        self.assertTrue(child.result())

    async def testOwnerClosesResource(self, app: IApplication) -> None:
        """Close an owned buffer after its scope discards the reference.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Check explicit cleanup using a standard context manager.
        """
        with io.StringIO() as resource:
            async with app.beginScope():
                app.instance(io.TextIOBase, resource)
                self.assertIs(await app.make(io.TextIOBase), resource)
            self.assertFalse(resource.closed)
        self.assertTrue(resource.closed)

    async def testUnstartedCoroutineCleanup(self) -> None:
        """Close discarded native coroutines without starting their bodies.

        Returns
        -------
        None
            Check replacement, clearing, and scope exit separately.
        """
        entered, release = asyncio.Event(), asyncio.Event()
        async with ScopeManager() as scope:
            replaced = delayed_value(entered, release)
            scope.set("value", replaced)
            scope.set("value", replaced)
            self.assertEqual(inspect.getcoroutinestate(replaced), inspect.CORO_CREATED)
            scope.set("value", "replacement")
            self.assertEqual(inspect.getcoroutinestate(replaced), inspect.CORO_CLOSED)
            cleared = delayed_value(entered, release)
            scope.set("value", cleared)
            scope.clear()
            self.assertEqual(inspect.getcoroutinestate(cleared), inspect.CORO_CLOSED)
            discarded = delayed_value(entered, release)
            scope.set("value", discarded)
        self.assertEqual(inspect.getcoroutinestate(discarded), inspect.CORO_CLOSED)
        self.assertFalse(entered.is_set())
        with self.assertRaises(RuntimeError):
            scope.set("value", "closed")
        with self.assertRaises(RuntimeError):
            async with scope:
                pass

    async def testReplacementDuringSharedResolution(self) -> None:
        """Preserve a replacement while joined waiters receive the old result.

        Returns
        -------
        None
            Verify that completion never overwrites an intervening change.
        """
        entered, release = asyncio.Event(), asyncio.Event()
        async with ScopeManager() as scope:
            scope.set("value", delayed_value(entered, release))
            async with asyncio.TaskGroup() as group:
                first = group.create_task(scope.get("value"))
                second = group.create_task(scope.get("value"))
                await entered.wait()
                scope.set("value", "replacement")
                release.set()
            self.assertEqual(first.result(), "original")
            self.assertEqual(second.result(), "original")
            self.assertEqual(await scope.resolve("value"), "replacement")
            self.assertIsNone(await scope.get("missing"))
            with self.assertRaises(KeyError):
                await scope.resolve("missing")

    async def testCompletionAfterClosure(self) -> None:
        """Reject successful publication after the owning scope has closed.

        Returns
        -------
        None
            Await the deliberately late completion and its expected error.
        """
        entered, release = asyncio.Event(), asyncio.Event()
        async with ScopeManager() as scope:
            scope.set("value", delayed_value(entered, release))
            waiter = asyncio.create_task(scope.get("value"))
            await entered.wait()
        release.set()
        with self.assertRaises(RuntimeError):
            await waiter

    async def testCancellationReachesSharedTask(self) -> None:
        """Propagate waiter cancellation to the scope's stored task.

        Returns
        -------
        None
            Retain the cancelled entry until the owner clears it.
        """
        entered, release = asyncio.Event(), asyncio.Event()
        async with ScopeManager() as scope:
            scope.set("value", delayed_value(entered, release))
            waiter = asyncio.create_task(scope.get("value"))
            await entered.wait()
            waiter.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await waiter
            stored = scope["value"]
            self.assertIsInstance(stored, asyncio.Task)
            self.assertTrue(stored.cancelled())
            with self.assertRaises(asyncio.CancelledError):
                await scope.get("value")
            scope.clear()
            self.assertIsNone(scope["value"])
```

Ejecuta `uv run orionis tests --start-dir=tests/container_docs/test_scope_ownership.py --no-panel`. Los `ScopeManager` privados prueban el recurso de bajo nivel de forma aislada; los servicios de aplicación se resuelven mediante la aplicación inyectada. Las tareas hijas y esperas deliberadamente tardías comprueban límites de error y finalizan antes de que la prueba termine.

```python
async def prepare_once(scope, prepare):
    async with scope.creationLock("report.index"):
        return await prepare()
```

<a id="scoped-context"></a>

## Contexto de bajo nivel

`orionis.container.context.scope.ScopedContext` expone métodos de clase para integraciones que administren contextos:

```text
getCurrentScope() -> object | None
setCurrentScope(scope: object) -> contextvars.Token
reset(token: contextvars.Token) -> None
```

`setCurrentScope()` devuelve el token del estado anterior y `reset()` lo restaura en el contexto correspondiente. Estas operaciones solo cambian el `ContextVar`: no activan, limpian ni cierran un `ScopeManager`. Un token inválido o usado desde otro contexto conserva los errores nativos de `contextvars`.

El mismo módulo publica las funciones `get_current_scope()`, `set_current_scope(scope)` y `reset_scope(token)` como accesos al mismo `ContextVar`. En código de aplicación, `beginScope()` y `getCurrentScope()` de `IApplication` ofrecen el recorrido habitual y administran el cierre.

Continúa con [Registro e invocación](/es/application/container/bindings-and-invocation) o [Proveedores y fachadas](/es/application/container/providers).

```python
from orionis.container.context.scope import ScopedContext


def inspect_context(scope):
    token = ScopedContext.setCurrentScope(scope)
    try:
        return ScopedContext.getCurrentScope() is scope
    finally:
        ScopedContext.reset(token)
```
