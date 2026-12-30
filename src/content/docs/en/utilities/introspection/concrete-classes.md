---
title: "ReflectionConcrete"
description: "Inspect, classify, analyze signatures and modify concrete classes."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


`ReflectionConcrete` inspects a class **without creating an instance**. Use it to build action catalogs, verify conventions and inspect signatures for development tools. It can also mutate data and remove methods on the original class.

The complete native case at the end uses the importable shared module. Source retrieval needs a real file; an interactive class may have no retrievable source.

## Construction and example class

<a id="reflectionconcrete-method-init"></a>

```text
__init__(self, concrete: type) -> None
```

Required `concrete` must satisfy `Reflection.isConcreteClass()`. It rejects instances, non-class callables, abstract classes and the other categories excluded by that predicate. Being non-abstract is not sufficient: a class inheriting directly from `ABC` is also rejected. Builtin classes, including `int`, are rejected; their presence in Python does not make them eligible application classes.


Import from `orionis.introspection`; the direct `orionis.introspection.concretes.reflection` path is also available. Query methods are synchronous even when inspected members are `async`.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(type(reflected).__name__)
```

## Classification rules

The scan traverses **only `Class.__dict__`**, not the MRO. Collection getters exclude inherited members; use `getBaseClasses()` to visit bases explicitly. A field created as `self.field` is not class data, and an annotation without a value is absent from attributes.

Classification distinguishes data, `property`, `staticmethod`, `classmethod` and other callables. It does not require every callable to be a conventional instance function. Async detection uses `inspect.iscoroutinefunction()` without execution: an async generator or a synchronous function returning an awaitable is not automatically classified as a coroutine function.

Public names do not start with `_`; protected names use `_`; private names are recognized through the class mangling prefix and exposed as `__name`. Dunder names also end in `__` and are queried separately. Normalization follows the prefix Python generates after removing leading underscores from the class name.

Use private names as written in source (`"__tag"`), rather than `"_ReportService__tag"`. Classification compares prefixes; it is not access control and does not prevent private member access.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isConcreteClass(ReportService))
```

## Identity, documentation and source

<a id="reflectionconcrete-method-getclass"></a>

**`getClass`**

```text
getClass(self) -> type
```

Returns the original class object (`type`) without constructing it.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getClass())
```

<a id="reflectionconcrete-method-getclassname"></a>

**`getClassName`**

```text
getClassName(self) -> str
```

Returns the class `__name__` as `str`, without enclosing scopes. `clearCache()` refreshes it after a rename.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getClassName())
```

<a id="reflectionconcrete-method-getmodulename"></a>

**`getModuleName`**

```text
getModuleName(self) -> str
```

Returns the module name declared by the class as `str`.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getModuleName())
```

<a id="reflectionconcrete-method-getmodulewithclassname"></a>

**`getModuleWithClassName`**

```text
getModuleWithClassName(self) -> str
```

Returns `module.ClassName` as `str`, using the class name captured at construction and the module read when computing this cached result. It does not add the enclosing scopes of a nested class.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getModuleWithClassName())
```

<a id="reflectionconcrete-method-getdocstring"></a>

**`getDocstring`**

```text
getDocstring(self) -> str | None
```

Returns `__doc__` or `None`; it neither cleans the text nor inherits another class docstring.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getDocstring().strip().splitlines()[0])
```

<a id="reflectionconcrete-method-getbaseclasses"></a>

**`getBaseClasses`**

```text
getBaseClasses(self) -> list[type]
```

Returns a list of direct base classes (`type`); it does not traverse the complete MRO.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getBaseClasses())
```

<a id="reflectionconcrete-method-getsourcecode"></a>

**`getSourceCode`**

```text
getSourceCode(self, method: str | None = None) -> str | None
```

Without `method` (default `None`), returns the class source. With an own method name, returns that method source; private names are supported. Returns `None` for a missing method, a dunder method (excluded from `hasMethod()`), or `TypeError`/`OSError` from `inspect.getsource()`. It does not execute the method.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getSourceCode().splitlines()[0])
```

<a id="reflectionconcrete-method-getfile"></a>

**`getFile`**

```text
getFile(self) -> str
```

Returns the class file path as `str`. It converts a `TypeError` from `inspect.getfile()` into `ValueError`; it does not guarantee the file still exists.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getFile())
```

