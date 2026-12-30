---
title: "Introspección"
description: "Inspecciona objetos, firmas y módulos con las herramientas de reflexión y descubrimiento de Orionis."
editUrl: true
lastUpdated: false
---

Estas guías se ejecutan dentro de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Ejecuta los comandos desde su raíz. No se crea otra aplicación, no se inicia otro loop y no se cambian sus proveedores ni dependencias.


La introspección permite consultar la estructura de código Python durante la ejecución: qué clase representa un objeto, qué métodos declara, qué argumentos necesita una función y en qué módulo está definida. Orionis reúne estas operaciones en wrappers especializados, análisis de dependencias y herramientas de descubrimiento de módulos.

Utiliza este componente para crear herramientas de diagnóstico, descubrir plugins o analizar handlers propios. Un controlador, job o comando habitual no necesita resolver sus dependencias manualmente: el [contenedor](/es/application/container) ya utiliza estas herramientas en su flujo de construcción e invocación.

## Elegir la herramienta

| Necesidad | Referencia |
| --- | --- |
| Clasificar un objeto y elegir un wrapper | [Reflection](/es/utilities/introspection/reflection). |
| Leer identidad, documentación, fuente o firma de una función | [Callables](/es/utilities/introspection/callables). |
| Inspeccionar una clase abstracta | [Clases abstractas](/es/utilities/introspection/abstract-classes). |
| Inspeccionar o modificar una clase concreta | [Clases concretas](/es/utilities/introspection/concrete-classes). |
| Consultar los datos y métodos de un objeto existente | [Instancias](/es/utilities/introspection/instances). |
| Analizar argumentos y sus dependencias | [Dependencias y firmas](/es/utilities/introspection/dependencies-and-discovery). |
| Inspeccionar clases, funciones y constantes de un módulo importado | [Módulos](/es/utilities/introspection/modules). |
| Encontrar archivos Python y cargar componentes | [Descubrimiento de módulos](/es/utilities/introspection/module-discovery). |

## Importaciones públicas

```text
from orionis.introspection import (
    ModuleInspector,
    ReflectDependencies,
    Reflection,
    ReflectionAbstract,
    ReflectionCallable,
    ReflectionConcrete,
    ReflectionInstance,
    ReflectionModule,
)
```

Estas son las ocho exportaciones del paquete. No se importan desde `orionis.support.facades`: `Reflection` es una clase de utilidades estáticas, no una fachada del contenedor. Las entidades del análisis de argumentos tienen sus módulos explícitos:

```text
from orionis.introspection.dependencies.entities.argument import Argument
from orionis.introspection.dependencies.entities.signature import Signature
```

El componente funciona sin iniciar una aplicación y no tiene archivo de configuración propio. Las dependencias que utiliza forman parte de Orionis; no necesitas instalar otro paquete para estos ejemplos.

## Primer análisis de un handler


`getSignature()` devuelve un `inspect.Signature` de Python. `getDependencies()` produce la entidad `Signature` de Orionis con descriptores `Argument`. El segundo resultado clasifica argumentos para su posterior resolución; **no invoca el handler ni construye sus servicios**. Los valores builtin requeridos, como `label` en la función compartida, necesitan datos del llamador.

```python
from orionis.introspection import Reflection
from app.services.introspection_examples import describe_report

handler = Reflection.callable(describe_report)
print(handler.getSignature(), handler.getDependencies().getUnresolved())
print(handler.getSourceCode().splitlines()[0])
handler.clearCache()
```

## Flujo de lectura y resolución

```mermaid
flowchart TD
    accTitle: Flujo de introspección y uso de sus resultados
    A["Código u objeto que quieres analizar"] --> B["Reflection o wrapper especializado"]
    B --> C["Identidad, miembros, fuente y firma de Python"]
    B --> D["ReflectDependencies"]
    D --> E["Signature y Argument: orden, tipos y valores predeterminados"]
    E --> F["Consumidor: contenedor o herramienta de aplicación"]
    F --> G["Resolver valores e invocar, cuando corresponda"]
    H["Directorio de módulos"] --> I["ModuleInspector: descubrir archivos o analizar imports"]
    I --> J["Cargar clases o dataclasses: importa el módulo"]
    J --> B
```

