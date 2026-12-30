---
title: "ReflectionModule"
description: "Inspect classes, constants, functions and imports in Python modules."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


`ReflectionModule` imports a Python module and classifies the objects in its namespace: classes, constants, functions and imported modules. Use it to inspect extensions or build a catalog of loaded components. Unlike `ModuleInspector` file analysis, construction **can execute module code** through Python’s normal import system.

## Quick start


## Example module

The complete case below uses the trusted shared application module and restores its temporary module attribute.


<a id="reflectionmodule-method-init"></a>

### `__init__`

```text
def __init__(self, module: str) -> None: ...
```

`module` is a required string containing an importable name, not a file path or module object. An empty string, whitespace-only string or another type raises `TypeError`. Any exception raised during import is wrapped in `TypeError`, preserving its original cause. This does not reload a module already present in `sys.modules`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(type(reflected).__name__)
```

<a id="reflectionmodule-method-getmodule"></a>

### `getModule`

```text
def getModule(self) -> object: ...
```

Take no arguments. Return the imported module object (`object` in the signature), shared with other consumers of that module.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getModule())
```

## Classes and class aliases

Any namespace value satisfying `isinstance(value, type)` is a class. Imported classes are included: `value.__module__` need not match the inspected module. Keys are variable names or aliases in that module; they need not equal `Class.__name__`.

<a id="reflectionmodule-method-getclasses"></a>

### `getClasses`

```text
def getClasses(self) -> dict: ...
```

With no arguments, return a `dict` of all classes and aliases, including names beginning with `_`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getClasses())
```

<a id="reflectionmodule-method-getpublicclasses"></a>

### `getPublicClasses`

```text
def getPublicClasses(self) -> dict: ...
```

With no arguments, return a `dict` whose names do not start with `_`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPublicClasses())
```

<a id="reflectionmodule-method-getprotectedclasses"></a>

### `getProtectedClasses`

```text
def getProtectedClasses(self) -> dict: ...
```

With no arguments, return a `dict` whose names start with `_`, but not `__`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getProtectedClasses())
```

<a id="reflectionmodule-method-getprivateclasses"></a>

### `getPrivateClasses`

```text
def getPrivateClasses(self) -> dict: ...
```

With no arguments, return a `dict` whose names start with `__` and do not end with `__`. These are module names, without class name mangling.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateClasses())
```

<a id="reflectionmodule-method-hasclass"></a>

### `hasClass`

```text
def hasClass(self, class_name: str) -> bool: ...
```

`class_name` is required. Return `bool` indicating whether that name is in `getClasses()`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.hasClass("ReportService"))
```

<a id="reflectionmodule-method-getclass"></a>

### `getClass`

```text
def getClass(self, class_name: str) -> type | None: ...
```

`class_name` is required. Return the class object, or `None` when absent. This does not construct an instance.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getClass("ReportService"))
```

## Constants

Any name satisfying `str.isupper()` whose value is not callable is classified as a constant. This does not check `Final` or enforce immutability. Methods return actual values, not copies; a constant can contain a list or another mutable object.

<a id="reflectionmodule-method-getconstant"></a>

### `getConstant`

```text
def getConstant(self, constant_name: str) -> object | None: ...
```

`constant_name` is required. Return its value (`object`), or `None` when absent; a constant set to `None` yields the same result.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getConstant("PUBLIC_LIMIT"))
```

<a id="reflectionmodule-method-getconstants"></a>

### `getConstants`

```text
def getConstants(self) -> dict: ...
```

With no arguments, return a `dict` of all recognized constants, including names beginning with underscores.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getConstants())
```

<a id="reflectionmodule-method-getpublicconstants"></a>

### `getPublicConstants`

```text
def getPublicConstants(self) -> dict: ...
```

With no arguments, return a `dict` of constants without an `_` prefix.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPublicConstants())
```

<a id="reflectionmodule-method-getprotectedconstants"></a>

### `getProtectedConstants`

```text
def getProtectedConstants(self) -> dict: ...
```

With no arguments, return a `dict` of constants starting with `_`, but not `__`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getProtectedConstants())
```

<a id="reflectionmodule-method-getprivateconstants"></a>

### `getPrivateConstants`

```text
def getPrivateConstants(self) -> dict: ...
```