<a id="reflectionconcrete-method-getannotations"></a>

**`getAnnotations`**

```text
getAnnotations(self) -> dict[str, object]
```

Returns a `dict` of class annotations, including fields annotated without a value. It removes the class prefix from private names and does not inspect method annotations.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getAnnotations())
```

## Class data

<a id="reflectionconcrete-method-hasattribute"></a>

**`hasAttribute`**

```text
hasAttribute(self, attribute: str) -> bool
```

`attribute` is the required name of a class data attribute. Returns `bool`; methods, properties, inherited members and values only created by the constructor are excluded.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.hasAttribute("category"))
```

<a id="reflectionconcrete-method-getattribute"></a>

**`getAttribute`**

```text
getAttribute(self, name: str, default: Any = None) -> Any
```

Required `name` defaults missing values to `default=None`. Classified own data is preferred, with `getattr(Class, name, default)` as fallback: inherited members, methods or descriptors may be returned even when `hasAttribute()` is `False`. A classified cache hit returns its stored value directly. The fallback is evaluated only when that name is absent; a custom descriptor reached through it can cause effects or raise exceptions.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getAttribute("category"))
```

<a id="reflectionconcrete-method-getattributes"></a>

**`getAttributes`**

```text
getAttributes(self) -> dict
```

Returns a `dict` combining public, protected, normalized private and non-excluded dunder data, in that order. Instance fields and annotations without a value are excluded.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getAttributes())
```

<a id="reflectionconcrete-method-getpublicattributes"></a>

**`getPublicAttributes`**

```text
getPublicAttributes(self) -> dict
```

Returns a `dict` of data whose names do not begin with `_`.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicAttributes())
```

<a id="reflectionconcrete-method-getprotectedattributes"></a>

**`getProtectedAttributes`**

```text
getProtectedAttributes(self) -> dict
```

Returns a `dict` of data starting with `_` that are neither private nor dunder.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedAttributes())
```

<a id="reflectionconcrete-method-getprivateattributes"></a>

**`getPrivateAttributes`**

```text
getPrivateAttributes(self) -> dict
```

Returns a `dict` of private data. Keys retain `__` while omitting the class prefix introduced by Python.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateAttributes())
```

<a id="reflectionconcrete-method-getdunderattributes"></a>

**`getDunderAttributes`**

```text
getDunderAttributes(self) -> dict
```

Returns a `dict` of custom `__name__` data. The implementation excludes Python metadata such as `__dict__`, `__module__`, `__doc__` and `__annotations__`.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getDunderAttributes())
```

<a id="reflectionconcrete-method-getmagicattributes"></a>

**`getMagicAttributes`**

```text
getMagicAttributes(self) -> dict
```

Alias of `getDunderAttributes()`; returns the same cached dictionary.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getMagicAttributes())
```

<a id="reflectionconcrete-method-setattribute"></a>

**`setAttribute`**

```text
setAttribute(self, name: str, value: object) -> bool
```

`name` must be a valid Python identifier that is not a keyword (otherwise `ValueError`). Required `value` must not be callable (`TypeError`). Mutates the original class and returns `True`; private `__names` are supported. It neither validates annotations nor updates `__abstractmethods__`.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected.setAttribute("draft", True)
try:
    print(reflected.getAttribute("draft"))
finally:
    reflected.removeAttribute("draft")
```

<a id="reflectionconcrete-method-removeattribute"></a>

**`removeAttribute`**

```text
removeAttribute(self, name: str) -> bool
```

`name` identifies an own data attribute, using its original name when private. Removes the actual attribute and returns `True`. Raises `ValueError` when absent from the data classification; metaclass restrictions may propagate.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected.setAttribute("draft", True)
try:
    print(reflected.getAttribute("draft"))
finally:
    reflected.removeAttribute("draft")
