---
title: "ReflectionAbstract"
description: "Inspección, clasificación, firmas y modificación de clases abstractas."
editUrl: true
lastUpdated: false
---

Estas guías se ejecutan dentro de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Ejecuta los comandos desde su raíz. No se crea otra aplicación, no se inicia otro loop y no se cambian sus proveedores ni dependencias.


`ReflectionAbstract` inspecciona una clase **sin crear una instancia**. Permite construir catálogos de acciones, verificar convenciones y consultar firmas para herramientas de desarrollo. También puede modificar datos y eliminar métodos de la clase original.

El caso nativo completo al final utiliza el módulo compartido importable. Recuperar el código fuente requiere un archivo real; una clase interactiva puede no tener fuente recuperable.

## Construcción y caso de ejemplo

<a id="reflectionabstract-method-init"></a>

```text
__init__(self, abstract: type) -> None
```

`abstract` es obligatorio y debe satisfacer `inspect.isabstract()`: heredar de `ABC` sin métodos abstractos pendientes no basta. Una clase no abstracta produce `TypeError`; una entrada incorrecta sin `__name__` también puede producir `AttributeError` al construir el mensaje de error. No intenta instanciar el contrato.


Importa desde `orionis.introspection`; también existe la ruta directa `orionis.introspection.abstract.reflection`. Los métodos de consulta son síncronos, aunque los miembros inspeccionados puedan ser `async`.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(type(reflected).__name__)
```

## Alcance de la clasificación

El escaneo recorre **solo `Clase.__dict__`**, no la MRO. Los getters de colecciones excluyen miembros heredados; `getBaseClasses()` permite visitar las bases explícitamente. Un campo creado con `self.campo` no es un dato de clase, y una anotación sin valor no aparece entre los atributos.

La separación distingue datos, `property`, `staticmethod`, `classmethod` y otros callables. No comprueba que todo callable sea una función de instancia convencional. Para decidir async utiliza `inspect.iscoroutinefunction()`, no ejecuta el miembro: un generador asíncrono o una función síncrona que devuelve un awaitable no se convierten por eso en corrutinas.

Los nombres públicos no comienzan con `_`; los protegidos usan `_`; los privados se reconocen por el prefijo de mangling de la clase y se presentan como `__nombre`. Los dunder terminan también en `__` y se consultan aparte. La normalización reproduce el prefijo que Python genera al quitar los `_` iniciales del nombre de la clase.

Usa nombres privados tal como están escritos en el código (`"__sign"`), no `"_ReportContract__sign"`. La clasificación compara prefijos, no aplica un control de acceso ni impide usar un miembro privado.

## Identidad, documentación y fuente

<a id="reflectionabstract-method-getclass"></a>

**`getClass`**

```text
getClass(self) -> type
```

Devuelve el objeto de clase original (`type`), sin construirlo.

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

Devuelve `__name__` como `str`, sin ámbitos contenedores. `clearCache()` lo actualiza después de renombrar.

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

Devuelve el nombre del módulo como `str`; `clearCache()` lo actualiza después de modificar `__module__`.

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

Devuelve `modulo.NombreClase` como `str`, con los nombres capturados al construir el wrapper. No agrega los ámbitos de una clase anidada.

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

Devuelve `__doc__` o `None`; no aplica limpieza ni hereda la documentación de otra clase.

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

Devuelve una lista de bases directas (`type`); no recorre la MRO completa.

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

No recibe argumentos. Devuelve el código de toda la clase como `str`, mediante `inspect.getsource()`. Convierte `OSError` y `TypeError` en `ValueError` cuando no puede recuperarlo. No permite seleccionar un método.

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

Devuelve la ruta del archivo de la clase como `str`. Convierte el `TypeError` de `inspect.getfile()` en `ValueError`; no garantiza que el archivo siga existiendo.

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

Devuelve un `dict` de anotaciones de la clase, incluso campos anotados sin valor. Quita el prefijo de clase de los nombres privados y no analiza las anotaciones de métodos.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getAnnotations())
```

## Datos de clase

<a id="reflectionabstract-method-hasattribute"></a>

**`hasAttribute`**

```text
hasAttribute(self, attribute: str) -> bool
```

`attribute` es el nombre obligatorio de un dato declarado en la clase. Devuelve `bool`; no incluye métodos, propiedades, miembros heredados ni valores creados únicamente por el constructor.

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

