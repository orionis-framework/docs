---
title: "ReflectionInstance"
description: "Inspect the data, methods, properties and signatures of an existing object."
editUrl: true
lastUpdated: false
---

These guides run inside your **existing Orionis application**, using its current environment and bootstrap. Run commands from its root. They create no second application or event loop and do not change providers or dependencies.


`ReflectionInstance` inspects an already constructed object: its current data, defining class, methods, properties and signatures. Use it for diagnostics, adapters and extensions that need to examine a service without constructing another instance. It does not execute discovered methods or resolve their dependencies.

For a `ReflectionInstance[T]`, `T` is the type of the object you pass to `Reflection.instance()`. This preserves the target type when retrieving the instance or its class.

## Quick start

For data belonging to an imported class, construct a wrapper around the object.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

report = Reflection.instance(ReportService())
print(report.getAttribute("title"))
```

## Prepare an importable object

The complete case below uses `ReportService` from the shared application module. Its own instance is the target; no additional instance is constructed by the reflector.


<a id="reflectioninstance-method-init"></a>

### `__init__`

```text
def __init__(self, instance: T) -> None: ...
```

`instance` is required and must be an object, not a class. Classes and objects whose `instance.__class__.__module__` is `builtins` or `abc` raise `TypeError`; the `__main__` module raises `ValueError`. Importability is not checked: a synthetic class with another module name can also be accepted. The example uses a class defined in an importable file so its source can be retrieved and `__main__` is avoided. Construction does not yet scan attributes or methods.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(type(reflected).__name__)
```

## Identity and metadata

These methods take no arguments. They return references or metadata for the object’s class, not a copy of the service.

`getClassName()`, `getModuleName()` and qualified names use the wrapper's identity metadata. `clearCache()` refreshes class and module names after external renaming. Existing private members retain their original mangling prefix.

<a id="reflectioninstance-method-getinstance"></a>

### `getInstance`

```text
def getInstance(self) -> T: ...
```

Return the reflected object itself (`T`).

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getInstance())
```

<a id="reflectioninstance-method-getclass"></a>

### `getClass`

```text
def getClass(self) -> type[T]: ...
```

Return its class (`type`).

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getClass())
```

<a id="reflectioninstance-method-getclassname"></a>

### `getClassName`

```text
def getClassName(self) -> str: ...
```

Return the class `__name__` as `str`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getClassName())
```

<a id="reflectioninstance-method-getmodulename"></a>

### `getModuleName`

```text
def getModuleName(self) -> str: ...
```

Return the class module as `str`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getModuleName())
```

<a id="reflectioninstance-method-getmodulewithclassname"></a>

### `getModuleWithClassName`

```text
def getModuleWithClassName(self) -> str: ...
```

Join the module and simple class name. Nested classes do not use `__qualname__` here.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getModuleWithClassName())
```

<a id="reflectioninstance-method-getdocstring"></a>

### `getDocstring`

```text
def getDocstring(self) -> str | None: ...
```

Return the class `__doc__`, or `None`; this is not the `__init__` docstring.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getDocstring().strip().splitlines()[0])
```

<a id="reflectioninstance-method-getbaseclasses"></a>

### `getBaseClasses`

```text
def getBaseClasses(self) -> tuple[type, ...]: ...
```

Return a tuple of direct bases, not the entire MRO hierarchy.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getBaseClasses())
```

<a id="reflectioninstance-method-getannotations"></a>

### `getAnnotations`

```text
def getAnnotations(self) -> dict[str, object]: ...
```

Return a dictionary of class annotations. Its own private names omit the mangling prefix. This does not infer types from values or convert annotations into resolved dependencies.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getAnnotations())
```

<a id="reflectioninstance-method-getfile"></a>

### `getFile`

```text
def getFile(self) -> str | None: ...
```