```

## Instance methods

<a id="reflectionconcrete-method-getmethods"></a>

**`getMethods`**

```text
getMethods(self) -> list[str]
```

Returns `list[str]`: instance, class and static methods, each category ordered by public, protected and private visibility. Properties and dunder methods are excluded; names are not alphabetically sorted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getMethods())
```

<a id="reflectionconcrete-method-getpublicmethods"></a>

**`getPublicMethods`**

```text
getPublicMethods(self) -> list[str]
```

Returns `list[str]` of public instance methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicMethods())
```

<a id="reflectionconcrete-method-getpublicsyncmethods"></a>

**`getPublicSyncMethods`**

```text
getPublicSyncMethods(self) -> list[str]
```

Returns `list[str]` of public instance methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicSyncMethods())
```

<a id="reflectionconcrete-method-getpublicasyncmethods"></a>

**`getPublicAsyncMethods`**

```text
getPublicAsyncMethods(self) -> list[str]
```

Returns `list[str]` of public instance methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicAsyncMethods())
```

<a id="reflectionconcrete-method-getprotectedmethods"></a>

**`getProtectedMethods`**

```text
getProtectedMethods(self) -> list[str]
```

Returns `list[str]` of protected instance methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedMethods())
```

<a id="reflectionconcrete-method-getprotectedsyncmethods"></a>

**`getProtectedSyncMethods`**

```text
getProtectedSyncMethods(self) -> list[str]
```

Returns `list[str]` of protected instance methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedSyncMethods())
```

<a id="reflectionconcrete-method-getprotectedasyncmethods"></a>

**`getProtectedAsyncMethods`**

```text
getProtectedAsyncMethods(self) -> list[str]
```

Returns `list[str]` of protected instance methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedAsyncMethods())
```

<a id="reflectionconcrete-method-getprivatemethods"></a>

**`getPrivateMethods`**

```text
getPrivateMethods(self) -> list[str]
```

Returns `list[str]` of private instance methods, including synchronous and asynchronous functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateMethods())
```

<a id="reflectionconcrete-method-getprivatesyncmethods"></a>

**`getPrivateSyncMethods`**

```text
getPrivateSyncMethods(self) -> list[str]
```

Returns `list[str]` of private instance methods that are not coroutine functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateSyncMethods())
```

<a id="reflectionconcrete-method-getprivateasyncmethods"></a>

**`getPrivateAsyncMethods`**

```text
getPrivateAsyncMethods(self) -> list[str]
```

Returns `list[str]` of private instance methods recognized by `inspect.iscoroutinefunction()`. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateAsyncMethods())
```

## Class methods

<a id="reflectionconcrete-method-getpublicclassmethods"></a>

**`getPublicClassMethods`**

```text
getPublicClassMethods(self) -> list[str]
```

Returns `list[str]` of public class (`@classmethod`) methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicClassMethods())
```

<a id="reflectionconcrete-method-getpublicclasssyncmethods"></a>

**`getPublicClassSyncMethods`**

```text
getPublicClassSyncMethods(self) -> list[str]
```

Returns `list[str]` of public class (`@classmethod`) methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicClassSyncMethods())
```

<a id="reflectionconcrete-method-getpublicclassasyncmethods"></a>

**`getPublicClassAsyncMethods`**

```text
getPublicClassAsyncMethods(self) -> list[str]
```

Returns `list[str]` of public class (`@classmethod`) methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicClassAsyncMethods())
```

<a id="reflectionconcrete-method-getprotectedclassmethods"></a>

**`getProtectedClassMethods`**

```text
getProtectedClassMethods(self) -> list[str]
```

Returns `list[str]` of protected class (`@classmethod`) methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedClassMethods())
```

<a id="reflectionconcrete-method-getprotectedclasssyncmethods"></a>

**`getProtectedClassSyncMethods`**

```text
getProtectedClassSyncMethods(self) -> list[str]
```

Returns `list[str]` of protected class (`@classmethod`) methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedClassSyncMethods())
```

<a id="reflectionconcrete-method-getprotectedclassasyncmethods"></a>

**`getProtectedClassAsyncMethods`**

```text
getProtectedClassAsyncMethods(self) -> list[str]
```

