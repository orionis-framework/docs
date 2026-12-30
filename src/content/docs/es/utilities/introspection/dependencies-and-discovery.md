---
title: "Dependencias y firmas"
description: "ReflectDependencies, Argument y Signature: clasificación de parámetros, valores predeterminados, schemas y metadatos para la inyección."
editUrl: true
lastUpdated: false
---

Estas guías se ejecutan dentro de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Ejecuta los comandos desde su raíz. No se crea otra aplicación, no se inicia otro loop y no se cambian sus proveedores ni dependencias.


`ReflectDependencies` transforma los parámetros de un constructor, método o callable en metadatos `Argument`, agrupados en una `Signature`. Sirve para analizar handlers, construir herramientas de diagnóstico o comprender cómo Orionis prepara una invocación.

La reflexión **no instancia servicios, ejecuta el callable ni valida su payload**. La etiqueta `resolved` describe la clasificación del parámetro; no garantiza que el contenedor pueda construir su valor. Para la inyección habitual consulta [Aplicación y Contenedor](/es/application/container). El descubrimiento de archivos y la carga de clases se explican en [Descubrimiento de módulos](/es/utilities/introspection/module-discovery).

## Importación y primera inspección

`ReflectDependencies` se exporta desde `orionis.introspection`. Las entidades y el contrato tienen estas importaciones:

```text
from orionis.introspection.dependencies.contracts.reflection import IReflectDependencies
from orionis.introspection.dependencies.entities.argument import Argument
from orionis.introspection.dependencies.entities.signature import Signature
```


Todos estos análisis son síncronos, incluso si el objetivo es una función `async def`: leer su firma no la ejecuta ni requiere `await`.

## Cómo se clasifican los parámetros

El análisis conserva el orden de declaración y aplica estas reglas, en este orden:

| Parámetro | Clasificación y metadatos |
|---|---|
| Receptor enlazado; `*args`; `**kwargs` | El receptor se omite según el binding del descriptor; se omiten los variádicos. Los parámetros ordinarios llamados `self` o `cls` se conservan. |
| Sin anotación ni valor predeterminado | `resolved=False`; metadatos de `type(typing.Any)`, no una instancia ni el objeto `typing.Any`. |
| Con valor predeterminado | `resolved=True`; `type`, módulo y nombre provienen de **`type(default)`**, aunque exista una anotación diferente. |
| Tipo de módulo `builtins`, sin valor predeterminado | `resolved=False`; por ejemplo `int`, `str` o `list[int]`. |
| Otra anotación, sin valor predeterminado | `resolved=True`; conserva sus metadatos. Esto incluye clases de aplicación y construcciones de typing que pueden no ser instanciables. |

`is_keyword_only=True` identifica únicamente los parámetros declarados después de `*`. Los parámetros anteriores a `/` y los que admiten tanto posición como nombre se agrupan juntos con `False`; `Argument` no conserva una distinción adicional entre ellos.


Para un parámetro hipotético declarado como `count: str = 5`, el análisis describe el default entero existente; la anotación no convierte `5` a texto. En la función compartida, `limit: int = 10` obtiene igualmente sus metadatos resueltos del default.

### Referencias futuras, genéricos y schemas

Para una anotación de texto **sin valor predeterminado**, el resolvedor intenta evaluarla en los globals del módulo del callable. Si no puede resolver todas a la vez, intenta cada referencia por separado. Solo sustituye el texto cuando obtiene un objeto que sea una clase (`isinstance(resultado, type)`). No dispone de los locales arbitrarios de una función que ya terminó.

Las anotaciones nativas diferidas de Python 3.14 se inspeccionan inicialmente de forma normal. Si un nombre no disponible provoca `NameError`, repite la inspección con formato `FORWARDREF` y conserva las referencias desconocidas, en vez de fallar inmediatamente. Otros errores de evaluación pueden propagarse. Un `ForwardRef` nativo o una referencia que permanece como texto usa `module_name="typing"`, `class_name` igual al texto y `type=str`. Se marca `resolved=True`, aunque el contenedor la rechazará si no se proporciona un valor explícito. Los alias parametrizados o uniones no reciben tratamiento especial de inyección: por ejemplo `list[int]` real queda sin resolver por su módulo builtin; `int | None` real se marca resuelto por sus metadatos, pero eso no selecciona automáticamente una dependencia alternativa.

