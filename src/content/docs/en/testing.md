---
title: "Testing"
description: "Create sync and async TestCase tests with dependencies, fixtures, decorators and configurable results through uv run orionis tests."
editUrl: true
lastUpdated: false
---

Orionis testing integrates case discovery, the application container and asynchronous execution with `unittest` assertions. It checks rules, services and integrations using the same application that registers providers and configuration.

Extend `orionis.test.TestCase` when a test method needs a service from the application container. It supports synchronous and asynchronous methods and provides an isolated event loop for each case. The runner also discovers standard `unittest.TestCase` subclasses. Those use their own unittest lifecycle, without Orionis method injection.

## Recommended path

| Guide | What you will learn |
| --- | --- |
| [Writing and running tests](/en/testing/writing-and-running-tests) | Generate a case with `make:test`, replace the initial skip with assertions and run files or methods. |
| [TestCase and decorators](/en/testing/cases-and-decorators) | Use hooks, cleanups, contexts, skips, expected failures, subtests and mocks. |
| [Dependencies and isolation](/en/testing/dependency-injection) | Inject services, resolve them in fixtures and control scopes and persistent resources. |
| [Results and configuration](/en/testing/results-and-reference) | Configure `config/testing.py`, choose verbosity, filter the suite and save JSON results. |

## Choose an integration test

| What you want to verify | Guide |
| --- | --- |
| Queries, persistence and isolation of database changes | [Database and ORM](/en/orm/testing) |
| Tool inputs, resources, prompts and protocol responses | [MCP](/en/mcp/testing) |
| An outgoing request, response or transport failure without network traffic | [HTTP client and fakes](/en/http-client/testing) |
| Operations and schemas in the generated API contract | [OpenAPI](/en/openapi/testing) |
| The HTML and JSON representations of a page, its component and props | [Inertia server tests](/en/inertia/testing) |
| Navigation, forms and state after the frontend initializes | [Inertia browser checks](/en/inertia/testing) |

## Execution flow

```mermaid
flowchart TD
    C["uv run orionis tests"] --> A["Application bootstrap and providers"]
    A --> O["CLI options override config/testing.py"]
    O --> D["Discover files and filter test methods"]
    D --> R["Runner in executor"]
    R --> T["Unittest hooks; method through Application.invoke"]
    T --> X["Assertions, cleanup and loop shutdown"]
    X --> E["TestResult and console output"]
    E --> J["JSON file when cache_results is enabled"]
    E --> S["Command exit status"]
```

The runner uses one loop per case to execute and clean up asynchronous operations; methods do not need `asyncio.run()`. Skip and expected-failure decorators come from `unittest`: Orionis exports no testing decorators of its own.

Normal execution starts from the project root:

```shell
uv run orionis tests
```

`tests` aliases the native `test` command unless the application has registered its own `tests` command. In that situation use `uv run orionis test` to select the framework runner. No additional runner is required. `unittest.main()` does not bootstrap the Orionis application for injection.

Use this from a separate command running in the existing application. Calling it from a test in the selected suite would recursively launch that suite.

```python
from orionis.test.core.engine import TestingEngine


async def run_unit_suite(app):
    engine = TestingEngine(app)
    engine.setStartDir("tests/unit")
    return await engine.run()
```

## Work inside your application

These guides assume an existing Orionis application with its environment and bootstrap configured. Run commands from its root. Preserve its providers, environment values and dependencies; add only the services and cases you need. The CLI starts and closes the application for you.

To check the integration, save this module without replacing existing tests:

```python title="tests/testing_docs/test_application_ready.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Check the application supplied by the native test runner."""

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestApplicationReady(TestCase):
    """Check the existing application root and creation state."""

    def testApplicationRoot(self, app: IApplication) -> None:
        """
        Check the root resolved by the running application.

        Parameters
        ----------
        app : IApplication
            Application supplied by the native runner.

        Returns
        -------
        None
            Complete the application assertions.
        """
        self.assertEqual(app.path("root"), app.basePath)
        self.assertTrue(app.isBooted)
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_application_ready.py --verbosity 1 --no-panel
```

It should register one `PASSED` result. The method receives the application started by the CLI. The `app.isBooted` property confirms creation; it does not check an HTTP server or its external dependencies. Do not add injectable parameters to `setUp`, `asyncSetUp`, `tearDown` or class variants: these hooks retain their `unittest` signatures.

## Configure the suite environment

`config/testing.py` defines six options: verbosity, fail-fast, starting directory, filename pattern, method pattern and result persistence. The command can override the corresponding execution settings. JSON is saved to disk; there is no `--json` flag that turns stdout into a JSON report.

The command does not automatically choose another database or change `APP_ENV` to `testing`. Prepare configuration and test resources before bootstrap. Inheriting from `TestCase` does not enable rollback, file cleanup or an independent container scope per case; arrange cleanup with the documented mechanisms.

Start by [creating your first test](/en/testing/writing-and-running-tests).
