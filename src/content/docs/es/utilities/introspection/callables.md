---
title: "ReflectionCallable"
description: "Inspecciona funciones y métodos: identidad, fuente, firmas, dependencias y caché del wrapper."
editUrl: true
lastUpdated: false
---

Estas guías se ejecutan dentro de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Ejecuta los comandos desde su raíz. No se crea otra aplicación, no se inicia otro loop y no se cambian sus proveedores ni dependencias.


`ReflectionCallable` envuelve una función sin ejecutarla. Úsalo para construir un catálogo de handlers, consultar sus argumentos o generar información de diagnóstico. Tiene diez métodos públicos y cinco métodos especiales propios, incluido el constructor.

## Construcción e importación

<a id="reflectioncallable-method-init"></a>

**`__init__(self, fn: Callable) -> None`** recibe un objetivo obligatorio y devuelve `None` al inicializar el wrapper. Importa la clase desde `orionis.introspection`; su módulo de definición es `orionis.introspection.callables.reflection`.

Admite funciones Python, lambdas y métodos ligados. También admite un objeto callable con `__code__`, pero después lee `__name__`, `__module__` y `__doc__`: esos atributos deben existir. No acepta cualquier objeto por el solo hecho de implementar `__call__`. Una clase ordinaria sin `__code__`, una función builtin o un callable sin `__code__` produce `TypeError`; un objeto admitido por ese filtro pero sin sus metadatos puede producir `AttributeError`.


`Reflection.callable(fn)` crea el mismo tipo de wrapper. No existe configuración global ni un proveedor propio del componente.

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

## Identidad y documentación

El constructor captura nombre, módulo y docstring del callable. `clearCache()` actualiza los tres desde el destino y limpia la caché de metadatos.

<a id="reflectioncallable-method-getcallable"></a>

**`getCallable(self) -> Callable`** devuelve exactamente el objetivo original, conservando la identidad y el binding de un método ligado.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getCallable())
```

<a id="reflectioncallable-method-getname"></a>

**`getName(self) -> str`** devuelve el `__name__` capturado, no `__qualname__`.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getName())
```

<a id="reflectioncallable-method-getmodulename"></a>

**`getModuleName(self) -> str`** devuelve el `__module__` capturado al construir el wrapper.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getModuleName())
```

<a id="reflectioncallable-method-getmodulewithcallablename"></a>

**`getModuleWithCallableName(self) -> str`** concatena `módulo + "." + nombre`. Para métodos no incorpora el nombre de su clase ni reconstruye una ruta importable completa; no lo uses como identificador global único de todos los handlers.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getModuleWithCallableName())
```

<a id="reflectioncallable-method-getdocstring"></a>

**`getDocstring(self) -> str`** devuelve el `__doc__` original sin normalizar su indentación, o `""` si no tenía docstring.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getDocstring().strip().splitlines()[0])
```

## Archivo y código fuente

<a id="reflectioncallable-method-getsourcecode"></a>

**`getSourceCode(self) -> str`** obtiene `inspect.getsource(fn)` y cachea el texto, incluida su indentación. Convierte un `OSError` de recuperación en `AttributeError`, conservando la causa. Otros errores de inspección pueden propagarse.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getSourceCode().splitlines()[0])
```

<a id="reflectioncallable-method-getfile"></a>

**`getFile(self) -> str`** devuelve y cachea `inspect.getfile(fn)`. Es la ruta que Python asocia al código; no realiza una normalización adicional ni garantiza que un archivo sintético exista. Propaga errores de inspección, como `TypeError` cuando no puede determinarse un archivo.

Conserva las funciones inspeccionadas en un archivo `.py` importable, como el módulo compartido de la aplicación. Una consola interactiva o código generado dinámicamente puede tener una firma legible y aun así no disponer de fuente recuperable.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getFile())
```

## Firma Python y dependencias Orionis

<a id="reflectioncallable-method-getsignature"></a>

**`getSignature(self) -> inspect.Signature`** devuelve y cachea `inspect.signature(fn)`: parámetros, tipos, valores predeterminados y anotación de retorno. No elimina parámetros de una función no ligada manualmente; Python aplica el binding cuando el objetivo es un método ligado. En Python 3.14, una anotación nativa diferida no disponible que provoca `NameError` desencadena otra inspección con formato `FORWARDREF`; los nombres desconocidos quedan como valores `ForwardRef`. Otros fallos de inspección o evaluación de anotaciones pueden propagarse.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getSignature())
```

