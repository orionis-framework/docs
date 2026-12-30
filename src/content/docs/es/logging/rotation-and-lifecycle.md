---
title: "Configurar rotación y ciclo de vida"
description: "Ubicación de archivos, sufijos, retención por cantidad y comportamiento real de la rotación y el cierre de los logs."
editUrl: true
lastUpdated: false
---

Trabaja dentro de tu **aplicación Orionis existente**, con su entorno, proveedores y bootstrap actuales. Ejecuta los comandos desde su raíz y añade los archivos de ejemplo solo si sus nombres están disponibles. No necesitas otra aplicación ni controlar un loop manualmente.

El canal seleccionado determina el archivo que recibe los registros y su política de rotación. Los seis canales escriben en el sistema de archivos local; `stack` representa un único archivo, no una combinación de canales. Configura sus campos en [Configuración de logs](/es/logging/configuration) y utiliza la [fachada o el servicio](/es/logging/writing-logs) para registrar mensajes.

<a id="log-files"></a>

## Dónde se escriben los archivos

Las rutas predeterminadas parten de la raíz del proyecto:

| Canal | Ruta predeterminada | Apertura inicial |
|---|---|---|
| `stack` | `storage/logs/stack.log` | Al inicializar el logger, aunque el primer mensaje se filtre. |
| `hourly` | `storage/logs/hourly_{suffix}.log` | Al emitir el primer registro que pasa el filtro. |
| `daily` | `storage/logs/daily_{suffix}.log` | Al emitir el primer registro que pasa el filtro. |
| `weekly` | `storage/logs/weekly_{suffix}.log` | Al emitir el primer registro que pasa el filtro. |
| `monthly` | `storage/logs/monthly_{suffix}.log` | Al emitir el primer registro que pasa el filtro. |
| `chunked` | `storage/logs/chunked_{suffix}.log` | Al emitir el primer registro que pasa el filtro. |

Se crean automáticamente los directorios padre y se escribe en UTF-8, agregando registros al archivo existente. El usuario del proceso necesita permisos para crear, escribir y, en canales rotativos, eliminar archivos en esa ubicación.

Las entidades de configuración exigen una cadena no vacía terminada en `.log`; los canales rotativos requieren además el marcador literal `{suffix}`. Colócalo en el **nombre del archivo**, como en los ejemplos: la limpieza examina únicamente el directorio del archivo que acaba de cerrarse. Separar los períodos en directorios mediante `{suffix}` no proporciona limpieza global de esos directorios.

Las rutas relativas se resuelven desde la raíz de la aplicación; las absolutas conservan su ubicación en todos los canales incluidos, tanto al iniciar `stack` como al cambiar de canal.

<a id="time-rotation"></a>

## Rotación por períodos

En los canales que rotan por período, el instante de creación del registro determina el archivo y la fecha que aparece en la línea. Si un mensaje entra en la cola antes de medianoche y se escribe después, corresponde al día de su creación. Al cambiar el sufijo, el handler cierra el archivo abierto y aplica la retención.

| Canal | Sufijo | Límite efectivo entre archivos |
|---|---|---|
| `hourly` | `YYYY-MM-DD_HH` | Cambio de hora en la zona configurada para la aplicación. |
| `daily` | `YYYY-MM-DD` | Cambio de fecha en esa zona. |
| `weekly` | `YYYY-weekWW` | Cambio de semana ISO: lunes, con año ISO. |
| `monthly` | `YYYY-MM` | Cambio de mes del calendario. |

El 29 de diciembre de 2025 pertenece a la semana ISO `2026-week01`. Cuando se atrasa el reloj, la segunda ocurrencia de una hora añade el desplazamiento UTC al nombre del archivo horario, por ejemplo `2026-11-01_01_-0500` en `America/New_York`. Los resolvers integrados consultan la zona actual de la aplicación en cada operación. Convierten los valores con zona a esa zona e interpretan los valores sin zona como hora local. Asigna un `tzinfo` a `tz` para fijar la zona del resolver o `None` para volver a la de la aplicación.

