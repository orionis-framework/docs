---
title: "Aplicación y contenedor"
description: "Comprende la relación entre el bootstrap, el contenedor, los proveedores y los runtimes HTTP y CLI."
editUrl: true
lastUpdated: false
---

`Application` coordina configuración, servicios y ejecución. Extiende `Container`: **la aplicación también es el contenedor** que construye e inyecta dependencias. `IApplication` incluye ese contrato; los controladores y comandos reciben la instancia que ya está atendiendo su trabajo.

Esta sección utiliza **tu aplicación existente y Python 3.14 o posterior**. Trabaja desde la raíz que contiene `pyproject.toml` y `bootstrap/app.py`. Conserva el bootstrap, `.env`, dependencias, rutas y providers del proyecto; los ejemplos añaden componentes sin construir otra aplicación ni otro contenedor.

## Cómo se conectan

```mermaid
flowchart TD
    accTitle: Aplicación y contenedor de Orionis
    A[bootstrap/app.py existente] --> B[Application: configuración y registros]
    B --> C[Proveedores de servicios]
    C --> D[Contenedor y ciclos de vida]
    B --> E[Servidor HTTP o uv run orionis]
    E --> F[Kernel y scope de ejecución]
    F --> D
    D --> G[Controlador, comando o servicio con dependencias]
```

El bootstrap prepara metadatos y registros. Una caché válida puede restaurar esos metadatos; los servicios, conexiones y tareas se construyen en cada proceso. Un singleton del contenedor no se comparte entre workers, y salir de un scope no cierra automáticamente todos sus recursos.

Un flujo habitual tiene cuatro etapas:

1. `bootstrap/app.py` configura la instancia y llama a `create()`: quedan disponibles la configuración y los registros eager.
2. El runtime HTTP o CLI espera los `boot()` asíncronos pendientes de proveedores eager. Los diferidos se activan al resolver sus servicios.
3. El kernel recibe una petición o comando y abre su contexto. El contenedor construye el handler e inyecta clases anotadas.
4. El runtime libera sus recursos y ejecuta los callbacks que le corresponden. Los recursos propios necesitan un propietario y cierre explícitos.

