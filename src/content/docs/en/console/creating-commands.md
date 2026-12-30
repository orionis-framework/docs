---
title: "Create commands and inject services"
description: "Generate a command, understand BaseCommand and receive services through constructors or methods."
editUrl: true
lastUpdated: false
---

A console command gives an application operation a CLI name and a process exit status. This tutorial adds a small inventory report to **your existing application**. Its catalog is fixed example data, so you can learn parsing and injection without configuring a database.

Run commands from the application root containing `bootstrap/app.py` and use its current environment. The examples use `uv run orionis`; when your project requires avoiding dependency synchronization, use `uv run --no-sync orionis` instead. Keep the project's existing bootstrap, routes and providers.

<a id="generator"></a>

## Generate the file

First inspect `bootstrap/app.py` and your configured paths. With the default `app_console_commands` path, run:

```shell
uv run orionis make:console-command inventory_report --signature docs:inventory-report --description "Print an inventory report."
```

This creates `app/console/commands/inventory_report_command.py` and class `InventoryReportCommand`. `name` and `--signature` (`-s`) are required; `--description` (`-d`) defaults to `A custom console command.`. The generator validates the signature, rejects an already registered signature and does not overwrite an existing file. If you already created the example, edit that file directly instead of regenerating it.

The generator uses the configured command path, supports subdirectories such as `reports/export`, and adds `_command`/`Command` suffixes when absent. Use `snake_case` filenames. The generated `handle()` raises `NotImplementedError("Implement the command logic.")`; replace its body before execution. See [generators](/en/console/built-in-generators).

<a id="complete-command"></a>

## Complete and run the command

Create `app/services/inventory_report_service.py` (create the `services` directory if absent). Save this complete module:

```python
"""Provide deterministic inventory data and report formatting."""

import json


class InventoryCatalog:
    """Read inventory rows from the example catalog."""

    def rowsFor(
        self,
        warehouse: str,
        skus: list[str],
        limit: int,
    ) -> list[tuple[str, int]]:
        """Select rows for a warehouse and optional SKU filter.

        Parameters
        ----------
        warehouse : str
            Warehouse name, either north or south.
        skus : list[str]
            Requested SKUs; an empty list selects all rows.
        limit : int
            Maximum number of rows to return.

        Returns
        -------
        list[tuple[str, int]]
            SKU and available quantity pairs.

        Raises
        ------
        ValueError
            If the warehouse is unknown.
        """
        catalog = {
            "north": [("A-100", 12), ("B-200", 7), ("C-300", 0)],
            "south": [("A-100", 4), ("B-200", 9)],
        }
        if warehouse not in catalog:
            message = f"Unknown warehouse: {warehouse}"
            raise ValueError(message)
        rows = catalog[warehouse]
        return [row for row in rows if not skus or row[0] in skus][:limit]


class InventoryPresenter:
    """Render inventory rows for terminal output."""

    def render(
        self,
        warehouse: str,
        rows: list[tuple[str, int]],
        format_name: str,
        tags: list[str],
    ) -> str:
        """Format an inventory selection as text or JSON.

        Parameters
        ----------
        warehouse : str
            Selected warehouse.
        rows : list[tuple[str, int]]
            SKU and quantity pairs.
        format_name : str
            Output format, either text or json.
        tags : list[str]
            Labels supplied by the operator.

        Returns
        -------
        str
            Rendered report.
        """
        if format_name == "json":
            return json.dumps({"warehouse": warehouse, "rows": rows, "tags": tags})
        lines = [f"Warehouse: {warehouse}"]
        lines.extend(f"{sku}: {quantity}" for sku, quantity in rows)
        if tags:
            lines.append(f"Tags: {', '.join(tags)}")
        return "\n".join(lines)
```

Replace the generated `app/console/commands/inventory_report_command.py` with:

```python
"""Expose the inventory report through the application CLI."""

from typing import ClassVar, cast

from app.services.inventory_report_service import InventoryCatalog, InventoryPresenter
from orionis.console import Argument
from orionis.console.base import BaseCommand


class InventoryReportCommand(BaseCommand):
    """Print inventory with parsed options and injected services."""

    signature: str = "docs:inventory-report"
    description: str = "Print an inventory report."
    timestamps: bool = False
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="warehouse", help="Warehouse: north or south."),
        Argument(
            name_or_flags="--sku",
            action="append",
            default=[],
            help="Filter a SKU; repeat to select several.",
        ),
        Argument(
            name_or_flags=("-l", "--limit"),
            type_=int,
            default=2,
            help="Maximum rows; must be positive.",
        ),
        Argument(
            name_or_flags=("-f", "--format"),
            choices=("text", "json"),
            default="text",
            dest="format_name",
        ),
        Argument(name_or_flags="--verbose", action="store_true", default=False),
        Argument(name_or_flags="--tag", nargs="*", default=[]),
    ]

    def __init__(self, catalog: InventoryCatalog) -> None:
        """
        Initialize command state and retain the catalog service.

        Parameters
        ----------
        catalog : InventoryCatalog
            Catalog resolved by the application container.

        Returns
        -------
        None
            Retain the supplied dependencies or serializable job state.
        """
        super().__init__()
        self.catalog = catalog

    async def handle(self, presenter: InventoryPresenter) -> int:
        """Validate the limit and print the inventory report.

        Parameters
        ----------
        presenter : InventoryPresenter
            Formatter resolved when the handler is invoked.

        Returns
        -------
        int
            Zero on success or two for a nonpositive limit.

        Raises
        ------
        ValueError
            If the catalog does not contain the warehouse.
        """
        warehouse = cast("str", self.getArgument("warehouse"))
        limit = cast("int", self.getArgument("limit"))
        if limit < 1:
            self.error("--limit must be positive.", timestamp=False)
            return 2
        rows = self.catalog.rowsFor(
            warehouse,
            cast("list[str]", self.getArgument("sku")),
            limit,
        )
        report = presenter.render(
            warehouse,
            rows,
            cast("str", self.getArgument("format_name")),
            cast("list[str]", self.getArgument("tag")),
        )
        self.writeLine(report)
        if self.getArgument("verbose"):
            self.writeLine(f"Selected rows: {len(rows)}")
        return 0
```

Both modules must be importable by the application. The command file imports the services directly so their annotations remain available to runtime injection. `cast()` documents the values returned by the parser; it does not convert or validate input.

```shell
uv run orionis docs:inventory-report --help
uv run orionis docs:inventory-report north
uv run orionis docs:inventory-report north --sku A-100 --sku C-300 --limit 3 --format json --tag audit daily
uv run orionis docs:inventory-report south -l 1 --verbose
```

The default invocation prints `Warehouse: north`, `A-100: 12` and `B-200: 7`, then returns `0`. The JSON invocation selects A-100 and C-300 and includes the two tags. The last invocation prints the first south row and `Selected rows: 1`. `--tag` consumes zero or more values from one occurrence; put it at the end as shown. `--sku` accumulates one value from each occurrence.

<a id="base-command"></a>

## Structure and discovery

`BaseCommand` comes from `orionis.console.base` and inherits `Console`. Use its output and prompt methods directly; see [output](/en/console/console-output), [interactive input](/en/console/interactive-input) and [progress](/en/console/progress).

| Member | Default and purpose |
| --- | --- |
| `signature: str` | Required identity. Write arguments in `Argument` definitions, outside the signature. |
| `description: str` | Missing or `None` uses `No description provided.`. An explicitly blank or non-string value is rejected by class discovery. |
| `timestamps: bool` | `True`; enables executor running/completion messages. Individual `self.info(..., timestamp=...)` calls have their own setting. |
| `arguments: ClassVar[list[Argument]]` | Empty list; declare a separate list of definitions on each command. |

Class discovery scans importable modules under `app.path("app_console_commands")`. It registers subclasses of `BaseCommand` defined in those modules, excluding imported classes. You do not register each class in a route file. On a fresh metadata build, native commands load first, application classes second and fluent routes last; a later duplicate signature replaces earlier metadata. Choose distinct names rather than relying on replacement order.

