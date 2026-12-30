---
title: "Debug"
description: "Inspecciona valores con Debug.dump() y Debug.dd(), con salida en consola o una página de diagnóstico HTTP."
editUrl: true
lastUpdated: false
---

Utiliza este helper dentro de los servicios y handlers de tu **aplicación Orionis existente**. Conserva el entorno, la configuración y el runtime actuales. Las operaciones de referencia siguientes actúan sobre valores que tu aplicación ya posee; los comandos y las pruebas del final son diagnósticos opcionales.

Al diagnosticar un controlador o servicio local existente, llama a `Debug.dump({"report_id": 7, "status": "ready"}, show_types=True)` con valores sintéticos o redactados. El handler continúa normalmente y el volcado aparece en la consola del servidor actual. Utiliza `dd` solo cuando quieras interrumpir deliberadamente esa petición antes de transmitir la respuesta y retira después el diagnóstico del flujo de negocio. Ninguna llamada requiere una ruta nueva, otro servidor ni una configuración de debug nueva.

`Debug` es la fachada pública del dumper registrado. Impórtala desde `orionis.support.facades` en el módulo que estás diagnosticando. Inspecciona solo datos sintéticos o redactados: ni el volcado de consola ni el HTML filtran secretos automáticamente. No envíes diagnósticos al stdout reservado por un protocolo, como MCP stdio.

## Disponibilidad y llamadas síncronas

El `DumperProvider` nativo registra `IDumper` como singleton y fija `Debug` durante su boot asíncrono. Tras completar ese arranque, `Debug.dump()` y `Debug.dd()` son **síncronos**, también dentro de handlers async: no añadas `await`. Antes de fijarse, las fachadas de servicios pueden despachar de forma awaitable; el arranque nativo de la aplicación existente prepara ese servicio. No necesitas un proveedor propio ni `Debug.pin` manual.

## `dump()`: inspeccionar y continuar

<a id="debug-method-dump"></a>

`dump()` admite varios valores y devuelve `None`. No devuelve el dato suministrado ni una respuesta HTTP. En un controlador HTTP continúa la respuesta normal y el volcado aparece en la consola del servidor; no depende de `APP_DEBUG` para imprimir.

```python
from orionis.support.facades import Debug

rows = [{"status": "draft"}]
Debug.dump(rows, show_types=True)
print(len(rows))
```

## `dd()`: inspeccionar y detener

<a id="debug-method-dd"></a>

La comprobación opcional `docs:utility-debug-stop` del final **termina deliberadamente con código 1** tras mostrar datos sintéticos. No la interpretes como un comando aprobado ni la invoques en un proceso que deba continuar. En consola, `redirect_output=False` utiliza `sys.exit(1)`; `True` utiliza `os._exit(1)`, que termina inmediatamente y omite la limpieza normal. Conserva el valor predeterminado en este ejemplo.

| Contexto | Efecto de dd |
| --- | --- |
| HTTP, `app.debug=True` | El kernel devuelve HTML y termina solo la petición actual, tanto en ASGI como en RSGI. |
| HTTP, `app.debug=False` | El handler normal recibe el error de runtime; no se renderizan los datos del volcado. |
| Consola / fuera del scope HTTP | Imprime y termina el proceso con código 1. |

La interrupción HTTP debe ocurrir durante el despacho, antes de comenzar a enviar la respuesta. No la utilices en un generador de streaming una vez iniciado el envío; fuera del límite de excepciones del kernel, el error se propaga. Deja que llegue al kernel en lugar de ocultarla con un handler genérico. La página incluye archivo y línea y utiliza `Cache-Control: no-store`; no expongas esta ruta diagnóstica en producción. El ajuste estándar `APP_DEBUG` suministra `app.debug` al crear la aplicación.

```python
from orionis.support.facades import Debug

Debug.dd({"item_count": 0}, show_types=True, redirect_output=False)
```

## Opciones compartidas

Todas las opciones son por nombre; ambos métodos devuelven `None`:

| Opción | Predeterminado | Propósito |
| --- | --- | --- |
| `show_types: bool` | `False` | Incluye tipos. |
| `show_index: bool` | `False` | Numera los valores. |
| `expand_all: bool` | `True` | Expande estructuras anidadas. |
| `max_depth: int \| None` | `None` | Limita profundidad de representación. |
| `module_path: str \| None` | `None` | Sobrescribe ruta de origen; dd HTTP detecta el caller si se omite. |
| `line_number: int \| None` | `None` | Sobrescribe línea de origen. |
| `redirect_output: bool` | `False` | Gestiona streams originales; no elige un destino HTTP. |
| `insert_line: bool` | `False` | Añade espaciado al volcado. |

## Scripts y depuración durante el arranque

`Dumper` sigue disponible desde `orionis.console` sin contenedor. Esto no lo convierte en un export de `orionis.support.facades`: ese namespace exporta `Debug`. Para inyección utiliza `IDumper` desde `orionis.console.debug.contracts.dumper`. El global de plantillas [`dump(*values)`](/es/views/globals#dumpvalues) devuelve HTML para la vista y es otra API.

## Opcional: comprobar un caso sintético con un comando

Si quieres una comprobación aislada, añade este módulo completo solo cuando su ruta esté libre y el descubrimiento de comandos existente incluya ese directorio. Usa datos sintéticos mediante el despacho normal del CLI; no es necesario instalarlo para utilizar el helper en un servicio.

```python title="app/console/commands/utility_debug_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Debug


class UtilityDebugCommand(BaseCommand):
    """Inspect synthetic data and continue native command dispatch."""

    signature: str = "docs:utility-debug"
    description: str = "Inspect synthetic data and continue the command."
    timestamps: bool = False

    def handle(self) -> int:
        """
        Execute the documented operation in the existing application.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        Debug.dump({"report_id": 7, "status": "ready"}, show_types=True)
        self.writeLine("Command continued")
        return 0


class UtilityDebugStopCommand(BaseCommand):
    """Demonstrate a controlled console exit with synthetic data."""

    signature: str = "docs:utility-debug-stop"
    description: str = "Demonstrate the deliberate console exit from dd."
    timestamps: bool = False

    def handle(self) -> None:
        """
        Execute the documented operation in the existing application.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        Debug.dd({"report_id": 7}, show_types=True)
```

```shell
uv run orionis docs:utility-debug
```

```shell
uv run orionis docs:utility-debug-stop
```

`docs:utility-debug` muestra el mapping sintético y `Command continued`, con código de salida `0`. La variante `docs:utility-debug-stop` termina deliberadamente con código `1`; ejecútala únicamente como proceso de diagnóstico aislado.

## Comprobaciones nativas opcionales

Las pruebas siguientes son comprobaciones de regresión opcionales dentro de la aplicación actual. No forman parte de la preparación del runtime del helper.

Estas dos pruebas nativas completas ejercitan el servicio ya registrado y la salida síncrona. La segunda captura el `SystemExit` controlado, por lo que el runner continúa:

```python title="tests/utility_runtime_docs/test_debug.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

from contextlib import redirect_stdout
from io import StringIO
from orionis.console import Dumper
from orionis.console.debug.contracts.dumper import IDumper
from orionis.support.facades import Debug
from orionis.test import TestCase


class TestUtilityDebug(TestCase):
    """Verify the registered dumper and controlled diagnostic output."""

    async def testRegisteredService(self, dumper: IDumper) -> None:
        """
        Verify synchronous facade output and the registered dumper identity.

        Parameters
        ----------
        dumper : IDumper
            Dumper service supplied by the existing application container.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        self.assertIs(await Debug.resolve(), dumper)
        output = StringIO()
        with redirect_stdout(output):
            result = Debug.dump({"utility_probe": "ready"})
        self.assertIsNone(result)
        self.assertIn("utility_probe", output.getvalue())

    def testStandaloneConsoleHelper(self) -> None:
        """
        Verify the deliberate console exit from the standalone helper.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        output = StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
            Dumper.dd({"synthetic": 7})
        self.assertEqual(stopped.exception.code, 1)
        self.assertIn("synthetic", output.getvalue())
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_debug.py --no-panel --verbosity 1
```
