---
title: "Pruebas"
description: "Crea casos TestCase sync y async con dependencias, fixtures, decoradores y resultados configurables mediante Reactor."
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

Si un servicio llama a una API externa, [prueba las peticiones salientes con `Http.fake(fixtures)`](/es/http-client/testing). También puedes consultar las [pruebas de Database y ORM](/es/orm/testing) y las [pruebas MCP](/es/mcp/testing).

## Flujo de ejecución

```mermaid
flowchart TD
    C["orionis test / python -B reactor test"] --> A["Bootstrap de la aplicación y proveedores"]
    A --> O["Opciones CLI sobre config/testing.py"]
    O --> D["Descubrir archivos y filtrar métodos test"]
    D --> R["Runner en executor"]
    R --> T["TestCase: hooks y método mediante Application.invoke"]
    T --> X["Aserciones, cleanup y cierre del loop"]
    X --> E["TestResult y salida de consola"]
    E --> J["Archivo JSON si cache_results está activo"]
    E --> S["Código de salida del comando"]
```

El runner usa un loop por caso para ejecutar y limpiar operaciones asíncronas; no necesitas `asyncio.run()` dentro de los métodos. Los decoradores de omisión y fallos esperados proceden de `unittest`: Orionis no exporta decoradores propios de pruebas.

La ejecución normal se inicia desde la raíz del proyecto:

```shell
python -B reactor test
```

También puedes ejecutar `orionis test` o `uv run python -B reactor test`. No necesitas instalar otro runner para utilizar este componente. Ejecutar directamente los casos con `unittest.main()` no arranca la aplicación de Orionis para su inyección.

## Configurar el entorno de la suite

`config/testing.py` define seis opciones: verbosidad, fail-fast, directorio inicial, patrón de archivos, patrón de métodos y persistencia de resultados. El comando permite sustituir las opciones de ejecución correspondientes. El JSON se guarda en disco; no existe un flag `--json` para convertir stdout en un reporte JSON.

El comando no elige automáticamente otra base de datos ni cambia `APP_ENV` a `testing`. Prepara la configuración y los recursos de prueba antes del bootstrap. Heredar de `TestCase` tampoco activa rollback, limpieza de archivos o un scope independiente del contenedor por caso; organiza esa limpieza con los mecanismos documentados.

Empieza por [crear tu primera prueba](/es/testing/writing-and-running-tests).
