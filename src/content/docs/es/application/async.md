---
title: "Conectar código síncrono y asíncrono"
description: "Loop reúne la creación de loops, el despacho de callables y los puentes síncronos. Empieza por distinguir si tu código ya está dentro de un loop: esa decisión determina qué…"
editUrl: true
lastUpdated: false
---

Usa `await` dentro de un comando, controlador o job de Orionis: su runtime ya proporciona el bucle de eventos. `Loop` añade despacho de callables, creación de tareas y herramientas para administrar bucles. Para funcionalidades de la aplicación, espera a los colaboradores desde el controlador o servicio actual y en el loop de ese runtime. El comando siguiente es un diagnóstico opcional del despacho y la propiedad de tareas mediante la **CLI de la aplicación existente**, que administra el inicio y el cierre.

## Requisitos

- Python 3.14 o posterior y el entorno de Orionis existente en el proyecto.
- El `bootstrap/app.py` habitual de la aplicación y el descubrimiento de comandos en `app/console/commands`.
- Ningún proveedor AIO, extra, clave de configuración ni servicio externo. Importa `Loop` desde `orionis.aio`.

Para bucles nuevos, Orionis intenta usar `uvloop` fuera de Windows, `asyncio.ProactorEventLoop` en Windows cuando está disponible y después la opción predeterminada de asyncio. El paquete declara `uvloop>=0.23.0` fuera de Windows. Guarda la fábrica elegida en caché; no sustituye un bucle que ya esté ejecutándose.

## Inicio rápido

Guarda este archivo completo en `app/console/commands/docs_async_dispatch_command.py`. Conserva todos los registros actuales del bootstrap y de proveedores. El comando demuestra un callback bloqueante, uno asíncrono, otro que devuelve una corrutina y una tarea propia.

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Dispatch callbacks and own tasks on the CLI's running event loop."""

import asyncio
from collections.abc import Coroutine
from contextvars import ContextVar
from threading import get_ident
from time import sleep

from orionis.aio import Loop
from orionis.console.base import BaseCommand


operation_label: ContextVar[str] = ContextVar("docs_operation", default="missing")


def blocking_label(value: str) -> str:
    """Format a value in a worker with the copied operation context.

    Parameters
    ----------
    value : str
        Label to format.

    Returns
    -------
    str
        Operation prefix and uppercase label.
    """
    sleep(0.01)
    return f"{operation_label.get()}:{value.upper()}"


async def format_label(value: str) -> str:
    """Format a label on the caller's loop.

    Parameters
    ----------
    value : str
        Label to format.

    Returns
    -------
    str
        Uppercase label.
    """
    await asyncio.sleep(0)
    return value.upper()


def defer_formatting(value: str) -> Coroutine[None, None, str]:
    """Return a coroutine for the original loop to await.

    Parameters
    ----------
    value : str
        Label to format later.

    Returns
    -------
    collections.abc.Coroutine
        Formatting coroutine, still unstarted.
    """
    return format_label(value)


async def read_operation() -> str:
    """Read the context captured when this task was created.

    Returns
    -------
    str
        Current operation label.
    """
    await asyncio.sleep(0)
    return operation_label.get()


