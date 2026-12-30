---
title: "Schedule tasks"
description: "Define the application agenda, register its scheduler, and run recurring commands with dependency injection."
editUrl: true
lastUpdated: false
---

A scheduled task describes **when to execute a command registered in Reactor**: build a report at 02:30, clean records hourly, or synchronize a catalog on weekdays. The scheduler calculates upcoming run times and dispatches the command signature when it is due.

Define the agenda in `app/console/scheduler.py`. Timing and persistence settings belong to `config/scheduler.py`; `config/queue.py` configures the separate [queues and jobs](/en/queues) system. A scheduled command can dispatch queue jobs, but scheduling that command does not start a queue worker.

```mermaid
flowchart TD
    accTitle: Scheduled task lifecycle
    accDescr: The application loads a command agenda; the scheduler stores its timing and uses Reactor to execute each command with dependency injection.
    A[bootstrap/app.py: withScheduler] --> B[schedule:work]
    B --> C[Build Scheduler and call tasks]
    C --> D[Validate signatures and create triggers]
    D --> E[Store: memory, database or redis]
    E --> F[A task becomes due]
    F --> G[Reactor.call: signature and arguments]
    G --> H[Command scope and dependency injection]
    H --> I[handle: exit code]
    I --> J[Event and next run time]
    J --> E
```

## 1. Create the command

Work from the root of your existing application, with its current environment and `bootstrap/app.py`. Keep existing routes, providers, commands, configuration, and scheduled tasks. The examples add a report that reads sample records and prints a result; they create no project and modify no business data.

Generate the new command if that destination is unused:

```shell
uv run orionis make:console-command scheduled_report --signature docs:scheduled-report
```

The default destination is `app/console/commands/scheduled_report_command.py`. For this new file, use the complete implementation below. Its small in-memory sales collection makes the result reproducible: December totals `150`. Replace the collection with your application service when adapting it to real reports:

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

Check the command independently first:

```shell
uv run orionis docs:scheduled-report 2026-12 --format json
```

Reactor discovers the command class and resolves `ReportService` when executing `handle()`. See [creating commands](/en/console/creating-commands) for naming, arguments, and options.

<a id="2-define-the-agenda"></a>

## 2. Schedule commands with Schedule.command()

<a id="scheduler-registration"></a>

The agenda class extends `BaseScheduler`, which implements `IBaseScheduler`. Its `tasks(schedule: ISchedule)` method registers tasks. The base declares `async def tasks(self, schedule: ISchedule) -> None` and raises `NotImplementedError` if it is not implemented; your override can be synchronous or asynchronous because the application invokes it through the container.

Register tasks through the **`Schedule.command()`** facade or injected **`schedule.command()`** service. [See its signature, parameters, and complete CLI-argument example](/en/console/scheduler-execution#schedule-command).

Add the declaration below to the existing `tasks()` method in `app/console/scheduler.py`, preserving its other tasks. If the application has no scheduler yet, this is the complete new module:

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

The `args` list supplies the required period and output option exactly as on the CLI. `purpose` is an inspection label, not a command argument. This runs `docs:scheduled-report` daily at 02:30 in the application timezone (`app.timezone`, normally `APP_TIMEZONE`, default `UTC`). Its signature must exist in Reactor: naming a class or file is insufficient.

Frequency methods such as `dailyAt()` are terminal and return `True`; preceding configuration methods return the same task. Set dates, listeners, and policies **before** selecting a frequency. The [frequency reference](/en/console/scheduler-frequencies) contains every method and examples.

Inspect `bootstrap/app.py`: retain an existing `withScheduler(...)` registration and add the task to that class. Only if no agenda is registered, import the new class and add this line before the existing `app.create()`:

```python
"""Configure the application scheduler example."""

from app.console.scheduler import Scheduler

# app is the Application instance configured by this bootstrap file.
app.withScheduler(Scheduler)
```

`Application.withScheduler(scheduler: type[IBaseScheduler]) -> Self` stores a class, not an instance. It requires an `IBaseScheduler` subclass and mutable application configuration; another declaration replaces the previous one. When the bootstrap is already compiled, its compiled configuration takes precedence. After application boot, `await app.getScheduler()` builds an instance through the container; before boot it raises `RuntimeError`. Registration **does not start the scheduler process**.

Merge these settings into the existing bootstrap declarations. Keep the other route files and the single final creation step.

```python
from app.console.scheduler import Scheduler


def register_scheduler(app):
    app.withRouting(console="routes/console.py")
    app.withScheduler(Scheduler)
    return app.create()
```

## 3. Inspect and run the agenda

```shell
uv run orionis schedule:list
```

`schedule:list` builds the application scheduler, calls `tasks()`, and displays signatures, arguments, purposes, policies, dates, and schedule descriptions. It validates signatures and triggers without starting the clock or processing store entries.

Keep this process running to execute the agenda:

```shell
uv run orionis schedule:work
```

`schedule:work` loads the agenda, attaches listeners, starts the service, and waits for shutdown. The process must remain alive for tasks to run. `Ctrl+C` requests shutdown. Both commands support `-h`/`--help` and declare no additional command-specific arguments or options. Orionis does not include `schedule:run`.

The daily report waits until its next 02:30; seeing no output immediately is expected. For a short, automatically stopped run with a result listener, use [the bounded command](/en/console/scheduler-execution#bounded-command-integration). Test the report command before leaving a recurring worker active.

When changing a compiled bootstrap registration or configuration, rebuild it through your application's normal process. `uv run orionis optimize:clear` clears compiled metadata so normal bootstrap can read the new sources; `uv run orionis optimize` validates and compiles it again. Neither command starts scheduling.

```python
async def preview_agenda(app, schedule):
    scheduler = await app.getScheduler()
    await scheduler.tasks(schedule)
    return await schedule.info()
```

## Dependencies in the agenda and each execution

The following complete minimal agenda illustrates both constructor and method injection. In an established agenda, merge these collaborators and the declaration into the existing class rather than replacing its tasks:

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

The container builds `ReportSchedulePolicy` for the constructor and `ReportScheduleLabel` for `tasks()`. These concrete classes need no additional binding. `schedule:list` and `schedule:work` supply `schedule` explicitly; other dependencies are resolved from type annotations.

`tasks()` runs when the agenda loads. When a trigger fires, Reactor creates the scope for **each command execution**, builds its class, and invokes `handle()` with its own dependencies. Event listeners receive their event through a direct call; use dependencies prepared in the constructor as shown in [Listeners and events](/en/console/scheduler-listeners).

## Continue reading

- [Configuration and persistence](/en/console/scheduler-configuration): stores, environment variables, and restarts.
- [Task frequencies and calendars](/en/console/scheduler-frequencies): all intervals, calendars, dates, and task policies.
- [Listeners and events](/en/console/scheduler-listeners): callbacks, listener classes, and exit codes.
- [Execution and API](/en/console/scheduler-execution): the `Schedule` facade, `ISchedule` service, controls, and shutdown.

The scheduler does not itself add business retries or a failed-execution history. For those requirements, a command can dispatch a [persistent job](/en/queues/jobs-and-dispatch) to a queue backend and leave processing to its queue worker.
