---
title: "Registrar eventos de aplicación"
description: "Registra eventos con Log o ILogger, consulta los canales y utiliza toda la API síncrona del servicio de logging."
editUrl: true
lastUpdated: false
---

Trabaja dentro de tu **aplicación Orionis existente**, con su entorno, proveedores y bootstrap actuales. Ejecuta los comandos desde su raíz y añade los archivos de ejemplo solo si sus nombres están disponibles. No necesitas otra aplicación ni controlar un loop manualmente.

La fachada `Log` y el contrato `ILogger` acceden al logger de la aplicación. Utilízalos desde controladores, comandos, jobs, servicios u otros componentes: el destino y el nivel de los registros los determina la [configuración de logging](/es/logging/configuration).

<a id="logger-facade"></a>

## Registrar con la fachada Log

Importa la fachada desde el módulo público. En el funcionamiento normal de la aplicación, sus métodos de escritura son **síncronos**, incluso cuando se utilizan dentro de una acción `async def`:

```python title="app/http/controllers/import_status_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.support.facades import Log


class ImportStatusController:
    """Report the requested import status through the existing logger."""

    async def __call__(self, import_id: int) -> JSONResponse:
        """
        Handle the operation with the existing application logger.

        Parameters
        ----------
        import_id : int
            Value supplied for ``import_id``.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        Log.info(f"event=import-status-requested import_id={import_id}")
        return JSONResponse({"import_id": import_id, "status": "ready"})
```

Guarda este controlador en `app/http/controllers/import_status_controller.py`. Antes de cargar el siguiente bloque de rutas, guarda también los módulos `OrderAuditController`, `HealthLogController` y `LoggingStatusController` que se muestran más adelante: los cuatro imports deben existir. Añade el bloque al archivo de rutas API que ya registra tu aplicación, normalmente `routes/api.py`:

```python title="routes/api.py"
"""Exercise logging through the existing application runtime."""

from orionis.support.facades import Route
from app.http.controllers.import_status_controller import ImportStatusController
from app.http.controllers.order_audit_controller import OrderAuditController
from app.http.controllers.health_log_controller import HealthLogController
from app.http.controllers.logging_status_controller import LoggingStatusController

Route.get("/imports/{import_id:int}/status", ImportStatusController)
Route.get("/orders/{order_id:int}/audit", [OrderAuditController, "show"])
Route.get("/internal/logging/health", HealthLogController)
Route.get("/internal/logging/status", LoggingStatusController)
```

Con la configuración predeterminada, el evento de nivel `INFO` llega a `storage/logs/stack.log`. No añadas `await` a `Log.info(...)` después del arranque normal: el método devuelve `None`. Con `queue_capacity=0`, la escritura y la rotación se ejecutan en el hilo que realiza la llamada; una acción asíncrona no convierte el acceso al archivo en I/O asíncrono. Una capacidad positiva mueve la entrega al hilo listener y conserva síncrono el método del productor.

<a id="logger-provider"></a>

### Cómo se obtiene el servicio

El proveedor nativo registra `ILogger → Logger` como **singleton**, con el alias `x-orionis-ILogger`. Su `boot()` asíncrono ejecuta `await Log.pin()`, que fija ese mismo servicio en la fachada. El arranque HTTP y CLI espera esta etapa antes de ejecutar los componentes de la aplicación; no necesitas registrar el proveedor manualmente.

`app.create()` puede dejar pendiente el boot asíncrono de los proveedores. El dispatcher HTTP/CLI espera su preparación antes de invocar componentes; conserva ese ciclo de vida en el entry point nativo. También puedes resolver e invocar directamente `ILogger`, como se muestra a continuación. El servicio mantiene métodos síncronos en ambos casos.

Úsalo solo en una prueba que controle una aplicación nueva y su apagado.

```python
from orionis.foundation.contracts.application import IApplication


async def start_test_application(app: IApplication):
    app.create()
    await app.boot()
    return app.config("logging.default")
```

<a id="logger-injection"></a>

## Inyección por constructor y por método

El contrato se importa desde `orionis.logging.contracts.logger`. Utiliza inyección por constructor si varias acciones necesitan registrar eventos:

```python title="app/http/controllers/order_audit_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.logging.contracts.logger import ILogger


class OrderAuditController:
    """Record order access using the injected application logger."""

    def __init__(self, logger: ILogger) -> None:
        """
        Store the injected application logger.

        Parameters
        ----------
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        self.logger = logger

    async def show(self, order_id: int) -> JSONResponse:
        """
        Record the selected order and return its identifier.

        Parameters
        ----------
        order_id : int
            Value supplied for ``order_id``.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        message = f"event=order-viewed order_id={order_id}"
        self.logger.info(message)
        return JSONResponse({"order_id": order_id})
```

Si solo una acción necesita el servicio, decláralo en el método:

```python title="app/http/controllers/health_log_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.logging.contracts.logger import ILogger


class HealthLogController:
    """Record a diagnostic health event."""

    async def __call__(self, logger: ILogger) -> JSONResponse:
        """
        Handle the operation with the existing application logger.

        Parameters
        ----------
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        logger.debug("event=health-checked")
        return JSONResponse({"ok": True})
```

Registra estas acciones con la [API de rutas](/es/http/routing). El contenedor aporta `ILogger`; no es un campo del payload. El mismo contrato puede recibirse en servicios, comandos y demás componentes que el framework construya o invoque mediante su contenedor. Una llamada Python directa no inyecta argumentos automáticamente.

Guarda este comando completo en el directorio de comandos que ya descubre tu aplicación. La resolución explícita es asíncrona y el uso posterior es síncrono:

```python title="app/console/commands/logging_resolve_command.py"
"""Exercise logging through the existing application runtime."""

from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger


class LoggingResolveCommand(BaseCommand):
    """Verify the documented logging behavior."""

    signature: str = "docs:logs-resolve"
    description: str = "Verify the documented logging operation."
    timestamps: bool = False

    async def handle(self, app: IApplication, logger: ILogger) -> int:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        int
            Complete the operation and return its documented result.
        """
        resolved = await app.make(ILogger)
        if resolved is not logger:
            return 1
        logger.info("event=startup-check-completed")
        self.writeLine("Application logger resolved.")
        return 0
```

La implementación devuelta es `Logger`, exportada por `orionis.logging`. Recibe **`ILogger` como dependencia** para reutilizar el singleton del proveedor. Inyectar la clase concreta `Logger` puede autoconstruir otro wrapper, porque el binding nativo está registrado por contrato. Ambos wrappers apuntan al logger estándar `__orionis__`: inicializar uno nuevo cierra y reemplaza los handlers del anterior. No construyas un logger por solicitud.

<a id="logger-write-methods"></a>

## Métodos de escritura

Estas son las cinco firmas públicas del servicio; la fachada fijada expone exactamente las mismas operaciones:

```text
debug(message: str) -> None
info(message: str) -> None
warning(message: str) -> None
error(message: str) -> None
critical(message: str) -> None
```

| Método | Cuándo utilizarlo |
| --- | --- |
| `debug` | Detalles de diagnóstico de una operación: identificadores, etapas o decisiones. |
| `info` | Eventos normales que interesa conservar, como la finalización de una importación. |
| `warning` | Una condición anómala de la que la aplicación todavía puede recuperarse. |
| `error` | Una operación fallida, aunque el proceso pueda seguir atendiendo otras. |
| `critical` | Un fallo grave que compromete una función esencial de la aplicación. |

```python title="app/console/commands/logging_levels_command.py"
"""Exercise logging through the existing application runtime."""

from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger
from orionis.support.facades import Log


class LoggingLevelsCommand(BaseCommand):
    """Verify the documented logging behavior."""

    signature: str = "docs:logs-levels"
    description: str = "Verify the documented logging operation."
    timestamps: bool = False

    async def handle(self, app: IApplication, logger: ILogger) -> int:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        int
            Complete the operation and return its documented result.
        """
        facade_logger = await Log.resolve()
        if facade_logger is not logger or await app.make(ILogger) is not logger:
            return 1
        Log.debug("event=import-started import_id=42")
        Log.info("event=import-completed import_id=42 rows=3")
        Log.warning("event=import-retry-scheduled import_id=42")
        Log.error("event=import-failed import_id=42")
        Log.critical("event=import-storage-unavailable")
        self.writeLine("Five demonstration events submitted.")
        return 0
```

El fragmento ilustra los cinco niveles; selecciona el que corresponda al resultado real de tu operación. Un mensaje por debajo del umbral del canal se descarta. Devolver `None` no confirma que el registro se haya escrito: puede haber sido filtrado.

