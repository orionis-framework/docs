---
title: "Entities and data structures"
description: "Define entities, extras and snapshots with complete modules and tests inside the application."
editUrl: true
lastUpdated: false
---

Work from your **existing Orionis application** root, using its current environment and bootstrap. Add the named files only when those names are unused. Use these modules from a controller or service in the running application. The HTTP or CLI dispatcher owns the lifecycle; diagnostic commands and native tests below are optional verification.

Use dataclasses for results with known fields. `BaseEntity` adds serialization and metadata, while your entity owns validation. DotDict and StdClass suit dynamic keys; a [Schema](/en/validation) remains the appropriate boundary for external input.

## Common workflows

```python
from orionis.support.types import DotDict

preferences = DotDict({"delivery": {"format": "csv"}})
draft = preferences.copy()
draft.delivery.format = "json"
print(preferences.export(), draft.export())
```

### Define a serializable entity

Add this complete module. The hook validates the name; other fields still need whatever rules your application requires. Annotations alone do not validate data.

```python title="app/services/utilities_entities.py"
"""Model serializable application data and explicitly owned snapshots."""

from dataclasses import dataclass, field
from enum import Enum
from orionis.support.entities import BaseEntity
from orionis.support.structures.freezer import FreezeThaw
from orionis.support.types import DotDict, StdClass


class AccountState(Enum):
    """Identify the account states accepted by the example application."""

    ACTIVE = "active"


@dataclass(kw_only=True)
class AccountSummary(BaseEntity):
    """Describe a validated account using declared dataclass fields."""

    name: str
    state: AccountState = AccountState.ACTIVE
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """
        Reject an empty or incorrectly typed account name.

        Returns
        -------
        None
            Retain the validated name and supplied application fields.

        Raises
        ------
        TypeError
            If the supplied name is not text.
        ValueError
            If the supplied name is blank.
        """
        if not isinstance(self.name, str):
            message = "Account name must be text"
            raise TypeError(message)
        if not self.name.strip():
            message = "Account name must not be blank"
            raise ValueError(message)


@dataclass(init=False, frozen=True)
class ReportOptions(BaseEntity):
    """Accept declared fields and explicitly allowed public extra keywords."""

    name: str


def entity_summary() -> dict[str, object]:
    """
    Build serializable entities and inspect their declared field metadata.

    Returns
    -------
    dict[str, object]
        Entity values, extra attributes and an independently thawed snapshot.
    """
    account = AccountSummary(name="Ada", tags=["admin"])
    options = ReportOptions(name="inventory", region="north")
    settings = DotDict({"delivery": {"format": "json"}})
    status = StdClass(active=True)
    status.update(role="reader")
    snapshot = FreezeThaw.freeze({"tags": account.tags})
    restored = FreezeThaw.thaw(snapshot)
    return {
        "account": account.toDict(),
        "declared_fields": [item["name"] for item in account.getFields()],
        "options": options.toDict(),
        "options_fields": [
            item["name"] for item in options.getFields(include_dynamic=True)
        ],
        "format": settings.delivery.format,
        "status": status.toDict(),
        "snapshot": restored,
    }
```

`@dataclass(kw_only=True)` generates `AccountSummary`'s constructor, accepting declared fields and running its hook. `toDict()` converts `AccountState.ACTIVE` into `"active"`, serializes dataclasses and containers and copies other leaves. It is not a universal JSON encoder and does not support cyclic graphs.

### Keep application-specific attributes

`ReportOptions` uses `init=False` to inherit `BaseEntity`'s keyword-only constructor. It initializes fields and factories, stores public extras and calls the hook, so it accepts `region="north"`. Extras need `__dict__`; private, reserved, keyword or invalid names and supplied `init=False` fields raise `TypeError`. `frozen=True` restricts ordinary assignment without deeply freezing stored objects.

`getFields()` describes fields, not their current values. `include_dynamic=True` adds extras marked `dynamic`. Describing defaults can execute their factories: keep them free of external effects.

### Use attribute-oriented data

The same service uses `DotDict` attributes for `delivery.format`; absent keys can return `None`, so use `MISSING` to distinguish absence. Use brackets for keys colliding with dict methods. `DotDict.copy()` is deep; `export()` does not deeply copy lists. `StdClass.toDict()` is shallow and `update`/`remove` mutate and return `None`.

### Freeze configuration snapshots

The example snapshot converts dict/list/tuple containers through `FreezeThaw`, producing a frozen mapping; `thaw()` creates dictionaries and lists for its consumer. Shared references and cycles through dictionaries are preserved, but sequence-only cycles are unsupported. An existing `MappingProxyType` is considered frozen without traversing its contents. Other objects, including sets, retain identity. See the [full reference](/en/utilities/helpers/freeze-thaw) before promising immutability for arbitrary graphs.

Optionally verify the entity service through this diagnostic command in the same application:

```python title="app/console/commands/utilities_entities_command.py"
"""Run the entity integration workflow inside the existing application."""

import json
from orionis.console.base import BaseCommand
from app.services.utilities_entities import entity_summary


class UtilitiesEntitiesCommand(BaseCommand):
    """Print serializable account and report settings."""

    signature: str = "docs:utilities-entities"
    description: str = "Inspect entity serialization and field metadata."
    timestamps: bool = False

    async def handle(self) -> int:
        """
        Print the owned entity workflow result.

        Returns
        -------
        int
            Zero after printing the serialized structures.
        """
        self.writeLine(json.dumps(entity_summary()))
        return 0
```

```shell
uv run orionis docs:utilities-entities
```

Output contains the account with state `active`, option extras, `name/state/tags` fields, `json` format and the tags snapshot. Also verify rejection of a blank name:

```python title="tests/utilities_docs/test_utilities_entities.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions and exception checks.
"""Verify the entities utility workflow through the existing application."""

from orionis.test import TestCase
from app.services.utilities_entities import AccountSummary, entity_summary


class TestUtilitiesEntities(TestCase):
    """Verify the documented entities integration."""

    def testEntities(self) -> None:
        """
        Serialize enum fields, extras and independently owned snapshots.

        Returns
        -------
        None
            Complete entity and field-metadata assertions.
        """
        result = entity_summary()
        self.assertEqual(result["account"], {
            "name": "Ada", "state": "active", "tags": ["admin"],
        })
        self.assertEqual(result["declared_fields"], ["name", "state", "tags"])
        self.assertEqual(result["options"], {
            "name": "inventory", "region": "north",
        })
        self.assertEqual(result["options_fields"], ["name", "region"])
        self.assertEqual(result["snapshot"], {"tags": ["admin"]})

    def testEntityValidation(self) -> None:
        """
        Reject a blank name using the entity's explicit validation hook.

        Returns
        -------
        None
            Complete the domain exception assertion.
        """
        with self.assertRaisesRegex(ValueError, "must not be blank"):
            AccountSummary(name=" ")
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_entities.py --no-panel --verbosity 1
```

Cases extend `orionis.test.TestCase`; run the command from the same root. Selected methods receive injection; setup and cleanup hooks do not. If your application registers a command of its own named `tests`, use `uv run orionis test` with the same arguments.

## Reference and next steps

[BaseEntity](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/entities/base.py) · [DotDict](/en/utilities/helpers/dot-dict) · [StdClass](/en/utilities/helpers/std-class) · [FreezeThaw](/en/utilities/helpers/freeze-thaw)
