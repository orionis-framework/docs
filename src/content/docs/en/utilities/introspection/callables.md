---
title: "ReflectionCallable"
description: "Inspect functions and methods: identity, source, signatures, dependencies and wrapper cache."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


`ReflectionCallable` wraps a function without executing it. Use it to build a handler catalog, read arguments or generate diagnostic information. It has ten public methods and five special methods of its own, including its constructor.

## Construction and imports

<a id="reflectioncallable-method-init"></a>

**`__init__(self, fn: Callable) -> None`** takes a required target and returns `None` when initializing the wrapper. Import the class from `orionis.introspection`; its defining module is `orionis.introspection.callables.reflection`.

Accepts Python functions, lambdas and bound methods. It also accepts a callable object with `__code__`, but then reads `__name__`, `__module__` and `__doc__`: those attributes must exist. Implementing `__call__` alone is insufficient. An ordinary class without `__code__`, a builtin function or a callable without `__code__` raises `TypeError`; an object accepted by that filter but lacking the required metadata can raise `AttributeError`.


`Reflection.callable(fn)` constructs the same wrapper type. The component has no global configuration or provider of its own.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(type(reflected).__name__)
```

```python
from orionis.introspection import Reflection, ReflectDependencies
from app.services.introspection_examples import describe_report

wrapped = Reflection.callable(describe_report)
signature = ReflectDependencies(describe_report).callableSignature()
print(wrapped.getName(), signature.getUnresolved())
```

## Identity and documentation

The constructor captures the callable name, module and docstring. `clearCache()` refreshes all three from the target together with clearing its metadata cache.

<a id="reflectioncallable-method-getcallable"></a>

**`getCallable(self) -> Callable`** returns the exact original target, retaining identity and the binding of a bound method.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getCallable())
```

<a id="reflectioncallable-method-getname"></a>

**`getName(self) -> str`** returns the captured `__name__`, not `__qualname__`.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getName())
```

<a id="reflectioncallable-method-getmodulename"></a>

**`getModuleName(self) -> str`** returns `__module__` captured at construction.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getModuleName())
```

<a id="reflectioncallable-method-getmodulewithcallablename"></a>

**`getModuleWithCallableName(self) -> str`** concatenates `module + "." + name`. For methods it does not include the class name or reconstruct a complete import path; do not treat it as a globally unique identifier for every handler.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getModuleWithCallableName())
```

<a id="reflectioncallable-method-getdocstring"></a>

**`getDocstring(self) -> str`** returns the original `__doc__` without normalizing indentation, or `""` if there was no docstring.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getDocstring().strip().splitlines()[0])
```

## File and source code

<a id="reflectioncallable-method-getsourcecode"></a>

**`getSourceCode(self) -> str`** reads `inspect.getsource(fn)` and caches the text, including indentation. Converts a retrieval `OSError` into `AttributeError`, preserving the cause. Other inspection errors can propagate.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getSourceCode().splitlines()[0])
```

<a id="reflectioncallable-method-getfile"></a>

**`getFile(self) -> str`** returns and caches `inspect.getfile(fn)`. This is the path Python associates with the code; the method does not normalize it further or guarantee a synthetic file exists. It propagates inspection errors, such as `TypeError` when a file cannot be determined.

Keep inspected functions in an importable `.py` file, as the shared application module does. Interactive sessions or dynamically generated code may have readable signatures without retrievable source.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getFile())
```

## Python signature and Orionis dependencies

<a id="reflectioncallable-method-getsignature"></a>

**`getSignature(self) -> inspect.Signature`** returns and caches `inspect.signature(fn)`: parameters, types, defaults and return annotation. It does not manually remove parameters from an unbound function; Python applies binding when the target is a bound method. On Python 3.14, an unavailable native deferred annotation causing `NameError` triggers another inspection with `FORWARDREF` format; unknown names remain `ForwardRef` values. Other inspection or annotation evaluation failures can propagate.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getSignature())
```

<a id="reflectioncallable-method-getdependencies"></a>

**`getDependencies(self) -> Signature`** delegates to `ReflectDependencies(fn).callableSignature()` and caches the result. `Signature` here is the Orionis entity, not `inspect.Signature`. It classifies resolved/unresolved arguments and their order; it does not construct services, validate payloads or invoke the target.


Forward references, defaults, schemas, variadic parameters and errors are detailed in [Dependencies and signatures](/en/utilities/introspection/dependencies-and-discovery). Use the [container](/en/application/container/bindings-and-invocation) to execute a service with those arguments.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getDependencies())
```

