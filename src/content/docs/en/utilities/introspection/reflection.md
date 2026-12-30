---
title: "Reflection: classification and selection"
description: "Select wrappers and distinguish Python classes, functions, coroutines, generators, descriptors and objects."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


`Reflection` groups **31 static methods**: five wrapper factories and 26 predicates. It does not automatically analyze an object through `Reflection(obj)`, resolve dependencies or require a booted application.


All arguments below are required and used directly. `object` and `Callable` are signature annotations; `IReflection*` return types are contracts implemented by the concrete wrappers exported by the package.

## Create the appropriate wrapper

<a id="reflection-method-instance"></a>

**`instance[T](instance: T) -> IReflectionInstance[T]`** creates a [ReflectionInstance](/en/utilities/introspection/instances) over an existing object. It does not construct the target. The wrapper rejects classes and instances from `builtins`, `abc` and `__main__` according to its rules.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.instance(ReportService()))
```

<a id="reflection-method-abstract"></a>

**`abstract(abstract: type) -> IReflectionAbstract`** creates a [ReflectionAbstract](/en/utilities/introspection/abstract-classes) for a class recognized as abstract by `inspect.isabstract()`. It does not instantiate the class.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportContract

print(Reflection.abstract(ReportContract))
```

<a id="reflection-method-concrete"></a>

**`concrete(concrete: type) -> IReflectionConcrete`** creates a [ReflectionConcrete](/en/utilities/introspection/concrete-classes), whose constructor validates input with `isConcreteClass()`. It does not create an instance of the reflected service.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.concrete(ReportService))
```

<a id="reflection-method-module"></a>

**`module(module: str) -> IReflectionModule`** creates a [ReflectionModule](/en/utilities/introspection/modules) from an importable name such as `"app.services.catalog"`. It imports the module; it does not accept a file path or a `ModuleType` object.

```python
from orionis.introspection import Reflection

print(Reflection.module("app.services.introspection_examples"))
```

<a id="reflection-method-callable"></a>

**`callable(fn: Callable) -> IReflectionCallable`** creates a [ReflectionCallable](/en/utilities/introspection/callables) over a function, method or lambda accepted by its constructor. It does not execute the function.


Factories do not share a global wrapper registry: each call constructs a wrapper. They propagate the corresponding constructor's errors. See those references for target validation, available members and source retrieval.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

print(Reflection.callable(describe_report))
```

## Functions, methods and objects

Each predicate takes `obj: object` and returns `bool`; it does not call the inspected object.

<a id="reflection-method-isfunction"></a>

**`isFunction(obj: object) -> bool`** uses `inspect.isfunction`. Recognizes Python functions, lambdas and `async def` functions, but not builtin functions.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

print(Reflection.isFunction(describe_report))
```

<a id="reflection-method-ismethod"></a>

**`isMethod(obj: object) -> bool`** uses `inspect.ismethod`. A method bound to an instance differs from the function obtained through its class.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isMethod(ReportService().render))
```

<a id="reflection-method-isbuiltin"></a>

**`isBuiltIn(obj: object) -> bool`** uses `inspect.isbuiltin`: recognizes builtin functions or methods, not every class or instance in the `builtins` module.

```python
from orionis.introspection import Reflection

print(Reflection.isBuiltIn(len))
```

<a id="reflection-method-isroutine"></a>

**`isRoutine(obj: object) -> bool`** uses `inspect.isroutine` for Python or builtin functions and methods. It does not mean “any callable object”.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isRoutine(ReportService.render))
```

<a id="reflection-method-isclass"></a>

**`isClass(obj: object) -> bool`** uses `inspect.isclass`; includes builtin classes such as `int`.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isClass(ReportService))
```

<a id="reflection-method-isinstance"></a>

**`isInstance(obj: object) -> bool`** requires an object that is not a class and whose type does not belong to `builtins` or `abc`. It does not perform the full `ReflectionInstance` validation: an instance of a `__main__` class can return `True` here and still be rejected by that wrapper.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isInstance(ReportService()))
```

## Abstract classes, generics and typing

<a id="reflection-method-isabstract"></a>

**`isAbstract(obj: object) -> bool`** delegates to `inspect.isabstract`; inheriting from `ABC` without outstanding abstract methods does not necessarily make a class abstract.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportContract

print(Reflection.isAbstract(ReportContract))
```