Returns `list[str]` of protected class (`@classmethod`) methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedClassAsyncMethods())
```

<a id="reflectionconcrete-method-getprivateclassmethods"></a>

**`getPrivateClassMethods`**

```text
getPrivateClassMethods(self) -> list[str]
```

Returns `list[str]` of private class (`@classmethod`) methods, including synchronous and asynchronous functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateClassMethods())
```

<a id="reflectionconcrete-method-getprivateclasssyncmethods"></a>

**`getPrivateClassSyncMethods`**

```text
getPrivateClassSyncMethods(self) -> list[str]
```

Returns `list[str]` of private class (`@classmethod`) methods that are not coroutine functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateClassSyncMethods())
```

<a id="reflectionconcrete-method-getprivateclassasyncmethods"></a>

**`getPrivateClassAsyncMethods`**

```text
getPrivateClassAsyncMethods(self) -> list[str]
```

Returns `list[str]` of private class (`@classmethod`) methods recognized by `inspect.iscoroutinefunction()`. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateClassAsyncMethods())
```

## Static methods

<a id="reflectionconcrete-method-getpublicstaticmethods"></a>

**`getPublicStaticMethods`**

```text
getPublicStaticMethods(self) -> list[str]
```

Returns `list[str]` of public static (`@staticmethod`) methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicStaticMethods())
```

<a id="reflectionconcrete-method-getpublicstaticsyncmethods"></a>

**`getPublicStaticSyncMethods`**

```text
getPublicStaticSyncMethods(self) -> list[str]
```

Returns `list[str]` of public static (`@staticmethod`) methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicStaticSyncMethods())
```

<a id="reflectionconcrete-method-getpublicstaticasyncmethods"></a>

**`getPublicStaticAsyncMethods`**

```text
getPublicStaticAsyncMethods(self) -> list[str]
```

Returns `list[str]` of public static (`@staticmethod`) methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicStaticAsyncMethods())
```

<a id="reflectionconcrete-method-getprotectedstaticmethods"></a>

**`getProtectedStaticMethods`**

```text
getProtectedStaticMethods(self) -> list[str]
```

Returns `list[str]` of protected static (`@staticmethod`) methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedStaticMethods())
```

<a id="reflectionconcrete-method-getprotectedstaticsyncmethods"></a>

**`getProtectedStaticSyncMethods`**

```text
getProtectedStaticSyncMethods(self) -> list[str]
```

Returns `list[str]` of protected static (`@staticmethod`) methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedStaticSyncMethods())
```

<a id="reflectionconcrete-method-getprotectedstaticasyncmethods"></a>

**`getProtectedStaticAsyncMethods`**

```text
getProtectedStaticAsyncMethods(self) -> list[str]
```

Returns `list[str]` of protected static (`@staticmethod`) methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedStaticAsyncMethods())
```

<a id="reflectionconcrete-method-getprivatestaticmethods"></a>

**`getPrivateStaticMethods`**

```text
getPrivateStaticMethods(self) -> list[str]
```

Returns `list[str]` of private static (`@staticmethod`) methods, including synchronous and asynchronous functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateStaticMethods())
```

<a id="reflectionconcrete-method-getprivatestaticsyncmethods"></a>

**`getPrivateStaticSyncMethods`**

```text
getPrivateStaticSyncMethods(self) -> list[str]
```

Returns `list[str]` of private static (`@staticmethod`) methods that are not coroutine functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateStaticSyncMethods())
```

<a id="reflectionconcrete-method-getprivatestaticasyncmethods"></a>

**`getPrivateStaticAsyncMethods`**

```text
getPrivateStaticAsyncMethods(self) -> list[str]
```

Returns `list[str]` of private static (`@staticmethod`) methods recognized by `inspect.iscoroutinefunction()`. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateStaticAsyncMethods())
```

## Existence, mutations and dunder methods

<a id="reflectionconcrete-method-hasmethod"></a>

**`hasMethod`**

```text
hasMethod(self, name: str) -> bool
```

Required `name` is checked against own instance, class and static methods. Returns `bool`; private names use their unmangled spelling. Dunder methods are separate and return `False` here.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.hasMethod("render"))
```

