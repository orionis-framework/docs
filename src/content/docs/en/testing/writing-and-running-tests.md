---
title: "Writing and running tests"
description: "Generate a TestCase with make:test, replace the skipped placeholder with assertions and run sync or async cases through uv run orionis tests."
editUrl: true
lastUpdated: false
---

## Create a case with `make:test`

Work from the root of your **existing application**, using its current environment, configuration and bootstrap. These examples do not require another application or a running HTTP server.

```shell
uv run orionis make:test unit/price
```

The generator takes **one required `name` argument** and supports `-h`/`--help`. It has no flags for choosing another base class or overwriting files. The destination comes from `app.path("tests")`, normally `tests/`:

| Supplied name | Default file | Generated class |
| --- | --- | --- |
| `price` | `tests/test_price.py` | `TestPrice` |
| `unit/price` | `tests/unit/test_price.py` | `TestPrice` |
| `feature/test_order` | `tests/feature/test_order.py` | `TestOrder` |

It adds `test_` when missing, lowercases filenames and directories, and builds the class name from `_`-separated segments. It does not convert CamelCase automatically: prefer `order_total`. It creates required directories and rejects absolute paths, empty components, `.`/`..` and invalid module names. If the file exists, it preserves it and reports the error: choose another name or deliberately edit your existing test.

## Understand the generated template

For `unit/price`, the template generates exactly this class:

```python
from orionis.test import TestCase

class TestPrice(TestCase):
    """Describe the application behavior covered by this test case."""

    async def testExample(self) -> None:
        """
        Describe one expected behavior and add its assertions.

        Returns
        -------
        None
            The test completes after its assertions pass.
        """
        self.skipTest("Replace this placeholder with assertions.")
```

The initial skip does not check any behavior yet. Replace `skipTest(...)` before treating the feature as covered. Skips are exported as `SKIPPED`; a nonempty suite consisting entirely of skips can return exit code `0` without a passing case.

Default discovery selects `test_*.py` files and `test*` methods. Class names need no prefix, although the generator uses one. The engine also accepts `unittest.TestCase`, which retains its standard lifecycle without method injection. Orionis cases extend `orionis.test.TestCase`.

## Write a complete first test

Add this demonstration service to your application. Integer cents keep the rule independent of floating-point rounding. If you already have an equivalent rule, import that implementation instead of duplicating it.

```python title="app/services/testing_totals.py"
"""Calculate demonstration order totals without external resources."""


class PriceCalculator:
    """Calculate totals using integer cents and a twenty percent surcharge."""

    def total(self, cents: int, quantity: int = 1) -> int:
        """
        Calculate the total for a positive quantity.

        Parameters
        ----------
        cents : int
            Nonnegative unit price in cents.
        quantity : int, optional
            Number of units, defaulting to one.

        Returns
        -------
        int
            Total cents including the surcharge on each unit.

        Raises
        ------
        ValueError
            If the price is negative or the quantity is not positive.
        """
        if cents < 0:
            message = "Price must be nonnegative"
            raise ValueError(message)
        if quantity < 1:
            message = "Quantity must be positive"
            raise ValueError(message)
        return (cents + cents // 5) * quantity
```

Replace only the template you just generated, `tests/unit/test_price.py`, with this module:

```python title="tests/unit/test_price.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Check order totals through the existing application test runner."""

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase
from app.services.testing_totals import PriceCalculator


class TestPrice(TestCase):
    """Check a synchronous rule and asynchronous container resolution."""

    def testTotal(self) -> None:
        """
        Check the total for one unit.

        Returns
        -------
        None
            Complete the price assertion.
        """
        self.assertEqual(PriceCalculator().total(1000), 1200)

    def testRejectsNegative(self) -> None:
        """
        Reject a negative unit price.

        Returns
        -------
        None
            Complete the exception assertion.
        """
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            PriceCalculator().total(-1)

    async def testQuantity(self, app: IApplication) -> None:
        """
        Resolve the calculator and check multiple units.

        Parameters
        ----------
        app : IApplication
            Application supplied by the native runner.

        Returns
        -------
        None
            Complete the resolved service assertion.
        """
        calculator = await app.make(PriceCalculator)
        self.assertEqual(calculator.total(500, quantity=3), 1800)
```

`testTotal` and `testRejectsNegative` are synchronous; `testQuantity` is asynchronous and awaits service resolution. Each case uses an isolated loop. Do not call `asyncio.run()` or start or close the application manually. The method receives `app` through its `IApplication` annotation; setup and cleanup hooks receive no automatic injection.

The container can construct the concrete `PriceCalculator` without a provider because it needs no abstract dependencies. Custom contracts or aliases do require a binding. Keep imports used by injectable annotations available at runtime; see [Dependencies and isolation](/en/testing/dependency-injection).

## Run and select cases

First run the preceding module. It should produce **three `PASSED` results**:

```shell
uv run orionis tests --start-dir tests/unit/test_price.py --verbosity 1 --no-panel
```

Select one method or combine a directory and filename glob:

```shell
uv run orionis tests --start-dir tests/unit --file-pattern "test_price.py" --method-pattern "testRejects*" --fail-fast 1 --verbosity 1 --no-panel
```

It should run only `testRejectsNegative`. `--method-pattern` matches short method names: it does not take dotted identifiers or regular expressions. A `check*` glob can select methods such as `checkSomething`. `--fail-fast` takes an integer (`1` or `0`); an explicit `0` overrides enabled configuration.

An explicit `.py` path bypasses the filename glob and retains the method filter. To run your application's suite after reviewing its resources and fixtures:

```shell
uv run orionis tests
```

`tests` aliases `test` when the application has no command of its own named `tests`; if one exists, use `uv run orionis test`. The command returns `1` for no results, an assertion failure or an error. Filters matching nothing are not a successful validation. See [Results and configuration](/en/testing/results-and-reference).

```python
from orionis.test.core.engine import TestingEngine


def inspect_suite(app):
    engine = TestingEngine(app)
    engine.setDiscoveryRoot(app.basePath)
    engine.setStartDir("tests")
    engine.setFilePattern("test_*.py")
    suite = engine.discover()
    print(app.path("tests"), suite.countTestCases())
    return suite
```

## Organize tests

`tests/unit`, `tests/integration` and `tests/feature` are project conventions. The engine traverses subdirectories, including those without `__init__.py`, but modules must be importable from the discovery root, normally the application root. Avoid module or package names colliding with existing imports. Traversal and filenames are sorted; do not make cases depend on that order.

Discovery **imports** modules before executing cases: global code can have side effects. Keep resource operations in fixtures or methods, with explicit cleanup. `discover()` is not an operation with no side effects.

The command uses the current providers and configuration: it does not automatically change `APP_ENV`, connections or drivers, create a method scope or activate rollback. Configure test resources before bootstrap and preserve application data. Use temporary resources or data whose lifecycle each test owns.

Continue with [lifecycle and decorators](/en/testing/cases-and-decorators). [Database and ORM](/en/orm/testing) and [MCP](/en/mcp/testing) tests have dedicated guides.

Use this from a separate command running in the existing application. Calling it from a test in the selected suite would recursively launch that suite.

```python
from orionis.test.core.engine import TestingEngine


async def run_unit_suite(app):
    engine = TestingEngine(app)
    engine.setStartDir("tests/unit")
    return await engine.run()
```
