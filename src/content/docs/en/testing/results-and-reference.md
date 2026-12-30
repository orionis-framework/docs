---
title: "Results, configuration, and reference"
description: "uv run orionis tests options, discovery, verbosity, configuration, JSON reports, and the testing engine API."
editUrl: true
lastUpdated: false
---

Run tests from your existing application root. For a test that receives services from the container, see [creation and dependency injection](/en/testing/writing-and-running-tests) to prepare the first one.

## Run the suite

Use the environment selected by uv:

```bash
uv run orionis tests
```

If the application registers its own `tests` command, use `uv run orionis test` to select the native runner. The command starts the application and resolves its registered testing engine. Running `python -m unittest` directly skips that startup: `TestCase` methods that delegate to the application require it to be initialized already.

Inspect the options installed in your project:

```bash
uv run orionis tests --help
```

### Execution options

The command has no positional arguments. All these options are optional:

| Option | Value and effect |
| --- | --- |
| `--verbosity N`, `-v N` | Integer `0`, `1`, or `2`. Overrides `testing.verbosity`; configured default: `2`. |
| `--fail-fast N`, `-f N` | Integer: `1` stops at the first failure or error; `0` continues. Overrides `testing.fail_fast`, including with `0`. Configured default: `False`. |
| `--start-dir PATH`, `-s PATH` | Discovery directory or Python file. Configured default: `tests`. |
| `--file-pattern PATTERN` | Filename glob, initially `test_*.py`. |
| `--method-pattern PATTERN` | Glob filtering discovered methods, initially `test*`. |
| `--panel` | Enables the start and summary panels; the CLI default. |
| `--no-panel` | Disables start and summary panels and prevents clearing the console. Does not change per-result verbosity. |
| `--help`, `-h` | Shows help without executing tests. |

`--fail-fast` requires a value: write `--fail-fast 1`, rather than only `--fail-fast`. Although the parser accepts other integers, only `1` enables this CLI option; use `0` or `1`. Verbosity outside `0`, `1`, and `2` raises `ValueError`.

```bash
# Select a directory and a family of cases.
uv run orionis tests --start-dir tests/unit --file-pattern "test_invoice*.py" --method-pattern "testCalculate*"

# Stop at the first failed or errored result.
uv run orionis tests --fail-fast 1 --verbosity 2

# Continue even when general configuration enables fail-fast.
uv run orionis tests --fail-fast 0 --no-panel --verbosity 1
```

### Discovery and filters

The engine walks the starting directory and subdirectories, even without `__init__.py`, in sorted order. An explicit `.py` file selects only that module and bypasses the filename glob. Files must be importable from the discovery root, normally the application root.

Patterns are globs, such as `test_user*.py`, `testCreate*`, or `check*`, rather than regular expressions. The engine's loader uses the method glob directly, so `--method-pattern 'check*'` can select methods with that prefix. Use conventional `test...` names unless a custom prefix is intentional.

A relative `start_dir` resolves from the discovery root, which defaults to `app.basePath`. The resolved path must exist within that root and must be a directory or a Python file. Missing paths and filesystem traversal errors propagate. A module already imported from another root raises `ImportError`; use separate processes for projects with overlapping module names.

Filters matching nothing produce an empty suite. The CLI reports that no tests ran and returns `1`; an empty execution is not a passing validation. Import failures represented by the loader remain errors even when the method filter does not match. Other discovery exceptions propagate and may prevent a per-case report.

## Testing configuration

`config/testing.py` defines `BootstrapTesting(Testing)`, an immutable configuration with keyword-only arguments. Its six properties can be set in that file or through the environment variables it already reads:

| Property | Type and default | Environment variable |
| --- | --- | --- |
| `verbosity` | `int \| VerbosityMode`, `VerbosityMode.DETAILED` → `2` | `TESTING_VERBOSITY` |
| `fail_fast` | `bool`, `False` | `TESTING_FAIL_FAST` |
| `start_dir` | `str`, `"tests"` | `TESTING_START_DIR` |
| `file_pattern` | `str`, `"test_*.py"` | `TESTING_FILE_PATTERN` |
| `method_pattern` | `str`, `"test*"` | `TESTING_METHOD_PATTERN` |
| `cache_results` | `bool`, `False` | `TESTING_CACHE_RESULTS` |

