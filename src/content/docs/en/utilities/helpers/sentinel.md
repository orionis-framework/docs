---
title: "Sentinel"
description: "Use MISSING to distinguish omitted values from None, false and other explicit values."
editUrl: true
lastUpdated: false
---

Use this helper within the services and handlers of your **existing Orionis application**. Keep the current environment, configuration and runtime. The reference operations below act on values your application already owns; the commands and tests at the end are optional diagnostics.

For an existing update operation, obtain an optional field with `payload.get("note", MISSING)` after validating the payload. Pass that value to the service: `note is MISSING` means retain the stored note, while an explicit `None` can mean clear it if the application permits null. Empty text is still a supplied value. The decision belongs in the service handling the update, not in the bootstrap or a CLI prerequisite; the reference below and the optional `apply_note` diagnostic show the complete distinction.

Use `MISSING` to distinguish an omitted field from an explicit value such as `None`, `False` or an empty string.

`MISSING` is an exported marker object representing an omitted value. It distinguishes omission from explicit `None`, `False`, `0` and empty strings. The page title “Sentinel” names this pattern; there is no public `Sentinel` class to instantiate.

## Import and direct use

Use the canonical public package import and compare by identity. A default argument and a dictionary lookup can both retain the distinction between missing and explicitly empty data.

```python
# ruff: noqa: FBT003, S101
# Exercise the documented positional boolean arguments explicitly.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import MISSING


def describe(value: object = MISSING) -> str:
    """Distinguish omitted input from explicitly supplied values.

    Parameters
    ----------
    value : object
        Value supplied for ``value``.

    Returns
    -------
    str
        Return the documented result.
    """
    return "omitted" if value is MISSING else "supplied"


assert describe() == "omitted"
assert describe(None) == "supplied"
assert describe(False) == "supplied"
assert describe(0) == "supplied"
assert describe("") == "supplied"
payload = {"name": None}
assert payload.get("name", MISSING) is None
assert payload.get("email", MISSING) is MISSING
```

## Dependency injection

Import and pass `MISSING`, or use it as a default argument. It is an already-created value, not a concrete injectable service class. There is no constructor-based `Sentinel` dependency to resolve and no container initialization is required. The implementation type `_MISSING_TYPE` is private.

<a id="sentinel-method-repr"></a>

## `__repr__(self) -> str`

Returns the exact string `"<MISSING>"` without changing the marker. The inherited `str()` behavior also uses this representation; the text is diagnostic output, not a serialized identity.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import MISSING

assert repr(MISSING) == "<MISSING>"
assert str(MISSING) == "<MISSING>"
```

<a id="sentinel-method-bool"></a>

## `__bool__(self) -> bool`

Always returns `False`. `not MISSING` is `True`, and conditions take the false branch. This does not make the marker equal to `False`, `None` or zero. A truthiness test cannot distinguish all absent and explicit falsy values; use `is MISSING`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import MISSING

assert bool(MISSING) is False
assert not MISSING
assert ("present" if MISSING else "absent") == "absent"
assert MISSING is not False
assert MISSING != 0
assert MISSING is not None
```

<a id="sentinel-protocol-identity"></a>

## Identity, equality and hashing

The private implementation class defines no equality or hash override. Its instances use ordinary identity equality and object hashing, so the imported marker can be a dictionary key or set member. Importing `MISSING` repeatedly returns the same object. The implementation class does not enforce singleton construction: a new instance made from `type(MISSING)` is a different object with the same representation. Application code should import the exported marker.

```python
# ruff: noqa: FURB171, S101
# Exercise sentinel hashing and singleton-set membership explicitly.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import MISSING
from orionis.support.types.sentinel import MISSING as SAME_MARKER

assert SAME_MARKER is MISSING
assert MISSING == SAME_MARKER
assert {MISSING: "absent"}[SAME_MARKER] == "absent"
assert MISSING in {MISSING}
another = type(MISSING)()
assert another is not MISSING
assert another != MISSING
assert repr(another) == repr(MISSING)
```

<a id="sentinel-protocol-copy-serialization"></a>

## Python copy and serialization

Shallow copy, deep copy and pickle round trips preserve the canonical `MISSING` identity through its copy and reduction hooks. It remains safe to test `is MISSING` after these operations. JSON has no built-in representation for this marker and raises `TypeError`; encode absence explicitly for a JSON boundary.

