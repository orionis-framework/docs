---
title: "Listeners y eventos"
description: "Crea listeners de tareas, registra callbacks del scheduler y distingue excepciones de códigos de salida de comandos."
editUrl: true
lastUpdated: false
---

El scheduler emite eventos sobre su propio ciclo de vida y sobre cada tarea. Un listener permite registrar resultados, avisar de horarios perdidos o reaccionar a un error sin añadir esa lógica al comando. Existen dos niveles: eventos del **scheduler** y eventos de una **firma programada**.

## Crear un listener de tarea

<a id="listener-construction"></a>

```shell
uv run orionis make:console-listener report
```

El único argumento propio es `name`, obligatorio y de tipo `str`; `-h`/`--help` muestra la ayuda. El generador utiliza `console_listener.stub`, agrega el sufijo `Listener` si hace falta y crea por defecto `app/console/listeners/report_listener.py`, con la clase `ReportListener(BaseTaskListener)`.

Admite subdirectorios relativos: `reports/report` crea `app/console/listeners/reports/report_listener.py`. Los componentes se normalizan a minúsculas para los archivos; las palabras separadas por `_` forman el nombre de clase. No convierte automáticamente una cadena CamelCase en snake_case: `ReportAudit` produce `reportaudit_listener.py`. Crea directorios faltantes, rechaza rutas absolutas o con `..` y no sobrescribe un archivo existente. No incluye `--force`.

La plantilla genera los siete hooks mostrados en la referencia inferior. Los cuerpos iniciales solo contienen su docstring: no hacen ninguna operación. Puedes conservar únicamente los hooks que quieras sobrescribir; `BaseTaskListener` implementa los demás como métodos async que devuelven `None`. También hereda las funciones de [salida de consola](/es/console/console-output).

Este ejemplo puede reemplazar el listener generado:

```python
"""Configure the application scheduler example."""

from orionis.console.base import BaseTaskListener
from orionis.console.entities import TaskEvent


class ReportAudit:
    """Record scheduled report outcomes."""

    def record(self, signature: str, exit_code: object) -> None:
        """Record the command and its returned status.

        Parameters
        ----------
        signature : str
            Registered identity of the completed command.
        exit_code : object
            Status returned by the scheduled command.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        print(f"Command {signature}: exit code {exit_code}")


class ReportListener(BaseTaskListener):
    """Observe report completion, escaped errors and missed runs."""

    def __init__(self, audit: ReportAudit) -> None:
        """Initialize the required collaborators.

        Parameters
        ----------
        audit : ReportAudit
            Recorder retained for future notifications.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        self.audit = audit

    async def onTaskExecuted(self, event: TaskEvent) -> None:
        """Record the returned command status.

        Parameters
        ----------
        event : TaskEvent
            Notification data supplied by the scheduler.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        self.audit.record(event.signature, event.retval)
        if event.retval != 0:
            self.warning(f"Scheduled command returned {event.retval}")

    async def onTaskError(self, event: TaskEvent) -> None:
        """Report an exception escaping command execution.

        Parameters
        ----------
        event : TaskEvent
            Notification data supplied by the scheduler.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        self.error(f"Escaped error in {event.signature}: {event.exception}")

    async def onTaskMissed(self, event: TaskEvent) -> None:
        """Report a schedule exceeding its lateness allowance.

        Parameters
        ----------
        event : TaskEvent
            Notification data supplied by the scheduler.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        self.warning(f"Missed schedule: {event.signature}")
```

## Registrar la instancia con inyección

En `app/console/scheduler.py`, utilizando el comando `docs:scheduled-report` de [la guía inicial](/es/console/task-scheduling):

