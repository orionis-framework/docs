---
title: "TestCase, ciclo de vida y decoradores"
description: "Pruebas síncronas y asíncronas, fixtures, decoradores, aserciones y limpieza de recursos."
editUrl: true
lastUpdated: false
---

<a id="la-clase-base-de-todas-las-pruebas"></a>

## Casos de prueba con inyección de dependencias

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su framework instalado y su bootstrap registrado. Los ejemplos siguientes añaden archivos en `tests/testing_docs/`; no sustituyen la configuración ni arrancan otra aplicación. Elige nombres libres si estos archivos ya existen en tu proyecto.

Importa `TestCase` desde `orionis.test`. Este primer módulo completo muestra las dos formas de método admitidas:

```python title="tests/testing_docs/test_case_totals.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify synchronous and asynchronous calculations in the application."""

from orionis.test import TestCase


async def calculate_total() -> int:
    """
    Return the total used by the asynchronous example.

    Returns
    -------
    int
        Total of the example values.
    """
    return 2 + 3


class TestTotals(TestCase):
    """Verify totals through the application's test runner."""

    def testAddition(self) -> None:
        """
        Verify a synchronous calculation.

        Returns
        -------
        None
            Assert the calculated total.
        """
        self.assertEqual(2 + 3, 5)

    async def testAsyncCalculation(self) -> None:
        """
        Await a calculation on the case's event loop.

        Returns
        -------
        None
            Assert the awaited total.
        """
        self.assertEqual(await calculate_total(), 5)
```

Ejecuta el archivo desde esa misma raíz:

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_totals.py --no-panel --verbosity 1
```

El resultado esperado es **dos métodos aprobados**. El comando nativo arranca la aplicación y sus proveedores antes de ejecutar la suite. Ejecutar el archivo directamente o añadir `unittest.main()` no proporciona ese arranque para la inyección de Orionis. Si tu aplicación registra su propio comando `tests`, utiliza `uv run orionis test` con las mismas opciones para seleccionar explícitamente el runner incorporado.

`TestCase` extiende `unittest.IsolatedAsyncioTestCase`: admite `def` y `async def`, conserva las aserciones heredadas y proporciona un event loop aislado por método ejecutado. Los métodos seleccionados pasan por `Application.invoke` de la aplicación, incluidos los síncronos. En un método asíncrono, espera la operación directamente con `await`. Devuelve `None`; comunica el resultado mediante aserciones o excepciones.

El loader construye cada caso con el nombre del método seleccionado. `TestCase(method_name="runTest")` es la firma de su constructor, no un punto de inyección. Conserva el constructor heredado y utiliza hooks de ciclo de vida para la preparación. El loop aislado no crea otra aplicación, servicios singleton nuevos ni una transacción de base de datos; consulta [inyección y aislamiento](/es/testing/dependency-injection).

## Ciclo de vida

Cuando la preparación y el teardown terminan correctamente, el orden es:

```mermaid
flowchart TD
    A["setUpClass: una vez por clase"] --> B["setUp: antes de cada método"]
    B --> C["asyncSetUp"]
    C --> D["Prueba mediante Application.invoke"]
    D --> E["asyncTearDown"]
    E --> F["tearDown"]
    F --> G["Cleanups registrados: orden inverso"]
    G --> H{¿Quedan métodos?}
    H -->|Sí| B
    H -->|No| I["tearDownClass y cleanups de clase"]
```

| Hook | Firma que se implementa | Uso |
| --- | --- | --- |
| `setUp` | `def setUp(self) -> None` | Preparar valores y recursos síncronos para un método. |
| `asyncSetUp` | `async def asyncSetUp(self) -> None` | Preparar recursos que requieren `await`, después de `setUp`. |
| `asyncTearDown` | `async def asyncTearDown(self) -> None` | Finalizar estado asíncrono después de la prueba. |
| `tearDown` | `def tearDown(self) -> None` | Finalizar estado síncrono después de `asyncTearDown`. |
| `setUpClass` | `@classmethod def setUpClass(cls) -> None` | Preparar estado síncrono compartido por la clase. |
| `tearDownClass` | `@classmethod def tearDownClass(cls) -> None` | Finalizar síncronamente ese estado compartido. |

Los seis hooks conservan sus firmas de `unittest` y **no reciben inyección automática**. Por ejemplo, añadir `app: IApplication` a `asyncSetUp` no está admitido. Resuelve la dependencia explícitamente en el hook como muestra la [guía de aislamiento](/es/testing/dependency-injection).

Los caminos de error importan al gestionar recursos:

- Si falla `setUp`, no se ejecutan `asyncSetUp`, la prueba ni su teardown. Si falla `asyncSetUp`, no se ejecutan la prueba ni su teardown. En ambos casos se intentan las limpiezas por prueba que ya estén registradas.
- Tras una preparación correcta, una aserción fallida o una excepción inesperada en la prueba no impide intentar su teardown. Si `asyncTearDown` lanza una excepción, no se alcanza la llamada posterior a `tearDown`; se siguen intentando los cleanups registrados.
- Si falla `setUpClass`, no se ejecutan las pruebas de esa clase ni `tearDownClass`, pero se intentan sus cleanups de clase registrados. Una clase omitida no ejecuta sus fixtures de clase.
- Los cleanups se ejecutan en orden inverso al registro. Un error durante una limpieza se informa y se siguen intentando las limpiezas restantes.

El loop aislado se cierra al terminar el caso y cancela las tareas pendientes. Finaliza explícitamente los recursos y tareas propios mientras ese loop esté disponible; la cancelación final no confirma que un trabajo en segundo plano haya terminado. Los singletons de la aplicación que mantienen conexiones creadas en otro loop pueden requerir un reemplazo de prueba o un recurso creado dentro del loop del caso.

```python
from asyncio import Queue
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.test import TestCase


