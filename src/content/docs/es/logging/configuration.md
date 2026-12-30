---
title: "Canales y configuración de logs"
description: "Referencia completa de config/logging.py: seis canales, niveles, rutas, variables de entorno y validación de las entidades de configuración."
editUrl: true
lastUpdated: false
---

Trabaja dentro de tu **aplicación Orionis existente**, con su entorno, proveedores y bootstrap actuales. Ejecuta los comandos desde su raíz y añade los archivos de ejemplo solo si sus nombres están disponibles. No necesitas otra aplicación ni controlar un loop manualmente.

`config/logging.py` define `BootstrapLogging`, una dataclass inmutable que hereda de `Logging`. Selecciona el canal predeterminado y configura los seis canales incorporados. El servicio obtiene la configuración resuelta de `app.config("logging")`; no consulta `.env` por cada mensaje.

<a id="logging-configuration"></a>
## Configuración general

Importa las entidades desde su módulo público:

```text
from orionis.foundation.config.logging import (
    Channels, Chunked, Daily, Hourly, Level, Logging,
    Monthly, Stack, Weekly,
)
```

| Entidad y campo | Tipo y predeterminado | Comportamiento |
|---|---|---|
| `Logging.default` | `str`; `LOG_CHANNEL`, o `"stack"`. | Canal seleccionado al inicializar el logger. Solo acepta los seis nombres exactos de la tabla siguiente. |
| `Logging.channels` | `Channels \| dict`; nueva entidad `Channels()`. | Un diccionario se convierte en `Channels(**valor)` y valida sus entradas. |
| `Logging.queue_capacity` | `int`; `LOG_QUEUE_CAPACITY`, o `0`. | Registros pendientes por handler; cero conserva la entrega síncrona. |
| `BootstrapLogging.default` | `str`; mismo valor de entorno. | El archivo del proyecto hace explícita la selección del canal. |
| `BootstrapLogging.channels` | `Channels \| dict`; fábrica con las seis entidades. | Expone las lecturas de entorno y las condiciones que puedes personalizar en este archivo. |

`default=" DAILY "`, `default="Daily"` y un nombre desconocido producen `ValueError`: el nombre no se recorta ni se normaliza. Un valor de `channels` que no sea `Channels` o `dict` produce `TypeError`.

<a id="logging-queue-capacity"></a>

## Habilitar logging en segundo plano con capacidad limitada

`Logging.queue_capacity: int` limita los registros pendientes **por handler**. El valor predeterminado `0` conserva la entrega síncrona. Define un valor positivo en la configuración o mediante `app.withConfigLogging(queue_capacity=1024)` sobre la instancia existente del bootstrap antes de llamar a `app.create()`:

```dotenv
LOG_QUEUE_CAPACITY=int:1024
```

La entidad `Logging` del framework y el `BootstrapLogging` editable actual leen esta variable. Las clases existentes que heredan el campo reciben ese comportamiento; si tu aplicación reemplaza el campo o construye diccionarios de configuración, incluye el valor allí. Un número negativo, booleano o valor no entero produce `ValueError`.