```python
"""Configure the application scheduler example."""

from app.console.listeners.report_listener import ReportListener
from orionis.console.base import BaseScheduler
from orionis.console.contracts import ISchedule


class Scheduler(BaseScheduler):
    """Declare the application's report agenda."""

    def tasks(
        self,
        schedule: ISchedule,
        listener: ReportListener,
    ) -> None:
        """Declare the report and its scheduling policy.

        Parameters
        ----------
        schedule : ISchedule
            Scheduler service supplied by the application.
        listener : ReportListener
            Report listener built by the container.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        (
            schedule.command("docs:scheduled-report", args=["2026-12", "--format=json"])
            .registerListener(listener)
            .maxInstances(1)
            .dailyAt(2, 30)
        )
```

El contenedor construye `ReportListener`, inyecta `ReportAudit` en su constructor y entrega la instancia a `tasks()`. `registerListener()` exige la instancia, no la clase. En cambio, los hooks se invocan directamente con `event`: **no reciben inyección adicional por método**. Prepara sus colaboradores al construir la clase, no como parámetros nuevos de `onTaskExecuted()`.

Si prefieres inyección en el constructor del scheduler, recibe allí `listener: ReportListener`, guárdalo y utiliza `.registerListener(self.listener)` dentro de `tasks()`. La aplicación también construye esa clase mediante el contenedor.

Combina estos ajustes con las declaraciones existentes del arranque. Conserva los demás archivos de rutas y el único paso final de creación.

```python
from app.console.scheduler import Scheduler


def register_scheduler(app):
    app.withRouting(console="routes/console.py")
    app.withScheduler(Scheduler)
    return app.create()
```

## Referencia de hooks de `BaseTaskListener`

Todos reciben `event: orionis.console.entities.TaskEvent` y retornan `None`. Las implementaciones base son async y no realizan acciones.

<a id="listener-ontaskadded"></a>

### `async onTaskAdded(self, event: TaskEvent) -> None`

Responde a `ADDED`, cuando el job se incorpora al store. Es distinto de su envío para ejecución.

En una prueba del listener, pasa el evento correspondiente del programador.

```python
from orionis.console.entities import TaskEvent


async def replay_event(listener, event: TaskEvent):
    await listener.onTaskAdded(event)
    return event.signature
```

<a id="listener-ontaskremoved"></a>

### `async onTaskRemoved(self, event: TaskEvent) -> None`

Responde a `REMOVED`, por eliminación explícita o porque el trigger ya no tiene otra ejecución. Una tarea de fecha única puede retirarse del store antes de que termine el comando enviado; no uses este evento como confirmación de éxito.

En una prueba del listener, pasa el evento correspondiente del programador.

```python
from orionis.console.entities import TaskEvent


async def replay_event(listener, event: TaskEvent):
    await listener.onTaskRemoved(event)
    return event.signature
```

<a id="listener-ontaskexecuted"></a>

### `async onTaskExecuted(self, event: TaskEvent) -> None`

Responde a `EXECUTED`: el callable programado terminó sin propagar una excepción. Examina `retval`, que para el ejecutor de Orionis contiene el código de salida de Reactor. Un código distinto de cero sigue llegando a este evento si no escapó una excepción.

En una prueba del listener, pasa el evento correspondiente del programador.

```python
from orionis.console.entities import TaskEvent


async def replay_event(listener, event: TaskEvent):
    await listener.onTaskExecuted(event)
    return event.signature
```

<a id="listener-ontaskerror"></a>

### `async onTaskError(self, event: TaskEvent) -> None`

Responde a `ERROR`, cuando una excepción escapa del callable programado. Ofrece `exception` y `traceback`; no equivale a todo comando que retorne `1`.

En una prueba del listener, pasa el evento correspondiente del programador.

```python
from orionis.console.entities import TaskEvent


async def replay_event(listener, event: TaskEvent):
    await listener.onTaskError(event)
    return event.signature
```

<a id="listener-ontaskmissed"></a>

### `async onTaskMissed(self, event: TaskEvent) -> None`