With no arguments, return a `dict` of constants starting with `__` but not ending with `__`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateConstants())
```

## Sync and async functions

Filters include only `types.FunctionType` instances: locally defined or imported Python functions. Classes, bound methods, callable objects and built-in functions are excluded. Async classification uses `inspect.iscoroutinefunction`; it does not execute functions or inspect their potential return values. An async generator is not a coroutine function and remains in the sync filter.

All these methods take no arguments and return a `dict` mapping names to functions. To run an async function, invoke it and await its result in your asynchronous flow.

<a id="reflectionmodule-method-getfunctions"></a>

### `getFunctions`

```text
def getFunctions(self) -> dict: ...
```

Return all Python functions, of every visibility.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getFunctions())
```

<a id="reflectionmodule-method-getpublicfunctions"></a>

`getPublicFunctions(self) -> dict` — Return public functions, both sync and async.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPublicFunctions())
```

<a id="reflectionmodule-method-getpublicsyncfunctions"></a>

`getPublicSyncFunctions(self) -> dict` — Return public functions that are synchronous.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPublicSyncFunctions())
```

<a id="reflectionmodule-method-getpublicasyncfunctions"></a>

`getPublicAsyncFunctions(self) -> dict` — Return public functions that are asynchronous.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPublicAsyncFunctions())
```

<a id="reflectionmodule-method-getprotectedfunctions"></a>

`getProtectedFunctions(self) -> dict` — Return protected functions, both sync and async.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getProtectedFunctions())
```

<a id="reflectionmodule-method-getprotectedsyncfunctions"></a>

`getProtectedSyncFunctions(self) -> dict` — Return protected functions that are synchronous.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getProtectedSyncFunctions())
```

<a id="reflectionmodule-method-getprotectedasyncfunctions"></a>

`getProtectedAsyncFunctions(self) -> dict` — Return protected functions that are asynchronous.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getProtectedAsyncFunctions())
```

<a id="reflectionmodule-method-getprivatefunctions"></a>

`getPrivateFunctions(self) -> dict` — Return private functions, both sync and async.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateFunctions())
```

<a id="reflectionmodule-method-getprivatesyncfunctions"></a>

`getPrivateSyncFunctions(self) -> dict` — Return private functions that are synchronous.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateSyncFunctions())
```

<a id="reflectionmodule-method-getprivateasyncfunctions"></a>

`getPrivateAsyncFunctions(self) -> dict` — Return private functions that are asynchronous.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateAsyncFunctions())
```

## Imports and source code

<a id="reflectionmodule-method-getimports"></a>

### `getImports`

```text
def getImports(self) -> dict: ...
```

With no arguments, return a `dict` of names whose values are `ModuleType` objects. `import math` appears as `math`; `from pathlib import Path` is not a module-object import, although `Path` appears among classes. This does not analyze file statements.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getImports())
```

<a id="reflectionmodule-method-getfile"></a>

### `getFile`

```text
def getFile(self) -> str: ...
```

With no arguments, return `str` using `inspect.getfile` and memoize the path. `TypeError` propagates for modules without an inspectable file, such as some built-in or dynamically created modules.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getFile())
```

<a id="reflectionmodule-method-getsourcecode"></a>

### `getSourceCode`

```text
def getSourceCode(self) -> str: ...
```

With no arguments, open `getFile()` as UTF-8, return the complete contents (`str`) and memoize them. File, decoding and inspection errors are wrapped in `ValueError`, preserving the cause.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getSourceCode().splitlines()[0])
```

## Change the namespace

These operations modify the module object in memory for all its consumers. They do not edit the Python file or update references already imported into another module. Use them when an extension needs to register or remove a class alias during initialization.

<a id="reflectionmodule-method-setclass"></a>

### `setClass`

```text
def setClass(self, class_name: str, cls: type) -> bool: ...
```

Requires a class (`TypeError` otherwise) and a valid non-keyword identifier (`ValueError` otherwise). Assigns or replaces the module alias, clears all local cached categories and returns `True`.

```python
from orionis.introspection import ReflectionModule
from app.services.introspection_examples import ReportService

reflected = ReflectionModule("app.services.introspection_examples")
reflected.setClass("PreviewReport", ReportService)
try:
    print(reflected.getClass("PreviewReport"))
finally:
    reflected.removeClass("PreviewReport")
```

