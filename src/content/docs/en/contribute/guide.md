---
title: Contribution Guide
tableOfContents: true
editUrl: true
lastUpdated: true
description: Choose a target branch, prepare a fork, test changes and contribute both translations.
template: doc
---

## Official Repositories

| Change | Repository and pull request base |
| --- | --- |
| Framework code, bug fixes, features and API docstrings | [Framework](https://github.com/orionis-framework/framework) → **`1.x`**, the active development branch |
| This site, guide examples and translations | [Documentation](https://github.com/orionis-framework/docs) → **`master`** |
| Project creation or starter files | [Installer](https://github.com/orionis-framework/installer) or [application templates](https://github.com/orionis-framework/skeleton). Check the target component or template branch first. |

## Branch Strategy

Use the active development line for framework work. When development moves to another line such as `2.x`, use that branch for both your starting point and the pull request base. Check the [framework contribution policy](https://github.com/orionis-framework/framework/blob/1.x/.github/CONTRIBUTING.md) before starting. The framework team handles synchronization to its `master` branch.

The documentation repository keeps one permanent branch, `master`. Owners and authorized maintainers can push directly and merge reviewed changes. Other contributors submit pull requests from a fork. Force pushes and deletion of `master` are blocked for everyone. Every push to `master` runs validation before deployment.

## Contribution Workflow

1. Fork the appropriate repository, clone your fork locally and enter its root folder.
2. Add the original repository as `upstream` once. For a documentation change, create a short-lived topic branch as shown below.
3. For a framework fix, use `https://github.com/orionis-framework/framework.git` and `upstream/1.x` instead. Choose a specific branch name such as `fix/session-expiry`.
4. Test the change, stage only relevant files and inspect `git diff --cached`. Write a focused commit message such as `docs: clarify session expiry in both languages`.
5. Push the topic branch to your fork with `git push -u origin HEAD`. Select the base from the table, explain the behavior, include test results and link both translations. Mark it ready for review, respond to comments and resolve discussions. After new commits, wait for checks and any renewed approval.

```shell
git remote add upstream https://github.com/orionis-framework/docs.git
git fetch upstream
git switch -c docs/session-expiry upstream/master
```

### Verify this site

Use Node.js 24 and uv. Edit the matching paths under `src/content/docs/en` and `src/content/docs/es`. Keep titles, examples, anchors and links aligned with both navigation files in `config/`. Show the current API inside an application. Use `@latest` for npm package instructions.

```shell
npm ci
npm run format:check
npm test
npm run build
npm run typecheck
npm run check:docs
npm run browser:install
npm run test:chromium
```

## Bug Reports

[Report a documentation problem](https://github.com/orionis-framework/docs/issues) with the URL, language, steps, expected outcome and actual result. For runtime bugs include a minimal example, OS, Python and Orionis versions in the [framework tracker](https://github.com/orionis-framework/framework/issues). Remove private data and credentials.

## Development Discussion

Propose changes in [Discussions](https://github.com/orgs/orionis-framework/discussions). Describe the use case and its impact on existing applications.

## Tests

Every contribution **must include tests** that validate the changes made. It is expected that:

- **Bug fixes** include at least one test that reproduces the corrected bug.
- **New features** include unit tests and, when applicable, integration tests.
- Tests follow the project's existing conventions regarding structure and naming.

From the framework checkout, prepare the development environment and run the suite for the affected module. Replace `tests/http` as needed.

```shell
uv sync --locked --extra jwt --extra pgsql --extra oracle --extra redshift --extra debugger --group docs --group benchmark
uv run --no-sync orionis tests --start-dir=tests/http
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync python -B .github/scripts/run_tests.py --list
```

For repository automation, also run `node --test .github/scripts/*.test.cjs`. Report skipped suites separately. Run application examples from the application root.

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

Run Ruff before submitting. SonarLint can provide additional feedback locally.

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
