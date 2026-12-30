---
title: "Fachada Reactor y ejecución programática"
description: "Todos los métodos de Reactor, inyección de IReactor, códigos de salida y tratamiento de excepciones."
editUrl: true
lastUpdated: false
---

Ejecuta `uv run orionis reactor` para [explorar y revisar comandos](/es/console/reactor) de forma interactiva. La CLI abre el explorador por separado de las 76 firmas registradas.

Reactor es el servicio que localiza, analiza y ejecuta comandos. El CLI, los comandos programados y las llamadas desde otros componentes pasan por este mismo servicio. La fachada pública se importa así:

`from orionis.support.facades import Reactor`

La escritura, las preguntas y las barras de progreso pertenecen a [Console y sus auxiliares](/es/console/console-output). Reactor no devuelve una captura de stdout ni un resultado estructurado del handler: devuelve un código de salida.

<a id="reactor-construction"></a>

## Servicio, proveedor y dependencias

La implementación es `orionis.console.core.reactor.Reactor`, con este constructor técnico:

```text
Reactor(
    app: IApplication,
    loader: Loader,
    executer: Executor,
    logger: ILogger,
    catch: ICatch,
    performance_counter: PerformanceCounter,
) -> None
```

El proveedor nativo registra `IReactor` como singleton con el alias `x-orionis-IReactor` y fija la fachada en el arranque. El contenedor construye el loader, el ejecutor y los demás servicios. No necesitas crear un proveedor adicional ni construir Reactor manualmente para el uso habitual.

La fachada y `IReactor` acceden al mismo administrador; importa el contrato desde `orionis.console.core.contracts.reactor`. Todas las operaciones siguientes presuponen una aplicación arrancada.

```python
from orionis.console.core.loader import Loader


async def lookup(loader: Loader):
    commands = await loader.all()
    return "list" in commands, await loader.get("list")
```

Utiliza este constructor solo en una prueba de integración aislada. En la aplicación, solicita el servicio existente mediante inyección de dependencias.

```python
from orionis.console.core.reactor import Reactor
from orionis.console.core.loader import Loader
from orionis.support.performance import PerformanceCounter


def build_reactor(app, executor, logger, catch):
    return Reactor(app, Loader(app), executor, logger, catch, PerformanceCounter())
```

<a id="reactor-call"></a>

## call: ejecutar un comando

```text
async call(signature: str, args: list[str] | None = None) -> int
```

`signature` es el nombre registrado, sin incluir el ejecutable. `args` es la lista de tokens después de la firma; `None` equivale a no proporcionar argumentos.

Guarda en `app/console/commands/dispatch_greeting_command.py` dentro de la aplicación existente:

```python
"""Invoke the registered greeting command."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Reactor


class DispatchGreetingCommand(BaseCommand):
    """Invoke the registered greeting command."""

    timestamps: bool = False
    signature: str = "docs:dispatch-greeting"
    description: str = "Invoke the registered greeting command."

    async def handle(self) -> int:
        """
        Invoke the registered greeting command.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return await Reactor.call("docs:greet", ["Ada", "--times", "2"])
```

```shell
uv run orionis docs:dispatch-greeting
```