Responde a `MISSED`: se superó la tolerancia `misfire_grace_time` de una ejecución. Es una notificación, no un reintento automático.

En una prueba del listener, pasa el evento correspondiente del programador.

```python
from orionis.console.entities import TaskEvent


async def replay_event(listener, event: TaskEvent):
    await listener.onTaskMissed(event)
    return event.signature
```

<a id="listener-ontasksubmitted"></a>

### `async onTaskSubmitted(self, event: TaskEvent) -> None`

Responde a `SUBMITTED`, cuando uno o varios horarios se envían al ejecutor. Todavía no confirma su finalización.

En una prueba del listener, pasa el evento correspondiente del programador.

```python
from orionis.console.entities import TaskEvent


async def replay_event(listener, event: TaskEvent):
    await listener.onTaskSubmitted(event)
    return event.signature
```

<a id="listener-ontaskmaxinstances"></a>

### `async onTaskMaxInstances(self, event: TaskEvent) -> None`

Responde a `MAX_INSTANCES`, cuando una ejecución no se puede enviar porque ya está ocupado el máximo de instancias de esa firma. No crea una cola de espera ni un reintento de negocio.

En una prueba del listener, pasa el evento correspondiente del programador.

```python
from orionis.console.entities import TaskEvent


async def replay_event(listener, event: TaskEvent):
    await listener.onTaskMaxInstances(event)
    return event.signature
```

## Callbacks por evento

<a id="task-events"></a>

Puedes asociar un callback mediante `.on(TaskEvent.MIEMBRO, callback)` antes del trigger. El enum se importa desde `orionis.console.enums.events`; la **entidad** con el payload del evento se importa desde `orionis.console.entities`.

```python
"""Configure the application scheduler example."""

from orionis.console.base import BaseScheduler
from orionis.console.contracts import ISchedule
from orionis.console.entities import TaskEvent as TaskEventData
from orionis.console.enums.events import TaskEvent
from orionis.support.facades import Log


async def record_modification(event: TaskEventData) -> None:
    """Record the modified schedule.

    Parameters
    ----------
    event : TaskEventData
        Notification data supplied by the scheduler.

    Returns
    -------
    None
        Complete the registration or notification.
    """
    Log.info(f"Schedule modified: {event.signature}")


class Scheduler(BaseScheduler):
    """Declare the application's report agenda."""

    def tasks(self, schedule: ISchedule) -> None:
        """Declare the report and its scheduling policy.

        Parameters
        ----------
        schedule : ISchedule
            Scheduler service supplied by the application.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        (
            schedule.command("docs:scheduled-report", args=["2026-12", "--format=json"])
            .on(TaskEvent.MODIFIED, record_modification)
            .dailyAt(2, 30)
        )
```

| Miembro de `TaskEvent` | Valor | Información relevante |
|---|---|---|
| `ADDED` | `512` | Identidad y store del job incorporado. |
| `REMOVED` | `1024` | Identidad y store del job retirado. |
| `MODIFIED` | `2048` | Cambio de configuración; no existe hook `onTaskModified` en la clase base. |
| `EXECUTED` | `4096` | `scheduled_run_time`, `retval`. |
| `ERROR` | `8192` | `scheduled_run_time`, `exception`, `traceback`. |
| `MISSED` | `16384` | `scheduled_run_time` que no se ejecutó dentro de la tolerancia. |
| `SUBMITTED` | `32768` | `scheduled_run_times`, posiblemente varios horarios. |
| `MAX_INSTANCES` | `65536` | `scheduled_run_times` que no se pudieron enviar. |

Cada evento y firma tiene **un callback efectivo**. Si registras varios para el mismo par, el último reemplaza al anterior al arrancar y se escribe un aviso. `registerListener()` registra incluso los hooks heredados sin implementación propia: si lo colocas después de `.on()` puede reemplazar ese callback por un hook vacío. Para realizar varias acciones, compónlas dentro de un callback.

