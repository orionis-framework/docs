---
title: "Pruebas"
description: "Crea casos TestCase sync y async con dependencias, fixtures, decoradores y resultados configurables mediante uv run orionis tests."
editUrl: true
lastUpdated: false
---

El componente de pruebas de Orionis integra el descubrimiento de casos, el contenedor de la aplicación y la ejecución asíncrona con las aserciones de `unittest`. Permite comprobar reglas, servicios e integraciones desde la misma aplicación que registra sus proveedores y configuración.

Hereda de `orionis.test.TestCase` cuando el método de prueba necesite un servicio del contenedor. Esta clase admite métodos síncronos y asíncronos y proporciona un bucle de eventos aislado por caso. El motor también descubre subclases de `unittest.TestCase`, que conservan su ciclo de vida y se ejecutan sin la inyección de métodos de Orionis.

## Recorrido recomendado

| Guía | Qué aprenderás |
| --- | --- |
| [Escribir y ejecutar pruebas](/es/testing/writing-and-running-tests) | Generar un caso con `make:test`, sustituir la omisión inicial por aserciones y ejecutar archivos o métodos. |
| [TestCase y decoradores](/es/testing/cases-and-decorators) | Usar hooks, cleanups, contextos, omisiones, fallos esperados, subpruebas y mocks. |
| [Dependencias y aislamiento](/es/testing/dependency-injection) | Inyectar servicios, resolverlos en fixtures y controlar scopes y recursos persistentes. |
| [Resultados y configuración](/es/testing/results-and-reference) | Configurar `config/testing.py`, elegir verbosidad, filtrar la suite y guardar resultados JSON. |

## Elegir una prueba de integración

| Qué quieres verificar | Guía |
| --- | --- |
| Consultas, persistencia y aislamiento de cambios en la base de datos | [Database y ORM](/es/orm/testing) |
| Entradas de herramientas, recursos, prompts y respuestas del protocolo | [MCP](/es/mcp/testing) |
| Una petición saliente, su respuesta o un fallo de transporte sin tráfico de red | [Cliente HTTP y simulación](/es/http-client/testing) |
| Operaciones y esquemas del contrato generado de la API | [OpenAPI](/es/openapi/testing) |
| Representaciones HTML y JSON de una página, su componente y sus propiedades | [Pruebas de servidor de Inertia](/es/inertia/testing) |
| Navegación, formularios y estado tras iniciar el frontend | [Comprobaciones de Inertia en el navegador](/es/inertia/testing) |

## Flujo de ejecución

```mermaid
flowchart TD
    C["uv run orionis tests"] --> A["Bootstrap de la aplicación y proveedores"]
    A --> O["Opciones CLI sobre config/testing.py"]
    O --> D["Descubrir archivos y filtrar métodos test"]
    D --> R["Runner en executor"]
    R --> T["Hooks unittest; método mediante Application.invoke"]
    T --> X["Aserciones, cleanup y cierre del loop"]
    X --> E["TestResult y salida de consola"]
    E --> J["Archivo JSON si cache_results está activo"]
    E --> S["Código de salida del comando"]
```

El runner usa un loop por caso para ejecutar y limpiar operaciones asíncronas; no necesitas `asyncio.run()` dentro de los métodos. Los decoradores de omisión y fallos esperados proceden de `unittest`: Orionis no exporta decoradores propios de pruebas.

La ejecución normal se inicia desde la raíz del proyecto:

```shell
uv run orionis tests
```

`tests` es el alias del comando nativo `test`, siempre que la aplicación no haya registrado su propio comando `tests`. En ese caso utiliza `uv run orionis test` para seleccionar el runner del framework. No necesitas instalar otro runner. `unittest.main()` no arranca la aplicación de Orionis para su inyección.

Usa este código desde otro comando en la aplicación existente. Si lo llamas desde una prueba incluida en la selección, iniciarías la suite de forma recursiva.

```python
from orionis.test.core.engine import TestingEngine


async def run_unit_suite(app):
    engine = TestingEngine(app)
    engine.setStartDir("tests/unit")
    return await engine.run()
```

## Trabajar dentro de tu aplicación

Estas guías parten de una aplicación Orionis existente, con su entorno y bootstrap configurados. Ejecuta los comandos desde su raíz. Conserva sus proveedores, variables y dependencias; añade únicamente los servicios y casos que necesites. El CLI arranca y cierra la aplicación por ti.

Para comprobar la integración, guarda este módulo sin reemplazar pruebas existentes:

```python title="tests/testing_docs/test_application_ready.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Check the application supplied by the native test runner."""

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestApplicationReady(TestCase):
    """Check the existing application root and creation state."""

    def testApplicationRoot(self, app: IApplication) -> None:
        """
        Check the root resolved by the running application.

        Parameters
        ----------
        app : IApplication
            Application supplied by the native runner.

        Returns
        -------
        None
            Complete the application assertions.
        """
        self.assertEqual(app.path("root"), app.basePath)
        self.assertTrue(app.isBooted)
```

```shell
uv run orionis tests --start-dir tests/testing_docs/test_application_ready.py --verbosity 1 --no-panel
```

Debe registrar un resultado `PASSED`. El método recibe la aplicación que arrancó el CLI. La propiedad `app.isBooted` confirma su creación; no comprueba un servidor HTTP ni sus dependencias externas. No añadas parámetros inyectables a `setUp`, `asyncSetUp`, `tearDown` ni sus variantes de clase: esos hooks conservan las firmas de `unittest`.

## Configurar el entorno de la suite

`config/testing.py` define seis opciones: verbosidad, fail-fast, directorio inicial, patrón de archivos, patrón de métodos y persistencia de resultados. El comando permite sustituir las opciones de ejecución correspondientes. El JSON se guarda en disco; no existe un flag `--json` para convertir stdout en un reporte JSON.

El comando no elige automáticamente otra base de datos ni cambia `APP_ENV` a `testing`. Prepara la configuración y los recursos de prueba antes del bootstrap. Heredar de `TestCase` tampoco activa rollback, limpieza de archivos o un scope independiente del contenedor por caso; organiza esa limpieza con los mecanismos documentados.

Empieza por [crear tu primera prueba](/es/testing/writing-and-running-tests).
