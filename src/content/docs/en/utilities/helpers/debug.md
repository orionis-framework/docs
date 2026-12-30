---
title: "Debug"
description: "Inspect values with Debug.dump() and Debug.dd(), using console output or an HTTP diagnostic page."
editUrl: true
lastUpdated: false
---

Use this helper within the services and handlers of your **existing Orionis application**. Keep the current environment, configuration and runtime. The reference operations below act on values your application already owns; the commands and tests at the end are optional diagnostics.

While diagnosing an existing local controller or service, call `Debug.dump({"report_id": 7, "status": "ready"}, show_types=True)` with synthetic or redacted values. The handler continues normally and the dump appears in the current server console. Use `dd` only when deliberately interrupting that request before response transmission, then remove the diagnostic from the business path. Neither call requires a new route, a separate server or a new debug configuration.

`Debug` is the public facade for the registered dumper. Import it from `orionis.support.facades` in the module being diagnosed. Inspect only synthetic or appropriately redacted data: neither console dumping nor an HTML dump is a secret-filtering API. Never send diagnostics to a protocol's reserved stdout, such as MCP stdio.

## Availability and synchronous calls

The native `DumperProvider` binds `IDumper` as a singleton and pins `Debug` during its asynchronous boot. After that startup completes, `Debug.dump()` and `Debug.dd()` are **synchronous**, also inside async handlers: do not add `await`. Before pinning, service facades can dispatch awaitably; the existing application's native startup prepares that service. No custom provider or manual `Debug.pin` is needed.

## `dump()`: inspect and continue

<a id="debug-method-dump"></a>

`dump()` accepts multiple values and returns `None`. It does not return the supplied value or an HTTP response. In an HTTP controller, the normal response continues and the dump goes to the server console; it does not depend on `APP_DEBUG` to print.

```python
from orionis.support.facades import Debug

rows = [{"status": "draft"}]
Debug.dump(rows, show_types=True)
print(len(rows))
```

## `dd()`: inspect and stop

<a id="debug-method-dd"></a>

The optional `docs:utility-debug-stop` check at the end **deliberately exits with status 1** after displaying synthetic data. Do not interpret it as a passing command or invoke it in a process that must continue. In the console, `redirect_output=False` uses `sys.exit(1)`; `True` uses `os._exit(1)`, which terminates immediately and bypasses ordinary cleanup. Keep the default for this example.

| Context | Effect of dd |
| --- | --- |
| HTTP, `app.debug=True` | The kernel returns an HTML dump and ends only the current request, for ASGI and RSGI. |
| HTTP, `app.debug=False` | The ordinary error handler receives the runtime error; dump values are not rendered. |
| Console / outside HTTP scope | Print and terminate the process with status 1. |

HTTP interruption must happen during request dispatch, before response transmission begins. Do not use it in a streaming generator after sending starts; outside the kernel's exception boundary the error propagates. Let the interruption reach the kernel rather than swallowing it in a broad exception handler. The diagnostic page includes file and line information and uses `Cache-Control: no-store`; do not expose this diagnostic route in production. The standard `APP_DEBUG` setting supplies creation-time `app.debug`.

```python
from orionis.support.facades import Debug

Debug.dd({"item_count": 0}, show_types=True, redirect_output=False)
```

## Shared options

All options are keyword-only; both methods return `None`:

| Option | Default | Purpose |
| --- | --- | --- |
| `show_types: bool` | `False` | Include value types. |
| `show_index: bool` | `False` | Number the supplied values. |
| `expand_all: bool` | `True` | Expand nested structures. |
| `max_depth: int \| None` | `None` | Limit representation depth. |
| `module_path: str \| None` | `None` | Override source path; HTTP dd detects the caller when omitted. |
| `line_number: int \| None` | `None` | Override source line. |
| `redirect_output: bool` | `False` | Handle original console streams; does not select an HTTP destination. |
| `insert_line: bool` | `False` | Add spacing around output. |

## Scripts and debugging during boot

`Dumper` remains available from `orionis.console` without a container. This does not make `Dumper` an export of `orionis.support.facades`: that namespace exports `Debug`. For injected service access use `IDumper` from `orionis.console.debug.contracts.dumper`. The template global [`dump(*values)`](/en/views/globals#dumpvalues) returns HTML for a view and is a different API.

## Optional: inspect a synthetic case with a command

If you want an isolated check, add this complete module only when its path is unused and the application's existing command discovery includes that directory. It uses synthetic data within normal CLI dispatch; installing it is not required to use this helper in a service.

```python title="app/console/commands/utility_debug_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Debug


class UtilityDebugCommand(BaseCommand):
    """Inspect synthetic data and continue native command dispatch."""

    signature: str = "docs:utility-debug"
    description: str = "Inspect synthetic data and continue the command."
    timestamps: bool = False

    def handle(self) -> int:
        """
        Execute the documented operation in the existing application.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        Debug.dump({"report_id": 7, "status": "ready"}, show_types=True)
        self.writeLine("Command continued")
        return 0


class UtilityDebugStopCommand(BaseCommand):
    """Demonstrate a controlled console exit with synthetic data."""

    signature: str = "docs:utility-debug-stop"
    description: str = "Demonstrate the deliberate console exit from dd."
    timestamps: bool = False

    def handle(self) -> None:
        """
        Execute the documented operation in the existing application.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        Debug.dd({"report_id": 7}, show_types=True)
```

```shell
uv run orionis docs:utility-debug
```

```shell
uv run orionis docs:utility-debug-stop
```

`docs:utility-debug` displays the synthetic mapping and `Command continued`, with exit status `0`. The `docs:utility-debug-stop` variant deliberately exits with status `1`; run it only as an isolated diagnostic process.

## Optional native checks

The following tests are optional regression checks in the current application. They are not part of the helper's runtime setup.

These two complete native tests exercise the existing registered service and synchronous output. The controlled `SystemExit` is caught inside the second test, so the runner continues:

```python title="tests/utility_runtime_docs/test_debug.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

from contextlib import redirect_stdout
from io import StringIO
from orionis.console import Dumper
from orionis.console.debug.contracts.dumper import IDumper
from orionis.support.facades import Debug
from orionis.test import TestCase


class TestUtilityDebug(TestCase):
    """Verify the registered dumper and controlled diagnostic output."""

    async def testRegisteredService(self, dumper: IDumper) -> None:
        """
        Verify synchronous facade output and the registered dumper identity.

        Parameters
        ----------
        dumper : IDumper
            Dumper service supplied by the existing application container.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        self.assertIs(await Debug.resolve(), dumper)
        output = StringIO()
        with redirect_stdout(output):
            result = Debug.dump({"utility_probe": "ready"})
        self.assertIsNone(result)
        self.assertIn("utility_probe", output.getvalue())

    def testStandaloneConsoleHelper(self) -> None:
        """
        Verify the deliberate console exit from the standalone helper.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        output = StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
            Dumper.dd({"synthetic": 7})
        self.assertEqual(stopped.exception.code, 1)
        self.assertIn("synthetic", output.getvalue())
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_debug.py --no-panel --verbosity 1
```