<a id="reflectionconcrete-method-setmethod"></a>

**`setMethod`**

```text
setMethod(self, name: str, method: Callable) -> bool
```

Required `name` and `method` add a callable to the class and return `True`; private `__names` are supported. Existing classified names or invalid identifiers raise `ValueError`; non-callables raise `TypeError`. Remove a recognized method before replacing it. Duplicate detection excludes inherited members, data, properties and dunder names: it does not guarantee that every kind of member is new. The callable is stored as supplied; a regular function becomes an instance method without automatic decorators.


A `staticmethod` descriptor is callable and can be preserved during registration. A `classmethod` descriptor is not callable and `setMethod()` rejects it with `TypeError`; this is not a general API for installing every descriptor.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected.setMethod("preview", lambda self: "Draft")
try:
    print(reflected.hasMethod("preview"))
finally:
    reflected.removeMethod("preview")
```

<a id="reflectionconcrete-method-removemethod"></a>

**`removeMethod`**

```text
removeMethod(self, name: str) -> bool
```

Removes own method `name` from the class and returns `True`; raises `ValueError` when `hasMethod()` is false. Private names and static/class descriptors are supported. It cannot remove dunder or inherited methods.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected.setMethod("preview", lambda self: "Draft")
try:
    print(reflected.hasMethod("preview"))
finally:
    reflected.removeMethod("preview")
```

<a id="reflectionconcrete-method-getdundermethods"></a>

**`getDunderMethods`**

```text
getDunderMethods(self) -> list[str]
```

Returns `list[str]` of own `__name__` callables that are not properties, staticmethods or classmethods. Includes `__init__` when defined on the class.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getDunderMethods())
```

<a id="reflectionconcrete-method-getmagicmethods"></a>

**`getMagicMethods`**

```text
getMagicMethods(self) -> list[str]
```

Alias of `getDunderMethods()`; returns the same cached list.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getMagicMethods())
```

## Properties without constructing the class

<a id="reflectionconcrete-method-getproperties"></a>

**`getProperties`**

```text
getProperties(self) -> list[str]
```

Returns `list[str]` of own `property` descriptors. It preserves declaration order, normalizes private names and does not execute getters.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProperties())
```

<a id="reflectionconcrete-method-getpublicproperties"></a>

**`getPublicProperties`**

```text
getPublicProperties(self) -> list[str]
```

Returns `list[str]` of public properties.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPublicProperties())
```

<a id="reflectionconcrete-method-getprotectedproperties"></a>

**`getProtectedProperties`**

```text
getProtectedProperties(self) -> list[str]
```

Returns `list[str]` of protected properties.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getProtectedProperties())
```

<a id="reflectionconcrete-method-getprivateproperties"></a>

**`getPrivateProperties`**

```text
getPrivateProperties(self) -> list[str]
```

Returns `list[str]` of private properties using their original spelling.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPrivateProperties())
```

<a id="reflectionconcrete-method-getproperty"></a>

**`getProperty`**

```text
getProperty(self, name: str) -> Any
```

Required `name` executes `fget(Class)` and returns its result (`Any`): **the getter receives the class, not an instance**. This works only when the getter can operate with class data. A property using fields created by `__init__` can raise `AttributeError`; getter errors and effects propagate. This neither constructs nor reads an instance. Private and inherited properties are supported; missing names raise `ValueError`, and non-properties raise `TypeError`.


The shared `ReportService.caption` property reads `title` created by `__init__`: evaluate it with `ReflectionInstance(service).getProperty("caption")` on an existing service instance, as shown in the instance guide, rather than passing the class to its getter.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

class DraftReport(ReportService):
    title = "Draft"


reflected = ReflectionConcrete(DraftReport)
print(reflected.getProperty("caption"))
```

<a id="reflectionconcrete-method-getpropertysignature"></a>

**`getPropertySignature`**

```text
getPropertySignature(self, name: str) -> inspect.Signature
```

Required `name` returns `inspect.Signature` for the `fget` getter, including `self`, without executing it. Supports private and inherited properties accessible through `getattr()`. Raises `ValueError` when missing, and `TypeError` for non-properties or uninspectable getters.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPropertySignature("caption"))
```

