---
title: "Metadata"
description: "Distinguish imported code, installed distribution and the Python floor within the application."
editUrl: true
lastUpdated: false
---

Work from your **existing Orionis application** root, using its current environment and bootstrap. Add the named files only when those names are unused. Use these modules from a controller or service in the running application. The HTTP or CLI dispatcher owns the lifecycle; diagnostic commands and native tests below are optional verification.

Metadata provides constants, not a `Metadata` class or service to initialize. Importing them makes no PyPI requests. `VERSION` identifies the **code Python imported**; `importlib.metadata.version(NAME)` reads the **installed distribution**. A checkout on the import path can produce different versions; neither lookup queries the latest published release.

## Import and direct use

Add this complete service. Diagnostics retain `None` when distribution metadata is absent instead of inventing a version:

```python title="app/services/utilities_metadata.py"
"""Describe imported framework code and installed distribution metadata."""

import sys
from importlib.metadata import PackageNotFoundError, version
import orionis
from orionis.metadata import (
    API, AUTHOR, AUTHOR_EMAIL, DESCRIPTION, DOCS, FRAMEWORK,
    NAME, PYTHON_REQUIRES, SKELETON, VERSION,
)


class FrameworkInfo:
    """Expose framework diagnostics through an injectable application service."""

    def describe(self) -> dict[str, object]:
        """
        Describe the imported code and its distribution without network access.

        Returns
        -------
        dict[str, object]
            Runtime identity, optional distribution version and Python floor.
        """
        try:
            installed = version(NAME)
        except PackageNotFoundError:
            installed = None
        return {
            "name": NAME,
            "runtime_version": VERSION,
            "distribution_version": installed,
            "versions_match": installed == VERSION if installed else None,
            "imported_from": orionis.__file__,
            "description": DESCRIPTION,
            "author": {"name": AUTHOR, "email": AUTHOR_EMAIL},
            "python_minimum": ".".join(map(str, PYTHON_REQUIRES)),
            "python_supported": sys.version_info[:2] >= PYTHON_REQUIRES,
            "links": {
                "package_metadata": API,
                "documentation": DOCS,
                "source": FRAMEWORK,
                "skeleton": SKELETON,
            },
        }
```

`imported_from` helps locate a mismatched installation. This is administrative output that can reveal local paths; do not expose the entire diagnostic as a public response. Your application's version and name remain in its own configuration.

## Available constants

<a id="metadata-constant-name"></a>
<a id="metadata-constant-version"></a>
<a id="metadata-constant-description"></a>
<a id="metadata-constant-author"></a>
<a id="metadata-constant-author-email"></a>
<a id="metadata-constant-python-requires"></a>
<a id="metadata-constant-api"></a>
<a id="metadata-constant-docs"></a>
<a id="metadata-constant-framework"></a>
<a id="metadata-constant-skeleton"></a>

| Constant | Type | Purpose |
| --- | --- | --- |
| `NAME` | `str` | Distribution name: `orionis`. |
| `VERSION` | `str` | Version of imported framework code; read it dynamically. |
| `DESCRIPTION` | `str` | Framework description. |
| `AUTHOR` | `str` | Author or maintainer name published by the package. |
| `AUTHOR_EMAIL` | `str` | Contact email published by the package. |
| `PYTHON_REQUIRES` | `tuple[int, int]` | Minimum Python version as `(major, minor)`, currently `(3, 14)`. |
| `API` | `str` | URL of the distribution's JSON metadata on PyPI. |
| `DOCS` | `str` | Project home page (`https://orionis-framework.com/`). |
| `FRAMEWORK` | `str` | Framework repository URL. |
| `SKELETON` | `str` | Application skeleton repository URL. |

The same ten constants are available from `orionis.metadata.framework`. `API` is a PyPI metadata endpoint, not an application URL or the API reference. URLs are data; the caller decides whether to request them. Do not modify these constants to configure your application.

## Diagnose Python compatibility

The service compares `sys.version_info[:2]` with `PYTHON_REQUIRES`, a `(major, minor)` tuple currently equal to `(3, 14)`. `python_supported` diagnoses the current interpreter, not every installed dependency. Installation tools use the distribution's `Requires-Python`; application bootstrap also checks the floor. Do not compare versions lexicographically or infer feature compatibility from this floor.

## Components and dependency injection

Read constants directly: annotating a parameter as `str` does not request `VERSION` from the container. The example `FrameworkInfo` is a concrete service that needs no extra binding. Keep its import available at runtime for DI reflection.

```python title="app/console/commands/utilities_metadata_command.py"
"""Print framework metadata inside the existing application."""

import json
from orionis.console.base import BaseCommand
from app.services.utilities_metadata import FrameworkInfo


class UtilitiesMetadataCommand(BaseCommand):
    """Run administrative framework diagnostics through the native CLI."""

    signature: str = "docs:utilities-metadata"
    description: str = "Inspect imported and installed framework versions."
    timestamps: bool = False

    async def handle(self, info: FrameworkInfo) -> int:
        """
        Print metadata resolved by the injected diagnostic service.

        Parameters
        ----------
        info : FrameworkInfo
            Concrete service constructed by the application container.

        Returns
        -------
        int
            Zero after printing administrative metadata.
        """
        self.writeLine(json.dumps(info.describe()))
        return 0
```

```shell
uv run orionis docs:utilities-metadata
```

The result distinguishes `runtime_version`, `distribution_version` and `versions_match`, alongside origin and the ten constants. In a consistent installation, both versions match and `versions_match` is `true`. In a checkout without distribution metadata, the second value and comparison are `null`.

### Verify diagnostics

```python title="tests/utilities_docs/test_utilities_metadata.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify the metadata utility workflow through the existing application."""

from orionis.test import TestCase
from importlib.metadata import PackageNotFoundError
from unittest.mock import patch
from orionis.metadata import NAME, VERSION
from app.services.utilities_metadata import FrameworkInfo


class TestUtilitiesMetadata(TestCase):
    """Verify the documented metadata integration."""

    def testMetadata(self, info: FrameworkInfo) -> None:
        """
        Read runtime metadata through an injected application service.

        Parameters
        ----------
        info : FrameworkInfo
            Service constructed by the current application container.

        Returns
        -------
        None
            Complete version and interpreter assertions.
        """
        result = info.describe()
        self.assertEqual(result["name"], NAME)
        self.assertEqual(result["runtime_version"], VERSION)
        self.assertTrue(result["python_supported"])

    def testMissingDistribution(self, info: FrameworkInfo) -> None:
        """
        Retain runtime identity when distribution metadata is unavailable.

        Parameters
        ----------
        info : FrameworkInfo
            Service supplied by the current application.

        Returns
        -------
        None
            Complete the missing-distribution assertions.
        """
        with patch("app.services.utilities_metadata.version",
                   side_effect=PackageNotFoundError(NAME)):
            result = info.describe()
        self.assertIsNone(result["distribution_version"])
        self.assertIsNone(result["versions_match"])
        self.assertEqual(result["runtime_version"], VERSION)
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_metadata.py --no-panel --verbosity 1
```

Cases extend `orionis.test.TestCase`; run the command from the same root. Selected methods receive injection; setup and cleanup hooks do not. If your application registers a command of its own named `tests`, use `uv run orionis test` with the same arguments.