```dotenv
LOG_CHANNEL=daily
LOG_LEVEL=INFO
LOG_PATH=storage/logs/application_{suffix}.log
LOG_RETENTION=int:14
```

Con esa configuración, un registro del 23 de octubre escribe en `application_2026-10-23.log`. El primer registro del día siguiente abre `application_2026-10-24.log`. Cambiar `.env` requiere volver a cargar la configuración de la aplicación según la guía de [Entorno](/es/environment); una recarga del logger por sí sola no lo hace.

### Qué efecto tiene `daily.at`

`Daily.at` acepta `datetime.time` o una cadena compatible con `time.fromisoformat()`, como `"02:30:00"`. El resolver puede calcular una próxima hora mediante `getNextRotationTime()`, pero el handler integrado **no llama a ese método**: decide la rotación comparando sufijos. Por ello, `LOG_ROTATION_TIME=02:30:00` no desplaza el límite efectivo del archivo diario de medianoche a las 02:30 ni programa una tarea de limpieza.

<a id="size-rotation"></a>

## `chunked`: tamaño, sufijos y compresión

La configuración expone `mb_size` —entero de 1 a 1000, predeterminado 10— y `files` —entero positivo, predeterminado 5—. La factory convierte `mb_size` a bytes mediante `mb_size * 1024 * 1024`, por lo que la unidad efectiva es MiB. El handler contabiliza los bytes del texto codificado y su salto de línea.

`ChunkedSuffixResolver.getSuffix()` produce un sufijo con formato `YYYYMMDD_HHMMSS_contador`. El handler conserva el sufijo actual mientras el archivo está por debajo de `max_bytes` y solicita uno nuevo al alcanzar el umbral. Los registros consecutivos se acumulan así en el mismo archivo hasta la rotación por tamaño.

Por ejemplo, tres mensajes pequeños consecutivos permanecen en un archivo activo `.log` mientras el tamaño acumulado esté por debajo del umbral. Un registro posterior provoca la rotación cuando ese tamaño ya alcanza el límite. El contador comienza en `0001` por instancia del resolver; el timestamp y el contador no son un identificador global entre procesos.

```dotenv
LOG_CHANNEL=chunked
LOG_PATH=storage/logs/application_{suffix}.log
LOG_MB_SIZE=int:10
LOG_FILES=int:5
```

La compresión gzip se ejecuta al rotar, después de cerrar el archivo anterior. Primero prepara un archivo gzip completo en un temporal único y después reemplaza el destino, conservando un archivo comprimido existente si la compresión falla. Si termina correctamente, elimina el `.log` original. El archivo activo permanece sin comprimir; `close()` no lo comprime. Los errores de compresión y limpieza temporal se observan mediante el sistema de fallos.

En el handler, la comprobación de tamaño ocurre **antes** de escribir el siguiente registro y usa el tamaño ya acumulado. No anticipa el tamaño del nuevo mensaje: una entrada puede superar el umbral. Tampoco es un límite máximo de espacio en disco.

<a id="log-retention"></a>

## Qué conserva la retención

Los nombres `retention_hours`, `retention_days`, `retention_weeks` y `retention_months` expresan la periodicidad del canal, pero la factory los pasa directamente como `backup_count`. La limpieza conserva una **cantidad de archivos**, no compara la edad del registro con una duración.

| Canal | Campo | Predeterminado | Rango validado por la entidad |
|---|---|---|---|
| `stack` | Sin retención integrada | — | — |
| `hourly` | `retention_hours` | `24` | `1` a `168` |
| `daily` | `retention_days` | `7` | `1` a `90` |
| `weekly` | `retention_weeks` | `4` | `1` a `12` |
| `monthly` | `retention_months` | `4` | `1` a `12` |
| `chunked` | `files` | `5` | Entero mayor que `0` |