<a id="reflection-method-isconcreteclass"></a>

**`isConcreteClass(obj: object) -> bool`** requires a class with `__init__`. It excludes classes whose module is `builtins`, abstract classes, generics, `Protocol` subclasses, constructs recognized by `isTypingConstruct`, and classes with `ABC` among their **direct** bases.

The filter excludes builtin classes and typing constructs such as `int`, `typing.Any` and `typing.Protocol`. It is a framework classification, not a guarantee that constructing the class without arguments will succeed.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isConcreteClass(ReportService))
```

<a id="reflection-method-isgeneric"></a>

**`isGeneric(obj: object) -> bool`** returns `True` if `typing.get_origin(obj)` is not `None`, the object has `__origin__`, or it is a `TypeVar`. A custom object with `__origin__` also qualifies; a standard generic declaration is not required.

```python
from orionis.introspection import Reflection

print(Reflection.isGeneric(list[str]))
```

<a id="reflection-method-isprotocol"></a>

**`isProtocol(obj: object) -> bool`** requires a class that subclasses `typing.Protocol`, excluding the `Protocol` object itself.

```python
from typing import Protocol

from orionis.introspection import Reflection

class Renderer(Protocol):
    def render(self) -> str: ...


print(Reflection.isProtocol(Renderer))
```

<a id="reflection-method-istypingconstruct"></a>

**`isTypingConstruct(obj: object) -> bool`** recognizes non-function objects whose own module or type module is `typing`, including `Any`, `Literal[...]` and `TypeVar`. Ordinary functions are excluded.

```python
from typing import Any

from orionis.introspection import Reflection

print(Reflection.isTypingConstruct(Any))
```

## Coroutines, awaitables and generators

These checks distinguish **the function** from **its result**. They do not await coroutines or consume generators.

<a id="reflection-method-iscoroutinefunction"></a>

**`isCoroutineFunction(obj: object) -> bool`** delegates to `inspect.iscoroutinefunction`: checks the coroutine function.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isCoroutineFunction(ReportService.refresh))
```

<a id="reflection-method-iscoroutine"></a>

**`isCoroutine(obj: object) -> bool`** delegates to `inspect.iscoroutine`: checks an already-created coroutine object.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

work = ReportService().refresh()
try:
    print(Reflection.isCoroutine(work))
finally:
    work.close()
```

<a id="reflection-method-isawaitable"></a>

**`isAwaitable(obj: object) -> bool`** delegates to `inspect.isawaitable`; an awaitable need not be a native coroutine.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

work = ReportService().refresh()
try:
    print(Reflection.isAwaitable(work))
finally:
    work.close()
```

<a id="reflection-method-isgeneratorfunction"></a>

**`isGeneratorFunction(obj: object) -> bool`** uses `inspect.isgeneratorfunction` for functions that generate through `yield`.

```python
from orionis.introspection import Reflection

def labels():
    yield "daily"


print(Reflection.isGeneratorFunction(labels))
```

<a id="reflection-method-isgenerator"></a>

**`isGenerator(obj: object) -> bool`** uses `inspect.isgenerator` for the created generator object.

```python
from orionis.introspection import Reflection

def labels():
    yield "daily"


print(Reflection.isGenerator(labels()))
```

<a id="reflection-method-isasyncgenfunction"></a>

**`isAsyncGenFunction(obj: object) -> bool`** uses `inspect.isasyncgenfunction` for asynchronous generator functions.

```python
from orionis.introspection import Reflection

async def labels():
    yield "daily"


print(Reflection.isAsyncGenFunction(labels))
```

<a id="reflection-method-isasyncgen"></a>

**`isAsyncGen(obj: object) -> bool`** uses `inspect.isasyncgen` for asynchronous generator objects. An `async def` function containing `yield` is not an ordinary coroutine function.


When creating coroutine objects solely to inspect them, close or execute them correctly. In an application you can analyze the function before invoking it and avoid creating results you will not consume.

```python
from orionis.introspection import Reflection

async def labels():
    yield "daily"


print(Reflection.isAsyncGen(labels()))
```

## Code, modules, frames and tracebacks

<a id="reflection-method-iscode"></a>