For example, in `.env`:

```dotenv
TESTING_VERBOSITY=int:1
TESTING_FAIL_FAST=bool:false
TESTING_START_DIR=tests
TESTING_FILE_PATTERN=test_*.py
TESTING_METHOD_PATTERN=test*
TESTING_CACHE_RESULTS=bool:true
```

The prefixes produce actual types when configuration is constructed. The template reads `Env` while constructing configuration; at runtime use `IApplication.config()` to share the application's configured state. See [Environment](/en/environment) to configure loading and persistence.

To change defaults in `config/testing.py`, retain the class and all six environment lookups. This example proposes compact output, fail-fast and JSON reports; integrate the fields you need without discarding your customizations:

```python title="config/testing.py"
"""Configure native testing defaults while preserving environment overrides."""

from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.testing import Testing, VerbosityMode


@dataclass(frozen=True, kw_only=True)
class BootstrapTesting(Testing):
    """Configure the existing application's test runner."""

    verbosity: int | VerbosityMode = field(
        default_factory=lambda: Env.get("TESTING_VERBOSITY", VerbosityMode.MINIMAL),
    )
    fail_fast: bool = field(
        default_factory=lambda: Env.get("TESTING_FAIL_FAST", True),
    )
    start_dir: str = field(
        default_factory=lambda: Env.get("TESTING_START_DIR", "tests/unit"),
    )
    file_pattern: str = field(
        default_factory=lambda: Env.get("TESTING_FILE_PATTERN", "test_*.py"),
    )
    method_pattern: str = field(
        default_factory=lambda: Env.get("TESTING_METHOD_PATTERN", "test*"),
    )
    cache_results: bool = field(
        default_factory=lambda: Env.get("TESTING_CACHE_RESULTS", True),
    )
```

Environment values retain priority over these defaults. If the application uses compiled configuration, refresh its snapshot as described in [application caching](/en/application/paths-and-caching) before expecting runtime changes.

```python
def describe_test_settings(app):
    return app.config("testing")
```

### Validation and precedence

`Testing` normalizes `VerbosityMode` to its integer. Only `0`, `1`, and `2` are allowed; a boolean is not valid verbosity. `fail_fast` and `cache_results` must be actual booleans, rather than `1` or strings. The other three fields must be nonempty strings containing more than whitespace. Invalid types raise `TypeError`; out-of-range verbosity or blank strings raise `ValueError`. This validation does not check that the directory exists.

Normal precedence is **CLI option → application configuration → engine default**. Omitting an option retains configuration; explicit `--verbosity 0` and `--fail-fast 0` win. An empty CLI string for a directory or pattern falls back to configuration.

The engine supports applications missing individual keys: its fallbacks are `2`, `False`, `tests`, `test_*.py`, `test*`, and `False`, respectively. Panels are controlled by the CLI or `withoutPanel()`; `Testing` has no `with_panel` field.

## Verbosity and panels

| Value | Enum | Per-result output |
| --- | --- | --- |
| `0` | `VerbosityMode.SILENT` | Does not print each result. |
| `1` | `VerbosityMode.MINIMAL` | Compact line with status, identifier, and duration. Long names may be visually truncated. |
| `2` | `VerbosityMode.DETAILED` | Panel with name, class, method, module, and file. Failures and errors add the exception, message, and available source context. |

Outer panels are independent: startup shows the date, PID and the active event loop class under `Reactor Event Loop` (or `No running loop`); the summary shows totals by status and duration. `--verbosity 0` retains both unless you also supply `--no-panel`.

```bash
# No runner presentation; tests can still print their own output.
uv run orionis tests --verbosity 0 --no-panel

# One line per result, without clearing the terminal or showing outer panels.
uv run orionis tests --verbosity 1 --no-panel
```

