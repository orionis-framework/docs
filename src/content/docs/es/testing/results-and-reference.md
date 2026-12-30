---
title: "Resultados, configuración y referencia"
description: "Opciones de uv run orionis tests, descubrimiento, verbosidad, configuración, informes JSON y API del motor de pruebas."
editUrl: true
lastUpdated: false
---

Ejecuta las pruebas desde la raíz de tu aplicación existente. Si el caso recibe servicios del contenedor, consulta [creación e inyección de dependencias](/es/testing/writing-and-running-tests) para preparar el primero.

## Ejecutar la suite

Utiliza el entorno seleccionado por uv:

```bash
uv run orionis tests
```

Si la aplicación registra su propio comando `tests`, utiliza `uv run orionis test` para seleccionar el runner nativo. El comando arranca la aplicación y resuelve el motor registrado en el contenedor. Ejecutar directamente `python -m unittest` omite ese arranque: los métodos de `TestCase` que delegan en la aplicación necesitan que esta ya esté inicializada.

Consulta las opciones instaladas en tu proyecto:

```bash
uv run orionis tests --help
```

### Opciones de ejecución

El comando no tiene argumentos posicionales. Todas estas opciones son opcionales:

| Opción | Valor y efecto |
| --- | --- |
| `--verbosity N`, `-v N` | Entero `0`, `1` o `2`. Sobrescribe `testing.verbosity`; valor configurado predeterminado: `2`. |
| `--fail-fast N`, `-f N` | Entero: `1` detiene ante el primer fallo o error; `0` continúa. Sobrescribe `testing.fail_fast`, incluso con `0`. Predeterminado configurado: `False`. |
| `--start-dir RUTA`, `-s RUTA` | Directorio o archivo Python del descubrimiento. Predeterminado configurado: `tests`. |
| `--file-pattern PATRÓN` | Glob de nombres de archivos, inicialmente `test_*.py`. |
| `--method-pattern PATRÓN` | Glob para filtrar los métodos descubiertos, inicialmente `test*`. |
| `--panel` | Activa los paneles de inicio y resumen; comportamiento predeterminado del CLI. |
| `--no-panel` | Desactiva los paneles de inicio y resumen y evita limpiar la consola. No cambia la verbosidad de cada resultado. |
| `--help`, `-h` | Muestra la ayuda sin ejecutar las pruebas. |

`--fail-fast` necesita un valor: escribe `--fail-fast 1`, no únicamente `--fail-fast`. Aunque el parser acepta otros enteros, solo `1` activa esta opción en el CLI; utiliza `0` o `1`. Una verbosidad fuera de `0`, `1` y `2` genera `ValueError`.

```bash
# Filtrar un directorio y una familia de casos.
uv run orionis tests --start-dir tests/unit --file-pattern "test_invoice*.py" --method-pattern "testCalculate*"

# Detenerse ante el primer resultado fallido o con error.
uv run orionis tests --fail-fast 1 --verbosity 2

# Continuar aunque la configuración general active fail-fast.
uv run orionis tests --fail-fast 0 --no-panel --verbosity 1
```

### Descubrimiento y filtros

El motor recorre el directorio de inicio y sus subdirectorios en orden, incluso sin `__init__.py`. Un archivo `.py` explícito selecciona solo ese módulo e ignora el glob de archivos. Los archivos deben poder importarse desde la raíz de descubrimiento, normalmente la de la aplicación.

Los patrones son globs, como `test_user*.py`, `testCreate*` o `check*`, no expresiones regulares. El loader del motor utiliza directamente el glob de métodos: `--method-pattern 'check*'` permite seleccionar métodos con ese prefijo. Usa nombres convencionales `test...` salvo que necesites otro prefijo.

`start_dir` relativo se resuelve desde la raíz de descubrimiento, por defecto `app.basePath`. La ruta resuelta debe existir dentro de esa raíz y ser un directorio o archivo Python. Las rutas inexistentes y los errores del recorrido del sistema de archivos se propagan. Si el módulo ya se importó desde otra raíz, se lanza `ImportError`; usa procesos separados para proyectos con nombres de módulo coincidentes.

