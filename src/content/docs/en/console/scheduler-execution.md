---
title: "Scheduler execution and API"
description: "Complete Schedule and ISchedule API, injection, programmatic execution, task controls, removal, and shutdown."
editUrl: true
lastUpdated: false
---

The `Scheduler` class in `app/console/scheduler.py` describes the agenda. Its execution **service** is `Schedule`, implementing `ISchedule`; the public facade is named **`Schedule`**, not `Scheduler`:

```python
"""Configure the application scheduler example."""

from orionis.console.contracts import ISchedule
from orionis.support.facades import Schedule
```

<a id="schedule-command"></a>

## Schedule.command(): schedule a command

`Schedule.command()` **registers a command in the agenda** and returns its task builder; it does not execute the command immediately. This synchronous method takes no `await`. The same operation is available as `schedule.command()` when you receive the `ISchedule` service through injection.

Your application's `Scheduler` class implements `tasks()`; the registration method belongs to the **`Schedule`** facade and the `ISchedule` service.

```text
command(
    signature: str,
    args: list[str] | None = None,
    purpose: str | None = None,
) -> ITask
```

| Parameter | Usage |
|---|---|
| `signature` | Required. Exact signature of a command registered in Reactor, such as `reports:export`. This is not a class, file path, or shell line. |
| `args` | Optional, defaults to `None`, equivalent to `[]`. Every element is a `str` CLI token, including arguments and options declared by the command. |
| `purpose` | Optional, defaults to `None`. Label identifying the task in `schedule:list`; it is not passed to the command as an argument. |

### A command accepting arguments and options

Save this example as `app/console/commands/export_report_command.py`. It shows exactly which values a scheduled command receives:

```python
"""Configure the application scheduler example."""

from typing import ClassVar

from orionis.console import Argument
from orionis.console.base import BaseCommand


class ExportReportCommand(BaseCommand):
    """Print parsed report export arguments."""

    signature = "reports:export"
    description = "Inspect a scheduled report export request."
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="period", type_=str),
        Argument(
            name_or_flags="--format",
            type_=str,
            choices=["csv", "json"],
            default="csv",
        ),
    ]

    async def handle(self) -> int:
        """Run the command and report its status.

        Returns
        -------
        int
            Zero after displaying the requested information.
        """
        period = self.getArgument("period")
        output_format = self.getArgument("format")
        self.writeLine(f"Export requested: {period}, format: {output_format}")
        return 0
```

### Register the task in BaseScheduler.tasks()

Add the task below to the current agenda, keeping its other declarations. If there is no agenda yet, this is the complete `app/console/scheduler.py` module. The container supplies `ISchedule` to `tasks()`:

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
            schedule.command(
                "reports:export",
                args=["2026-10", "--format", "json"],
                purpose="Daily report export",
            )
            .maxInstances(1)
            .dailyAt(2, 30)
        )
```

Daily at 02:30 in the application timezone, the command receives `period="2026-10"` and `format="json"`. Tokens match running `uv run orionis reports:export 2026-10 --format json`. Do not pass a string such as `"2026-10 --format json"`: the service requires a list and does not tokenize shell lines. A value containing spaces belongs in one element, such as `"Ada Lovelace"`, without shell quotes inside that text.

After `command()`, configure concurrency, dates, listeners, and other [task options](/en/console/scheduler-frequencies), then select a frequency. Terminal methods such as `dailyAt()` return `True`; do not chain further configuration after them.

### Use the Schedule facade

To use the facade, keep the class and `tasks()` method above, import `Schedule`, and replace its task declaration with:

```python
"""Configure the application scheduler example."""

from orionis.support.facades import Schedule

# Inside tasks(), as an alternative to schedule.command(...):
(
    Schedule.command(
        "reports:export",
        args=["2026-10", "--format", "json"],
        purpose="Daily report export",
    )
    .maxInstances(1)
    .dailyAt(2, 30)
)
```

Always import the facade from `orionis.support.facades`. After application boot it delegates to the same `ISchedule` singleton; it does not create a separate agenda. The [injection section](#dependency-injection) shows how to receive that service by constructor or method in other components.

### Register the class and start processing

Retain an existing scheduler registration in `bootstrap/app.py`. If none exists, register the agenda class before the existing `app.create()`:

```python
"""Configure the application scheduler example."""