Return the class file path (`str`), memoized, or `None` when `inspect` raises `TypeError` or `OSError`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getFile())
```

<a id="reflectioninstance-method-getsourcecode"></a>

### `getSourceCode`

```text
def getSourceCode(self, method: str | None=None) -> str | None: ...
```

With no `method`, or an empty value, return the class source. With a name, return source for a method classified in `getMethods()`, accepting private names such as `__sign`. Dunder names, including `__init__`, do not belong to that list and return `None` when requested individually. Also return `None` for a missing method or unavailable source (`TypeError`/`OSError`). Each variant is memoized.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getSourceCode().splitlines()[0])
```

## Object attributes

Scans stored instance attributes from `__dict__` and populated slots throughout the class hierarchy, excluding callable values. It does not evaluate computed properties or invent values for unpopulated slots.

The dictionaries are cached and returned by reference. Prefixes classify Python names; they do not enforce access control. A private member such as `_ReportService__secret` appears as `__secret`; an inherited private member with another class prefix can be classified as protected.

<a id="reflectioninstance-method-getattributes"></a>

### `getAttributes`

```text
def getAttributes(self) -> dict[str, Any]: ...
```

Combine public, protected, own private and dunder entries in `dict[str, Any]`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getAttributes())
```

<a id="reflectioninstance-method-getpublicattributes"></a>

### `getPublicAttributes`

```text
def getPublicAttributes(self) -> dict[str, Any]: ...
```

Return entries whose names do not begin with `_`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicAttributes())
```

<a id="reflectioninstance-method-getprotectedattributes"></a>

### `getProtectedAttributes`

```text
def getProtectedAttributes(self) -> dict[str, Any]: ...
```

Return entries beginning with `_` that were not classified as own private or dunder entries.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedAttributes())
```

<a id="reflectioninstance-method-getprivateattributes"></a>

### `getPrivateAttributes`

```text
def getPrivateAttributes(self) -> dict[str, Any]: ...
```

Return own private entries with unmangled names.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateAttributes())
```

<a id="reflectioninstance-method-getdunderattributes"></a>

### `getDunderAttributes`

```text
def getDunderAttributes(self) -> dict[str, Any]: ...
```

Return names beginning and ending with `__`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getDunderAttributes())
```

<a id="reflectioninstance-method-getmagicattributes"></a>

### `getMagicAttributes`

```text
def getMagicAttributes(self) -> dict[str, Any]: ...
```

Alias of `getDunderAttributes()`; return the same cached dictionary.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getMagicAttributes())
```

<a id="reflectioninstance-method-hasattribute"></a>

### `hasAttribute`

```text
def hasAttribute(self, name: str) -> bool: ...
```

`name: str` is required. Check the combined dictionary or `hasattr(instance, name)` and return `bool`; this can also detect class variables and properties. Dictionary scanning runs first.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.hasAttribute("title"))
```

<a id="reflectioninstance-method-getattribute"></a>

### `getAttribute`

```text
def getAttribute(self, name: str, default: Any=None) -> Any: ...
```

Returns a stored cached attribute when present; otherwise calls `getattr(instance, name, default)`, which can evaluate descriptors. The default is `None`. Private entries use their source-level names in the cached mapping. Getter exceptions propagate.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getAttribute("title"))
```

<a id="reflectioninstance-method-getattributedocstring"></a>

### `getAttributeDocstring`

```text
def getAttributeDocstring(self, name: str) -> str | None: ...
```

Read the attribute value’s `__doc__`, or `None`; this does not extract declaration comments. `name` is required and accepts own private names. Missing attributes raise `AttributeError`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getAttributeDocstring("title"))
```

<a id="reflectioninstance-method-setattribute"></a>

### `setAttribute`

```text
def setAttribute(self, name: str, value: Any) -> bool: ...
```

`name` and `value` are required. Require a valid Python identifier that is not a keyword (`AttributeError`); reject callable values (`TypeError`). Mangle own private names, call `setattr`, clear the entire cache and return `True`. Setter and slot restrictions still apply.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected.setAttribute("draft", True)
try:
    print(reflected.getAttribute("draft"))
finally:
    reflected.removeAttribute("draft")
```

<a id="reflectioninstance-method-removeattribute"></a>

### `removeAttribute`

