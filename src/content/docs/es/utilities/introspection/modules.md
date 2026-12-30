---
title: "ReflectionModule"
description: "Inspeccionar clases, constantes, funciones e imports de módulos Python."
editUrl: true
lastUpdated: false
---

Estas guías se ejecutan dentro de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Ejecuta los comandos desde su raíz. No se crea otra aplicación, no se inicia otro loop y no se cambian sus proveedores ni dependencias.


`ReflectionModule` importa un módulo Python y clasifica los objetos presentes en su espacio de nombres: clases, constantes, funciones y módulos importados. Úsalo para inspeccionar extensiones o construir un catálogo de componentes cargados. A diferencia del análisis de archivos de `ModuleInspector`, su construcción **puede ejecutar el código del módulo** mediante el sistema normal de importación de Python.

## Inicio rápido


## Módulo de ejemplo

El caso completo al final utiliza el módulo compartido conocido y restaura el atributo temporal del módulo.


<a id="reflectionmodule-method-init"></a>

### `__init__`

```text
def __init__(self, module: str) -> None: ...
```

`module` es una cadena obligatoria con el nombre importable, no una ruta de archivo ni un objeto módulo. Una cadena vacía, solo espacios o un valor de otro tipo genera `TypeError`. Cualquier excepción producida durante la importación se envuelve en `TypeError`, conservando la causa original. No recarga un módulo ya presente en `sys.modules`.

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

No recibe argumentos. Devuelve el objeto módulo importado (`object` en la firma), compartido con otros consumidores de ese módulo.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getModule())
```

## Clases y alias de clases

Se considera clase cualquier valor `isinstance(value, type)` presente en el módulo. Incluye clases importadas: no exige que `value.__module__` coincida con el módulo inspeccionado. Las claves son los nombres de sus variables o alias en ese módulo; no necesariamente `Class.__name__`.

<a id="reflectionmodule-method-getclasses"></a>

### `getClasses`

```text
def getClasses(self) -> dict: ...
```

Sin argumentos devuelve `dict` de todas las clases y sus alias, incluidos nombres con `_`.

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

Sin argumentos devuelve `dict` con nombres que no comienzan con `_`.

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

Sin argumentos devuelve `dict` con nombres que empiezan con `_`, pero no con `__`.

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

Sin argumentos devuelve `dict` con nombres que empiezan con `__` y no terminan con `__`. Son nombres de módulo, sin mangling de clase.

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

`class_name` es obligatorio. Devuelve `bool` indicando si ese nombre está en `getClasses()`.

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

`class_name` es obligatorio. Devuelve el objeto clase o `None` si no existe. No construye una instancia.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getClass("ReportService"))
```

## Constantes

La clasificación considera constante cualquier nombre que cumpla `str.isupper()` y cuyo valor no sea callable. No verifica `Final` ni impide modificarlo. Los métodos devuelven los valores reales, no copias; una constante puede contener una lista u otro objeto mutable.

<a id="reflectionmodule-method-getconstant"></a>

### `getConstant`

```text
def getConstant(self, constant_name: str) -> object | None: ...
```

`constant_name` es obligatorio. Devuelve el valor (`object`) o `None` si falta; una constante cuyo valor sea `None` produce el mismo resultado.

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

Sin argumentos devuelve `dict` con todas las constantes reconocidas, incluidas las que empiezan con guiones bajos.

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

Sin argumentos devuelve `dict` de constantes sin prefijo `_`.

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

Sin argumentos devuelve `dict` de constantes con un `_` inicial y sin `__` inicial.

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

Sin argumentos devuelve `dict` de constantes con `__` inicial y sin `__` final.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateConstants())
```

## Funciones sync y async

Los filtros incluyen solamente instancias de `types.FunctionType`: funciones Python propias o importadas. No incluyen clases, métodos ligados, callables de objeto ni funciones builtin. La separación async usa `inspect.iscoroutinefunction`; no ejecuta las funciones ni inspecciona el valor que devolverían. Un generador asíncrono no es una función de corrutina y queda en el filtro sync.

Todos estos métodos no reciben argumentos y devuelven `dict` de nombre a función. Para ejecutar una función async debes invocarla y esperar su resultado en tu flujo asíncrono.

<a id="reflectionmodule-method-getfunctions"></a>

### `getFunctions`

```text
def getFunctions(self) -> dict: ...
```

Devuelve todas las funciones Python, de cualquier visibilidad.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getFunctions())
```

<a id="reflectionmodule-method-getpublicfunctions"></a>

`getPublicFunctions(self) -> dict` — Devuelve funciones públicas, sync y async.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPublicFunctions())
```

<a id="reflectionmodule-method-getpublicsyncfunctions"></a>

`getPublicSyncFunctions(self) -> dict` — Devuelve funciones públicas síncronas.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPublicSyncFunctions())
```

<a id="reflectionmodule-method-getpublicasyncfunctions"></a>

`getPublicAsyncFunctions(self) -> dict` — Devuelve funciones públicas asíncronas.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPublicAsyncFunctions())
```

<a id="reflectionmodule-method-getprotectedfunctions"></a>

`getProtectedFunctions(self) -> dict` — Devuelve funciones protegidas, sync y async.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getProtectedFunctions())
```

<a id="reflectionmodule-method-getprotectedsyncfunctions"></a>

