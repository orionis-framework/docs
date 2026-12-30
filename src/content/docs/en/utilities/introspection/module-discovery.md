---
title: "ModuleInspector"
description: "Discover modules, inspect imports, load classes and locate frozen dataclasses."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


`ModuleInspector` provides four operations to discover modules, filter files by imports, and retrieve classes or dataclasses from importable modules. Call each operation directly on the class; no inspector instance is needed. Orionis uses these operations when discovering application configuration and components.

```text
from orionis.introspection import ModuleInspector
```

## Choose an operation

| Operation | Input | Does it execute module code? | Result |
| --- | --- | --- | --- |
| `discoverModules` | `Path` directories. | No. | Module names in `set[str]`. |
| `fileImportsAny` | A `Path` file and import names. | No; it analyzes the AST. | `bool`. |
| `loadClass` | Module and class name, or metadata. | It can execute code when importing. | The class (`type`), without constructing it. |
| `discoverFrozenDataclasses` | Module names. | It can execute code when importing. | Tuples of file, module, name and class. |

Discovering a file does not establish that its module is importable. Loading depends on the process `sys.path` and the files’ actual dependencies.

## Discover files without importing them

<a id="moduleinspector-method-discovermodules"></a>

### `discoverModules`

```text
@staticmethod
def discoverModules(base_path: Path, target_path: Path) -> set[str]: ...
```

`base_path` and `target_path` are required `Path` arguments. Resolve both paths and recursively traverse `target_path`; it must be inside `base_path`, otherwise `ValueError` is raised. Convert files with the exact `.py` suffix into dotted names relative to the base. Return `set[str]`, without guaranteed order.

This does not import files or validate that directory names are Python identifiers. A missing directory yields an empty set. Package initializers are normalized to their package names; an initializer at the base root does not add an empty name. An initializer is not required in every directory.

Skip directories named `__pycache__` or `site-packages`, case-insensitively. Also skip `.env`, `.venv`, `env` and `venv` when they contain `pyvenv.cfg`; a normal `env` directory is still traversed. The same check applies to directories leading from the base to the target. Merely containing the word `env` does not exclude a directory.

```python
from pathlib import Path

from orionis.introspection import ModuleInspector

print(ModuleInspector.discoverModules(Path.cwd(), Path("app/services")))
```

## Filter imports using the AST

<a id="moduleinspector-method-fileimportsany"></a>

### `fileImportsAny`

```text
@staticmethod
def fileImportsAny(file_path: Path, target_modules: set[str], *, allow_empty: bool=False) -> bool: ...
```

`file_path: Path` and `target_modules: set[str]` are required; `allow_empty=False` is keyword-only. Return `True` when an `import x` node has an exact name from the set, or a `from x import ...` node has that exact module. Aliases do not change matching. `import app.services.worker` does not match the prefix `app.services`.

The AST walk includes imports inside functions, conditions and `TYPE_CHECKING` blocks: finding them does not establish that they execute. Dynamic `importlib` calls are not inspected, and relative imports are not resolved against their package; the AST `module` text is compared.

Returns `False` for an empty target set, a missing/non-file path, syntax errors or undecodable source. Python encoding cookies and UTF-8 BOMs are supported. With nonempty target modules, `allow_empty=True` accepts whitespace-only files; comments alone do not count. Other read errors, such as permission failures, propagate.

```python
import math
from pathlib import Path

from orionis.introspection import ModuleInspector

print(ModuleInspector.fileImportsAny(Path("app/services/introspection_examples.py"), {"math"}))
```

## Load a class

<a id="moduleinspector-method-loadclass"></a>

### `loadClass`

```text
@classmethod
def loadClass(cls: type, module_path: str | None=None, class_name: str | None=None, *, metadata: dict[str, str] | None=None) -> type: ...
```

This is a class method. Return the `type` object without calling its constructor. Two forms are supported:

- `module_path` and `class_name`: explicit names, each defaulting to `None` in the signature. Provide both for a valid load.
- Keyword-only `metadata`, with `"module"` and `"class"` keys: used only when both explicit arguments are `None`. A nonempty `dict` or `MappingProxyType` is accepted. This does not fill in a missing explicit argument or combine the formats.

Consults `sys.modules` and imports the module if needed, then reads its current class attribute. Imported class aliases are valid. It does not instantiate the class.

An unknown module raises `ImportError`; an absent name raises `AttributeError`; a non-class value raises `TypeError`. Incomplete metadata or incorrect argument types can trigger import or `getattr` errors; there is no additional validator normalizing every case into one exception. Import-time exceptions other than `ImportError` propagate.

