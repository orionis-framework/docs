---
title: "Console and task scheduling"
description: "Learn to run and create commands, use Reactor and schedule tasks with Schedule."
editUrl: true
lastUpdated: false
---

Run `uv run orionis reactor` to [browse and review commands](/en/console/reactor) interactively. The CLI opens this explorer separately from the 76 registered signatures.

The console exposes application operations as **commands**: each signature selects a handler, its arguments are validated and the container injects its services. **Reactor** discovers and executes commands. The **scheduler** schedules their execution through the **`Schedule`** facade and a dedicated process.

This section uses **Python 3.14 or later and your existing application**. Keep its environment, dependencies, `APP_KEY`, routes, providers and data. Examples add modules to the current project; the CLI and native test runner own its lifecycle.

`Scheduler` is a conventional name for an application class extending `BaseScheduler`; the public facade is `Schedule`. Its configuration lives in `config/scheduler.py`. [Queues](/en/queues) use `config/queue.py`: persisting a job and scheduling a command are separate operations.

## Run the CLI

Open a terminal at the application root containing `pyproject.toml` and `bootstrap/app.py`, then run:

```shell
uv run orionis about
uv run orionis list
uv run orionis make:console-command --help
```

`about` identifies the installed package; `list` shows this application's registry. A signature's help describes its arguments before executing its handler, although the CLI still loads bootstrap. Check that the selected environment belongs to the project.

The `orionis` executable loads `bootstrap.app` from the current directory and dispatches the application; it requires no `reactor` file. If your project retains that compatibility entrypoint, `uv run python reactor list` uses its wrapper. These guides recommend **`uv run orionis ...`**. You can also use `orionis ...` in an already activated virtual environment.