**`isCode(obj: object) -> bool`** uses `inspect.iscode` for code objects such as `function.__code__`.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

print(Reflection.isCode(describe_report.__code__))
```

<a id="reflection-method-ismodule"></a>

**`isModule(obj: object) -> bool`** uses `inspect.ismodule`. A module object differs from the string containing its name.

```python
import math

from orionis.introspection import Reflection

print(Reflection.isModule(math))
```

<a id="reflection-method-isframe"></a>

**`isFrame(obj: object) -> bool`** uses `inspect.isframe` for execution frames.

```python
from inspect import currentframe

from orionis.introspection import Reflection

print(Reflection.isFrame(currentframe()))
```

<a id="reflection-method-istraceback"></a>

**`isTraceback(obj: object) -> bool`** uses `inspect.istraceback` for an exception's traceback.

```python
from orionis.introspection import Reflection

try:
    int("draft")
except ValueError as error:
    print(Reflection.isTraceback(error.__traceback__))
```

## Descriptors

These predicates inspect the descriptor obtained through the class, which may differ from the value produced by accessing the attribute on an instance.

<a id="reflection-method-isdatadescriptor"></a>

**`isDataDescriptor(obj: object) -> bool`** uses `inspect.isdatadescriptor`; a Python property is an example.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isDataDescriptor(ReportService.caption))
```

<a id="reflection-method-isgetsetdescriptor"></a>

**`isGetSetDescriptor(obj: object) -> bool`** uses `inspect.isgetsetdescriptor` for interpreter-recognized get/set descriptors.

```python
from orionis.introspection import Reflection

print(Reflection.isGetSetDescriptor(type.__dict__["__dict__"]))
```

<a id="reflection-method-ismemberdescriptor"></a>

**`isMemberDescriptor(obj: object) -> bool`** uses `inspect.ismemberdescriptor`; a `__slots__` attribute is an example in the Orionis runtime.

```python
from orionis.introspection import Reflection

print(Reflection.isMemberDescriptor(type.__dict__["__basicsize__"]))
```

<a id="reflection-method-ismethoddescriptor"></a>

**`isMethodDescriptor(obj: object) -> bool`** uses `inspect.ismethoddescriptor`, such as the `str.upper` descriptor.

```python
from orionis.introspection import Reflection

print(Reflection.isMethodDescriptor(str.upper))
```

## Use through a service

You do not need to inject `Reflection` to call its static methods. An application service can decide what trusted target to inspect.


The introductory native case demonstrates actual container invocation with `ReportService`. Reflection still receives its inspection target explicitly; do not request an unconfigured wrapper through method injection. These utilities have no classification cache or request state; result caches belong to the wrappers and dependency analyzer.


## Complete example inside the existing application

First save the shared `app/services/introspection_examples.py` module shown in [the introduction](/en/utilities/introspection#shared-application-module). It contains the importable classes and functions used by this case. If those names already exist in your project, choose different names and adjust imports; do not overwrite existing code.

```python title="tests/introspection_docs/test_reflection.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check reflection within the existing application."""

from orionis.test import TestCase
from orionis.introspection import Reflection
from app.services.introspection_examples import (
    ReportContract,
    ReportService,
    describe_report,
)


class TestIntrospectionReflection(TestCase):
    """Verify the documented reflection workflow."""

    def testBehavior(self) -> None:
        """Check metadata and preserve the state owned by this example.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        service = ReportService()
        self.assertTrue(Reflection.isAbstract(ReportContract))
        self.assertTrue(Reflection.isConcreteClass(ReportService))
        self.assertTrue(Reflection.isInstance(service))
        self.assertTrue(Reflection.isFunction(describe_report))
        self.assertTrue(Reflection.isCoroutineFunction(ReportService.refresh))
        self.assertTrue(Reflection.isMethod(service.render))
        self.assertTrue(Reflection.isDataDescriptor(ReportService.caption))
        self.assertIs(Reflection.abstract(ReportContract).getClass(), ReportContract)
        self.assertIs(Reflection.concrete(ReportService).getClass(), ReportService)
        self.assertIs(Reflection.instance(service).getInstance(), service)
        self.assertIs(
            Reflection.callable(describe_report).getCallable(), describe_report,
        )
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_reflection.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
