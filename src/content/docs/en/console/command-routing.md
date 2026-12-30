---
title: "Console route commands"
description: "Register class and method handlers in routes/console.py with arguments and dependency injection."
editUrl: true
lastUpdated: false
---

Console routes expose a class method as a CLI command through `Reactor.command()`. Use this style when an operation already belongs to a regular class. It runs through the same parser, console scope and exit-code handling as a discovered command.

<a id="console-routes"></a>

## Where to register routes

Open your existing `bootstrap/app.py` and find the `console` entry in its `app.withRouting(...)` call. Use the file registered there, normally `routes/console.py`. If there is no console entry, add `console="routes/console.py"` to **that existing call**, before `app.create()`, and create the importable file. Preserve the other route contexts and providers. To load several files, set that argument to `["routes/console.py", "routes/reports.py"]` and create both files.

The loader imports console route modules while discovering metadata. Module-level code should declare routes; business work belongs in the handler. A valid compiled metadata cache can bypass route discovery, so do not rely on route imports for application startup side effects.

Merge these settings into the existing bootstrap declarations. Keep the other route files and the single final creation step.

```python
def configure_console(app):
    app.withRouting(console="routes/console.py")
    return app.create()
```

<a id="fluent-construction"></a>

## Register an invokable class

First complete the [inventory tutorial](/en/console/creating-commands#complete-command), which supplies `InventoryCatalog`. Create `app/console/handlers/stock_level_handler.py` and save this module. The health handler demonstrates `__call__`; the stock handler selects a named method and mixes CLI values with injection.

```python
"""Expose inventory lookup methods for fluent CLI routes."""

from app.services.inventory_report_service import InventoryCatalog
from orionis.console import Console


class StockLevelHandler:
    """Display stock using named CLI values and injected services."""

    async def show(
        self, warehouse: str, sku: str, row_limit: int,
        catalog: InventoryCatalog,
    ) -> int:
        """Print the selected stock rows.

        Parameters
        ----------
        warehouse : str
            Warehouse parsed from the positional argument.
        sku : str
            SKU parsed from the required option.
        row_limit : int
            Row limit parsed using the option's destination name.
        catalog : InventoryCatalog
            Catalog service resolved by the container.

        Returns
        -------
        int
            Zero after printing the selection.

        Raises
        ------
        ValueError
            If the warehouse is unknown.
        """
        rows = catalog.rowsFor(warehouse, [sku], row_limit)
        Console().writeLine(f"Stock: {rows}")
        return 0


class InventoryHealthHandler:
    """Provide a minimal invokable CLI handler."""

    async def __call__(self) -> int:
        """Print readiness and return a successful status.

        Returns
        -------
        int
            Zero after printing the message.
        """
        Console().writeLine("Inventory ready")
        return 0
```

## Select a method and combine arguments with DI

Append the following registration code to your configured console route file. Keep its existing definitions and combine duplicate imports:

```python
"""Register documentation commands alongside existing console routes."""

from app.console.handlers.stock_level_handler import (
    InventoryHealthHandler,
    StockLevelHandler,
)
from orionis.console import Argument
from orionis.support.facades import Reactor

(
    Reactor.command("docs:stock-level", [StockLevelHandler, "show"])
    .description("Show stock for one SKU.")
    .arguments([
        Argument(name_or_flags="warehouse"),
        Argument(name_or_flags="--sku", required=True),
        Argument(name_or_flags=("-l", "--limit"), type_=int, default=1,
                 choices=(1, 2, 3), dest="row_limit"),
    ])
    .timestamp(enabled=False)
)

(
    Reactor.command("docs:inventory-health", [InventoryHealthHandler])
    .description("Check inventory command wiring.")
    .timestamp(enabled=False)
)
```

```shell
uv run orionis docs:inventory-health
uv run orionis docs:stock-level --help
uv run orionis docs:stock-level north --sku A-100 --limit 2
```

The health command prints `Inventory ready`. The stock command prints `Stock: [('A-100', 12)]`; both return `0`. Missing `--sku`, `--limit 4` and abbreviated `--lim` fail parsing with `SystemExit(2)`.

For a handler that does not implement `IBaseCommand`, Reactor forwards parsed values to `app.call()` as keyword arguments. Here `warehouse`, `sku` and `row_limit` must exactly match the method parameters. `dest="row_limit"` maps `--limit` to that name. The annotated `catalog` parameter is resolved as a service. A missing option without a default is omitted from those keywords; give your handler a Python default when omission is intended, or declare an explicit parser default. Avoid reusing a CLI destination as the name of a service dependency.

`[StockLevelHandler, "show"]` selects a method; `[InventoryHealthHandler]` selects `__call__`. Passing a class directly also selects `__call__`. Use importable class references, not instances, import strings, lambdas, closures or free functions. Metadata stores module and class names. Although the broad annotation includes `str`, a raw import path is not accepted as a handler. A fluent handler implementing `IBaseCommand` instead receives values through `setArguments()` and reads `getArgument()`, just like a discovered command.

```python
def test_parsed_values(command):
    command.setArguments({"warehouse": "north"})
    return command.getArgument("warehouse")
```

<a id="fluent-api"></a>

## Fluent builder API

`Reactor.command(signature, handler)` synchronously returns `ICommand`, implemented by `orionis.console.fluent.command.Command`. Configure the returned object before the first registry lookup. Fluent signature and description validation differs from discovered class validation: use the [same naming grammar](/en/console/creating-commands#base-command) and nonempty descriptions deliberately.

The low-level constructor is `Command(signature: str, concrete: Callable[..., Any], method: str = "handle")`. Unlike `Reactor.command()`, its default method is `handle`. It validates a callable reference, a string method name, and an existing callable method; invalid definitions raise `TypeError` or `AttributeError`. Loader registration additionally requires a callable with `__name__` and a nonempty handler list. Use the class/method forms above for reliable reconstruction.

```python
async def inspect_commands(reactor):
    if await reactor.hasCommand("list"):
        catalog = await reactor.info()
        print(len(catalog))
        return await reactor.call("list")
    return 1
```

<a id="fluent-timestamp"></a>

### timestamp(*, enabled: bool = True) -> Self

Enable or disable executor running/completion messages. The initial value is `True`. Pass the keyword `enabled`; a non-boolean raises `TypeError`. This does not change individual output calls.

```python
from orionis.console.fluent.command import Command
from app.console.handlers.stock_level_handler import StockLevelHandler

builder = Command("docs:stock-level", StockLevelHandler, "show")
builder.timestamp(enabled=False)
print(builder.get()[1].timestamps)
```

<a id="fluent-description"></a>

### description(desc: str) -> Self

Replace help text, initially `No description provided.`. Non-string values raise `TypeError`; this builder does not reject an empty string.

```python
from orionis.console.fluent.command import Command
from app.console.handlers.stock_level_handler import StockLevelHandler

builder = Command("docs:stock-level", StockLevelHandler, "show")
builder.description("Inspect stock by warehouse")
print(builder.get()[1].description)
```

<a id="fluent-arguments"></a>

### arguments(args: list[Argument]) -> Self

Replace the complete argument list, initially empty. It does not append to the old list. A non-list or a list containing non-`Argument` values raises `TypeError`. See [argument definitions](/en/console/commands-and-arguments).

```python
from orionis.console import Argument
from orionis.console.fluent.command import Command
from app.console.handlers.stock_level_handler import StockLevelHandler

builder = Command("docs:stock-level", StockLevelHandler, "show")
builder.arguments([Argument(name_or_flags="warehouse")])
print(builder.get()[1].args)
```

<a id="fluent-get"></a>

### get() -> tuple[str, CommandEntity]

Return the signature and metadata entity (class, method, description, timestamps and argument definitions). This neither executes a handler nor builds a parser; the loader consumes the entity. Ordinary route registration only needs the chain above.

`timestamp()`, `description()` and `arguments()` mutate and return the same builder. Register and configure everything before `call()`, `hasCommand()` or `info()` can load metadata. Later registration does not invalidate an existing loader or Reactor's cached metadata list. For persisted changes, use the [cache refresh procedure](/en/console/command-cache#invalidate-command-cache) and restart long-running processes.

```python
from orionis.console.fluent.command import Command
from app.console.handlers.stock_level_handler import StockLevelHandler

builder = Command("docs:stock-level", StockLevelHandler, "show")
signature, definition = builder.get()
print(signature, definition.method)
```