El descubrimiento de archivos y el análisis AST de imports no ejecutan el módulo. Reflejar un módulo, cargar una clase o descubrir dataclasses frozen sí puede importarlo y ejecutar su código de nivel superior. Usa el análisis de archivos cuando solo necesites decidir qué componentes examinar después.

## Acceso directo e inyección

Los wrappers reciben el **objeto que se inspecciona**: una clase, una función, una instancia o un nombre de módulo. Ese dato no aparece automáticamente por anotar una dependencia con `ReflectionCallable` o `ReflectionInstance`.

Puedes construir el wrapper donde tengas el objetivo, registrar deliberadamente una instancia ya preparada o inyectar un servicio propio que realice la inspección. Cada referencia muestra el patrón aplicable. `Reflection` y `ModuleInspector` se usan normalmente desde la clase, sin crear instancias ni utilizar el contenedor.

Para ejecutar un componente con dependencias, utiliza los mecanismos de [registro e invocación](/es/application/container/bindings-and-invocation) de la aplicación. La introspección proporciona metadatos; no sustituye los ciclos de vida del contenedor, la [validación](/es/validation) ni los datos de entrada de una solicitud.

## Cachés, mutaciones y fuente disponible

Los reflectores mantienen cachés locales. Sus métodos de mutación invalidan los metadatos afectados; limpia tras cambios externos al reflector. `clearCache()` de callable/clase/instancia también invalida firmas de dependencias y planes de invocación compartidos. Otros reflectores mantienen sus copias locales hasta limpiarlos. La carga usa la caché de imports Python y lee el atributo actual de la clase.

Los lectores de anotaciones de clases e instancias y los lectores de firmas de callables o métodos admiten anotaciones nativas diferidas de Python 3.14. Si la evaluación lanza `NameError`, repiten la inspección con formato `FORWARDREF` para conservar nombres desconocidos como valores `ForwardRef`; esto no garantiza que esas dependencias puedan inyectarse. Otros fallos de evaluación pueden propagarse. Las expresiones de anotaciones y el acceso a descriptores pueden ejecutar código Python: inspecciona objetos confiables de la aplicación.

La recuperación de fuente depende de que Python pueda acceder al archivo que define el objeto. Los ejemplos de análisis de código deben guardarse en archivos `.py` cuando usan `getSourceCode()`; una sesión interactiva o una función creada con `exec()` puede no tener fuente recuperable.

Las categorías pública, protegida, privada y dunder describen convenciones de nombres y reglas de cada scan. No son controles de autorización. Los wrappers de clase, instancia y módulo recorren miembros distintos; consulta sus reglas antes de usar sus resultados como inventario de una aplicación.


<a id="modulo-compartido-de-la-aplicacion"></a>

## Módulo compartido de la aplicación

Guarda este módulo completo en la ruta indicada. Se reutiliza explícitamente desde las ocho referencias siguientes; conserva estos objetos en un módulo importable para que Python encuentre su fuente y evalúe las anotaciones.

