---
title: "Consola y programación de tareas"
description: "Aprende a ejecutar y crear comandos, utilizar Reactor y programar tareas con Schedule."
editUrl: true
lastUpdated: false
---

Ejecuta `uv run orionis reactor` para [explorar y revisar comandos](/es/console/reactor) de forma interactiva. La CLI abre el explorador por separado de las 76 firmas registradas.

La consola convierte operaciones de tu aplicación en **comandos**: cada firma selecciona un handler, sus argumentos se validan y el contenedor inyecta sus servicios. **Reactor** descubre y ejecuta esos comandos. El **scheduler** programa sus ejecuciones con la fachada **`Schedule`** y un proceso dedicado.

Esta sección utiliza **Python 3.14 o posterior y tu aplicación existente**. Conserva su entorno, dependencias, `APP_KEY`, rutas, providers y datos. Los ejemplos añaden módulos al proyecto actual; el CLI y el runner de pruebas se encargan de su ciclo de vida.

`Scheduler` suele ser el nombre de una clase de aplicación que extiende `BaseScheduler`; la fachada pública es `Schedule`. Su configuración está en `config/scheduler.py`. Las [colas](/es/queues) usan `config/queue.py`: persistir un job y programar un comando son operaciones diferentes.

## Ejecutar el CLI

Abre una terminal en la raíz de la aplicación, donde están `pyproject.toml` y `bootstrap/app.py`, y ejecuta:

```shell
uv run orionis about
uv run orionis list
uv run orionis make:console-command --help
```

`about` identifica el paquete instalado; `list` muestra el registro de esta aplicación. La ayuda de una firma describe sus argumentos antes de ejecutar su handler, aunque el CLI sí carga el bootstrap. Comprueba que el entorno seleccionado corresponde al proyecto.

El ejecutable `orionis` carga `bootstrap.app` desde el directorio actual y despacha la aplicación; no necesita un archivo `reactor`. Si el proyecto conserva el entrypoint de compatibilidad, `uv run python reactor list` usa su wrapper. La forma recomendada en estas guías es **`uv run orionis ...`**. En un entorno virtual ya activado también puedes usar `orionis ...`.

