---
title: "ReflectionInstance"
description: "Inspeccionar datos, métodos, propiedades y firmas de un objeto existente."
editUrl: true
lastUpdated: false
---

Estas guías se ejecutan dentro de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Ejecuta los comandos desde su raíz. No se crea otra aplicación, no se inicia otro loop y no se cambian sus proveedores ni dependencias.


`ReflectionInstance` inspecciona un objeto ya construido: sus datos actuales, la clase que lo define, métodos, propiedades y firmas. Es útil para herramientas de diagnóstico, adaptadores y extensiones que necesitan examinar un servicio sin crear otra instancia. No ejecuta los métodos descubiertos ni resuelve sus dependencias.

En `ReflectionInstance[T]`, `T` representa el tipo del objeto pasado a `Reflection.instance()`. Así se conserva el tipo al recuperar la instancia o su clase.

## Inicio rápido

Para examinar datos de una clase importada basta con construir el wrapper alrededor del objeto.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

report = Reflection.instance(ReportService())
print(report.getAttribute("title"))
```

## Preparar un objeto importable

El caso completo al final utiliza ReportService del módulo compartido de la aplicación. La instancia existente es el objetivo: el reflector no construye otra.


<a id="reflectioninstance-method-init"></a>

### `__init__`

```text
def __init__(self, instance: T) -> None: ...
```

`instance` es obligatorio y debe ser un objeto, no una clase. Rechaza clases y objetos cuyo `instance.__class__.__module__` sea `builtins` o `abc` con `TypeError`; rechaza el módulo `__main__` con `ValueError`. No comprueba que el módulo indicado sea importable: una clase sintética con otro nombre de módulo también puede aceptarse. El ejemplo utiliza una clase definida en un archivo importable para poder recuperar su código fuente y evitar `__main__`. La construcción no realiza todavía los recorridos de atributos o métodos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(type(reflected).__name__)
```

## Identidad y metadatos

Estos métodos no requieren argumentos. Devuelven referencias o metadatos de la clase del objeto, no una copia del servicio.

`getClassName()`, `getModuleName()` y los nombres cualificados usan metadatos de identidad del reflector. `clearCache()` actualiza los nombres de clase y módulo después de renombrarlos externamente. Los miembros privados existentes conservan su prefijo original.

<a id="reflectioninstance-method-getinstance"></a>

### `getInstance`

```text
def getInstance(self) -> T: ...
```

Devuelve el mismo objeto reflejado (`T`).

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

Devuelve su clase (`type`).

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

Devuelve `__name__` de la clase como `str`.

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

Devuelve el módulo de la clase como `str`.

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

Concatena módulo y nombre simple de clase. No usa `__qualname__` para clases anidadas.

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

Devuelve el `__doc__` de la clase, o `None`; no el docstring de `__init__`.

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

Devuelve una tupla con las bases directas, no toda la jerarquía MRO.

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

Devuelve un diccionario de anotaciones de la clase. Los nombres privados propios se presentan sin el prefijo de mangling. No infiere tipos a partir de los valores ni convierte anotaciones en dependencias resueltas.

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

Devuelve la ruta del archivo de la clase (`str`), memoizada, o `None` cuando `inspect` genera `TypeError` u `OSError`.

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