`getProtectedSyncFunctions(self) -> dict` — Devuelve funciones protegidas síncronas.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getProtectedSyncFunctions())
```

<a id="reflectionmodule-method-getprotectedasyncfunctions"></a>

`getProtectedAsyncFunctions(self) -> dict` — Devuelve funciones protegidas asíncronas.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getProtectedAsyncFunctions())
```

<a id="reflectionmodule-method-getprivatefunctions"></a>

`getPrivateFunctions(self) -> dict` — Devuelve funciones privadas, sync y async.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateFunctions())
```

<a id="reflectionmodule-method-getprivatesyncfunctions"></a>

`getPrivateSyncFunctions(self) -> dict` — Devuelve funciones privadas síncronas.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateSyncFunctions())
```

<a id="reflectionmodule-method-getprivateasyncfunctions"></a>

`getPrivateAsyncFunctions(self) -> dict` — Devuelve funciones privadas asíncronas.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getPrivateAsyncFunctions())
```

## Imports y código fuente

<a id="reflectionmodule-method-getimports"></a>

### `getImports`

```text
def getImports(self) -> dict: ...
```

Sin argumentos devuelve `dict` de nombres cuyo valor es un objeto `ModuleType`. `import math` aparece como `math`; `from pathlib import Path` no aparece como import de módulo, aunque `Path` sí aparece en las clases. No analiza sentencias del archivo.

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

Sin argumentos devuelve `str` mediante `inspect.getfile` y memoiza la ruta. Propaga `TypeError` para módulos sin archivo inspeccionable, como algunos módulos builtin o creados dinámicamente.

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

Sin argumentos abre `getFile()` como UTF-8, devuelve el contenido completo (`str`) y lo memoiza. Los errores de archivo, decodificación o inspección se envuelven en `ValueError` conservando la causa.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
print(reflected.getSourceCode().splitlines()[0])
```

## Modificar el espacio de nombres

Estas operaciones modifican el objeto módulo en memoria para todos sus consumidores. No editan el archivo Python ni actualizan referencias que otro módulo ya haya importado. Úsalas cuando una extensión realmente necesite registrar o retirar un alias de clase durante su inicialización.

<a id="reflectionmodule-method-setclass"></a>

### `setClass`

```text
def setClass(self, class_name: str, cls: type) -> bool: ...
```

Requiere una clase (en otro caso `TypeError`) y un identificador válido no reservado (en otro caso `ValueError`). Asigna o sustituye el alias del módulo, limpia todas las categorías locales en caché y devuelve `True`.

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

Elimina un alias de clase existente, limpia todas las categorías locales en caché y devuelve `True`. Los nombres ausentes de `getClasses()` lanzan `ValueError`.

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

## Caché del wrapper

Los diccionarios de resultados se memoizan y se devuelven por referencia. No los modifiques como si fueran copias independientes. Cada wrapper tiene su caché; los cambios externos del módulo no la invalidan. El protocolo de diccionario maneja esta caché, no los atributos del módulo. No escribe archivos.

<a id="reflectionmodule-method-clearcache"></a>

### `clearCache`

```text
def clearCache(self) -> None: ...
```

Elimina todos los resultados locales en caché y devuelve `None`. No recarga el módulo ni limpia la caché de imports de Python.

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

Guarda `value` bajo `key: str` y devuelve `None`.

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

Consulta `key: str` y devuelve el valor o `None`; no lanza `KeyError`.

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

Devuelve si `key: str` está en la caché.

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

Elimina `key: str` si existe; devuelve `None` y no falla para una clave ausente.


Evita escribir claves internas como `classes` o `functions`: intervienen directamente en las lecturas del wrapper.

```python
from orionis.introspection import ReflectionModule

reflected = ReflectionModule("app.services.introspection_examples")
reflected["report.count"] = 3
del reflected["report.count"]
print("report.count" in reflected)
```

## Uso desde componentes con inyección

El módulo objetivo es un dato de tu aplicación. Puedes encapsular la construcción del wrapper en un servicio e inyectar ese servicio mediante Orionis. No hay que registrar una instancia genérica de `ReflectionModule` sin un nombre de módulo, ni la reflexión constituye un registro automático de plugins.


El contrato del wrapper es `IReflectionModule`, importable desde `orionis.introspection.modules.contracts.reflection`. Si deseas inyectar ese contrato, registra explícitamente una instancia o fábrica que construya el wrapper para el nombre de módulo elegido.

[Descubrir módulos y cargar clases](/es/utilities/introspection/module-discovery).


## Ejemplo completo en la aplicación existente

Primero guarda el módulo compartido `app/services/introspection_examples.py` mostrado en [la introducción](/es/utilities/introspection#modulo-compartido-de-la-aplicacion). Contiene las clases y funciones importables usadas por el caso siguiente. Si esos nombres ya existen en tu proyecto, utiliza otros y ajusta sus imports; no sobrescribas código existente.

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

Ejecuta este caso con la CLI de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_modules.py --no-panel --verbosity 1
```

Debe ejecutar **un caso aprobado**. La CLI proporciona la aplicación y sus servicios; `unittest.main()` no realiza ese arranque. El caso inspecciona solo código conocido, conserva la fuente en archivos importables y restaura las mutaciones que realiza. No uses los reflectores para aceptar o ejecutar código proporcionado por un cliente.
