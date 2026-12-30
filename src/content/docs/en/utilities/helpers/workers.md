---
title: "Workers"
description: "Estimate a process count from CPU, total memory and a per-worker RAM budget."
editUrl: true
lastUpdated: false
---

Use this helper within the services and handlers of your **existing Orionis application**. Keep the current environment, configuration and runtime. The reference operations below act on values your application already owns; the commands and tests at the end are optional diagnostics.

Use `Workers.calculate()` when an existing capacity-reporting service needs a host estimate, and return the integer through its current administrative interface. Treat it as planning information, not an instruction to restart the application or change the deployed worker count. If a particular import workload needs a different RAM budget, isolate that policy in a `Workers` subclass and set it deliberately in the owning service; the optional diagnostic below demonstrates that isolation without starting workers.

## Import and direct use

Import `Workers` from `orionis.support.system` or its defining module `orionis.support.system.workers`. It estimates a process count; it does not create workers, execute jobs or supervise a server.

## Memory budget

<a id="workers-method-setramperworker"></a>

### `setRamPerWorker`

```text
Workers.setRamPerWorker(ram_per_worker: float) -> None
```

The required budget uses **GiB** (`1024 ** 3` bytes), although implementation documentation calls it GB. Its default is **0.5 GiB**. Conversion uses the value's integer ratio and truncates to whole bytes. The method updates class state for subsequent calculations; creating another instance does not isolate it. A subclass can keep its own budget, as the optional diagnostic demonstrates, while sharing the module's cached hardware values.

Zero, negative, nonfinite and sub-byte budgets raise `ValueError`. Strings are not converted; incompatible inputs can raise `TypeError` or lack the required numeric protocol. This is not the same strict count validation used by `BoundedExecutor`; pass an ordinary finite positive number.

```python
from orionis.support.system import Workers


class ExportWorkers(Workers):
    pass


ExportWorkers.setRamPerWorker(1.5)
print(ExportWorkers.calculate())
```

## Calculation and limits

<a id="workers-method-calculate"></a>

### `calculate`

```text
Workers.calculate() -> int

CPU = os.process_cpu_count() or os.cpu_count() or 1
RAM = psutil.virtual_memory().total  # cached at module import
recommendation = min(CPU, RAM // budget_bytes) or 1
```

CPU and **total**, rather than currently free, RAM are captured when the module loads. Updating the budget does not refresh them. No additional container-memory quota correction is performed. The minimum of one applies even when RAM cannot accommodate one budget: this heuristic is not a guarantee that a workload fits in memory. Measure actual usage and inspect deployment limits.

It does not configure HTTP or queue workers automatically, and it does not admit thread-pool work. See [bounded concurrency](/en/utilities/helpers/concurrency).

```python
from orionis.support.system import Workers

recommended = Workers.calculate()
print(recommended)
```

## Dependency injection

The container can construct the concrete class without arguments. Its methods still use class state; direct class calls are usually enough. `IWorkers` from `orionis.support.system.contracts.workers` is **not automatically bound**. If an application chooses that contract, bind it to `Workers` in its existing provider, with `self.app.transient(IWorkers, Workers)`, and keep the provider registered in the existing bootstrap.

```python
from orionis.support.system import Workers
from orionis.support.system.contracts.workers import IWorkers


def register_workers(app):
    app.transient(IWorkers, Workers)
```

## Optional: inspect a synthetic case with a command

If you want an isolated check, add this complete module only when its path is unused and the application's existing command discovery includes that directory. It uses synthetic data within normal CLI dispatch; installing it is not required to use this helper in a service.

```python title="app/console/commands/utility_workers_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

from orionis.console.base import BaseCommand
from orionis.support.system import Workers


class ImportWorkers(Workers):
    """Keep an independent memory budget for the import workload."""

    __slots__ = ()


class UtilityWorkersCommand(BaseCommand):
    """Inspect process estimates with an isolated class budget."""

    signature: str = "docs:utility-workers"
    description: str = "Inspect a process-capacity estimate without starting workers."
    timestamps: bool = False

    def handle(self) -> int:
        """
        Execute the documented operation in the existing application.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        ImportWorkers.setRamPerWorker(1.0)
        self.writeLine(f"Import estimate: {ImportWorkers.calculate()}")
        self.writeLine(f"General estimate: {Workers.calculate()}")
        return 0
```

```shell
uv run orionis docs:utility-workers
```

The two output integers are at least one; their exact values depend on the host. The subclass owns the example's budget, so changing it leaves the base `Workers` setting unchanged.

## Optional native checks

The following tests are optional regression checks in the current application. They are not part of the helper's runtime setup.

These two native tests check the recommendation and rejected budgets without modifying the base class. They import `ImportWorkers` from the optional demonstration module above; add that fixture only when running these checks.

```python title="tests/utility_runtime_docs/test_workers.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

from orionis.support.system import Workers
from orionis.test import TestCase
from app.console.commands.utility_workers_command import ImportWorkers


class TestUtilityWorkers(TestCase):
    """Verify capacity estimates and invalid worker budgets."""

    def testRecommendation(self) -> None:
        """
        Verify that a custom budget leaves the base helper unchanged.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        original = Workers.calculate()
        ImportWorkers.setRamPerWorker(1.5)
        self.assertGreaterEqual(ImportWorkers.calculate(), 1)
        self.assertEqual(Workers.calculate(), original)

    def testInvalidBudget(self) -> None:
        """
        Reject nonfinite and unusable worker budgets.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        for budget in (0.0, -1.0, float("inf"), float("nan"), 1e-12):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                ImportWorkers.setRamPerWorker(budget)
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_workers.py --no-panel --verbosity 1
```