```text
def removeAttribute(self, name: str) -> bool: ...
```

`name` is required. Delete through `delattr`, invalidate the cache and return `True`. Any lookup result equal to `None` is treated as absent, so an existing attribute set to `None` also raises `AttributeError`. Properties without deleters and class-only attributes can fail.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected.setAttribute("draft", True)
try:
    print(reflected.getAttribute("draft"))
finally:
    reflected.removeAttribute("draft")
```

## Filter methods

The method filters include inherited methods and callables stored in the instance dictionary. An instance attribute with the same name takes precedence. The filters read class descriptors without executing them and classify coroutine functions as asynchronous. A regular function returning an awaitable appears in the synchronous filter.

Own private members appear as `__sign`, without the class prefix. `getMethods()` excludes dunder names and combines the categories; it is not an execution order. Filters take no arguments and return cached lists of names, not bound methods.

<a id="reflectioninstance-method-getmethods"></a>

### `getMethods`

```text
def getMethods(self) -> list[str]: ...
```

All classified methods, excluding dunder names.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getMethods())
```

<a id="reflectioninstance-method-getdundermethods"></a>

### `getDunderMethods`

```text
def getDunderMethods(self) -> list[str]: ...
```

Class dunder names, including inherited names. Scanning collects every `__...__` name from `dir(cls)` before checking callability, so entries such as `__module__` can appear.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getDunderMethods())
```

<a id="reflectioninstance-method-getmagicmethods"></a>

### `getMagicMethods`

```text
def getMagicMethods(self) -> list[str]: ...
```

Alias of `getDunderMethods()`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getMagicMethods())
```

### Instance methods

<a id="reflectioninstance-method-getpublicmethods"></a>

`getPublicMethods(self) -> list[str]` — Return public methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicMethods())
```

<a id="reflectioninstance-method-getpublicsyncmethods"></a>

`getPublicSyncMethods(self) -> list[str]` — Return public methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicSyncMethods())
```

<a id="reflectioninstance-method-getpublicasyncmethods"></a>

`getPublicAsyncMethods(self) -> list[str]` — Return public methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicAsyncMethods())
```

<a id="reflectioninstance-method-getprotectedmethods"></a>

`getProtectedMethods(self) -> list[str]` — Return protected methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedMethods())
```

<a id="reflectioninstance-method-getprotectedsyncmethods"></a>

`getProtectedSyncMethods(self) -> list[str]` — Return protected methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedSyncMethods())
```

<a id="reflectioninstance-method-getprotectedasyncmethods"></a>

`getProtectedAsyncMethods(self) -> list[str]` — Return protected methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedAsyncMethods())
```

<a id="reflectioninstance-method-getprivatemethods"></a>

`getPrivateMethods(self) -> list[str]` — Return own private methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateMethods())
```

<a id="reflectioninstance-method-getprivatesyncmethods"></a>

`getPrivateSyncMethods(self) -> list[str]` — Return own private methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateSyncMethods())
```

<a id="reflectioninstance-method-getprivateasyncmethods"></a>

`getPrivateAsyncMethods(self) -> list[str]` — Return own private methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateAsyncMethods())
```

### Class methods

<a id="reflectioninstance-method-getpublicclassmethods"></a>

`getPublicClassMethods(self) -> list[str]` — Return public methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicClassMethods())
```

<a id="reflectioninstance-method-getpublicclasssyncmethods"></a>

`getPublicClassSyncMethods(self) -> list[str]` — Return public methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicClassSyncMethods())
```

<a id="reflectioninstance-method-getpublicclassasyncmethods"></a>

`getPublicClassAsyncMethods(self) -> list[str]` — Return public methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicClassAsyncMethods())
```

<a id="reflectioninstance-method-getprotectedclassmethods"></a>

`getProtectedClassMethods(self) -> list[str]` — Return protected methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedClassMethods())
```

<a id="reflectioninstance-method-getprotectedclasssyncmethods"></a>

`getProtectedClassSyncMethods(self) -> list[str]` — Return protected methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedClassSyncMethods())
```