<a id="reflectionconcrete-method-getpropertydocstring"></a>

**`getPropertyDocstring`**

```text
getPropertyDocstring(self, name: str) -> str | None
```

Required `name` returns `str | None` containing the `fget` docstring; a missing getter yields `None`. Supports private and inherited properties. Raises `ValueError` when absent and `TypeError` when the attribute is not a `property`.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getPropertyDocstring("caption"))
```

## Signatures and dependency metadata

<a id="reflectionconcrete-method-getmethodsignature"></a>

**`getMethodSignature`**

```text
getMethodSignature(self, name: str) -> inspect.Signature
```

Required `name` returns `inspect.Signature` without invoking the method: instance signatures retain `self`, whereas bound classmethods omit `cls`. Raises `ValueError` if not classified and `TypeError` if no longer callable; inspection errors can also propagate.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getMethodSignature("render"))
```

<a id="reflectionconcrete-method-getconstructorsignature"></a>

**`getConstructorSignature`**

```text
getConstructorSignature(self) -> inspect.Signature
```

Accepts no arguments. Returns the `inspect.Signature` of `Class.__init__`, retaining `self`. It neither constructs the object nor classifies dependencies. Unknown native deferred annotations are retained as `ForwardRef` values after a `NameError`; other signature inspection failures can propagate.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.getConstructorSignature())
```

<a id="reflectionconcrete-method-constructorsignature"></a>

**`constructorSignature`**

```text
constructorSignature(self) -> Signature
```

Returns the Orionis `Signature` describing `__init__` dependencies without constructing the class. Its `resolved`, `unresolved` and `ordered` maps contain `Argument` objects. This is neither `inspect.Signature` nor service instance resolution.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.constructorSignature())
```

<a id="reflectionconcrete-method-methodsignature"></a>

**`methodSignature`**

```text
methodSignature(self, method_name: str) -> Signature
```

Required `method_name` returns a dependency `Signature` for an own method, omitting `self`/`cls` and classifying arguments without execution. Raises `AttributeError` when `hasMethod()` is false; analyzer errors propagate. Private names are supported.


The last two methods delegate to [ReflectDependencies](/en/utilities/introspection/dependencies-and-discovery). `resolved` means sufficient type or default-value metadata exists; it does not mean a service has been created or registered. Required built-in `item_id: int` remains unresolved, whereas `mode="brief"` has a known default.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
print(reflected.methodSignature("render"))
```

## Local cache and access operators

The first member getter performs the scan. Returned lists and dictionaries are the cached objects rather than defensive copies. Do not modify them to “edit” the class: that alters the cached view and may make queries inconsistent. Use mutation methods or copy returned results.

`setAttribute()`, `removeAttribute()`, `setMethod()` and `removeMethod()` clear this wrapper’s entire cache. Changes made directly on the class or through another wrapper require `clearCache()` on every affected reflector.

`clearCache()` refreshes the class name. The private prefix retains the original declaration name because Python does not remangle existing members. `getModuleName()` and `getDocstring()` read the class directly; cached qualified names refresh after invalidation.

The following operators access **the wrapper cache**, rather than class attributes. Use custom keys distinct from internal keys (`attributes`, `methods`, etc.); overwriting or deleting internal keys can break scan consistency.

<a id="reflectionconcrete-method-setitem"></a>

**`__setitem__`**

```text
__setitem__(self, key: str, value: object) -> None
```

Stores required `value` under required `key`; returns `None`. It does not change the class.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectionconcrete-method-getitem"></a>

**`__getitem__`**

```text
__getitem__(self, key: str) -> object | None
```

Returns the value under required `key`, or `None` when absent; it does not raise `KeyError`. Use `in` to distinguish a key storing `None`.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectionconcrete-method-contains"></a>

**`__contains__`**

```text
__contains__(self, key: str) -> bool
```

Returns `bool` indicating whether required `key` is stored, including when its value is `None`.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected["report.count"] = 3
print("report.count" in reflected)
```