from app.console.scheduler import Scheduler

app.withScheduler(Scheduler)
```

Check the command, inspect the agenda, then keep the scheduler running:

```shell
uv run orionis reports:export 2026-10 --format json
uv run orionis schedule:list
uv run orionis schedule:work
```

`withScheduler()` registers the class; `command()` declares a task; `schedule:work` starts the process that follows its timing. [The task guide](/en/console/task-scheduling#scheduler-registration) details application registration.

Merge these settings into the existing bootstrap declarations. Keep the other route files and the single final creation step.

```python
from app.console.scheduler import Scheduler


def register_scheduler(app):
    app.withRouting(console="routes/console.py")
    app.withScheduler(Scheduler)
    return app.create()
```

### Identity, validation, and restrictions

The agenda identifies tasks by **command signature**. Calling `command()` again with the same signature replaces its pending definition, including arguments and timing; it does not create two independent tasks. Use distinct command signatures delegating to a shared service when separate agendas require the same business logic.

The signature must be a nonempty string and is not trimmed during registration. `args` must be `None` or a list containing only strings. Invalid values raise `TypeError`. Command existence and a configured frequency are checked by `info()` or `boot()`; an invalid task raises `ValueError`.

Declare tasks while the service is `STOPPED`, including after fully awaited shutdown. `command()` raises `RuntimeError` after scheduler startup or pause. It does not dynamically add tasks to an already-running agenda or automatically start queue workers.

## Execution forms

| Form | Behavior |
|---|---|
| `uv run orionis docs:scheduled-report 2026-12 --format json` | Runs a command immediately; no clock is loaded and its schedule is not applied. |
| `uv run orionis schedule:list` | Loads declarations and displays metadata; it does not start scheduling or enumerate persisted execution history. |
| `uv run orionis schedule:work` | Loads the registered class, tasks, and hooks; starts the scheduler and waits for shutdown. |
| `await Reactor.call("docs:scheduled-report", ["2026-12", "--format=json"])` | Executes the command immediately in the current process through Reactor. |
| `ISchedule` service or `Schedule` facade | Declares and controls an agenda from async code; your integration owns loading, listeners, startup, and shutdown. |
| Scheduled command dispatching `Queue.dispatch(...)` | The scheduler decides when to submit a job; the Queue backend and worker determine processing. |

These tasks are **registered commands**. `command()` does not accept arbitrary functions, `BaseJob` classes, or shell snippets. External processes invoked by a command belong to that command's implementation.

```python
from orionis.support.facades import Queue


async def enqueue_report(job):
    return await Queue.dispatch(job)
```

Inside another command, run the report once after registering it. This does not create a recurring task.

```python
from orionis.support.facades import Reactor

async def preview_report():
    return await Reactor.call("docs:scheduled-report", ["2026-12", "--format=json"])
