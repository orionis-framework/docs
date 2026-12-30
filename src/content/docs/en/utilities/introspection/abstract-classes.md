---
title: "ReflectionAbstract"
description: "Inspect, classify, analyze signatures and modify abstract classes."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


`ReflectionAbstract` inspects a class **without creating an instance**. Use it to build action catalogs, verify conventions and inspect signatures for development tools. It can also mutate data and remove methods on the original class.

The complete native case at the end uses the importable shared module. Source retrieval needs a real file; an interactive class may have no retrievable source.

## Construction and example class

<a id="reflectionabstract-method-init"></a>

```text
__init__(self, abstract: type) -> None
```

Required `abstract` must satisfy `inspect.isabstract()`: inheriting from `ABC` with no remaining abstract methods is insufficient. A non-abstract class raises `TypeError`; an invalid input lacking `__name__` can also raise `AttributeError` while constructing the error message. The contract is never instantiated.


Import from `orionis.introspection`; the direct `orionis.introspection.abstract.reflection` path is also available. Query methods are synchronous even when inspected members are `async`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(type(reflected).__name__)
```

## Classification rules

The scan traverses **only `Class.__dict__`**, not the MRO. Collection getters exclude inherited members; use `getBaseClasses()` to visit bases explicitly. A field created as `self.field` is not class data, and an annotation without a value is absent from attributes.

Classification distinguishes data, `property`, `staticmethod`, `classmethod` and other callables. It does not require every callable to be a conventional instance function. Async detection uses `inspect.iscoroutinefunction()` without execution: an async generator or a synchronous function returning an awaitable is not automatically classified as a coroutine function.

Public names do not start with `_`; protected names use `_`; private names are recognized through the class mangling prefix and exposed as `__name`. Dunder names also end in `__` and are queried separately. Normalization follows the prefix Python generates after removing leading underscores from the class name.

Use private names as written in source (`"__sign"`), rather than `"_ReportContract__sign"`. Classification compares prefixes; it is not access control and does not prevent private member access.

## Identity, documentation and source

<a id="reflectionabstract-method-getclass"></a>

**`getClass`**

```text
getClass(self) -> type
```

Returns the original class object (`type`) without constructing it.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getClass())
```

<a id="reflectionabstract-method-getclassname"></a>

**`getClassName`**

```text
getClassName(self) -> str
```

Returns the class `__name__` as `str`, without enclosing scopes. `clearCache()` refreshes it after a rename.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getClassName())
```

<a id="reflectionabstract-method-getmodulename"></a>

**`getModuleName`**

```text
getModuleName(self) -> str
```

Returns the module name as `str`; `clearCache()` refreshes it after changing `__module__`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getModuleName())
```

<a id="reflectionabstract-method-getmodulewithclassname"></a>

**`getModuleWithClassName`**

```text
getModuleWithClassName(self) -> str
```

Returns `module.ClassName` as `str`, using names captured when constructing the wrapper. It does not add the enclosing scopes of a nested class.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getModuleWithClassName())
```

<a id="reflectionabstract-method-getdocstring"></a>

**`getDocstring`**

```text
getDocstring(self) -> str | None
```

Returns `__doc__` or `None`; it neither cleans the text nor inherits another class docstring.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getDocstring().strip().splitlines()[0])
```

<a id="reflectionabstract-method-getbaseclasses"></a>

**`getBaseClasses`**

```text
getBaseClasses(self) -> list[type]
```

Returns a list of direct base classes (`type`); it does not traverse the complete MRO.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getBaseClasses())
```

<a id="reflectionabstract-method-getsourcecode"></a>

**`getSourceCode`**

```text
getSourceCode(self) -> str
```

Accepts no arguments. Returns the complete class source as `str` using `inspect.getsource()`. Converts `OSError` and `TypeError` to `ValueError` when unavailable. It does not accept a method selector.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getSourceCode().splitlines()[0])
```

<a id="reflectionabstract-method-getfile"></a>

**`getFile`**

```text
getFile(self) -> str
```

Returns the class file path as `str`. It converts a `TypeError` from `inspect.getfile()` into `ValueError`; it does not guarantee the file still exists.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getFile())
```

<a id="reflectionabstract-method-getannotations"></a>

**`getAnnotations`**

```text
getAnnotations(self) -> dict[str, object]
```

Returns a `dict` of class annotations, including fields annotated without a value. It removes the class prefix from private names and does not inspect method annotations.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getAnnotations())
```

