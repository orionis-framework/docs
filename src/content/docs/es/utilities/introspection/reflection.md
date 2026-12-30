---
title: "Reflection: clasificación y selección"
description: "Selecciona wrappers y distingue clases, funciones, coroutines, generadores, descriptores y objetos de Python."
editUrl: true
lastUpdated: false
---

Estas guías se ejecutan dentro de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Ejecuta los comandos desde su raíz. No se crea otra aplicación, no se inicia otro loop y no se cambian sus proveedores ni dependencias.


`Reflection` agrupa **31 métodos estáticos**: cinco fábricas de wrappers y 26 predicados. No analiza automáticamente un objeto al llamar `Reflection(obj)`, no resuelve dependencias y no necesita una aplicación iniciada.


Todos los argumentos de los métodos siguientes son obligatorios y se usan directamente. Las anotaciones `object` y `Callable` son tipos de firma; los retornos `IReflection*` son contratos implementados por los wrappers concretos exportados por el paquete.

## Crear el wrapper adecuado

<a id="reflection-method-instance"></a>

**`instance[T](instance: T) -> IReflectionInstance[T]`** crea un [ReflectionInstance](/es/utilities/introspection/instances) sobre un objeto existente. No construye la instancia objetivo. El wrapper rechaza clases e instancias de módulos `builtins`, `abc` y `__main__` según sus reglas.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.instance(ReportService()))
```

<a id="reflection-method-abstract"></a>

**`abstract(abstract: type) -> IReflectionAbstract`** crea un [ReflectionAbstract](/es/utilities/introspection/abstract-classes) para una clase que `inspect.isabstract()` reconozca como abstracta. No instancia la clase.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportContract

print(Reflection.abstract(ReportContract))
```

<a id="reflection-method-concrete"></a>

**`concrete(concrete: type) -> IReflectionConcrete`** crea un [ReflectionConcrete](/es/utilities/introspection/concrete-classes), cuyo constructor utiliza `isConcreteClass()` para validar la entrada. No crea una instancia del servicio reflejado.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.concrete(ReportService))
```

<a id="reflection-method-module"></a>

**`module(module: str) -> IReflectionModule`** crea un [ReflectionModule](/es/utilities/introspection/modules) a partir de un nombre importable, como `"app.services.catalog"`. Importa el módulo; no recibe una ruta de archivo ni un objeto `ModuleType`.

```python
from orionis.introspection import Reflection

print(Reflection.module("app.services.introspection_examples"))
```

<a id="reflection-method-callable"></a>

**`callable(fn: Callable) -> IReflectionCallable`** crea un [ReflectionCallable](/es/utilities/introspection/callables) sobre una función, método o lambda aceptada por su constructor. No ejecuta la función.


Las fábricas no comparten un registro global de wrappers: cada llamada construye uno. Propagan los errores del constructor correspondiente. Consulta esas referencias para la validación de objetivos, los miembros disponibles y la recuperación de fuente.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

print(Reflection.callable(describe_report))
```

## Funciones, métodos y objetos

Cada predicado recibe `obj: object` y devuelve `bool`; no llama al objeto inspeccionado.

<a id="reflection-method-isfunction"></a>

**`isFunction(obj: object) -> bool`** utiliza `inspect.isfunction`. Reconoce funciones Python, lambdas y funciones `async def`, pero no funciones builtin.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

print(Reflection.isFunction(describe_report))
```

<a id="reflection-method-ismethod"></a>

**`isMethod(obj: object) -> bool`** utiliza `inspect.ismethod`. Un método ligado a una instancia es diferente de la función obtenida desde su clase.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isMethod(ReportService().render))
```

<a id="reflection-method-isbuiltin"></a>

**`isBuiltIn(obj: object) -> bool`** utiliza `inspect.isbuiltin`: reconoce funciones o métodos builtin, no todas las clases ni todas las instancias del módulo `builtins`.

```python
from orionis.introspection import Reflection

print(Reflection.isBuiltIn(len))
```

<a id="reflection-method-isroutine"></a>

**`isRoutine(obj: object) -> bool`** utiliza `inspect.isroutine` para funciones y métodos Python o builtin. No significa «cualquier objeto callable».

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isRoutine(ReportService.render))
```

<a id="reflection-method-isclass"></a>

**`isClass(obj: object) -> bool`** utiliza `inspect.isclass`; incluye clases builtin como `int`.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isClass(ReportService))
```