`isCreated`, `areProvidersBooted` e `isHttpReady` describen etapas distintas. No equivalen a comprobar un socket o una base de datos; consulta [ciclo de vida](/es/application/lifecycle#readiness).

Utiliza este flujo solo en un proceso aislado que controle el arranque y el cierre. Los entornos HTTP y de consola ya gestionan esos pasos.

```python
def finish_bootstrap(app):
    return app.create()


async def read_from_host(app):
    await app.boot()
    try:
        return app.config("app.name")
    finally:
        await app.aclose()
```

## Recorrido recomendado

| Necesidad | Guía |
|---|---|
| Creación, arranque y cierre | [Ciclo de vida](/es/application/lifecycle) |
| Integración del servidor y protocolos | [ASGI y RSGI](/es/application/server-entrypoints) |
| Inyectar la aplicación y consultar sus servicios | [IApplication y API](/es/application/api) |
| Configurar el archivo de arranque | [Opciones de bootstrap](/es/application/bootstrap) |
| Definir y consultar configuración | [Configuración de aplicación](/es/application/configuration) |
| Rutas físicas y caché por despliegue | [Directorios y caché](/es/application/paths-and-caching) |
| Registrar clases e invocar callables con DI | [Contenedor](/es/application/container) y [registro e invocación](/es/application/container/bindings-and-invocation) |
| Elegir transient, singleton o scoped | [Scopes y concurrencia](/es/application/container/scopes-and-concurrency) |
| Organizar registros e inicialización | [Proveedores](/es/application/container/providers) |
| Exponer un servicio mediante fachada | [Fachadas sync y async](/es/application/container/facades) |


Resuelve ajustes de servicios en los archivos de configuración y consúmelos mediante `app.config()` durante la ejecución. `Env` también admite operaciones explícitas sobre el entorno, que no reconfiguran por sí mismas la aplicación; [Entorno](/es/environment) explica esa diferencia. Aquí se documenta cómo se integran los componentes, no sus APIs de negocio.

<a id="application-example"></a>

## Un ejemplo de inyección

Guarda este módulo completo como `app/http/controllers/app_info_controller.py`, o bajo el directorio de controladores registrado por tu bootstrap. La clase recibe la aplicación por constructor:

```python
"""Inspect the existing application through an injected controller."""

from orionis.foundation.contracts.application import IApplication
from orionis.http import JSONResponse


class AppInfoController:
    """Read selected application state without creating another container."""

    def __init__(self, app: IApplication) -> None:
        """Retain the application supplied by the request container.

        Parameters
        ----------
        app : IApplication
            Existing application serving this request.

        Returns
        -------
        None
            Store the shared application reference.
        """
        self.app = app

    async def __call__(self) -> JSONResponse:
        """Return selected non-secret application state.

        Returns
        -------
        JSONResponse
            Application name and process-local readiness flags.
        """
        return JSONResponse({
            "name": self.app.config("app.name"),
            "created": self.app.isCreated,
            "http_ready": self.app.isHttpReady,
        })
```

Añade el import y la ruta al archivo API **ya registrado** por la aplicación, normalmente `routes/api.py`. Conserva sus otras rutas y middleware:

```python
"""Add the application inspection endpoint to the existing API route file."""

from app.http.controllers.app_info_controller import AppInfoController
from orionis.support.facades import Route

Route.get("/api/demo/application-info", AppInfoController)
```

El ejemplo declara la URI completa. Si tu grupo ya añade `/api`, evita duplicar ese prefijo y utiliza la URI final correspondiente. Si el contexto API no existe, consulta [bootstrap:api](/es/console/built-in-bootstrap#command-bootstrap-api). Mantén los controles de acceso habituales y añade tus cabeceras de autenticación al probar una aplicación protegida.

Usa el servidor de desarrollo que ya esté corriendo. Si aún no está iniciado, puedes usar el comando nativo desde otra terminal:

```shell
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8000
```

Consulta el endpoint usando la dirección real de tu servidor:

```shell
curl http://127.0.0.1:8000/api/demo/application-info
```

Recibes el nombre configurado, `created: true` y `http_ready: true` cuando el servidor completó su arranque normal. El contenedor construye `AppInfoController`; no tienes que crear la clase manualmente ni pasarle otra `Application`. La ruta es un ejemplo de diagnóstico, no una comprobación de dependencias externas.

## Inspeccionar la misma aplicación desde consola

Guarda `app/console/commands/application_info_command.py` bajo el directorio de comandos configurado. Esta vez `IApplication` se inyecta en el método `handle()`:

```python
"""Inspect selected application state from the native console."""

from json import dumps

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class ApplicationInfoCommand(BaseCommand):
    """Inspect the application already running this command."""

    signature: str = "docs:application-info"
    description: str = "Show selected application readiness and entry-point metadata."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Read state after the console has completed eager startup.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the command dispatcher.

        Returns
        -------
        int
            Zero after displaying selected non-secret fields.
        """
        self.writeLine(dumps({
            "name": app.config("app.name"),
            "created": app.isCreated,
            "providers_ready": app.areProvidersBooted,
            "http_ready": app.isHttpReady,
            "entry_point": app.entryPoint,
            "compiled_enabled": app.compiled,
        }, sort_keys=True))
        return 0
```

```shell
uv run orionis docs:application-info
```

En una ejecución CLI nueva, `created` y `providers_ready` son `true`, mientras `http_ready` normalmente es `false`: ejecutar un comando no inicia el kernel HTTP. Con el bootstrap estándar, `entry_point` es `bootstrap.app:app`. `compiled_enabled` indica que la caché está habilitada, no que haya habido un acierto. Este proceso es independiente del servidor aunque ambos carguen el mismo proyecto.

## Probar la inyección en el proyecto

Guarda este módulo como `tests/application_docs/test_application_intro.py`. El runner utiliza la aplicación y el registro de comandos reales:

```python
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify application injection through the current project's native runner."""

from contextlib import redirect_stdout
from io import StringIO
from json import loads

from app.http.controllers.app_info_controller import AppInfoController
from orionis import Application
from orionis.console.core.contracts.reactor import IReactor
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestApplicationIntroduction(TestCase):
    """Verify identity, constructor injection and native command dispatch."""

    async def testApplicationIdentity(self, app: IApplication) -> None:
        """Resolve the same application through its contract and alias.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native runner.

        Returns
        -------
        None
            Assert identity without constructing or booting another application.
        """
        self.assertIs(Application.current(), app)
        self.assertIs(await app.make(IApplication), app)
        self.assertIs(await app.make("x-orionis-IApplication"), app)

    async def testController(self, app: IApplication) -> None:
        """Build the controller and invoke its action through dependency injection.

        Parameters
        ----------
        app : IApplication
            Existing application used as the dependency container.

        Returns
        -------
        None
            Assert the JSON response against current application state.
        """
        controller = await app.build(AppInfoController)
        self.assertIs(controller.app, app)
        response = await app.call(controller, "__call__")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(loads(response.getBody()), {
            "name": app.config("app.name"),
            "created": app.isCreated,
            "http_ready": app.isHttpReady,
        })

    async def testCommand(self, app: IApplication, reactor: IReactor) -> None:
        """Dispatch the registered inspection command in the same application.

        Parameters
        ----------
        app : IApplication
            Existing application supplying expected metadata.
        reactor : IReactor
            Dispatcher supplied by the native runner.

        Returns
        -------
        None
            Assert the status and selected fields without exposing configuration.
        """
        output = StringIO()
        with redirect_stdout(output):
            status = await reactor.call("docs:application-info")
        self.assertEqual(status, 0)
        data = loads(output.getvalue())
        self.assertEqual(data["name"], app.config("app.name"))
        self.assertEqual(data["entry_point"], app.entryPoint)
        self.assertTrue(data["created"])
        self.assertTrue(data["providers_ready"])
```

```shell
uv run orionis tests --start-dir tests/application_docs/test_application_intro.py --no-panel
```

Los tres casos comprueban identidad, construcción/invocación del controlador y despacho del comando. La comprobación del controlador usa su respuesta en memoria; el `curl` anterior verifica además el transporte HTTP. Si tu aplicación define su propio comando `tests`, usa `uv run orionis test` con las mismas opciones.
