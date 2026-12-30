---
title: "TestCase, lifecycle and decorators"
description: "Synchronous and asynchronous tests, fixtures, decorators, assertions and resource cleanup."
editUrl: true
lastUpdated: false
---

<a id="the-base-class-for-every-test"></a>

## Test cases with dependency injection

Work from the root of your **existing Orionis application**, using its installed framework and registered bootstrap. The examples below add files under `tests/testing_docs/`; they do not replace application configuration or start another application. Choose unused filenames if your project already has these files.

Import `TestCase` from `orionis.test`. This complete first module demonstrates both supported method forms:

```python title="tests/testing_docs/test_case_totals.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify synchronous and asynchronous calculations in the application."""

from orionis.test import TestCase


async def calculate_total() -> int:
    """
    Return the total used by the asynchronous example.

    Returns
    -------
    int
        Total of the example values.
    """
    return 2 + 3


class TestTotals(TestCase):
    """Verify totals through the application's test runner."""

    def testAddition(self) -> None:
        """
        Verify a synchronous calculation.

        Returns
        -------
        None
            Assert the calculated total.
        """
        self.assertEqual(2 + 3, 5)

    async def testAsyncCalculation(self) -> None:
        """
        Await a calculation on the case's event loop.

        Returns
        -------
        None
            Assert the awaited total.
        """
        self.assertEqual(await calculate_total(), 5)
```

Execute this file from the same application root:

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_totals.py --no-panel --verbosity 1
```

The expected result is **two passed methods**. The native command starts the application and its providers before running the suite. Running the file directly or adding `unittest.main()` does not provide that startup for Orionis injection. If your application registers its own `tests` command, use `uv run orionis test` with the same options to select the built-in runner explicitly.

`TestCase` extends `unittest.IsolatedAsyncioTestCase`: it accepts `def` and `async def`, retains the inherited assertions and provides an isolated event loop for each executed method. Selected methods run through the application's `Application.invoke`, including synchronous methods. In an async method, await the operation directly. Return `None`; communicate the outcome through assertions or exceptions.

The loader constructs each case with a selected method name. `TestCase(method_name="runTest")` is its constructor signature, not a dependency injection point. Keep the inherited constructor and use lifecycle hooks for preparation. The isolated loop does not create a fresh application, singleton services or database transaction; see [dependency injection and isolation](/en/testing/dependency-injection).

## Lifecycle

When setup and teardown succeed, execution follows this order:

```mermaid
flowchart TD
    A["setUpClass: once per class"] --> B["setUp: before each method"]
    B --> C["asyncSetUp"]
    C --> D["Test through Application.invoke"]
    D --> E["asyncTearDown"]
    E --> F["tearDown"]
    F --> G["Registered cleanups: reverse order"]
    G --> H{More methods?}
    H -->|Yes| B
    H -->|No| I["tearDownClass and class cleanups"]
```

| Hook | Signature to implement | Purpose |
| --- | --- | --- |
| `setUp` | `def setUp(self) -> None` | Prepare synchronous values and resources for one method. |
| `asyncSetUp` | `async def asyncSetUp(self) -> None` | Prepare resources requiring `await`, after `setUp`. |
| `asyncTearDown` | `async def asyncTearDown(self) -> None` | Finalize asynchronous state after the test. |
| `tearDown` | `def tearDown(self) -> None` | Finalize synchronous state after `asyncTearDown`. |
| `setUpClass` | `@classmethod def setUpClass(cls) -> None` | Prepare synchronous state shared by the class. |
| `tearDownClass` | `@classmethod def tearDownClass(cls) -> None` | Finalize that shared state synchronously. |

All six hooks retain their `unittest` signatures and **do not receive automatic injection**. For example, adding `app: IApplication` to `asyncSetUp` is not supported. Resolve a dependency explicitly in a hook as shown in the [isolation guide](/en/testing/dependency-injection).

Failure paths matter when owning resources:

- If `setUp` fails, `asyncSetUp`, the test and its teardown are not run. If `asyncSetUp` fails, the test and its teardown are not run. Registered per-test cleanups are still attempted in both cases.
- After successful setup, an assertion failure or unexpected exception in the test does not prevent teardown from being attempted. If `asyncTearDown` raises, the subsequent `tearDown` call is not reached; registered cleanups are still attempted.
- If `setUpClass` fails, that class's tests and `tearDownClass` are not run, but its registered class cleanups are attempted. A skipped class does not run its class fixtures.
- Cleanups run in reverse registration order. A failing cleanup is reported, and the remaining registered cleanups are still attempted.

The isolated loop closes after the case and cancels pending tasks. Explicitly finish resources and tasks you own while that loop is available; do not rely on final cancellation to confirm a background operation completed. Application singletons holding connections created on a different loop may need a test-owned replacement or a resource created within the test's loop.

```python
from asyncio import Queue
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.test import TestCase