<a id="reflectioninstance-method-getprotectedclassasyncmethods"></a>

`getProtectedClassAsyncMethods(self) -> list[str]` — Return protected methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedClassAsyncMethods())
```

<a id="reflectioninstance-method-getprivateclassmethods"></a>

`getPrivateClassMethods(self) -> list[str]` — Return own private methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateClassMethods())
```

<a id="reflectioninstance-method-getprivateclasssyncmethods"></a>

`getPrivateClassSyncMethods(self) -> list[str]` — Return own private methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateClassSyncMethods())
```

<a id="reflectioninstance-method-getprivateclassasyncmethods"></a>

`getPrivateClassAsyncMethods(self) -> list[str]` — Return own private methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateClassAsyncMethods())
```

### Static methods

<a id="reflectioninstance-method-getpublicstaticmethods"></a>

`getPublicStaticMethods(self) -> list[str]` — Return public methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicStaticMethods())
```

<a id="reflectioninstance-method-getpublicstaticsyncmethods"></a>

`getPublicStaticSyncMethods(self) -> list[str]` — Return public methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicStaticSyncMethods())
```

<a id="reflectioninstance-method-getpublicstaticasyncmethods"></a>

`getPublicStaticAsyncMethods(self) -> list[str]` — Return public methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicStaticAsyncMethods())
```

<a id="reflectioninstance-method-getprotectedstaticmethods"></a>

`getProtectedStaticMethods(self) -> list[str]` — Return protected methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedStaticMethods())
```

<a id="reflectioninstance-method-getprotectedstaticsyncmethods"></a>

`getProtectedStaticSyncMethods(self) -> list[str]` — Return protected methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedStaticSyncMethods())
```

<a id="reflectioninstance-method-getprotectedstaticasyncmethods"></a>

`getProtectedStaticAsyncMethods(self) -> list[str]` — Return protected methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedStaticAsyncMethods())
```

<a id="reflectioninstance-method-getprivatestaticmethods"></a>

`getPrivateStaticMethods(self) -> list[str]` — Return own private methods, both sync and async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateStaticMethods())
```

<a id="reflectioninstance-method-getprivatestaticsyncmethods"></a>

`getPrivateStaticSyncMethods(self) -> list[str]` — Return own private methods that are synchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateStaticSyncMethods())
```

<a id="reflectioninstance-method-getprivatestaticasyncmethods"></a>

`getPrivateStaticAsyncMethods(self) -> list[str]` — Return own private methods that are asynchronous.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateStaticAsyncMethods())
```

## Method signatures and editing

<a id="reflectioninstance-method-hasmethod"></a>

### `hasMethod`

```text
def hasMethod(self, name: str) -> bool: ...
```

Checks the methods visible on this object, including inherited methods and callables stored on the instance. Use `getDunderMethods()` for names such as `__init__`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.hasMethod("render"))
```

<a id="reflectioninstance-method-getmethodsignature"></a>

### `getMethodSignature`

```text
def getMethodSignature(self, name: str) -> inspect.Signature: ...
```

Returns `inspect.Signature` for an instance override when present, otherwise the class callable. Source-level private names are supported. A class instance-method function retains its receiver in this raw signature; an already bound callable follows Python binding. Dependency maps apply their separate receiver-removal rules. Non-callables raise `AttributeError`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getMethodSignature("render"))
```

<a id="reflectioninstance-method-getmethoddocstring"></a>

### `getMethodDocstring`

```text
def getMethodDocstring(self, name: str) -> str | None: ...
```

Returns the docstring of an instance override when present, otherwise the class callable, or `None`. Private names are supported and results are memoized. Missing or non-callable members raise `AttributeError`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getMethodDocstring("render"))
```

<a id="reflectioninstance-method-setmethod"></a>

### `setMethod`

```text
def setMethod(self, name: str, method: Callable) -> bool: ...
```