En cada rotación, la limpieza sigue este orden:

1. Busca archivos en el directorio del archivo que acaba de cerrarse.
2. Selecciona los nombres que coinciden con el template, incluyendo la variante `.gz`.
3. Los ordena por fecha de modificación (`mtime`), del más reciente al más antiguo.
4. Elimina cada archivo coincidente que excede `backup_count`; `.log` y `.log.gz` son entradas separadas, ordenadas de manera independiente.
5. El handler abre después el nuevo archivo activo.

```mermaid
flowchart TD
    A[Registro admitido por el nivel] --> B[Obtener sufijo]
    B --> C{¿Cambió el sufijo o se alcanzó max_bytes?}
    C -- No --> G[Escribir y actualizar bytes]
    C -- Sí --> D[Cerrar archivo anterior]
    D --> E[Comprimir si corresponde]
    E --> F[Conservar los backup_count archivos más recientes]
    F --> H[Abrir archivo activo]
    H --> G
```

Después de esa secuencia puede haber hasta **`backup_count + 1` archivos**: los conservados durante la limpieza y el nuevo activo. Con `daily.retention_days=7`, esto no significa borrar cada registro exactamente a los siete días. Los períodos sin tráfico no generan archivos, y modificar `mtime` o compartir el patrón con otro proceso altera qué archivos se consideran más recientes.

No se ejecuta limpieza al construir un handler sin archivo activo ni al cerrarlo. Los errores de inspección y borrado se observan mediante el sistema de fallos y se suprimen; la retención es un intento de limpieza, no una garantía estricta de espacio máximo. Las entidades rechazan retención cero: no la uses para deshabilitarla.

<a id="logger-lifecycle"></a>

## Inicio, cambio de canal y cierre

El servicio obtiene `app.config("logging")` al construirse y prepara el logger nativo al primer uso que lo necesita. Inicializa un solo canal predeterminado. Los métodos que enumeran canales consultan la configuración o la caché de handlers y no fuerzan esa inicialización.

`switchChannel(name)` cierra y retira los handlers existentes antes de crear el reemplazo. Un canal inexistente devuelve `False` antes de retirarlos; un canal presente cuya creación falla puede devolver `False` con el logger ya sin handlers. Comprueba el resultado y `getActiveChannel()` cuando el cambio sea necesario para tu operación. El cambio no modifica `logging.default`.

`reloadConfiguration()` retira los handlers, vuelve a leer la configuración de la aplicación y reconstruye el canal predeterminado. No conserva un cambio de canal anterior ni recarga `.env` o los módulos Python de configuración. La inicialización y la recarga pueden levantar `RuntimeError`.

`close()` intenta cerrar todos los handlers antes de limpiar sus referencias. Observa y suprime `OSError`, `RuntimeError` y `ValueError` ordinarios de limpieza; los fallos de entrega en cola y las excepciones inesperadas se propagan después de limpiar. Es idempotente, pero no deshabilita permanentemente el servicio: un registro posterior puede inicializarlo otra vez. El entry point HTTP/CLI realiza el cierre final después de los callbacks; conserva esa responsabilidad en el ciclo de vida existente:

```text
HTTP/CLI shutdown callbacks → final runtime owner → logger.aclose()
```

No necesitas otro callback para el apagado habitual. Registrar mensajes después del cierre final puede reabrir el logger. Consulta el [ciclo de vida](/es/application/lifecycle) para sus responsabilidades y orden de hooks.

```python
from orionis.logging.contracts.logger import ILogger
from orionis.foundation.contracts.application import IApplication


def reload_logger(app: IApplication, logger: ILogger):
    logger.reloadConfiguration()
    channel = app.config("logging.default")
    if channel:
        logger.switchChannel(channel)
    return logger.getActiveChannel(), logger.getLogger().name
```

<a id="log-concurrency"></a>

## Workers, concurrencia y errores de escritura