La cola mueve la escritura, rotación y compresión a un hilo listener. La saturación produce `queue.Full` en cualquier severidad, incluido `CRITICAL`; no descarta mensajes silenciosamente ni cambia a escritura bloqueante. Los fallos del destino se exponen mediante `LoggingDeliveryError`, de `orionis.logging.handlers.queued`, en una emisión, flush o cierre posterior. Consulta [apagado y propiedad de recursos](/es/logging/rotation-and-lifecycle#logging-async-close).

Integra estas opciones en el arranque existente. Conserva los demás registros y la única llamada final que crea la aplicación.

```python
from orionis.foundation.contracts.application import IApplication



def configure(app: IApplication):
    app.withConfigLogging(queue_capacity=1024)
    return app.create()
```

<a id="logging-channels"></a>
## Los seis canales disponibles

Cada campo de `Channels` acepta su entidad correspondiente o un `dict`, convertido al construir la configuración. Todos se crean y validan, aunque solo uno esté activo. No admiten `None`; una entrada desconocida como `audit` produce `TypeError` al construir `Channels`.

| Campo de `Channels` | Entidad | Ruta predeterminada | Política incorporada |
|---|---|---|---|
| `stack` | `Stack` | `storage/logs/stack.log` | Un único archivo sin rotación. El nombre no representa una combinación de canales. |
| `hourly` | `Hourly` | `storage/logs/hourly_{suffix}.log` | Sufijo por hora. |
| `daily` | `Daily` | `storage/logs/daily_{suffix}.log` | Sufijo por fecha. |
| `weekly` | `Weekly` | `storage/logs/weekly_{suffix}.log` | Sufijo por semana ISO. |
| `monthly` | `Monthly` | `storage/logs/monthly_{suffix}.log` | Sufijo por año y mes. |
| `chunked` | `Chunked` | `storage/logs/chunked_{suffix}.log` | Sufijo con fecha y contador, compresión gzip de los archivos cerrados. |

Los nombres seleccionan implementaciones concretas; no hay un campo `driver` ni un registro `extend` de canales en estas entidades. El sistema incluido escribe archivos UTF-8 y no necesita instalar extras de Orionis. No incluye canales SMTP, Redis, servicios remotos ni salida JSON como opciones de esta configuración.

Para escribir y consultar el canal activo, consulta [fachada e inyección del logger](/es/logging/writing-logs). El servicio mantiene **un canal activo**; declarar seis configuraciones no envía cada mensaje a seis archivos.

```python
from orionis.logging.contracts.logger import ILogger
from orionis.foundation.contracts.application import IApplication


def select_channel(app: IApplication, logger: ILogger):
    name = app.config("logging.default")
    if name and logger.switchChannel(name):
        logger.info("Logging channel ready")
    return logger.getActiveChannel()
```

<a id="logging-levels"></a>
## Nivel de cada canal

Las seis entidades exponen `level: int | str | Level`. Todas leen `LOG_LEVEL`, con `Level.INFO` como valor predeterminado, y almacenan el nivel como entero después de validarlo.

| Miembro de `Level` | Valor | Cuándo utilizarlo |
|---|---|---|
| `DEBUG` | `10` | Detalles de diagnóstico durante una investigación. |
| `INFO` | `20` | Eventos esperados, como la finalización de una importación. |
| `WARNING` | `30` | Condiciones inesperadas que permiten continuar. |
| `ERROR` | `40` | Una operación no pudo completarse. |
| `CRITICAL` | `50` | Fallos graves que comprometen la continuidad del servicio. |

El nivel configura el umbral del handler: `WARNING` admite `WARNING`, `ERROR` y `CRITICAL`. No cambia la severidad de un mensaje enviado con `info()`.

```python title="tests/logging_docs/test_logging_levels.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

from orionis.foundation.config.logging import Daily, Level
from orionis.test import TestCase


class TestLoggingLevels(TestCase):
    """Verify the documented logging behavior."""

    def testNormalizedLevels(self) -> None:
        """
        Verify the documented logging operation.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        self.assertEqual(Daily(level=Level.WARNING).level, 30)
        self.assertEqual(Daily(level=" warning ").level, 30)
        self.assertEqual(Daily(level=30).level, 30)
```

Los nombres de nivel sí se recortan y convierten a mayúsculas. Solo se aceptan los cinco nombres o valores anteriores: `"WARN"`, `"FATAL"`, `"30"`, `0` y `25` producen `ValueError`; `True`, `None` y un `float` producen `TypeError`. No hay niveles `notice`, `alert` ni `emergency` en `Level`.

<a id="logging-paths"></a>
## Ubicación y validación de las rutas

Todas las entidades tienen `path: str`. Debe ser una cadena no vacía que termine exactamente en `.log`; `.LOG`, una ruta con espacios al final o una ruta de directorio no cumplen la validación. No se recorta ni transforma la cadena. Las entidades rotativas exigen además el marcador literal `{suffix}`; en `Stack` no es obligatorio.

```python title="tests/logging_docs/test_logging_paths.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

from orionis.foundation.config.logging import Daily, Stack
from orionis.test import TestCase


class TestLoggingPaths(TestCase):
    """Verify the documented logging behavior."""

    def testValidatedPaths(self) -> None:
        """
        Verify the documented logging operation.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        single = Stack(path="storage/logs/application.log")
        daily = Daily(path="storage/logs/application_{suffix}.log")
        self.assertTrue(single.path.endswith(".log"))
        self.assertIn("{suffix}", daily.path)
        with self.assertRaises(ValueError):
            Daily(path="storage/logs/missing_placeholder.log")
```

Usa rutas relativas a la raíz del proyecto para una configuración consistente. Los handlers crean los directorios padre al preparar su archivo, no durante la validación de `path`. La creación del directorio no implica que el proceso tenga permisos para escribir todos los archivos posteriores.

Todos los canales incluidos conservan las rutas absolutas configuradas. Las relativas se anclan a la raíz de la aplicación, tanto en la inicialización de `stack` como al cambiar de canal. Elige una ubicación controlada por la aplicación y escribible por el proceso servidor.

El directorio habitual es `storage/logs`, pero no se obtiene del disco predeterminado de `Storage`. El logger escribe directamente en el sistema de archivos mediante el `path` de su canal. Consulta [ubicación, nombres y concurrencia](/es/logging/rotation-and-lifecycle#log-files) para el alcance de estos archivos entre procesos.

<a id="logging-retention-options"></a>
## Opciones de retención y rotación

Además de `path` y `level`, estas entidades exponen los siguientes campos:

| Entidad y campo | Tipo y predeterminado | Valores admitidos |
|---|---|---|
| `Hourly.retention_hours` | `int`; `24`. | De `1` a `168`. |
| `Daily.retention_days` | `int`; `7`. | De `1` a `90`. |
| `Daily.at` | `datetime.time \| str`; `time(0, 0, 0)`. | Una hora Python o una cadena aceptada por `time.fromisoformat()`, por ejemplo `"00:00:00"`. Se almacena como `time`. |
| `Weekly.retention_weeks` | `int`; `4`. | De `1` a `12`. |
| `Monthly.retention_months` | `int`; `4`. | De `1` a `12`. |
| `Chunked.mb_size` | `int`; `10`. | De `1` a `1000`; la factory calcula `mb_size * 1024 * 1024` bytes. |
| `Chunked.files` | `int`; `5`. | Mayor o igual que `1`, sin máximo adicional en la entidad. |

Los campos numéricos no aceptan booleanos ni cadenas numéricas. Tipos incorrectos producen `TypeError` y valores fuera del intervalo producen `ValueError`. En `Hourly`, un entero negativo produce `TypeError`; cero o un entero superior a `168`, `ValueError`. Una cadena de hora inválida produce `ValueError`; otro tipo de `at`, `TypeError`.

**Los nombres `retention_hours`, `retention_days`, `retention_weeks` y `retention_months` no implementan una caducidad por edad.** La factory entrega su valor como `backup_count`: el handler cuenta archivos coincidentes, los ordena por modificación y limpia al rotar. No existe una tarea que elimine cada archivo al cumplir ese número de horas, días, semanas o meses.

`Daily.at` se entrega al resolver para calcular la próxima hora; el handler integrado rota por cambio del sufijo de fecha. `Chunked.mb_size` acumula registros hasta alcanzar el umbral y después rota antes de escribir el siguiente registro. Consulta [rotación y retención](/es/logging/rotation-and-lifecycle#time-rotation) para conocer los límites exactos.

`Stack` no tiene campos de rotación ni retención. `Weekly` y `Monthly` no exponen un campo `at` en sus entidades, aunque la factory de bajo nivel pueda leer una clave con ese nombre de un diccionario.

```python
from datetime import time
from orionis.foundation.config.logging import Daily

rotation = Daily(at=time(2, 30))
print(rotation.at)
```

<a id="logging-environment"></a>
## Variables del archivo del proyecto

Estas son todas las lecturas de entorno de `config/logging.py`:

| Variable | Predeterminado | Alcance real |
|---|---|---|
| `LOG_CHANNEL` | `stack` | Selecciona `Logging.default` y determina qué entidad recibe `LOG_PATH` y `LOG_RETENTION`. |
| `LOG_QUEUE_CAPACITY` | `0` | Habilita una cola limitada en segundo plano por handler cuando es positivo. |
| `LOG_LEVEL` | `INFO` | Nivel inicial de **los seis canales**, incluidos los inactivos. |
| `LOG_PATH` | Ruta de la tabla de canales. | Sustituye solo la ruta del canal indicado por `LOG_CHANNEL`. |
| `LOG_RETENTION` | `24`, `7`, `4` o `4`. | Sustituye solo `retention_hours`, `retention_days`, `retention_weeks` o `retention_months` del canal de tiempo seleccionado. No configura `stack` ni `chunked`. |
| `LOG_ROTATION_TIME` | `00:00:00`. | Configura `Daily.at`, aunque el canal activo sea otro. |
| `LOG_MB_SIZE` | `10`. | Configura `Chunked.mb_size`, aunque el canal activo sea otro. |
| `LOG_FILES` | `5`. | Configura `Chunked.files`, aunque el canal activo sea otro. |

Por ejemplo, este `.env` selecciona `daily` y modifica únicamente su ruta y su contador de retención:

```dotenv
LOG_CHANNEL=daily
LOG_LEVEL=INFO
LOG_PATH=storage/logs/application_{suffix}.log
LOG_RETENTION=int:14
```

`hourly`, `weekly`, `monthly` y `chunked` conservan sus rutas estándar; `stack` conserva `storage/logs/stack.log`. Si después cambias de canal en runtime mediante `switchChannel("hourly")`, se utiliza la configuración ya resuelta de `hourly`; no se vuelven a aplicar a ese canal las variables compartidas.

Para seleccionar `chunked`, la configuración correspondiente sería:

```dotenv
LOG_CHANNEL=chunked
LOG_LEVEL=WARNING
LOG_PATH=storage/logs/worker_{suffix}.log
LOG_MB_SIZE=int:20
LOG_FILES=int:8
```

Estos valores configuran los campos de `Chunked`; su comportamiento de rotación por registro sigue siendo el descrito anteriormente. `LOG_RETENTION` no modifica `files`.

Mantén las lecturas de [Entorno](/es/environment) en configuración para compartir el mismo estado resuelto con el resto de la aplicación. En controladores, comandos y servicios, utiliza la configuración de la aplicación o el logger inyectado. Un valor inválido de un canal inactivo también puede impedir construir `Channels`: por ejemplo, `LOG_FILES=int:0` es inválido incluso con `LOG_CHANNEL=stack`.

<a id="logging-custom-configuration"></a>
## Configurar cada canal de forma independiente

Puedes editar `config/logging.py` para dar a cada canal una ruta, nivel y política propios. Este módulo completo muestra todos los campos con variables de entorno independientes. Integra los cambios sin descartar tus personalizaciones. Los nombres adicionales `LOG_STACK_*`, `LOG_HOURLY_*`, `LOG_DAILY_*`, `LOG_WEEKLY_*`, `LOG_MONTHLY_*` y `LOG_CHUNKED_*` son personalizaciones de la aplicación introducidas aquí; no son variables adicionales del core:

```python title="config/logging.py"
"""Exercise logging through the existing application runtime."""

from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.logging import (
    Channels,
    Chunked,
    Daily,
    Hourly,
    Level,
    Logging,
    Monthly,
    Stack,
    Weekly,
)


@dataclass(frozen=True, kw_only=True)
class BootstrapLogging(Logging):
    """Configure independent channel defaults and environment overrides."""

    queue_capacity: int = field(
        default_factory=lambda: Env.get("LOG_QUEUE_CAPACITY", 0),
    )
    default: str = field(default_factory=lambda: Env.get("LOG_CHANNEL", "daily"))
    channels: Channels | dict = field(
        default_factory=lambda: Channels(
            stack=Stack(
                path=Env.get("LOG_STACK_PATH", "storage/logs/application.log"),
                level=Env.get("LOG_STACK_LEVEL", Env.get("LOG_LEVEL", Level.WARNING)),
            ),
            hourly=Hourly(
                path=Env.get("LOG_HOURLY_PATH", "storage/logs/hourly_{suffix}.log"),
                level=Env.get("LOG_HOURLY_LEVEL", Env.get("LOG_LEVEL", Level.DEBUG)),
                retention_hours=Env.get("LOG_HOURLY_RETENTION", 48),
            ),
            daily=Daily(
                path=Env.get("LOG_DAILY_PATH", "storage/logs/daily_{suffix}.log"),
                level=Env.get("LOG_DAILY_LEVEL", Env.get("LOG_LEVEL", Level.INFO)),
                retention_days=Env.get("LOG_DAILY_RETENTION", 14),
                at=Env.get("LOG_ROTATION_TIME", "00:00:00"),
            ),
            weekly=Weekly(
                path=Env.get("LOG_WEEKLY_PATH", "storage/logs/weekly_{suffix}.log"),
                level=Env.get("LOG_WEEKLY_LEVEL", Env.get("LOG_LEVEL", Level.INFO)),
                retention_weeks=Env.get("LOG_WEEKLY_RETENTION", 8),
            ),
            monthly=Monthly(
                path=Env.get("LOG_MONTHLY_PATH", "storage/logs/monthly_{suffix}.log"),
                level=Env.get("LOG_MONTHLY_LEVEL", Env.get("LOG_LEVEL", Level.WARNING)),
                retention_months=Env.get("LOG_MONTHLY_RETENTION", 6),
            ),
            chunked=Chunked(
                path=Env.get("LOG_CHUNKED_PATH", "storage/logs/chunked_{suffix}.log"),
                level=Env.get("LOG_CHUNKED_LEVEL", Env.get("LOG_LEVEL", Level.ERROR)),
                mb_size=Env.get("LOG_MB_SIZE", 20),
                files=Env.get("LOG_FILES", 8),
            ),
        ),
    )
```

También puedes usar diccionarios para las mismas entidades:

```python title="tests/logging_docs/test_logging_entities.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

from orionis.foundation.config.logging import Logging
from orionis.test import TestCase


class TestLoggingEntities(TestCase):
    """Verify the documented logging behavior."""

    def testDictionaryConversion(self) -> None:
        """
        Verify the documented logging operation.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        settings = Logging(
            default="daily",
            channels={
                "daily": {
                    "path": "storage/logs/application_{suffix}.log",
                    "level": "INFO",
                    "retention_days": 14,
                    "at": "00:00:00",
                },
            },
        )
        self.assertEqual(settings.channels.daily.level, 20)
        self.assertEqual(settings.channels.hourly.retention_hours, 24)
```

Los cinco campos omitidos de `Channels` construyen sus entidades predeterminadas. No se desactivan. Una clave no admitida por una entidad, como `daily={"files": 8}`, produce `TypeError`.

Las entidades son inmutables: realiza estos cambios antes de crear la aplicación. Si necesitas modificar la configuración resuelta de una aplicación ya iniciada, revisa [recarga y selección del canal](/es/logging/rotation-and-lifecycle#logger-lifecycle); cambiar `.env` o el archivo Python no reconfigura por sí solo los handlers existentes.

<a id="logging-validators"></a>
## Validadores públicos de configuración

Las entidades aplican estos validadores automáticamente. También están disponibles para validar configuraciones propias:

```python title="tests/logging_docs/test_logging_validators.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Exercise logging through the existing application runtime."""

from orionis.foundation.config.logging.validators import IsValidLevel, IsValidPath
from orionis.test import TestCase


class TestLoggingValidators(TestCase):
    """Verify the documented logging behavior."""

    def testValidConfigurationValues(self) -> None:
        """
        Verify the documented logging operation.

        Returns
        -------
        None
            Complete the operation and return its documented result.
        """
        self.assertIsNone(IsValidLevel(" info "))
        self.assertEqual(IsValidLevel.normalize(" info "), 20)
        self.assertIsNone(IsValidPath("storage/logs/application.log"))
        self.assertIsNone(
            IsValidPath("storage/logs/application_{suffix}.log", suffix=True),
        )
```

`IsValidLevel(value: Level | int | str) -> None` valida sin devolver el entero; `IsValidLevel.normalize(value: Level | int | str) -> int` valida y devuelve el nivel numérico. Ambos comparten los tipos, nombres y errores de [niveles](#logging-levels).

`IsValidPath(value: str, *, suffix: bool = False) -> None` comprueba la cadena, el marcador cuando se exige y la terminación `.log`. No crea archivos, no comprueba permisos y no restringe la ruta a `storage/logs`. Un tipo incorrecto produce `TypeError`; una cadena vacía, un marcador ausente o una terminación incorrecta producen `ValueError`.

## Ejecutar las comprobaciones documentadas

Guarda los módulos de prueba indicados dentro de la aplicación existente y ejecuta:

```shell
uv run orionis tests --start-dir tests/logging_docs --verbosity 1 --no-panel
```

Los casos usan el runner nativo y recursos temporales propios. No crean otra aplicación ni reemplazan su entorno, bootstrap o configuración de logs.