## Cache protocol and clearing

The wrapper has a cache shared by its calculations and values stored through brackets. `key` arguments address that cache, not function attributes. The special methods add no validation beyond the underlying dictionary.

<a id="reflectioncallable-method-getitem"></a>

**`__getitem__(self, key: str) -> object | None`** returns the stored value or `None` for an absent key; absence does not raise `KeyError`.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectioncallable-method-setitem"></a>

**`__setitem__(self, key: str, value: object) -> None`** stores any value in the wrapper cache. Does not modify the function.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectioncallable-method-contains"></a>

**`__contains__(self, key: str) -> bool`** checks key existence even when its stored value is `None`.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
print("report.count" in reflected)
```

<a id="reflectioncallable-method-delitem"></a>

**`__delitem__(self, key: str) -> None`** removes an entry if present; deleting an absent key is harmless.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
del reflected["report.count"]
print("report.count" in reflected)
```

<a id="reflectioncallable-method-clearcache"></a>

**`clearCache(self) -> None`** clears all local computed/custom entries and invalidates shared dependency signatures and invocation plans. Deferred reads recompute; the target is unchanged. It refreshes the callable name, module and docstring from the target.


Use application keys such as `app.note`. The `source_code`, `file`, `signature` and `dependencies` keys belong to internal calculations: overwriting them can replace a result with an incompatible value. Maps and entities returned by dependency analysis can share references; check their cache rules before modifying them.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
reflected.clearCache()
print("report.count" in reflected)
```

## Integration and dependency injection

There is no implicit target for the container to inspect. Construct `ReflectionCallable(handler)` where the handler is known, or inject an application service that receives it explicitly.


A concrete application service can construct a wrapper for a known handler, as the complete case below does explicitly. To deliberately inject a prepared wrapper, bind that instance with `app.instance(ReflectionCallable, wrapper)`; this binds a particular target and shares its cache according to the binding. `IReflectionCallable` requires an explicit binding if you choose that contract. No native registration determines which function to wrap.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report


def register_report_wrapper(app):
    wrapper = ReflectionCallable(describe_report)
    return app.instance(ReflectionCallable, wrapper)
```

## Complete example inside the existing application

First save the shared `app/services/introspection_examples.py` module shown in [the introduction](/en/utilities/introspection#shared-application-module). It contains the importable classes and functions used by this case. If those names already exist in your project, choose different names and adjust imports; do not overwrite existing code.

```python title="tests/introspection_docs/test_callables.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check callables within the existing application."""

from orionis.test import TestCase
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import ReportService, describe_report


class TestIntrospectionCallables(TestCase):
    """Verify the documented callables workflow."""

    def testBehavior(self) -> None:
        """Check metadata and preserve the state owned by this example.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        reflected = ReflectionCallable(describe_report)
        self.assertIs(reflected.getCallable(), describe_report)
        self.assertEqual(reflected.getModuleName(), describe_report.__module__)
        self.assertIn("def describe_report(", reflected.getSourceCode())
        self.assertTrue(reflected.getFile().endswith("introspection_examples.py"))
        signature = reflected.getSignature()
        self.assertEqual(signature.parameters["limit"].default, 10)
        self.assertIs(
            reflected.getDependencies().getResolved()["service"].type, ReportService,
        )
        reflected["app.note"] = None
        self.assertIn("app.note", reflected)
        self.assertIsNone(reflected["app.note"])
        del reflected["app.note"]
        original = describe_report.__kwdefaults__.copy()
        try:
            describe_report.__kwdefaults__["limit"] = 20
            reflected.clearCache()
            self.assertEqual(reflected.getSignature().parameters["limit"].default, 20)
            self.assertEqual(reflected.getDependencies().ordered["limit"].default, 20)
        finally:
            describe_report.__kwdefaults__ = original
            reflected.clearCache()
        self.assertEqual(reflected.getSignature().parameters["limit"].default, 10)
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_callables.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