```

<a id="scheduler-provider"></a>
<a id="schedule-facade"></a>

## Service registration and facade

`ScheduleProvider.register() -> None` binds `IScheduleStore → ScheduleStore` and `ISchedule → Schedule` as singletons. Its `async boot() -> None` pins the facade but **does not start the agenda**. There is no need to register the native provider again or start a clock merely to inspect configuration.

`Schedule.getFacadeAccessor() -> type` returns `ISchedule`. All 16 public service methods below are available through the facade after normal application boot. Await asynchronous methods and call synchronous methods directly. Declaring a task with `Schedule.command(...)` does not execute its command.

Save this command as `app/console/commands/scheduler_state_command.py` and run `uv run orionis scheduler:state` to inspect the facade:

```python
"""Configure the application scheduler example."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Schedule


class SchedulerStateCommand(BaseCommand):
    """Inspect the scheduler state in this CLI process."""

    signature = "scheduler:state"
    description = "Inspect this process's scheduler state."

    async def handle(self) -> int:
        """Run the command and report its status.

        Returns
        -------
        int
            Zero after displaying the requested information.
        """
        self.writeLine(Schedule.state())
        return 0
```

A CLI command in another process receives **its own singleton**: `scheduler:state` does not remotely administer `schedule:work` in another terminal. The same applies to web requests in another process. Sharing a store does not turn `Schedule` instances into a remote control channel.

Use an isolated provider test before native registration.

```python
from orionis.console.scheduler_provider import ScheduleProvider
from orionis.support.facades import Schedule


def test_registration(app):
    provider = ScheduleProvider(app)
    provider.register()
    return Schedule.getFacadeAccessor()
```

<a id="schedule-construction"></a>

## Dependency injection

The concrete constructor is:

```text
Schedule(reactor: IReactor, exception_handler: ICatch, stores: IScheduleStore) -> None
```

The container resolves those services. Request `ISchedule` in your components rather than building a `Schedule` without its collaborators.

This example combines constructor injection into a service with method injection into a command:

```python
"""Configure the application scheduler example."""

from orionis.console.base import BaseCommand
from orionis.console.contracts import ISchedule


class SchedulerInspector:
    """Inspect the injected scheduler service."""

    def __init__(self, schedule: ISchedule) -> None:
        """Initialize the required collaborators.

        Parameters
        ----------
        schedule : ISchedule
            Scheduler service supplied by the application.

        Returns
        -------
        None
            Complete the registration or notification.
        """
        self.schedule = schedule

    def state(self) -> str:
        """Return this process's scheduler state.

        Returns
        -------
        str
            Configured value for this application process.
        """
        return self.schedule.state()


class InspectSchedulerCommand(BaseCommand):
    """Print scheduler state through injected collaborators."""

    signature = "scheduler:inspect"
    description = "Inspect the scheduler service in this process."

    async def handle(
        self,
        inspector: SchedulerInspector,
        schedule: ISchedule,
    ) -> int:
        """Run the command and report its status.

        Parameters
        ----------
        inspector : SchedulerInspector
            Inspector sharing the application's scheduler singleton.
        schedule : ISchedule
            Scheduler service supplied by the application.

        Returns
        -------
        int
            Zero after displaying the requested information.
        """
        self.writeLine(f"State: {inspector.state()}")
        self.writeLine(f"Running: {schedule.isRunning()}")
        self.writeLine(f"Paused: {schedule.isPaused()}")
        self.writeLine(f"Stopped: {schedule.isStopped()}")
        return 0
```

Both collaborators receive the same application singleton. This example inspects the current process without registering tasks or starting scheduling.

Use this constructor only in an isolated integration test. In regular application code, request the existing service through dependency injection.

```python
from orionis.console.tasks.schedule import Schedule


async def inspect_fresh_schedule(reactor, catch, store):
    scheduler = Schedule(reactor, catch, store)
    return await scheduler.info()
```

## Load the application agenda programmatically

`schedule:work` performs the following integration steps. Manage them explicitly in a custom host:

```python
"""Configure the application scheduler example."""

from orionis.console.contracts import ISchedule
from orionis.console.enums.events import SchedulerEvent
from orionis.foundation.contracts.application import IApplication


async def load_agenda(app: IApplication, schedule: ISchedule) -> None:
    """Load the application's agenda and lifecycle hooks.

    Parameters
    ----------
    app : IApplication
        Application already started by the CLI.
    schedule : ISchedule
        Scheduler service supplied by the application.

    Returns
    -------
    None
        Complete the registration or notification.
    """
    definition = await app.getScheduler()
    await app.call(definition, "tasks", schedule=schedule)

    callbacks = (
        (SchedulerEvent.STARTED, "onStarted"),
        (SchedulerEvent.PAUSED, "onPaused"),
        (SchedulerEvent.RESUMED, "onResumed"),
        (SchedulerEvent.SHUTDOWN, "onShutdown"),
    )
    for event, method_name in callbacks:
        callback = getattr(definition, method_name, None)
        if callable(callback):
            schedule.on(event, callback)

    await schedule.boot()
```

This requires a booted application and active event loop. `app.call()` supports synchronous or async `tasks()` and injects its remaining dependencies. Calling `boot()` alone does not locate the application's agenda class or attach its lifecycle hooks.

## Complete `ISchedule` and `Schedule` API

Control methods operate locally and return `True` on completion. They represent failures with exceptions, rather than `False`.

<a id="schedule-info"></a>

<a id="async-info---listdict"></a>

### `async info() -> list[ScheduledTaskInfo]`

`ScheduledTaskInfo` is a `TypedDict` defined in `orionis.console.entities.task`.

Loads Reactor signatures, validates tasks, and constructs entities using configuration defaults. It starts no scheduler and executes no command. Unknown command signatures and tasks without triggers raise `ValueError`. Save this complete example as `app/console/commands/inspect_agenda_command.py` and run `uv run orionis docs:scheduler-info`:

```python
"""Inspect the application's declared agenda without starting it."""