class DocsAsyncDispatchCommand(BaseCommand):
    """Use Loop without starting another application or event loop."""

    signature: str = "docs:async-dispatch"
    description: str = "Dispatch callbacks on the current runtime."
    timestamps: bool = False

    async def handle(self) -> int:
        """Await callbacks and retain the scheduled task until completion.

        Returns
        -------
        int
            Zero after current-loop and dispatch checks pass.
        """
        current = asyncio.get_running_loop()
        assert Loop.isLoopRunning()
        assert Loop.getEventLoop() is current
        with Loop.eventLoopContext() as borrowed:
            assert borrowed is current
        assert not current.is_closed()
        assert await Loop.execute(get_ident) != get_ident()
        token = operation_label.set("docs-42")
        task = Loop.createTask(read_operation(), name="docs-operation")
        try:
            operation_label.set("docs-43")
            self.writeLine(await Loop.execute(blocking_label, "book"))
            assert await Loop.execute(format_label, "lamp") == "LAMP"
            assert await Loop.execute(defer_formatting, "desk") == "DESK"
            assert await task == "docs-42"
            self.writeLine(f"{task.get_name()}: {task.result()}")
        finally:
            operation_label.reset(token)
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        return 0
```

Desde la raíz del proyecto:

```shell
uv run --no-sync orionis docs:async-dispatch
```

La salida esperada es `docs-43:BOOK` y `docs-operation: docs-42`, código de salida `0`. El worker ve el contexto copiado al ejecutar `execute()`; la tarea ve el contexto capturado al crearla. El bucle actual sigue abierto y pertenece a la CLI.

## Elegir el punto de entrada correcto

| Situación | Operación |
| --- | --- |
| Función asíncrona conocida en comando/controlador/job | `await operation(...)` |
| Callable bloqueante o elegido dinámicamente | `await Loop.execute(callback, ...)` |
| Corrutina concurrente en el bucle actual | `task = Loop.createTask(work())` y después esperar la tarea |
| Inspeccionar el bucle actual | `Loop.getEventLoop()` y `Loop.isLoopRunning()` |
| Integración de host en un límite síncrono sin bucle en ejecución | `Loop.run(coro)` o `Loop.runSync(coro)` |

### Propiedad de recursos

Conserva las tareas y recoge su resultado, error o cancelación antes de que la operación responsable libere su ámbito y recursos. `Loop.createTask()` se integra con un runtime de fallos activo de Orionis, que observa los fallos de tareas supervisadas y participa en el cierre. Fuera de ese contexto usa `asyncio.create_task()`. La supervisión no persiste una tarea ni añade reintentos. Usa [colas](/es/queues) para trabajos duraderos y [tareas de respuesta en segundo plano](/es/queues/background-tasks/response-tasks) para trabajo asociado a una respuesta HTTP.

## Conceptos principales

### Loop de punto de entrada frente al loop actual

En código asíncrono de la aplicación, `Loop.getEventLoop()` devuelve el bucle en ejecución en el hilo que llama. Fuera de código asíncrono reutiliza el registro abierto de asyncio de ese hilo, o crea y registra un bucle. Quien llama es responsable del bucle creado por esa consulta; no se cierra automáticamente. Un registro cerrado se considera ausente. La consulta sigue el registro de asyncio, no una caché separada de bucles.

### Puente de callables

`execute()` recibe el **callable**, no un objeto corrutina. Una función reconocida por `inspect.iscoroutinefunction` se ejecuta y se espera en el bucle del consumidor. Otros callables se ejecutan en el executor predeterminado de ese bucle con una copia de los valores `ContextVar` del consumidor. Si el worker devuelve un awaitable, se espera en el bucle original. Cada rama resuelve un nivel de awaitable.

El `__call__` asíncrono de un objeto puede pasar por el executor antes de esperar su corrutina devuelta. Las corrutinas basadas en generadores son awaitables; los generadores ordinarios se devuelven sin modificar. Cambiar la asignación de un `ContextVar` en un worker no la cambia en el consumidor, aunque los valores mutables del contexto pueden seguir compartidos. Mantén clientes, conexiones y futuros ligados a un bucle en su bucle propietario; un futuro pendiente devuelto desde un worker debe pertenecer al bucle que lo espera.

### Puente síncrono de corrutinas

`runSync(coro)` delega en `run(coro)` en el hilo que llama. Ambos requieren un objeto corrutina nativo y un hilo sin bucle en ejecución. Crean un bucle nuevo propio aunque haya uno inactivo registrado, esperan el resultado y realizan la limpieza. No trasladan la ejecución a otro hilo. Usa `await` habitual en código asíncrono de la aplicación.

### Propiedad y limpieza del loop

`eventLoopContext()` toma prestado un bucle abierto registrado, incluido uno en ejecución y otro obtenido previamente con `getEventLoop()`. Deja intactos los bucles prestados y sus tareas. Los contextos anidados toman prestado el bucle externo.

Sin un registro abierto, el contexto crea y administra un bucle mediante `asyncio.Runner`. La limpieza propia cancela y espera las tareas pendientes, finaliza generadores asíncronos, apaga el executor predeterminado y cierra el bucle; después restaura el registro abierto anterior o lo borra. Deja el bucle propio abierto y detenido al salir del contexto; cerrarlo prematuramente o dejarlo en ejecución produce `RuntimeError`.

Solo en un hilo síncrono nuevo sin bucle registrado. Nunca cierres un bucle prestado por otro proceso.

```python
from orionis.aio import Loop


