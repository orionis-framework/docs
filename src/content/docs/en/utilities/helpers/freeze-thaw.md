---
title: "FreezeThaw"
description: "Convert dictionary and sequence containers between frozen and mutable forms, with their reference boundaries."
editUrl: true
lastUpdated: false
---

Use this helper within the services and handlers of your **existing Orionis application**. Keep the current environment, configuration and runtime. The reference operations below act on values your application already owns; the commands and tests at the end are optional diagnostics.

In an existing snapshot or report service, call `FreezeThaw.freeze(source)` on the supported containers that operation owns. Pass the frozen result to readers, and use `FreezeThaw.thaw(snapshot)` when another operation needs an editable container copy. Keep the result local to that workflow rather than replacing the application's configuration. Unsupported objects and existing mapping proxies retain shared references, as detailed below; freezing does not validate or serialize a response.

## Import and direct use

Import `FreezeThaw` from `orionis.support.structures.freezer`; `orionis.support.structures` does not re-export it. Both public operations are static and need no instance or service binding.

## Dependency injection

Use static calls in ordinary application code. An explicitly annotated constructor can receive a stateless concrete instance through the current application's container, but this changes neither conversion nor ownership. No separate `Container` or application bootstrap is required.

<a id="freezethaw-method-freeze"></a>

## `freeze(obj: object) -> object`

Supported dictionaries become `MappingProxyType`; lists and tuples become tuples. Values and sequence elements are traversed, while dictionary keys stay unchanged. Empty dictionaries become empty proxies and empty sequences become `()`. The source is not mutated.

An existing mapping proxy is returned **unchanged**, without inspecting its contents. Sets and arbitrary objects also retain their identity. Therefore this is container freezing, not a universal deep immutability guarantee: a set, custom object or mutable value behind an existing proxy can remain mutable and shared. Assigning to the new proxy or tuple raises Python's `TypeError`.

```python
from orionis.support.structures.freezer import FreezeThaw

limits = FreezeThaw.freeze({"reports": [10, 25]})
print(limits["reports"])
```

<a id="freezethaw-method-thaw"></a>

## `thaw(obj: object) -> object`

Dictionaries and proxies become new dictionaries; lists and tuples become new lists. Supported descendants are copied and references reconnected. Keys remain unchanged, and unsupported objects retain identity. Empty mappings become `{}`; empty sequences become `[]`. An original tuple does not round-trip to a tuple: thawing makes it a list.

<a id="freezethaw-boundaries"></a>

```python
from orionis.support.structures.freezer import FreezeThaw

limits = FreezeThaw.freeze({"reports": [10, 25]})
editable = FreezeThaw.thaw(limits)
editable["reports"].append(50)
print(editable, limits)
```

## Shared graphs and cycles when freezing

Both conversions preserve repeated supported-container references. `freeze()` also preserves cycles passing through dictionaries, including mixed dictionary/list cycles. A cycle composed only of lists and tuples raises `ValueError`, because immutable tuples cannot represent that cycle. `thaw()` preserves cycles while constructing mutable containers. Traversal is iterative, avoiding Python recursion-depth limits for supported graphs.

<a id="freezethaw-protocol-serialization"></a>

## Python protocols and serialization

The helper defines no custom equality, hashing, constructor, copy or serialization protocol. Results use their native container protocols. A mapping proxy is not directly JSON-serializable or picklable; ordinary `copy.copy()` and `copy.deepcopy()` also reject it. Thaw first, then encode only when all remaining values and keys fit the chosen format. Do not unpickle untrusted input.

Conversion is not serialization: remaining custom objects, sets or cyclic references can still prevent JSON encoding. JSON arrays do not preserve Python object identity.

```python
import copy
from orionis.support.structures.freezer import FreezeThaw

snapshot = FreezeThaw.freeze({"limits": [10, 50]})
editable = FreezeThaw.thaw(snapshot)
print(copy.copy(editable), copy.deepcopy(editable))
```

## Optional: inspect a synthetic case with a command

If you want an isolated check, add this complete module only when its path is unused and the application's existing command discovery includes that directory. It uses synthetic data within normal CLI dispatch; installing it is not required to use this helper in a service.

```python title="app/console/commands/utility_freeze_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

import json
from orionis.console.base import BaseCommand
from orionis.support.structures.freezer import FreezeThaw


class UtilityFreezeCommand(BaseCommand):
    """Publish an editable copy of a supported container snapshot."""

    signature: str = "docs:utility-freeze"
    description: str = "Edit a container snapshot without changing the source list."
    timestamps: bool = False

    def handle(self) -> int:
        """
        Execute the documented operation in the existing application.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        source = {"items": ["summary"]}
        frozen = FreezeThaw.freeze(source)
        editable = FreezeThaw.thaw(frozen)
        if not isinstance(editable, dict):
            message = "The snapshot must contain a mapping."
            raise TypeError(message)
        editable["items"].append("daily")
        self.writeLine(json.dumps({"source": source, "editable": editable}))
        return 0
```

```shell
uv run orionis docs:utility-freeze
```

The source contains only `summary`; the editable copy also contains `daily`.

## Optional native checks

The following tests are optional regression checks in the current application. They are not part of the helper's runtime setup.

These three complete tests cover sharing, cycles, unsupported values and serialization boundaries:

```python title="tests/utility_runtime_docs/test_freeze.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

import copy
import json
import pickle
from types import MappingProxyType
from orionis.support.structures.freezer import FreezeThaw
from orionis.test import TestCase


class TestUtilityFreeze(TestCase):
    """Verify supported container graphs and conversion boundaries."""

    def testSharedReferences(self) -> None:
        """
        Verify container copying and shared-reference preservation.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        shared = [1]
        source = {"first": shared, "second": shared}
        frozen = FreezeThaw.freeze(source)
        self.assertIs(frozen["first"], frozen["second"])
        self.assertIsInstance(frozen["first"], tuple)
        editable = FreezeThaw.thaw(frozen)
        self.assertIs(editable["first"], editable["second"])
        editable["first"].append(2)
        self.assertEqual(source["first"], [1])
        with self.assertRaises(TypeError):
            frozen["added"] = True

    def testCyclesAndUnsupportedValues(self) -> None:
        """
        Verify cycle handling and the limits of freezing.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        source = {}
        source["self"] = source
        frozen = FreezeThaw.freeze(source)
        self.assertIs(frozen["self"], frozen)
        editable = FreezeThaw.thaw(frozen)
        self.assertIs(editable["self"], editable)
        sequence = []
        sequence.append(sequence)
        with self.assertRaises(ValueError):
            FreezeThaw.freeze(sequence)
        mutable = []
        proxy = MappingProxyType({"items": mutable})
        self.assertIs(FreezeThaw.freeze(proxy), proxy)
        mutable.append("shared")
        self.assertEqual(proxy["items"], ["shared"])
        unsupported = {1, 2}
        self.assertIs(FreezeThaw.freeze(unsupported), unsupported)

    def testSerializationBoundary(self) -> None:
        """
        Verify that serialization requires a mutable container snapshot.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        frozen = FreezeThaw.freeze({"pair": (1, 2)})
        for encode in (json.dumps, pickle.dumps, copy.copy, copy.deepcopy):
            with self.subTest(encoder=encode), self.assertRaises(TypeError):
                encode(frozen)
        editable = FreezeThaw.thaw(frozen)
        self.assertEqual(json.loads(json.dumps(editable)), {"pair": [1, 2]})
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_freeze.py --no-panel --verbosity 1
```