Los filtros sin coincidencias producen una suite vacía. El CLI informa que no se ejecutaron pruebas y devuelve `1`; una ejecución vacía no es una validación satisfactoria. Los fallos de importación representados por el loader se conservan como errores aunque el filtro de métodos no coincida. Otras excepciones de descubrimiento se propagan y pueden impedir un informe por caso.

## Configuración de las pruebas

`config/testing.py` define `BootstrapTesting(Testing)`, una configuración inmutable con argumentos por nombre. Sus seis propiedades se establecen en ese archivo o mediante las variables que ya lee:

| Propiedad | Tipo y valor predeterminado | Variable de entorno |
| --- | --- | --- |
| `verbosity` | `int \| VerbosityMode`, `VerbosityMode.DETAILED` → `2` | `TESTING_VERBOSITY` |
| `fail_fast` | `bool`, `False` | `TESTING_FAIL_FAST` |
| `start_dir` | `str`, `"tests"` | `TESTING_START_DIR` |
| `file_pattern` | `str`, `"test_*.py"` | `TESTING_FILE_PATTERN` |
| `method_pattern` | `str`, `"test*"` | `TESTING_METHOD_PATTERN` |
| `cache_results` | `bool`, `False` | `TESTING_CACHE_RESULTS` |

Por ejemplo, en `.env`:

```dotenv
TESTING_VERBOSITY=int:1
TESTING_FAIL_FAST=bool:false
TESTING_START_DIR=tests
TESTING_FILE_PATTERN=test_*.py
TESTING_METHOD_PATTERN=test*
TESTING_CACHE_RESULTS=bool:true
```

Los prefijos producen tipos reales al construir la configuración. La plantilla lee `Env` al construir la configuración; durante la ejecución consulta `IApplication.config()` para utilizar el mismo estado que el resto de la aplicación. Consulta [Entorno](/es/environment) para configurar su carga y persistencia.

Para cambiar valores predeterminados en `config/testing.py`, conserva la clase y las lecturas de las seis variables. Este ejemplo propone salida compacta, fail-fast y reportes JSON; integra los campos necesarios sin descartar tus personalizaciones:

```python title="config/testing.py"
"""Configure native testing defaults while preserving environment overrides."""

from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.testing import Testing, VerbosityMode


@dataclass(frozen=True, kw_only=True)
class BootstrapTesting(Testing):
    """Configure the existing application's test runner."""

    verbosity: int | VerbosityMode = field(
        default_factory=lambda: Env.get("TESTING_VERBOSITY", VerbosityMode.MINIMAL),
    )
    fail_fast: bool = field(
        default_factory=lambda: Env.get("TESTING_FAIL_FAST", True),
    )
    start_dir: str = field(
        default_factory=lambda: Env.get("TESTING_START_DIR", "tests/unit"),
    )
    file_pattern: str = field(
        default_factory=lambda: Env.get("TESTING_FILE_PATTERN", "test_*.py"),
    )
    method_pattern: str = field(
        default_factory=lambda: Env.get("TESTING_METHOD_PATTERN", "test*"),
    )
    cache_results: bool = field(
        default_factory=lambda: Env.get("TESTING_CACHE_RESULTS", True),
    )
```

Las variables de entorno conservan prioridad sobre estos valores predeterminados. Si la aplicación usa configuración compilada, actualiza su snapshot siguiendo [caché de la aplicación](/es/application/paths-and-caching) antes de esperar cambios en la ejecución.

```python
def describe_test_settings(app):
    return app.config("testing")
```

### Validación y precedencia

`Testing` normaliza `VerbosityMode` a su entero. Solo admite `0`, `1` y `2`; un booleano no es una verbosidad válida. `fail_fast` y `cache_results` deben ser booleanos reales, no `1` ni cadenas. Los otros tres campos deben ser cadenas no vacías ni compuestas únicamente de espacios. Los tipos inválidos producen `TypeError`; una verbosidad fuera de rango o una cadena vacía producen `ValueError`. No se comprueba aquí que el directorio exista.