def use_owned_loop():
    loop = Loop.getEventLoop()
    try:
        return loop.is_running()
    finally:
        loop.close()
```

## Flujos de trabajo comunes

### Iniciar una CLI o un script

Ejecuta funciones de la aplicación mediante comandos nativos, como arriba. La CLI de Orionis usa internamente `Loop.run` para entrar en la ejecución asíncrona de comandos. Un host que integra Orionis en un límite síncrono del proceso puede usar esa API si no hay un bucle en ejecución en su hilo; también debe respetar el inicio y cierre de la aplicación. Consulta el [ciclo de vida](/es/application/lifecycle).

### Llamar código bloqueante desde código async

Espera `Loop.execute(blocking_label, "book")` dentro del bucle existente del comando. La función se ejecuta en el executor predeterminado mientras otras corrutinas pueden avanzar. Pasa los argumentos explícitamente; `execute()` no inyecta dependencias del contenedor. No crea un pool privado ni un límite de admisión. Para un presupuesto acotado de workers, consulta las [utilidades de concurrencia](/es/utilities/helpers/concurrency).

### Programar trabajo concurrente

`createTask()` es síncrono y programa de inmediato. No esperes su creación. Guarda la `asyncio.Task` devuelta y después espérala para obtener su resultado. Las corrutinas deben ceder el control para permitir avance concurrente. Una tarea hija hereda normalmente el contexto y la referencia al ámbito actual; termínala antes de cerrar ese ámbito.

### Adaptar una operación async a un contrato síncrono

Reserva `runSync()` para un adaptador síncrono del host cuyo hilo no tenga bucle en ejecución. Si ese hilo ya ejecuta un bucle, la llamada produce `RuntimeError` en vez de bloquear o crear un hilo auxiliar. La corrutina rechazada sigue siendo tu responsabilidad: debes esperarla o cerrarla. Llevar al executor un wrapper síncrono de código asíncrono no vuelve seguros en un bucle nuevo los recursos ligados a otro bucle.

## Ejemplos

### Despachar callables sync y async mediante una sola interfaz

El comando inicial ejecuta `blocking_label`, `format_label` y `defer_formatting` mediante el mismo método público. Comprueba que el despacho síncrono usa otro hilo, que las corrutinas devueltas terminan en el bucle del consumidor y que tomar prestado el bucle actual no lo cierra.

### Crear e identificar una tarea

Para el ejemplo de cancelación, guarda `app/console/commands/docs_async_cancel_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Cancel and drain a task owned by one command."""

import asyncio

from orionis.aio import Loop
from orionis.console.base import BaseCommand


async def wait_for_release(started: asyncio.Event, cleaned: asyncio.Event) -> None:
    """Wait for cancellation and publish cleanup completion.

    Parameters
    ----------
    started : asyncio.Event
        Signal that the coroutine has started.
    cleaned : asyncio.Event
        Signal that its finally block has run.

    Returns
    -------
    None
        Publish cleanup completion when the owned operation ends.
    """
    try:
        started.set()
        await asyncio.Event().wait()
    finally:
        cleaned.set()


class DocsAsyncCancelCommand(BaseCommand):
    """Keep task cancellation within the operation that owns it."""

    signature: str = "docs:async-cancel"
    description: str = "Cancel and await an owned task."
    timestamps: bool = False

    async def handle(self) -> int:
        """Wait for startup, cancel the task and await its cleanup.

        Returns
        -------
        int
            Zero after cleanup completes.
        """
        started = asyncio.Event()
        cleaned = asyncio.Event()
        task = Loop.createTask(
            wait_for_release(started, cleaned), name="docs-cancellation",
        )
        try:
            await started.wait()
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        assert task.cancelled()
        assert cleaned.is_set()
        self.writeLine("cancelled and cleaned")
        return 0
```

```shell
uv run --no-sync orionis docs:async-cancel
```

Salida esperada: `cancelled and cleaned`, código de salida `0`. Cancelar solicita terminar; esperar la tarea permite ejecutar su bloque `finally` antes de finalizar el comando. Gestiona `CancelledError` solo en el límite que cancela y recoge deliberadamente la tarea. Deja propagar la cancelación desde las operaciones ordinarias.

### Llevar una operación async a código síncrono

Los puentes síncronos son herramientas de integración del host. En un comando asíncrono, espera directamente la operación para mantener sus clientes, tareas y recursos en el bucle de la CLI. Ejecutar funciones de la aplicación no requiere otra instancia de aplicación, inicio manual de la aplicación ni un segundo bucle de eventos.

### Manejar un uso inválido del punto de entrada

`run` valida su entrada antes de comprobar el estado del bucle. Pasar una función, tarea, futuro, corrutina basada en generador o valor simple produce `TypeError("A coroutine object is required")`. Pasar una corrutina nativa cuando ya se ejecuta un bucle produce `RuntimeError` y deja la corrutina sin consumir. Su creador debe esperarla o cerrarla. La misma regla de propiedad se aplica si se rechaza programar una corrutina creada.

## Configuración

No hay variables de entorno ni ajustes de aplicación AIO, extra de instalación separado ni sustitución pública de la fábrica de bucles. Importar `orionis.aio` no inicia aplicaciones, bucles ni executors. La capacidad y el cierre de workers pertenecen al executor predeterminado del bucle real. La detección de fábrica se guarda en caché para el proceso; el registro de bucles de asyncio es por hilo.

## Integración con Orionis

Las entradas CLI administran su bucle y el ciclo de vida de la aplicación. `Loop.execute` también facilita trabajo síncrono en renderizado de correo y transportes. `Loop.createTask` usa el [runtime de fallos](/es/exceptions/contexts-and-transports) activo cuando existe en la operación actual; en otro caso programa directamente con asyncio. Deja la gestión del ciclo de vida de la aplicación en manos del runtime que invoca tu handler.

## Errores y casos límite

- Pasar un objeto no callable a `execute()` esperado produce `TypeError("The provided object is not callable")`. Los errores de argumentos y de la operación se propagan sin modificar.
- La cancelación de un callable asíncrono sigue su cadena de espera habitual. Cancelar mientras se espera un worker del executor puede omitir trabajo en cola si la comprobación de inicio lo detecta primero. Un callable síncrono ya en ejecución puede terminar y producir efectos después de que el consumidor reciba `CancelledError`.
- Al abandonar la espera del executor, `Loop` observa el resultado tardío. Cierra corrutinas abandonadas y otros awaitables con `close()` síncrono. Solicita cancelar futuros o tareas abandonados en su bucle propietario abierto cuando es posible. Un fallo que se adelanta a esa cancelación sigue siendo observado.
- Los errores tardíos del worker o de limpieza llegan al runtime de fallos activo, o al gestor de excepciones del bucle original si no hay runtime. Mantén vivo el bucle hasta terminar el trabajo y la limpieza de los que dependa tu operación. Cancelar no revierte los efectos del worker.
- Las excepciones de la corrutina, incluida la cancelación, y `KeyboardInterrupt` se propagan mediante `run()` y `runSync()`.

## Rendimiento y concurrencia

La detección de fábrica usa un bloqueo la primera vez y después una vía rápida en caché. El registro del bucle corresponde al hilo que llama. `execute()` comparte el executor predeterminado del bucle y no garantiza capacidad por carga de trabajo. `runSync()` no tiene un pool compartido que serialice hilos independientes. Los recursos ligados a un bucle siguen perteneciendo a su bucle original.

## API pública

### `Loop`

Importa con `from orionis.aio import Loop`; llama los métodos sobre la clase. Estos siete métodos forman la API pública.

#### `getEventLoop()`

`Loop.getEventLoop() -> asyncio.AbstractEventLoop` devuelve el bucle en ejecución, después uno abierto registrado o crea y registra uno. Quien llama administra la limpieza de un bucle recién creado.

```python
from orionis.aio import Loop


async def inspect_loop():
    loop = Loop.getEventLoop()
    return loop.is_running()
```

#### `run(coro)`

`Loop.run(coro: Coroutine[Any, Any, T]) -> T` ejecuta una corrutina nativa en un bucle nuevo propio en el hilo que llama. Rechaza un bucle ya en ejecución. La limpieza del Runner restaura el registro abierto anterior. Sirve para entradas síncronas del host.

```python
from orionis.aio import Loop


async def total():
    return sum([5, 8])


if __name__ == "__main__":
    print(Loop.run(total()))
```

#### `execute(func, /, *args, **kwargs)`

`await Loop.execute(func, /, *args, **kwargs)` despacha el callable posicional y reenvía argumentos. Espera directamente funciones de corrutina; otros callables usan el executor predeterminado y después espera un resultado awaitable en el bucle del consumidor. Cada vía resuelve un nivel.

```python
from orionis.aio import Loop


async def read_report(path):
    return await Loop.execute(path.read_text, encoding="utf-8")
```

#### `eventLoopContext()`

`with Loop.eventLoopContext() as loop:` toma prestado un bucle abierto o crea uno administrado por Runner. Solo el caso propio espera tareas, apaga el executor y cierra el bucle. El comando inicial comprueba el caso prestado.

```python
from orionis.aio import Loop


with Loop.eventLoopContext() as loop:
    print(loop.is_running(), loop.is_closed())
```

#### `isLoopRunning()`

`Loop.isLoopRunning() -> bool` indica si se ejecuta un bucle en el hilo que llama. Un bucle registrado inactivo o en ejecución en otro hilo no cuenta.

```python
from orionis.aio import Loop


def host_can_start_loop():
    return not Loop.isLoopRunning()
```

#### `createTask(coro, *, name=None)`

`Loop.createTask(coro, *, name=None) -> asyncio.Task[T]` programa una corrutina en el bucle actual en ejecución y vuelve inmediatamente. `name` es opcional y solo por palabra clave. Conserva y espera la tarea. Sin bucle en ejecución, programar produce `RuntimeError`.

```python
import asyncio
from orionis.aio import Loop


async def read_status():
    task = Loop.createTask(asyncio.sleep(0, result="ready"), name="status")
    return await task
```

#### `runSync(coro)`

`Loop.runSync(coro: Coroutine[Any, Any, T]) -> T` delega en `run()` con la misma validación, hilo, limpieza y errores. Los consumidores asíncronos usan `await` directamente.

```python
import asyncio
from orionis.aio import Loop


def check_from_sync_host():
    if Loop.isLoopRunning():
        raise RuntimeError("Use await inside an active loop")
    return Loop.runSync(asyncio.sleep(0, result="ready"))
```

## Referencia de implementación para extensiones

El `__init__.py` del paquete exporta `Loop` de forma diferida; `loop.py` implementa selección de fábrica, despacho y propiedad. La liberación de resultados de workers usa las utilidades de concurrencia. Las pruebas del código cubren consulta en el hilo actual, préstamo, limpieza de Runner, propagación de contexto, consumidores concurrentes y carreras de cancelación. Los valores de plataforma anteriores describen la implementación; valida una integración de host en su plataforma de despliegue.