class TestReportQueue(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.root = Path(cls.enterClassContext(TemporaryDirectory()))
        cls.pending = []
        cls.addClassCleanup(cls.pending.clear)

    def setUp(self):
        super().setUp()
        self.output = Path(self.enterContext(TemporaryDirectory(dir=self.root)))

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.queue = Queue()
        await self.queue.put("daily")

    async def test_report(self):
        label = await self.queue.get()
        self.queue.task_done()
        self.assertEqual(label, "daily")
        self.assertTrue(self.output.is_dir())

    async def asyncTearDown(self):
        self.queue.shutdown(immediate=True)
        await super().asyncTearDown()

    def tearDown(self):
        self.assertTrue(self.output.is_dir())
        super().tearDown()

    @classmethod
    def tearDownClass(cls):
        cls.pending.clear()
        super().tearDownClass()
```

### Preparing and cleaning up resources

This complete module uses a local asynchronous test resource and a temporary output directory. It leaves application files and external services untouched:

```python title="tests/testing_docs/test_case_resources.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify resource ownership and cleanup within an application test."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.test import TestCase


class AsyncBuffer:
    """Provide a small asynchronous resource for the test fixture."""

    def __init__(self) -> None:
        """
        Initialize the resource's local state.

        Returns
        -------
        None
            Create an open buffer with no values.
        """
        self.closed = False
        self.values: list[str] = []

    async def write(self, value: str) -> None:
        """
        Append a value while the buffer is open.

        Parameters
        ----------
        value : str
            Value to append.

        Returns
        -------
        None
            Store the supplied value.

        Raises
        ------
        RuntimeError
            If the buffer has already closed.
        """
        if self.closed:
            message = "Buffer is closed"
            raise RuntimeError(message)
        self.values.append(value)

    async def close(self) -> None:
        """
        Close the resource without affecting other tests.

        Returns
        -------
        None
            Mark the buffer closed.
        """
        self.closed = True


class TestExport(TestCase):
    """Verify an export using resources owned by this case."""

    def setUp(self) -> None:
        """
        Create a temporary directory and register its cleanup.

        Returns
        -------
        None
            Store the case's isolated output directory.
        """
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    async def asyncSetUp(self) -> None:
        """
        Create the buffer and register its cleanup checks.

        Returns
        -------
        None
            Schedule closure before checking the buffer's final state.
        """
        self.buffer = AsyncBuffer()
        self.addCleanup(self.checkBufferClosed)
        self.addAsyncCleanup(self.buffer.close)

    def checkBufferClosed(self) -> None:
        """
        Verify cleanup order before removing the output directory.

        Returns
        -------
        None
            Assert closure while the directory still exists.
        """
        self.assertTrue(self.buffer.closed)
        self.assertTrue(self.directory.is_dir())

    async def testExport(self) -> None:
        """
        Write and read an export without touching application files.

        Returns
        -------
        None
            Assert the exported content.
        """
        await self.buffer.write("ready")
        target = self.directory / "export.txt"
        target.write_text(self.buffer.values[0], encoding="utf-8")
        self.assertEqual(target.read_text(encoding="utf-8"), "ready")
```

Run it with:

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_resources.py --no-panel --verbosity 1
```

The expected result is **one passed method**, including its cleanup assertions. Registration does not run a cleanup: call `self.addAsyncCleanup(self.buffer.close)`, without `await` or parentheses on `close`. Cleanups first close the buffer, then `checkBufferClosed` verifies closure while the directory still exists, and finally `directory.cleanup` removes the directory. Register cleanup immediately after acquiring a resource so later setup failures can still release it.

### Resource management methods

The inherited methods below omit `self` and `cls` from their displayed signatures:

| Method | Result and behavior |
| --- | --- |
| `addCleanup(function, /, *args, **kwargs)` | Register a synchronous per-test cleanup; return `None`. |
| `addAsyncCleanup(func, /, *args, **kwargs)` | Register an asynchronous per-test cleanup; return `None`. |
| `enterContext(cm)` | Enter a synchronous context, register its exit and return its `__enter__` result. |
| `await enterAsyncContext(cm)` | Enter an asynchronous context, register its exit and return its `__aenter__` result. |
| `doCleanups()` | Run pending per-test cleanups early and return whether they succeeded. Normally the runner calls it. |
| `addClassCleanup(function, /, *args, **kwargs)` | Register a synchronous class cleanup; return `None`. |
| `enterClassContext(cm)` | Enter a synchronous class context, register its exit and return its `__enter__` result. |
| `doClassCleanups()` | Run pending class cleanups early; normally the suite calls it. |

For a synchronous directory context, `self.directory = Path(self.enterContext(TemporaryDirectory()))` replaces the directory creation and cleanup registration above. For an asynchronous context manager, await `self.enterAsyncContext(...)` inside an async hook or method. There is no asynchronous `setUpClass` hook in this base.

Module fixtures can use synchronous `setUpModule()` and `tearDownModule()` functions without injected parameters. Keep loop-bound resources in per-test async hooks. For shared class or module resources, register the corresponding class or module cleanup as soon as acquisition succeeds; per-test cleanup cannot release something acquired before any case runs.

The runner closes resources in reverse registration order. The separate helper illustrates early cleanup only for a manually owned fixture.

```python
from contextlib import AsyncExitStack
from unittest import TestCase as ManualCase
from orionis.test import TestCase


class TestReportResources(TestCase):
    async def test_cleanup(self):
        stack = await self.enterAsyncContext(AsyncExitStack())
        labels = ["draft"]
        self.addCleanup(labels.clear)
        self.addAsyncCleanup(stack.aclose)
        self.assertEqual(labels, ["draft"])


def release_manual_fixture():
    case = ManualCase()
    entries = ["pending"]
    case.addCleanup(entries.clear)
    completed = case.doCleanups()
    TestReportResources.addClassCleanup(entries.clear)
    TestReportResources.doClassCleanups()
    return completed, entries
```

## Supported decorators

Orionis does not export its own outcome decorators. Import the following from `unittest`; they work with synchronous and asynchronous methods:

| Decorator | Purpose |
| --- | --- |
| `@skip(reason)` | Skip a method or class and state why. |
| `@skipIf(condition, reason)` | Skip when the condition is true. |
| `@skipUnless(condition, reason)` | Run only when the condition is true. |
| `@expectedFailure` | Expect a failure within the marked method. |

This complete demonstration deliberately includes an assertion failure and omissions so you can see their reported outcomes; it is not a suite claiming that all four methods passed:

```python title="tests/testing_docs/test_case_decorators.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Demonstrate deliberate skips and an expected assertion failure."""

import sys
from unittest import expectedFailure, skip, skipIf, skipUnless

from orionis.test import TestCase


class TestCompatibility(TestCase):
    """Demonstrate the outcome decorators inherited from unittest."""

    @skip("Demonstrate an explicit omission")
    def testExplicitSkip(self) -> None:
        """
        Demonstrate a body excluded by its skip marker.

        Returns
        -------
        None
            Leave this body unexecuted.
        """
        self.fail("The skip marker prevents this assertion")

    @skipIf(sys.platform == "win32", "Demonstrate a Unix-only check")
    async def testUnixPlatform(self) -> None:
        """
        Verify the platform when its conditional skip allows execution.

        Returns
        -------
        None
            Assert that the platform is not Windows.
        """
        self.assertNotEqual(sys.platform, "win32")

    @skipUnless(sys.platform == "win32", "Demonstrate a Windows-only check")
    def testWindowsPlatform(self) -> None:
        """
        Verify the platform when its requirement allows execution.

        Returns
        -------
        None
            Assert that the platform is Windows.
        """
        self.assertEqual(sys.platform, "win32")

    @expectedFailure
    async def testExpectedFailure(self) -> None:
        """
        Produce a controlled failure to demonstrate outcome reporting.

        Returns
        -------
        None
            Let unittest classify the intentional assertion failure.
        """
        self.assertEqual("actual", "expected")
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_decorators.py --no-panel --verbosity 1
```

On Windows and Unix alike, expect **one `PASSED` and three `SKIPPED` records**, including the expected failure, and exit code `0`. Do not count skips as successful coverage. The three skip decorators also apply to whole classes. A decorated skipped method does not run its per-test fixtures. `self.skipTest(reason)` can decide during setup or a method; previously registered cleanups still run.

For real tests, use `expectedFailure` only for a tracked defect whose assertion you expect to fail. It does not turn a setup, teardown or cleanup error into an expected failure. Orionis exports expected failures as `SKIPPED`; an **unexpected success** is exported as `FAILED` and makes the command exit with an error. Remove the marker when the defect is fixed. The deliberate failure above demonstrates the classification only.

## Assertions, exceptions and subtests

Use inherited assertions such as `assertEqual`, `assertTrue`, `assertIsNone`, `assertIsInstance`, `assertIn`, `assertCountEqual` and `assertAlmostEqual`. They check values, identity, membership and numerical comparisons without separate assertion imports. `assertRaises` and `assertRaisesRegex` can surround an awaited call. `subTest` labels individual inputs while allowing the remaining inputs to run when fail-fast is disabled:

```python title="tests/testing_docs/test_case_quantities.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Verify awaited parsing with subtests and exception assertions."""

from orionis.test import TestCase


async def parse_quantity(value: str) -> int:
    """
    Parse the integer quantity supplied by the example.

    Parameters
    ----------
    value : str
        Quantity to parse.

    Returns
    -------
    int
        Parsed quantity.

    Raises
    ------
    ValueError
        If the value is not an integer string.
    """
    return int(value)


class TestQuantities(TestCase):
    """Verify valid and invalid quantities independently."""

    async def testValidQuantities(self) -> None:
        """
        Verify several inputs while retaining their subtest identifiers.

        Returns
        -------
        None
            Assert the parsed quantities.
        """
        for text, expected in [("0", 0), ("12", 12)]:
            with self.subTest(text=text):
                self.assertEqual(await parse_quantity(text), expected)

    async def testInvalidQuantity(self) -> None:
        """
        Verify the exception from an invalid awaited parse.

        Returns
        -------
        None
            Assert the exception's type and message.
        """
        with self.assertRaisesRegex(ValueError, "invalid literal") as captured:
            await parse_quantity("invalid")
        self.assertIsInstance(captured.exception, ValueError)
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_quantities.py --no-panel --verbosity 1
```

Expect **two passed methods**. The two successful inputs inside `testValidQuantities` do not produce additional result records. A failed subtest produces its own record with a parameterized identifier; an assertion yields `FAILED` and another unexpected exception yields `ERRORED`. Do not assume the number of exported records always equals the number of methods. `--fail-fast 1` stops after the first failing or errored subtest.

Inherited `assertWarns`, `assertLogs` and `assertNoLogs` can check warnings and records emitted through Python's standard logging system. An application-specific logging handler may have its own transport and filtering, so choose the assertion appropriate to the collaborator under test.

## Test doubles

`unittest.mock` replaces a collaborator without contacting a real transport. This complete module declares a concrete gateway and asks Orionis to inject it. Its constructor needs no arguments, so no provider registration is required for this example. An abstract application contract must instead have its normal binding or an explicit test binding:

```python title="tests/testing_docs/test_case_notifications.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify an injected collaborator with an asynchronous test double."""

from unittest.mock import AsyncMock, patch

from orionis.test import TestCase


class NotificationGateway:
    """Declare the collaborator replaced during this test."""

    async def send(self, recipient: str) -> str:
        """
        Reject a call that lacks the application's real transport.

        Parameters
        ----------
        recipient : str
            Intended notification recipient.

        Returns
        -------
        str
            Delivery reference when a transport is configured.

        Raises
        ------
        RuntimeError
            If this unconfigured demonstration gateway is called directly.
        """
        message = f"Cannot send to {recipient}: configure a real transport first."
        raise RuntimeError(message)


class TestNotifications(TestCase):
    """Verify a notification without contacting a delivery service."""

    async def testSend(self, gateway: NotificationGateway) -> None:
        """
        Replace the injected gateway for the duration of one operation.

        Parameters
        ----------
        gateway : NotificationGateway
            Concrete collaborator resolved by the application container.

        Returns
        -------
        None
            Assert the returned reference and awaited call.
        """
        fake = AsyncMock(return_value="accepted")
        with patch.object(gateway, "send", new=fake):
            result = await gateway.send("user@example.com")

        self.assertEqual(result, "accepted")
        fake.assert_awaited_once_with("user@example.com")
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_notifications.py --no-panel --verbosity 1
```

Expect **one passed method**. `AsyncMock` returns an awaitable delivery result; `assert_awaited_once_with` verifies both awaiting and arguments. The `patch.object` context restores `send` on exit, including when an assertion or operation raises. No real send occurs in this example.

Patch the object used by the code under test. A `patch` decorator may add arguments to the signature Orionis inspects for injection; the context form above avoids that interaction. Keep injected annotations available at runtime rather than importing them only under `TYPE_CHECKING`. Patching a shared singleton affects its other users while the patch is active; use an isolated test dependency when concurrent work can access it.

## TestCase-specific utilities

### `setMethodPattern(pattern: str) -> None`

This class method sets the context-local glob that decides whether a selected method is wrapped with application invocation. The default is `test*`. The engine applies its discovery matcher while constructing the cases and restores the previous context afterwards, including after errors.

Prefer the native command's `--method-pattern "check*"` when selecting a custom prefix: the engine then both discovers and wraps matching methods. Calling `TestCase.setMethodPattern()` alone does not configure an external `unittest.TestLoader`, nor does it rewrap existing case instances. Lifecycle hooks and private methods are never wrapped for injection.

```python
from contextvars import copy_context
from orionis.test import TestCase


def create_selected_case(case_type):
    TestCase.setMethodPattern("check*")
    return case_type("check_report")


def make_case(case_type):
    return copy_context().run(create_selected_case, case_type)
```

### `await mcp(server, config=None, *, app=None) -> McpTestClient`

Create an in-process MCP client for a server class or a compiled server. By default it uses the application booted by the native runner. `config` accepts a `McpConfig`; omission uses the client's defaults. The optional `app=` parameter accepts an explicit container whose lifecycle remains the caller's responsibility. Within this application's tests, normally omit it to reuse the existing application.

Client calls open their own request scopes; that isolation belongs to the MCP client rather than to every `TestCase`. They execute real server dispatch and can trigger application side effects. See the complete [MCP testing guide](/en/mcp/testing) for tool assertions and subscription cleanup.

Continue with [writing and running tests](/en/testing/writing-and-running-tests), [dependency injection and isolation](/en/testing/dependency-injection) and [results and configuration](/en/testing/results-and-reference).

Use the existing Slim MCP example server, or adapt its import and tool to the server in your project.

```python
from app.mcp.servers.example import ExampleServer
from orionis.test import TestCase


class TestEcho(TestCase):
    async def test_echo(self):
        client = await self.mcp(ExampleServer)
        result = await client.tool("echo", {"message": "daily"})
        result.assertOk()
        result.assertTextContains("daily")
```