<a id="reflection-method-isinstance"></a>

**`isInstance(obj: object) -> bool`** requiere un objeto que no sea una clase y cuyo tipo no pertenezca a `builtins` o `abc`. No comprueba toda la validación de `ReflectionInstance`: una instancia de una clase de `__main__` puede dar `True` aquí y ser rechazada por ese wrapper.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isInstance(ReportService()))
```

## Abstracción, genéricos y typing

<a id="reflection-method-isabstract"></a>

**`isAbstract(obj: object) -> bool`** delega en `inspect.isabstract`; heredar de `ABC` sin métodos abstractos pendientes no implica necesariamente que sea abstracta.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportContract

print(Reflection.isAbstract(ReportContract))
```

<a id="reflection-method-isconcreteclass"></a>

**`isConcreteClass(obj: object) -> bool`** requiere una clase con `__init__` y descarta clases cuyo módulo es `builtins`, clases abstractas, genéricos, subclases de `Protocol`, construcciones reconocidas por `isTypingConstruct` y clases con `ABC` entre sus bases **directas**.

El filtro excluye clases builtin y construcciones de typing, como `int`, `typing.Any` y `typing.Protocol`. Es una clasificación del framework, no una garantía de poder construir la clase sin argumentos.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isConcreteClass(ReportService))
```

<a id="reflection-method-isgeneric"></a>

**`isGeneric(obj: object) -> bool`** devuelve `True` si `typing.get_origin(obj)` no es `None`, si el objeto tiene `__origin__` o si es un `TypeVar`. Incluye un objeto personalizado con `__origin__`; no exige que sea una declaración genérica estándar.

```python
from orionis.introspection import Reflection

print(Reflection.isGeneric(list[str]))
```

<a id="reflection-method-isprotocol"></a>

**`isProtocol(obj: object) -> bool`** requiere una clase que sea subclase de `typing.Protocol`, excluyendo el objeto `Protocol` mismo.

```python
from typing import Protocol

from orionis.introspection import Reflection

class Renderer(Protocol):
    def render(self) -> str: ...


print(Reflection.isProtocol(Renderer))
```

<a id="reflection-method-istypingconstruct"></a>

**`isTypingConstruct(obj: object) -> bool`** reconoce objetos que no son funciones cuyo módulo propio o módulo del tipo es `typing`, incluidos `Any`, `Literal[...]` y `TypeVar`. Excluye funciones ordinarias.

```python
from typing import Any

from orionis.introspection import Reflection

print(Reflection.isTypingConstruct(Any))
```

## Coroutines, awaitables y generadores

Estas comprobaciones distinguen **la función** de **su resultado**. No esperan coroutines ni consumen generadores.

<a id="reflection-method-iscoroutinefunction"></a>

**`isCoroutineFunction(obj: object) -> bool`** delega en `inspect.iscoroutinefunction`: comprueba la función coroutine.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isCoroutineFunction(ReportService.refresh))
```

<a id="reflection-method-iscoroutine"></a>

**`isCoroutine(obj: object) -> bool`** delega en `inspect.iscoroutine`: comprueba un objeto coroutine ya creado.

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

**`isAwaitable(obj: object) -> bool`** delega en `inspect.isawaitable`; un objeto esperable no tiene que ser una coroutine nativa.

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

**`isGeneratorFunction(obj: object) -> bool`** utiliza `inspect.isgeneratorfunction` para funciones que generan mediante `yield`.

```python
from orionis.introspection import Reflection

def labels():
    yield "daily"


print(Reflection.isGeneratorFunction(labels))
```

<a id="reflection-method-isgenerator"></a>

**`isGenerator(obj: object) -> bool`** utiliza `inspect.isgenerator` para el objeto generador creado.

```python
from orionis.introspection import Reflection

def labels():
    yield "daily"


print(Reflection.isGenerator(labels()))
```

<a id="reflection-method-isasyncgenfunction"></a>

**`isAsyncGenFunction(obj: object) -> bool`** utiliza `inspect.isasyncgenfunction` para funciones generadoras asíncronas.

```python
from orionis.introspection import Reflection

async def labels():
    yield "daily"


print(Reflection.isAsyncGenFunction(labels))
```

<a id="reflection-method-isasyncgen"></a>

**`isAsyncGen(obj: object) -> bool`** utiliza `inspect.isasyncgen` para sus objetos generadores asíncronos. Una función `async def` con `yield` no es una función coroutine ordinaria.