<a id="reflectionconcrete-method-delitem"></a>

**`__delitem__`**

```text
__delitem__(self, key: str) -> None
```

Removes required `key`, returns `None` and ignores missing keys.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected["report.count"] = 3
del reflected["report.count"]
print("report.count" in reflected)
```

<a id="reflectionconcrete-method-clearcache"></a>

**`clearCache`**

```text
clearCache(self) -> None
```

Returns `None`, clears all local entries and refreshes identity metadata. It also invalidates shared dependency signatures and invocation plans. Other wrappers retain their own local caches. It does not undo mutations.

```python
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportService

reflected = ReflectionConcrete(ReportService)
reflected["report.count"] = 3
reflected.clearCache()
print("report.count" in reflected)
```

## Dependency injection integration

The wrapper must know **which class to inspect**. Annotating a parameter as `ReflectionConcrete` does not automatically select your application contract or component. Construct the reflector when the target is known, or encapsulate it in your own resolvable service. No native binding chooses that target for you.


Here, `ReportCatalog` is an application service with a no-argument constructor. The catalog explicitly creates the reflector and returns a list copy. Constructor injection into another service uses the same `catalog: ReportCatalog` annotation. Direct access remains valid outside controllers. See [the container](/en/application/container) for registrations, lifetimes and custom contracts.

## Errors and practical limits

Reading a signature or classifying members does not invoke the inspected methods or validate data against annotations. Property reads, descriptor access and annotation evaluation can execute Python code; inspect trusted targets. Mutations are real and affect every consumer of the class in the process; no class copy is created, and deleting the reflector does not undo changes. Descriptor or metaclass restrictions can make an operation fail; those exceptions propagate.

For properties depending on an instance, create or receive that instance and use [ReflectionInstance](/en/utilities/introspection/instances). This wrapper’s `getProperty()` only passes the class to the getter.

A name returned by `getDunderMethods()` is not automatically valid for `hasMethod()`, `removeMethod()`, `getMethodSignature()` or `methodSignature()`: these operations use the non-dunder method list. Properties have their own APIs.

Clear reflection caches after intentional changes to a function's signature, annotations or defaults. This invalidates shared analysis; existing wrappers must each clear their local snapshots before reuse. See [dependency reflection](/en/utilities/introspection/dependencies-and-discovery).

## Complete example inside the existing application

First save the shared `app/services/introspection_examples.py` module shown in [the introduction](/en/utilities/introspection#shared-application-module). It contains the importable classes and functions used by this case. If those names already exist in your project, choose different names and adjust imports; do not overwrite existing code.

```python title="tests/introspection_docs/test_concrete_classes.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check concrete classes within the existing application."""

from orionis.test import TestCase
from orionis.introspection import ReflectionConcrete
from app.services.introspection_examples import ReportContract, ReportService


class TestIntrospectionConcreteClasses(TestCase):
    """Verify the documented concrete classes workflow."""

    def testBehavior(self) -> None:
        """Check metadata and preserve the state owned by this example.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        reflected = ReflectionConcrete(ReportService)
        self.assertIs(reflected.getClass(), ReportService)
        self.assertIn(ReportContract, reflected.getBaseClasses())
        self.assertEqual(reflected.getAttribute("category"), "reports")
        self.assertIn("refresh", reflected.getPublicAsyncMethods())
        self.assertIn("displayName", reflected.getPublicClassMethods())
        self.assertIn("normalize", reflected.getPublicStaticMethods())
        self.assertIn("caption", reflected.getProperties())
        self.assertIn("title", reflected.getConstructorSignature().parameters)
        self.assertIn("label", reflected.getMethodSignature("render").parameters)
        self.assertIn("title", reflected.constructorSignature().ordered)
        try:
            self.assertTrue(reflected.setAttribute("temporary", "owned"))
            self.assertEqual(ReportService.temporary, "owned")
        finally:
            if reflected.hasAttribute("temporary"):
                reflected.removeAttribute("temporary")
        self.assertIsNone(reflected.getAttribute("missing"))
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_concrete_classes.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