```python title="app/services/introspection_examples.py"
"""Provide importable application objects for introspection exercises."""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

PUBLIC_LIMIT = 10


class ReportContract(ABC):
    """Define the report contract without constructing its implementation."""

    category: str = "reports"

    @abstractmethod
    def render(self, label: str = "daily") -> str:
        """Render a label for this report.

        Parameters
        ----------
        label : str, optional
            Label identifying the requested report.

        Returns
        -------
        str
            Rendered report description.
        """
        raise NotImplementedError


class ReportService(ReportContract):
    """Provide the concrete service inspected by application tests."""

    category: str = "reports"
    _internal: str = "internal"
    __tag: str = "demo"

    def __init__(self, title: str = "Sales") -> None:
        """Store the title of this report instance.

        Parameters
        ----------
        title : str, optional
            Public title, defaulting to Sales.

        Returns
        -------
        None
            Retain the title for report rendering.
        """
        self.title = title

    def render(self, label: str = "daily") -> str:
        """Combine the stored title and selected label.

        Parameters
        ----------
        label : str, optional
            Label identifying the requested report.

        Returns
        -------
        str
            Title and label separated by a colon.
        """
        return f"{self.title}:{label}"

    async def refresh(self) -> str:
        """Return the current title through an asynchronous method.

        Returns
        -------
        str
            Stored report title.
        """
        return self.title

    @property
    def caption(self) -> str:
        """Return the instance title through a property getter.

        Returns
        -------
        str
            Stored title; accessing this property executes its getter.
        """
        return self.title

    @classmethod
    def displayName(cls) -> str:
        """Return the class name after classmethod binding.

        Returns
        -------
        str
            Name of the receiving class.
        """
        return cls.__name__

    @staticmethod
    def normalize(value: str) -> str:
        """Normalize a label without receiving an instance.

        Parameters
        ----------
        value : str
            Label supplied by the caller.

        Returns
        -------
        str
            Trimmed lowercase label.
        """
        return value.strip().lower()


@dataclass(frozen=True, kw_only=True)
class ReportOptions:
    """Declare immutable options discoverable as a frozen dataclass."""

    limit: int = PUBLIC_LIMIT


def describe_report(
    service: ReportService,
    label: str,
    *,
    limit: int = PUBLIC_LIMIT,
) -> str:
    """Describe a report using a service and explicit input.

    Parameters
    ----------
    service : ReportService
        Concrete service available for container resolution.
    label : str
        Required caller-supplied text.
    limit : int, optional
        Maximum requested items, defaulting to ten.

    Returns
    -------
    str
        Rendered report followed by the selected limit.
    """
    return f"{service.render(label)}:{limit}"


def rounded_total(value: float) -> int:
    """Round a total upward using an imported module.

    Parameters
    ----------
    value : float
        Total to round upward.

    Returns
    -------
    int
        Smallest integer greater than or equal to the total.
    """
    return math.ceil(value)


def named_inputs(self: str, cls: int) -> str:
    """Retain ordinary parameters whose names resemble method receivers.

    Parameters
    ----------
    self : str
        Ordinary string input rather than a bound receiver.
    cls : int
        Ordinary integer input rather than a bound class.

    Returns
    -------
    str
        Combined ordinary inputs.
    """
    return f"{self}:{cls}"
```


## Ejemplo completo en la aplicación existente


```python title="tests/introspection_docs/test_overview.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check overview within the existing application."""

from orionis.test import TestCase
from orionis.introspection import Reflection
from orionis.foundation.contracts.application import IApplication
from app.services.introspection_examples import describe_report


class TestIntrospectionOverview(TestCase):
    """Verify the documented overview workflow."""

    async def testBehavior(self, app: IApplication) -> None:
        """Check metadata and preserve the state owned by this example.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native test runner.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        reflected = Reflection.callable(describe_report)
        self.assertEqual(reflected.getName(), "describe_report")
        self.assertEqual(
            list(reflected.getSignature().parameters), ["service", "label", "limit"],
        )
        metadata = reflected.getDependencies()
        self.assertEqual(list(metadata.getUnresolved()), ["label"])
        value = await app.invoke(describe_report, label="daily")
        self.assertEqual(value, "Sales:daily:10")
```

Ejecuta este caso con la CLI de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_overview.py --no-panel --verbosity 1
```

Debe ejecutar **un caso aprobado**. La CLI proporciona la aplicación y sus servicios; `unittest.main()` no realiza ese arranque. El caso inspecciona solo código conocido, conserva la fuente en archivos importables y restaura las mutaciones que realiza. No uses los reflectores para aceptar o ejecutar código proporcionado por un cliente.