Antes de añadir comandos, revisa `bootstrap/app.py`: el descubrimiento usa `app_console_commands` (normalmente `app/console/commands`) y las rutas fluent necesitan un archivo registrado mediante `withRouting(console=...)`. Las rutas personalizadas prevalecen. Si ese contexto falta, consulta [bootstrap:console](/es/console/built-in-bootstrap#command-bootstrap-console); conserva las demás registraciones de la aplicación.

Si aparece `Could not load bootstrap.app from this project`, vuelve a la raíz y comprueba que `bootstrap/app.py` exporte la aplicación creada. No soluciones ese error construyendo otra aplicación en cada comando. Consulta [arranque y ciclo de vida](/es/getting-started/architecture-and-lifecycle).

<a id="cli-syntax"></a>

## Sintaxis, ayuda y códigos de salida

```text
uv run orionis <firma> [argumentos] [opciones]
```

Sin firma o con `-h` / `--help` inicial se muestra la lista. Después de una firma, `--help` consulta esa operación. Los posicionales siguen su orden declarado; las opciones largas no admiten abreviaturas. Cada comando define sus flags: consulta su ayuda antes de usar `--force`, `--quiet` u otras opciones.

| Resultado | Comportamiento |
| --- | --- |
| El handler devuelve `0` o un valor no entero | Reactor devuelve `0`. Devuelve siempre un `int` explícito en tus comandos. |
| El handler devuelve otro entero | Reactor conserva ese estado y registra el resultado fallido. |
| Reactor gestiona una excepción ordinaria | Devuelve `1` y presenta el diagnóstico. Un fallo en bootstrap o en infraestructura puede propagarse fuera de ese flujo. |
| Ayuda o error de `argparse` | Lanza `SystemExit(0)` o normalmente `SystemExit(2)`. En terminal se convierte en código de proceso. |
| Cancelación o interrupción | No constituye éxito; su tratamiento depende del runtime y del comando. |

Un `bool` es un subtipo de `int` en Python: devolver `True` produce el estado `1`. Usa `return 0` para éxito. La [referencia de comandos incluidos](/es/console/built-in-commands) detalla sus efectos y estados específicos. Para automatizar, comprueba el estado del proceso (`$LASTEXITCODE` en PowerShell o `$?` en un shell POSIX).

<a id="create-first-command"></a>

## Crear y ejecutar tu primer comando

Elige una firma que no exista en `list`. El siguiente generador crea `app/console/commands/docs_greet_command.py` con las rutas predeterminadas:

```shell
uv run orionis make:console-command docs_greet --signature docs:greet --description "Greet a person up to three times."
```

El generador preserva archivos existentes. Si ya creaste este ejemplo, edita su módulo en lugar de repetir la generación. Sustituye el contenido generado por este módulo completo:

```python
# ruff: noqa: PLR2004
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Expose a bounded greeting through the existing application's CLI."""

from typing import ClassVar

from orionis.console import Argument
from orionis.console.base import BaseCommand


class DocsGreetCommand(BaseCommand):
    """Print a greeting without changing application data."""

    signature: str = "docs:greet"
    description: str = "Greet a person up to three times."
    timestamps: bool = False
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="name", type_=str, help="Name to greet."),
        Argument(
            name_or_flags=("--times", "-n"),
            type_=int,
            default=1,
            help="Number of greetings, from 1 to 3.",
        ),
    ]

    async def handle(self) -> int:
        """Validate the repetition count and print each greeting.

        Returns
        -------
        int
            Return zero after printing, or two for a count outside 1 through 3.
        """
        count = self.getArgument("times")
        if not 1 <= count <= 3:
            self.error("--times must be between 1 and 3.", timestamp=False)
            return 2
        name = self.getArgument("name")
        for _ in range(count):
            self.writeLine(f"Hello, {name}!")
        return 0
```

```shell
uv run orionis docs:greet --help
uv run orionis docs:greet Ada --times 2
```

La segunda ejecución imprime dos líneas `Hello, Ada!` y devuelve `0`. El parser convierte `--times` a entero; `--times many` termina con `2` antes de entrar al handler. `--times 0` sí llega al handler, que rechaza el rango con `2`. El comando no modifica datos de negocio.

El loader importa la clase desde el directorio configurado. No requiere registrarla en rutas además del descubrimiento. Reactor crea una instancia dentro de su scope, entrega los valores a `getArgument()` e invoca `handle()`. En una clase `BaseCommand`, los parámetros del método se reservan para servicios inyectados. Consulta [creación e inyección](/es/console/creating-commands#complete-command) para un ejemplo con servicios y varios argumentos.

<a id="probar-el-comando-en-la-aplicación"></a>

## Comprobación opcional: Probar el comando en la aplicación

Guarda este módulo como `tests/console_docs/test_console_greeting.py`. El runner nativo inyecta `IReactor` y utiliza el registro real del proyecto; no necesitas construir una aplicación de pruebas ni arrancar un event loop:

```python
# ruff: noqa: PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Check the greeting through the existing application's command registry."""

from contextlib import redirect_stdout
from io import StringIO

from orionis.console.core.contracts.reactor import IReactor
from orionis.test import TestCase


class TestConsoleGreeting(TestCase):
    """Verify command discovery, output and input failures."""

    async def testGreeting(self, reactor: IReactor) -> None:
        """Execute the registered command with valid CLI tokens.

        Parameters
        ----------
        reactor : IReactor
            Dispatcher injected by the native application test runner.

        Returns
        -------
        None
            Assert the status and the exact two output lines.
        """
        self.assertTrue(await reactor.hasCommand("docs:greet"))
        output = StringIO()
        with redirect_stdout(output):
            status = await reactor.call("docs:greet", ["Ada", "--times", "2"])
        self.assertEqual(status, 0)
        self.assertEqual(output.getvalue().splitlines(), ["Hello, Ada!"] * 2)

    async def testRejectedCount(self, reactor: IReactor) -> None:
        """Reject an out-of-range count through the command handler.

        Parameters
        ----------
        reactor : IReactor
            Dispatcher injected by the native application test runner.

        Returns
        -------
        None
            Assert the business status without printing any greeting.
        """
        output = StringIO()
        with redirect_stdout(output):
            status = await reactor.call("docs:greet", ["Ada", "--times", "0"])
        self.assertEqual(status, 2)
        self.assertNotIn("Hello,", output.getvalue())

    async def testParserFailure(self, reactor: IReactor) -> None:
        """Retain argparse's SystemExit for malformed input tokens.

        Parameters
        ----------
        reactor : IReactor
            Dispatcher injected by the native application test runner.

        Returns
        -------
        None
            Assert parser status two before the handler executes.
        """
        with self.assertRaises(SystemExit) as captured:
            await reactor.call("docs:greet", ["Ada", "--times", "many"])
        self.assertEqual(captured.exception.code, 2)
```

```shell
uv run orionis tests --start-dir tests/console_docs/test_console_greeting.py --no-panel
```

Son tres casos: salida correcta, validación del handler y rechazo del parser. La captura de stdout solo aísla la comprobación de salida dentro del test. `tests` es un alias del runner nativo `test`; si tu aplicación define su propio comando `tests`, usa `uv run orionis test` con las mismas opciones.

## Del comando a la programación

```mermaid
flowchart TD
    accTitle: Comandos manuales y tareas programadas
    A[Terminal: uv run orionis] --> R[Reactor]
    B[Scheduler de la aplicación] --> S[Schedule: calendario y listeners]
    S --> P[Proceso schedule:work activo]
    P --> R
    C[Componente async: await Reactor.call] --> R
    R --> L[Loader y parser]
    L --> D[Scope y contenedor]
    D --> H[Handler del comando]
    H --> O[Código de salida y diagnóstico]
```

Para ejecutar periódicamente una operación, completa [el ejemplo de scheduler](/es/console/task-scheduling), añade su clase con `withScheduler(...)` al bootstrap existente y consulta el calendario:

```shell
uv run orionis schedule:list
uv run orionis schedule:work
```

El segundo comando permanece activo hasta que lo detengas; úsalo en un proceso supervisado para mantener la programación. Definir frecuencias no crea un daemon. El scheduler no tiene un comando nativo `schedule:run`. Si eliges un almacén SQL, configura y prepara sus tablas como explica [la guía de configuración](/es/console/scheduler-configuration).

Las llamadas manuales a Reactor no activan los listeners de tareas. APScheduler considera una ejecución que retorna `1` como una ejecución terminada con ese valor: `onSuccess` debe inspeccionar `event.retval` para distinguir el fallo de negocio. Consulta [listeners](/es/console/scheduler-listeners) para excepciones, ejecuciones perdidas y límites de concurrencia.

Combina estos ajustes con las declaraciones existentes del arranque. Conserva los demás archivos de rutas y el único paso final de creación.

```python
from app.console.scheduler import Scheduler


def register_scheduler(app):
    app.withRouting(console="routes/console.py")
    app.withScheduler(Scheduler)
    return app.create()
```

## Recorrido de las guías

| Necesidad | Documentación |
| --- | --- |
| Generar y organizar comandos | [Crear comandos e inyectar servicios](/es/console/creating-commands) |
| Declarar y leer entradas CLI | [Argumentos y opciones](/es/console/commands-and-arguments) |
| Registrar una clase/método en rutas | [Comandos por rutas](/es/console/command-routing) |
| Escribir mensajes y tablas | [Texto, tablas y salida](/es/console/console-output) |
| Solicitar datos al operador | [Preguntas y entrada interactiva](/es/console/interactive-input) |
| Mostrar avance y gestionar esperas | [Progreso](/es/console/progress) |
| Ejecutar y consultar comandos desde código | [Fachada Reactor](/es/console/reactor-and-injection) |
| Configurar descubrimiento e invalidación | [Caché de comandos](/es/console/command-cache) |
| Crear el scheduler de aplicación | [Programar tareas](/es/console/task-scheduling) |
| Programar un comando con argumentos | [Schedule.command()](/es/console/scheduler-execution#schedule-command) |
| Persistir calendarios | [Configuración del scheduler](/es/console/scheduler-configuration) |
| Elegir cada frecuencia disponible | [Frecuencias y calendario](/es/console/scheduler-frequencies) |
| Reaccionar a resultados y errores | [Listeners y eventos](/es/console/scheduler-listeners) |
| Controlar Schedule mediante API | [Ejecución y API del scheduler](/es/console/scheduler-execution) |
| Consultar todas las operaciones incluidas | [Catálogo de comandos](/es/console/built-in-commands) |
| Revisar contratos y herramientas de integración | [Referencia técnica](/es/console/api-reference) |