## Class data

<a id="reflectionabstract-method-hasattribute"></a>

**`hasAttribute`**

```text
hasAttribute(self, attribute: str) -> bool
```

`attribute` is the required name of a class data attribute. Returns `bool`; methods, properties, inherited members and values only created by the constructor are excluded.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.hasAttribute("category"))
```

<a id="reflectionabstract-method-getattribute"></a>

**`getAttribute`**

```text
getAttribute(self, attribute: str) -> object | None
```

Required `attribute` is looked up only in classified data. Returns its value or `None` if missing. No `default` argument is supported. Use `hasAttribute()` to distinguish a stored `None` from missing data.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getAttribute("category"))
```

<a id="reflectionabstract-method-getattributes"></a>

**`getAttributes`**

```text
getAttributes(self) -> dict
```

Returns a `dict` combining public, protected, normalized private and non-excluded dunder data, in that order. Instance fields and annotations without a value are excluded.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getAttributes())
```

<a id="reflectionabstract-method-getpublicattributes"></a>

**`getPublicAttributes`**

```text
getPublicAttributes(self) -> dict
```

Returns a `dict` of data whose names do not begin with `_`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicAttributes())
```

<a id="reflectionabstract-method-getprotectedattributes"></a>

**`getProtectedAttributes`**

```text
getProtectedAttributes(self) -> dict
```

Returns a `dict` of data starting with `_` that are neither private nor dunder.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedAttributes())
```

<a id="reflectionabstract-method-getprivateattributes"></a>

**`getPrivateAttributes`**

```text
getPrivateAttributes(self) -> dict
```

Returns a `dict` of private data. Keys retain `__` while omitting the class prefix introduced by Python.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateAttributes())
```

<a id="reflectionabstract-method-getdunderattributes"></a>

**`getDunderAttributes`**

```text
getDunderAttributes(self) -> dict
```

Returns a `dict` of custom `__name__` data. The implementation excludes Python metadata such as `__dict__`, `__module__`, `__doc__` and `__annotations__`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getDunderAttributes())
```

<a id="reflectionabstract-method-getmagicattributes"></a>

**`getMagicAttributes`**

```text
getMagicAttributes(self) -> dict
```

Alias of `getDunderAttributes()`; returns the same cached dictionary.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getMagicAttributes())
```

<a id="reflectionabstract-method-setattribute"></a>

**`setAttribute`**

```text
setAttribute(self, name: str, value: object) -> bool
```

`name` must be a valid Python identifier that is not a keyword (otherwise `ValueError`). Required `value` must not be callable (`TypeError`). Mutates the original class and returns `True`; private `__names` are supported. It neither validates annotations nor updates `__abstractmethods__`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
reflected.setAttribute("draft", True)
try:
    print(reflected.getAttribute("draft"))
finally:
    reflected.removeAttribute("draft")
```

<a id="reflectionabstract-method-removeattribute"></a>

**`removeAttribute`**

```text
removeAttribute(self, name: str) -> bool
```

`name` identifies an own data attribute, using its original name when private. Removes the actual attribute and returns `True`. Raises `ValueError` when absent from the data classification; metaclass restrictions may propagate.


Although the callable error from `setAttribute()` mentions `setMethod`, **`ReflectionAbstract` does not implement `setMethod`**. This wrapper provides no method for adding functions.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
reflected.setAttribute("draft", True)
try:
    print(reflected.getAttribute("draft"))
finally:
    reflected.removeAttribute("draft")
```

## Instance methods

<a id="reflectionabstract-method-getmethods"></a>

**`getMethods`**

```text
getMethods(self) -> list[str]
```

Returns `list[str]`: instance, class and static methods, each category ordered by public, protected and private visibility. Properties and dunder methods are excluded; names are not alphabetically sorted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getMethods())
```

<a id="reflectionabstract-method-getpublicmethods"></a>

**`getPublicMethods`**

```text
getPublicMethods(self) -> list[str]
```

Returns `list[str]` of public instance methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicMethods())
```

<a id="reflectionabstract-method-getpublicsyncmethods"></a>

**`getPublicSyncMethods`**

```text
getPublicSyncMethods(self) -> list[str]
```

Returns `list[str]` of public instance methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicSyncMethods())
```

<a id="reflectionabstract-method-getpublicasyncmethods"></a>

**`getPublicAsyncMethods`**

```text
getPublicAsyncMethods(self) -> list[str]
```

Returns `list[str]` of public instance methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicAsyncMethods())
```

