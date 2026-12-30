---
title: "Transforming collections and strings"
description: "Combine collections and text in an executable inventory service without modifying original data."
editUrl: true
lastUpdated: false
---

Work from your **existing Orionis application** root, using its current environment and bootstrap. Add the named files only when those names are unused. Use these modules from a controller or service in the running application. The HTTP or CLI dispatcher owns the lifecycle; diagnostic commands and native tests below are optional verification.

## Quick start

This workflow combines [Collection](/en/utilities/helpers/collection) and [Stringable](/en/utilities/helpers/stringable). Add the following service without replacing existing business files. The [inventory controller](/en/utilities#utilities-controller) shows its full HTTP integration with the current application; the command below is only optional verification.

```python title="app/services/utilities_inventory.py"
# ruff: noqa: FBT003
# Preserve the boolean comparison accepted by Collection.where.
"""Build an inventory summary from trusted in-memory application data."""

from orionis.support.types import Collection, Stringable


def sample_products() -> list[dict[str, object]]:
    """
    Return a fresh product fixture for the documented workflow.

    Returns
    -------
    list[dict[str, object]]
        Product rows owned by the caller.
    """
    return [
        {"id": 1, "name": "Desk lamp", "stock": 3,
         "active": True, "category": "lighting"},
        {"id": 2, "name": "Notebook", "stock": 0,
         "active": True, "category": "stationery"},
        {"id": 3, "name": "USB cable", "stock": 2,
         "active": False, "category": "cables"},
    ]


class InventoryReport:
    """Combine collection selection, grouping and immutable text operations."""

    def build(self, products: list[dict[str, object]]) -> dict[str, object]:
        """
        Build labels and counts without changing the supplied product rows.

        Parameters
        ----------
        products : list[dict[str, object]]
            Trusted rows already loaded and validated by the application.

        Returns
        -------
        dict[str, object]
            Available-product slugs, one page, grouped counts and source size.
        """
        rows = Collection(products)
        available = rows.where("active", True).where("stock", ">", 0)
        slugs = available.pluck("name").map(
            lambda name: str(Stringable(name).slug()),
        )
        grouped = rows.groupBy("category").all()
        return {
            "slugs": slugs.all(),
            "page": slugs.forPage(1, 2).all(),
            "groups": {key: len(value) for key, value in grouped.items()},
            "source_count": rows.count(),
        }
```

### Optional: verify the service with a command

```python title="app/console/commands/utilities_inventory_command.py"
"""Run an in-memory inventory workflow within the current application."""

import json
from orionis.console.base import BaseCommand
from app.services.utilities_inventory import InventoryReport, sample_products


class UtilitiesInventoryCommand(BaseCommand):
    """Print available inventory labels and category counts."""

    signature: str = "docs:utilities-inventory"
    description: str = "Build the documented inventory summary."
    timestamps: bool = False

    async def handle(self, report: InventoryReport) -> int:
        """
        Print the summary produced by the injected service.

        Parameters
        ----------
        report : InventoryReport
            Concrete report service constructed by the application container.

        Returns
        -------
        int
            Zero after printing the summary.
        """
        self.writeLine(json.dumps(report.build(sample_products())))
        return 0
```

```shell
uv run orionis docs:utilities-inventory
```

The result has `slugs: ["desk-lamp"]`, the same first page, one product per category and `source_count: 3`. It creates no tables, updates no inventory and performs no external queries. Replace the fixture factory with **validated, loaded** data when integrating the service with your application.

## Build a summary without changing the original data

`Collection(products)` retains the supplied list; `all()` exposes that same container. `where`, `filter`, `map` and `pluck` create new collections without deeply copying elements. The service only reads and transforms; it does not call `transform`, `push`, `put`, `forget`, `merge` or other mutable operations.

`where("active", True)` uses equality; `where("stock", ">", 0)` adds a comparison. Both work in memory: filter in Database/ORM first for large sources. `groupBy` sorts keys; keep categories comparable. `groupBy(...).all()` returns a mapping of keys to groups, which the service explicitly converts into counts.

`Stringable` is immutable. A slug does not enforce database uniqueness. `stripTags` does not sanitize HTML, and a text digest does not replace password hashing. `toHtmlString()` applies HTML escaping to an ordinary string and can be double-escaped by a template.

## Pagination and serialization

`forPage(1, 2)` selects a window of loaded data; it does not know a database's persisted total. `chunk` requires a positive size; `forPage` requires a positive number of elements and normalizes pages below one.

`serialize()` returns a list and uses each item's `serialize()` or `to_dict()` when available; it does not export grouped data as a dictionary. `toJson()` encodes that list as JSON; arbitrary objects require a suitable encoder. This example builds a dictionary of simple values before `json.dumps()`. Coordinate tasks before sharing a mutable collection.

The test checks the result and preservation of the original data:

```python title="tests/utilities_docs/test_utilities_inventory.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify the inventory utility workflow through the existing application."""

from orionis.test import TestCase
from copy import deepcopy
from app.services.utilities_inventory import InventoryReport, sample_products


class TestUtilitiesInventory(TestCase):
    """Verify the documented inventory integration."""

    def testInventory(self, report: InventoryReport) -> None:
        """
        Build a summary without modifying the original product data.

        Parameters
        ----------
        report : InventoryReport
            Concrete report service resolved by the test runner.

        Returns
        -------
        None
            Complete grouping, pagination and input-preservation assertions.
        """
        products = sample_products()
        original = deepcopy(products)
        result = report.build(products)
        self.assertEqual(result["slugs"], ["desk-lamp"])
        self.assertEqual(result["page"], ["desk-lamp"])
        self.assertEqual(result["groups"], {
            "cables": 1, "lighting": 1, "stationery": 1,
        })
        self.assertEqual(result["source_count"], 3)
        self.assertEqual(products, original)
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_inventory.py --no-panel --verbosity 1
```

Cases extend `orionis.test.TestCase`; run the command from the same root. Selected methods receive injection; setup and cleanup hooks do not. If your application registers a command of its own named `tests`, use `uv run orionis test` with the same arguments.

```python
from orionis.support.types import Collection, Stringable

rows = Collection([{"id": 1}, {"id": 2}]).forPage(1, 1)
print(rows.serialize(), rows.toJson())
print(Stringable("Report").toHtmlString())
```

## Reference and next steps

[Collection](/en/utilities/helpers/collection) · [Stringable](/en/utilities/helpers/stringable) · [collection.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/types/collection.py) · [stringable.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/types/stringable.py)