`is_schema=True` se establece únicamente cuando la anotación, sin default, es una clase derivada de `msgspec.Struct`; incluye los schemas de Orionis. No ejecuta validación ni inspecciona las restricciones de sus campos. Una anotación con default sigue la rama de defaults y conserva `is_schema=False`.


Las anotaciones de **retorno** no forman parte de `Signature`: no hay inferencia ni conversión de la respuesta en este componente.

## API de ReflectDependencies

<a id="reflectdependencies-method-init"></a>
### Construcción

```text
ReflectDependencies(target: Any | None = None) -> None
```

Guarda `target` para las siguientes operaciones, sin validarlo ni analizarlo todavía. Puede ser una clase, instancia, función o método según la operación elegida. El default `None` permite crear el objeto, pero no constituye un objetivo callable útil.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import ReportService

reflected = ReflectDependencies(ReportService)
print(type(reflected).__name__)
```

<a id="reflectdependencies-method-constructorsignature"></a>
### constructorSignature

```text
constructorSignature(self) -> Signature
```

Analiza `target.__init__` sin ejecutar el constructor. Para describir la clase compartida sin crear una instancia, utiliza `ReflectDependencies(ReportService).constructorSignature()`.


Propaga `AttributeError` si no se obtiene `__init__`; los fallos de inspección se presentan como `ValueError`. Un callable puede tener un `__init__` genérico que no represente su llamada: para funciones utiliza `callableSignature()`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import ReportService

reflected = ReflectDependencies(ReportService)
print(reflected.constructorSignature())
```

<a id="reflectdependencies-method-methodsignature"></a>
### methodSignature

```text
methodSignature(self, method_name: str) -> Signature
```

Obtiene el atributo con `getattr(target, method_name)` y analiza su firma. Un nombre ausente provoca **`AttributeError`**, no una excepción de reflexión propia. Un atributo no inspeccionable provoca `ValueError`; un nombre que no sea texto puede provocar `TypeError` en `getattr`.

La vinculación de descriptores elimina el receptor de instancia/clase independientemente de su nombre, también al inspeccionar un método ordinario mediante su clase. Los métodos estáticos y funciones conservan parámetros explícitos llamados `self` o `cls`. Los mapas de dependencias excluyen `*args` y `**kwargs`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import ReportService

reflected = ReflectDependencies(ReportService)
print(reflected.methodSignature("render"))
```

<a id="reflectdependencies-method-callablesignature"></a>
### callableSignature

```text
callableSignature(self) -> Signature
```

Comprueba `callable(target)` y analiza la firma Python de llamada. Admite funciones, métodos ligados, clases y objetos invocables, incluidas instancias no hashables. Para una clase, su firma de llamada no tiene por qué coincidir con inspeccionar `__init__` en todas las metaclases.


Los destinos no invocables lanzan `TypeError`. Los objetos invocables no hashables se inspeccionan sin la caché LRU compartida. Las firmas no inspeccionables lanzan `ValueError` con la causa original; `min` es uno de esos builtins. `__wrapped__` y `__signature__` siguen el comportamiento de inspección Python.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

reflected = ReflectDependencies(describe_report)
print(reflected.callableSignature())
```

### Contrato y caché

`IReflectDependencies` declara las tres operaciones anteriores como abstractas. No es instanciable ni está registrado como servicio nativo para escoger automáticamente un objetivo. El uso directo de `ReflectDependencies(objetivo)` hace explícito qué se está analizando.

Las firmas de Python y sus metadatos usan dos cachés LRU de **1.024 entradas** cada una, locales al proceso. Repetir un objetivo devuelve el **mismo objeto `Signature`**, también entre instancias del wrapper. Los métodos ligados usan como clave la función subyacente y el modo ligado; la caché de esos métodos no retiene sus receptores.

`ReflectDependencies` no tiene `clearCache()` público. Llamar a `clearCache()` en un reflector de callable, clase o instancia invalida las firmas de dependencias y planes de invocación compartidos además de sus metadatos locales. Otros reflectores conservan sus resultados locales hasta limpiarlos. Limpia tras modificar deliberadamente anotaciones, valores predeterminados o firmas; los fallos de inspección no se guardan como éxitos.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