La precedencia normal es **opción CLI → configuración de la aplicación → valor predeterminado del motor**. Omitir una opción conserva lo configurado; los valores explícitos `--verbosity 0` y `--fail-fast 0` prevalecen. Para directorio y patrones, una cadena CLI vacía vuelve al valor configurado.

El motor admite aplicaciones sin alguna clave: usa `2`, `False`, `tests`, `test_*.py`, `test*` y `False`, respectivamente. Los paneles se controlan por CLI o `withoutPanel()`; no existe un campo `with_panel` en `Testing`.

## Verbosidad y paneles

| Valor | Enum | Salida por resultado |
| --- | --- | --- |
| `0` | `VerbosityMode.SILENT` | No imprime cada resultado. |
| `1` | `VerbosityMode.MINIMAL` | Línea compacta con estado, identificador y tiempo. Los nombres largos pueden truncarse visualmente. |
| `2` | `VerbosityMode.DETAILED` | Panel con nombre, clase, método, módulo y archivo. Fallos y errores añaden excepción, mensaje y contexto de código disponible. |

Los paneles externos son independientes: inicio con fecha, PID y la clase del bucle de eventos activo en `Reactor Event Loop` (o `No running loop`); resumen con totales por estado y tiempo. `--verbosity 0` conserva ambos salvo que también indiques `--no-panel`.

```bash
# Sin presentación del runner; las pruebas todavía pueden imprimir su propia salida.
uv run orionis tests --verbosity 0 --no-panel

# Una línea por resultado, sin limpiar la terminal ni mostrar paneles externos.
uv run orionis tests --verbosity 1 --no-panel
```

`--no-panel` no desactiva los paneles individuales de verbosidad `2`. El comando no ofrece flags de captura de `stdout`, paralelismo, cobertura ni emisión JSON por consola.

## Estados y código de salida

`TestStatus` es un enum de cadenas:

| Estado | Interpretación |
| --- | --- |
| `PASSED` | El caso terminó sin fallo ni error. |
| `FAILED` | Falló una aserción. Incluye un éxito inesperado de `expectedFailure`. |
| `ERRORED` | Excepción que no corresponde a un fallo de aserción. |
| `SKIPPED` | Caso omitido o fallo marcado como esperado. |

El CLI devuelve **`1` ante una lista vacía o cualquier resultado `FAILED` o `ERRORED`**, y `0` para resultados no vacíos sin fallos ni errores. Las omisiones siguen siendo `SKIPPED`, no aprobaciones. Una suite no vacía compuesta solo por `SKIPPED` también devuelve `0`: verifica los conteos si tu CI exige casos aprobados. Conserva el código en integración continua. Fail-fast detiene los casos posteriores tras un fallo, error o éxito inesperado, incluidas las subpruebas fallidas; no omite la limpieza del caso.

Una subprueba fallida exporta su identidad con los parámetros de `subTest()`. Las subpruebas satisfactorias no generan entradas individuales. Los totales cuentan resultados registrados y pueden diferir del número de métodos cuando existen varias subpruebas fallidas o errores adicionales de ciclo de vida.

## Resultados JSON

Activa `cache_results=True` en configuración o `TESTING_CACHE_RESULTS=bool:true` en `.env`, y ejecuta normalmente:

```bash
uv run orionis tests --verbosity 1 --no-panel
```

El motor crea el directorio y escribe una lista JSON en:

```text
storage/framework/cache/testing/<timestamp-en-segundos>-<uuid>.json
```

La base real es `app.path("storage_framework")`; personalizar esa ruta cambia el destino. **No existe `--json`**: el JSON es un archivo independiente de la consola. Se guarda después del runner, también con resultados fallidos o una lista vacía. Una excepción que impida completar el descubrimiento o el runner puede impedir la escritura; los errores al escribir se propagan.

Ejemplo de estructura para un resultado satisfactorio; identificadores, ruta y duración cambian en cada ejecución:

```json
[
  {
    "id": 123456,
    "name": "tests.unit.test_totals.TotalTest.testTotal",
    "status": "PASSED",
    "execution_time": 0.002,
    "error_message": null,
    "traceback": null,
    "class_name": "TotalTest",
    "method": "testTotal",
    "module": "tests.unit.test_totals",
    "file_path": "/srv/project/tests/unit/test_totals.py",
    "doc_string": null,
    "exception": null,
    "line_no": null,
    "source_code": []
  }
]
```

Cada entrada corresponde a un `TestResult`, una dataclass congelada y de argumentos por nombre; sus listas anidadas de diagnósticos siguen siendo mutables:

| Campo | Contenido |
| --- | --- |
| `id` | Identidad Python del objeto caso o subprueba en esa ejecución; no es persistente. |
| `name` | Nombre completo de `test.id()` o de la subprueba; útil para comparar informes. |
| `status` | Una de las cuatro cadenas de `TestStatus`. |
| `execution_time` | Segundos desde el inicio del caso hasta registrar el resultado. |
| `error_message` | Texto de la excepción, o `None`. |
| `traceback` | Lista de fragmentos del traceback formateado, o `None`. |
| `class_name`, `method`, `module` | Metadatos del caso. |
| `file_path` | Archivo de la clase cuando se puede inspeccionar, o `None`. |
| `doc_string` | Docstring del método, o `None`. |
| `exception` | Nombre de la clase de excepción, o `None`. |
| `line_no` | Línea asociada al contexto de error detectado, o `None`. |
| `source_code` | Pares `(número_de_línea, código)`; en JSON, listas de dos elementos. Puede estar vacío. |

Los cuatro primeros campos son obligatorios al construir `TestResult`; los restantes admiten `None`. El procesador utiliza `[]` cuando no extrae código. `toDict()` devuelve la representación usada por el motor. Un `skip` ordinario no almacena el motivo como campo separado; un fallo esperado conserva diagnósticos aunque se exporte como `SKIPPED`.

Los informes pueden contener rutas locales, mensajes, tracebacks y extractos del código: conserva su acceso y retención bajo las políticas de tu aplicación.

Los nombres combinan la marca de tiempo con un identificador único, por lo que las ejecuciones del mismo segundo conservan informes separados. No hay retención automática ni un selector del nombre. Estos archivos no impiden repetir las pruebas. Si utilizas configuración compilada, sigue [caché de la aplicación](/es/application/paths-and-caching) para actualizarla.

## Motor y fachada Test

El proveedor diferido registra `ITestingEngine → TestingEngine` como singleton y fija la fachada `Test` al arrancarlo. Se importa el contrato desde `orionis.test.contracts.engine`, la implementación desde `orionis.test.core.engine` y la fachada desde `orionis.support.facades`. `orionis.test` exporta `TestCase`, `McpTestClient` y `McpTestResponse`; no exporta el motor.

Los setters son síncronos y mutan la instancia. No reconfigures el singleton mientras otro componente lo utiliza. Para filtros independientes, construye `TestingEngine(app)` con la **aplicación actual**. Este comando completo usa esa instancia y comprueba además que contrato y fachada resuelven el mismo singleton:

```python title="app/console/commands/testing_report_command.py"
"""Run selected application tests with independently configured filters."""

import json
from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.support.facades import Test
from orionis.test.contracts.engine import ITestingEngine
from orionis.test.core.engine import TestingEngine
from orionis.test.enums.status import TestStatus


class TestingReportCommand(BaseCommand):
    """Report outcomes for the documented price tests."""

    signature: str = "docs:test-report"
    description: str = "Run the documented price tests and summarize outcomes."
    timestamps: bool = False

    async def handle(self, app: IApplication, shared: ITestingEngine) -> int:
        """
        Run the selected suite without changing the shared engine filters.

        Parameters
        ----------
        app : IApplication
            Existing application containing the selected test module.
        shared : ITestingEngine
            Deferred singleton supplied by the application container.

        Returns
        -------
        int
            Return one for empty results, failures or errors; otherwise zero.
        """
        facade_engine = await Test.resolve()
        engine = TestingEngine(app)
        engine.setStartDir("tests/unit/test_price.py")
        engine.setMethodPattern("test*")
        engine.setFailFast(fail_fast=False)
        engine.setVerbosity(0).withoutPanel()
        results = await engine.run()
        counts = {
            status.value: sum(record.status == status for record in results)
            for status in TestStatus
        }
        self.writeLine(json.dumps({
            "results": len(results),
            "statuses": counts,
            "shared_engine": facade_engine is shared,
        }))
        return int(not results or any(
            record.status in {TestStatus.FAILED, TestStatus.ERRORED}
            for record in results
        ))
```

Guárdalo en el directorio de comandos ya descubierto por tu aplicación, normalmente `app/console/commands`, sin reemplazar un archivo existente. Tras añadir el servicio y los tres casos de [Escribir y ejecutar pruebas](/es/testing/writing-and-running-tests):

```shell
uv run orionis docs:test-report
```

Debe informar `results: 3`, `PASSED: 3`, los otros estados en `0` y `shared_engine: true`, con código de salida `0`. No ejecuta recursivamente la suite desde un caso incluido en ella. Usa el bootstrap y el cierre del CLI; no crea otra aplicación. Si personalizaste la ubicación o el registro de comandos, conserva la configuración existente y sigue [Comandos](/es/console/creating-commands).

`await Test.resolve()` devuelve el motor compartido. Resolverlo explícitamente permite llamar a sus setters síncronos sin depender del estado previo de la fachada. El ejemplo mantiene intactos sus filtros. Una ejecución todavía puede compartir singletons y recursos externos con la aplicación: una instancia independiente del motor no aísla esos servicios.

| Firma real | Operación |
| --- | --- |
| `setDiscoveryRoot(root: Path, *, exclude_dirs: tuple[Path, ...] = ()) -> Self` | Cambia la raíz de imports y selecciones sin cambiar las rutas de almacenamiento de la aplicación. |
| `setVerbosity(verbosity: int) -> Self` | Nivel de presentación. Usa `0`, `1` o `2`; el setter no valida el rango como el CLI. |
| `setFailFast(*, fail_fast: bool) -> Self` | Detención ante el primer fallo; argumento por nombre. |
| `setStartDir(start_dir: str) -> Self` | Directorio o archivo Python de descubrimiento. |
| `setFilePattern(file_pattern: str) -> Self` | Glob de archivos. |
| `setMethodPattern(method_pattern: str) -> Self` | Glob de nombres cortos; el matcher contextual se instala y restaura durante `discover()`. |
| `withoutPanel() -> Self` | Desactiva inicio y resumen. No existe setter inverso en este contrato. |
| `discover() -> unittest.TestSuite` | Suite nueva, sin ejecución ni JSON. |
| `async run() -> list[TestResult]` | Descubre, ejecuta, guarda JSON si corresponde y devuelve resultados. |

`TestingEngine(app: IApplication)` lee configuración y rutas al construirse. Los setters devuelven la misma instancia y conservan cambios: ejecuciones posteriores en el proceso heredan esos ajustes. `discover()` importa módulos síncronamente en el hilo llamador. `run()` vuelve a descubrir y mueve únicamente el runner a un hilo con copia del contexto del llamador; no ejecuta los casos en paralelo. Cada `TestCase` dispone de un loop aislado; la base de datos y los servicios requieren su propia estrategia de aislamiento.


`setDiscoveryRoot()` recibe un `Path` y admite exclusiones de directorios relativas a esa raíz o absolutas. Las exclusiones podan subárboles durante un recorrido más amplio; seleccionar directamente un directorio excluido permite ejecutarlo. No es un sandbox ni una nueva aplicación. Para el uso habitual conserva la raíz predeterminada. La caché de imports de Python es global al proceso: utiliza procesos separados para proyectos con nombres de módulo coincidentes. `TestCase.setMethodPattern()` cambia el matcher del contexto actual, no el filtro de archivos del motor; prefiere CLI o `engine.setMethodPattern()`.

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