from orionis.console.base import BaseCommand
from orionis.console.contracts import ISchedule
from orionis.foundation.contracts.application import IApplication


class InspectAgendaCommand(BaseCommand):
    """Print the configured agenda without executing its commands."""

    signature: str = "docs:scheduler-info"
    description: str = "Inspect the declared application agenda."

    async def handle(self, app: IApplication, schedule: ISchedule) -> int:
        """Load the application declarations and print their metadata.

        Parameters
        ----------
        app : IApplication
            Application already started by the CLI.
        schedule : ISchedule
            Stopped scheduler used to validate declarations.

        Returns
        -------
        int
            Zero after displaying the declared tasks.
        """
        definition = await app.getScheduler()
        await app.call(definition, "tasks", schedule=schedule)
        tasks = await schedule.info()
        for task in tasks:
            self.writeLine(f"{task['signature']}: {task['details']}")
        return 0
```

Each dictionary contains `signature`, `args`, `kwargs`, `purpose`, `random_delay`, `coalesce`, `max_instances`, `misfire_grace_time`, `start_date`, `end_date`, and `details`. Dates use `YYYY-MM-DD HH:mm:ss` or `None`, without a timezone offset in that text. Results do not include execution history or next run times read from the store.

<a id="schedule-boot"></a>

### `async boot() -> None`

Validates commands and tasks, prepares scheduling on the current loop and application timezone, adds stores, connects events, and registers jobs identified by command signature. Each job invokes Reactor with its signature and tokens. Finally starts the clock and sets wrapper state to `RUNNING`.

Inside the bounded command below, call `await schedule.boot()`.

Requires the command's active loop and a reachable backend. Concurrent `boot()` calls are serialized; a running or paused instance is reused. A failed startup resets state to `STOPPED` and cleans up owned resources. Startup during pending shutdown raises `RuntimeError`: finish `await schedule.wait()` before starting another cycle. Configuration, signatures, connections, serialization, and persisted identity conflicts can still interrupt startup.

In an isolated scheduler test, start the clock, read its state and always close it.

```python
async def run_once(schedule):
    await schedule.boot()
    try:
        return schedule.state()
    finally:
        schedule.shutdown(wait=0)
        await schedule.wait()
```

<a id="schedule-on"></a>

### `on(event: SchedulerEvent, listener: Callable) -> Self`

Registers a callback for an individual global enum member before startup. Returns the same service and replaces its previous callback for that event. Invalid event/callable types raise `TypeError`; registration after startup raises `RuntimeError`.

```python
"""Configure the application scheduler example."""

from orionis.console.entities import SchedulerEvent as SchedulerEventData
from orionis.console.enums import SchedulerEvent


async def log_start(event: SchedulerEventData) -> None:
    """Record the scheduler start notification.

    Parameters
    ----------
    event : SchedulerEventData
        Notification data supplied by the scheduler.

    Returns
    -------
    None
        Complete the registration or notification.
    """
    print(event.description)