Sin `method` o con un valor vacío devuelve el código de la clase. Con un nombre devuelve el código de un método clasificado en `getMethods()`, admitiendo nombres privados como `__sign`. Los dunder, incluido `__init__`, no pertenecen a esa lista y su consulta individual devuelve `None`. También devuelve `None` para un método ausente o si la fuente no se puede recuperar (`TypeError`/`OSError`). Cada variante se memoiza.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getSourceCode().splitlines()[0])
```

## Atributos del objeto

Recorre atributos almacenados en `__dict__` y slots con valor de toda la jerarquía de clases, excluyendo valores invocables. No evalúa propiedades calculadas ni inventa valores para slots vacíos.

Los diccionarios se almacenan y devuelven por referencia. Los prefijos son una clasificación de nombres de Python, no un control de acceso. Un privado propio como `_ReportService__secret` aparece como `__secret`; un privado heredado con otro prefijo puede clasificarse como protegido.

<a id="reflectioninstance-method-getattributes"></a>

### `getAttributes`

```text
def getAttributes(self) -> dict[str, Any]: ...
```

Combina públicos, protegidos, privados propios y dunder en `dict[str, Any]`.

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

Devuelve entradas que no empiezan con `_`.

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

Devuelve entradas con `_` que no fueron clasificadas como privadas propias o dunder.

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

Devuelve privados propios con nombres desmangleados.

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

Devuelve nombres que empiezan y terminan con `__`.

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

Alias de `getDunderAttributes()`; devuelve el mismo diccionario cacheado.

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

`name: str` es obligatorio. Comprueba el diccionario combinado o `hasattr(instance, name)` y devuelve `bool`; por ello también puede detectar variables de clase y propiedades. El recorrido del diccionario se ejecuta primero.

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

Devuelve un atributo almacenado en caché cuando existe; en otro caso llama a `getattr(instance, name, default)`, que puede evaluar descriptores. El valor predeterminado es `None`. Los privados usan sus nombres originales en el mapa en caché. Los errores de getter se propagan.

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

Obtiene el `__doc__` del valor del atributo, o `None`; no extrae comentarios de la declaración. `name` es obligatorio y admite privados propios. Lanza `AttributeError` si no existe.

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

`name` y `value` son obligatorios. Valida un identificador Python que no sea palabra reservada (`AttributeError`); rechaza valores callable (`TypeError`). Aplica mangling a privados propios, llama a `setattr`, vacía toda la caché y devuelve `True`. Las restricciones de setters o slots se conservan.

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

`name` es obligatorio. Elimina el atributo con `delattr`, invalida la caché y devuelve `True`. Considera ausente cualquier valor obtenido igual a `None`, así que también rechaza atributos existentes cuyo valor sea `None` con `AttributeError`. Puede fallar para propiedades sin deleter o atributos solo de clase.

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

## Filtrar métodos

Los filtros incluyen métodos heredados e invocables guardados en el diccionario de la instancia. Un atributo del objeto con el mismo nombre tiene prioridad. Los filtros leen los descriptores de clase sin ejecutarlos y clasifican las funciones de corrutina como asíncronas. Una función ordinaria que devuelve un awaitable aparece en el filtro síncrono.

Los privados propios se devuelven como `__sign`, sin el prefijo de clase. `getMethods()` excluye dunder y combina las categorías; no constituye un orden de ejecución. Los filtros no reciben argumentos y devuelven listas cacheadas de nombres, no métodos ligados.

<a id="reflectioninstance-method-getmethods"></a>

### `getMethods`

```text
def getMethods(self) -> list[str]: ...
```

Todos los métodos clasificados, sin dunder.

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

Nombres dunder de la clase, incluidos heredados. El recorrido recoge cualquier nombre `__...__` de `dir(cls)` antes de comprobar si es callable; por ello puede incluir entradas como `__module__`.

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

Alias de `getDunderMethods()`.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getMagicMethods())
```

### Métodos de instancia

<a id="reflectioninstance-method-getpublicmethods"></a>

`getPublicMethods(self) -> list[str]` — Devuelve métodos públicos, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicMethods())
```

<a id="reflectioninstance-method-getpublicsyncmethods"></a>

`getPublicSyncMethods(self) -> list[str]` — Devuelve métodos públicos síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicSyncMethods())
```

<a id="reflectioninstance-method-getpublicasyncmethods"></a>

`getPublicAsyncMethods(self) -> list[str]` — Devuelve métodos públicos asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicAsyncMethods())
```

<a id="reflectioninstance-method-getprotectedmethods"></a>

`getProtectedMethods(self) -> list[str]` — Devuelve métodos protegidos, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedMethods())
```

<a id="reflectioninstance-method-getprotectedsyncmethods"></a>

`getProtectedSyncMethods(self) -> list[str]` — Devuelve métodos protegidos síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedSyncMethods())
```

<a id="reflectioninstance-method-getprotectedasyncmethods"></a>

`getProtectedAsyncMethods(self) -> list[str]` — Devuelve métodos protegidos asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedAsyncMethods())
```

<a id="reflectioninstance-method-getprivatemethods"></a>

`getPrivateMethods(self) -> list[str]` — Devuelve métodos privados propios, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateMethods())
```

<a id="reflectioninstance-method-getprivatesyncmethods"></a>

`getPrivateSyncMethods(self) -> list[str]` — Devuelve métodos privados propios síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateSyncMethods())
```

<a id="reflectioninstance-method-getprivateasyncmethods"></a>

`getPrivateAsyncMethods(self) -> list[str]` — Devuelve métodos privados propios asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateAsyncMethods())
```

### Métodos de clase

<a id="reflectioninstance-method-getpublicclassmethods"></a>

`getPublicClassMethods(self) -> list[str]` — Devuelve métodos públicos, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicClassMethods())
```

<a id="reflectioninstance-method-getpublicclasssyncmethods"></a>

`getPublicClassSyncMethods(self) -> list[str]` — Devuelve métodos públicos síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicClassSyncMethods())
```

<a id="reflectioninstance-method-getpublicclassasyncmethods"></a>

`getPublicClassAsyncMethods(self) -> list[str]` — Devuelve métodos públicos asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicClassAsyncMethods())
```

<a id="reflectioninstance-method-getprotectedclassmethods"></a>