<a id="reflectionabstract-method-getprotectedmethods"></a>

**`getProtectedMethods`**

```text
getProtectedMethods(self) -> list[str]
```

Returns `list[str]` of protected instance methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedMethods())
```

<a id="reflectionabstract-method-getprotectedsyncmethods"></a>

**`getProtectedSyncMethods`**

```text
getProtectedSyncMethods(self) -> list[str]
```

Returns `list[str]` of protected instance methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedSyncMethods())
```

<a id="reflectionabstract-method-getprotectedasyncmethods"></a>

**`getProtectedAsyncMethods`**

```text
getProtectedAsyncMethods(self) -> list[str]
```

Returns `list[str]` of protected instance methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedAsyncMethods())
```

<a id="reflectionabstract-method-getprivatemethods"></a>

**`getPrivateMethods`**

```text
getPrivateMethods(self) -> list[str]
```

Returns `list[str]` of private instance methods, including synchronous and asynchronous functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateMethods())
```

<a id="reflectionabstract-method-getprivatesyncmethods"></a>

**`getPrivateSyncMethods`**

```text
getPrivateSyncMethods(self) -> list[str]
```

Returns `list[str]` of private instance methods that are not coroutine functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateSyncMethods())
```

<a id="reflectionabstract-method-getprivateasyncmethods"></a>

**`getPrivateAsyncMethods`**

```text
getPrivateAsyncMethods(self) -> list[str]
```

Returns `list[str]` of private instance methods recognized by `inspect.iscoroutinefunction()`. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateAsyncMethods())
```

## Class methods

<a id="reflectionabstract-method-getpublicclassmethods"></a>

**`getPublicClassMethods`**

```text
getPublicClassMethods(self) -> list[str]
```

Returns `list[str]` of public class (`@classmethod`) methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicClassMethods())
```

<a id="reflectionabstract-method-getpublicclasssyncmethods"></a>

**`getPublicClassSyncMethods`**

```text
getPublicClassSyncMethods(self) -> list[str]
```

Returns `list[str]` of public class (`@classmethod`) methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicClassSyncMethods())
```

<a id="reflectionabstract-method-getpublicclassasyncmethods"></a>

**`getPublicClassAsyncMethods`**

```text
getPublicClassAsyncMethods(self) -> list[str]
```

Returns `list[str]` of public class (`@classmethod`) methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicClassAsyncMethods())
```

<a id="reflectionabstract-method-getprotectedclassmethods"></a>

**`getProtectedClassMethods`**

```text
getProtectedClassMethods(self) -> list[str]
```

Returns `list[str]` of protected class (`@classmethod`) methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedClassMethods())
```

<a id="reflectionabstract-method-getprotectedclasssyncmethods"></a>

**`getProtectedClassSyncMethods`**

```text
getProtectedClassSyncMethods(self) -> list[str]
```

Returns `list[str]` of protected class (`@classmethod`) methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedClassSyncMethods())
```

<a id="reflectionabstract-method-getprotectedclassasyncmethods"></a>

**`getProtectedClassAsyncMethods`**

```text
getProtectedClassAsyncMethods(self) -> list[str]
```

Returns `list[str]` of protected class (`@classmethod`) methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedClassAsyncMethods())
```

<a id="reflectionabstract-method-getprivateclassmethods"></a>

**`getPrivateClassMethods`**

```text
getPrivateClassMethods(self) -> list[str]
```

Returns `list[str]` of private class (`@classmethod`) methods, including synchronous and asynchronous functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateClassMethods())
```

<a id="reflectionabstract-method-getprivateclasssyncmethods"></a>

**`getPrivateClassSyncMethods`**

```text
getPrivateClassSyncMethods(self) -> list[str]
```

Returns `list[str]` of private class (`@classmethod`) methods that are not coroutine functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateClassSyncMethods())
```

<a id="reflectionabstract-method-getprivateclassasyncmethods"></a>

**`getPrivateClassAsyncMethods`**

```text
getPrivateClassAsyncMethods(self) -> list[str]
```

Returns `list[str]` of private class (`@classmethod`) methods recognized by `inspect.iscoroutinefunction()`. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateClassAsyncMethods())
```

## Static methods

<a id="reflectionabstract-method-getpublicstaticmethods"></a>

**`getPublicStaticMethods`**

```text
getPublicStaticMethods(self) -> list[str]
```

Returns `list[str]` of public static (`@staticmethod`) methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicStaticMethods())
```