<a id="reflectioncallable-method-getdependencies"></a>

**`getDependencies(self) -> Signature`** delega en `ReflectDependencies(fn).callableSignature()` y cachea el resultado. `Signature` aquí es la entidad de Orionis, no `inspect.Signature`. Clasifica los argumentos resueltos/no resueltos y su orden; no construye servicios, valida payloads ni invoca el objetivo.


Las referencias futuras, valores predeterminados, schemas, parámetros variádicos y errores se detallan en [Dependencias y firmas](/es/utilities/introspection/dependencies-and-discovery). Para ejecutar un servicio con estos argumentos utiliza el [contenedor](/es/application/container/bindings-and-invocation).

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
print(reflected.getDependencies())
```

## Protocolo de caché y limpieza

El wrapper tiene una caché compartida entre sus cálculos y los valores guardados con corchetes. Los argumentos `key` son claves de esa caché, no nombres de atributos de la función. Los métodos especiales no añaden validación sobre el diccionario subyacente.

<a id="reflectioncallable-method-getitem"></a>

**`__getitem__(self, key: str) -> object | None`** devuelve el valor almacenado o `None` si falta la clave; no lanza `KeyError` por ausencia.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectioncallable-method-setitem"></a>

**`__setitem__(self, key: str, value: object) -> None`** guarda cualquier valor en la caché del wrapper. No modifica la función.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
print(reflected["report.count"])
```

<a id="reflectioncallable-method-contains"></a>

**`__contains__(self, key: str) -> bool`** comprueba si existe una clave, aunque su valor almacenado sea `None`.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
print("report.count" in reflected)
```

<a id="reflectioncallable-method-delitem"></a>

**`__delitem__(self, key: str) -> None`** elimina una entrada si existe; eliminar una clave ausente no produce error.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
del reflected["report.count"]
print("report.count" in reflected)
```

<a id="reflectioncallable-method-clearcache"></a>

**`clearCache(self) -> None`** limpia entradas locales calculadas/personalizadas e invalida firmas de dependencias y planes de invocación compartidos. Las lecturas diferidas vuelven a calcularse sin modificar el destino. Actualiza el nombre, módulo y docstring desde el destino.


Usa claves propias como `app.note`. Las claves `source_code`, `file`, `signature` y `dependencies` pertenecen a los cálculos internos: sobrescribirlas puede sustituir su resultado por un valor incompatible. Los mapas y entidades devueltos por el análisis de dependencias pueden compartir referencias; consulta sus reglas de caché antes de modificarlos.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report

reflected = ReflectionCallable(describe_report)
reflected["report.count"] = 3
reflected.clearCache()
print("report.count" in reflected)
```

## Integración e inyección de dependencias

No existe un objetivo implícito que el contenedor deba inspeccionar. Construye `ReflectionCallable(handler)` cuando conozcas el handler o inyecta un servicio propio que lo reciba explícitamente.


Un servicio concreto de la aplicación puede construir un wrapper para un handler conocido, como hace explícitamente el caso completo siguiente. Si deliberadamente necesitas inyectar un wrapper preparado, registra esa instancia con `app.instance(ReflectionCallable, wrapper)`; eso liga un objetivo concreto y comparte su caché según ese binding. El contrato `IReflectionCallable` requiere un binding explícito si eliges utilizarlo. No hay registro nativo que determine qué función debe envolver.

```python
from orionis.introspection import ReflectionCallable
from app.services.introspection_examples import describe_report


def register_report_wrapper(app):
    wrapper = ReflectionCallable(describe_report)
    return app.instance(ReflectionCallable, wrapper)
```

## Ejemplo completo en la aplicación existente

Primero guarda el módulo compartido `app/services/introspection_examples.py` mostrado en [la introducción](/es/utilities/introspection#modulo-compartido-de-la-aplicacion). Contiene las clases y funciones importables usadas por el caso siguiente. Si esos nombres ya existen en tu proyecto, utiliza otros y ajusta sus imports; no sobrescribas código existente.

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

Ejecuta este caso con la CLI de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_callables.py --no-panel --verbosity 1
```

Debe ejecutar **un caso aprobado**. La CLI proporciona la aplicación y sus servicios; `unittest.main()` no realiza ese arranque. El caso inspecciona solo código conocido, conserva la fuente en archivos importables y restaura las mutaciones que realiza. No uses los reflectores para aceptar o ejecutar código proporcionado por un cliente.
