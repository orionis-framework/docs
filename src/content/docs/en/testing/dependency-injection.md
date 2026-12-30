---
title: "Dependency injection and isolation"
description: "Receive services in test methods, resolve them in fixtures and control scopes and external resources."
editUrl: true
lastUpdated: false
---

Start at the root of your **existing Orionis application**, using its normal environment and bootstrap. These examples add a service and three test files; they do not create another application or change providers, connections or configuration. Choose different filenames if any of these files already exist.

## Dependency injection

A parameter such as `calculator: PriceCalculator` requests a service from the application's container. Orionis wraps **the selected test method** and runs it through `Application.invoke()`. This works with synchronous and asynchronous methods; injection does not turn an asynchronous operation into a synchronous one.

### Add the service under test

Create `app/services/testing_prices.py` inside the application:

```python title="app/services/testing_prices.py"
"""Calculate example prices with an injectable tax policy."""

from decimal import Decimal


class TaxPolicy:
    """Provide the example application's standard tax rate."""

    def rate(self) -> Decimal:
        """
        Return the standard tax rate.

        Returns
        -------
        Decimal
            Rate applied to the net price.
        """
        return Decimal("0.20")


class PriceCalculator:
    """Calculate final prices using the supplied tax policy."""

    def __init__(self, policy: TaxPolicy) -> None:
        """
        Store the tax policy used for calculations.

        Parameters
        ----------
        policy : TaxPolicy
            Policy resolved by the application container.

        Returns
        -------
        None
            Keep the policy for later calculations.
        """
        self.policy = policy

    def total(self, net: Decimal) -> Decimal:
        """
        Add tax to a nonnegative net price.

        Parameters
        ----------
        net : Decimal
            Price before tax.

        Returns
        -------
        Decimal
            Final price rounded to two decimal places.

        Raises
        ------
        ValueError
            If the supplied price is negative.
        """
        if net < 0:
            message = "Price cannot be negative."
            raise ValueError(message)
        return (net * (Decimal(1) + self.policy.rate())).quantize(
            Decimal("0.01"),
        )
```

The rule applies an example tax rate of 20%, returns two decimal places and rejects negative prices. `PriceCalculator` receives `TaxPolicy` in its constructor. These are concrete classes the container can construct without additional registration. For an abstract contract, register an implementation in the [appropriate provider](/en/application/container/providers) and retain that registration in the existing bootstrap.

### Receive the service in a test method

Save the following module as `tests/testing_docs/test_dependency_injection.py`:

```python title="tests/testing_docs/test_dependency_injection.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Verify services resolved by the existing application's test runner."""

from decimal import Decimal

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase

from app.services.testing_prices import PriceCalculator


class TestPriceDependencies(TestCase):
    """Exercise constructor and test-method injection."""

    def testConstructorInjection(self, calculator: PriceCalculator) -> None:
        """
        Resolve the calculator and its constructor dependency.

        Parameters
        ----------
        calculator : PriceCalculator
            Calculator constructed by the current application.

        Returns
        -------
        None
            Assert the price produced by the standard policy.
        """
        self.assertEqual(calculator.total(Decimal(10)), Decimal("12.00"))

    async def testApplicationResolution(self, app: IApplication) -> None:
        """
        Resolve a service explicitly inside an asynchronous test.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Assert successful calculation and invalid-input rejection.
        """
        calculator = await app.make(PriceCalculator)
        self.assertEqual(calculator.total(Decimal(10)), Decimal("12.00"))
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            calculator.total(Decimal(-1))
```

Run it from the root of the same application:

```shell
uv run orionis tests --start-dir tests/testing_docs/test_dependency_injection.py --no-panel --verbosity 1
```

This runs **two methods**. In the first, the runner resolves the calculator and recursively resolves its policy. In the second, it injects `IApplication` and the method itself awaits `app.make(...)`. You do not need to create `Application`, start it manually or call `asyncio.run()`.

Keep injectable types imported and available at runtime; do not hide them under `TYPE_CHECKING`. Use a direct class annotation for automatic resolution. Unions and `Annotated` metadata do not select implementations. Pass business data, such as the price, explicitly. For an alias, use `await app.make("registered-alias")` and pass the result to your collaborator.

The application's bootstrap registers the `IApplication` contract; do not assume it also registers `IContainer`. The `app` object already exposes the public container methods. The [invocation rules](/en/application/container/bindings-and-invocation) explain resolution of annotations, explicit arguments and default-valued parameters.