Cada método acepta **un único mensaje**. No admite los argumentos `*args`, `extra`, `exc_info` o `stack_info` del logger estándar. Forma la cadena antes de llamar, o utiliza [`getLogger()`](#logger-standard) si necesitas sus opciones avanzadas. No existen métodos nativos `Log.log()`, `Log.notice()` o `Log.exception()` en este contrato.

Los mensajes se reenvían sin recortar, sanear ni añadir contexto de solicitud automáticamente. La selección de campos y el tratamiento de información sensible corresponden al código que forma el mensaje. El formato incorporado es `fecha [NIVEL]: mensaje`, con fecha `%Y-%m-%d %H:%M:%S`.

<a id="logger-inspection"></a>

## Consultar nombres y canales

```text
name: str
getAvailableChannels() -> list[str]
getActiveChannels() -> list[str]
getActiveChannel() -> str | None
```

`name` vale `"__orionis__"`; es el identificador del logger estándar compartido, **no** el nombre del canal de archivos. `ILogger` lo declara como propiedad y `Logger` lo implementa mediante un atributo de clase.

| Consulta | Resultado y efecto |
| --- | --- |
| `getAvailableChannels()` | Lista nueva con las claves de `logging.channels`, en su orden de configuración. No comprueba que cada canal pueda construirse. |
| `getActiveChannels()` | Lista nueva con los nombres de los handlers registrados en el wrapper. Normalmente contiene un solo nombre. |
| `getActiveChannel()` | Primer nombre activo, o `None` si no hay handlers registrados. |

Estas consultas no inicializan el logger ni abren archivos. Justo después de construir el servicio pueden devolver canales disponibles y, a la vez, `[]` y `None` como estado activo. El primer mensaje o `getLogger()` realiza la inicialización. El fallback puede aparecer con el nombre `fallback`, aunque no exista en los canales configurados.

```python title="app/http/controllers/logging_status_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.logging.contracts.logger import ILogger


class LoggingStatusController:
    """Inspect the existing logger without changing its channels."""

    async def __call__(self, logger: ILogger) -> JSONResponse:
        """
        Handle the operation with the existing application logger.

        Parameters
        ----------
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        return JSONResponse(
            {
                "logger": logger.name,
                "available": logger.getAvailableChannels(),
                "active": logger.getActiveChannel(),
                "active_channels": logger.getActiveChannels(),
            },
        )
```

Es un ejemplo de inspección para una herramienta interna. El estado activo describe el wrapper; si modificas manualmente los handlers del logger estándar, esas modificaciones no actualizan su caché de nombres.

<a id="logger-switch-channel"></a>

## Cambiar el canal activo

```text
switchChannel(channel_name: str) -> bool
```

Recibe una clave exacta de `logging.channels`, por ejemplo `"daily"`. Si existe, inicializa el logger cuando sea necesario, cierra y retira los handlers actuales, y construye el del destino. Devuelve `True` si lo incorpora; además intenta registrar `Successfully switched to channel: daily` con nivel `INFO`, sujeto al filtro del nuevo canal.

```python title="app/console/commands/logging_select_command.py"
"""Exercise logging through the existing application runtime."""

from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger
import json


class LoggingSelectCommand(BaseCommand):
    """Verify the documented logging behavior."""

    signature: str = "docs:logs-select"
    description: str = "Verify the documented logging operation."
    timestamps: bool = False

    async def handle(self, app: IApplication, logger: ILogger) -> int:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        int
            Complete the operation and return its documented result.
        """
        if await app.make(ILogger) is not logger:
            return 1
        changed = logger.switchChannel("daily")
        self.writeLine(
            json.dumps({"changed": changed, "active": logger.getActiveChannel()}),
        )
        return int(not changed)
```

La selección afecta a **todas las operaciones que utilizan ese servicio en el proceso**, incluidas otras peticiones concurrentes. No crea un contexto de canal por solicitud y no se restaura al terminar una función. Tampoco cambia `logging.default`: `reloadConfiguration()` o la reconstrucción posterior a `close()` vuelven al predeterminado.

Si el nombre no está configurado, devuelve `False` antes de modificar el estado. Si falla la creación después de retirar los handlers, puede devolver `False` dejando el logger **sin canal activo**: no restaura el anterior automáticamente. Contiene `OSError`, `RuntimeError` y `ValueError`; no garantiza capturar cualquier tipo de error de una configuración manipulada. Comprueba el resultado y el estado antes de depender de un cambio operativo.

<a id="logger-reload"></a>

## Recargar la configuración

```text
reloadConfiguration() -> None
```

Cierra los handlers, vacía la caché de canales, vuelve a leer `app.config("logging")` y reconstruye el canal predeterminado. Finalmente emite `Logger configuration reloaded successfully` con nivel `INFO`; el umbral puede filtrarlo. Cualquier excepción durante el proceso se relanza como `RuntimeError`, conservando la causa original.

El método relee la **configuración runtime de la aplicación**. No vuelve a ejecutar `config/logging.py`, no recarga `.env` ni modifica la caché de bootstrap. Usa los mecanismos de [configuración de la aplicación](/es/application/api#application-config) para cambios de runtime deliberados:

```python title="app/console/commands/logging_reload_command.py"
"""Exercise logging through the existing application runtime."""

from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger
import json


class LoggingReloadCommand(BaseCommand):
    """Verify the documented logging behavior."""

    signature: str = "docs:logs-reload"
    description: str = "Verify the documented logging operation."
    timestamps: bool = False

    async def handle(self, app: IApplication, logger: ILogger) -> int:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        int
            Complete the operation and return its documented result.
        """
        app.config("logging.channels.stack.level", "WARNING")
        app.config("logging.default", "stack")
        logger.reloadConfiguration()
        logger.warning("event=logging-threshold-changed level=WARNING")
        self.writeLine(json.dumps({"active": logger.getActiveChannel()}))
        return 0
```

Guarda el comando administrativo anterior y ejecútalo mediante `uv run orionis docs:logs-reload`; no expongas un endpoint HTTP sin protección para cambiar niveles. Modifica el estado compartido del proceso y vuelve a `stack`. El cambio no se transmite a otros workers ni persiste por sí solo después de reiniciar la aplicación. Un fallo durante la recarga puede dejar los handlers desmontados; no es un reemplazo transaccional de la configuración.

<a id="logger-close"></a>

## Cerrar y liberar archivos

```text
close() -> None
async aclose() -> None
```

Retira y cierra los handlers, vacía la caché y elimina la referencia interna al logger. La limpieza ordinaria contiene `OSError`, `RuntimeError` y `ValueError`; los fallos de entrega de handlers con cola se recopilan y producen `LoggingDeliveryError` después de limpiar. Se puede invocar de nuevo. `__del__()` también intenta cerrar el wrapper al destruirlo, pero no sustituye una limpieza explícita cuando necesitas liberar archivos en un momento preciso.

`close()` no desregistra el singleton ni desfija `Log`. Un mensaje posterior o `getLogger()` reconstruye el canal predeterminado usando la configuración conservada por el wrapper. Por ello, no lo llames al final de cada petición.

El ciclo de vida HTTP/CLI existente realiza el cierre final después de los callbacks, incluso si uno falla. No cierres el logger compartido desde un controlador ni añadas un callback redundante. Esta prueba nativa completa comprueba la identidad entre el servicio inyectado y la fachada:

```python title="tests/logging_docs/test_logging_binding.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

from orionis.foundation.contracts.application import IApplication
from orionis.logging.contracts.logger import ILogger
from orionis.support.facades import Log
from orionis.test import TestCase


class TestLoggingBinding(TestCase):
    """Verify the documented logging behavior."""

    async def testSharedService(self, app: IApplication, logger: ILogger) -> None:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        self.assertIs(await app.make(ILogger), logger)
        self.assertIs(await Log.resolve(), logger)
        self.assertEqual(logger.name, "__orionis__")
```

Guarda esa prueba y ejecuta `uv run orionis tests --start-dir tests/logging_docs/test_logging_binding.py --verbosity 1 --no-panel`. Coordina los productores y la limpieza mediante el [ciclo de vida existente](/es/application/lifecycle).

Usa un registrador propio de la prueba. La aplicación administra el registrador compartido.

```python
from orionis.logging.contracts.logger import ILogger


async def finish_test(logger: ILogger):
    await logger.aclose()
```

```python
from orionis.logging.contracts.logger import ILogger


def finish_sync_test(logger: ILogger):
    logger.close()
```

<a id="logger-standard"></a>

## Acceder al logger estándar y registrar tracebacks

```text
getLogger() -> logging.Logger
```

Inicializa el servicio y devuelve el logger estándar configurado, no una copia. Úsalo para capacidades no incluidas en los cinco métodos simples, como guardar el traceback de una excepción capturada:

```python title="app/services/logging_integer_parser.py"
"""Exercise logging through the existing application runtime."""

from orionis.logging.contracts.logger import ILogger


class IntegerParser:
    """Parse integers and retain diagnostic tracebacks on failure."""

    def __init__(self, logger: ILogger) -> None:
        """
        Store the injected application logger.

        Parameters
        ----------
        logger : ILogger
            Value supplied for ``logger``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        self.logger = logger

    def parse(self, raw_value: str) -> int:
        """
        Parse an integer and report a failed conversion.

        Parameters
        ----------
        raw_value : str
            Value supplied for ``raw_value``.

        Returns
        -------
        int
            Complete the operation and return its documented result.

        Raises
        ------
        ValueError
            If the supplied text is not an integer.
        """
        try:
            return int(raw_value)
        except ValueError:
            self.logger.getLogger().exception("event=integer-parse-failed")
            raise
```

`logger.error("...")` por sí solo no adjunta el traceback; `.exception(...)` pertenece al objeto devuelto por `getLogger()`. Capturar y registrar una excepción tampoco cambia su propagación: en este ejemplo se relanza con `raise`. Si además la registra el manejador global, habrá dos registros; decide qué componente debe responsabilizarse de reportarla.

También puedes utilizar la interpolación del logger estándar: `logger.getLogger().info("event=order-viewed order_id=%s", order_id)`. Sus handlers son los mismos que usa la fachada. El logger se configura en `DEBUG`, el handler aplica el nivel del canal y `propagate` es `False`; no reenvía automáticamente eventos a los handlers del root logger. Cambiar sus niveles o handlers afecta al resto de consumidores del proceso.

<a id="logger-constructor"></a>

## Construcción, inicialización y errores

```text
Logger(app: IApplication) -> None
```

El constructor captura `app.config("logging")`. No crea archivos todavía. La primera escritura o `getLogger()` inicializa el logger bajo un lock con doble comprobación, crea el directorio necesario y configura el handler y el formatter. La selección de archivos y sus políticas se explican en [rotación y ciclo de vida](/es/logging/rotation-and-lifecycle).

<a id="logger-errors"></a>

| Situación | Comportamiento |
| --- | --- |
| No se puede obtener la configuración al construir `Logger` | Se propaga la excepción de `app.config(...)`. |
| Falla la inicialización: directorio inaccesible, archivo bloqueado o datos inválidos | Las escrituras y `getLogger()` reciben `RuntimeError` con la causa original. |
| El nombre predeterminado no aparece en `channels` | Se crea `storage/logs/default.log` con nombre activo `fallback`. |
| El nombre existe, pero no tiene una implementación de canal | La inicialización puede terminar sin handlers; no se usa el fallback por ese motivo. |
| Falla un cambio de canal o una recarga | Se aplican las reglas de retorno y excepciones explicadas en cada método. |

La inicialización del servicio no garantiza que toda escritura posterior tenga éxito. Los handlers siguen sus propias reglas de emisión y manejo de errores de I/O; el servicio no ofrece una cola de reintentos ni una confirmación de entrega por mensaje.

Para una prueba de integración aislada, pasa la aplicación y los servicios de la prueba. En un controlador usa el servicio inyectado.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.logging.logger import Logger


async def test_channels(app: IApplication):
    logger = Logger(app)
    try:
        return logger.getActiveChannels()
    finally:
        await logger.aclose()
```

<a id="logger-facade-api"></a>

## API propia e infraestructura de la fachada

`Log` expone los doce métodos de `ILogger` anteriores y `name` después de fijar la instancia. Además, conserva los métodos de infraestructura heredados de `Facade`:

| Firma | Uso y resultado |
| --- | --- |
| `Log.getFacadeAccessor() -> str` | Devuelve `"x-orionis-ILogger"`. No inicializa el logger. |
| `await Log.resolve(*args: object, **kwargs: object) -> object` | Resuelve el servicio registrado. Exige una aplicación creada; no fija por sí solo la instancia en la fachada. Los argumentos se reenvían al contenedor. |
| `await Log.pin() -> None` | Resuelve y conserva la instancia para llamadas directas; ya lo realiza el proveedor nativo. |
| `Log.unpin() -> None` | Retira la referencia fijada. No cierra archivos ni elimina el binding del servicio. |

**Sin instancia fijada**, `Log.info(...)` y los demás accesos al servicio producen una operación diferida: deben esperarse para ejecutarse. En ese estado, `await Log.info("...")` sí es válido; después de fijar la instancia debes usar la llamada síncrona. No cambies entre estos estados durante peticiones normales. Para código que deba funcionar independientemente del pinning, recibe `ILogger` o utiliza `logger = await Log.resolve()` y llama a `logger.info(...)`.

La resolución previa al estado de aplicación creada lanza `RuntimeError`; los errores de construcción o resolución del contenedor también pueden propagarse. El detalle general de este despacho está en [fachadas síncronas y asíncronas](/es/application/container/facades#facade-dispatch).

Utiliza `await logger.aclose()` al cerrar desde código async. La aplicación vacía automáticamente el logging configurado con cola después de los callbacks de apagado, incluso si alguno falla. No registres un callback adicional solo para ese comportamiento integrado. Los loggers independientes requieren que su propietario los cierre. Consulta [apagado del logging con cola](/es/logging/rotation-and-lifecycle#logging-async-close).

Modifica las vinculaciones de la fachada solo en una prueba aislada del ciclo de vida.

```python
from orionis.support.facades import Log


async def check_binding():
    await Log.pin()
    try:
        return Log.getFacadeAccessor()
    finally:
        Log.unpin()
```

## Ejecutar los ejemplos completos

Guarda los controladores con los nombres indicados y añade el bloque de rutas al archivo API ya registrado, respetando sus prefijos. Las rutas de inspección `/internal/logging/*` deben conservar la política de acceso interno de tu aplicación.

Los cuatro comandos se descubren en el directorio existente `app/console/commands`: ejecuta `uv run orionis docs:logs-resolve`, `uv run orionis docs:logs-levels`, `uv run orionis docs:logs-select` o `uv run orionis docs:logs-reload`. Conserva tus rutas y registros de consola personalizados. La selección y recarga afectan el proceso actual; el cambio de nivel se muestra en CLI y no requiere exponer un endpoint HTTP administrativo.

Para usar el parser, resuélvelo con `parser = await app.make(IntegerParser)` dentro de un componente invocado y llama a `parser.parse("42")`. La entrada inválida levanta `ValueError` después de registrar su traceback; no registres secretos como texto de entrada.

## Verificar los componentes de la aplicación

Después de guardar los controladores y el parser anteriores, esta prueba completa los invoca mediante el contenedor existente. Comprueba las respuestas y las conversiones sin crear otra aplicación; no sustituye una prueba HTTP de extremo a extremo.

```python title="tests/logging_docs/test_logging_controllers.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Verify the documented controllers and parser in the existing application."""

import json
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase
from app.http.controllers.report_status_controller import ReportStatusController
from app.http.controllers.import_status_controller import ImportStatusController
from app.http.controllers.order_audit_controller import OrderAuditController
from app.http.controllers.health_log_controller import HealthLogController
from app.http.controllers.logging_status_controller import LoggingStatusController
from app.services.logging_integer_parser import IntegerParser


class TestLoggingControllers(TestCase):
    """Exercise the documented components through the current container."""

    async def testControllerResults(self, app: IApplication) -> None:
        """
        Invoke the controllers and check their JSON bodies.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native test runner.

        Returns
        -------
        None
            Complete the response and logging assertions.
        """
        status = await app.build(ReportStatusController)
        response = await app.call(status, "index")
        self.assertEqual(json.loads(response.getBody()), {"status": "ready"})
        imports = await app.build(ImportStatusController)
        response = await app.call(imports, "__call__", import_id=42)
        self.assertEqual(json.loads(response.getBody())["import_id"], 42)
        orders = await app.build(OrderAuditController)
        response = await app.call(orders, "show", order_id=7)
        self.assertEqual(json.loads(response.getBody()), {"order_id": 7})
        health = await app.build(HealthLogController)
        response = await app.call(health, "__call__")
        self.assertEqual(json.loads(response.getBody()), {"ok": True})
        logging_status = await app.build(LoggingStatusController)
        response = await app.call(logging_status, "__call__")
        self.assertEqual(json.loads(response.getBody())["logger"], "__orionis__")

    async def testParserResults(self, app: IApplication) -> None:
        """
        Resolve the parser and check successful and failed conversion.

        Parameters
        ----------
        app : IApplication
            Existing application providing the injected logger.

        Returns
        -------
        None
            Complete conversion and exception assertions.
        """
        parser = await app.make(IntegerParser)
        self.assertEqual(parser.parse("42"), 42)
        with self.assertRaises(ValueError):
            parser.parse("invalid")
```

```shell
uv run orionis tests --start-dir tests/logging_docs/test_logging_controllers.py --verbosity 1 --no-panel
```