```python
# ruff: noqa: S101, S301
# Keep executable assertions in the documented reference checks.
# Deserialize only the value serialized by this same trusted reference check.
import copy
import json
import pickle
from orionis.support.types import MISSING

for result in (
    copy.copy(MISSING),
    copy.deepcopy(MISSING),
    pickle.loads(pickle.dumps(MISSING)),
):
    assert result is MISSING
    assert repr(result) == "<MISSING>"
    assert bool(result) is False
try:
    json.dumps({"value": MISSING})
except TypeError:
    pass
else:
    message = "Expected TypeError"
    raise AssertionError(message)
```

The marker defines no other public methods, properties, mapping operations or iteration protocol.

## Optional: inspect a synthetic case with a command

If you want an isolated check, add this complete module only when its path is unused and the application's existing command discovery includes that directory. It uses synthetic data within normal CLI dispatch; installing it is not required to use this helper in a service.

```python title="app/console/commands/helper_sentinel_command.py"
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
"""Distinguish an omitted note from an explicitly empty note."""

from orionis.console.base import BaseCommand
from orionis.support.types import MISSING


def apply_note(
    record: dict[str, str | None], note: object = MISSING,
) -> dict[str, str | None]:
    """Return an updated record while preserving omitted input.

    Parameters
    ----------
    record : dict[str, str | None]
        Original record retained by the caller.
    note : object, optional
        Omitted marker, string or explicit None.

    Returns
    -------
    dict[str, str | None]
        New record with the note changed only when supplied.

    Raises
    ------
    TypeError
        If the supplied note is neither text nor None.
    """
    result = record.copy()
    if note is MISSING:
        return result
    if note is not None and (not isinstance(note, str)):
        message = "A supplied note must be text or None"
        raise TypeError(message)
    result["note"] = note
    return result


class SentinelReportCommand(BaseCommand):
    """Check omitted, explicit null and supplied text values."""

    signature: str = "docs:helper-sentinel"
    description: str = "Check omission-aware record changes."
    timestamps: bool = False

    async def handle(self) -> int:
        """Check omission without conflating it with falsy values.

        Returns
        -------
        int
            Return zero after checking the update rules.
        """
        original = {"note": "Keep"}
        assert apply_note(original) == original
        assert apply_note(original, None) == {"note": None}
        assert apply_note(original, "") == {"note": ""}
        assert original == {"note": "Keep"}
        self.writeLine("omission and explicit null are distinct")
        return 0
```

```shell
uv run orionis docs:helper-sentinel
```

The command checks its own demonstration data and exits with code `0`. Reference snippets are independent operations on local values: they do not replace configuration or load request/database data. The complete test at the end checks the contract through the native runner.

## Check the contract in the application

If you want an automated regression check, add this optional module to the application's existing tests. It needs neither another container nor external connections. Its `apply_note` import comes from the optional demonstration module above; keep that fixture only if you choose to run this test.

```python title="tests/utility_value_docs/test_sentinel.py"
# ruff: noqa: FBT003, PT009, PT027, S301
# Exercise the documented positional boolean arguments explicitly.
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
# Deserialize only the value serialized by this same trusted reference check.
"""Verify the documented sentinel rules through the existing application."""

import copy
import pickle
from orionis.support.types import MISSING
from app.console.commands.helper_sentinel_command import apply_note
from orionis.test import TestCase


class TestSentinelHelper(TestCase):
    """Check ownership and boundary behavior of the helper."""

    def testDocumentedBehavior(self) -> None:
        """Check the helper's documented results and error cases.

        Returns
        -------
        None
            Complete the native assertions without external side effects.
        """
        original = {"note": "Keep"}
        self.assertEqual(apply_note(original), original)
        self.assertEqual(apply_note(original, None), {"note": None})
        self.assertEqual(apply_note(original, ""), {"note": ""})
        with self.assertRaises(TypeError):
            apply_note(original, False)
        self.assertIs(copy.deepcopy(MISSING), MISSING)
        self.assertIs(pickle.loads(pickle.dumps(MISSING)), MISSING)
```

```shell
uv run orionis tests --start-dir tests/utility_value_docs/test_sentinel.py --no-panel --verbosity 1
```
