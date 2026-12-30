---
title: "Dependencies and signatures"
description: "ReflectDependencies, Argument and Signature: parameter classification, default values, schemas and metadata for dependency injection."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


`ReflectDependencies` turns the parameters of a constructor, method or callable into `Argument` metadata, grouped in a `Signature`. Use it to analyze handlers, build diagnostics or understand how Orionis prepares an invocation.

Reflection **does not instantiate services, execute the callable or validate its payload**. The `resolved` flag describes a parameter's classification; it does not guarantee that the container can construct its value. For routine injection, see [Application and Container](/en/application/container). File discovery and class loading have their own guide in [Module discovery](/en/utilities/introspection/module-discovery).

## Imports and first inspection

`ReflectDependencies` is exported from `orionis.introspection`. Import the entities and contract from these defining modules:

```text
from orionis.introspection.dependencies.contracts.reflection import IReflectDependencies
from orionis.introspection.dependencies.entities.argument import Argument
from orionis.introspection.dependencies.entities.signature import Signature
```


All these inspections are synchronous, including when the target is an `async def` function: reading its signature neither executes it nor requires `await`.

## Parameter classification

Analysis preserves declaration order and applies these rules in sequence:

| Parameter | Classification and metadata |
|---|---|
| Bound receiver; `*args`; `**kwargs` | The receiver is omitted according to descriptor binding; variadic parameters are omitted. Ordinary parameters called `self` or `cls` remain in the signature. |
| No annotation and no default | `resolved=False`; metadata describes `type(typing.Any)`, not an instance or the `typing.Any` object. |
| Has a default | `resolved=True`; `type`, module and class name come from **`type(default)`**, even when another type was annotated. |
| Type from module `builtins`, without a default | `resolved=False`; for example `int`, `str` or `list[int]`. |
| Other annotation without a default | `resolved=True`; its metadata is preserved. This includes application classes and typing constructs that may not be instantiable. |

`is_keyword_only=True` identifies only parameters declared after `*`. Parameters before `/` and those accepting either position or name are grouped together with `False`; `Argument` preserves no further distinction between them.


For a hypothetical parameter declared as `count: str = 5`, inspection describes the existing integer default; the annotation does not convert `5` to text. In the shared application function, `limit: int = 10` likewise derives its resolved metadata from the default.

### Forward references, generics and schemas

For a string annotation **without a default**, the resolver attempts evaluation in the callable's module globals. If resolving all hints at once fails, it tries each reference separately. It replaces the string only when the result is a class object (`isinstance(result, type)`). It does not have arbitrary local variables from a function that has already returned.

Python 3.14 native deferred annotations are first inspected normally. If an unavailable name raises `NameError`, inspection is retried in `FORWARDREF` format, preserving unknown references rather than failing immediately. Other evaluation failures can propagate. A native `ForwardRef` or a reference that remains a string uses `module_name="typing"`, the annotation text as `class_name`, and `type=str`. It is marked `resolved=True`, although the container will reject it unless an explicit value is supplied. Parameterized aliases and unions receive no special injection selection: an actual `list[int]` stays unresolved because its module is builtin; an actual `int | None` is marked resolved from its metadata, but this does not automatically select an alternative dependency.

`is_schema=True` is set only when the annotation, without a default, is a class derived from `msgspec.Struct`; this includes Orionis schemas. It does not perform validation or inspect field constraints. An annotated parameter with a default follows the default-value branch and keeps `is_schema=False`.


**Return annotations** are not part of `Signature`: this component performs no response inference or conversion.

## ReflectDependencies API

<a id="reflectdependencies-method-init"></a>
### Construction

```text
ReflectDependencies(target: Any | None = None) -> None
```

Stores `target` for later operations without validating or inspecting it yet. It can be a class, instance, function or method depending on the selected operation. The `None` default allows constructing the wrapper, but does not provide a useful callable target.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import ReportService

reflected = ReflectDependencies(ReportService)
print(type(reflected).__name__)
```

<a id="reflectdependencies-method-constructorsignature"></a>
### constructorSignature

```text
constructorSignature(self) -> Signature
```

Inspects `target.__init__` without running the constructor. To describe the shared class without creating an instance, use `ReflectDependencies(ReportService).constructorSignature()`.


Propagates `AttributeError` if `__init__` cannot be retrieved; inspection failures become `ValueError`. A callable may have a generic `__init__` that does not represent its call: use `callableSignature()` for functions.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import ReportService

reflected = ReflectDependencies(ReportService)
print(reflected.constructorSignature())
```

<a id="reflectdependencies-method-methodsignature"></a>
### methodSignature

