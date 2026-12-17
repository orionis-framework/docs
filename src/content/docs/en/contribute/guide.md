---
title: Contribution Guide
tableOfContents: true
editUrl: true
lastUpdated: true
template: doc
---

Welcome to the official guide for contributing to **Orionis Framework**. Here you will find best practices, requirements, and workflows to collaborate effectively, ensuring quality, security, and consistency in every contribution.

---

## Official Repositories

The Orionis Framework source code is managed on GitHub. Each component of the ecosystem has its own repository:

| Repository | Description |
|---|---|
| [Orionis Framework](https://github.com/orionis-framework/framework) | Framework core |
| [Orionis Skeleton](https://github.com/orionis-framework/skeleton) | Base template for new projects |

---

## Contribution Workflow

The following outlines the general process for contributing to the project:

1. **Fork** the repository you want to contribute to.
2. **Create a branch** from the appropriate base branch (see the [Branch Strategy](#branch-strategy) section).
3. **Implement your changes** following the project's style and quality conventions.
4. **Include tests** that validate the new or modified behavior.
5. **Run static analysis** with Ruff and SonarQube before opening your PR.
6. **Open a Pull Request** and mark it as *Ready for review* when it is complete.
7. **Respond to feedback** from reviewers and make the necessary adjustments.

:::tip[Tip]
PRs will only be reviewed when marked as **"Ready for review"** and all associated tests are passing. Inactive PRs in "draft" status may be closed after a few days, at the maintainers' discretion.
:::

---

## Bug Reports

For efficient collaboration, **always submit your fixes via Pull Requests** rather than reporting bugs through email or forums. Every fix must include tests that validate its behavior.

When reporting a bug, include:

- A **clear and concise title** describing the problem.
- A **detailed description** with expected vs. actual behavior.
- **Steps to reproduce** the bug consistently.
- **Environment information**: Python version, operating system, and Orionis version.
- A minimal **reproducible code example**.

:::caution[Incorrect tool warnings]
If you encounter incorrect warnings in your IDE, SonarQube, Ruff, or other tools when using Orionis Framework, **do not create a GitHub issue**. Instead, submit a PR to fix the problem directly.
:::

---

## Development Discussion

Have ideas for new features or improvements? Share them on the [GitHub Discussions board](https://github.com/orgs/orionis-framework/discussions). Contributors are encouraged to be willing to participate in the implementation, whether by contributing code or helping with development.

Not all proposals will be accepted; maintainers will evaluate each suggestion considering the project's vision, goals, and roadmap. Proposals should provide real value and prioritize solutions that benefit the community.

---

## Branch Strategy

Choose the target branch for your PR based on the type of change:

| Type of Change | Target Branch | Example |
|---|---|---|
| Bug fixes | Latest stable version | `1.x` |
| Minor backward-compatible improvements | Latest stable version | `1.x` |
| New features or breaking changes | `master` | — |

:::note[Note]
Do not submit fixes to `master` unless the bug exclusively affects features in the next major version.
:::

---

## Tests

Every contribution **must include tests** that validate the changes made. It is expected that:

- **Bug fixes** include at least one test that reproduces the corrected bug.
- **New features** include unit tests and, when applicable, integration tests.
- Tests follow the project's existing conventions regarding structure and naming.

From the framework checkout, run the public suite with the installed environment, without relying on application directories:

```shell
uv run --no-sync python -B .github/scripts/run_tests.py --continue-on-error --windows-temp
uv run --no-sync ruff check ./orionis/ --statistics
uv run --no-sync ruff check tests --select D --ignore-noqa --statistics
```

CI prepares that environment with `uv sync --locked --extra jwt`; this includes the optional JWT tests. For a focused check use `uv run --no-sync orionis tests --start-dir tests/<component> --no-panel`. A skipped test is not a passed test. Run application examples from their existing application root.

---

## Compiled Files

:::danger[Important]
Do not include local caches, installed dependencies or application data in a PR. The generated API site under the framework's `docs/` directory follows its own publication workflow: regenerate it from `orionis/` with `uv run --no-sync python -m tools.pydoctor.build` and validate it with `uv run --no-sync python -m tools.pydoctor.validate --published docs`. Follow the core guide and prepare the docs dependency group before building. Never patch its generated HTML by hand.
:::

---

## Security Vulnerabilities

If you discover a security vulnerability, **do not publish it as a public issue**. Instead, send an email to **Raul M. Uñate** at <a href="mailto:raulmauriciounate@gmail.com">raulmauriciounate@gmail.com</a>. All vulnerabilities will be addressed with priority and handled confidentially.

---

## Code Style

Orionis follows its own style conventions, aligned with modern web frameworks. The following requirements are mandatory for all code:

Save each complete module at the indicated path inside your existing application. The formatter produces text; it does not send email. The JSON reader is an ordinary helper, not a replacement for Orionis configuration discovery. The constructor stores a name without opening a database connection.

- **Documentation**: Every function, class, or method must include docstrings in **NumPyDoc** format.
- **Type annotations**: All parameters and return values must be typed with *type hints*.
- **Readability**: Code must be clear, consistent, and follow the project's conventions.

<a id="naming-conventions"></a>

### Naming Convention

Apply the following convention throughout the framework's `orionis/` and `tests/` directories, including asynchronous methods, static methods, class methods, and test methods:

| Element | Convention | Example |
|---|---|---|
| Classes | *PascalCase* | `EmailService` |
| Public methods | *camelCase* | `sendEmail` |
| Internal methods | `_camelCase` | `_prepareMessage` |
| Private methods | `__camelCase` | `__signMessage` |
| Functions outside classes | *snake_case* | `validate_input` |
| Constants | *UPPER_SNAKE_CASE* | `MAX_RETRIES` |

Functions defined inside another function or method also use `snake_case`. This rule concerns callable definitions; it does not rename parameters, local variables, data fields, configuration keys, or database tables.

Keep Python protocol names such as `__init__`, `__call__`, and `__aenter__` unchanged. When an integration requires a particular callback name, implement the method in camelCase and expose the required name as an alias. Do not rename methods belonging to third-party libraries.

When developing an extension, check the current [API reference](https://api.orionis-framework.com/) and update method definitions, calls, string-based lookups, and test doubles together. Run the naming check from the framework repository root:

```bash
uv run --group dev python -m unittest tests.test_naming_conventions
```

### Example: Class with Method

```python title="app/services/contribution_notifications.py"
"""Format notification subjects in the existing application."""


class NotificationFormatter:
    """Format the subject and recipient without sending a message."""

    def formatSubject(self, recipient: str, subject: str) -> str:
        """
        Format a subject for the selected recipient.

        Parameters
        ----------
        recipient : str
            Recipient displayed in the subject.
        subject : str
            Subject supplied by the caller.

        Returns
        -------
        str
            Subject and recipient with surrounding whitespace removed.
        """
        return f"{subject.strip()} / {recipient.strip()}"
```

### Example: Standalone Function

```python title="app/services/contribution_config.py"
"""Read an explicitly selected JSON file in the existing application."""

import json
from pathlib import Path


def parse_config_file(file_path: str, encoding: str = "utf-8") -> dict[str, object]:
    """
    Read a JSON object from the selected file.

    Parameters
    ----------
    file_path : str
        Path to the JSON file selected by the caller.
    encoding : str, optional
        Text encoding, defaulting to UTF-8.

    Returns
    -------
    dict[str, object]
        Parsed object without application configuration side effects.

    Raises
    ------
    ValueError
        If the JSON text is invalid.
    TypeError
        If the parsed JSON root is not an object.
    OSError
        If the selected file cannot be read.
    """
    value = json.loads(Path(file_path).read_text(encoding=encoding))
    if not isinstance(value, dict):
        message = "The configuration file must contain a JSON object."
        raise TypeError(message)
    return value
```

---

<a id="api-docstrings"></a>

## API Reference and NumPy Docstrings

The [API reference](https://api.orionis-framework.com/) documents framework classes, methods, parameters, and return values. Its source is the docstrings in the framework repository's `orionis/` directory. Apply the same NumPy docstring style to `tests/`; the manual in this documentation repository explains how to use those APIs.

Start each docstring with a concise, imperative summary. Keep section headings in NumPy format, with the matching underline and indented descriptions:

- `Parameters`: use the actual parameter names and describe their types, defaults, and meaning.
- `Returns`: document the returned type and its meaning. A `None` entry also needs a description.
- `Yields`: describe values produced by generators.
- `Raises`: describe relevant exceptions and the conditions that trigger them.
- `Attributes`: describe class or dataclass fields when applicable.

For example, a constructor can document its effect explicitly:

```python title="app/services/contribution_client.py"
"""Store a database name without opening a connection."""


class DatabaseClient:
    """Store the database selected by the application."""

    def __init__(self, database: str) -> None:
        """
        Initialize the database client.

        Parameters
        ----------
        database : str
            Database name supplied by the caller.

        Returns
        -------
        None
            Store the database name for subsequent operations.
        """
        self.database = database
```

The [API reference](https://api.orionis-framework.com/) is generated with Pydoctor from the framework's docstrings. Include the corresponding docstring updates when changing an API. Correct incomplete parameter descriptions, invalid NumPy sections, and broken documentation links in the source files; do not edit the generated HTML.

---

## Static Analysis

Orionis Framework uses two complementary tools to ensure code quality:

| Tool | Purpose |
|---|---|
| [Ruff](https://github.com/astral-sh/ruff) | Code linting and formatting |
| [SonarQube](https://www.sonarqube.org/) | Static quality and security analysis |

**All code must pass both analyses** with no warnings or errors before submitting a PR.

### Ruff

Configure your environment to run Ruff and fix any warnings before submitting your contribution:

```bash
ruff check .
```

### SonarLint Configuration for VSCode

If you use **Visual Studio Code**, add these keys to the root object in your `settings.json` file, keeping your other settings:

```json
{
  "sonarlint.rules": {
    "python:S100": {
        "level": "on",
        "parameters": {
            "format": "^_{0,2}[a-z][a-zA-Z0-9_]*_{0,2}$"
        }
    },
    "python:S2638": {
        "level": "off"
    },
    "python:S1542": {
        "level": "on",
        "parameters": {
            "format": "^_{0,2}[a-z][a-zA-Z0-9_]*_{0,2}$"
        }
    }
  },
  "sonarlint.automaticAnalysis": true
}
```

:::note[Note]
This configuration is specific to VSCode. If you use a different IDE, adapt the rules according to the SonarQube/SonarLint documentation for your environment.
:::

These shared patterns accept both naming styles and do not distinguish a class method from a standalone function. Use the framework's naming check above to enforce the convention for each scope.

### Custom Rules Reference

| Rule | Status | Description |
|---|---|---|
| `python:S100` | Active (customized) | Allows method names in *camelCase* and with leading underscores, aligned with the framework's style. |
| `python:S1542` | Active (customized) | Accepts the function and method naming styles used by the framework. |
| `python:S2638` | Disabled | Incompatible with the dependency injection syntax used in Orionis. |

### Cognitive Complexity (`python:S3776`)

Some methods may exceed the default cognitive complexity threshold of **15**. In such cases:

- **Do not disable the rule globally.**
- Use `# NOSONAR` sparingly and only when the complexity is justified and reviewed.

Place a justified `# NOSONAR` on the affected line only after reviewing the actual implementation. Do not replace that implementation with an ellipsis or suppress the rule for the module.

:::caution[Caution]
Consider increasing the complexity threshold only if strictly necessary and justified by the nature of the problem. Document the reason in a comment or in the PR description.
:::

### Verify the examples in the existing application

Save this case in the existing application and run its native test command. All files written by the case belong to a temporary directory.

```python title="tests/contribution_docs/test_style.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Verify the contribution examples through the existing application runner."""

from pathlib import Path
from tempfile import TemporaryDirectory

from app.services.contribution_client import DatabaseClient
from app.services.contribution_config import parse_config_file
from app.services.contribution_notifications import NotificationFormatter
from orionis.test import TestCase


class TestContributionStyle(TestCase):
    """Exercise the complete style examples with owned input data."""

    def testFormatSubject(self) -> None:
        """
        Format a subject without sending mail.

        Returns
        -------
        None
            Verify that both supplied values participate in the result.
        """
        result = NotificationFormatter().formatSubject(" user@example.com ", " Report ")
        self.assertEqual(result, "Report / user@example.com")

    def testReadConfig(self) -> None:
        """
        Read a test-owned JSON object.

        Returns
        -------
        None
            Verify the parsed object without modifying application settings.
        """
        with TemporaryDirectory() as directory:
            source = Path(directory) / "settings.json"
            source.write_text('{"enabled": true}', encoding="utf-8")
            self.assertEqual(parse_config_file(str(source)), {"enabled": True})

    def testRejectArray(self) -> None:
        """
        Reject a JSON root that is not an object.

        Returns
        -------
        None
            Verify the documented validation error.
        """
        with TemporaryDirectory() as directory:
            source = Path(directory) / "settings.json"
            source.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(TypeError, "must contain a JSON object"):
                parse_config_file(str(source))

    def testStoreDatabase(self) -> None:
        """
        Store a database name without a connection.

        Returns
        -------
        None
            Verify the constructor's documented effect.
        """
        self.assertEqual(DatabaseClient("reports").database, "reports")
```

```shell
uv run --no-sync orionis tests --start-dir tests/contribution_docs --no-panel
```

---

Thank you for contributing to Orionis Framework! Your collaboration helps improve the quality and developer experience for the entire community.