`attribute` es obligatorio. Busca únicamente en el diccionario de datos clasificados y devuelve el valor, o `None` si falta. No admite argumento `default`. Usa `hasAttribute()` para distinguir un valor `None` de un dato inexistente.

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

Devuelve un `dict` con datos públicos, protegidos, privados normalizados y dunder no excluidos, en ese orden de combinación. No contiene campos de instancias ni anotaciones sin valor.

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

Devuelve un `dict` de datos cuyos nombres no comienzan con `_`.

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

Devuelve un `dict` de datos con `_` inicial que no son privados ni dunder.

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

Devuelve un `dict` de datos privados. Sus claves conservan `__` pero omiten el prefijo de clase que introduce Python.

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

Devuelve un `dict` de datos `__nombre__` personalizados. La implementación excluye metadatos de Python como `__dict__`, `__module__`, `__doc__` y `__annotations__`.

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

Alias de `getDunderAttributes()`; devuelve el mismo diccionario almacenado.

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

`name` debe ser un identificador Python válido que no sea palabra reservada (`ValueError` en caso contrario). `value` es obligatorio y no puede ser callable (`TypeError`). Modifica la clase original y devuelve `True`; admite `__privados`. No valida anotaciones ni actualiza `__abstractmethods__`.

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

`name` identifica un dato propio, usando su nombre original si es privado. Elimina el atributo real y devuelve `True`. Si no está en la clasificación de datos, lanza `ValueError`; las restricciones del metatipo pueden propagarse.


Aunque el error de `setAttribute()` para callables menciona `setMethod`, **`ReflectionAbstract` no implementa `setMethod`**. No hay un método de este wrapper para añadir funciones.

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

## Métodos de instancia

<a id="reflectionabstract-method-getmethods"></a>

**`getMethods`**

```text
getMethods(self) -> list[str]
```

Devuelve `list[str]`: métodos de instancia, de clase y estáticos, cada categoría ordenada por visibilidad pública, protegida y privada. Excluye propiedades y dunder; no ordena alfabéticamente.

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

Devuelve `list[str]` de métodos de instancia públicos, incluyendo síncronos y asíncronos. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de instancia públicos que no son funciones de corrutina. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de instancia públicos que cumplen `inspect.iscoroutinefunction()`. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de instancia protegidos, incluyendo síncronos y asíncronos. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de instancia protegidos que no son funciones de corrutina. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de instancia protegidos que cumplen `inspect.iscoroutinefunction()`. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de instancia privados, incluyendo síncronos y asíncronos. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de instancia privados que no son funciones de corrutina. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de instancia privados que cumplen `inspect.iscoroutinefunction()`. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateAsyncMethods())
```

## Métodos de clase

<a id="reflectionabstract-method-getpublicclassmethods"></a>

**`getPublicClassMethods`**

```text
getPublicClassMethods(self) -> list[str]
```

Devuelve `list[str]` de métodos de clase (`@classmethod`) públicos, incluyendo síncronos y asíncronos. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de clase (`@classmethod`) públicos que no son funciones de corrutina. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de clase (`@classmethod`) públicos que cumplen `inspect.iscoroutinefunction()`. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de clase (`@classmethod`) protegidos, incluyendo síncronos y asíncronos. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de clase (`@classmethod`) protegidos que no son funciones de corrutina. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de clase (`@classmethod`) protegidos que cumplen `inspect.iscoroutinefunction()`. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de clase (`@classmethod`) privados, incluyendo síncronos y asíncronos. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de clase (`@classmethod`) privados que no son funciones de corrutina. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos de clase (`@classmethod`) privados que cumplen `inspect.iscoroutinefunction()`. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateClassAsyncMethods())
```

## Métodos estáticos

<a id="reflectionabstract-method-getpublicstaticmethods"></a>

**`getPublicStaticMethods`**

```text
getPublicStaticMethods(self) -> list[str]
```

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) públicos, incluyendo síncronos y asíncronos. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) públicos que no son funciones de corrutina. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) públicos que cumplen `inspect.iscoroutinefunction()`. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) protegidos, incluyendo síncronos y asíncronos. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) protegidos que no son funciones de corrutina. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) protegidos que cumplen `inspect.iscoroutinefunction()`. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) privados, incluyendo síncronos y asíncronos. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) privados que no son funciones de corrutina. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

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