There is no separate retained class cache: replacing the class in the module is visible on the next call. Python's module import cache still applies; the method does not automatically reload source files.

```python
from orionis.introspection import ModuleInspector

print(ModuleInspector.loadClass("app.services.introspection_examples", "ReportService"))
```

## Discover frozen dataclasses

<a id="moduleinspector-method-discoverfrozendataclasses"></a>

### `discoverFrozenDataclasses`

```text
@staticmethod
def discoverFrozenDataclasses(modules: set[str]) -> set[tuple[str, str, str, type[Any]]]: ...
```

`modules: set[str]` is required. Import each module and inspect its namespace for classes whose `__module__` matches that module and whose **own** `__dict__` contains `__dataclass_params__` with `frozen=True`. Reexported dataclasses, mutable dataclasses and subclasses that merely inherit metadata without being decorated again are excluded.

Return a set of `(file_stem, module_path, attribute_name, class_type)` tuples. `file_stem` is the file name without its extension; a module without `__file__` uses `"unknown"`. The third item is the module attribute name, which can be an alias for the same class. Instances are not constructed and ordering is not guaranteed. Empty input returns an empty set.

Any exception during a module’s import or inspection is wrapped in `RuntimeError`, preserving its cause; the operation does not silently continue with the remaining modules.

```python
from orionis.introspection import ModuleInspector

print(ModuleInspector.discoverFrozenDataclasses({"app.services.introspection_examples"}))
```

## Complete example: discover and load a plugin

The complete native case below demonstrates the stages used to inspect an application plugin: find the shared module under the existing application's services directory, inspect its imports through AST, load `ReportService` by trusted metadata and discover the frozen `ReportOptions` dataclass. A separate temporary Python file raises an error if executed: file discovery and AST inspection succeed without importing it. The case does not modify `sys.path` or import that temporary file.


In a real project, the application root must already be importable. Explicitly sort sets with `sorted()` if you need reproducible registration; the utility does not assign plugin priority. A class returned by `loadClass()` still needs registration or construction according to the application’s contract.

## Access and dependency injection

`ModuleInspector` needs no construction data: its methods are static or class methods. It can be a concrete parameter of a container-resolved component, but Python’s import cache remains process-wide. Direct use is usually sufficient for initialization work. There is no exported `IModuleInspector` interface or mechanism for injecting module names.


[Inspect an imported module](/en/utilities/introspection/modules) · [Application and container](/en/application).


## Complete example inside the existing application

First save the shared `app/services/introspection_examples.py` module shown in [the introduction](/en/utilities/introspection#shared-application-module). It contains the importable classes and functions used by this case. If those names already exist in your project, choose different names and adjust imports; do not overwrite existing code.

```python title="tests/introspection_docs/test_module_discovery.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check module discovery within the existing application."""

from orionis.test import TestCase
from pathlib import Path
from tempfile import TemporaryDirectory
from types import MappingProxyType
from orionis.foundation.contracts.application import IApplication
from orionis.introspection import ModuleInspector
from app.services.introspection_examples import ReportOptions, ReportService


class TestIntrospectionModuleDiscovery(TestCase):
    """Verify the documented module discovery workflow."""

    def testBehavior(self, app: IApplication) -> None:
        """Check metadata and preserve the state owned by this example.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native test runner.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        name = "app.services.introspection_examples"
        source = app.basePath / "app/services/introspection_examples.py"
        candidates = ModuleInspector.discoverModules(app.basePath, source.parent)
        self.assertIn(name, candidates)
        self.assertTrue(ModuleInspector.fileImportsAny(source, {"dataclasses"}))
        self.assertFalse(
            ModuleInspector.fileImportsAny(source, {"dataclasses.dataclass"}),
        )
        metadata = MappingProxyType({"module": name, "class": "ReportService"})
        self.assertIs(ModuleInspector.loadClass(metadata=metadata), ReportService)
        expected = ("introspection_examples", name, "ReportOptions", ReportOptions)
        self.assertIn(expected, ModuleInspector.discoverFrozenDataclasses({name}))
        with TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "plugins"
            target.mkdir()
            file = target / "candidate.py"
            file.write_text(
                "raise RuntimeError('must not execute')\n", encoding="utf-8",
            )
            self.assertEqual(
                ModuleInspector.discoverModules(root, target), {"plugins.candidate"},
            )
            self.assertFalse(ModuleInspector.fileImportsAny(file, {"dataclasses"}))
            self.assertEqual(
                ModuleInspector.discoverModules(root, root / "absent"), set(),
            )
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_module_discovery.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