wrapper = Reflection.callable(describe_report)
print(wrapper.getDependencies().getResolved())
wrapper.clearCache()
```

## Entidad Argument

`Argument` es una dataclass `frozen=True`, `slots=True`, `kw_only=True`. Sus nueve campos son argumentos por nombre del constructor; los seis primeros son obligatorios:

```text
Argument(
    *,
    name: str,
    resolved: bool,
    module_name: str,
    class_name: str,
    type: type[Any],
    full_class_path: str,
    is_keyword_only: bool = False,
    is_schema: bool = False,
    default: Any | None = None,
) -> None
```

| Campo | Propósito y valor |
|---|---|
| <a id="argument-field-name"></a>`name` | Nombre del parámetro. Se usa como clave en las tres agrupaciones. |
| <a id="argument-field-resolved"></a>`resolved` | Clasificación del analizador; no representa una instancia creada. |
| <a id="argument-field-module-name"></a>`module_name` | Módulo del tipo o del valor predeterminado. Las referencias de texto no resueltas usan `typing`. |
| <a id="argument-field-class-name"></a>`class_name` | Nombre del tipo; para una referencia pendiente, conserva el texto de la anotación. |
| <a id="argument-field-type"></a>`type` | Objeto anotado o tipo del default. La anotación declarada del campo no impide que contenga un alias de typing. |
| <a id="argument-field-full-class-path"></a>`full_class_path` | `module_name + "." + class_name`; identifica metadatos, sin importar o cargar esa ruta. |
| <a id="argument-field-is-keyword-only"></a>`is_keyword_only` | `False` por defecto; `True` para parámetros que solo admiten nombre. |
| <a id="argument-field-is-schema"></a>`is_schema` | `False` por defecto; identifica una clase `msgspec.Struct` anotada sin default. |
| <a id="argument-field-default"></a>`default` | `None` por defecto al construir la entidad. El reflector usa el default real si existe, `inspect.Parameter.empty` para tipos no builtin anotados sin default y `None` para parámetros sin resolver. **`None` por sí solo no indica si el parámetro es opcional.** |

```python
from orionis.introspection.dependencies.entities.argument import Argument

label = Argument(
    name="label",
    resolved=False,
    module_name="builtins",
    class_name="str",
    type=str,
    full_class_path="builtins.str",
)
print(label.name, label.resolved)
```

<a id="argument-method-post-init"></a>
### Validación y mutabilidad

```text
__post_init__(self) -> None
```

Se ejecuta automáticamente al construir la entidad. Verifica que `module_name`, `class_name` y `full_class_path` sean `str`, o lanza `TypeError`. Rechaza `type=None` junto con `default=None` mediante `ValueError`. No comprueba exhaustivamente `name`, flags, la correspondencia entre rutas y clases ni todos los objetos de typing.


La dataclass genera representación y comparación por campos; su hash solo funciona si todos los valores implicados son hashables. Un default lista no se vuelve inmutable por estar dentro de `Argument`. La entidad no hereda `BaseEntity`: no tiene métodos propios `toDict()` ni `getFields()`.

<a id="argument-generated-protocols"></a>
### Copias y protocolos generados de Argument

`dataclasses.replace()` y `copy.replace()` permiten construir otro `Argument` con campos cambiados y vuelven a ejecutar su validación. La dataclass genera `__replace__`; por tener slots y ser frozen, también genera `__getstate__` y `__setstate__` para preservar sus campos al copiar o serializar. Son protocolos estándar de Python, separados de los métodos implementados por Orionis.

La sustitución y `copy.copy()` son superficiales: conservan el default mutable. `copy.deepcopy()` copia su contenido.


Poder serializar esta entidad depende de sus valores: una clase local, una función no serializable u otro default pueden impedir `pickle`.

La construcción de la entidad valida sus propios campos independientemente de la inspección de callables, según las reglas de `TypeError` y `ValueError` anteriores. El caso nativo siguiente verifica clasificación de dependencias y copia de mapas; no serializa entidades.


## Entidad Signature

`Signature` es una dataclass frozen con argumentos por nombre. Guarda tres diccionarios obligatorios de `Argument`:

```text
Signature(
    *,
    resolved: dict[str, Argument],
    unresolved: dict[str, Argument],
    ordered: dict[str, Argument],
) -> None
```

| Campo | Contenido |
|---|---|
| <a id="signature-field-resolved"></a>`resolved` | Parámetros con default o anotación clasificada como no builtin. |
| <a id="signature-field-unresolved"></a>`unresolved` | Parámetros builtin requeridos o sin anotación/default. |
| <a id="signature-field-ordered"></a>`ordered` | Todos los parámetros conservados en orden de declaración. |

El reflector utiliza las mismas instancias `Argument` en `ordered` y su agrupación correspondiente. Al construir una `Signature` manualmente, el desarrollador proporciona esa coherencia.

```python
from orionis.introspection.dependencies.entities.signature import Signature
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