## Runner y procesamiento de resultados

Normalmente utiliza el CLI o `ITestingEngine`. Para una integración con la aplicación ya inicializada, el runner expone:

```text
TestRunner(
    verbosity: int = 0,
    failfast: bool = False,
    buffer: bool = False,
    warnings: str | None = None,
    with_panel: bool = True,
    **kwargs: dict,
)
```

`run(test: unittest.suite.TestSuite) -> unittest.result.TestResult` ejecuta una suite preparada y devuelve por defecto `TestResultProcessor`. No descubre pruebas ni escribe JSON. `buffer` controla la captura estándar durante casos; `warnings`, el filtro de advertencias. Los argumentos adicionales pasan a `unittest.TextTestRunner`, incluidos `stream`, `descriptions`, `tb_locals` y `durations`. Rich usa su propia consola: `stream` no redirige por sí solo sus paneles. Los resúmenes de Orionis no añaden un ranking de duración.

`TestResultProcessor(stream=None, descriptions=None, verbosity=None, **kwargs)` conserva resultados y ofrece `getTestResults() -> list[TestResult]`. Se integra con los callbacks de `unittest`:

| Callback | Comportamiento de Orionis |
| --- | --- |
| `startTest(test)` | Inicia la medición del caso. |
| `stopTest(test)` | Finaliza la medición del caso activo. |
| `addSuccess(test)` | Registra e imprime `PASSED`. |
| `addFailure(test, err)` | Registra `FAILED` con diagnósticos. |
| `addError(test, err)` | Registra `ERRORED` con diagnósticos. |
| `addSkip(test, reason)` | Registra `SKIPPED`. |
| `addSubTest(test, subtest, err)` | Añade un resultado cuando falla; conserva la identidad parametrizada. |
| `addExpectedFailure(test, err)` | Exporta `SKIPPED` con la excepción esperada. |
| `addUnexpectedSuccess(test)` | Exporta `FAILED` con un `AssertionError` explicativo. |

El runner llama a `startTestRun()` y garantiza `stopTestRun()` mediante `finally` cuando ese protocolo está disponible. Las excepciones normales de casos se procesan como resultados; una excepción del propio objeto suite puede propagarse. El almacenamiento del procesador es por instancia y `getTestResults()` devuelve su lista, no una copia.

Los errores y omisiones de fixtures de clase se registran incluso antes de iniciar el primer caso. Un resultado fuera de una prueba activa tiene `execution_time=0` y conserva los diagnósticos disponibles. Las ubicaciones del código provienen del traceback recibido, incluso si se registra después de terminar el manejo de la excepción.

Continúa con [casos y decoradores](/es/testing/cases-and-decorators) o vuelve a [Pruebas](/es/testing).

En una integración síncrona, reenvía una vez cada evento original. La suite proporciona las pruebas, las subpruebas y las tuplas de excepción.

```python
from orionis.test.executors.results import TestResultProcessor


class CountingResults(TestResultProcessor):
    def startTest(self, test):
        super().startTest(test)
        print(test.id())

    def stopTest(self, test):
        super().stopTest(test)
        print(len(self.getTestResults()))

    def addSuccess(self, test):
        super().addSuccess(test)

    def addFailure(self, test, err):
        super().addFailure(test, err)

    def addError(self, test, err):
        super().addError(test, err)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)


def run_discovered_suite(suite):
    processor = CountingResults()
    processor.startTestRun()
    try:
        suite.run(processor)
    finally:
        processor.stopTestRun()
    return [record.toDict() for record in processor.getTestResults()]
```

Desde un proceso síncrono, pasa una suite previamente descubierta.

```python
from orionis.test.executors.runner import TestRunner


def run_selected(suite):
    runner = TestRunner(verbosity=1, with_panel=False)
    result = runner.run(suite)
    return result.wasSuccessful()
```