Primero añade `docs:greet` de [la introducción de consola](/es/console#create-first-command); acepta un nombre y `--times`. Cada valor es un elemento de la lista: no pases una cadena de shell como `"Ada --times 2"` ni incluyas `python`, `reactor` u `orionis`. Para un valor con espacios utiliza un único elemento, por ejemplo `"Ada Lovelace"`; las comillas del shell no forman parte de él.

La llamada ocurre en el mismo proceso y espera el handler. No crea un proceso independiente, no pone un job en cola y no dispone de un timeout general de ejecución. El método realiza este flujo:

```mermaid
sequenceDiagram
    accTitle: Ejecución de un comando mediante Reactor
    participant C as CLI o componente
    participant R as Reactor
    participant L as Loader y parser
    participant A as Contenedor
    participant H as Handler
    C->>R: await call(firma, tokens)
    R->>A: Abrir scope CONSOLE
    R->>L: Resolver comando y analizar tokens
    L-->>R: Clase, método y argumentos
    R->>A: build(clase)
    alt Implementa IBaseCommand
        R->>H: setArguments(valores)
        R->>A: call(instancia, método) con DI
    else Handler de ruta sin IBaseCommand
        R->>A: call(instancia, método, **valores) con DI
    end
    A->>H: Ejecutar y esperar resultado
    H-->>R: Retorno o excepción
    R-->>C: Código entero o tratamiento de salida
```

Un entero devuelto por el handler se conserva, incluso si es distinto de cero. Otros retornos correctos se normalizan a `0`. Un código distinto de cero selecciona feedback `FAIL` si los timestamps están activos y se entrega a `handleResult` como resultado fallido. Conserva el entero original sin fabricar una excepción. Un resultado cero selecciona `DONE`. Comprueba el valor retornado: el hook base de resultados fallidos no añade un log ERROR.

Cada llamada Reactor abre su propio scope de consola y operación aislada de fallos, sin repetir el arranque ni cierre CLI. Las dependencias scoped pertenecen a esa llamada; no las retengas en un singleton del proceso. Usa `await app.invoke(...)` o `await app.call(...)` para resultados estructurados sin parsing CLI, o `await app.handleCommand([...])` cuando la aplicación existente deba ejecutar su ciclo de vida CLI.

```python
async def host_main(app):
    return await app.handleCommand(["list"])
```

<a id="reactor-hascommand"></a>

## hasCommand: comprobar una firma

```text
async hasCommand(signature: str) -> bool
```

Devuelve si el loader encuentra la firma. Puede cargar metadatos y construir su parser; no ejecuta el handler ni verifica que su operación de negocio termine correctamente.

Guarda en `app/console/commands/conditional_greeting_command.py` dentro de la aplicación existente:

```python
"""Check registration before dispatch."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Reactor


class ConditionalGreetingCommand(BaseCommand):
    """Check registration before dispatch."""

    timestamps: bool = False
    signature: str = "docs:conditional-greeting"
    description: str = "Check registration before dispatch."

    async def handle(self) -> int:
        """
        Check registration before dispatch.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        if not await Reactor.hasCommand("docs:greet"):
            return 1
        return await Reactor.call("docs:greet", ["Ada"])
```

```shell
uv run orionis docs:conditional-greeting
```

Los errores de importación o configuración durante esta consulta pueden propagarse. A diferencia de `call()`, `hasCommand()` no envuelve su operación en el mismo bloque de captura de excepciones.

<a id="reactor-info"></a>

## info: inspeccionar metadatos

```text
async info() -> list[CommandInfo]
```

`CommandInfo` es un `TypedDict` de `orionis.console.entities.command`.

Materializa el registro completo, omite firmas que comiencen **y** terminen con `__`, y ordena por firma. Cada diccionario contiene:

| Clave | Contenido |
| --- | --- |
| `timestamps` | Flag del ejecutor. |
| `signature` | Nombre CLI. |
| `description` | Descripción de ayuda. |
| `arguments` | Parser `argparse.ArgumentParser` construido por el loader. |
| `object` | Referencia a la clase del handler. |
| `method` | Nombre del método que se invocará. |

Guarda en `app/console/commands/command_catalog_command.py` dentro de la aplicación existente:

```python
"""List registered command signatures."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Reactor


class CommandCatalogCommand(BaseCommand):
    """List registered command signatures."""

    timestamps: bool = False
    signature: str = "docs:command-catalog"
    description: str = "List registered command signatures."

    async def handle(self) -> int:
        """
        List registered command signatures.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        metadata = await Reactor.info()
        for item in metadata:
            self.writeLine(item["signature"])
        return 0
```

```shell
uv run orionis docs:command-catalog
```

No serialices directamente toda la lista como JSON: contiene clases y parsers. El servicio conserva esa lista en memoria y la devuelve sin copiarla; úsala para lectura. No es un mecanismo para añadir o modificar comandos. Los errores de carga pueden propagarse.

<a id="reactor-command"></a>

## command: registrar una ruta CLI

```text
command(
    signature: str,
    handler: list[type[Any] | str | None] | str,
) -> ICommand
```

Es un método **síncrono** que devuelve un builder. En el uso real pasa una clase importable, una lista `[Clase, "metodo"]` o `[Clase]` para utilizar `__call__`. Las anotaciones amplias del contrato no significan que se acepten cadenas de importación ni un `None` como método: la validación del loader exige una referencia callable y un nombre de método válido.

```python
"""Demonstrate the console API."""

from orionis.support.facades import Reactor


class StatusHandler:
    """Demonstrate the console API."""

    async def __call__(self) -> int:
        """
        Verify the documented console behavior.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return 0


Reactor.command("docs:status", StatusHandler).description(
    "Check command wiring."
).timestamp(enabled=False)
```

Guarda esta definición completa en `routes/console.py` (o su equivalente configurado), antes de cargar el registro. Ejecuta `uv run orionis docs:status`; termina con `0`. El builder admite `.description()`, `.arguments()`, `.timestamp()` y `.get()`; consulta [su referencia y ejemplos con DI](/es/console/command-routing).

```python
from orionis.console import Argument


def declare_limit(builder):
    return builder.arguments([Argument(name_or_flags="--limit", type_=int, default=10)])
```

<a id="reactor-injection"></a>

## Inyectar IReactor por constructor o por método

Cuando un componente realiza varias operaciones CLI, puede conservar el contrato inyectado:

Guarda en `app/console/commands/greeting_workflow_command.py` dentro de la aplicación existente:

```python
"""Resolve a workflow with constructor injection."""

from orionis.console.base import BaseCommand
from orionis.console.core.contracts.reactor import IReactor


class ReportWorkflow:
    """Resolve a workflow with constructor injection."""

    def __init__(self, reactor: IReactor) -> None:
        """
        Verify the documented console behavior.

        Parameters
        ----------
        reactor : IReactor
            Value supplied for reactor.

        Returns
        -------
        None
            Complete the operation.
        """
        self.reactor = reactor

    async def build(self) -> int:
        """
        Verify the documented console behavior.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return await self.reactor.call("docs:greet", ["Ada"])


class GreetingWorkflowCommand(BaseCommand):
    """Resolve a workflow with constructor injection."""

    timestamps: bool = False
    signature: str = "docs:greeting-workflow"
    description: str = "Resolve a workflow with constructor injection."

    async def handle(self, workflow: ReportWorkflow) -> int:
        """
        Resolve a workflow with constructor injection.

        Parameters
        ----------
        workflow : ReportWorkflow
            Value supplied for workflow.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return await workflow.build()
```

```shell
uv run orionis docs:greeting-workflow
```

Para una sola acción puedes recibirlo en el método que invoca el contenedor:

Guarda en `app/console/commands/injected_greeting_command.py` dentro de la aplicación existente:

```python
"""Inject the command dispatcher into the handler."""

from orionis.console.base import BaseCommand
from orionis.console.core.contracts.reactor import IReactor


class InjectedGreetingCommand(BaseCommand):
    """Inject the command dispatcher into the handler."""

    timestamps: bool = False
    signature: str = "docs:injected-greeting"
    description: str = "Inject the command dispatcher into the handler."

    async def handle(self, reactor: IReactor) -> int:
        """
        Inject the command dispatcher into the handler.

        Parameters
        ----------
        reactor : IReactor
            Value supplied for reactor.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        return await reactor.call("docs:greet", ["Ada"])
```

```shell
uv run orionis docs:injected-greeting
```

Estos ejemplos llaman a `docs:greet` del [primer comando](/es/console#create-first-command). La llamada interna abre otro scope y devuelve su código al comando exterior. No crees ciclos entre comandos que se llamen mutuamente. Recibir servicios anotados en una llamada Python directa no activa DI: debe invocar el método el contenedor o Reactor.

```python
async def inspect_signature(app, handler):
    return await app.invoke(handler)
```

<a id="reactor-exceptions"></a>

## Excepciones, ayuda y cancelación

Dentro del flujo normal de `call()`, una `Exception` se observa con el comando o `[Class.method]` en los metadatos de operación. Conserva su identidad, argumentos y traceback originales. `ICatch.exception()` solicita presentación CLI al mismo plan de manejo; logging y presentación usan la política común de fallos. Si el manejo termina correctamente, Reactor devuelve `1`. Usa el [handler global](/es/exceptions) para personalizarlo.

Un comando también puede capturar un error y devolver su propio código. Reactor no puede reconocer un fallo que el handler silenció terminando con `None`; consulta las particularidades de los [comandos incluidos](/es/console/built-in-commands).

El parser utiliza `SystemExit`: la ayuda devuelve normalmente `0` y una invocación inválida, `2`. `SystemExit` no es una `Exception` y no se convierte en el retorno `1`. Si llamas a ayuda programáticamente, debes manejar esa salida explícitamente:

Guarda en `app/console/commands/greeting_help_command.py` dentro de la aplicación existente:

```python
"""Display nested help and keep control of the caller."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Reactor


class GreetingHelpCommand(BaseCommand):
    """Display nested help and keep control of the caller."""

    timestamps: bool = False
    signature: str = "docs:greeting-help"
    description: str = "Display nested help and keep control of the caller."

    async def handle(self) -> int:
        """
        Display nested help and keep control of the caller.

        Returns
        -------
        int
            Zero on success; nonzero on failure.
        """
        try:
            return await Reactor.call("docs:greet", ["--help"])
        except SystemExit as result:
            return result.code if isinstance(result.code, int) else 1
```

```shell
uv run orionis docs:greeting-help
```

La cancelación async, `KeyboardInterrupt` y otras salidas que no derivan de `Exception` tampoco pasan por ese bloque. Los errores al abrir/cerrar el scope, al inicializar la medición antes del bloque de captura, o dentro del propio logger/capturador pueden propagarse. El contrato de retorno `int` describe una ejecución que consigue completar ese flujo; no garantiza convertir todo error del proceso en un código.

Solo el responsable de la consola debe solicitar la presentación en el ámbito de un comando activo. Evita volver a informar de errores que Reactor ya gestionó.

```python
async def present_cli_error(catch, error):
    await catch.exception(error)
```

<a id="command-events"></a>

## Comandos manuales frente a eventos de tareas

Una llamada manual a `Reactor.call()` no emite por sí misma eventos del scheduler. Los eventos `EXECUTED`, `ERROR`, `MISSED` y los hooks de listeners pertenecen a comandos ejecutados como tareas del scheduler. Si Reactor devuelve `1` y no lanza una excepción al scheduler, este puede emitir `EXECUTED` con `retval=1`; no necesariamente `ERROR`. Consulta [listeners y eventos](/es/console/scheduler-listeners).

Ejecuta `uv run orionis docs:greet Ada --times 4` para observar el estado `2` de su comprobación de rango. Una llamada anidada `await Reactor.call("docs:greet", ["Ada", "--times", "4"])` devuelve el mismo `2`; no lanza una excepción de negocio.