Stores the supplied callable on this object and refreshes its method list. It returns `True`. An invalid identifier or a Python keyword raises `AttributeError`, and a non-callable value raises `TypeError`. To pass the instance as the receiver, bind the function with `types.MethodType`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected.setMethod("preview", lambda: "Draft")
try:
    print(reflected.hasMethod("preview"))
finally:
    reflected.removeMethod("preview")
```

<a id="reflectioninstance-method-removemethod"></a>

### `removeMethod`

```text
def removeMethod(self, name: str) -> None: ...
```

Requires a known method and returns `None`. Removes an instance override first; if absent, removes the method from the reflected class, affecting its other instances. Removing an override reveals the class method again. Source-level private names are mangled correctly. An absent method raises `AttributeError`; a class-level deletion cannot remove a merely inherited definition.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected.setMethod("preview", lambda: "Draft")
try:
    print(reflected.hasMethod("preview"))
finally:
    reflected.removeMethod("preview")
```

<a id="reflectioninstance-method-constructorsignature"></a>

### `constructorSignature`

```text
def constructorSignature(self) -> Signature: ...
```

With no arguments, return an Orionis `Signature` for `__init__`. Its `resolved`, `unresolved` and `ordered` maps contain `Argument` objects; they are not constructed services. Results are memoized. See the dependencies guide for the complete classification.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.constructorSignature())
```

<a id="reflectioninstance-method-methodsignature"></a>

### `methodSignature`

```text
def methodSignature(self, method_name: str) -> Signature: ...
```

With required `method_name`, return an Orionis `Signature` for the method bound to the object, omitting `self`. Check `hasMethod()`, support own private names and memoize by name. Unclassified methods raise `AttributeError`. This does not call the container or execute the method.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.methodSignature("render"))
```

## Properties

Enumerating `property` descriptors scans only `ReportService.__dict__`: inherited properties and dunder names `__...__` are omitted. Scanning does not execute getters. Signature and docstring lookups use `getattr` on the class and can find inherited property descriptors; `getProperty()` requires membership in the directly declared property list.

<a id="reflectioninstance-method-getproperties"></a>

### `getProperties`

```text
def getProperties(self) -> list[str]: ...
```

Return `list[str]` of directly declared properties of every visibility.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProperties())
```

<a id="reflectioninstance-method-getpublicproperties"></a>

### `getPublicProperties`

```text
def getPublicProperties(self) -> list: ...
```

Return a list of directly declared public property names.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicProperties())
```

<a id="reflectioninstance-method-getprotectedproperties"></a>

### `getProtectedProperties`

```text
def getProtectedProperties(self) -> list: ...
```

Return a list of directly declared protected property names.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedProperties())
```

<a id="reflectioninstance-method-getprivateproperties"></a>

### `getPrivateProperties`

```text
def getPrivateProperties(self) -> list: ...
```

Return a list of unmangled, directly declared private property names.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateProperties())
```

<a id="reflectioninstance-method-getproperty"></a>

### `getProperty`

```text
def getProperty(self, name: str) -> Any: ...
```

`name` is required. Execute the getter and return its value (`Any`). Own private names are supported; a property outside the list raises `AttributeError`. Getter exceptions propagate.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProperty("caption"))
```

<a id="reflectioninstance-method-getpropertysignature"></a>

### `getPropertySignature`

```text
def getPropertySignature(self, name: str) -> inspect.Signature: ...
```

`name` is required. Return the getter `fget` `inspect.Signature`, including `self`, without executing it. Results are memoized; own private names are supported and non-property members raise `AttributeError`. A descriptor without a getter cannot normally be inspected.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPropertySignature("caption"))
```

<a id="reflectioninstance-method-getpropertydocstring"></a>

### `getPropertyDocstring`

```text
def getPropertyDocstring(self, name: str) -> str: ...
```