```text
methodSignature(self, method_name: str) -> Signature
```

Retrieves the attribute with `getattr(target, method_name)` and inspects its signature. A missing name raises **`AttributeError`**, rather than a custom reflection exception. An uninspectable attribute raises `ValueError`; a non-string name may raise `TypeError` in `getattr`.

Descriptor binding removes instance/class receivers regardless of their name, including an ordinary method inspected through its class. Static methods and ordinary functions retain explicit parameters named `self` or `cls`. Variadic `*args` and `**kwargs` are excluded from dependency maps.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import ReportService

reflected = ReflectDependencies(ReportService)
print(reflected.methodSignature("render"))
```

<a id="reflectdependencies-method-callablesignature"></a>
### callableSignature

```text
callableSignature(self) -> Signature
```

Checks `callable(target)` and analyzes the Python call signature. Accepts functions, bound methods, classes and callable objects, including unhashable instances. For a class, the call signature need not be identical to inspecting its `__init__` under every metaclass.


Non-callable targets raise `TypeError`. Unhashable callable objects are inspected without the shared LRU cache. Uninspectable signatures raise `ValueError` with the original cause; `min` is one such builtin. `__wrapped__` and custom `__signature__` follow Python inspection behavior.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

reflected = ReflectDependencies(describe_report)
print(reflected.callableSignature())
```

### Contract and caching

`IReflectDependencies` declares the three operations above as abstract methods. It cannot be instantiated and is not registered as a native service that automatically selects a target. Direct `ReflectDependencies(target)` construction makes the inspected target explicit.

Python signatures and dependency metadata use two **1,024-entry** LRU caches local to the process. Inspecting the same target returns the **same `Signature` object**, even across different wrapper instances. Bound methods use the underlying function and binding mode as the key; those cached methods do not retain their receivers.

`ReflectDependencies` has no public `clearCache()`. Calling `clearCache()` on a callable, class or instance reflection wrapper invalidates shared dependency signatures and invocation plans as well as that wrapper's local metadata. Other wrappers retain their local results until cleared. Clear after deliberate changes to annotations, defaults or signatures; inspection failures are not cached as successes.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

wrapper = Reflection.callable(describe_report)
print(wrapper.getDependencies().getResolved())
wrapper.clearCache()
```

## Argument entity

`Argument` is a `frozen=True`, `slots=True`, `kw_only=True` dataclass. Its nine fields are keyword arguments to the constructor; the first six are required:

```text
Argument(
    *,
    name: str,
    resolved: bool,
    module_name: str,
    class_name: str,
    type: type[Any],
    full_class_path: str,
    is_keyword_only: bool = False,
    is_schema: bool = False,
    default: Any | None = None,
) -> None
```

| Field | Purpose and value |
|---|---|
| <a id="argument-field-name"></a>`name` | Parameter name. Used as the key in all three groups. |
| <a id="argument-field-resolved"></a>`resolved` | Analyzer classification; does not represent a constructed instance. |
| <a id="argument-field-module-name"></a>`module_name` | Module of the type or default value. Unresolved string references use `typing`. |
| <a id="argument-field-class-name"></a>`class_name` | Type name; a pending reference preserves the annotation text. |
| <a id="argument-field-type"></a>`type` | Annotated object or type of the default. The field annotation does not prevent it from holding a typing alias. |
| <a id="argument-field-full-class-path"></a>`full_class_path` | `module_name + "." + class_name`; identifies metadata without importing or loading that path. |
| <a id="argument-field-is-keyword-only"></a>`is_keyword_only` | `False` by default; `True` for parameters that require a keyword. |
| <a id="argument-field-is-schema"></a>`is_schema` | `False` by default; identifies an annotated `msgspec.Struct` class without a default. |
| <a id="argument-field-default"></a>`default` | Defaults to `None` when constructing the entity. Reflection uses the actual default when present, `inspect.Parameter.empty` for annotated non-builtin types without a default, and `None` for unresolved parameters. **`None` alone does not indicate whether a parameter is optional.** |

```python
from orionis.introspection.dependencies.entities.argument import Argument

