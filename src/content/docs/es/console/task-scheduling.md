---
title: "Programar tareas"
description: "Crea la agenda de la aplicación, registra el scheduler y ejecuta comandos periódicos con inyección de dependencias."
editUrl: true
lastUpdated: false
---

Una tarea programada indica **cuándo ejecutar un comando registrado en Reactor**. Por ejemplo, generar un informe a las 02:30, limpiar registros cada hora o sincronizar un catálogo de lunes a viernes. El scheduler calcula las próximas ejecuciones y despacha la firma del comando cuando llega su turno.

La agenda se define en `app/console/scheduler.py`. La configuración de horarios y persistencia está en `config/scheduler.py`; `config/queue.py` configura el sistema independiente de [colas y jobs](/es/queues). Una tarea programada también puede ejecutar un comando que envíe jobs a una cola, pero programar ese comando no inicia un worker de colas.

```mermaid
flowchart TD
    accTitle: Ciclo de una tarea programada
    accDescr: La aplicación carga una agenda de comandos; el scheduler conserva sus horarios y usa Reactor para ejecutar cada comando con sus dependencias.
    A[bootstrap/app.py: withScheduler] --> B[schedule:work]
    B --> C[Construir Scheduler y llamar tasks]
    C --> D[Validar firmas y crear triggers]
    D --> E[Store: memory, database o redis]
    E --> F[Llega el horario de una tarea]
    F --> G[Reactor.call: firma y argumentos]
    G --> H[Scope del comando e inyección de dependencias]
    H --> I[handle: código de salida]
    I --> J[Evento y próxima ejecución]
    J --> E
```

## 1. Crear el comando que se ejecutará

Trabaja desde la raíz de tu aplicación existente, con su entorno actual y `bootstrap/app.py`. Conserva rutas, proveedores, comandos, configuración y tareas existentes. Los ejemplos añaden un informe que lee registros de muestra e imprime un resultado; no crean proyectos ni modifican datos de negocio.

Genera el nuevo comando si el destino está libre:

```shell
uv run orionis make:console-command scheduled_report --signature docs:scheduled-report
```

El archivo predeterminado es `app/console/commands/scheduled_report_command.py`. Para este archivo nuevo, utiliza la implementación completa siguiente. Su pequeña colección de ventas en memoria permite reproducir el resultado: diciembre suma `150`. Al adaptarlo, reemplaza la colección por un servicio de tu aplicación:

```python
"""Configure the application scheduler example."""

from json import dumps
from typing import ClassVar, cast

from orionis.console import Argument
from orionis.console.base import BaseCommand


class ReportService:
    """Render a report from the example sales records."""

    def render(self, period: str, output_format: str) -> str:
        """Render the selected period and its total.

        Parameters
        ----------
        period : str
            Month to include in the report.
        output_format : str
            Output format selected by the parser.

        Returns
        -------
        str
            Report containing only matching example records.
        """
        sales = (("2026-11", 40), ("2026-12", 60), ("2026-12", 90))
        total = sum(amount for month, amount in sales if month == period)
        if output_format == "json":
            return dumps({"period": period, "total": total})
        return f"period,total\n{period},{total}"


class ScheduledReportCommand(BaseCommand):
    """Print the requested report without interactive prompts."""

    signature: str = "docs:scheduled-report"
    description: str = "Print the example sales report."
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="period", type_=str),
        Argument(name_or_flags="--format", choices=["csv", "json"], default="csv"),
    ]

    async def handle(self, reports: ReportService) -> int:
        """Render and print the requested report.

        Parameters
        ----------
        reports : ReportService
            Renderer resolved by the application container.

        Returns
        -------
        int
            Zero after printing the report.
        """
        period = cast("str", self.getArgument("period"))
        output_format = cast("str", self.getArgument("format"))
        self.writeLine(reports.render(period, output_format))
        return 0
```

Comprueba primero el comando de forma independiente:

```shell
uv run orionis docs:scheduled-report 2026-12 --format json
```