`name` is required. Return the getter docstring as `str`, or `""` when undocumented. Results are memoized and own private names are supported. Non-property members raise `AttributeError`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPropertyDocstring("caption"))
```

## Local cache and dictionary protocol

Collections and signatures are memoized snapshots per wrapper. External object or class changes do not refresh results automatically. This wrapper’s write operations clear its own cache; other wrappers for the same object retain their snapshots. Nothing is written to disk.

<a id="reflectioninstance-method-clearcache"></a>

### `clearCache`

```text
def clearCache(self) -> None: ...
```

Remove all entries and return `None`; subsequent access scans members again.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected["report.count"] = 3
reflected.clearCache()
print("report.count" in reflected)
```

<a id="reflectioninstance-method-setitem"></a>

### `__setitem__`

```text
def __setitem__(self, key: str, value: object) -> None: ...
```

Store `value` under `key` in the cache and return `None`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectioninstance-method-getitem"></a>

### `__getitem__`

```text
def __getitem__(self, key: str) -> object | None: ...
```

Return an entry, or `None` when absent; this does not raise `KeyError`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectioninstance-method-contains"></a>

### `__contains__`

```text
def __contains__(self, key: str) -> bool: ...
```

Test cache key membership, not object attribute existence.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected["report.count"] = 3
print("report.count" in reflected)
```

<a id="reflectioninstance-method-delitem"></a>

### `__delitem__`

```text
def __delitem__(self, key: str) -> None: ...
```

Remove an entry when present; absent keys do not fail. Return `None`.


Use your own prefixes for auxiliary entries: writing internal keys such as `attributes` or `methods` changes wrapper reads.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected["report.count"] = 3
del reflected["report.count"]
print("report.count" in reflected)
```

## Dependency injection

Do not register a generic wrapper without specifying its target object. In a controller or another Orionis-resolved component, inject the actual service and construct reflection around that instance. Reflection annotations describe dependencies; they do not inject them themselves.


The wrapper contract is `IReflectionInstance`, importable from `orionis.introspection.instances.contracts.reflection`. It does not remove the need to specify the target object: injecting a particular wrapper requires an instance or factory configured for that target through your provider.

[Dependency signatures](/en/utilities/introspection/dependencies-and-discovery) · [Module reflection](/en/utilities/introspection/modules).


## Complete example inside the existing application

First save the shared `app/services/introspection_examples.py` module shown in [the introduction](/en/utilities/introspection#shared-application-module). It contains the importable classes and functions used by this case. If those names already exist in your project, choose different names and adjust imports; do not overwrite existing code.

```python title="tests/introspection_docs/test_instances.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions and exception checks.
"""Check instances within the existing application."""

from orionis.test import TestCase
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService


class TestIntrospectionInstances(TestCase):
    """Verify the documented instances workflow."""

    def testBehavior(self) -> None:
        """Check metadata and preserve the state owned by this example.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        service = ReportService("Inventory")
        reflected = ReflectionInstance(service)
        self.assertIs(reflected.getInstance(), service)
        self.assertIs(reflected.getClass(), ReportService)
        self.assertEqual(reflected.getPublicAttributes()["title"], "Inventory")
        self.assertEqual(reflected.getProperty("caption"), "Inventory")
        self.assertIn("self", reflected.getMethodSignature("render").parameters)
        self.assertIn("label", reflected.methodSignature("render").ordered)
        try:
            self.assertTrue(reflected.setAttribute("title", "Updated"))
            self.assertEqual(service.caption, "Updated")
            self.assertEqual(reflected.getProperty("caption"), "Updated")
            self.assertTrue(reflected.setAttribute("temporary", None))
            self.assertTrue(reflected.hasAttribute("temporary"))
        finally:
            service.title = "Inventory"
            if reflected.hasAttribute("temporary"):
                reflected.removeAttribute("temporary")
            reflected.clearCache()
        self.assertEqual(reflected.getAttribute("title"), "Inventory")
        with self.assertRaises(TypeError):
            ReflectionInstance(42)
```

Run the case using the same application’s CLI:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_instances.py --no-panel --verbosity 1
```

It should execute **one passing case**. The CLI provides the application and its services; `unittest.main()` does not perform that startup. The case inspects known code, keeps source in importable files and restores its mutations. Do not use reflection to accept or execute client-supplied code.
