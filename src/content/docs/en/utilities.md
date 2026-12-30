---
title: "Support types and utilities"
description: "Integrate helpers, metadata and introspection with complete existing-application examples."
editUrl: true
lastUpdated: false
---

<a id="helpers-and-metadata-references"></a>
<a id="module-learning-path"></a>

## Overview

Work from your **existing Orionis application** root, using its current environment and bootstrap. Add the named files only when those names are unused. Your current HTTP or CLI runtime owns startup and shutdown. Services and controllers below use that same application.

`orionis.support` provides value types, serialization, structures, diagnostics and access to services. It does not turn a collection into an SQL query or automatically validate HTTP input. `orionis.support.types` and `orionis.support.facades` export selected names; the root `orionis.support` package does not re-export them. Metadata and Introspection have their own namespaces.

[Inspect the installed API](/en/utilities/guidelines) to look up a method signature or find a guide in the current environment.

## Requirements

This reference covers Orionis and Python 3.14. Use your application's installed dependencies; these helpers require no additional package. Construct values explicitly. Facades need their corresponding service and scope; `DateTime` is a standalone class that also receives the application's clock configuration.

## Helper and Metadata references

| Utility | Guide and purpose |
| --- | --- |
| [Collection](/en/utilities/helpers/collection) | In-memory transformation, aliasing and mutation. |
| [DotDict](/en/utilities/helpers/dot-dict) | Nested attribute access and copying. |
| [Sentinel](/en/utilities/helpers/sentinel) | Distinguish absence using `MISSING`. |
| [StdClass](/en/utilities/helpers/std-class) | Dynamic attributes and shallow export. |
| [Stringable](/en/utilities/helpers/stringable) | Immutable text, formatting and conversion. |
| [Workers](/en/utilities/helpers/workers) | Estimate processes using CPU and memory. |
| [Concurrency](/en/utilities/helpers/concurrency) | Admission and cancellation of blocking work. |
| [FreezeThaw](/en/utilities/helpers/freeze-thaw) | Freeze and reconstruct container graphs. |
| [PerformanceCounter](/en/utilities/helpers/performance-counter) | Measure sync and async intervals. |
| [Debug](/en/utilities/helpers/debug) | Context-aware development dumps. |
| [Metadata](/en/utilities/metadata) | Imported code, distribution and version. |
| [Introspection](/en/utilities/introspection) | Inspect classes, callables and modules. |

## Module walkthrough

- [Collections and strings](/en/utilities/workflows/collections-and-strings)
- [Entities and structures](/en/utilities/workflows/entities-and-structures)
- [Facades, dates and runtime](/en/utilities/extensions/runtime-utilities)

## Choose a utility for the task

Use a collection after filtering and loading the required Database/ORM data; a Schema for external input validation; an entity for a result and its serialization; a facade or contract for configured services. Annotating a data helper does not automatically inject request values.

<a id="utilities-controller"></a>

## Use a collection service from a controller

First save the complete `InventoryReport` service and `sample_products()` fixture from [collections and strings](/en/utilities/workflows/collections-and-strings#quick-start). Add this controller under your existing controller directory; it delegates the transformation to that service:

```python title="app/http/controllers/inventory_summary_controller.py"
"""Expose an in-memory report from an existing application service."""

from app.services.utilities_inventory import InventoryReport, sample_products
from orionis.http import JSONResponse


class InventorySummaryController:
    """Delegate collection transformations to the inventory service."""

    async def show(self, report: InventoryReport) -> JSONResponse:
        """Return the summary built from the documented local fixture.

        Parameters
        ----------
        report : InventoryReport
            Concrete service supplied by the current request container.

        Returns
        -------
        JSONResponse
            Product labels and category counts without database writes.
        """
        return JSONResponse(report.build(sample_products()))
```

Append the route to your registered API route file, retaining its current groups and authorization:

```python title="routes/api.py"
"""Register the inventory summary action in the current route file."""

from app.http.controllers.inventory_summary_controller import InventorySummaryController
from orionis.support.facades import Route

Route.get("/reports/inventory-summary", [InventorySummaryController, "show"])
```

Use your running server and actual route prefix to request the action. It returns `slugs: ["desk-lamp"]`, `source_count: 3` and one product per category. The fixture makes the example independent of your database: for real reports, pass already loaded, validated rows from your existing application flow to `report.build()`. No configuration or provider change is needed for this concrete service. The helper reference pages show operations to use inside these services, not separate applications.

## Optional: inspect utility values with the CLI

Save this complete command in the existing commands directory, normally `app/console/commands`:

```python title="app/console/commands/utilities_overview_command.py"
"""Inspect utilities through the existing application's native console."""

import json
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.metadata import VERSION
from orionis.support.types import Collection, DotDict, MISSING, Stringable


def utilities_overview(app: IApplication) -> dict[str, object]:
    """
    Describe application identity and selected in-memory utilities.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    dict[str, object]
        Public identity, normalized labels and an absence check.
    """
    options = DotDict({"limit": 2, "optional": None})
    labels = Collection(["  Daily report  ", "Inventory"])
    slugs = labels.map(lambda value: str(Stringable(value).squish().slug()))
    return {
        "application": str(app.config("app.name")),
        "framework": VERSION,
        "labels": slugs.all(),
        "missing": options.get("absent", MISSING) is MISSING,
        "optional": options.get("optional", MISSING),
    }


class UtilitiesOverviewCommand(BaseCommand):
    """Run the utilities introduction within the current application."""

    signature: str = "docs:utilities"
    description: str = "Inspect the utilities introduction."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """
        Print the introduction result without creating another application.

        Parameters
        ----------
        app : IApplication
            Application injected by console dispatch.

        Returns
        -------
        int
            Zero after printing the selected public values.
        """
        self.writeLine(json.dumps(utilities_overview(app)))
        return 0
```

```shell
uv run orionis docs:utilities
```

Output contains the configured application name, the dynamic framework version, `labels: ["daily-report", "inventory"]`, `missing: true` and `optional: null`. `MISSING` detects absence by identity; stored `None` remains a present value. The command does not change the environment or write business data.

### Verify the example

```python title="tests/utilities_docs/test_utilities_overview.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify the overview utility workflow through the existing application."""

from orionis.test import TestCase
from orionis.foundation.contracts.application import IApplication
from orionis.metadata import VERSION
from app.console.commands.utilities_overview_command import utilities_overview


class TestUtilitiesOverview(TestCase):
    """Verify the documented overview integration."""

    def testOverview(self, app: IApplication) -> None:
        """
        Distinguish an absent value from a stored null.

        Parameters
        ----------
        app : IApplication
            Application supplied by the native test runner.

        Returns
        -------
        None
            Complete identity, label and absence assertions.
        """
        result = utilities_overview(app)
        self.assertEqual(result["framework"], VERSION)
        self.assertEqual(result["labels"], ["daily-report", "inventory"])
        self.assertTrue(result["missing"])
        self.assertIsNone(result["optional"])
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_overview.py --no-panel --verbosity 1
```

Cases extend `orionis.test.TestCase`; run the command from the same root. Selected methods receive injection; setup and cleanup hooks do not. If your application registers a command of its own named `tests`, use `uv run orionis test` with the same arguments.
