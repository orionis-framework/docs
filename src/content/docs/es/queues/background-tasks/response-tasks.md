---
title: "Ejecutar acciones después de responder"
description: "Ejecuta callbacks ordenados de respuesta y comprobaciones con comandos nativos dentro de una aplicación Orionis existente."
editUrl: true
lastUpdated: false
---

Usa `orionis.background` para efectos secundarios breves cuya pérdida sea aceptable. Cada callback se ejecuta dentro del proceso de la aplicación actual. Una tarea de respuesta no tiene broker, registro persistido del trabajo, reintento automático ni worker independiente. Elige una [cola persistente](/es/queues) si el trabajo debe sobrevivir a un reinicio o reintentarse.

## Requisitos

- Python 3.14 o posterior y el entorno instalado de Orionis de la aplicación existente. Consulta los [prerrequisitos compartidos de aplicación](/es/queues#queues-demo) para comprobar CLI y bootstrap; background no necesita preparar SQL ni ejecutar un worker de queues.
- El bootstrap existente debe cargar el archivo de rutas API usado abajo y descubrir `app/console/commands` para el comando. Si el proyecto redefine esas rutas, usa las que tiene registradas.
- Conserva el entorno, los proveedores y la configuración de logging de la aplicación. La CLI y el servidor HTTP gestionan inicio y cierre; los callbacks no requieren otro bootstrap.
- El ejemplo HTTP solo utiliza directorios temporales locales recién creados. No intervienen servicios externos, notificaciones ni datos de usuarios.

## Inicio rápido

El [primer ejemplo de respuesta](/es/queues/background-tasks#devolver-una-respuesta-con-una-acción-breve-posterior) contiene un controlador y su ruta completos. El siguiente añade dos callbacks observables. Guarda **todo** este módulo en `app/http/controllers/background_receipt_demo_controller.py`:

```python
"""Observe ordered callbacks with an owned local marker."""

import asyncio
from pathlib import Path
from tempfile import mkdtemp

from orionis.background import BackgroundTasks
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class BackgroundReceiptDemoRecorder:
    """Write the marker owned by one demonstration request."""

    def record(self, *, marker: Path) -> None:
        """Write the first marker from the executor worker.

        Parameters
        ----------
        marker : pathlib.Path
            New marker reserved by the current demonstration request.

        Returns
        -------
        None
            Create the first ordered marker.
        """
        marker.write_text("recorded\n", encoding="utf-8")

    async def finish(self, *, marker: Path) -> None:
        """Finish the marker after a cooperative demonstration delay.

        Parameters
        ----------
        marker : pathlib.Path
            Marker written by the preceding callback.

        Returns
        -------
        None
            Replace the marker with the completed ordered result.
        """
        await asyncio.sleep(0.2)
        await asyncio.to_thread(
            marker.write_text, "recorded\nfinished\n", encoding="utf-8",
        )


class BackgroundReceiptDemoController(BaseController):
    """Return an accepted response with two ordered local callbacks."""

    def __init__(self, recorder: BackgroundReceiptDemoRecorder) -> None:
        """Retain the service resolved by controller injection.

        Parameters
        ----------
        recorder : BackgroundReceiptDemoRecorder
            Stateless service constructed by the application container.

        Returns
        -------
        None
            Keep the bound service for the response callbacks.
        """
        self._recorder = recorder

    async def store(self) -> JSONResponse:
        """Reserve a unique marker and attach the ordered callbacks.

        Returns
        -------
        JSONResponse
            Report the marker path and its absence before execution.
        """
        directory = Path(mkdtemp(prefix="orionis-background-webdocs-"))
        marker = directory / "receipt.txt"
        tasks = BackgroundTasks()
        tasks.addTask(self._recorder.record, marker=marker)
        tasks.addTask(self._recorder.finish, marker=marker)
        return JSONResponse(
            {"accepted": True, "marker": str(marker), "exists_before": marker.exists()},
            status_code=202,
        ).withBackground(tasks)
```

Añade este registro al archivo de rutas API que ya tienes configurado, normalmente `routes/api.py`:

```python
from app.http.controllers.background_receipt_demo_controller import BackgroundReceiptDemoController
from orionis.support.facades import Route


Route.post("/api/docs/background-receipt", [BackgroundReceiptDemoController, "store"])
```

Desde la raíz de la aplicación:

Usa el servidor de la aplicación que ya está en ejecución y el archivo de rutas que carga. Si tu despliegue cachea metadatos de rutas, sigue su procedimiento habitual de actualización al añadir esta acción. Las peticiones opcionales siguientes ilustran un origen local: usa el origen y la autenticación de tu aplicación actual.

Ejecuta esta comprobación en una segunda terminal PowerShell:

```powershell
$receipt = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/docs/background-receipt
$receipt
Start-Sleep -Milliseconds 500
Get-Content -LiteralPath $receipt.marker
```

La respuesta usa estado `202` e informa `accepted=True`, una ruta temporal nueva y `exists_before=False`. Al finalizar, el archivo contiene `recorded` y `finished` en líneas separadas. Su ausencia en el controlador demuestra que construir la colección no la ejecutó. La espera de 0.2 segundos solo hace visible el trabajo diferido; la planificación del cliente puede hacer que el marcador ya esté completo al inspeccionarlo.

Cada llamada posee un directorio temporal nuevo. Cuando su marcador contenga ambas líneas, elimina únicamente el marcador de esa invocación y su directorio ya vacío:

```powershell
Remove-Item -LiteralPath $receipt.marker
Remove-Item -LiteralPath (Split-Path -Parent $receipt.marker)
```

Para comparar RSGI opcionalmente, usa una instancia de desarrollo cuya interfaz controles y repite solo esta petición y la limpieza de sus marcadores propios. Conserva la gestión habitual de la aplicación en ejecución. La acción de diagnóstico devuelve una ruta local absoluta y pertenece únicamente a ese ejercicio local.

## Preparar dependencias antes de diferir la tarea

Orionis inyecta `BackgroundReceiptDemoRecorder` en el constructor del controlador. Los callbacks reciben únicamente el `marker` explícito de `addTask()`. `BackgroundTask` no resuelve anotaciones del callback, construye servicios ni invoca métodos del contenedor. Pasa un método ya vinculado o un callable con sus dependencias preparadas.

El recorder no conserva estado. El método síncrono `record()` trabaja en un hilo del ejecutor; `finish()` async se ejecuta en el loop activo y delega la escritura mediante `asyncio.to_thread()`. Un servicio con una conexión de base de datos ligada al loop no debe usarse desde un callback síncrono del ejecutor. Abre los recursos propios del callback dentro de él, úsalos en el hilo adecuado y ciérralos antes de terminar.

## Diseñar un efecto secundario fiable

Pasa identificadores estables y datos inmutables en lugar de una request, sesión o subida temporal mutable. Los argumentos del constructor se retienen por referencia, sin serialización ni copia profunda. Una mutación posterior puede cambiar lo que observa el callback. Confirma las transacciones necesarias y termina los cambios de sesión antes de devolver la respuesta; no existe un hook automático posterior al commit y el middleware de respuesta puede haber guardado ya la sesión.

Si el callback falla tras comenzar la respuesta, el cliente puede tener ya un estado `202`. Registrar la excepción no retira ese estado. Aplica tu política de recuperación dentro del callable o usa una cola persistente. Haz idempotentes las operaciones repetibles: una segunda ejecución manual repite el efecto y un fallo de logging puede ocurrir después de que el efecto tenga éxito.

Para extender tareas de respuesta, hereda de `BackgroundTask` y redefine `async __call__()`. La respuesta HTTP comprueba esa clase base concreta; implementar solo `IBackgroundTask` no basta.

## Conceptos principales

### Trabajo diferido de respuesta

Una respuesta tiene un solo campo `background`. Acepta `BackgroundTask`, subclases como `BackgroundTasks` o `None`. `response.withBackground(task)` reemplaza ese campo y devuelve la misma respuesta; `withBackground(None)` lo vacía. Construir o adjuntar una tarea no ejecuta el callback. Deja que el adaptador invoque `runBackground()` en una ruta HTTP; llamarlo tú mismo ejecutaría antes del envío y podría repetir el trabajo posteriormente.

### Clasificación de callables

El constructor clasifica el callable una vez. Las funciones corrutina, objetos con `__call__` async y wrappers `functools.partial` de estos se ejecutan y esperan en el event loop actual. Los demás callables se ejecutan mediante `run_in_executor(None, ...)` en el ejecutor predeterminado del loop, conservando argumentos posicionales y nombrados. Si un callable síncrono devuelve un awaitable, Orionis espera ese resultado de vuelta en el loop. Descarta el resultado final; `await task()` y `await task.run()` devuelven `None`.

El trabajo del ejecutor recibe una copia de los bindings `contextvars` del llamador. Cambiar un binding en el worker no cambia el del llamador. La copia de contexto es superficial: los valores mutables pueden seguir apuntando a objetos compartidos. No hace seguros los servicios entre hilos ni transfiere la propiedad de recursos ligados al loop.

### Colecciones ordenadas

`BackgroundTasks(source)` copia la secuencia de origen en su lista pública mutable `tasks`. Es un snapshot de la secuencia al construir, que conserva los mismos objetos de tarea. La ejecución recorre la lista actual; **no** toma un snapshot nuevo en cada ejecución. Completa la colección antes de devolverla o ejecutarla y evita la mutación concurrente.

`addTask()` añade un callable envuelto. Cada ejecución espera los elementos secuencialmente en orden de inserción y se detiene ante el primer error o cancelación. No crea un task group ni aporta ejecución paralela. Una colección vacía no hace nada. La ejecución conserva los elementos, por lo que una segunda invocación comienza de nuevo por el primero. Puedes anidar colecciones directamente en la secuencia del constructor o como callable de `addTask()`.

## Flujos de trabajo comunes

### Ejecutar una acción después de una respuesta

Usa el [controlador y su ruta completos](/es/queues/background-tasks) con `background=BackgroundTask(...)`. Devuelve la respuesta a través de la ruta existente para que el adaptador gestione el envío y el ciclo del callback.

### Agrupar acciones relacionadas

Usa el controlador completo del marcador mostrado arriba. `record()` termina antes de que comience `finish()`. Si deben intentarse acciones independientes aunque una falle, maneja esos fallos deliberadamente dentro de los callbacks o despacha trabajos persistentes independientes.

### Ejecutar una tarea manualmente

Usa un comando nativo async dentro del ciclo de la aplicación existente. No necesitas otro event loop ni instancia de aplicación. El siguiente comando comprueba callbacks síncronos y async, un awaitable devuelto por una función síncrona, el snapshot del constructor, la repetición, el contexto copiado y la interrupción tras un error.

## Ejemplos

### Construir una colección ordenada

El ejemplo HTTP del marcador es el flujo completo con colección ordenada. El comando de abajo comprueba el mismo orden sin HTTP. Guarda este archivo completo en `app/console/commands/background_docs_demo_command.py`:

```python
# ruff: noqa: PLR2004, S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Check background execution through the application's native CLI."""

import threading
from collections.abc import Awaitable
from contextvars import ContextVar

from orionis.background import BackgroundTask, BackgroundTasks
from orionis.console.base import BaseCommand

BACKGROUND_DEMO_CONTEXT: ContextVar[str] = ContextVar(
    "background_docs_demo", default="unset",
)


def record_background_event(events: list[str], *, event: str) -> None:
    """Append a synchronous event using an explicit keyword argument.

    Parameters
    ----------
    events : list[str]
        Ordered events owned by the current command invocation.
    event : str
        Label to append from the executor worker.

    Returns
    -------
    None
        Append one event.
    """
    events.append(event)


async def record_background_async(events: list[str], *, event: str) -> None:
    """Append an asynchronous event on the active loop.

    Parameters
    ----------
    events : list[str]
        Ordered events owned by the current command invocation.
    event : str
        Label to append on the event loop.

    Returns
    -------
    None
        Append one event.
    """
    events.append(event)


def make_background_awaitable(events: list[str]) -> Awaitable[None]:
    """Return a coroutine from a synchronous executor callback.

    Parameters
    ----------
    events : list[str]
        Ordered events owned by the current command invocation.

    Returns
    -------
    collections.abc.Awaitable[None]
        Coroutine for Orionis to await back on the active loop.
    """
    return record_background_async(events, event="awaitable")


def inspect_background_context(observed: dict[str, object]) -> None:
    """Inspect copied bindings and change only the worker's binding.

    Parameters
    ----------
    observed : dict[str, object]
        Result container inspected after the worker completes.

    Returns
    -------
    None
        Record the worker thread and inherited context value.
    """
    observed["context"] = BACKGROUND_DEMO_CONTEXT.get()
    observed["thread"] = threading.get_ident()
    BACKGROUND_DEMO_CONTEXT.set("worker-only")


def fail_background_demo() -> None:
    """
    Raise the deliberate demonstration error.

    Returns
    -------
    None
        Raise the controlled error before returning a value.

    Raises
    ------
    RuntimeError
        Signal the expected failure used to check collection ordering.
    """
    message = "expected background demo failure"
    raise RuntimeError(message)


class BackgroundDocsDemoCommand(BaseCommand):
    """Exercise callbacks inside the current application's console lifecycle."""

    signature: str = "docs:background-demo"
    description: str = "Check ordered callbacks, context and failure propagation."
    timestamps: bool = False

    async def handle(self) -> int:
        """Verify the callbacks without starting another application or loop.

        Returns
        -------
        int
            Zero after the assertions and the expected handled failure.
        """
        events: list[str] = []
        source = [BackgroundTask(record_background_event, events, event="sync")]
        tasks = BackgroundTasks(source)
        source.clear()
        tasks.addTask(record_background_async, events, event="async")
        tasks.addTask(make_background_awaitable, events)
        assert events == []
        assert len(tasks.tasks) == 3
        assert await tasks.run() is None
        assert events == ["sync", "async", "awaitable"]
        self.writeLine(f"events={events}")
        await tasks()
        assert events == ["sync", "async", "awaitable"] * 2
        self.writeLine("source_snapshot=True; repeat=True")

        observed: dict[str, object] = {}
        token = BACKGROUND_DEMO_CONTEXT.set("demo")
        try:
            await BackgroundTask(inspect_background_context, observed).run()
            assert observed["context"] == "demo"
            assert observed["thread"] != threading.get_ident()
            assert BACKGROUND_DEMO_CONTEXT.get() == "demo"
            self.writeLine("context=demo; caller_context=demo; worker_thread=True")
        finally:
            BACKGROUND_DEMO_CONTEXT.reset(token)

        failures = BackgroundTasks()
        failures.addTask(fail_background_demo)
        failures.addTask(record_background_event, events, event="skipped")
        try:
            await failures.run()
        except RuntimeError as error:
            assert str(error) == "expected background demo failure"  # noqa: PT017
            assert "skipped" not in events
            self.writeLine(f"failure={error}; skipped=True")
        else:
            message = "The deliberate failure did not propagate"
            raise AssertionError(message)
        return 0
```

### Ejecutar manualmente en un contexto async de Orionis

Ejecuta el comando desde la **raíz de la aplicación existente**, después de guardar el módulo:

```shell
uv run --no-sync orionis optimize:clear
uv run --no-sync orionis docs:background-demo --help
uv run --no-sync orionis docs:background-demo
```

Salida esperada del comando, además de los logs habituales de la aplicación:

```text
events=['sync', 'async', 'awaitable']
source_snapshot=True; repeat=True
context=demo; caller_context=demo; worker_thread=True
failure=expected background demo failure; skipped=True
```

El comando devuelve código de salida `0` tras capturar el `RuntimeError` deliberado. Su reporte de error en los logs configurados de la aplicación es esperado. La CLI aporta el loop activo, el ámbito de aplicación y el logger, y luego realiza su cierre normal.

### Conservar argumentos con nombre en trabajo síncrono

El comando completo pasa `event="sync"` a `record_background_event`. Orionis usa un callable vinculado al despachar al ejecutor, por lo que el argumento nombrado llega al worker. Pasa la función, no el resultado de llamarla. `make_background_awaitable()` muestra la fábrica síncrona admitida cuya corrutina devuelta se espera en el loop.

### Manejar un fallo en el límite de ejecución

La colección `failures` del comando captura el `RuntimeError` original alrededor de `await failures.run()`. El elemento posterior `"skipped"` nunca se ejecuta. Los errores ordinarios se reportan en una operación aislada `background` del [sistema central de excepciones](/es/exceptions), cuando está disponible, y se vuelven a lanzar. Sin ese runtime, `Log.error()` actúa como alternativa. Un logger alternativo fallido conserva la excepción original del callback.

El trabajo exitoso intenta escribir `Log.info()`. Si falla ese registro de éxito, su excepción se propaga después de que el trabajo ya se ejecutó. Mantén disponible el logger habitual durante la ejecución manual y no interpretes cualquier error propagado como prueba de que el efecto no ocurrió.

```python
from orionis.support.facades import Log
from orionis.background import BackgroundTask


async def check_delivery(task: BackgroundTask):
    try:
        await task.run()
    except Exception:
        Log.error("Receipt callback failed")
        raise
    Log.info("Receipt callback finished")
```

## Configuración

Este módulo no consume claves de configuración ni variables de entorno y no define proveedor ni binding del contenedor. Utiliza las políticas habituales de logging y fallos de la aplicación. El tamaño y cierre del ejecutor pertenecen al event loop activo. La CLI y el servidor existentes gestionan esos recursos.

## Integración con Orionis

El adaptador espera `runBackground()` al final de una ruta de respuesta apta cuyo envío tuvo éxito. «Éxito» describe el avance del adaptador; no confirma recepción por parte del cliente.

| Ruta de respuesta | Límite para ejecutar background |
| --- | --- |
| ASGI con cuerpo en memoria o vacío | Después del framing final de cuerpo exitoso. |
| ASGI con stream ordinario o archivo | Tras la iteración, la limpieza exitosa del iterador y el framing final del cuerpo. |
| RSGI con cuerpo en memoria, vacío, archivo o rango de archivo | Después de entregar la respuesta a la operación del protocolo nativo. Entregar un archivo al protocolo no espera la recepción del cliente. |
| RSGI con stream ordinario | Después de iterar y limpiar con éxito el iterador. |
| SSE en ambos adaptadores | Tras completar el stream y limpiar el productor con éxito. Una desconexión observada antes omite el callback; un fallo de envío, productor o limpieza también puede impedirlo. |
| `HEAD` en ambos adaptadores | Tras el framing de cuerpo vacío y la limpieza del stream. Se cierra una fuente SSE sin iniciar y el callback aún puede ejecutarse en la ruta exitosa. |

Para una ruta admitida, el kernel conserva su ámbito y su cupo de capacidad de solicitudes hasta que el adaptador termina de esperar el trabajo de background. La limpieza de la request ocurre después de esa espera. Un callback largo puede agotar la capacidad de solicitudes por worker aunque el transporte ya haya aceptado el cuerpo. Consulta [HTTP](/es/http) para las políticas de admisión y streaming. Ninguno de estos límites promete ejecutar el callback después de una desconexión o del fin del proceso.

Prueba este paso de forma aislada. Los adaptadores HTTP lo ejecutan automáticamente.

```python
from orionis.background import BackgroundTask
from orionis.http import JSONResponse


async def test_adapter():
    events = []
    response = JSONResponse({"ok": True})
    response.withBackground(BackgroundTask(events.append, "sent"))
    await response.runBackground()
    assert events == ["sent"]
```

## Errores y casos límite

- Los errores de callability y argumentos del callback generalmente se difieren hasta ejecutar. Un callable inválido puede construirse con éxito y luego lanzar `TypeError` al esperarlo.
- El primer error o cancelación detiene la colección. No hay reintento automático, persistencia ni rollback.
- `asyncio.CancelledError` se propaga como control de flujo. Los callbacks async y resultados awaitable siguen la cancelación normal mientras se esperan.
- Si se cancela mientras se espera trabajo síncrono del ejecutor, se espera a que termine el worker enviado, incluso si seguía en la cola del ejecutor, antes de propagar. No se detiene el hilo por la fuerza. Un awaitable devuelto tras cancelar se libera cuando es posible en vez de ejecutarlo: se cierran las corrutinas nativas, se solicita cancelar futures en su loop propietario cuando es posible y los awaitables personalizados necesitan `close` síncrono para esa limpieza.
- Con un runtime de fallos activo, los errores tardíos del worker pueden observarse como `cancelled_work` y los de limpieza del resultado como `cancelled_cleanup`. Esta limpieza no aporta ejecución durable ni recuperación.
- Los fallos de envío, stream o limpieza y las desconexiones SSE observadas pueden impedir que comience la tarea. No la uses como comprobante de entrega HTTP.

## Rendimiento y concurrencia

Los callbacks síncronos usan hilos del ejecutor, por lo que no ocupan el hilo del event loop durante su ejecución. La capacidad del ejecutor sigue siendo finita. Los callbacks async deben ceder control normalmente; el trabajo de CPU o I/O bloqueante dentro de una función async sigue bloqueando el loop. Usa los servicios de aplicación desde el hilo adecuado.

La colección es secuencial. Los callbacks retienen referencias y prolongan la solicitud; mantenlos breves. Usa una cola persistente y workers independientes para trabajo que necesite procesamiento durable o un presupuesto de capacidad propio.

## API pública

### `BackgroundTask`

```text
BackgroundTask(func: Callable, *args: object, **kwargs: object)
await task() -> None
await task.run() -> None
```

Importa desde `orionis.background`. Guarda un callable y argumentos explícitos sin ejecutarlos. Cada invocación vuelve a realizar el trabajo. `run()` despacha a `self()`. Un argumento del callback llamado `func` entra en conflicto con el parámetro del constructor; vincúlalo previamente mediante `functools.partial`.

```python
from orionis.background import BackgroundTask


async def test_task():
    events = []
    task = BackgroundTask(events.append, "saved")
    await task.run()
    assert events == ["saved"]
```

### `BackgroundTasks`

```text
BackgroundTasks(tasks: Sequence[BackgroundTask] | None = None)
tasks: list[BackgroundTask]
```

El constructor copia la secuencia recibida; `None` y una secuencia vacía crean una colección vacía. Hereda `run()` y redefine `__call__()` para la ejecución ordenada.

```python
from orionis.background import BackgroundTask, BackgroundTasks


async def test_order():
    events = []
    tasks = BackgroundTasks([BackgroundTask(events.append, "first")])
    tasks.addTask(events.append, "second")
    await tasks()
    assert events == ["first", "second"]
```

#### `addTask(func, *args, **kwargs)`

Envuelve el callable en `BackgroundTask`, lo añade y devuelve `None`.

```python
from orionis.background import BackgroundTask, BackgroundTasks


async def collect_events():
    events = []
    tasks = BackgroundTasks()
    tasks.addTask(events.append, "sent")
    await tasks.run()
    return events
```

#### `run()` y `__call__()`

Espera los elementos actuales secuencialmente y devuelve `None`. La primera excepción o cancelación se propaga; deja sin ejecutar los elementos posteriores y conserva intacta la colección.

```python
from orionis.background import BackgroundTask, BackgroundTasks


async def run_callbacks():
    events = []
    first = BackgroundTask(events.append, "created")
    await first.run()
    second = BackgroundTasks([BackgroundTask(events.append, "sent")])
    await second()
    return events
```

### `IBackgroundTask`

Importa desde `orionis.background.contracts.task`. El contrato exige `async run() -> None`. Para extender una respuesta o colección, hereda de `BackgroundTask` y redefine `async __call__()`, porque esos consumidores invocan directamente el objeto.

## Referencia de implementación para extensiones

| Ruta | Responsabilidad |
| --- | --- |
| `orionis/background/task.py` | Clasificación de callables, despacho al ejecutor, copia de contexto, limpieza tras cancelar y reportes. |
| `orionis/background/tasks.py` | Lista pública ordenada, copia del constructor y `addTask()`. |
| `orionis/background/contracts/task.py` | Contrato `IBackgroundTask`. |
| `orionis/http/responses.py` | Validación y sustitución de la tarea y `runBackground()`. |
| `orionis/http/adapters/response/asgi.py` y `rsgi.py` | Límite del callback por transporte. |
| `orionis/http/kernel.py` | Ciclo del ámbito de request, limpieza y admisión. |

`is_async_callable(func: object) -> bool`, de `orionis.background.task`, detecta funciones corrutina, parciales y objetos con `__call__` async. Una función síncrona que devuelve un awaitable se clasifica como síncrona.

[Índice](/es/queues/background-tasks) · [http](/es/http) · [queues](/es/queues) · [logging](/es/logging)