<a id="reflectionabstract-method-getpublicstaticsyncmethods"></a>

**`getPublicStaticSyncMethods`**

```text
getPublicStaticSyncMethods(self) -> list[str]
```

Returns `list[str]` of public static (`@staticmethod`) methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicStaticSyncMethods())
```

<a id="reflectionabstract-method-getpublicstaticasyncmethods"></a>

**`getPublicStaticAsyncMethods`**

```text
getPublicStaticAsyncMethods(self) -> list[str]
```

Returns `list[str]` of public static (`@staticmethod`) methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicStaticAsyncMethods())
```

<a id="reflectionabstract-method-getprotectedstaticmethods"></a>

**`getProtectedStaticMethods`**

```text
getProtectedStaticMethods(self) -> list[str]
```

Returns `list[str]` of protected static (`@staticmethod`) methods, including synchronous and asynchronous functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedStaticMethods())
```

<a id="reflectionabstract-method-getprotectedstaticsyncmethods"></a>

**`getProtectedStaticSyncMethods`**

```text
getProtectedStaticSyncMethods(self) -> list[str]
```

Returns `list[str]` of protected static (`@staticmethod`) methods that are not coroutine functions. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedStaticSyncMethods())
```

<a id="reflectionabstract-method-getprotectedstaticasyncmethods"></a>

**`getProtectedStaticAsyncMethods`**

```text
getProtectedStaticAsyncMethods(self) -> list[str]
```

Returns `list[str]` of protected static (`@staticmethod`) methods recognized by `inspect.iscoroutinefunction()`. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedStaticAsyncMethods())
```

<a id="reflectionabstract-method-getprivatestaticmethods"></a>

**`getPrivateStaticMethods`**

```text
getPrivateStaticMethods(self) -> list[str]
```

Returns `list[str]` of private static (`@staticmethod`) methods, including synchronous and asynchronous functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateStaticMethods())
```

<a id="reflectionabstract-method-getprivatestaticsyncmethods"></a>

**`getPrivateStaticSyncMethods`**

```text
getPrivateStaticSyncMethods(self) -> list[str]
```

Returns `list[str]` of private static (`@staticmethod`) methods that are not coroutine functions. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateStaticSyncMethods())
```

<a id="reflectionabstract-method-getprivatestaticasyncmethods"></a>

**`getPrivateStaticAsyncMethods`**

```text
getPrivateStaticAsyncMethods(self) -> list[str]
```

Returns `list[str]` of private static (`@staticmethod`) methods recognized by `inspect.iscoroutinefunction()`. Results use `__name`, without the class prefix. It does not execute methods. No arguments are accepted.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateStaticAsyncMethods())
```

## Existence, mutations and dunder methods

<a id="reflectionabstract-method-hasmethod"></a>

**`hasMethod`**

```text
hasMethod(self, name: str) -> bool
```

Required `name` is checked against own instance, class and static methods. Returns `bool`; private names use their unmangled spelling. Dunder methods are separate and return `False` here.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.hasMethod("render"))
```

<a id="reflectionabstract-method-removemethod"></a>

**`removeMethod`**

```text
removeMethod(self, name: str) -> bool
```

Removes own method `name` from the class and returns `True`; raises `ValueError` when `hasMethod()` is false. Private names and static/class descriptors are supported. It cannot remove dunder or inherited methods.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

class TemporaryReport(ReportContract):
    def preview(self) -> str:
        return "Draft"


reflected = ReflectionAbstract(TemporaryReport)
reflected.removeMethod("preview")
print(reflected.hasMethod("preview"))
```

<a id="reflectionabstract-method-getdundermethods"></a>

**`getDunderMethods`**

```text
getDunderMethods(self) -> list[str]
```

Returns `list[str]` of own `__name__` callables that are not properties, staticmethods or classmethods. Includes `__init__` when defined on the class.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getDunderMethods())
```

<a id="reflectionabstract-method-getmagicmethods"></a>

**`getMagicMethods`**

```text
getMagicMethods(self) -> list[str]
```

Alias of `getDunderMethods()`; returns the same cached list.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getMagicMethods())
```

## Properties without constructing the class

<a id="reflectionabstract-method-getproperties"></a>

**`getProperties`**

```text
getProperties(self) -> list[str]
```

