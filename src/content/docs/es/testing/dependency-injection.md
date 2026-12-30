---
title: "Inyección de dependencias y aislamiento"
description: "Recibe servicios en los métodos de prueba, resuélvelos en fixtures y controla scopes y recursos externos."
editUrl: true
lastUpdated: false
---

Empieza en la raíz de tu **aplicación Orionis existente**, con su entorno y bootstrap habituales. Los ejemplos agregan un servicio y tres archivos de prueba; no crean otra aplicación ni cambian proveedores, conexiones o configuración. Utiliza nombres distintos si alguno de estos archivos ya existe.

## Inyección de dependencias

Un parámetro como `calculator: PriceCalculator` solicita un servicio al contenedor de la aplicación. Orionis envuelve **el método de prueba seleccionado** y lo ejecuta mediante `Application.invoke()`. Esto funciona para métodos síncronos y asíncronos; la inyección no convierte una operación asíncrona en síncrona.

### Agregar el servicio que se va a probar

Crea `app/services/testing_prices.py` dentro de la aplicación:

```python title="app/services/testing_prices.py"
"""Calculate example prices with an injectable tax policy."""

from decimal import Decimal


class TaxPolicy:
    """Provide the example application's standard tax rate."""

    def rate(self) -> Decimal:
        """
        Return the standard tax rate.

        Returns
        -------
        Decimal
            Rate applied to the net price.
        """
        return Decimal("0.20")


class PriceCalculator:
    """Calculate final prices using the supplied tax policy."""

    def __init__(self, policy: TaxPolicy) -> None:
        """
        Store the tax policy used for calculations.

        Parameters
        ----------
        policy : TaxPolicy
            Policy resolved by the application container.

        Returns
        -------
        None
            Keep the policy for later calculations.
        """
        self.policy = policy

    def total(self, net: Decimal) -> Decimal:
        """
        Add tax to a nonnegative net price.

        Parameters
        ----------
        net : Decimal
            Price before tax.

        Returns
        -------
        Decimal
            Final price rounded to two decimal places.

        Raises
        ------
        ValueError
            If the supplied price is negative.
        """
        if net < 0:
            message = "Price cannot be negative."
            raise ValueError(message)
        return (net * (Decimal(1) + self.policy.rate())).quantize(
            Decimal("0.01"),
        )
```

La regla aplica un impuesto de ejemplo del 20 %, devuelve dos decimales y rechaza precios negativos. `PriceCalculator` recibe `TaxPolicy` en su constructor. Son clases concretas que el contenedor puede construir sin un registro adicional. Para un contrato abstracto debes registrar una implementación en el [proveedor correspondiente](/es/application/container/providers) y conservar ese registro en el bootstrap existente.

### Recibir el servicio en el método de prueba

Guarda el siguiente módulo en `tests/testing_docs/test_dependency_injection.py`:

```python title="tests/testing_docs/test_dependency_injection.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Verify services resolved by the existing application's test runner."""

from decimal import Decimal

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase

from app.services.testing_prices import PriceCalculator


class TestPriceDependencies(TestCase):
    """Exercise constructor and test-method injection."""

    def testConstructorInjection(self, calculator: PriceCalculator) -> None:
        """
        Resolve the calculator and its constructor dependency.

        Parameters
        ----------
        calculator : PriceCalculator
            Calculator constructed by the current application.

        Returns
        -------
        None
            Assert the price produced by the standard policy.
        """
        self.assertEqual(calculator.total(Decimal(10)), Decimal("12.00"))

    async def testApplicationResolution(self, app: IApplication) -> None:
        """
        Resolve a service explicitly inside an asynchronous test.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Assert successful calculation and invalid-input rejection.
        """
        calculator = await app.make(PriceCalculator)
        self.assertEqual(calculator.total(Decimal(10)), Decimal("12.00"))
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            calculator.total(Decimal(-1))
```

Ejecuta desde la raíz de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/testing_docs/test_dependency_injection.py --no-panel --verbosity 1
```

Se ejecutan **dos métodos**. En el primero el runner resuelve el calculador y, recursivamente, su política. En el segundo inyecta `IApplication` y el propio método espera `app.make(...)`. No necesitas crear `Application`, arrancarla manualmente ni llamar a `asyncio.run()`.

Mantén los tipos inyectables importados y disponibles en tiempo de ejecución; no los ocultes bajo `TYPE_CHECKING`. Usa una anotación directa de clase para la resolución automática. Uniones y metadatos de `Annotated` no seleccionan implementaciones. Los datos de negocio, como el precio, se pasan explícitamente. Para un alias utiliza `await app.make("alias-registrado")` y entrega el resultado a tu colaborador.

El contrato que registra el bootstrap para la aplicación es `IApplication`; no asumas que también registra `IContainer`. El objeto `app` ya expone los métodos públicos del contenedor. Las [reglas de invocación](/es/application/container/bindings-and-invocation) explican cómo se resuelven anotaciones, valores explícitos y parámetros con valores predeterminados.

### Resolver servicios scoped

El runner no abre un scope nuevo por cada método. Si tu servicio se registra con `app.scoped(...)`, entra primero en `async with app.beginScope()` y resuélvelo dentro. No lo solicites como parámetro del método que todavía debe abrir su ámbito: la inyección ocurre antes de entrar en el cuerpo.

También puedes sustituir un colaborador **solo dentro de un scope**. El siguiente archivo utiliza las clases concretas anteriores sin registrar ni reemplazar bindings globales. Guarda `tests/testing_docs/test_scoped_dependencies.py`:

```python title="tests/testing_docs/test_scoped_dependencies.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Replace a collaborator within an explicitly owned test scope."""

