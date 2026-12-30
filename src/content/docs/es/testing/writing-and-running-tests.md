---
title: "Escribir y ejecutar pruebas"
description: "Genera un TestCase con make:test, sustituye el ejemplo omitido por aserciones y ejecuta casos sync o async mediante uv run orionis tests."
editUrl: true
lastUpdated: false
---

## Crear un caso con `make:test`

Trabaja desde la raíz de tu **aplicación existente**, con su entorno, configuración y bootstrap actuales. No necesitas crear otra aplicación ni iniciar un servidor HTTP para estos ejemplos.

```shell
uv run orionis make:test unit/price
```

El generador recibe **un argumento obligatorio `name`** y admite `-h`/`--help`. No ofrece flags para elegir otra clase base o sobrescribir archivos. El destino se toma de `app.path("tests")`, normalmente `tests/`:

| Nombre proporcionado | Archivo predeterminado | Clase generada |
| --- | --- | --- |
| `price` | `tests/test_price.py` | `TestPrice` |
| `unit/price` | `tests/unit/test_price.py` | `TestPrice` |
| `feature/test_order` | `tests/feature/test_order.py` | `TestOrder` |

Añade `test_` si falta, convierte archivos y subdirectorios a minúsculas y compone la clase a partir de los segmentos separados por `_`. No convierte CamelCase automáticamente: prefiere `order_total`. Crea los directorios necesarios y rechaza rutas absolutas, componentes vacíos, `.`/`..` y nombres de módulos inválidos. Si el archivo ya existe, lo conserva e informa del error: elige otro nombre o edita tu prueba existente deliberadamente.

## Entender la plantilla generada

Para `unit/price`, la plantilla genera exactamente esta clase:

```python
from orionis.test import TestCase

class TestPrice(TestCase):
    """Describe the application behavior covered by this test case."""

    async def testExample(self) -> None:
        """
        Describe one expected behavior and add its assertions.

        Returns
        -------
        None
            The test completes after its assertions pass.
        """
        self.skipTest("Replace this placeholder with assertions.")
```

La omisión inicial todavía no comprueba ningún comportamiento. Sustituye `skipTest(...)` antes de considerar la funcionalidad cubierta. Las omisiones se exportan como `SKIPPED`; una suite no vacía compuesta solo por omisiones puede devolver código `0` sin haber aprobado ningún caso.

Por defecto se seleccionan archivos `test_*.py` y métodos `test*`. La clase no necesita ese prefijo, aunque el generador lo usa. El motor también admite `unittest.TestCase`, que mantiene su ciclo de vida estándar sin inyección de métodos. Los casos de Orionis heredan de `orionis.test.TestCase`.

## Escribir una primera prueba completa

Añade este servicio de demostración en tu aplicación. Usa centavos enteros para que la regla no dependa de redondeos de punto flotante. Si ya tienes una regla equivalente, importa esa implementación en lugar de duplicarla.

```python title="app/services/testing_totals.py"
"""Calculate demonstration order totals without external resources."""


class PriceCalculator:
    """Calculate totals using integer cents and a twenty percent surcharge."""

    def total(self, cents: int, quantity: int = 1) -> int:
        """
        Calculate the total for a positive quantity.

        Parameters
        ----------
        cents : int
            Nonnegative unit price in cents.
        quantity : int, optional
            Number of units, defaulting to one.

        Returns
        -------
        int
            Total cents including the surcharge on each unit.

        Raises
        ------
        ValueError
            If the price is negative or the quantity is not positive.
        """
        if cents < 0:
            message = "Price must be nonnegative"
            raise ValueError(message)
        if quantity < 1:
            message = "Quantity must be positive"
            raise ValueError(message)
        return (cents + cents // 5) * quantity
```

Reemplaza únicamente la plantilla que acabas de generar, `tests/unit/test_price.py`, por este módulo:

```python title="tests/unit/test_price.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Check order totals through the existing application test runner."""

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase
from app.services.testing_totals import PriceCalculator


class TestPrice(TestCase):
    """Check a synchronous rule and asynchronous container resolution."""

    def testTotal(self) -> None:
        """
        Check the total for one unit.

        Returns
        -------
        None
            Complete the price assertion.
        """
        self.assertEqual(PriceCalculator().total(1000), 1200)

    def testRejectsNegative(self) -> None:
        """
        Reject a negative unit price.

        Returns
        -------
        None
            Complete the exception assertion.
        """
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            PriceCalculator().total(-1)

    async def testQuantity(self, app: IApplication) -> None:
        """
        Resolve the calculator and check multiple units.

        Parameters
        ----------
        app : IApplication
            Application supplied by the native runner.

        Returns
        -------
        None
            Complete the resolved service assertion.
        """
        calculator = await app.make(PriceCalculator)
        self.assertEqual(calculator.total(500, quantity=3), 1800)
```