class TestReportQueue(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.root = Path(cls.enterClassContext(TemporaryDirectory()))
        cls.pending = []
        cls.addClassCleanup(cls.pending.clear)

    def setUp(self):
        super().setUp()
        self.output = Path(self.enterContext(TemporaryDirectory(dir=self.root)))

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.queue = Queue()
        await self.queue.put("daily")

    async def test_report(self):
        label = await self.queue.get()
        self.queue.task_done()
        self.assertEqual(label, "daily")
        self.assertTrue(self.output.is_dir())

    async def asyncTearDown(self):
        self.queue.shutdown(immediate=True)
        await super().asyncTearDown()

    def tearDown(self):
        self.assertTrue(self.output.is_dir())
        super().tearDown()

    @classmethod
    def tearDownClass(cls):
        cls.pending.clear()
        super().tearDownClass()
```

### Preparar y limpiar recursos

Este módulo completo utiliza un recurso asíncrono local de prueba y un directorio temporal de salida. No altera archivos de la aplicación ni servicios externos:

```python title="tests/testing_docs/test_case_resources.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify resource ownership and cleanup within an application test."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.test import TestCase


class AsyncBuffer:
    """Provide a small asynchronous resource for the test fixture."""

    def __init__(self) -> None:
        """
        Initialize the resource's local state.

        Returns
        -------
        None
            Create an open buffer with no values.
        """
        self.closed = False
        self.values: list[str] = []

    async def write(self, value: str) -> None:
        """
        Append a value while the buffer is open.

        Parameters
        ----------
        value : str
            Value to append.

        Returns
        -------
        None
            Store the supplied value.

        Raises
        ------
        RuntimeError
            If the buffer has already closed.
        """
        if self.closed:
            message = "Buffer is closed"
            raise RuntimeError(message)
        self.values.append(value)

    async def close(self) -> None:
        """
        Close the resource without affecting other tests.

        Returns
        -------
        None
            Mark the buffer closed.
        """
        self.closed = True


class TestExport(TestCase):
    """Verify an export using resources owned by this case."""

    def setUp(self) -> None:
        """
        Create a temporary directory and register its cleanup.

        Returns
        -------
        None
            Store the case's isolated output directory.
        """
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    async def asyncSetUp(self) -> None:
        """
        Create the buffer and register its cleanup checks.

        Returns
        -------
        None
            Schedule closure before checking the buffer's final state.
        """
        self.buffer = AsyncBuffer()
        self.addCleanup(self.checkBufferClosed)
        self.addAsyncCleanup(self.buffer.close)

    def checkBufferClosed(self) -> None:
        """
        Verify cleanup order before removing the output directory.

        Returns
        -------
        None
            Assert closure while the directory still exists.
        """
        self.assertTrue(self.buffer.closed)
        self.assertTrue(self.directory.is_dir())

    async def testExport(self) -> None:
        """
        Write and read an export without touching application files.

        Returns
        -------
        None
            Assert the exported content.
        """
        await self.buffer.write("ready")
        target = self.directory / "export.txt"
        target.write_text(self.buffer.values[0], encoding="utf-8")
        self.assertEqual(target.read_text(encoding="utf-8"), "ready")
```

Ejecútalo con:

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_resources.py --no-panel --verbosity 1
```

El resultado esperado es **un método aprobado**, incluidas sus aserciones de limpieza. Registrar no ejecuta una limpieza: utiliza `self.addAsyncCleanup(self.buffer.close)`, sin `await` ni paréntesis en `close`. Primero se cierra el buffer; después `checkBufferClosed` verifica el cierre mientras el directorio todavía existe; por último, `directory.cleanup` elimina el directorio. Registra la limpieza justo después de adquirir un recurso para poder liberarlo aunque falle una preparación posterior.

### Métodos para gestionar recursos

Las firmas de los métodos heredados siguientes omiten `self` y `cls`:

| Método | Resultado y comportamiento |
| --- | --- |
| `addCleanup(function, /, *args, **kwargs)` | Registra una limpieza síncrona por prueba; devuelve `None`. |
| `addAsyncCleanup(func, /, *args, **kwargs)` | Registra una limpieza asíncrona por prueba; devuelve `None`. |
| `enterContext(cm)` | Entra en un contexto síncrono, registra su salida y devuelve el resultado de `__enter__`. |
| `await enterAsyncContext(cm)` | Entra en un contexto asíncrono, registra su salida y devuelve el resultado de `__aenter__`. |
| `doCleanups()` | Ejecuta anticipadamente los cleanups por prueba y devuelve si tuvieron éxito. Normalmente lo llama el runner. |
| `addClassCleanup(function, /, *args, **kwargs)` | Registra una limpieza síncrona de clase; devuelve `None`. |
| `enterClassContext(cm)` | Entra en un contexto síncrono de clase, registra su salida y devuelve el resultado de `__enter__`. |
| `doClassCleanups()` | Ejecuta anticipadamente los cleanups de clase; normalmente lo llama la suite. |

Para el contexto síncrono de un directorio, `self.directory = Path(self.enterContext(TemporaryDirectory()))` sustituye la creación del directorio y el registro de su limpieza anteriores. Para un context manager asíncrono, espera `self.enterAsyncContext(...)` dentro de un hook o método asíncrono. Esta clase base no tiene un hook `setUpClass` asíncrono.

Las fixtures de módulo pueden utilizar funciones síncronas `setUpModule()` y `tearDownModule()` sin parámetros inyectados. Mantén los recursos vinculados al loop en hooks asíncronos por prueba. Para recursos compartidos de clase o módulo, registra su limpieza de clase o módulo en cuanto termine la adquisición; un cleanup por prueba no libera algo adquirido antes de que se ejecute el primer caso.

El ejecutor cierra los recursos en orden inverso al registro. La función independiente ilustra la limpieza anticipada de un recurso gestionado manualmente.

```python
from contextlib import AsyncExitStack
from unittest import TestCase as ManualCase
from orionis.test import TestCase


class TestReportResources(TestCase):
    async def test_cleanup(self):
        stack = await self.enterAsyncContext(AsyncExitStack())
        labels = ["draft"]
        self.addCleanup(labels.clear)
        self.addAsyncCleanup(stack.aclose)
        self.assertEqual(labels, ["draft"])


def release_manual_fixture():
    case = ManualCase()
    entries = ["pending"]
    case.addCleanup(entries.clear)
    completed = case.doCleanups()
    TestReportResources.addClassCleanup(entries.clear)
    TestReportResources.doClassCleanups()
    return completed, entries
```

## Decoradores admitidos

Orionis no exporta decoradores propios para controlar resultados. Importa los siguientes desde `unittest`; funcionan con métodos síncronos y asíncronos:

| Decorador | Uso |
| --- | --- |
| `@skip(reason)` | Omitir un método o clase e indicar el motivo. |
| `@skipIf(condition, reason)` | Omitir cuando la condición es verdadera. |
| `@skipUnless(condition, reason)` | Ejecutar solo cuando la condición es verdadera. |
| `@expectedFailure` | Esperar un fallo dentro del método marcado. |

Esta demostración completa incluye deliberadamente un fallo de aserción y omisiones para mostrar cómo se informan; no es una suite que declare aprobados sus cuatro métodos:

```python title="tests/testing_docs/test_case_decorators.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Demonstrate deliberate skips and an expected assertion failure."""

import sys
from unittest import expectedFailure, skip, skipIf, skipUnless

from orionis.test import TestCase


class TestCompatibility(TestCase):
    """Demonstrate the outcome decorators inherited from unittest."""

    @skip("Demonstrate an explicit omission")
    def testExplicitSkip(self) -> None:
        """
        Demonstrate a body excluded by its skip marker.

        Returns
        -------
        None
            Leave this body unexecuted.
        """
        self.fail("The skip marker prevents this assertion")

    @skipIf(sys.platform == "win32", "Demonstrate a Unix-only check")
    async def testUnixPlatform(self) -> None:
        """
        Verify the platform when its conditional skip allows execution.

        Returns
        -------
        None
            Assert that the platform is not Windows.
        """
        self.assertNotEqual(sys.platform, "win32")

    @skipUnless(sys.platform == "win32", "Demonstrate a Windows-only check")
    def testWindowsPlatform(self) -> None:
        """
        Verify the platform when its requirement allows execution.

        Returns
        -------
        None
            Assert that the platform is Windows.
        """
        self.assertEqual(sys.platform, "win32")

    @expectedFailure
    async def testExpectedFailure(self) -> None:
        """
        Produce a controlled failure to demonstrate outcome reporting.

        Returns
        -------
        None
            Let unittest classify the intentional assertion failure.
        """
        self.assertEqual("actual", "expected")
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_decorators.py --no-panel --verbosity 1
```

Tanto en Windows como en Unix, espera **un registro `PASSED` y tres `SKIPPED`**, incluido el fallo esperado, y código de salida `0`. No cuentes las omisiones como cobertura aprobada. Los tres decoradores de omisión también admiten clases completas. Un método omitido por su decorador no ejecuta sus fixtures por prueba. `self.skipTest(reason)` permite decidir durante la preparación o el método; se siguen ejecutando los cleanups ya registrados.

En pruebas reales, utiliza `expectedFailure` solo para un defecto identificado cuya aserción deba fallar. No convierte un error de preparación, teardown o cleanup en un fallo esperado. Orionis exporta los fallos esperados como `SKIPPED`; un **éxito inesperado** se exporta como `FAILED` y hace que el comando termine con error. Retira la marca cuando corrijas el defecto. El fallo deliberado anterior solo demuestra esa clasificación.

## Aserciones, excepciones y subpruebas

Utiliza aserciones heredadas como `assertEqual`, `assertTrue`, `assertIsNone`, `assertIsInstance`, `assertIn`, `assertCountEqual` y `assertAlmostEqual`. Comprueban valores, identidad, pertenencia y comparaciones numéricas sin importar funciones de aserción adicionales. `assertRaises` y `assertRaisesRegex` pueden envolver una llamada con `await`. `subTest` identifica cada entrada y permite continuar con las siguientes si fail-fast está desactivado:

```python title="tests/testing_docs/test_case_quantities.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Verify awaited parsing with subtests and exception assertions."""

from orionis.test import TestCase


async def parse_quantity(value: str) -> int:
    """
    Parse the integer quantity supplied by the example.

    Parameters
    ----------
    value : str
        Quantity to parse.

    Returns
    -------
    int
        Parsed quantity.

    Raises
    ------
    ValueError
        If the value is not an integer string.
    """
    return int(value)


class TestQuantities(TestCase):
    """Verify valid and invalid quantities independently."""

    async def testValidQuantities(self) -> None:
        """
        Verify several inputs while retaining their subtest identifiers.

        Returns
        -------
        None
            Assert the parsed quantities.
        """
        for text, expected in [("0", 0), ("12", 12)]:
            with self.subTest(text=text):
                self.assertEqual(await parse_quantity(text), expected)

    async def testInvalidQuantity(self) -> None:
        """
        Verify the exception from an invalid awaited parse.

        Returns
        -------
        None
            Assert the exception's type and message.
        """
        with self.assertRaisesRegex(ValueError, "invalid literal") as captured:
            await parse_quantity("invalid")
        self.assertIsInstance(captured.exception, ValueError)
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_quantities.py --no-panel --verbosity 1
```

Espera **dos métodos aprobados**. Las dos entradas correctas de `testValidQuantities` no producen registros adicionales. Una subprueba fallida genera su propio registro con identificador parametrizado; una aserción produce `FAILED` y otra excepción inesperada produce `ERRORED`. No asumas que la cantidad de registros exportados siempre coincide con la de métodos. `--fail-fast 1` detiene la ejecución tras la primera subprueba fallida o con error.

Las aserciones heredadas `assertWarns`, `assertLogs` y `assertNoLogs` permiten comprobar advertencias y registros emitidos mediante el logging estándar de Python. Un handler propio de la aplicación puede tener otro transporte y filtrado; elige la aserción adecuada para el colaborador probado.

## Dobles de prueba

`unittest.mock` sustituye un colaborador sin contactar con un transporte real. Este módulo completo declara un gateway concreto y solicita que Orionis lo inyecte. Su constructor no necesita argumentos, por lo que este ejemplo no requiere registrar un proveedor. Un contrato abstracto de la aplicación sí debe tener su binding habitual o uno explícito de prueba:

```python title="tests/testing_docs/test_case_notifications.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify an injected collaborator with an asynchronous test double."""

from unittest.mock import AsyncMock, patch

from orionis.test import TestCase


class NotificationGateway:
    """Declare the collaborator replaced during this test."""

    async def send(self, recipient: str) -> str:
        """
        Reject a call that lacks the application's real transport.

        Parameters
        ----------
        recipient : str
            Intended notification recipient.

        Returns
        -------
        str
            Delivery reference when a transport is configured.

        Raises
        ------
        RuntimeError
            If this unconfigured demonstration gateway is called directly.
        """
        message = f"Cannot send to {recipient}: configure a real transport first."
        raise RuntimeError(message)


class TestNotifications(TestCase):
    """Verify a notification without contacting a delivery service."""

    async def testSend(self, gateway: NotificationGateway) -> None:
        """
        Replace the injected gateway for the duration of one operation.

        Parameters
        ----------
        gateway : NotificationGateway
            Concrete collaborator resolved by the application container.

        Returns
        -------
        None
            Assert the returned reference and awaited call.
        """
        fake = AsyncMock(return_value="accepted")
        with patch.object(gateway, "send", new=fake):
            result = await gateway.send("user@example.com")

        self.assertEqual(result, "accepted")
        fake.assert_awaited_once_with("user@example.com")
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_case_notifications.py --no-panel --verbosity 1
```

Espera **un método aprobado**. `AsyncMock` devuelve un resultado que se espera con `await`; `assert_awaited_once_with` verifica tanto la espera como los argumentos. El contexto `patch.object` restaura `send` al salir, incluso si una aserción u operación lanza una excepción. Este ejemplo no envía una notificación real.

Parchea el objeto utilizado por el código probado. El decorador `patch` puede añadir argumentos a la firma que Orionis inspecciona para la inyección; la forma de contexto anterior evita esa interacción. Mantén las anotaciones inyectadas disponibles en runtime en lugar de importarlas solo bajo `TYPE_CHECKING`. Parchear un singleton compartido afecta a sus otros consumidores mientras el parche esté activo; utiliza una dependencia de prueba aislada si hay trabajo concurrente que pueda acceder a él.

## Utilidades específicas de TestCase

### `setMethodPattern(pattern: str) -> None`

Este método de clase establece el glob local al contexto que decide si un método seleccionado se envuelve con la invocación de la aplicación. El valor predeterminado es `test*`. El motor aplica su patrón de descubrimiento al construir los casos y restaura después el contexto anterior, también ante errores.

Prefiere `--method-pattern "check*"` del comando nativo al seleccionar otro prefijo: así el motor descubre y envuelve los métodos coincidentes. Llamar solo a `TestCase.setMethodPattern()` no configura un `unittest.TestLoader` externo ni vuelve a envolver instancias ya creadas. Los hooks de ciclo de vida y métodos privados nunca se envuelven para inyección.

```python
from contextvars import copy_context
from orionis.test import TestCase


def create_selected_case(case_type):
    TestCase.setMethodPattern("check*")
    return case_type("check_report")


def make_case(case_type):
    return copy_context().run(create_selected_case, case_type)
```

### `await mcp(server, config=None, *, app=None) -> McpTestClient`

Crea un cliente MCP en proceso para una clase de servidor o un servidor compilado. Por defecto utiliza la aplicación arrancada por el runner nativo. `config` admite un `McpConfig`; omitirlo utiliza los valores predeterminados del cliente. El parámetro opcional `app=` acepta un contenedor explícito cuyo ciclo de vida sigue siendo responsabilidad de quien llama. En las pruebas de esta aplicación, normalmente se omite para reutilizar la aplicación existente.

Las llamadas del cliente abren sus propios scopes de petición; ese aislamiento pertenece al cliente MCP y no a todos los `TestCase`. Ejecutan el dispatch real del servidor y pueden producir efectos en la aplicación. Consulta la [guía completa de pruebas MCP](/es/mcp/testing) para aserciones de herramientas y limpieza de suscripciones.

Continúa con [escritura y ejecución de pruebas](/es/testing/writing-and-running-tests), [inyección y aislamiento](/es/testing/dependency-injection) y [resultados y configuración](/es/testing/results-and-reference).

Usa el servidor de ejemplo de Slim MCP o adapta la importación y la herramienta a las de tu proyecto.

```python
from app.mcp.servers.example import ExampleServer
from orionis.test import TestCase


class TestEcho(TestCase):
    async def test_echo(self):
        client = await self.mcp(ExampleServer)
        result = await client.tool("echo", {"message": "daily"})
        result.assertOk()
        result.assertTextContains("daily")
```
