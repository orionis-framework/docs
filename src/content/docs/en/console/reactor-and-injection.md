---
title: "Reactor facade and programmatic execution"
description: "Every Reactor method, IReactor injection, exit codes and exception handling."
editUrl: true
lastUpdated: false
---

Run `uv run orionis reactor` to [browse and review commands](/en/console/reactor) interactively. The CLI opens this explorer separately from the 76 registered signatures.

Reactor locates, parses and executes commands. The CLI, scheduled commands and calls from other components pass through this same service. Import the public facade as follows:

`from orionis.support.facades import Reactor`

Writing, questions and progress bars belong to [Console and its helpers](/en/console/console-output). Reactor does not return captured stdout or a structured handler result: it returns an exit code.

<a id="reactor-construction"></a>

## Service, provider and dependencies

The implementation is `orionis.console.core.reactor.Reactor`, with this technical constructor:

```text
Reactor(
    app: IApplication,
    loader: Loader,
    executer: Executor,
    logger: ILogger,
    catch: ICatch,
    performance_counter: PerformanceCounter,
) -> None
```

The native provider registers `IReactor` as a singleton with alias `x-orionis-IReactor` and pins the facade during boot. The container constructs the loader, executor and other services. Ordinary usage needs neither an additional provider nor manual Reactor construction.

The facade and `IReactor` access the same manager; import the contract from `orionis.console.core.contracts.reactor`. All operations below assume a booted application.

```python
from orionis.console.core.loader import Loader


async def lookup(loader: Loader):
    commands = await loader.all()
    return "list" in commands, await loader.get("list")
```

Use this constructor only in an isolated integration test. In regular application code, request the existing service through dependency injection.

```python
from orionis.console.core.reactor import Reactor
from orionis.console.core.loader import Loader
from orionis.support.performance import PerformanceCounter


def build_reactor(app, executor, logger, catch):
    return Reactor(app, Loader(app), executor, logger, catch, PerformanceCounter())
```

<a id="reactor-call"></a>

## call: execute a command

```text
async call(signature: str, args: list[str] | None = None) -> int
```

`signature` is the registered name without the executable. `args` is the list of tokens after the signature; `None` means no arguments.

Save as `app/console/commands/dispatch_greeting_command.py` in the existing application:

```python
"""Invoke the registered greeting command."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Reactor


class DispatchGreetingCommand(BaseCommand):
    """Invoke the registered greeting command."""

    timestamps: bool = False
    signature: str = "docs:dispatch-greeting"
    description: str = "Invoke the registered greeting command."

    async def handle(self) -> int:
        """
        Invoke the registered greeting command.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return await Reactor.call("docs:greet", ["Ada", "--times", "2"])
```

```shell
uv run orionis docs:dispatch-greeting
```