schedule.on(SchedulerEvent.STARTED, log_start)
```

For task events, use `schedule.command(...).on(TaskEvent.EXECUTED, callback)`; [listeners](/en/console/scheduler-listeners) explains payloads and callback ordering.

<a id="schedule-state"></a>

### `state() -> str`

Returns `"STOPPED"`, `"RUNNING"`, or `"PAUSED"` from wrapper state. Starts as `STOPPED`; it does not query the backend.

```python
print(schedule.state())
```

<a id="schedule-isrunning"></a>

### `isRunning() -> bool`

Tests whether that state is `RUNNING`.

```python
if schedule.isRunning():
    print("The scheduler is running in this process")
```

<a id="schedule-ispaused"></a>

### `isPaused() -> bool`

Tests whether that state is `PAUSED`.

```python
if schedule.isPaused():
    print("Dispatch is paused")
```

<a id="schedule-isstopped"></a>

### `isStopped() -> bool`

Tests whether the state is `STOPPED`, including after the scheduler emits its shutdown event. Use `await wait()` to await completion and propagate shutdown errors.

```python
if schedule.isStopped():
    print("This scheduler has not started")
```

<a id="schedule-pause"></a>

### `pause() -> bool`

Pauses global dispatch and sets `PAUSED`. Requires a started scheduler in `RUNNING` state; otherwise raises `RuntimeError`. Existing command executions are not cancelled.

```python
schedule.pause()
```

<a id="schedule-resume"></a>

### `resume() -> bool`

Resumes global dispatch and sets `RUNNING`. Requires `PAUSED`, otherwise raises `RuntimeError`. Overdue run times remain subject to coalescing and grace time.

```python
schedule.resume()
```

<a id="schedule-pausetask"></a>

### `pauseTask(signature: str) -> bool`

Pauses future runs of a registered task. Requires a started scheduler and membership in its local active-task set; it does not cancel a current execution.

```python
schedule.pauseTask("docs:scheduled-report")
```

An unstarted scheduler or inactive task raises `RuntimeError`; a locally known task missing from the engine raises `ValueError`. Engine errors are logged and wrapped in `RuntimeError` with their original cause.

<a id="schedule-resumetask"></a>

### `resumeTask(signature: str) -> bool`

Resumes a task paused by this instance. Preconditions and errors mirror `pauseTask()`, except the signature must belong to the paused-task set.

```python
schedule.resumeTask("docs:scheduled-report")
```

<a id="schedule-removetask"></a>

### `removeTask(signature: str) -> bool`

Removes a job and clears it from active/paused sets. Requires a task known to this instance; it does not universally discover unrelated persisted entries outside the loaded agenda.

```python
schedule.removeTask("docs:scheduled-report")
```

Unknown signatures or an unstarted service raise `RuntimeError`; disappearance after the local check raises `ValueError`. Engine failures are logged and wrapped in `RuntimeError`. Removal does not undo effects or automatically cancel a submitted execution. If the code still declares it, the next startup creates it again.

<a id="schedule-removealltasks"></a>

### `removeAllTasks() -> bool`

Deletes all jobs from scheduler stores, clears active/paused sets, and marks known definitions removed. This destructively changes a persisted agenda; it does not delete `tasks()` code.

```python
schedule.removeAllTasks()
```

An unstarted service or backend failure raises `RuntimeError`. Existing command effects are not rolled back.

<a id="schedule-shutdown"></a>

### `shutdown(wait: int | None = None) -> None`

Requests shutdown through a managed async task and returns immediately. `wait` is a preceding delay in seconds, not a job timeout. It accepts nonnegative integers; booleans and other types raise `TypeError`. `None` retains the current delay, initially `0.5` seconds; `0` removes it.

Inside the bounded command below, call `schedule.shutdown(wait=0)` followed by `await schedule.wait()`.

Call after successful startup, once per lifecycle. After the delay, already-pending listeners are awaited and scheduler closure is requested. Its asyncio executor can cancel active commands: internal `wait=True` does not guarantee completed effects or successful command results. Shutdown drains backend work and pending listeners, then sets the state to `STOPPED` and clears running/paused task sets. A later `boot()` rebuilds the backend and clears shutdown state. Calling `boot()` while shutdown is still running raises `RuntimeError`. Repeated `shutdown()` calls share the existing shutdown task.

```python
async def stop_schedule(schedule):
    schedule.shutdown(wait=0)
    await schedule.wait()