### Resolving scoped services

The runner does not open a new scope for each method. If your service is registered with `app.scoped(...)`, enter `async with app.beginScope()` first and resolve it inside. Do not request it as a parameter of the method that still needs to open its scope: injection happens before entering the body.

You can also replace a collaborator **only within a scope**. The following file uses the concrete classes above without registering or replacing global bindings. Save it as `tests/testing_docs/test_scoped_dependencies.py`:

```python title="tests/testing_docs/test_scoped_dependencies.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Replace a collaborator within an explicitly owned test scope."""

from decimal import Decimal

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase

from app.services.testing_prices import PriceCalculator, TaxPolicy


class NoTaxPolicy(TaxPolicy):
    """Supply a deterministic tax-free policy for this test."""

    def rate(self) -> Decimal:
        """
        Return a zero tax rate.

        Returns
        -------
        Decimal
            Rate used only inside the test scope.
        """
        return Decimal(0)


class TestScopedDependencies(TestCase):
    """Verify scoped replacement without changing global registrations."""

    async def testLocalReplacement(self, app: IApplication) -> None:
        """
        Resolve a temporary collaborator only within its scope.

        Parameters
        ----------
        app : IApplication
            Existing application that owns the service container.

        Returns
        -------
        None
            Assert replacement, scope restoration and original behavior.
        """
        original_scope = app.getCurrentScope()
        standard = await app.make(PriceCalculator)
        self.assertEqual(standard.total(Decimal(10)), Decimal("12.00"))

        async with app.beginScope():
            policy = NoTaxPolicy()
            app.instance(TaxPolicy, policy)
            local = await app.make(PriceCalculator)
            self.assertIs(await app.make(TaxPolicy), policy)
            self.assertIs(local.policy, policy)
            self.assertEqual(local.total(Decimal(10)), Decimal("10.00"))

        self.assertIs(app.getCurrentScope(), original_scope)
        restored = await app.make(PriceCalculator)
        self.assertEqual(restored.total(Decimal(10)), Decimal("12.00"))
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_scoped_dependencies.py --no-panel --verbosity 1
```

This runs **one method**. `app.instance(TaxPolicy, policy)` writes into the active scope; the calculator resolved afterwards receives that instance. Exiting restores the previous scope and resolution returns to the standard policy. `override=True` is unnecessary because this new scope does not yet contain an entry for `TaxPolicy`.

This pattern does not replace dependencies already stored inside a singleton constructed before the block. Resolve the consumer inside the scope and choose a lifetime compatible with its collaborators. `transient(...)`, `singleton(...)` and `scoped(...)` change global registrations even inside a scope; using them with `override=True` is not a local replacement reverted on exit.

Scope exit discards its references but does not automatically close files, connections or clients you store there. Keep cleanup explicit and finish child tasks before closing the scope. See [scopes and concurrency](/en/application/container/scopes-and-concurrency).

Register these distinct concrete classes in the test provider before resolving them.

```python
def register_test_services(app, formatter, catalog, context):
    app.transient(formatter, formatter)
    app.singleton(catalog, catalog)
    app.scoped(context, context)
```

## Resolve dependencies from hooks and helpers

`setUp`, `asyncSetUp`, `tearDown`, `asyncTearDown` and their class variants retain their `unittest` signatures: **they do not receive service parameters**. The loader also constructs the `TestCase` itself; do not add dependencies to its constructor.

In `asyncSetUp`, retrieve the existing application with `await Application.resolve()` and then call `await app.make(...)`. Register cleanup as soon as you acquire a resource. This module resolves the application from a hook, invokes a helper with injection and uses an exclusive temporary directory. Save it as `tests/testing_docs/test_dependency_fixtures.py`:

```python title="tests/testing_docs/test_dependency_fixtures.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Resolve application services from hooks and clean owned files."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.foundation.contracts.application import IApplication
from orionis.support.facades import Application
from orionis.test import TestCase


class TestDependencyFixtures(TestCase):
    """Keep fixture acquisition and cleanup local to each test."""

    async def asyncSetUp(self) -> None:
        """
        Resolve the existing application and allocate a temporary directory.

        Returns
        -------
        None
            Register directory cleanup before preparing further resources.
        """
        self.app: IApplication = await Application.resolve()
        directory = TemporaryDirectory(prefix="orionis-test-di-")
        self.addCleanup(directory.cleanup)
        self.report = Path(directory.name) / "report.txt"

    def _readName(self, app: IApplication) -> str:
        """
        Read the current application's configured display name.

        Parameters
        ----------
        app : IApplication
            Application explicitly supplied or resolved by invocation.

        Returns
        -------
        str
            Display name represented as text.
        """
        return str(app.config("app.name"))

    async def testHelperInvocation(self, app: IApplication) -> None:
        """
        Invoke a helper with automatic application injection.

        Parameters
        ----------
        app : IApplication
            Existing application supplied to the selected test method.

        Returns
        -------
        None
            Assert identical application and helper results.
        """
        self.assertIs(self.app, app)
        name = await self.app.invoke(self._readName)
        self.assertEqual(name, self._readName(self.app))

    def testOwnedFile(self) -> None:
        """
        Write and read a file owned by this fixture.

        Returns
        -------
        None
            Assert file contents before registered cleanup removes them.
        """
        self.report.write_text("ready", encoding="utf-8")
        self.assertEqual(self.report.read_text(encoding="utf-8"), "ready")
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_dependency_fixtures.py --no-panel --verbosity 1
```

This runs **two methods**. Each receives a file path inside its own temporary directory and `addCleanup(directory.cleanup)` removes that directory at the end, including when preparation fails after registration. No files are written to the application's configured disks.

`_readName` is a helper, not a case discovered by the default pattern. `await self.app.invoke(self._readName)` resolves its parameter; `self._readName(self.app)` supplies it explicitly. Calling a helper directly never receives injection merely because it is annotated. If the resource needs asynchronous closing, register its function with `addAsyncCleanup(...)`; see [fixtures and cleanup](/en/testing/cases-and-decorators).

## What the runner isolates

| Element | Actual scope |
| --- | --- |
| `TestCase` instance and event loop | Belong to the selected method. |
| Application, providers, bindings and singletons | May be shared during the suite; they are not reset per case. |
| Container scope | No scope is created per method; open one explicitly for independent state. |
| Databases, files, queues and cache | Retain changes unless your test arranges cleanup. |
| Loop-bound tasks and resources | Must finish and close in the loop using them. |

The engine discovers and imports modules before executing the synchronous suite in a thread through `asyncio.to_thread()`. Execution copies the caller's context; an inherited scope object remains the same object even though the case has its own loop. Do not assume the command's scope is exclusive to the test. The example above remembers and restores the previous scope without depending on it being `None`.

A failure to resolve an argument happens before entering the method body. An import error can prevent discovery itself. Keep network operations, migrations and writes out of module imports; prepare resources in hooks or methods and register their cleanup.

To run the five methods from this guide together:

```shell
uv run orionis tests --start-dir tests/testing_docs --file-pattern "test_*dependenc*.py" --no-panel --verbosity 1
```

The pattern selects this guide's three files and should run five methods. Patterns filter actual file and method names, not labels such as “unit” or “integration”.

## Choose the environment before running

`uv run orionis tests` does not change `APP_ENV`, select another database or automatically load `.env.testing`. Prepare test services before application bootstrap. `APP_ENV=testing` only changes the environment value consumed by configuration; it does not turn production connections, disks or queues into test resources.

This guide does not need changes to your `.env`: its calculations are local and its files live in temporary directories. For real integrations, use explicit test configuration, exclusive data and cleanup the test can guarantee. Inheriting from `TestCase` does not automatically roll back transactions; see [Database and ORM testing](/en/orm/testing).

If you retain compiled bootstrap cache between runs, review its [paths and invalidation](/en/application/paths-and-caching) when configuration changes. Avoid reusing another environment's cache without checking it. For other collaborators, use `unittest.mock` and patch contexts; see [test doubles](/en/testing/cases-and-decorators#test-doubles).

The runner does not create an HTTP request or automatically provide a payload for case parameters. Pass data explicitly when testing rules or schemas. For MCP, use [the test client](/en/mcp/testing), whose requests do have the scope defined by that integration. Resolving an application service can perform real I/O: verify configuration before invoking it.

Continue with [results and configuration](/en/testing/results-and-reference).

Use this from a separate command running in the existing application. Calling it from a test in the selected suite would recursively launch that suite.

```python
from orionis.test.core.engine import TestingEngine


async def run_unit_suite(app):
    engine = TestingEngine(app)
    engine.setStartDir("tests/unit")
    return await engine.run()
```