`getProtectedClassMethods(self) -> list[str]` — Devuelve métodos protegidos, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedClassMethods())
```

<a id="reflectioninstance-method-getprotectedclasssyncmethods"></a>

`getProtectedClassSyncMethods(self) -> list[str]` — Devuelve métodos protegidos síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedClassSyncMethods())
```

<a id="reflectioninstance-method-getprotectedclassasyncmethods"></a>

`getProtectedClassAsyncMethods(self) -> list[str]` — Devuelve métodos protegidos asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedClassAsyncMethods())
```

<a id="reflectioninstance-method-getprivateclassmethods"></a>

`getPrivateClassMethods(self) -> list[str]` — Devuelve métodos privados propios, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateClassMethods())
```

<a id="reflectioninstance-method-getprivateclasssyncmethods"></a>

`getPrivateClassSyncMethods(self) -> list[str]` — Devuelve métodos privados propios síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateClassSyncMethods())
```

<a id="reflectioninstance-method-getprivateclassasyncmethods"></a>

`getPrivateClassAsyncMethods(self) -> list[str]` — Devuelve métodos privados propios asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateClassAsyncMethods())
```

### Métodos estáticos

<a id="reflectioninstance-method-getpublicstaticmethods"></a>

`getPublicStaticMethods(self) -> list[str]` — Devuelve métodos públicos, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicStaticMethods())
```

<a id="reflectioninstance-method-getpublicstaticsyncmethods"></a>

`getPublicStaticSyncMethods(self) -> list[str]` — Devuelve métodos públicos síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicStaticSyncMethods())
```

<a id="reflectioninstance-method-getpublicstaticasyncmethods"></a>

`getPublicStaticAsyncMethods(self) -> list[str]` — Devuelve métodos públicos asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPublicStaticAsyncMethods())
```

<a id="reflectioninstance-method-getprotectedstaticmethods"></a>

`getProtectedStaticMethods(self) -> list[str]` — Devuelve métodos protegidos, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedStaticMethods())
```

<a id="reflectioninstance-method-getprotectedstaticsyncmethods"></a>

`getProtectedStaticSyncMethods(self) -> list[str]` — Devuelve métodos protegidos síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedStaticSyncMethods())
```

<a id="reflectioninstance-method-getprotectedstaticasyncmethods"></a>

`getProtectedStaticAsyncMethods(self) -> list[str]` — Devuelve métodos protegidos asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getProtectedStaticAsyncMethods())
```

<a id="reflectioninstance-method-getprivatestaticmethods"></a>

`getPrivateStaticMethods(self) -> list[str]` — Devuelve métodos privados propios, tanto sync como async.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateStaticMethods())
```

<a id="reflectioninstance-method-getprivatestaticsyncmethods"></a>

`getPrivateStaticSyncMethods(self) -> list[str]` — Devuelve métodos privados propios síncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateStaticSyncMethods())
```

<a id="reflectioninstance-method-getprivatestaticasyncmethods"></a>

`getPrivateStaticAsyncMethods(self) -> list[str]` — Devuelve métodos privados propios asíncronos.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPrivateStaticAsyncMethods())
```

## Firmas y edición de métodos

<a id="reflectioninstance-method-hasmethod"></a>

### `hasMethod`

```text
def hasMethod(self, name: str) -> bool: ...
```

Comprueba los métodos visibles en este objeto, incluidos los heredados y los invocables guardados en la instancia. Usa `getDunderMethods()` para nombres como `__init__`.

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

Devuelve `inspect.Signature` de una redefinición de instancia si existe, o del callable de clase. Admite nombres privados originales. Una función de método de instancia de la clase conserva su receptor en esta firma; un callable ya ligado sigue la vinculación Python. Los mapas de dependencias aplican reglas separadas para quitar el receptor. Un miembro no invocable lanza `AttributeError`.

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

Devuelve el docstring de una redefinición de instancia si existe, o del callable de clase, o `None`. Admite nombres privados y guarda resultados en caché. Los miembros ausentes o no invocables lanzan `AttributeError`.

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

Guarda el invocable en este objeto, actualiza la lista de métodos y devuelve `True`. Un identificador inválido o una palabra reservada de Python produce `AttributeError`, y un valor no invocable produce `TypeError`. Para pasar la instancia como receptor, enlaza la función con `types.MethodType`.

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

Requiere un método conocido y devuelve `None`. Elimina primero una redefinición de instancia; si no existe, elimina el método de la clase reflejada, afectando a sus demás instancias. Al quitar la redefinición reaparece el método de clase. Transforma correctamente los nombres privados originales. Un método ausente lanza `AttributeError`; eliminar en la clase no elimina una definición solo heredada.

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

Sin argumentos devuelve un `Signature` de Orionis para `__init__`. Sus mapas `resolved`, `unresolved` y `ordered` contienen objetos `Argument`; no son servicios ya construidos. Se memoiza. Consulta la guía de dependencias para la clasificación completa.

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

Con `method_name` obligatorio devuelve un `Signature` de Orionis para el método ligado al objeto y omite `self`. Comprueba `hasMethod()`, admite privados propios y memoiza por nombre. Lanza `AttributeError` para un método no clasificado. No llama al contenedor ni ejecuta el método.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.methodSignature("render"))
```