from decimal import Decimal

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase

from app.services.testing_prices import PriceCalculator, TaxPolicy


class NoTaxPolicy(TaxPolicy):
    """Supply a deterministic tax-free policy for this test."""

    def rate(self) -> Decimal:
        """
        Return a zero tax rate.

        Returns
        -------
        Decimal
            Rate used only inside the test scope.
        """
        return Decimal(0)


class TestScopedDependencies(TestCase):
    """Verify scoped replacement without changing global registrations."""

    async def testLocalReplacement(self, app: IApplication) -> None:
        """
        Resolve a temporary collaborator only within its scope.

        Parameters
        ----------
        app : IApplication
            Existing application that owns the service container.

        Returns
        -------
        None
            Assert replacement, scope restoration and original behavior.
        """
        original_scope = app.getCurrentScope()
        standard = await app.make(PriceCalculator)
        self.assertEqual(standard.total(Decimal(10)), Decimal("12.00"))

        async with app.beginScope():
            policy = NoTaxPolicy()
            app.instance(TaxPolicy, policy)
            local = await app.make(PriceCalculator)
            self.assertIs(await app.make(TaxPolicy), policy)
            self.assertIs(local.policy, policy)
            self.assertEqual(local.total(Decimal(10)), Decimal("10.00"))

        self.assertIs(app.getCurrentScope(), original_scope)
        restored = await app.make(PriceCalculator)
        self.assertEqual(restored.total(Decimal(10)), Decimal("12.00"))
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_scoped_dependencies.py --no-panel --verbosity 1
```

Se ejecuta **un método**. `app.instance(TaxPolicy, policy)` escribe en el scope activo; el calculador resuelto después recibe esa instancia. Al salir se restaura el scope anterior y la resolución vuelve a la política estándar. No hace falta `override=True` porque este scope nuevo todavía no contiene una entrada para `TaxPolicy`.

Este patrón no sustituye dependencias ya guardadas dentro de un singleton construido antes del bloque. Resuelve al consumidor dentro del scope y elige una vida compatible con la de sus colaboradores. `transient(...)`, `singleton(...)` y `scoped(...)` modifican registros globales incluso dentro de un scope; utilizarlos con `override=True` no es una sustitución local que se revierta al salir.

Salir del scope elimina sus referencias, pero no cierra automáticamente archivos, conexiones ni clientes que almacenes allí. Mantén su limpieza explícita y termina las tareas hijas antes de cerrar el ámbito. Consulta [scopes y concurrencia](/es/application/container/scopes-and-concurrency).

Registra estas clases concretas distintas en el proveedor de pruebas antes de resolverlas.

```python
def register_test_services(app, formatter, catalog, context):
    app.transient(formatter, formatter)
    app.singleton(catalog, catalog)
    app.scoped(context, context)
```

## Resolver dependencias desde los hooks y helpers

`setUp`, `asyncSetUp`, `tearDown`, `asyncTearDown` y sus variantes de clase conservan las firmas de `unittest`: **no reciben parámetros de servicios**. El loader también construye el propio `TestCase`; no agregues dependencias a su constructor.

En `asyncSetUp` puedes recuperar la aplicación existente con `await Application.resolve()` y luego llamar a `await app.make(...)`. Registra la limpieza en cuanto adquieras un recurso. Este módulo resuelve la aplicación desde un hook, invoca un helper con inyección y utiliza un directorio temporal exclusivo. Guarda `tests/testing_docs/test_dependency_fixtures.py`:

```python title="tests/testing_docs/test_dependency_fixtures.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Resolve application services from hooks and clean owned files."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.foundation.contracts.application import IApplication
from orionis.support.facades import Application
from orionis.test import TestCase