<a id="reflectionmodule-method-removeclass"></a>

### `removeClass`

```text
def removeClass(self, class_name: str) -> bool: ...
```

Deletes an existing class alias, clears all local cached categories and returns `True`. Names absent from `getClasses()` raise `ValueError`.

```python
from orionis.introspection import ReflectionModule
from app.services.introspection_examples import ReportService

reflected = ReflectionModule("app.services.introspection_examples")
reflected.setClass("PreviewReport", ReportService)
try:
    print(reflected.getClass("PreviewReport"))
finally:
    reflected.removeClass("PreviewReport")
```

## Wrapper cache

Result dictionaries are memoized and returned by reference. Do not modify them as if they were independent copies. Each wrapper owns its cache; external module changes do not invalidate it. The dictionary protocol operates on this cache, not on module attributes. No files are written.

<a id="reflectionmodule-method-clearcache"></a>

### `clearCache`

```text
def clearCache(self) -> None: ...
```

Removes all local cached results and returns `None`. This does not reload the module or clear Python's import cache.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
reflected["report.count"] = 3
reflected.clearCache()
print("report.count" in reflected)
```

<a id="reflectionmodule-method-setitem"></a>

### `__setitem__`

```text
def __setitem__(self, key: str, value: object) -> None: ...
```

Store `value` under `key: str` and return `None`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectionmodule-method-getitem"></a>

### `__getitem__`

```text
def __getitem__(self, key: str) -> object | None: ...
```

Look up `key: str` and return the value or `None`; this does not raise `KeyError`.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectionmodule-method-contains"></a>

### `__contains__`

```text
def __contains__(self, key: str) -> bool: ...
```

Return whether `key: str` is present in the cache.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
reflected["report.count"] = 3
print("report.count" in reflected)
```

<a id="reflectionmodule-method-delitem"></a>

### `__delitem__`

```text
def __delitem__(self, key: str) -> None: ...
```

Remove `key: str` if present; return `None` and do not fail for an absent key.


Avoid writing internal keys such as `classes` or `functions`: they directly control wrapper reads.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
reflected["report.count"] = 3
del reflected["report.count"]
print("report.count" in reflected)
```

## Use from injected components

The target module is application data. Encapsulate wrapper construction in a service and inject that service through Orionis. Do not register a generic `ReflectionModule` instance without a module name; reflection itself does not automatically register plugins.


The wrapper contract is `IReflectionModule`, importable from `orionis.introspection.modules.contracts.reflection`. To inject that contract, explicitly register an instance or factory constructing the wrapper for the chosen module name.

[Discover modules and load classes](/en/utilities/introspection/module-discovery).


## Complete example inside the existing application

First save the shared `app/services/introspection_examples.py` module shown in [the introduction](/en/utilities/introspection#shared-application-module). It contains the importable classes and functions used by this case. If those names already exist in your project, choose different names and adjust imports; do not overwrite existing code.

```python title="tests/introspection_docs/test_modules.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check modules within the existing application."""

from orionis.test import TestCase
from orionis.introspection import ReflectionModule
from app.services.introspection_examples import ReportService


class TestIntrospectionModules(TestCase):
    """Verify the documented modules workflow."""

    def testBehavior(self) -> None:
        """Check metadata and preserve the state owned by this example.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        reflected = ReflectionModule("app.services.introspection_examples")
        self.assertIs(reflected.getClass("ReportService"), ReportService)
        self.assertEqual(reflected.getConstant("PUBLIC_LIMIT"), 10)
        self.assertIn("math", reflected.getImports())
        self.assertIn("describe_report", reflected.getPublicSyncFunctions())
        self.assertIn("ReportOptions", reflected.getClasses())
        self.assertIn("class ReportService", reflected.getSourceCode())
        self.assertIsNone(reflected.getClass("Missing"))
        try:
            self.assertTrue(reflected.setClass("TemporaryReport", ReportService))
            self.assertIs(reflected.getClass("TemporaryReport"), ReportService)
        finally:
            if reflected.hasClass("TemporaryReport"):
                reflected.removeClass("TemporaryReport")
        self.assertIsNone(reflected.getClass("TemporaryReport"))
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_modules.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