The discovered class signature is stripped and must fully match `(?:[a-z][a-z0-9]*:)?[a-z][a-z0-9]*(?:[-_][a-z0-9]+)*`. Valid examples include `greet`, `daily-report`, `daily_report` and `docs:inventory-report`. `daily-report` and `daily_report` remain different names. An uppercase letter, multiple colons, a namespace separator such as `my_app:run`, or consecutive/trailing separators is invalid. The generator validates the same grammar without stripping the supplied value. Follow the convention for fluent registrations too; their builder does not enforce this class-discovery validation.

<a id="base-construction"></a>

### Constructor and handle()

The base constructor is synchronous, `__init__(self) -> None`, and initializes argument state. An overridden constructor must call `super().__init__()`. The base `async handle(self) -> None` raises `NotImplementedError`. A subclass may implement a synchronous handler or an asynchronous one and return an integer status. Use `async def` and `await` for asynchronous work.

For an isolated test, pass the inventory command and its presenter explicitly.

```python
async def test_report(command, presenter):
    command.setArguments({})
    print(command.getArguments())
    return await command.handle(presenter)
```

<a id="dependency-injection"></a>

## Constructor and method injection

In the complete example, Reactor opens a console dependency scope, parses the CLI, and builds `InventoryReportCommand` through the application container. The constructor receives `InventoryCatalog`. Reactor assigns parsed data with `setArguments()` and calls `handle()` through the container, which supplies `InventoryPresenter`.

These concrete services require no custom provider. A dependency typed as a contract requires an appropriate binding in one of your registered providers. Keep injectable annotations importable at runtime. Resolve scoped services during the command's active scope; do not reuse request-scoped instances saved by a previous HTTP request.

**Class commands read CLI data through `getArgument()` or `getArguments()`.** Adding `warehouse: str` to `InventoryReportCommand.handle()` does not inject the warehouse token. Its parameters are for service injection. A regular class registered as a [fluent route](/en/console/command-routing) receives CLI values by parameter name instead. Calling `handle()` directly in Python skips parsing, argument assignment and automatic injection.

When HTTP, jobs or another command need inventory data, inject `InventoryCatalog` and call `rowsFor()` to receive structured rows. [Programmatic Reactor dispatch](/en/console/reactor-and-injection) returns an exit status rather than that business data.

```python
async def inventory_location(app, reactor):
    return app.path("app_console_commands"), await reactor.info()
```

<a id="command-exceptions"></a>

## Errors and exit codes

Run these independently; a shell may stop after a failing command:

```shell
uv run orionis docs:inventory-report north --limit 0
uv run orionis docs:inventory-report unknown
uv run orionis docs:inventory-report north --limit invalid
uv run orionis docs:inventory-report north --format csv
```

| Case | Outcome |
| --- | --- |
| Valid operation | `handle()` returns `0`. |
| Nonpositive limit | The handler prints its validation message and returns `2`. |
| Unknown warehouse | `rowsFor()` raises `ValueError`; Reactor reports a handled execution failure and normally returns `1`. |
| Invalid integer, choice, missing warehouse or unknown option | Argparse fails before building the command; `SystemExit(2)` propagates. |
| `--help` | Displays help and raises `SystemExit(0)` before the handler. |

Return integers explicitly. A normal non-integer return, including `None`, becomes `0`; `bool` is an `int` subtype, so avoid `True`/`False` as statuses. A nonzero result is retained and reported as a failed result by the failure runtime. Reactor observes ordinary caught execution exceptions, invokes the console exception handler, and normally returns `1`; scope setup, failure reporting or cancellation can still propagate errors. `SystemExit` is outside `except Exception`.

Catch an exception locally only when you can recover or choose a useful status; catching it and falling through can report success. Return a status for normal completion. [Process-exit helpers](/en/console/console-output) and prompts affect unattended dispatch, while a scheduled nonzero result has its own [listener semantics](/en/console/scheduler-listeners). If command changes do not appear, follow [discovery and cache](/en/console/command-cache).