class TestDependencyFixtures(TestCase):
    """Keep fixture acquisition and cleanup local to each test."""

    async def asyncSetUp(self) -> None:
        """
        Resolve the existing application and allocate a temporary directory.

        Returns
        -------
        None
            Register directory cleanup before preparing further resources.
        """
        self.app: IApplication = await Application.resolve()
        directory = TemporaryDirectory(prefix="orionis-test-di-")
        self.addCleanup(directory.cleanup)
        self.report = Path(directory.name) / "report.txt"

    def _readName(self, app: IApplication) -> str:
        """
        Read the current application's configured display name.

        Parameters
        ----------
        app : IApplication
            Application explicitly supplied or resolved by invocation.

        Returns
        -------
        str
            Display name represented as text.
        """
        return str(app.config("app.name"))

    async def testHelperInvocation(self, app: IApplication) -> None:
        """
        Invoke a helper with automatic application injection.

        Parameters
        ----------
        app : IApplication
            Existing application supplied to the selected test method.

        Returns
        -------
        None
            Assert identical application and helper results.
        """
        self.assertIs(self.app, app)
        name = await self.app.invoke(self._readName)
        self.assertEqual(name, self._readName(self.app))

    def testOwnedFile(self) -> None:
        """
        Write and read a file owned by this fixture.

        Returns
        -------
        None
            Assert file contents before registered cleanup removes them.
        """
        self.report.write_text("ready", encoding="utf-8")
        self.assertEqual(self.report.read_text(encoding="utf-8"), "ready")
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_dependency_fixtures.py --no-panel --verbosity 1
```

Se ejecutan **dos métodos**. Cada uno dispone de una ruta de archivo dentro de su propio directorio temporal y `addCleanup(directory.cleanup)` elimina ese directorio al terminar, también si falla la preparación después del registro. No se escriben archivos en los discos configurados de la aplicación.

`_readName` es un helper, no un caso descubierto por el patrón predeterminado. `await self.app.invoke(self._readName)` resuelve su parámetro; `self._readName(self.app)` lo recibe explícitamente. Una llamada directa al helper nunca obtiene inyección solo por estar anotado. Si el recurso requiere cierre asíncrono, registra su función con `addAsyncCleanup(...)`; consulta [fixtures y limpieza](/es/testing/cases-and-decorators).

## Qué aísla el runner

| Elemento | Alcance real |
| --- | --- |
| Instancia de `TestCase` y event loop | Son propios del método seleccionado. |
| Aplicación, proveedores, bindings y singletons | Pueden compartirse durante la suite; no se reinician por caso. |
| Scope del contenedor | No se crea uno por método; abre un ámbito explícito para estado independiente. |
| Bases de datos, archivos, colas y caché | Conservan cambios salvo la limpieza que programe la prueba. |
| Tareas y recursos ligados a un loop | Deben terminar y cerrarse en el loop que los utiliza. |

El motor descubre e importa los módulos antes de ejecutar la suite síncrona en un hilo mediante `asyncio.to_thread()`. Esa ejecución copia el contexto del llamador; un objeto de scope heredado sigue siendo el mismo objeto, aunque el caso tenga su propio loop. No supongas que el scope del comando es un ámbito exclusivo de la prueba. El ejemplo anterior recuerda y restaura el ámbito anterior sin depender de que sea `None`.

Un fallo al resolver un argumento ocurre antes de entrar en el cuerpo del método. Un error de importación puede impedir incluso el descubrimiento. Mantén los módulos sin operaciones de red, migraciones ni escrituras al importarlos; prepara recursos en los hooks o en el método y registra su cierre.

Para ejecutar los cinco métodos de esta guía juntos:

```shell
uv run orionis tests --start-dir tests/testing_docs --file-pattern "test_*dependenc*.py" --no-panel --verbosity 1
```

El patrón selecciona los tres archivos de esta guía y debe ejecutar cinco métodos. Los patrones filtran nombres reales de archivos y métodos, no etiquetas como «unit» o «integration».

## Elegir el entorno antes de ejecutar

`uv run orionis tests` no cambia `APP_ENV`, no selecciona otra base de datos ni carga automáticamente un `.env.testing`. Prepara los servicios de prueba antes del bootstrap de la aplicación. `APP_ENV=testing` solo cambia el valor de entorno que consume la configuración; no convierte conexiones, discos o colas de producción en recursos de prueba.

Esta guía no necesita modificar tu `.env`: sus cálculos son locales y sus archivos se crean en directorios temporales. Para integraciones reales utiliza una configuración de pruebas explícita, datos exclusivos y limpieza que la prueba pueda garantizar. No hay rollback automático por heredar de `TestCase`; consulta [pruebas de Database y ORM](/es/orm/testing).

Si mantienes caché compilada de bootstrap entre ejecuciones, revisa sus [rutas e invalidación](/es/application/paths-and-caching) cuando cambie la configuración. Evita reutilizar la caché de otro entorno sin comprobarla. Para otros colaboradores puedes utilizar `unittest.mock` y contextos de parcheo; consulta [dobles de prueba](/es/testing/cases-and-decorators#dobles-de-prueba).

El runner no crea una petición HTTP ni proporciona automáticamente un payload para los parámetros del caso. Pasa los datos explícitamente al probar reglas o schemas. Para MCP utiliza [el cliente de pruebas](/es/mcp/testing), cuyas peticiones sí tienen el scope definido por esa integración. Resolver un servicio de aplicación puede ejecutar I/O real: verifica la configuración antes de invocarlo.

Continúa con [resultados y configuración](/es/testing/results-and-reference).

Usa este código desde otro comando en la aplicación existente. Si lo llamas desde una prueba incluida en la selección, iniciarías la suite de forma recursiva.

```python
from orionis.test.core.engine import TestingEngine


async def run_unit_suite(app):
    engine = TestingEngine(app)
    engine.setStartDir("tests/unit")
    return await engine.run()
```