Usa miembros individuales: un OR bit a bit de los enums produce un `int`, que `on()` no acepta como miembro. Los callbacks síncronos se ejecutan inmediatamente; las funciones `async def` se ejecutan como tareas administradas. No dependen de Reactor para resolver parámetros y no se esperan unas a otras como una cadena de middleware. Evita operaciones bloqueantes en listeners sync.

## Eventos globales del scheduler

<a id="base-scheduler-events"></a>
<a id="scheduler-events"></a>

`BaseScheduler` dispone de estos hooks async con implementación vacía:

| Hook | Enum `SchedulerEvent` | Valor |
|---|---|---|
| `onStarted(self, event: SchedulerEvent) -> None` | `STARTED` | `1` |
| `onShutdown(self, event: SchedulerEvent) -> None` | `SHUTDOWN` | `2` |
| `onPaused(self, event: SchedulerEvent) -> None` | `PAUSED` | `4` |
| `onResumed(self, event: SchedulerEvent) -> None` | `RESUMED` | `8` |

`schedule:work` registra automáticamente los hooks disponibles de la clase indicada en `app.withScheduler()`. El evento es una entidad `orionis.console.entities.SchedulerEvent`; usa los enums únicamente para elegir el tipo de evento.

```python
"""Configure the application scheduler example."""

from orionis.console.base import BaseScheduler
from orionis.console.contracts import ISchedule
from orionis.console.entities import SchedulerEvent
from orionis.support.facades import Log


class Scheduler(BaseScheduler):
    """Declare the application's report agenda."""

    def tasks(self, schedule: ISchedule) -> None:
        """Declare the report and its scheduling policy.

        Parameters
        ----------
        schedule : ISchedule
            Scheduler service supplied by the application.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        schedule.command("docs:scheduled-report", args=["2026-12", "--format=json"]).dailyAt(2, 30)

    async def onStarted(self, event: SchedulerEvent) -> None:
        """Record the scheduler start notification.

        Parameters
        ----------
        event : SchedulerEvent
            Notification data supplied by the scheduler.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        Log.info(event.description)

    async def onShutdown(self, event: SchedulerEvent) -> None:
        """Record the scheduler shutdown notification.

        Parameters
        ----------
        event : SchedulerEvent
            Notification data supplied by the scheduler.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        Log.info(event.description)
```

Si gestionas directamente el servicio, registra los callbacks con `schedule.on(SchedulerEvent.STARTED, callback)` antes de `await schedule.boot()`. Esta operación reemplaza el callback previo del mismo evento y devuelve el servicio. Después de iniciar, `on()` produce `RuntimeError`.

```python
async def replay_pause(listener, paused, resumed):
    await listener.onPaused(paused)
    await listener.onResumed(resumed)
```

<a id="task-event-entity"></a>

## Datos de eventos de tarea

La entidad `TaskEvent` es una dataclass por nombre, con estos campos públicos:

| Campo | Tipo anotado y predeterminado |
|---|---|
| `code` | `int`, obligatorio; corresponde al enum. |
| `signature` | `str`, obligatorio. |
| `description` | `str = ""`; `__post_init__()` la reemplaza por la descripción del código. |
| `jobstore` | `str = "memory"`; el despachador utiliza el store del evento o el seleccionado. |
| `scheduled_run_times` | `Any \| None = None`; lista de fechas en eventos de envío/límite. |
| `scheduled_run_time` | `Any \| None = None`; fecha concreta en ejecución/error/misfire. |
| `retval` | `Any \| None = None`; retorno del callable, normalmente código de salida entero. |
| `exception` | `Any \| None = None`; excepción escapada. |
| `traceback` | `Any \| None = None`; traceback del error escapado. |

Los campos no presentes en un evento permanecen en `None`. La descripción se calcula con mensajes como `"Task Executed."`, `"Task Error."` o `"Task Reached Max Instances."`; un código desconocido produce `"Unknown Task Event."`.