`--no-panel` does not disable individual verbosity-`2` panels. The command does not expose flags for stdout capture, parallel execution, coverage, or JSON on standard output.

## Statuses and exit code

`TestStatus` is a string enum:

| Status | Meaning |
| --- | --- |
| `PASSED` | The case completed without a failure or error. |
| `FAILED` | An assertion failed. Includes an unexpected success marked with `expectedFailure`. |
| `ERRORED` | An exception other than an assertion failure occurred. |
| `SKIPPED` | Skipped case or expected failure. |

The CLI returns **`1` for an empty result list or any `FAILED` or `ERRORED` result**, and `0` for nonempty results without failures or errors. Skips remain `SKIPPED`, not passes. A nonempty all-`SKIPPED` suite also returns `0`: check counts when CI requires passing cases. Preserve the code in continuous integration. Fail-fast stops subsequent cases after a failure, error, or unexpected success, including failing subtests; it does not skip case cleanup.

A failing subtest exports its identity with `subTest()` parameters. Successful subtests do not generate separate entries. Totals count recorded outcomes and can differ from the method count when several subtests fail or additional lifecycle errors occur.

## JSON results

Enable `cache_results=True` in configuration or `TESTING_CACHE_RESULTS=bool:true` in `.env`, then run normally:

```bash
uv run orionis tests --verbosity 1 --no-panel
```

The engine creates the directory and writes a JSON list at:

```text
storage/framework/cache/testing/<timestamp-in-seconds>-<uuid>.json
```

Its actual base is `app.path("storage_framework")`; customizing that path changes the destination. **There is no `--json` option**: JSON is a file independent of console presentation. It is saved after the runner, including failed results or an empty list. An exception preventing discovery or the runner from completing can prevent that write; file-writing errors propagate.

Example structure for a successful result; identifiers, paths, and durations vary by run:

```json
[
  {
    "id": 123456,
    "name": "tests.unit.test_totals.TotalTest.testTotal",
    "status": "PASSED",
    "execution_time": 0.002,
    "error_message": null,
    "traceback": null,
    "class_name": "TotalTest",
    "method": "testTotal",
    "module": "tests.unit.test_totals",
    "file_path": "/srv/project/tests/unit/test_totals.py",
    "doc_string": null,
    "exception": null,
    "line_no": null,
    "source_code": []
  }
]
```

Each entry corresponds to a frozen, keyword-only `TestResult` dataclass; nested diagnostic lists remain mutable:

| Field | Content |
| --- | --- |
| `id` | Python identity of the case or subtest object during that run; not persistent. |
| `name` | Full `test.id()` or subtest name; useful for comparing reports. |
| `status` | One of the four `TestStatus` strings. |
| `execution_time` | Seconds from case startup until recording the outcome. |
| `error_message` | Exception text, or `None`. |
| `traceback` | List of formatted traceback fragments, or `None`. |
| `class_name`, `method`, `module` | Case metadata. |
| `file_path` | Class source file when inspectable, or `None`. |
| `doc_string` | Method docstring, or `None`. |
| `exception` | Exception class name, or `None`. |
| `line_no` | Line associated with detected error context, or `None`. |
| `source_code` | `(line_number, code)` pairs; two-element lists in JSON. May be empty. |

The first four fields are required when constructing `TestResult`; the others accept `None`. The processor uses `[]` when it extracts no code. `toDict()` returns the representation used by the engine. An ordinary skip does not retain its reason in a separate field; an expected failure preserves diagnostics despite exporting `SKIPPED`.

Reports can include local paths, messages, tracebacks and source excerpts: manage access and retention according to your application's policies.

Filenames combine the timestamp with a unique identifier, so runs in the same second retain separate reports. There is no automatic retention or filename selector. These files do not prevent tests from running again. With compiled configuration, follow [application caching](/en/application/paths-and-caching) to update it.

## Engine and Test facade

