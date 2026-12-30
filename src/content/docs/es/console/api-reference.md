---
title: "Referencia técnica de consola"
description: "Mapa de APIs y contratos, kernel CLI, metadatos, plantillas y utilidades de integración."
editUrl: true
lastUpdated: false
---

Esta página conecta las referencias completas y describe las herramientas de integración que no necesitas construir al escribir un comando normal.

## Mapa de la API pública

| Componente | Referencia |
| --- | --- |
| `BaseCommand` / `IBaseCommand` | [Estructura, constructor y handle](/es/console/creating-commands#base-command); [getArgument, getArguments y setArguments](/es/console/commands-and-arguments#base-getargument). |
| `Argument` / `ArgumentAction` | [Declaración, acciones y lectura de argumentos](/es/console/commands-and-arguments). |
| Reactor / `IReactor` | [command, hasCommand, info y call](/es/console/reactor-and-injection). |
| Loader / `ILoader` | [Descubrimiento, persistencia y cuatro métodos](/es/console/command-cache#loader-api). |
| Builder de comando / `ICommand` | [timestamp, description, arguments y get](/es/console/command-routing#fluent-api). |
| `Console` / `IConsole` | [Salida](/es/console/console-output), [preguntas](/es/console/interactive-input) y [progreso](/es/console/progress). |
| Auxiliares de salida y contratos | [Executor y HelpCommand](/es/console/console-output); [ProgressBar](/es/console/progress). |
| `BaseScheduler`, Schedule / `ISchedule` | [Registro](/es/console/task-scheduling), [Schedule.command()](/es/console/scheduler-execution#schedule-command) y [API completa](/es/console/scheduler-execution). |
| Builder de tarea / `ITask` | [Configuradores y todas las frecuencias](/es/console/scheduler-frequencies). |
| `ScheduleStore` / `IScheduleStore` | [Stores, drivers y configuración](/es/console/scheduler-configuration). |
| Listener, eventos y estados | [Hooks, entidades y enums](/es/console/scheduler-listeners). |

Los contratos describen la intención de la API; los ejemplos de la guía siguen la implementación. Por ejemplo, `IReactor.call()` menciona excepciones en su docstring, pero Reactor captura las `Exception` dentro de su flujo y normalmente devuelve `1`. Sus anotaciones amplias de handler tampoco habilitan cadenas de importación. Consulta cada guía para los límites verificados.

<a id="command-entity"></a>

## Entidad de metadatos Command

Se importa desde `orionis.console.entities.command`; no es el builder de `orionis.console.fluent.command`.

```text
Command(
    *,
    obj: type,
    method: str = "handle",
    timestamps: bool = True,
    signature: str,
    description: str,
    args: list[Argument] | argparse.ArgumentParser | None = None,
)
```

Es una dataclass mutable. `obj` referencia la clase que construirá el contenedor, `method` la acción, `signature` la identidad y `description` la ayuda. `timestamps` configura los mensajes del ejecutor. `args` es una lista declarativa mientras el builder prepara el comando, y un parser construido cuando el loader lo materializa.

El builder devuelve esta entidad mediante `get()`; `Loader.get()` y `Loader.all()` exponen las entidades materializadas. No modifiques sus campos para intentar actualizar un registro persistente: la caché conserva otra representación de metadatos.

```python
from orionis.console.core.loader import Loader


async def lookup(loader: Loader):
    commands = await loader.all()
    return "list" in commands, await loader.get("list")
```

```python
from orionis.console.entities.command import Command


class HealthCheck:
    async def handle(self):
        return 0


entry = Command(obj=HealthCheck, signature="demo:health", description="Check readiness")
print(entry.signature, entry.method)
```

<a id="kernel-cli"></a>

## KernelCLI e IKernelCLI

La implementación está en `orionis.console.kernel`; el contrato, en `orionis.console.contracts.kernel`. La aplicación los utiliza para conectar la entrada CLI con Reactor.

```text
async boot(application: IApplication) -> None
async handle(args: list[str] | None = None) -> int
```

`boot()` resuelve `IReactor`. `handle()` necesita ese arranque previo, comprueba que los argumentos explícitos sean una lista y normaliza el prefijo del ejecutable. Si no queda una firma o se solicita ayuda global, llama a `list`. En otro caso entrega el primer token como firma y el resto a `Reactor.call()`.

El método puede modificar la lista recibida al retirar prefijos; pasa una lista nueva si necesitas conservar la original. `None` no lee automáticamente `sys.argv`: representa una invocación sin argumentos para este kernel. La aplicación y los entrypoints se encargan de suministrarlos.

La constante pública `IGNORE_FLAGS` contiene `reactor`, `-c`, `-m`, `-`, `-i`, `-q`, `-B`, `-O`, `-OO`, `-v`, `-vv`, `-d`, `-x`, `-E`, `-s`, `-S`, `-u`, `-I` y `-W`. Se utiliza para retirar tokens iniciales; no convierte esos flags en opciones globales de todos los comandos ni es un parser completo de invocaciones Python.

Si un host ya integra el ciclo de vida de aplicación, su entrada es:

```text
await app.handleCommand(["list"])
```

`Application.handleCommand()` coordina el arranque y cierre CLI. En una terminal utiliza `uv run orionis list` desde la raíz de la aplicación existente; no construyas otra Application ni arranques un segundo kernel manualmente. Para llamar a un comando desde un componente ya arrancado suele ser suficiente `IReactor.call()`; no necesitas construir un segundo kernel.

Prueba cada punto de entrada por separado en un proceso aislado.

```python
from orionis.console.kernel import KernelCLI


async def test_kernel(app):
    kernel = KernelCLI()
    await kernel.boot(app)
    return await kernel.handle(["list"])


async def run_from_host(app):
    return await app.handleCommand(["list"])
```

<a id="reactor-provider"></a>

## Proveedor y accesor de Reactor

```text
ReactorProvider.register() -> None
async ReactorProvider.boot() -> None
Reactor.getFacadeAccessor() -> str
```

`orionis.console.reactor_provider.ReactorProvider` registra `IReactor -> Reactor` como singleton con alias `x-orionis-IReactor`. En `boot()` fija la fachada; `getFacadeAccessor()` devuelve ese alias. No registra automáticamente todos los contratos de los auxiliares como bindings intercambiables: por ejemplo, Reactor recibe la clase concreta Loader, no `ILoader`.

El [proveedor de Schedule](/es/console/scheduler-execution#scheduler-provider) registra el servicio del scheduler. Las fachadas se importan desde `orionis.support.facades`, con nombres `Reactor` y `Schedule`.

Usa una prueba aislada del proveedor antes del registro nativo. El código de la aplicación ya recibe el servicio registrado.

```python
from orionis.console.reactor_provider import ReactorProvider
from orionis.support.facades import Reactor


async def test_provider(app):
    provider = ReactorProvider(app)
    provider.register()
    await provider.boot()
    return Reactor.getFacadeAccessor()
```

<a id="core-commands"></a>

## Catálogo de comandos nativos

```text
get_core_commands_mapping() -> tuple[type, ...]
CORE_COMMANDS: tuple
```

En `orionis.console.core.commands`, la función devuelve las clases registradas por el framework y `CORE_COMMANDS` conserva ese resultado para el loader. No son instancias ejecutadas al importar el catálogo. El [catálogo completo](/es/console/built-in-commands) documenta todas las firmas, argumentos y opciones; no basta con encontrar otra clase en un archivo para considerarla un comando CLI registrado.

```python
from orionis.console.core.commands import get_core_commands_mapping

commands = get_core_commands_mapping()
print([command.__name__ for command in commands[:3]])
```

<a id="stub-construction"></a>

## Renderizar y crear código con Stub

La herramienta `orionis.console.templates.stub.Stub` utiliza las plantillas distribuidas con el framework. Los [generadores CLI](/es/console/built-in-generators) proporcionan la interfaz habitual; esta API permite inspeccionar o reutilizar su renderizado.

```text
Stub(
    template_name: str,
    class_name: str,
    prefix: str | None = None,
    postfix: str | None = None,
    replacements: dict[str, str] | None = None,
    *,
    filename_prefix: str = "",
) -> None
render() -> str
create(
    directory: Path,
    relative_to: Path | None = None,
    extension: str = "py",
) -> str
```

El constructor conserva el nombre de plantilla sin `.stub`, el nombre base y las sustituciones. El argumento exclusivamente nombrado `filename_prefix` agrega un prefijo al archivo del módulo, por ejemplo un timestamp de migración, sin cambiar el nombre de la clase generada. `render()` calcula el nombre de archivo/clase, carga la plantilla y devuelve el código como string, sin escribirlo. Rechaza nombres inválidos y sustituciones cuyo nombre o valor no sean strings; una plantilla inexistente produce `FileNotFoundError`.

`create()` renderiza, crea subdirectorios y abre el destino de forma exclusiva. Un archivo existente produce `FileExistsError`. La extensión admite un punto inicial que se elimina y se convierte a minúsculas, pero debe ser un identificador de extensión válido. Devuelve el path absoluto como texto, o relativo a `relative_to` cuando se proporciona. Esa relación se calcula después de crear el archivo; utiliza un destino que pertenezca a la raíz esperada.

Este ejemplo permite obtener una vista previa del comando sin escribirlo:

```python
"""Preview the framework console command template."""

from orionis.console.templates.stub import Stub


class CommandTemplatePreview:
    """Render a command template without creating a file."""

    def render(self) -> str:
        """Render the sample command module.

        Returns
        -------
        str
            Source text for the sample command.
        """
        return Stub(
            template_name="console_command",
            class_name="sample",
            postfix="Command",
            replacements={
                "signature_literal": repr("app:sample"),
                "description_literal": repr("Example command."),
            },
        ).render()
```

Para crearlo desde un componente que controla explícitamente ese archivo:

```python
"""Create one command file with a distributed template."""

from orionis.console.templates.stub import Stub
from orionis.foundation.contracts.application import IApplication


class CommandFileGenerator:
    """Generate the sample command in the application's command directory."""

    async def create(self, app: IApplication) -> str:
        """Create the sample command file.

        Parameters
        ----------
        app : IApplication
            Booted application providing the configured command path.

        Returns
        -------
        str
            Generated file path relative to the application root.

        Raises
        ------
        FileExistsError
            If the sample command file already exists.
        """
        template = Stub(
            "console_command", "sample", postfix="Command",
            replacements={
                "signature_literal": repr("app:sample"),
                "description_literal": repr("Example command."),
            },
        )
        return template.create(
            app.path("app_console_commands"), relative_to=app.basePath,
        )
```

La creación es síncrona aunque la llames desde ese método async; para archivos numerosos utiliza una estrategia de ejecución adecuada. El generador CLI incluido delega su escritura a un thread. Esta API de plantillas no sustituye a Storage para los archivos de negocio.

<a id="startup-contexts"></a>

## Contextos de entrada CLI

Estas funciones de infraestructura coordinan el arranque y restauran su contexto al salir. En un proyecto normal las llama el entrypoint; no deben envolver cada comando de aplicación.

| Módulo y función | Resultado y efecto |
| --- | --- |
| `orionis.console.cli.main() -> int` | Entry point síncrono de `orionis`: selecciona la raíz actual, importa `bootstrap.app` y ejecuta `app.handleCommand()` mediante Loop. No inicia un proceso separado. |
| `startup.startup_feedback(arguments: Sequence[str] \| None) -> Generator[None]` | Context manager síncrono de feedback transitorio. Solo muestra el mensaje en terminales interactivos aptos; lo retira al primer contenido de salida o antes del handler. Incluye el contexto de recuperación. |
| `startup.stop_startup_feedback() -> None` | Retira el feedback activo y restaura streams; no hace nada si no está activo. |
| `bootstrap.bootstrap_recovery(arguments: Sequence[str] \| None) -> Generator[None]` | Habilita reparación solo para una invocación exacta soportada de `bootstrap:*`, fuera de ayuda, y restaura el contexto anterior al salir. |
| `bootstrap.recovering_route(context: str) -> bool` | Devuelve si se está reparando ese contexto de rutas (`api`, `ai`, `console`, `web` o `websocket`). |
| `bootstrap.bootstrap_recovery_active() -> bool` | Indica si está activo uno de los contextos de recuperación soportados, incluidos configuración y lifespan. |
| `stdio.protocol_stdio(arguments: Sequence[str] \| None) -> Generator[None]` | Para `mcp:start`, redirige diagnóstico stdout a stderr conservando el primer writer binario del protocolo; para otros comandos deja la salida normal. |
| `stdio.protocol_stdout() -> BinaryIO \| None` | Devuelve el writer binario original dentro de ese contexto, o `None`. |

El feedback se omite con redirección/pipes, CI, terminales no aptos y MCP. Los contextos de protocolo no convierten otros comandos en servidores MCP. Consulta [los comandos de transporte](/es/console/built-in-workers) y [Servidores MCP](/es/mcp) para esa integración.

Inspecciona los contextos de consola en una prueba de integración independiente. Este código no ejecuta comandos ni realiza la reparación.

```python
from orionis.console.bootstrap import (
    bootstrap_recovery,
    bootstrap_recovery_active,
    recovering_route,
)
from orionis.console.startup import startup_feedback, stop_startup_feedback
from orionis.console.stdio import protocol_stdio, protocol_stdout

with bootstrap_recovery(["reactor", "bootstrap:api"]):
    print(bootstrap_recovery_active(), recovering_route("api"))

with startup_feedback(["reactor", "list"]):
    stop_startup_feedback()

with protocol_stdio(["reactor", "mcp:start", "example"]):
    has_protocol_writer = protocol_stdout() is not None
print(has_protocol_writer)
```

Usa este lanzador independiente desde la raíz del proyecto solo si escribes tu propio punto de entrada. El ejecutable de Orionis ya llama a esta función.

```python
from orionis.console.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
```

## Elegir una integración de aplicación

| Necesidad | Entrada admitida |
| --- | --- |
| Agregar un comando | Sigue el [tutorial completo](/es/console/creating-commands#complete-command); el descubrimiento lee el directorio configurado de comandos. |
| Exponer un método de clase normal | Agrega su registro a las [rutas de consola existentes](/es/console/command-routing). |
| Invocar desde un componente arrancado | `await Reactor.call(signature, tokens)` o inyecta `IReactor`; recibe un entero y maneja `SystemExit` cuando corresponda. |
| Obtener datos de inventario estructurados | Inyecta `InventoryCatalog` y llama directamente a su método de servicio. |
| Inspeccionar metadatos disponibles | `await Reactor.hasCommand(signature)` y `await Reactor.info()`; conserva intactos los objetos cacheados devueltos. |

Durante el dispatch, `tests` recurre al comando nativo `test` solo si no existe un registro exacto `tests`. `hasCommand("tests")` consulta esa clave exacta; el fallback no es una segunda entrada del catálogo. Consulta [comandos incluidos](/es/console/built-in-commands) y [testing](/es/testing) para ejecutar pruebas.

```python
async def inspect_commands(reactor):
    if await reactor.hasCommand("list"):
        catalog = await reactor.info()
        print(len(catalog))
        return await reactor.call("list")
    return 1
```