`testTotal` y `testRejectsNegative` son métodos síncronos; `testQuantity` es asíncrono y espera la resolución del servicio. Cada caso usa un loop aislado. No llames a `asyncio.run()` ni arranques o cierres la aplicación manualmente. El método recibe `app` por su anotación `IApplication`; los hooks de preparación y limpieza no reciben inyección automática.

La clase concreta `PriceCalculator` puede construirse por el contenedor sin registrar un proveedor porque no requiere dependencias abstractas. Los contratos o aliases propios sí necesitan un binding. Mantén los imports utilizados por las anotaciones disponibles en tiempo de ejecución; consulta [Dependencias y aislamiento](/es/testing/dependency-injection).

## Ejecutar y seleccionar casos

Ejecuta primero el módulo anterior. Debe producir **tres resultados `PASSED`**:

```shell
uv run orionis tests --start-dir tests/unit/test_price.py --verbosity 1 --no-panel
```

Selecciona un método o combina directorio y glob de archivos:

```shell
uv run orionis tests --start-dir tests/unit --file-pattern "test_price.py" --method-pattern "testRejects*" --fail-fast 1 --verbosity 1 --no-panel
```

Debe ejecutar solo `testRejectsNegative`. `--method-pattern` compara nombres cortos de métodos: no recibe identificadores con puntos ni expresiones regulares. Un glob `check*` puede seleccionar métodos como `checkSomething`. `--fail-fast` recibe un entero (`1` o `0`); el valor explícito `0` prevalece sobre una configuración que lo active.

Una ruta `.py` explícita ignora el glob de archivos y conserva el filtro de métodos. Para ejecutar la suite de tu aplicación, una vez revisados sus recursos y fixtures:

```shell
uv run orionis tests
```

`tests` es el alias de `test` cuando la aplicación no registra su propio comando `tests`; si existe ese comando, usa `uv run orionis test`. El comando devuelve `1` cuando no hay resultados, falla una aserción o hay un error. Los filtros sin coincidencias no representan una validación satisfactoria. Consulta [Resultados y configuración](/es/testing/results-and-reference).

```python
from orionis.test.core.engine import TestingEngine


def inspect_suite(app):
    engine = TestingEngine(app)
    engine.setDiscoveryRoot(app.basePath)
    engine.setStartDir("tests")
    engine.setFilePattern("test_*.py")
    suite = engine.discover()
    print(app.path("tests"), suite.countTestCases())
    return suite
```

## Organizar las pruebas

`tests/unit`, `tests/integration` y `tests/feature` son convenciones de tu proyecto. El motor recorre subdirectorios, incluso sin `__init__.py`, pero los módulos deben poder importarse desde la raíz de descubrimiento, que normalmente es la de la aplicación. Evita módulos o paquetes con nombres que colisionen con imports existentes. El recorrido y los archivos se ordenan; no utilices ese orden como dependencia entre casos.

El descubrimiento **importa** los módulos antes de ejecutar los casos: el código global puede producir efectos secundarios. Mantén las operaciones con recursos en fixtures o métodos, con limpieza explícita. `discover()` no es un modo de comprobación sin efectos.

El comando utiliza los proveedores y configuración actuales: no cambia `APP_ENV`, conexiones o drivers automáticamente, no crea un scope por método ni activa rollback. Configura los recursos de prueba antes del bootstrap y conserva los datos de tu aplicación. Usa temporales o datos cuyo ciclo de vida controle cada prueba.

Continúa con [el ciclo de vida y los decoradores](/es/testing/cases-and-decorators). Las pruebas de [Database y ORM](/es/orm/testing) y [MCP](/es/mcp/testing) tienen sus guías específicas.

Usa este código desde otro comando en la aplicación existente. Si lo llamas desde una prueba incluida en la selección, iniciarías la suite de forma recursiva.

```python
from orionis.test.core.engine import TestingEngine


async def run_unit_suite(app):
    engine = TestingEngine(app)
    engine.setStartDir("tests/unit")
    return await engine.run()
```