El servicio utiliza locks de hilo para su inicialización, cambio, recarga y cierre; el handler rotativo protege la escritura y sus cambios de archivo con otro lock. Son mecanismos dentro del proceso: no hay un lock distribuido ni coordinación de rotación entre workers o servidores.

Cada proceso mantiene sus propios contadores y descriptores. Si varios procesos usan el mismo template en un directorio compartido, pueden comprimir o eliminar archivos que otro aún utiliza. Para separar sus archivos configura una ruta identificable por instancia en el despliegue, o adopta una infraestructura externa de recolección. La sección [Configuración](/es/logging/configuration) explica cómo construir la ruta desde valores de configuración.

Con el valor predeterminado `queue_capacity=0`, la escritura, la compresión gzip y el borrado son síncronos. Una [capacidad de cola](/es/logging/configuration#logging-queue-capacity) positiva mueve ese trabajo a un hilo listener con capacidad limitada. No añade un transport de red ni coordinación de rotación entre procesos.

El handler captura `OSError` durante la emisión y lo comunica mediante `handleError(record)`, el mecanismo estándar de logging. No ofrece una confirmación persistida al devolver `None`. Otros errores, como los de un formatter personalizado, no quedan cubiertos por esa captura de `OSError`.

<a id="handler-extension"></a>

## Integrar un handler propio

`getLogger()` entrega el `logging.Logger` subyacente. Puedes configurar un handler adicional con la API estándar; coordina su ciclo de vida, porque `switchChannel()`, `reloadConfiguration()` y `close()` retiran los handlers conectados a ese logger. El servicio usa un nombre nativo compartido, `__orionis__`, dentro del proceso: construir otro `Logger` manualmente no proporciona un destino aislado.

La factory reconoce únicamente los seis nombres integrados; no hay un registro `extend` de canales en el servicio. Esta prueba nativa completa crea y cierra un handler diario aislado sin cambiar el logger compartido ni sus archivos:

```python title="tests/logging_docs/test_logging_handler.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.foundation.contracts.application import IApplication
from orionis.logging.handlers.rotating_handler_factory import RotatingHandlerFactory
from orionis.test import TestCase


class TestLoggingHandler(TestCase):
    """Verify the documented logging behavior."""

    def testOwnedHandler(self, app: IApplication) -> None:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        with TemporaryDirectory() as directory:
            handler = RotatingHandlerFactory.createHandler(
                channel_name="daily",
                channel_config={
                    "path": str(Path(directory) / "audit_{suffix}.log"),
                    "level": logging.WARNING,
                    "retention_days": 14,
                },
                app_root=str(app.path("root")),
            )
            if handler is None:
                self.fail("The daily factory must return a handler.")
            handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
            try:
                handler.handle(
                    logging.LogRecord(
                        "docs.audit",
                        logging.WARNING,
                        __file__,
                        0,
                        "event=audit-ready",
                        (),
                        None,
                    ),
                )
            finally:
                handler.close()
            files = list(Path(directory).glob("audit_*.log"))
            self.assertEqual(len(files), 1)
            self.assertIn(
                "WARNING event=audit-ready", files[0].read_text(encoding="utf-8"),
            )
```

`createHandler(channel_name: str, channel_config: dict, app_root: str) -> Handler | None` devuelve `FileHandler` para `stack`, `AdvancedRotatingFileHandler` para los otros cinco, o `None` si el nombre no está soportado. Acepta un nivel numérico; la normalización de `Level` o cadenas la realiza `Logger` antes de llamar a la factory. La factory usa el `path` recibido o `storage/logs/default.log`, y un nivel predeterminado `20`; no sustituye las validaciones de las entidades de configuración. Su `stack` difiere del inicio predeterminado del servicio: abre el archivo de forma diferida.

<a id="suffix-resolvers"></a>

## Contrato de los resolvers de sufijos

`SuffixResolver` es un contrato abstracto con dos métodos. Todas las implementaciones integradas exponen:

```text
getSuffix(dt: datetime | None = None) -> str
getNextRotationTime(current_time: datetime) -> datetime
```

| Clase | Constructor | Resultado de `getNextRotationTime()` |
|---|---|---|
| `HourlySuffixResolver` | `()` | Próximo cambio de hora local o de ocurrencia de una hora repetida. |
| `DailySuffixResolver` | `(at_time: time \| None = None)` | Próxima fecha/hora diaria configurada; si ya pasó, día siguiente. |
| `WeeklySuffixResolver` | `(at_time: time \| None = None)` | El próximo lunes a esa hora; hoy si es lunes y la hora aún no llegó, en otro caso la semana siguiente. |
| `MonthlySuffixResolver` | `(at_time: time \| None = None)` | El próximo día primero a esa hora; hoy si es primero y la hora aún no llegó, en otro caso el mes siguiente. |
| `ChunkedSuffixResolver` | `()` | Una hora transcurrida después, en la zona del resolver. La rotación por tamaño usa los bytes del archivo. |

En los tres constructores con `at_time`, `None` equivale a medianoche. Si la hora configurada cae en un salto del reloj local, el resolver avanza al siguiente límite diario, semanal o mensual que exista. Son APIs de extensión: el handler integrado consume `getSuffix()` y no programa la hora calculada por `getNextRotationTime()`.

```python title="tests/logging_docs/test_logging_suffixes.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

from datetime import UTC, datetime, time
from orionis.logging.handlers.daily_suffix_resolver import DailySuffixResolver
from orionis.logging.handlers.weekly_suffix_resolver import WeeklySuffixResolver
from orionis.test import TestCase


class TestLoggingSuffixes(TestCase):
    """Verify the documented logging behavior."""

    def testExplicitTimezone(self) -> None:
        """
        Verify the documented logging operation.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        moment = datetime(2026, 10, 23, 15, 30, tzinfo=UTC)
        daily = DailySuffixResolver(time(2, 30))
        daily.tz = UTC
        weekly = WeeklySuffixResolver()
        weekly.tz = UTC
        self.assertEqual(daily.getSuffix(moment), "2026-10-23")
        self.assertEqual(weekly.getSuffix(moment), "2026-week43")
```

```python
from datetime import datetime, time
from orionis.logging.handlers.daily_suffix_resolver import DailySuffixResolver

resolver = DailySuffixResolver(time(2, 30))
print(resolver.getNextRotationTime(datetime.now().astimezone()))
```

<a id="handler-api"></a>

## Referencia de `AdvancedRotatingFileHandler`

```text
AdvancedRotatingFileHandler(
    path_template: str,
    suffix_resolver: SuffixResolver,
    max_bytes: int | None = None,
    backup_count: int = 5,
    encoding: str = "utf-8",
    *,
    delay: bool = True,
    compress_rotated: bool = False,
    app_root: str = ".",
) -> None

emit(record: LogRecord) -> None
close() -> None
```

`path_template` y `app_root` determinan la ruta; `suffix_resolver` genera sus sufijos. `max_bytes=None` desactiva la comprobación de tamaño. `backup_count` controla la cantidad conservada al rotar. `encoding` se usa tanto para escribir como para contar bytes. `delay=True` pospone la apertura hasta la primera emisión; `False` prepara el stream en el constructor. `compress_rotated=True` comprime los archivos cerrados durante una rotación.

`emit()` formatea, añade `\n`, asegura el archivo correcto, escribe y actualiza el contador. `close()` cierra el stream bajo lock y delega el cierre base, sin comprimir ni limpiar. Al volver a abrir un archivo existente se recupera su tamaño inicial; las escrituras externas posteriores no actualizan continuamente ese contador.

Los atributos de configuración anteriores son accesibles en el handler, al igual que `stream`, `current_path`, `current_suffix` y `file_size`. Estos últimos representan el estado del archivo activo, no una API para forzar rotaciones. El handler mantiene una caché interna de rutas y no expone un método público de limpieza manual o `rotate()`.

```python
import logging
from tempfile import TemporaryDirectory
from orionis.logging.handlers.daily_suffix_resolver import DailySuffixResolver
from orionis.logging.handlers.advanced_rotating_file_handler import AdvancedRotatingFileHandler

with TemporaryDirectory() as root:
    handler = AdvancedRotatingFileHandler("events_{suffix}.log", DailySuffixResolver(), app_root=root)
    try:
        record = logging.makeLogRecord({"msg": "Export completed", "levelno": logging.INFO})
        handler.emit(record)
    finally:
        handler.close()
```

<a id="logging-async-close"></a>

## Vaciar el logging pendiente durante el apagado

`await logger.aclose()` está disponible en `ILogger` y `Logger`. Detiene la admisión a la cola, espera los registros aceptados, cierra sus handlers e informa los fallos del destino después de limpiar los recursos. `close()` sigue siendo síncrono; utiliza `aclose()` desde un event loop.

```python title="tests/logging_docs/test_logging_queue.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

import asyncio
import logging
from pathlib import Path
from queue import Full
from tempfile import TemporaryDirectory
from orionis.foundation.contracts.application import IApplication
from orionis.logging.handlers.queued import BoundedQueueHandler
from orionis.support.concurrency import complete_on_cancel
from orionis.test import TestCase


class TestLoggingQueue(TestCase):
    """Verify the documented logging behavior."""

    async def testAcceptedRecords(self, app: IApplication) -> None:
        """
        Verify the documented logging operation.

        Parameters
        ----------
        app : IApplication
            Value supplied for ``app``.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        with TemporaryDirectory() as directory:
            target = Path(directory) / "queued.log"
            sink = logging.FileHandler(target, encoding="utf-8")
            sink.setFormatter(logging.Formatter("%(message)s"))
            handler = BoundedQueueHandler(sink, capacity=4, app=app)
            accepted: list[str] = []
            rejected = 0
            try:
                for index in range(20):
                    message = f"event=queued item={index}"
                    record = logging.LogRecord(
                        "docs.queue", logging.INFO, __file__, 0, message, (), None,
                    )
                    try:
                        handler.handle(record)
                    except Full:
                        rejected += 1
                    else:
                        accepted.append(message)
            finally:
                await complete_on_cancel(asyncio.to_thread(handler.close))
            self.assertTrue(accepted)
            self.assertEqual(len(accepted) + rejected, 20)
            self.assertEqual(target.read_text(encoding="utf-8").splitlines(), accepted)
```

Esta prueba completa controla un handler temporal y comprueba los registros aceptados después de drenarlo, sin cambiar el logger de la aplicación. La cantidad rechazada depende de la planificación y no se fija de antemano. En el logging configurado, el apagado HTTP/CLI realiza la limpieza después de los callbacks, incluso si alguno falla. La cola no garantiza entrega durable después de una terminación abrupta; cancelar no puede interrumpir de forma segura una escritura nativa ya iniciada.

En modo con cola, el listener conserva los fallos de emisión de handlers estándar y los expone mediante `LoggingDeliveryError`; encolar correctamente no confirma persistencia. Gestiona la saturación o los errores del destino mediante la política de la aplicación, sin intentar registrar recursivamente el mismo fallo en la cola afectada.

Usa un registrador propio de la prueba. La aplicación administra el registrador compartido.

```python
from orionis.logging.contracts.logger import ILogger


async def finish_test(logger: ILogger):
    await logger.aclose()
```

## Ejecutar las comprobaciones documentadas

Guarda los módulos de prueba indicados dentro de la aplicación existente y ejecuta:

```shell
uv run orionis tests --start-dir tests/logging_docs --verbosity 1 --no-panel
```

Los casos usan el runner nativo y recursos temporales propios. No crean otra aplicación ni reemplazan su entorno, bootstrap o configuración de logs.