```

<a id="schedule-wait"></a>

### `async wait() -> None`

Waits for shutdown completion, including managed backend work and listeners. Without a shutdown request it can wait indefinitely. It returns `None` on success and re-raises a recorded shutdown failure, including cancellation. It does not return individual command results.

Inside the bounded command below, call `await schedule.wait()`.

The owner has already requested shutdown.

```python
async def finish_shutdown(schedule):
    await schedule.wait()
    return schedule.isStopped()
```

<a id="bounded-command-integration"></a>

## Optional check: Bounded command integration

Save this complete command as `app/console/commands/scheduler_demo_command.py`, alongside [the report command](/en/console/task-scheduling#1-create-the-command). It runs its own report declaration in this CLI process; it does not load or replace the application's normal `tasks()` agenda. It requires the existing memory store configuration and refuses a persistent store, where starting an independent demonstration could also run existing stored jobs.

```python
"""Configure the application scheduler example."""

import asyncio

from orionis.console.base import BaseCommand
from orionis.console.contracts import ISchedule
from orionis.console.contracts.store import IScheduleStore
from orionis.console.entities import TaskEvent as TaskEventData
from orionis.console.enums import TaskEvent


class SchedulerDemoCommand(BaseCommand):
    """Run one observed report in this command's scheduler."""

    signature: str = "docs:scheduler-demo"
    description: str = "Run a bounded scheduler demonstration."

    async def handle(self, schedule: ISchedule, stores: IScheduleStore) -> int:
        """Start the demonstration and await its result and shutdown.

        Parameters
        ----------
        schedule : ISchedule
            Stopped scheduler owned by this CLI process.
        stores : IScheduleStore
            Validated scheduler configuration.

        Returns
        -------
        int
            Status returned by the report command.

        Raises
        ------
        RuntimeError
            If the scheduler uses persistence or has already started.
        TimeoutError
            If no execution finishes within five seconds.
        """
        if stores.store != "memory" or not schedule.isStopped():
            message = "Use a stopped memory scheduler for this demo."
            raise RuntimeError(message)
        finished = asyncio.Event()
        status = 1

        async def record_result(event: TaskEventData) -> None:
            """Capture the command status and signal completion.

            Parameters
            ----------
            event : TaskEventData
                Execution outcome supplied by the scheduler.

            Returns
            -------
            None
                Record the outcome for the command owner.
            """
            nonlocal status
            status = int(event.retval)
            finished.set()

        (
            schedule.command("docs:scheduled-report", args=["2026-12", "--format=json"])
            .on(TaskEvent.EXECUTED, record_result)
            .maxInstances(1)
            .everySeconds(1)
        )
        await schedule.boot()
        try:
            await asyncio.wait_for(finished.wait(), timeout=5)
        finally:
            schedule.shutdown(wait=0)
            await schedule.wait()
        return status
```

Run it from the application root:

```shell
uv run orionis docs:scheduler-demo
```

Within five seconds it prints the December JSON report, captures `EXECUTED.retval`, requests shutdown, awaits cleanup, and exits with the report's status. The event timeout bounds observation; shutdown also waits for managed callbacks and job finalizers. A stuck listener can therefore delay cleanup. The native CLI owns application startup and closure; `asyncio` here only waits inside its existing event loop. A long-running deployment should use `uv run orionis schedule:work` to load the normal agenda and lifecycle hooks.

## Startup and operation errors

`schedule:work` reports known backend errors —SQL access, Redis, or `OSError`— and returns `1`. If already started, it requests shutdown first. Unexpected errors propagate to Reactor and its exception handler; `KeyboardInterrupt` and cancellation request shutdown when startup completed.

Reactor handles command exceptions and can convert them to exit codes. Observe both `EXECUTED.retval` and `ERROR.exception`; [Listeners and events](/en/console/scheduler-listeners#exceptions-and-exit-codes) explains the distinction. Listener errors are logged and passed to `ICatch`; they do not automatically stop or retry every future command.