Returns `list[str]` of own `property` descriptors. It preserves declaration order, normalizes private names and does not execute getters.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProperties())
```

<a id="reflectionabstract-method-getpublicproperties"></a>

**`getPublicProperties`**

```text
getPublicProperties(self) -> list[str]
```

Returns `list[str]` of public properties.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPublicProperties())
```

<a id="reflectionabstract-method-getprotectedproperties"></a>

**`getProtectedProperties`**

```text
getProtectedProperties(self) -> list[str]
```

Returns `list[str]` of protected properties.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getProtectedProperties())
```

<a id="reflectionabstract-method-getprivateproperties"></a>

**`getPrivateProperties`**

```text
getPrivateProperties(self) -> list[str]
```

Returns `list[str]` of private properties using their original spelling.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateProperties())
```

<a id="reflectionabstract-method-getpropertysignature"></a>

**`getPropertySignature`**

```text
getPropertySignature(self, name: str) -> inspect.Signature
```

Required `name` returns `inspect.Signature` for the `fget` getter, including `self`, without executing it. Supports private and inherited properties accessible through `getattr()`. Raises `ValueError` when missing, and `TypeError` for non-properties or uninspectable getters.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

class LabeledReport(ReportContract):
    @property
    def caption(self) -> str:
        """Describe the requested output."""
        return "Draft"


reflected = ReflectionAbstract(LabeledReport)
print(reflected.getPropertySignature("caption"))
```

<a id="reflectionabstract-method-getpropertydocstring"></a>

**`getPropertyDocstring`**

```text
getPropertyDocstring(self, name: str) -> str | None
```

Required `name` returns `str | None` containing the `fget` docstring; a missing getter yields `None`. Supports private and inherited properties. Raises `ValueError` when absent and `TypeError` when the attribute is not a `property`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

class LabeledReport(ReportContract):
    @property
    def caption(self) -> str:
        """Describe the requested output."""
        return "Draft"


reflected = ReflectionAbstract(LabeledReport)
print(reflected.getPropertyDocstring("caption"))
```

## Signatures and dependency metadata

<a id="reflectionabstract-method-getmethodsignature"></a>

**`getMethodSignature`**

```text
getMethodSignature(self, name: str) -> inspect.Signature
```

Required `name` returns `inspect.Signature` without invoking the method: instance signatures retain `self`, whereas bound classmethods omit `cls`. Raises `ValueError` if not classified and `TypeError` if no longer callable; inspection errors can also propagate.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getMethodSignature("render"))
```

<a id="reflectionabstract-method-constructorsignature"></a>

**`constructorSignature`**

```text
constructorSignature(self) -> Signature
```

Returns the Orionis `Signature` describing `__init__` dependencies without constructing the class. Its `resolved`, `unresolved` and `ordered` maps contain `Argument` objects. This is neither `inspect.Signature` nor service instance resolution.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.constructorSignature())
```

<a id="reflectionabstract-method-methodsignature"></a>

**`methodSignature`**

```text
methodSignature(self, method_name: str) -> Signature
```

Required `method_name` returns a dependency `Signature` for an own method, omitting `self`/`cls` and classifying arguments without execution. Raises `AttributeError` when `hasMethod()` is false; analyzer errors propagate. Private names are supported.


The last two methods delegate to [ReflectDependencies](/en/utilities/introspection/dependencies-and-discovery). `resolved` means sufficient type or default-value metadata exists; it does not mean a service has been created or registered. Required built-in `item_id: int` remains unresolved, whereas `mode="brief"` has a known default.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.methodSignature("render"))
```

## Local cache and access operators

The first member getter performs the scan. Returned lists and dictionaries are the cached objects rather than defensive copies. Do not modify them to “edit” the class: that alters the cached view and may make queries inconsistent. Use mutation methods or copy returned results.

Mutation methods invalidate member classifications and signatures, refresh Python's abstract-method state and invalidate shared dependency signatures and invocation plans. Direct external changes require `clearCache()`.

Class and module names refresh on invalidation. The private-name prefix retains the original declaration name because Python does not remangle existing members after a class rename. The docstring is read directly.

The following operators access **the wrapper cache**, rather than class attributes. Use custom keys distinct from internal keys (`attributes`, `methods`, etc.); overwriting or deleting internal keys can break scan consistency.

<a id="reflectionabstract-method-setitem"></a>

**`__setitem__`**

```text
__setitem__(self, key: str, value: object) -> None
```

Stores required `value` under required `key`; returns `None`. It does not change the class.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectionabstract-method-getitem"></a>

**`__getitem__`**

```text
__getitem__(self, key: str) -> object | None
```

Returns the value under required `key`, or `None` when absent; it does not raise `KeyError`. Use `in` to distinguish a key storing `None`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectionabstract-method-contains"></a>

**`__contains__`**

```text
__contains__(self, key: str) -> bool
```

Returns `bool` indicating whether required `key` is stored, including when its value is `None`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
reflected["report.count"] = 3
print("report.count" in reflected)
```