## Propiedades

La enumeración de `property` recorre solo `ReportService.__dict__`: no incluye propiedades heredadas ni nombres dunder `__...__`. Los getters no se ejecutan durante el recorrido. La consulta de una firma o docstring busca el descriptor con `getattr` sobre la clase y sí puede encontrar una propiedad heredada; `getProperty()` exige que aparezca en la lista propia.

<a id="reflectioninstance-method-getproperties"></a>

### `getProperties`

```text
def getProperties(self) -> list[str]: ...
```

Devuelve `list[str]` de propiedades propias de todas las visibilidades.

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

Devuelve una lista de nombres públicos propios.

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

Devuelve una lista de nombres protegidos propios.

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

Devuelve una lista de privados propios desmangleados.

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

`name` es obligatorio. Ejecuta el getter y devuelve su valor (`Any`). Admite privados propios; lanza `AttributeError` para una propiedad fuera de la lista. Las excepciones del getter se propagan.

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

`name` es obligatorio. Devuelve el `inspect.Signature` del getter `fget`, incluyendo `self`, sin ejecutarlo. Se memoiza; admite privados propios y lanza `AttributeError` si el miembro no es `property`. Un descriptor sin getter no puede inspeccionarse normalmente.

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

`name` es obligatorio. Devuelve el docstring del getter como `str`, o `""` si no hay docstring. Se memoiza y admite privados propios. Lanza `AttributeError` si no es una propiedad.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
print(reflected.getPropertyDocstring("caption"))
```

## Caché local y protocolo de diccionario

Las colecciones y las firmas son instantáneas memoizadas por wrapper. Una modificación externa del objeto o de su clase no refresca los resultados automáticamente. Las operaciones de escritura de este wrapper vacían su propia caché; otros wrappers del mismo objeto conservan sus instantáneas. No almacena nada en disco.

<a id="reflectioninstance-method-clearcache"></a>

### `clearCache`

```text
def clearCache(self) -> None: ...
```

Vacía todas las entradas y devuelve `None`; el próximo acceso vuelve a analizar los miembros.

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

Guarda `value` bajo `key` en la caché y devuelve `None`.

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

Devuelve una entrada, o `None` si no existe; no lanza `KeyError`.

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

Comprueba pertenencia de `key` en la caché, no la existencia de atributos.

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

Elimina la entrada si existe; un nombre ausente no falla. Devuelve `None`.


Usa prefijos propios para entradas auxiliares: escribir en claves internas como `attributes` o `methods` altera las lecturas del wrapper.

```python
from orionis.introspection import ReflectionInstance
from app.services.introspection_examples import ReportService

reflected = ReflectionInstance(ReportService())
reflected["report.count"] = 3
del reflected["report.count"]
print("report.count" in reflected)
```

## Inyección de dependencias

No registres un wrapper genérico sin indicar qué objeto refleja. En un controlador u otro componente resuelto por Orionis puedes inyectar el servicio real y construir la reflexión con esa instancia. Las anotaciones de reflexión describen dependencias; no las inyectan por sí solas.


El contrato de este wrapper es `IReflectionInstance`, importable desde `orionis.introspection.instances.contracts.reflection`. No elimina la necesidad de indicar el objeto objetivo: para inyectar un wrapper concreto debes proporcionar una instancia o una fábrica configurada para ese objetivo mediante tu proveedor.

[Firmas de dependencias](/es/utilities/introspection/dependencies-and-discovery) · [Reflexión de módulos](/es/utilities/introspection/modules).


## Ejemplo completo en la aplicación existente

Primero guarda el módulo compartido `app/services/introspection_examples.py` mostrado en [la introducción](/es/utilities/introspection#modulo-compartido-de-la-aplicacion). Contiene las clases y funciones importables usadas por el caso siguiente. Si esos nombres ya existen en tu proyecto, utiliza otros y ajusta sus imports; no sobrescribas código existente.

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

Ejecuta este caso con la CLI de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_instances.py --no-panel --verbosity 1
```

Debe ejecutar **un caso aprobado**. La CLI proporciona la aplicación y sus servicios; `unittest.main()` no realiza ese arranque. El caso inspecciona solo código conocido, conserva la fuente en archivos importables y restaura las mutaciones que realiza. No uses los reflectores para aceptar o ejecutar código proporcionado por un cliente.