Before adding commands, inspect `bootstrap/app.py`: discovery uses `app_console_commands` (normally `app/console/commands`) and fluent routes need a file registered through `withRouting(console=...)`. Custom paths take precedence. If this context is missing, see [bootstrap:console](/en/console/built-in-bootstrap#command-bootstrap-console); retain the application's other registrations.

If you see `Could not load bootstrap.app from this project`, return to the root and check that `bootstrap/app.py` exports the created application. Do not work around the error by constructing another application in each command. See [startup and lifecycle](/en/getting-started/architecture-and-lifecycle).

<a id="cli-syntax"></a>

## Syntax, help and exit codes

```text
uv run orionis <signature> [arguments] [options]
```

Without a signature, or with initial `-h` / `--help`, the list is displayed. After a signature, `--help` inspects that operation. Positional values follow declaration order; long options cannot be abbreviated. Each command declares its flags: inspect its help before using `--force`, `--quiet` or other options.

| Result | Behavior |
| --- | --- |
| The handler returns `0` or a non-integer value | Reactor returns `0`. Always return an explicit `int` in your commands. |
| The handler returns another integer | Reactor preserves that status and records the failed result. |
| Reactor handles an ordinary exception | Returns `1` and presents diagnostics. A bootstrap or infrastructure failure can propagate outside this flow. |
| `argparse` help or input error | Raises `SystemExit(0)` or normally `SystemExit(2)`. In a terminal this becomes the process status. |
| Cancellation or interruption | Does not indicate success; handling depends on the runtime and command. |

A `bool` is an `int` subtype in Python: returning `True` produces status `1`. Use `return 0` for success. The [built-in command reference](/en/console/built-in-commands) explains specific effects and statuses. For automation, check the process status (`$LASTEXITCODE` in PowerShell or `$?` in a POSIX shell).

<a id="create-first-command"></a>

## Create and run your first command

Choose a signature absent from `list`. This generator creates `app/console/commands/docs_greet_command.py` with the default paths:

```shell
uv run orionis make:console-command docs_greet --signature docs:greet --description "Greet a person up to three times."
```

The generator preserves existing files. If you already created this example, edit its module instead of generating it again. Replace the generated content with this complete module:

```python
# ruff: noqa: PLR2004
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Expose a bounded greeting through the existing application's CLI."""

from typing import ClassVar

from orionis.console import Argument
from orionis.console.base import BaseCommand


class DocsGreetCommand(BaseCommand):
    """Print a greeting without changing application data."""

    signature: str = "docs:greet"
    description: str = "Greet a person up to three times."
    timestamps: bool = False
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="name", type_=str, help="Name to greet."),
        Argument(
            name_or_flags=("--times", "-n"),
            type_=int,
            default=1,
            help="Number of greetings, from 1 to 3.",
        ),
    ]

    async def handle(self) -> int:
        """Validate the repetition count and print each greeting.

        Returns
        -------
        int
            Return zero after printing, or two for a count outside 1 through 3.
        """
        count = self.getArgument("times")
        if not 1 <= count <= 3:
            self.error("--times must be between 1 and 3.", timestamp=False)
            return 2
        name = self.getArgument("name")
        for _ in range(count):
            self.writeLine(f"Hello, {name}!")
        return 0
```

```shell
uv run orionis docs:greet --help
uv run orionis docs:greet Ada --times 2
```

The second invocation prints two `Hello, Ada!` lines and returns `0`. The parser converts `--times` to an integer; `--times many` exits with `2` before entering the handler. `--times 0` reaches the handler, which rejects the range with `2`. This command does not change business data.

The loader imports the class from the configured directory. You do not also need a route registration for discovery. Reactor creates an instance inside its scope, supplies values through `getArgument()` and invokes `handle()`. In a `BaseCommand` class, method parameters are reserved for injected services. See [creation and injection](/en/console/creating-commands#complete-command) for an example with services and several arguments.

<a id="test-the-command-in-the-application"></a>

## Optional check: Test the command in the application

Save this module as `tests/console_docs/test_console_greeting.py`. The native runner injects `IReactor` and uses the project's real registry; you do not need a second test application or an event loop:

```python
# ruff: noqa: PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Check the greeting through the existing application's command registry."""

from contextlib import redirect_stdout
from io import StringIO

from orionis.console.core.contracts.reactor import IReactor
from orionis.test import TestCase


class TestConsoleGreeting(TestCase):
    """Verify command discovery, output and input failures."""

    async def testGreeting(self, reactor: IReactor) -> None:
        """Execute the registered command with valid CLI tokens.

        Parameters
        ----------
        reactor : IReactor
            Dispatcher injected by the native application test runner.

        Returns
        -------
        None
            Assert the status and the exact two output lines.
        """
        self.assertTrue(await reactor.hasCommand("docs:greet"))
        output = StringIO()
        with redirect_stdout(output):
            status = await reactor.call("docs:greet", ["Ada", "--times", "2"])
        self.assertEqual(status, 0)
        self.assertEqual(output.getvalue().splitlines(), ["Hello, Ada!"] * 2)

    async def testRejectedCount(self, reactor: IReactor) -> None:
        """Reject an out-of-range count through the command handler.

        Parameters
        ----------
        reactor : IReactor
            Dispatcher injected by the native application test runner.

        Returns
        -------
        None
            Assert the business status without printing any greeting.
        """
        output = StringIO()
        with redirect_stdout(output):
            status = await reactor.call("docs:greet", ["Ada", "--times", "0"])
        self.assertEqual(status, 2)
        self.assertNotIn("Hello,", output.getvalue())

    async def testParserFailure(self, reactor: IReactor) -> None:
        """Retain argparse's SystemExit for malformed input tokens.

        Parameters
        ----------
        reactor : IReactor
            Dispatcher injected by the native application test runner.

        Returns
        -------
        None
            Assert parser status two before the handler executes.
        """
        with self.assertRaises(SystemExit) as captured:
            await reactor.call("docs:greet", ["Ada", "--times", "many"])
        self.assertEqual(captured.exception.code, 2)
```

```shell
uv run orionis tests --start-dir tests/console_docs/test_console_greeting.py --no-panel
```

There are three cases: correct output, handler validation and parser rejection. Stdout capture only isolates the output assertion within the test. `tests` is a dispatch alias for the native `test` runner; if your application declares its own `tests` command, use `uv run orionis test` with the same options.

## From commands to scheduling

```mermaid
flowchart TD
    accTitle: Manual commands and scheduled tasks
    A[Terminal: uv run orionis] --> R[Reactor]
    B[Application Scheduler] --> S[Schedule: calendar and listeners]
    S --> P[Active schedule:work process]
    P --> R
    C[Async component: await Reactor.call] --> R
    R --> L[Loader and parser]
    L --> D[Scope and container]
    D --> H[Command handler]
    H --> O[Exit code and diagnostics]
```

For a recurring operation, complete [the scheduler example](/en/console/task-scheduling), add its class through `withScheduler(...)` in the existing bootstrap and inspect the calendar:

```shell
uv run orionis schedule:list
uv run orionis schedule:work
```

The second command remains active until you stop it; use a supervised process to keep scheduling available. Declaring frequencies does not create a daemon. There is no native `schedule:run` command. If you choose a SQL store, configure and prepare its tables as described in [configuration](/en/console/scheduler-configuration).

Manual Reactor calls do not activate task listeners. APScheduler treats an execution returning `1` as a completed execution carrying that value: `onSuccess` must inspect `event.retval` to distinguish a business failure. See [listeners](/en/console/scheduler-listeners) for exceptions, missed runs and concurrency limits.

Merge these settings into the existing bootstrap declarations. Keep the other route files and the single final creation step.

```python
from app.console.scheduler import Scheduler


def register_scheduler(app):
    app.withRouting(console="routes/console.py")
    app.withScheduler(Scheduler)
    return app.create()
```

## Guide map

| Need | Documentation |
| --- | --- |
| Generate and organize commands | [Create commands and inject services](/en/console/creating-commands) |
| Declare and read CLI input | [Arguments and options](/en/console/commands-and-arguments) |
| Register a class/method through routes | [Console routes](/en/console/command-routing) |
| Write messages and tables | [Text, tables and output](/en/console/console-output) |
| Ask the operator for input | [Questions and interactive input](/en/console/interactive-input) |
| Show progress and manage delays | [Progress](/en/console/progress) |
| Run and inspect commands from code | [Reactor facade](/en/console/reactor-and-injection) |
| Configure discovery and invalidation | [Command caching](/en/console/command-cache) |
| Create the application scheduler | [Schedule tasks](/en/console/task-scheduling) |
| Schedule a command with arguments | [Schedule.command()](/en/console/scheduler-execution#schedule-command) |
| Persist schedules | [Scheduler configuration](/en/console/scheduler-configuration) |
| Choose any supported frequency | [Frequencies and calendars](/en/console/scheduler-frequencies) |
| React to outcomes and errors | [Listeners and events](/en/console/scheduler-listeners) |
| Control Schedule through its API | [Scheduler execution and API](/en/console/scheduler-execution) |
| Inspect all built-in operations | [Command catalog](/en/console/built-in-commands) |
| Review integration contracts and tools | [Technical reference](/en/console/api-reference) |