The deferred provider registers `ITestingEngine → TestingEngine` as a singleton and pins the `Test` facade when booted. Import the contract from `orionis.test.contracts.engine`, the implementation from `orionis.test.core.engine` and the facade from `orionis.support.facades`. `orionis.test` exports `TestCase`, `McpTestClient` and `McpTestResponse`, not the engine.

Setters are synchronous and mutate their instance. Do not reconfigure the singleton while another component is using it. For independent filters, construct `TestingEngine(app)` with the **current application**. This complete command uses that instance and also checks that the contract and facade resolve the same singleton:

```python title="app/console/commands/testing_report_command.py"
"""Run selected application tests with independently configured filters."""

import json
from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.support.facades import Test
from orionis.test.contracts.engine import ITestingEngine
from orionis.test.core.engine import TestingEngine
from orionis.test.enums.status import TestStatus


class TestingReportCommand(BaseCommand):
    """Report outcomes for the documented price tests."""

    signature: str = "docs:test-report"
    description: str = "Run the documented price tests and summarize outcomes."
    timestamps: bool = False

    async def handle(self, app: IApplication, shared: ITestingEngine) -> int:
        """
        Run the selected suite without changing the shared engine filters.

        Parameters
        ----------
        app : IApplication
            Existing application containing the selected test module.
        shared : ITestingEngine
            Deferred singleton supplied by the application container.

        Returns
        -------
        int
            Return one for empty results, failures or errors; otherwise zero.
        """
        facade_engine = await Test.resolve()
        engine = TestingEngine(app)
        engine.setStartDir("tests/unit/test_price.py")
        engine.setMethodPattern("test*")
        engine.setFailFast(fail_fast=False)
        engine.setVerbosity(0).withoutPanel()
        results = await engine.run()
        counts = {
            status.value: sum(record.status == status for record in results)
            for status in TestStatus
        }
        self.writeLine(json.dumps({
            "results": len(results),
            "statuses": counts,
            "shared_engine": facade_engine is shared,
        }))
        return int(not results or any(
            record.status in {TestStatus.FAILED, TestStatus.ERRORED}
            for record in results
        ))
```

Save it in the commands directory already discovered by your application, normally `app/console/commands`, without replacing an existing file. After adding the service and three cases from [Writing and running tests](/en/testing/writing-and-running-tests):

```shell
uv run orionis docs:test-report
```

It should report `results: 3`, `PASSED: 3`, other statuses at `0` and `shared_engine: true`, with exit code `0`. It does not recursively run the suite from a case included in that suite. It uses CLI bootstrap and shutdown without creating another application. If you customized command location or registration, preserve those settings and follow [Commands](/en/console/creating-commands).

`await Test.resolve()` returns the shared engine. Resolving it explicitly lets you call synchronous setters independently of the facade's prior state. The example preserves its filters. Execution can still share singletons and external resources with the application: a separate engine does not isolate those services.

| Actual signature | Operation |
| --- | --- |
| `setDiscoveryRoot(root: Path, *, exclude_dirs: tuple[Path, ...] = ()) -> Self` | Change the import and selection root without changing application storage paths. |
| `setVerbosity(verbosity: int) -> Self` | Presentation level. Use `0`, `1`, or `2`; the setter does not validate the range like the CLI does. |
| `setFailFast(*, fail_fast: bool) -> Self` | First-failure stopping; keyword-only argument. |
| `setStartDir(start_dir: str) -> Self` | Discovery directory or Python file. |
| `setFilePattern(file_pattern: str) -> Self` | Filename glob. |
| `setMethodPattern(method_pattern: str) -> Self` | Short-name glob; the contextual matcher is installed and restored during `discover()`. |
| `withoutPanel() -> Self` | Disables startup and summary. The contract has no inverse setter. |
| `discover() -> unittest.TestSuite` | New suite, without execution or JSON. |
| `async run() -> list[TestResult]` | Discovers, executes, saves JSON when enabled, and returns outcomes. |

`TestingEngine(app: IApplication)` reads configuration and paths at construction. Setters return the same instance and retain changes: subsequent in-process runs inherit them. `discover()` imports modules synchronously on the calling thread. `run()` rediscovers and moves only the runner to a thread with a copy of the caller's context; it does not execute cases in parallel. Each `orionis.test.TestCase` has an isolated loop; databases and services need their own isolation strategy.