Devuelve `list[str]` de métodos estáticos (`@staticmethod`) privados que cumplen `inspect.iscoroutinefunction()`. Los resultados usan `__nombre`, sin el prefijo de clase. No ejecuta los métodos. No recibe argumentos.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getPrivateStaticAsyncMethods())
```

## Existencia, cambios y métodos dunder

<a id="reflectionabstract-method-hasmethod"></a>

**`hasMethod`**

```text
hasMethod(self, name: str) -> bool
```

`name` es obligatorio; devuelve `bool` para métodos propios de instancia, clase o estáticos. Usa nombres privados sin mangling. Los dunder se consultan por separado y aquí devuelven `False`.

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

Elimina de la clase el método propio `name` y devuelve `True`; si no aparece en `hasMethod()`, lanza `ValueError`. Admite privados y descriptores estáticos/de clase. No sirve para borrar dunder ni métodos heredados.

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

Devuelve `list[str]` de callables propios `__nombre__` que no son properties, staticmethods ni classmethods. Incluye `__init__` si se declaró en la clase.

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

Alias de `getDunderMethods()`; devuelve la misma lista almacenada.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.getMagicMethods())
```

## Propiedades sin construir la clase

<a id="reflectionabstract-method-getproperties"></a>

**`getProperties`**

```text
getProperties(self) -> list[str]
```

Devuelve `list[str]` de descriptores `property` propios. Conserva el orden de declaración, normaliza los privados y no ejecuta los getters.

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

Devuelve `list[str]` de propiedades públicas.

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

Devuelve `list[str]` de propiedades protegidas.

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

Devuelve `list[str]` de propiedades privadas usando su nombre original.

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

`name` es obligatorio. Devuelve `inspect.Signature` del getter `fget`, incluido `self`, sin ejecutarlo. Admite privados e incluso propiedades heredadas accesibles por `getattr()`. Lanza `ValueError` si falta y `TypeError` si no es `property` o no puede inspeccionarse su getter.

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

`name` es obligatorio. Devuelve `str | None` con el docstring de `fget`; sin getter devuelve `None`. Admite privados y propiedades heredadas. Lanza `ValueError` si falta y `TypeError` si el atributo no es `property`.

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

## Firmas e información para dependencias

<a id="reflectionabstract-method-getmethodsignature"></a>

**`getMethodSignature`**

```text
getMethodSignature(self, name: str) -> inspect.Signature
```

`name` es obligatorio. Devuelve `inspect.Signature` sin invocar el método: conserva `self` en métodos de instancia y omite `cls` al obtener un classmethod ligado. Lanza `ValueError` si el nombre no está clasificado, `TypeError` si dejó de ser callable; también pueden propagarse errores de inspección.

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

Devuelve el `Signature` de Orionis para las dependencias de `__init__`, sin construir la clase. Sus mapas `resolved`, `unresolved` y `ordered` contienen `Argument`. No es `inspect.Signature` ni resuelve instancias de servicios.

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

`method_name` es obligatorio. Devuelve el `Signature` de dependencias de un método propio; quita `self`/`cls` y clasifica sus argumentos sin ejecutarlo. Lanza `AttributeError` si `hasMethod()` es falso; los errores del analizador se propagan. Admite privados.