source = ReflectDependencies(describe_report).callableSignature()
label = source.ordered["label"]
signature = Signature(resolved={}, unresolved={"label": label}, ordered={"label": label})
print(signature.hasUnresolvedArguments())
```

<a id="signature-generated-protocols"></a>
### Copias y protocolos generados de Signature

Python genera construcción, representación, comparación, protección de campos frozen y `__replace__`. Una `Signature` ordinaria contiene diccionarios, por lo que no es hashable aunque su dataclass genere `__hash__`. `dataclasses.replace()` y `copy.replace()` crean otra entidad validada, pero comparten los mapas que no se sustituyen; no convierten el resultado en un snapshot inmutable.

```python
import copy
from dataclasses import replace
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
snapshot = replace(signature, ordered=copy.copy(signature.ordered))
for name, argument in snapshot.ordered.items():
    print(name, argument)
```

<a id="signature-method-post-init"></a>
### Validación de construcción

```text
__post_init__(self) -> None
```

Comprueba que cada agrupación sea un `dict`; de lo contrario lanza `TypeError`. No valida los tipos de cada entrada ni la consistencia entre las agrupaciones. Aunque no se puedan reasignar sus campos, **los diccionarios siguen siendo mutables**. Modificar una firma almacenada en caché afecta a inspecciones posteriores del mismo objetivo: utiliza los métodos de copia cuando necesites editar un mapa.

### Predicados

<a id="signature-method-hasparameters"></a>
**`hasParameters(self) -> bool`** devuelve `bool(ordered)`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.hasParameters())
```

<a id="signature-method-noargumentsrequired"></a>
**`noArgumentsRequired(self) -> bool`** devuelve `not bool(ordered)`. Su nombre no significa «todos tienen default»: devuelve `False` aunque cada parámetro conservado sea opcional.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.noArgumentsRequired())
```

<a id="signature-method-hasunresolvedarguments"></a>
**`hasUnresolvedArguments(self) -> bool`** devuelve `bool(unresolved)`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.hasUnresolvedArguments())
```

### Acceso a parámetros

<a id="signature-method-getresolved"></a>
**`getResolved(self) -> dict[str, Argument]`** devuelve el diccionario `resolved` original, sin copiarlo.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getResolved())
```

<a id="signature-method-getunresolved"></a>
**`getUnresolved(self) -> dict[str, Argument]`** devuelve `unresolved` por identidad.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getUnresolved())
```

<a id="signature-method-getallordered"></a>
**`getAllOrdered(self) -> dict[str, Argument]`** devuelve `ordered` por identidad, conservando la declaración.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getAllOrdered())
```

<a id="signature-method-getpositionalonly"></a>
**`getPositionalOnly(self) -> dict[str, Argument]`** crea un nuevo mapa con `is_keyword_only=False`. Incluye tanto los parámetros estrictamente posicionales como los posicionales o por nombre; no equivale al kind `POSITIONAL_ONLY` de `inspect`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getPositionalOnly())
```

<a id="signature-method-getkeywordonly"></a>
**`getKeywordOnly(self) -> dict[str, Argument]`** crea un nuevo mapa con `is_keyword_only=True`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getKeywordOnly())
```

### Copias e iteración

<a id="signature-method-todict"></a>
**`toDict(self) -> dict[str, Argument]`** copia superficialmente `ordered`. Sobrescribe el método de `BaseEntity`: no serializa recursivamente los `Argument` ni produce JSON.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.toDict())
```

<a id="signature-method-resolvedtodict"></a>
**`resolvedToDict(self) -> dict[str, Argument]`** copia superficialmente `resolved`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.resolvedToDict())
```

<a id="signature-method-unresolvedtodict"></a>
**`unresolvedToDict(self) -> dict[str, Argument]`** copia superficialmente `unresolved`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.unresolvedToDict())
```

<a id="signature-method-arguments"></a>
**`arguments(self) -> dict_items[str, Argument]`** devuelve la vista viva `ordered.items()`, iterable como pares `(nombre, Argument)` en orden de declaración.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.arguments())
```

<a id="signature-method-getfields"></a>
### getFields heredado

```text
getFields(self, *, include_dynamic: bool = False) -> list[dict[str, Any]]
```

Proviene de `BaseEntity`. Describe **los campos de la dataclass `Signature`**, no los parámetros del callable. Cada elemento contiene `name`, `types`, `default` y `metadata`. Para recorrer parámetros utiliza `arguments()`.

```python
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import describe_report