`setDiscoveryRoot()` accepts a `Path` and directory exclusions relative to that root or absolute. Exclusions prune subtrees during a broader walk; selecting an excluded directory directly still permits running it. This is neither a sandbox nor a new application. Keep the default root for ordinary use. Python's import cache is process-wide: use separate processes for projects with overlapping module names. `TestCase.setMethodPattern()` changes the current context's matcher, not engine file filtering; prefer the CLI or `engine.setMethodPattern()`.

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

## Runner and result processing

Normally use the CLI or `ITestingEngine`. For an integration with an already initialized application, the runner exposes:

```text
TestRunner(
    verbosity: int = 0,
    failfast: bool = False,
    buffer: bool = False,
    warnings: str | None = None,
    with_panel: bool = True,
    **kwargs: dict,
)
```

`run(test: unittest.suite.TestSuite) -> unittest.result.TestResult` executes a prepared suite and returns `TestResultProcessor` by default. It does not discover tests or write JSON. `buffer` controls standard capture during cases; `warnings` controls the warning filter. Additional arguments pass through to `unittest.TextTestRunner`, including `stream`, `descriptions`, `tb_locals`, and `durations`. Rich uses its own console: `stream` alone does not redirect its panels. Orionis summaries do not add a duration ranking.

`TestResultProcessor(stream=None, descriptions=None, verbosity=None, **kwargs)` retains outcomes and exposes `getTestResults() -> list[TestResult]`. It integrates with `unittest` callbacks:

| Callback | Orionis behavior |
| --- | --- |
| `startTest(test)` | Starts case timing. |
| `stopTest(test)` | Clears active case timing. |
| `addSuccess(test)` | Records and prints `PASSED`. |
| `addFailure(test, err)` | Records `FAILED` with diagnostics. |
| `addError(test, err)` | Records `ERRORED` with diagnostics. |
| `addSkip(test, reason)` | Records `SKIPPED`. |
| `addSubTest(test, subtest, err)` | Adds a result on failure; retains parameterized identity. |
| `addExpectedFailure(test, err)` | Exports `SKIPPED` with the expected exception. |
| `addUnexpectedSuccess(test)` | Exports `FAILED` with an explanatory `AssertionError`. |

The runner calls `startTestRun()` and guarantees `stopTestRun()` through `finally` when that protocol is available. Ordinary case exceptions become results; an exception from the suite object itself can propagate. Processor storage is per-instance, and `getTestResults()` returns its list rather than a copy.

Class fixture errors and skips are recorded even before the first case starts. An outcome outside an active test has `execution_time=0`; it retains available exception diagnostics. Source locations come from the supplied traceback, including when recording happens after the exception handler has finished.

Continue with [cases and decorators](/en/testing/cases-and-decorators), or return to [Tests](/en/testing).

For a synchronous runner integration, forward each original event once. In this example the suite supplies the test instances, subtests and exception tuples.

```python
from orionis.test.executors.results import TestResultProcessor


class CountingResults(TestResultProcessor):
    def startTest(self, test):
        super().startTest(test)
        print(test.id())

    def stopTest(self, test):
        super().stopTest(test)
        print(len(self.getTestResults()))

    def addSuccess(self, test):
        super().addSuccess(test)

    def addFailure(self, test, err):
        super().addFailure(test, err)

    def addError(self, test, err):
        super().addError(test, err)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)


def run_discovered_suite(suite):
    processor = CountingResults()
    processor.startTestRun()
    try:
        suite.run(processor)
    finally:
        processor.stopTestRun()
    return [record.toDict() for record in processor.getTestResults()]
```

In a synchronous host, pass a previously discovered suite.

```python
from orionis.test.executors.runner import TestRunner


def run_selected(suite):
    runner = TestRunner(verbosity=1, with_panel=False)
    result = runner.run(suite)
    return result.wasSuccessful()
```