<a id="scheduler-event-entity"></a>

## Datos de eventos del scheduler

La entidad `SchedulerEvent` contiene `code: int` obligatorio, `description: str = ""` y `jobstore: str = "memory"`. `__post_init__()` calcula la descripción: `"Scheduler started."`, `"Scheduler shutdown."`, `"Scheduler paused."` o `"Scheduler resumed."`; un código desconocido produce `"Unknown Task Event."`.

El despachador toma `jobstore` del atributo `alias` del evento subyacente. Los eventos de ciclo de vida normalmente no identifican un store y pueden entregar `None` aunque la anotación pública sea `str`; no lo uses como conexión obligatoria.

<a id="schedule-states"></a>

`ScheduleStates` define `STOPPED = "STOPPED"`, `RUNNING = "RUNNING"` y `PAUSED = "PAUSED"`. El método `state()` devuelve el texto. El wrapper actualiza el estado al iniciar, pausar, reanudar y cerrar. El evento de shutdown lo establece en `STOPPED`. Usa `await wait()` para esperar la finalización y propagar errores de cierre.

Para observar un evento `EXECUTED` real con parada automática, utiliza [el comando acotado](/es/console/scheduler-execution#bounded-command-integration). Un callback que solicite el apagado debe llamar a `schedule.shutdown()` y retornar; esperar `schedule.wait()` dentro de ese callback puede hacer que el apagado se espere a sí mismo. Deja que el comando o worker propietario espere su finalización.

## Excepciones y códigos de salida

Estos eventos pertenecen a ejecuciones **programadas**. Ejecutar `uv run orionis docs:scheduled-report 2026-12 --format json` directamente o llamar a Reactor fuera del scheduler no emite los eventos de tarea anteriores; el comando conserva su salida, logs y manejo de excepciones de Reactor. No existe un enum independiente `CommandEvent` en este componente.

```mermaid
flowchart TD
    accTitle: Resultados de comandos programados y eventos
    accDescr: Reactor puede convertir una excepción del comando en código uno; el evento de tarea sigue siendo EXECUTED si el callable no propaga la excepción.
    A[Comando programado] --> B{Reactor retorna normalmente?}
    B -->|Sí, código 0| C[EXECUTED: retval 0]
    B -->|Sí, código no cero| D[EXECUTED: revisar retval]
    B -->|Escapa una excepción| E[ERROR: exception y traceback]
    C --> F[Listener de la tarea]
    D --> F
    E --> F
    F --> G{Listener lanza Exception?}
    G -->|Sí| H[Captura y política común de fallos]
    G -->|No| I[Termina el callback]
```

Reactor captura las excepciones ordinarias del comando, las envía al [manejador global](/es/exceptions) y normalmente retorna `1`. El scheduler de Orionis observa ese retorno como **ejecución del callable sin excepción**, por lo que emite `EXECUTED` con `retval=1`. Para observar fallos de comando revisa el código en `onTaskExecuted()` además de implementar `onTaskError()`.

Si un listener lanza `Exception`, Orionis lo captura en una operación aislada del scheduler con fase `listener`. El runtime de fallos activo aplica la política común de aplicación; fuera de él, se delega en el servicio Catch inyectado. Esto no reejecuta el comando ni revierte sus efectos. Los listeners async se registran como tareas y se esperan durante el cierre; los callbacks no se persisten ni reproducen tras reiniciar.

`MISSED`, `MAX_INSTANCES`, `ERROR` y un retorno no cero no crean reintentos de negocio. Para trabajo con políticas de reintento persistentes, despacha [jobs de Queues](/es/queues/failures-and-retries) desde el comando y observa ambos componentes por separado.

```python
async def run_once(schedule):
    await schedule.boot()
    try:
        return schedule.state()
    finally:
        schedule.shutdown(wait=0)
        await schedule.wait()
```