signature = ReflectDependencies(describe_report).callableSignature()
print(signature.getFields())
```

## Uso con inyección de dependencias

Estas utilidades no necesitan iniciar la aplicación. `Argument` y `Signature` representan datos que se construyen con valores explícitos. `ReflectDependencies` necesita un objetivo para cada análisis; no se obtiene un objetivo automáticamente al inyectar el contrato.

Si un componente necesita inspección, puede recibir un servicio de aplicación que construya el reflector con el objetivo seleccionado. La introducción invoca describe_report con la aplicación actual; el caso completo siguiente verifica por separado los metadatos.


Guarda el caso completo siguiente en el directorio de [Pruebas](/es/testing) indicado. Inspeccionar `describe_report` no ejecuta la función; su ejecución es una operación distinta a cargo del llamador.

### Relación con la resolución real

El contenedor prepara planes a partir de estos `Argument`. Al invocar un componente, usa primero los valores explícitos, consulta registros de dependencias y, cuando procede, construye servicios o utiliza defaults. Para un argumento marcado como schema, su flujo de resolución puede obtener el payload de la petición HTTP activa y validarlo; **esa lectura y validación pertenecen al contenedor y al sistema de schemas**, no a `ReflectDependencies`.

El constructor del contenedor dispone además de resolución de algunas referencias locales de clase. Que una referencia permanezca pendiente en este reflector no describe necesariamente el resultado final de todos los caminos de invocación del framework. Tampoco `resolved=True` convierte una unión o cualquier alias de typing en un servicio construible.

Consulta [Schemas y validación](/es/validation) para el uso de schemas en los contextos admitidos y [Aplicación y Contenedor](/es/application/container) para registros, ámbitos y ejecución de componentes.


## Ejemplo completo en la aplicación existente

Primero guarda el módulo compartido `app/services/introspection_examples.py` mostrado en [la introducción](/es/utilities/introspection#modulo-compartido-de-la-aplicacion). Contiene las clases y funciones importables usadas por el caso siguiente. Si esos nombres ya existen en tu proyecto, utiliza otros y ajusta sus imports; no sobrescribas código existente.

```python title="tests/introspection_docs/test_dependencies_and_discovery.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check dependencies and discovery within the existing application."""

from orionis.test import TestCase
import inspect
from orionis.introspection import ReflectDependencies
from app.services.introspection_examples import (
    ReportService,
    describe_report,
    named_inputs,
)


class TestIntrospectionDependenciesAndDiscovery(TestCase):
    """Verify the documented dependencies and discovery workflow."""

    def testBehavior(self) -> None:
        """Check metadata and preserve the state owned by this example.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        signature = ReflectDependencies(describe_report).callableSignature()
        self.assertEqual(list(signature.getAllOrdered()), ["service", "label", "limit"])
        self.assertEqual(list(signature.getResolved()), ["service", "limit"])
        self.assertEqual(list(signature.getUnresolved()), ["label"])
        self.assertIs(signature.getResolved()["service"].type, ReportService)
        self.assertIs(
            signature.getResolved()["service"].default, inspect.Parameter.empty,
        )
        self.assertEqual(list(signature.getPositionalOnly()), ["service", "label"])
        self.assertEqual(list(signature.getKeywordOnly()), ["limit"])
        self.assertFalse(signature.noArgumentsRequired())
        copy = signature.toDict()
        self.assertIsNot(copy, signature.getAllOrdered())
        bound = ReflectDependencies(ReportService()).methodSignature("render")
        self.assertNotIn("self", bound.ordered)
        self.assertEqual(list(bound.ordered), ["label"])
        ordinary = ReflectDependencies(named_inputs).callableSignature()
        self.assertEqual(list(ordinary.ordered), ["self", "cls"])
        bound_class = ReflectDependencies(ReportService.displayName).callableSignature()
        self.assertTrue(bound_class.noArgumentsRequired())
```

Ejecuta este caso con la CLI de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_dependencies_and_discovery.py --no-panel --verbosity 1
```

Debe ejecutar **un caso aprobado**. La CLI proporciona la aplicación y sus servicios; `unittest.main()` no realiza ese arranque. El caso inspecciona solo código conocido, conserva la fuente en archivos importables y restaura las mutaciones que realiza. No uses los reflectores para aceptar o ejecutar código proporcionado por un cliente.