<a id="reflectionabstract-method-delitem"></a>

**`__delitem__`**

```text
__delitem__(self, key: str) -> None
```

Removes required `key`, returns `None` and ignores missing keys.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
reflected["report.count"] = 3
del reflected["report.count"]
print("report.count" in reflected)
```

<a id="reflectionabstract-method-clearcache"></a>

**`clearCache`**

```text
clearCache(self) -> None
```

Returns `None`, clears all local entries and refreshes identity metadata. It also invalidates shared dependency signatures and invocation plans. Other wrappers retain their own local caches. It does not undo mutations.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
reflected["report.count"] = 3
reflected.clearCache()
print("report.count" in reflected)
```

## Dependency injection integration

The wrapper must know **which class to inspect**. Annotating a parameter as `ReflectionAbstract` does not automatically select your application contract or component. Construct the reflector when the target is known, or encapsulate it in your own resolvable service. No native binding chooses that target for you.


Here, `ReportCatalog` is an application service with a no-argument constructor. The catalog explicitly creates the reflector and returns a list copy. Constructor injection into another service uses the same `catalog: ReportCatalog` annotation. Direct access remains valid outside controllers. See [the container](/en/application/container) for registrations, lifetimes and custom contracts.

## Errors and practical limits

Reading a signature or classifying members does not invoke the inspected methods or validate data against annotations. Property reads, descriptor access and annotation evaluation can execute Python code; inspect trusted targets. Mutations are real and affect every consumer of the class in the process; no class copy is created, and deleting the reflector does not undo changes. Descriptor or metaclass restrictions can make an operation fail; those exceptions propagate.

Method getters do not separate abstract declarations from concrete implementations: both appear according to visibility and descriptor type. The wrapper does not call `abc.update_abstractmethods()` after a mutation.

A name returned by `getDunderMethods()` is not automatically valid for `hasMethod()`, `removeMethod()`, `getMethodSignature()` or `methodSignature()`: these operations use the non-dunder method list. Properties have their own APIs.

Clear reflection caches after intentional changes to a function's signature, annotations or defaults. This invalidates shared analysis; existing wrappers must each clear their local snapshots before reuse. See [dependency reflection](/en/utilities/introspection/dependencies-and-discovery).

## Complete example inside the existing application

First save the shared `app/services/introspection_examples.py` module shown in [the introduction](/en/utilities/introspection#shared-application-module). It contains the importable classes and functions used by this case. If those names already exist in your project, choose different names and adjust imports; do not overwrite existing code.

```python title="tests/introspection_docs/test_abstract_classes.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions and exception checks.
"""Check abstract classes within the existing application."""

from orionis.test import TestCase
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract, ReportService


class TestIntrospectionAbstractClasses(TestCase):
    """Verify the documented abstract classes workflow."""

    def testBehavior(self) -> None:
        """Check metadata and preserve the state owned by this example.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        reflected = ReflectionAbstract(ReportContract)
        self.assertIs(reflected.getClass(), ReportContract)
        self.assertEqual(reflected.getClassName(), "ReportContract")
        self.assertIn("render", reflected.getMethods())
        self.assertEqual(reflected.getAttribute("category"), "reports")
        self.assertIsNone(reflected.getAttribute("missing"))
        self.assertIn("label", reflected.getMethodSignature("render").parameters)
        self.assertIn("class ReportContract", reflected.getSourceCode())
        self.assertEqual(
            reflected.methodSignature("render").ordered["label"].default, "daily",
        )
        try:
            self.assertTrue(reflected.setAttribute("temporary", "owned"))
            self.assertEqual(reflected.getAttribute("temporary"), "owned")
        finally:
            if reflected.hasAttribute("temporary"):
                reflected.removeAttribute("temporary")
        with self.assertRaises(TypeError):
            ReflectionAbstract(ReportService)
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_abstract_classes.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