Estos dos últimos métodos delegan en [ReflectDependencies](/es/utilities/introspection/dependencies-and-discovery). `resolved` significa que existe información suficiente de tipo o valor predeterminado; no implica que se haya creado o registrado un servicio. El argumento requerido builtin `item_id: int` permanece sin resolver, mientras que `mode="brief"` tiene un valor predeterminado conocido.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
print(reflected.methodSignature("render"))
```

## Caché local y operadores de acceso

El primer getter de miembros realiza el escaneo; las listas y diccionarios devueltos son los objetos almacenados, no copias defensivas. No los modifiques para «editar» la clase: eso altera la vista en caché y puede producir resultados incoherentes. Usa los métodos de modificación o crea una copia de la respuesta.

Los métodos de mutación invalidan clasificaciones y firmas de miembros, actualizan el estado de métodos abstractos de Python e invalidan firmas de dependencias y planes de invocación compartidos. Los cambios externos requieren `clearCache()`.

Los nombres de clase y módulo se actualizan al invalidar. El prefijo privado conserva el nombre de declaración original, porque Python no vuelve a transformar los miembros al renombrar la clase. El docstring se lee directamente.

Los operadores siguientes acceden a **la caché del wrapper**, no a los atributos de la clase. Usa claves propias que no coincidan con las internas (`attributes`, `methods`, etc.); sobrescribir o borrar claves internas puede romper la consistencia del escaneo.

<a id="reflectionabstract-method-setitem"></a>

**`__setitem__`**

```text
__setitem__(self, key: str, value: object) -> None
```

Guarda `value` bajo la clave obligatoria `key`; devuelve `None`. No modifica la clase.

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

Devuelve el valor bajo `key` o `None` si no existe; no lanza `KeyError`. Una clave guardada con `None` se distingue usando `in`.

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

Devuelve `bool` indicando si `key` está almacenada, incluso cuando su valor es `None`.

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

Elimina `key`, devuelve `None` e ignora claves inexistentes.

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

Devuelve `None`, limpia todas las entradas locales y actualiza metadatos de identidad. También invalida firmas de dependencias y planes de invocación compartidos. Otros reflectores conservan sus cachés locales. No revierte las mutaciones.

```python
from orionis.introspection import ReflectionAbstract
from app.services.introspection_examples import ReportContract

reflected = ReflectionAbstract(ReportContract)
reflected["report.count"] = 3
reflected.clearCache()
print("report.count" in reflected)
```

## Integración con inyección de dependencias

El wrapper necesita saber **qué clase inspeccionar**. No supongas que anotar un parámetro como `ReflectionAbstract` selecciona automáticamente el contrato o componente de tu aplicación. Construye el reflector cuando conoces la clase, o encapsúlalo en un servicio propio que el contenedor pueda resolver. No existe un binding nativo que elija esa clase por ti.


Aquí se inyecta `ReportCatalog`, un servicio de la aplicación con constructor sin argumentos. El catálogo crea explícitamente el reflector y devuelve una copia de la lista. La inyección en el constructor de otro servicio funciona con la misma anotación `catalog: ReportCatalog`. El acceso directo sigue siendo válido fuera de controladores. Consulta [el contenedor](/es/application/container) para los registros, ciclos de vida y contratos personalizados.

## Errores y límites que conviene conocer

Leer una firma o clasificar miembros no invoca los métodos inspeccionados ni valida datos según sus anotaciones. Consultar propiedades, acceder a descriptores y evaluar anotaciones puede ejecutar código Python; inspecciona objetivos confiables. Los cambios son reales y afectan a todos los usuarios de la clase dentro del proceso; no crean una copia y no se revierten al borrar el reflector. Una operación puede fallar por restricciones de descriptores o metaclases, y esas excepciones se propagan.

No hay separación entre métodos abstractos y concretos en los getters de métodos: ambos aparecen según su visibilidad y descriptor. El wrapper no llama a `abc.update_abstractmethods()` tras una modificación.

Un nombre que `getDunderMethods()` devuelve no es válido automáticamente para `hasMethod()`, `removeMethod()`, `getMethodSignature()` ni `methodSignature()`: esas operaciones usan la lista de métodos no dunder. Las propiedades se consultan mediante sus APIs específicas.

Limpia las cachés tras modificar intencionalmente firma, anotaciones o valores predeterminados. Esto invalida el análisis compartido; cada reflector existente debe limpiar sus resultados locales antes de reutilizarlos. Consulta [reflexión de dependencias](/es/utilities/introspection/dependencies-and-discovery).

## Ejemplo completo en la aplicación existente

Primero guarda el módulo compartido `app/services/introspection_examples.py` mostrado en [la introducción](/es/utilities/introspection#modulo-compartido-de-la-aplicacion). Contiene las clases y funciones importables usadas por el caso siguiente. Si esos nombres ya existen en tu proyecto, utiliza otros y ajusta sus imports; no sobrescribas código existente.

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

Ejecuta este caso con la CLI de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_abstract_classes.py --no-panel --verbosity 1
```

Debe ejecutar **un caso aprobado**. La CLI proporciona la aplicación y sus servicios; `unittest.main()` no realiza ese arranque. El caso inspecciona solo código conocido, conserva la fuente en archivos importables y restaura las mutaciones que realiza. No uses los reflectores para aceptar o ejecutar código proporcionado por un cliente.