label = Argument(
    name="label",
    resolved=False,
    module_name="builtins",
    class_name="str",
    type=str,
    full_class_path="builtins.str",
)
print(label.name, label.resolved)
```

<a id="argument-method-post-init"></a>
### Validation and mutability

```text
__post_init__(self) -> None
```

Runs automatically when constructing the entity. Checks that `module_name`, `class_name` and `full_class_path` are strings, raising `TypeError` otherwise. Rejects `type=None` together with `default=None` using `ValueError`. It does not exhaustively validate `name`, flags, correspondence between paths and classes or all typing objects.


The dataclass generates representation and field-based equality; hashing works only if all participating values are hashable. A list default does not become immutable inside an `Argument`. The entity does not inherit `BaseEntity`: it has no `toDict()` or `getFields()` methods of its own.

<a id="argument-generated-protocols"></a>
### Argument copies and generated protocols

`dataclasses.replace()` and `copy.replace()` construct another `Argument` with changed fields and run its validation again. The dataclass generates `__replace__`; because it is frozen and uses slots, it also generates `__getstate__` and `__setstate__` to preserve fields during copying or serialization. These are standard Python protocols, separate from Orionis-implemented methods.

Replacement and `copy.copy()` are shallow: they retain the mutable default. `copy.deepcopy()` copies its contents.


Serialization depends on field values: local classes, non-serializable functions or other defaults may prevent `pickle` from working.

Entity construction validates its own fields independently of callable inspection, using the `TypeError` and `ValueError` rules above. The native case below verifies dependency classification and map copying; it does not serialize entities.


## Signature entity

`Signature` is a frozen dataclass with keyword arguments. It stores three required dictionaries of `Argument` objects:

```text
Signature(
    *,
    resolved: dict[str, Argument],
    unresolved: dict[str, Argument],
    ordered: dict[str, Argument],
) -> None
```

| Field | Contents |
|---|---|
| <a id="signature-field-resolved"></a>`resolved` | Parameters with defaults or annotations classified as non-builtin. |
| <a id="signature-field-unresolved"></a>`unresolved` | Required builtin parameters or those without an annotation/default. |
| <a id="signature-field-ordered"></a>`ordered` | All retained parameters in declaration order. |

Reflection puts the same `Argument` instances in `ordered` and their corresponding group. When constructing `Signature` manually, the developer provides that consistency.

```python
from orionis.introspection.dependencies.entities.signature import Signature
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

source = ReflectDependencies(describe_report).callableSignature()
label = source.ordered["label"]
signature = Signature(resolved={}, unresolved={"label": label}, ordered={"label": label})
print(signature.hasUnresolvedArguments())
```

<a id="signature-generated-protocols"></a>
### Signature copies and generated protocols

Python generates construction, representation, equality, frozen-field protection and `__replace__`. An ordinary `Signature` contains dictionaries, so it is not hashable even though its dataclass generates `__hash__`. `dataclasses.replace()` and `copy.replace()` create another validated entity, but share maps that are not replaced; they do not create an immutable snapshot.

```python
import copy
from dataclasses import replace
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
snapshot = replace(signature, ordered=copy.copy(signature.ordered))
for name, argument in snapshot.ordered.items():
    print(name, argument)
```

<a id="signature-method-post-init"></a>
### Construction validation

```text
__post_init__(self) -> None
```

Checks that each group is a `dict`, raising `TypeError` otherwise. It does not validate individual entry types or consistency between groups. Fields cannot be reassigned, but **the dictionaries remain mutable**. Changing a cached signature affects later inspections of the same target: use the copying methods when you need to edit a map.

### Predicates

<a id="signature-method-hasparameters"></a>
**`hasParameters(self) -> bool`** returns `bool(ordered)`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.hasParameters())
```

<a id="signature-method-noargumentsrequired"></a>
**`noArgumentsRequired(self) -> bool`** returns `not bool(ordered)`. Its name does not mean “all parameters have defaults”: it returns `False` even when every retained parameter is optional.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.noArgumentsRequired())
```

<a id="signature-method-hasunresolvedarguments"></a>
**`hasUnresolvedArguments(self) -> bool`** returns `bool(unresolved)`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.hasUnresolvedArguments())
```

### Accessing parameters

<a id="signature-method-getresolved"></a>
**`getResolved(self) -> dict[str, Argument]`** returns the original `resolved` dictionary without copying.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getResolved())
```

<a id="signature-method-getunresolved"></a>
**`getUnresolved(self) -> dict[str, Argument]`** returns `unresolved` by identity.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getUnresolved())
```

<a id="signature-method-getallordered"></a>
**`getAllOrdered(self) -> dict[str, Argument]`** returns `ordered` by identity, preserving declaration order.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getAllOrdered())
```

<a id="signature-method-getpositionalonly"></a>
**`getPositionalOnly(self) -> dict[str, Argument]`** creates a new map with `is_keyword_only=False`. It includes both strictly positional and positional-or-keyword parameters; it is not equivalent to the `inspect` kind `POSITIONAL_ONLY`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getPositionalOnly())
```