First add `docs:greet` from [the console introduction](/en/console#create-first-command); it accepts a name and `--times`. Each value is a separate list element: do not pass a shell string such as `"Ada --times 2"` or include `python`, `reactor` or `orionis`. A value containing spaces is one element, such as `"Ada Lovelace"`; shell quotes are not part of it.

The call runs in the same process and awaits the handler. It creates no independent process, does not enqueue a job and has no general execution timeout. It follows this flow:

```mermaid
sequenceDiagram
    accTitle: Executing a command through Reactor
    participant C as CLI or component
    participant R as Reactor
    participant L as Loader and parser
    participant A as Container
    participant H as Handler
    C->>R: await call(signature, tokens)
    R->>A: Open CONSOLE scope
    R->>L: Resolve command and parse tokens
    L-->>R: Class, method and arguments
    R->>A: build(class)
    alt Implements IBaseCommand
        R->>H: setArguments(values)
        R->>A: call(instance, method) with DI
    else Route handler without IBaseCommand
        R->>A: call(instance, method, **values) with DI
    end
    A->>H: Execute and await result
    H-->>R: Return value or exception
    R-->>C: Integer code or exit handling
```

An integer returned by the handler is preserved, including nonzero values. Other successful return types normalize to `0`. A nonzero code selects `FAIL` feedback when timestamps are enabled and is delivered to `handleResult` as a failed result. It retains its original integer value and does not manufacture an exception. Successful zero outcomes select `DONE`. Check the returned value; the base failed-result hook does not add an ERROR log.

A Reactor call opens its own console scope and isolated failure operation, without repeating CLI startup or shutdown. Scoped dependencies belong to that call; do not retain them in a process singleton. Use `await app.invoke(...)` or `await app.call(...)` for structured service results without CLI parsing, or `await app.handleCommand([...])` when the existing application must run its CLI lifecycle.

```python
async def host_main(app):
    return await app.handleCommand(["list"])
```

<a id="reactor-hascommand"></a>

## hasCommand: check a signature

```text
async hasCommand(signature: str) -> bool
```

Returns whether the loader finds the signature. It can load metadata and construct its parser; it does not execute the handler or verify that its business operation will succeed.

Save as `app/console/commands/conditional_greeting_command.py` in the existing application:

```python
"""Check registration before dispatch."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Reactor


class ConditionalGreetingCommand(BaseCommand):
    """Check registration before dispatch."""

    timestamps: bool = False
    signature: str = "docs:conditional-greeting"
    description: str = "Check registration before dispatch."

    async def handle(self) -> int:
        """
        Check registration before dispatch.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        if not await Reactor.hasCommand("docs:greet"):
            return 1
        return await Reactor.call("docs:greet", ["Ada"])
```

```shell
uv run orionis docs:conditional-greeting
```

Import or configuration errors during this query can propagate. Unlike `call()`, `hasCommand()` does not wrap the operation in the same exception handler.

<a id="reactor-info"></a>

## info: inspect metadata

```text
async info() -> list[CommandInfo]
```

`CommandInfo` is a `TypedDict` defined in `orionis.console.entities.command`.

Materializes the complete registry, excludes signatures that both **start and end** with `__`, and sorts by signature. Each dictionary contains:

| Key | Contents |
| --- | --- |
| `timestamps` | Executor flag. |
| `signature` | CLI name. |
| `description` | Help description. |
| `arguments` | `argparse.ArgumentParser` built by the loader. |
| `object` | Handler class reference. |
| `method` | Method name to invoke. |

Save as `app/console/commands/command_catalog_command.py` in the existing application:

```python
"""List registered command signatures."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Reactor


class CommandCatalogCommand(BaseCommand):
    """List registered command signatures."""

    timestamps: bool = False
    signature: str = "docs:command-catalog"
    description: str = "List registered command signatures."

    async def handle(self) -> int:
        """
        List registered command signatures.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        metadata = await Reactor.info()
        for item in metadata:
            self.writeLine(item["signature"])
        return 0
```

```shell
uv run orionis docs:command-catalog
```

Do not serialize the entire list directly as JSON: it contains classes and parsers. The service caches and returns that same list without copying it; treat it as read-only. It is not a mechanism for adding or modifying commands. Loading errors can propagate.

<a id="reactor-command"></a>

## command: register a CLI route

```text
command(
    signature: str,
    handler: list[type[Any] | str | None] | str,
) -> ICommand
```

This **synchronous** method returns a builder. In actual usage, pass an importable class, `[Class, "method"]` or `[Class]` to use `__call__`. Broad contract annotations do not mean import strings or a `None` method are accepted: loader validation requires a callable reference and a valid method name.

```python
"""Demonstrate the console API."""

from orionis.support.facades import Reactor


class StatusHandler:
    """Demonstrate the console API."""

    async def __call__(self) -> int:
        """
        Verify the documented console behavior.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return 0


Reactor.command("docs:status", StatusHandler).description(
    "Check command wiring."
).timestamp(enabled=False)
```

Save this complete definition in the existing `routes/console.py` (or its configured equivalent), before loading the registry. Run `uv run orionis docs:status`; it exits with `0`. The builder supports `.description()`, `.arguments()`, `.timestamp()` and `.get()`; see [its reference and DI examples](/en/console/command-routing).

```python
from orionis.console import Argument


def declare_limit(builder):
    return builder.arguments([Argument(name_or_flags="--limit", type_=int, default=10)])
```

<a id="reactor-injection"></a>

## Inject IReactor through constructors or methods

A component performing several CLI operations can retain the injected contract:

Save as `app/console/commands/greeting_workflow_command.py` in the existing application:

```python
"""Resolve a workflow with constructor injection."""

from orionis.console.base import BaseCommand
from orionis.console.core.contracts.reactor import IReactor


class ReportWorkflow:
    """Resolve a workflow with constructor injection."""

    def __init__(self, reactor: IReactor) -> None:
        """
        Verify the documented console behavior.

        Parameters
        ----------
        reactor : IReactor
            Value supplied for reactor.

        Returns
        -------
        None
            Complete the operation.
        """
        self.reactor = reactor

    async def build(self) -> int:
        """
        Verify the documented console behavior.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return await self.reactor.call("docs:greet", ["Ada"])


class GreetingWorkflowCommand(BaseCommand):
    """Resolve a workflow with constructor injection."""

    timestamps: bool = False
    signature: str = "docs:greeting-workflow"
    description: str = "Resolve a workflow with constructor injection."

    async def handle(self, workflow: ReportWorkflow) -> int:
        """
        Resolve a workflow with constructor injection.

        Parameters
        ----------
        workflow : ReportWorkflow
            Value supplied for workflow.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return await workflow.build()
```

```shell
uv run orionis docs:greeting-workflow
```

For a single action, receive it in a container-invoked method:

Save as `app/console/commands/injected_greeting_command.py` in the existing application:

```python
"""Inject the command dispatcher into the handler."""

from orionis.console.base import BaseCommand
from orionis.console.core.contracts.reactor import IReactor


class InjectedGreetingCommand(BaseCommand):
    """Inject the command dispatcher into the handler."""

    timestamps: bool = False
    signature: str = "docs:injected-greeting"
    description: str = "Inject the command dispatcher into the handler."

    async def handle(self, reactor: IReactor) -> int:
        """
        Inject the command dispatcher into the handler.

        Parameters
        ----------
        reactor : IReactor
            Value supplied for reactor.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return await reactor.call("docs:greet", ["Ada"])
```

```shell
uv run orionis docs:injected-greeting
```

These examples call `docs:greet` from [the first command](/en/console#create-first-command). The nested call opens another scope and returns its code to the outer command. Avoid cycles of commands calling each other. Annotating services on a direct Python method call does not activate DI: the container or Reactor must invoke it.

```python
async def inspect_signature(app, handler):
    return await app.invoke(handler)
```

<a id="reactor-exceptions"></a>

## Exceptions, help and cancellation

Within the normal `call()` flow, an `Exception` is observed with the command or `[Class.method]` in operation metadata. Its original identity, arguments and traceback are preserved. `ICatch.exception()` requests CLI presentation from the same handling plan; logging and presentation use the shared failure policy. When that handling completes successfully, Reactor returns `1`. Use the [global exception handler](/en/exceptions) to customize presentation and reporting; you do not need to repeat the same diagnostics around every command.

A command can also catch an error and return its own code. Reactor cannot recognize a failure silently swallowed by a handler returning `None`; see the individual behavior of [built-in commands](/en/console/built-in-commands).

The parser uses `SystemExit`: help normally exits with `0`, and invalid usage with `2`. `SystemExit` is not an `Exception` and is not converted to return code `1`. Programmatic help calls must handle it explicitly:

Save as `app/console/commands/greeting_help_command.py` in the existing application:

```python
"""Display nested help and keep control of the caller."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Reactor


class GreetingHelpCommand(BaseCommand):
    """Display nested help and keep control of the caller."""

    timestamps: bool = False
    signature: str = "docs:greeting-help"
    description: str = "Display nested help and keep control of the caller."

    async def handle(self) -> int:
        """
        Display nested help and keep control of the caller.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        try:
            return await Reactor.call("docs:greet", ["--help"])
        except SystemExit as result:
            return result.code if isinstance(result.code, int) else 1
```

```shell
uv run orionis docs:greeting-help
```

Async cancellation, `KeyboardInterrupt` and other exits outside `Exception` also bypass that handler. Errors while opening/closing the scope, starting measurements before the catch block, or inside the logger/catcher itself can propagate. The `int` return contract describes an execution that completes this flow; it does not guarantee converting every process error into a code.

Only the CLI owner should request presentation in an active command scope. Do not report an exception already handled by Reactor.

```python
async def present_cli_error(catch, error):
    await catch.exception(error)
```

<a id="command-events"></a>

## Manual commands and task events

A manual `Reactor.call()` does not itself emit scheduler events. `EXECUTED`, `ERROR`, `MISSED` and listener hooks belong to commands executed as scheduler tasks. If Reactor returns `1` without raising to the scheduler, it can emit `EXECUTED` with `retval=1`, rather than necessarily `ERROR`. See [listeners and events](/en/console/scheduler-listeners).

Run `uv run orionis docs:greet Ada --times 4` to observe status `2` from its range check. A nested `await Reactor.call("docs:greet", ["Ada", "--times", "4"])` returns the same `2`; it does not raise a business exception.