Reactor descubre la clase del comando y resuelve `ReportService` al ejecutar `handle()`. Consulta [creación de comandos](/es/console/creating-commands) para sus convenciones, argumentos y opciones.

<a id="2-declarar-la-agenda"></a>

## 2. Programar con Schedule.command()

<a id="scheduler-registration"></a>

La clase de la aplicación hereda `BaseScheduler`, implementación de `IBaseScheduler`. Su método `tasks(schedule: ISchedule)` registra las tareas. La clase base declara `async def tasks(self, schedule: ISchedule) -> None` y lanza `NotImplementedError` si no lo implementas; tu implementación puede ser síncrona o asíncrona porque la aplicación la invoca mediante el contenedor.

El registro se realiza con **`Schedule.command()`** desde la fachada, o con **`schedule.command()`** desde el servicio inyectado. [Consulta su firma, parámetros y ejemplo con argumentos CLI](/es/console/scheduler-execution#schedule-command).

Añade esta declaración al método `tasks()` existente de `app/console/scheduler.py`, conservando sus otras tareas. Si la aplicación todavía no tiene scheduler, este es el módulo nuevo completo:

```python
"""Configure the application scheduler example."""

from orionis.console.base import BaseScheduler
from orionis.console.contracts import ISchedule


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
            schedule.command("docs:scheduled-report", args=["2026-12", "--format=json"], purpose="Build the daily report")
            .coalesce()
            .misfireGraceTime(60)
            .maxInstances(1)
            .dailyAt(2, 30)
        )
```

La lista `args` contiene el periodo obligatorio y la opción de salida, igual que en la CLI. `purpose` es una etiqueta informativa, no un argumento del comando. Esto ejecuta `docs:scheduled-report` cada día a las 02:30 en la zona horaria de la aplicación (`app.timezone`, normalmente `APP_TIMEZONE`, predeterminada `UTC`). La firma debe existir en Reactor: no basta con nombrar un archivo o una clase.

Los métodos que seleccionan frecuencia, como `dailyAt()`, son terminales y devuelven `True`; los configuradores anteriores devuelven la misma tarea. Configura fechas, listeners y políticas **antes** de seleccionar la frecuencia. La [referencia de frecuencias](/es/console/scheduler-frequencies) incluye todos los métodos y ejemplos.

Revisa `bootstrap/app.py`: conserva su registro `withScheduler(...)` y añade la tarea a esa clase. Solo si no hay una agenda registrada, importa la nueva clase y añade esta línea antes del `app.create()` existente:

```python
"""Configure the application scheduler example."""

from app.console.scheduler import Scheduler

# app is the Application instance configured by this bootstrap file.
app.withScheduler(Scheduler)
```

`Application.withScheduler(scheduler: type[IBaseScheduler]) -> Self` guarda la clase, no una instancia. Exige una subclase de `IBaseScheduler` y configuración todavía mutable; una nueva declaración sustituye la anterior. Si el bootstrap ya está compilado, la configuración compilada prevalece. Después del arranque, `await app.getScheduler()` construye una instancia mediante el contenedor; antes del arranque produce `RuntimeError`. Este registro **no inicia el proceso del scheduler**.

Combina estos ajustes con las declaraciones existentes del arranque. Conserva los demás archivos de rutas y el único paso final de creación.

```python
from app.console.scheduler import Scheduler


def register_scheduler(app):
    app.withRouting(console="routes/console.py")
    app.withScheduler(Scheduler)
    return app.create()
```

## 3. Revisar y ejecutar la agenda

```shell
uv run orionis schedule:list
```

`schedule:list` construye el scheduler de la aplicación, llama a `tasks()` y muestra firma, argumentos, propósito, políticas, fechas y descripción del horario. Valida las firmas y los triggers sin iniciar el reloj ni procesar las tareas del store.

Para mantener el proceso activo:

```shell
uv run orionis schedule:work
```

`schedule:work` carga la agenda, conecta los listeners, inicia el servicio y espera la parada. Debe permanecer ejecutándose para que los horarios se cumplan. `Ctrl+C` solicita su apagado. Ambos comandos incluyen `-h`/`--help` y no declaran argumentos ni opciones específicas adicionales. Orionis no incluye un comando `schedule:run`.

El informe diario espera hasta las próximas 02:30; es normal que no aparezca una salida inmediata. Para una ejecución breve con listener de resultado y parada automática, utiliza [el comando acotado](/es/console/scheduler-execution#bounded-command-integration). Prueba el comando antes de dejar activo un proceso recurrente.

Al cambiar un registro o configuración del bootstrap compilado, reconstruye el artefacto mediante el procedimiento de tu aplicación. `uv run orionis optimize:clear` borra los metadatos compilados para que el bootstrap normal lea el código nuevo; `uv run orionis optimize` valida y vuelve a compilar. Ninguno inicia la programación.

```python
async def preview_agenda(app, schedule):
    scheduler = await app.getScheduler()
    await scheduler.tasks(schedule)
    return await schedule.info()
```

## Inyección en la agenda y en cada ejecución

Esta agenda mínima completa ilustra la inyección en constructor y método. En una agenda existente, integra estos colaboradores y la declaración sin reemplazar sus otras tareas:

```python
"""Configure the application scheduler example."""

from orionis.console.base import BaseScheduler
from orionis.console.contracts import ISchedule


class ReportSchedulePolicy:
    """Choose the report's local scheduling hour."""

    def hour(self) -> int:
        """Return the configured reporting hour.

        Returns
        -------
        int
            Zero after displaying the requested information.
        """
        return 2


class ReportScheduleLabel:
    """Supply the report's inspection label."""

    def purpose(self) -> str:
        """Return the report label.

        Returns
        -------
        str
            Configured value for this application process.
        """
        return "Daily reports"


class Scheduler(BaseScheduler):
    """Declare the application's report agenda."""

    def __init__(self, policy: ReportSchedulePolicy) -> None:
        """Initialize the required collaborators.

        Parameters
        ----------
        policy : ReportSchedulePolicy
            Collaborator choosing the local reporting hour.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        self.policy = policy

    async def tasks(
        self,
        schedule: ISchedule,
        labels: ReportScheduleLabel,
    ) -> None:
        """Declare the report and its scheduling policy.

        Parameters
        ----------
        schedule : ISchedule
            Scheduler service supplied by the application.
        labels : ReportScheduleLabel
            Collaborator supplying the inspection label.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        (
            schedule.command("docs:scheduled-report", args=["2026-12", "--format=json"], purpose=labels.purpose())
            .maxInstances(1)
            .dailyAt(self.policy.hour(), 30)
        )
```

El contenedor construye `ReportSchedulePolicy` para el constructor y `ReportScheduleLabel` para `tasks()`. Estas clases concretas no requieren un binding adicional. `schedule:list` y `schedule:work` proporcionan `schedule` explícitamente; las demás dependencias se resuelven por anotación de tipo.

`tasks()` se ejecuta al cargar la agenda. Cuando vence el horario, Reactor crea el scope de **cada ejecución del comando**, construye su clase e invoca `handle()` con sus propias dependencias. Los listeners reciben el evento mediante una llamada directa; usa dependencias preparadas en su constructor, como muestra [Listeners y eventos](/es/console/scheduler-listeners).

## Cómo continuar

- [Configuración y persistencia](/es/console/scheduler-configuration): stores, variables de entorno y reinicios.
- [Frecuencias y calendario](/es/console/scheduler-frequencies): todos los intervalos, horarios, fechas y políticas de tarea.
- [Listeners y eventos](/es/console/scheduler-listeners): callbacks, clases de listener y códigos de salida.
- [Ejecución y API](/es/console/scheduler-execution): fachada `Schedule`, servicio `ISchedule`, control y apagado.

El scheduler no añade por sí mismo reintentos de negocio ni historial de ejecuciones fallidas. Para ese comportamiento, el comando puede despachar un [job persistente](/es/queues/jobs-and-dispatch) a un backend de colas y dejar su procesamiento al worker correspondiente.