<a id="signature-method-getkeywordonly"></a>
**`getKeywordOnly(self) -> dict[str, Argument]`** creates a new map with `is_keyword_only=True`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getKeywordOnly())
```

### Copies and iteration

<a id="signature-method-todict"></a>
**`toDict(self) -> dict[str, Argument]`** shallow-copies `ordered`. Overrides `BaseEntity.toDict`: it does not recursively serialize `Argument` objects or produce JSON.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.toDict())
```

<a id="signature-method-resolvedtodict"></a>
**`resolvedToDict(self) -> dict[str, Argument]`** shallow-copies `resolved`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.resolvedToDict())
```

<a id="signature-method-unresolvedtodict"></a>
**`unresolvedToDict(self) -> dict[str, Argument]`** shallow-copies `unresolved`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.unresolvedToDict())
```

<a id="signature-method-arguments"></a>
**`arguments(self) -> dict_items[str, Argument]`** returns the live `ordered.items()` view, iterable as `(name, Argument)` pairs in declaration order.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.arguments())
```

<a id="signature-method-getfields"></a>
### Inherited getFields

```text
getFields(self, *, include_dynamic: bool = False) -> list[dict[str, Any]]
```

Inherited from `BaseEntity`. Describes **the dataclass fields of `Signature`**, not the callable's parameters. Each entry contains `name`, `types`, `default` and `metadata`. Use `arguments()` to iterate parameters.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getFields())
```

## Dependency injection

These utilities do not require application startup. `Argument` and `Signature` are data records constructed with explicit values. `ReflectDependencies` needs a target for each inspection; injecting its contract does not automatically provide a target.

A component that needs inspection can receive an application service that constructs the reflector for its selected target. The introductory case invokes the shared `describe_report` function through the current application; the complete case below separately verifies dependency metadata.


Save the complete case below in the indicated [Testing](/en/testing) directory. Inspecting `describe_report` does not execute it; execution is a distinct operation owned by the caller.

### Relationship to actual resolution

The container prepares plans using these `Argument` objects. When invoking a component it uses explicit values first, checks dependency registrations, and constructs services or applies defaults as appropriate. For a schema parameter, its resolution path may read the active HTTP request's payload and validate it; **that reading and validation belong to the container and schema system**, rather than `ReflectDependencies`.

The container's constructor path also resolves some class-local references. A reference that remains pending in this reflector does not necessarily describe the final result of every framework invocation path. Likewise, `resolved=True` does not turn a union or arbitrary typing alias into a constructible service.

See [Schemas and validation](/en/validation) for schema usage in supported contexts, and [Application and Container](/en/application/container) for registration, scopes and component invocation.


## Complete example inside the existing application

First save the shared `app/services/introspection_examples.py` module shown in [the introduction](/en/utilities/introspection#shared-application-module). It contains the importable classes and functions used by this case. If those names already exist in your project, choose different names and adjust imports; do not overwrite existing code.

```python title="tests/introspection_docs/test_dependencies_and_discovery.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check dependencies and discovery within the existing application."""

from orionis.test import TestCase
import inspect
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import (
    ReportService,
    describe_report,
    named_inputs,
)


class TestIntrospectionDependenciesAndDiscovery(TestCase):
    """Verify the documented dependencies and discovery workflow."""

    def testBehavior(self) -> None:
        """Check metadata and preserve the state owned by this example.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        signature = ReflectDependencies(describe_report).callableSignature()
        self.assertEqual(list(signature.getAllOrdered()), ["service", "label", "limit"])
        self.assertEqual(list(signature.getResolved()), ["service", "limit"])
        self.assertEqual(list(signature.getUnresolved()), ["label"])
        self.assertIs(signature.getResolved()["service"].type, ReportService)
        self.assertIs(
            signature.getResolved()["service"].default, inspect.Parameter.empty,
        )
        self.assertEqual(list(signature.getPositionalOnly()), ["service", "label"])
        self.assertEqual(list(signature.getKeywordOnly()), ["limit"])
        self.assertFalse(signature.noArgumentsRequired())
        copy = signature.toDict()
        self.assertIsNot(copy, signature.getAllOrdered())
        bound = ReflectDependencies(ReportService()).methodSignature("render")
        self.assertNotIn("self", bound.ordered)
        self.assertEqual(list(bound.ordered), ["label"])
        ordinary = ReflectDependencies(named_inputs).callableSignature()
        self.assertEqual(list(ordinary.ordered), ["self", "cls"])
        bound_class = ReflectDependencies(ReportService.displayName).callableSignature()
        self.assertTrue(bound_class.noArgumentsRequired())
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_dependencies_and_discovery.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