Al crear objetos coroutine solo para inspeccionarlos, ciérralos o ejecútalos correctamente. En una aplicación puedes analizar la función antes de invocarla y evitar crear resultados que no vas a consumir.

```python
from orionis.introspection import Reflection

async def labels():
    yield "daily"


print(Reflection.isAsyncGen(labels()))
```

## Código, módulos, frames y tracebacks

<a id="reflection-method-iscode"></a>

**`isCode(obj: object) -> bool`** utiliza `inspect.iscode` para objetos de código como `function.__code__`.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

print(Reflection.isCode(describe_report.__code__))
```

<a id="reflection-method-ismodule"></a>

**`isModule(obj: object) -> bool`** utiliza `inspect.ismodule`. El objeto módulo y la cadena con su nombre son entradas distintas.

```python
import math

from orionis.introspection import Reflection

print(Reflection.isModule(math))
```

<a id="reflection-method-isframe"></a>

**`isFrame(obj: object) -> bool`** utiliza `inspect.isframe` para frames de ejecución.

```python
from inspect import currentframe

from orionis.introspection import Reflection

print(Reflection.isFrame(currentframe()))
```

<a id="reflection-method-istraceback"></a>

**`isTraceback(obj: object) -> bool`** utiliza `inspect.istraceback` para el traceback de una excepción.

```python
from orionis.introspection import Reflection

try:
    int("draft")
except ValueError as error:
    print(Reflection.isTraceback(error.__traceback__))
```

## Descriptores

Los predicados examinan el descriptor obtenido desde la clase, no necesariamente el valor producido al acceder a ese atributo en una instancia.

<a id="reflection-method-isdatadescriptor"></a>

**`isDataDescriptor(obj: object) -> bool`** utiliza `inspect.isdatadescriptor`; una propiedad Python es un ejemplo.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import ReportService

print(Reflection.isDataDescriptor(ReportService.caption))
```

<a id="reflection-method-isgetsetdescriptor"></a>

**`isGetSetDescriptor(obj: object) -> bool`** utiliza `inspect.isgetsetdescriptor` para descriptores get/set reconocidos por el intérprete.

```python
from orionis.introspection import Reflection

print(Reflection.isGetSetDescriptor(type.__dict__["__dict__"]))
```

<a id="reflection-method-ismemberdescriptor"></a>

**`isMemberDescriptor(obj: object) -> bool`** utiliza `inspect.ismemberdescriptor`; un atributo definido en `__slots__` es un ejemplo en el runtime de Orionis.

```python
from orionis.introspection import Reflection

print(Reflection.isMemberDescriptor(type.__dict__["__basicsize__"]))
```

<a id="reflection-method-ismethoddescriptor"></a>

**`isMethodDescriptor(obj: object) -> bool`** utiliza `inspect.ismethoddescriptor`, como el descriptor `str.upper`.

```python
from orionis.introspection import Reflection

print(Reflection.isMethodDescriptor(str.upper))
```

## Uso mediante un servicio

No necesitas inyectar `Reflection` para llamar a métodos estáticos. Puedes inyectar una herramienta propia y conservar dentro de ella la decisión de qué analizar.


El caso nativo de la introducción demuestra la invocación real mediante el contenedor con `ReportService`. La reflexión sigue recibiendo su objetivo explícitamente; no solicites un wrapper sin configurar mediante inyección de métodos. Estas utilidades no tienen caché de clasificación ni estado por solicitud; las cachés de resultados pertenecen a los wrappers y al analizador de dependencias.


## Ejemplo completo en la aplicación existente

Primero guarda el módulo compartido `app/services/introspection_examples.py` mostrado en [la introducción](/es/utilities/introspection#modulo-compartido-de-la-aplicacion). Contiene las clases y funciones importables usadas por el caso siguiente. Si esos nombres ya existen en tu proyecto, utiliza otros y ajusta sus imports; no sobrescribas código existente.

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

Ejecuta este caso con la CLI de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_reflection.py --no-panel --verbosity 1
```

Debe ejecutar **un caso aprobado**. La CLI proporciona la aplicación y sus servicios; `unittest.main()` no realiza ese arranque. El caso inspecciona solo código conocido, conserva la fuente en archivos importables y restaura las mutaciones que realiza. No uses los reflectores para aceptar o ejecutar código proporcionado por un cliente.
