---
title: "Referencia técnica de colas"
description: "Contratos, métodos de drivers, utilidades públicas y excepciones del sistema de colas."
editUrl: true
lastUpdated: false
---

Esta referencia complementa las guías de uso. Para enviar trabajo utiliza la [fachada o `IQueueManager`](/es/queues/manager-and-injection); los drivers son la interfaz de almacenamiento sobre la que opera el worker.

`orionis.queues` exporta únicamente `BaseJob`, `JobContext`, `JobEnvelope` y `PendingDispatch`. Importa `Queue` de `orionis.support.facades`, y `ReservedJob` / `FailedJob` de sus módulos de entidad. Las firmas de esta página son declaraciones de referencia; los [comandos de configuración](/es/queues/configuration#validar-opciones-en-la-aplicación) e [inyección](/es/queues/manager-and-injection#facade) muestran el uso completo en la aplicación.

<a id="contracts"></a>

## Mapa de contratos

| Contrato | Implementación y referencia |
| --- | --- |
| `IQueueManager` | `QueueManager`: [todos sus métodos](/es/queues/manager-and-injection#manager-construction), incluido [`migrate()`](/es/queues/manager-and-injection#manager-migrate) para preparar el almacenamiento SQL. |
| `IJob` | Cada subclase concreta de `BaseJob` implementa [`handle()`](/es/queues/jobs-and-dispatch#job-handle) y puede redefinir [`uniqueId()`](/es/queues/jobs-and-dispatch#jobs-unicos). |
| `IJobSerializer` | `JobSerializer`: [registro, estado y envelopes](/es/queues/jobs-and-dispatch#serializer). |
| `IQueueDriver` | `SyncQueueDriver`, `DatabaseQueueDriver`, `RedisQueueDriver`: API de esta página. |
| `IWorker` | `Worker`: [`run()`, `stop()` y `execute()`](/es/queues/workers#worker-construction). |
| `IFailedJobRepository` | `DatabaseFailedJobRepository`: [registro, consulta y borrado](/es/queues/failures-and-retries#failed-repository). |

Los contratos están en `orionis.queues.contracts`, en los módulos `manager`, `job`, `serializer`, `driver`, `worker` y `failed_repository`, respectivamente. Las firmas de las guías corresponden a las implementaciones. El contrato del manager anota `worker()` con `IWorker`; el concreto devuelve `Worker`. El repositorio tiene diferencias de nombre y anotación que se detallan [en su referencia](/es/queues/failures-and-retries#failed-repository).

En una prueba unitaria, pasa un trabajo cuyo manejador no requiera inyección. En producción envíalo mediante el administrador.

```python
from orionis.queues import BaseJob


async def run_unit_test(job: BaseJob):
    await job.handle()
    return job.uniqueId()
```

Ejecuta este ejemplo con el perfil SQL aislado de la guía de colas.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def run_demo(queue: IQueueManager, job: BaseJob):
    await queue.migrate()
    job_id = await queue.dispatch(job).onConnection("queues_demo").onQueue("queues_demo")
    worker = await queue.worker(connection="queues_demo", queues=("queues_demo",))
    processed = await worker.run(stop_when_empty=True, max_jobs=1)
    return job_id, processed
```

```python
from orionis.queues.worker import Worker
from orionis.queues.entities.reserved_job import ReservedJob


async def consume_one(worker: Worker, reserved: ReservedJob):
    try:
        await worker.execute(reserved, raise_errors=True)
    finally:
        worker.stop()
```

<a id="driver-construction"></a>

## Construcción de drivers

```text
SyncQueueDriver(
    app: IApplication,
    serializer: IJobSerializer,
    connection: str,
    failed_resolver: FailedResolver,
    retry_after: float = 90.0,
) -> None

DatabaseQueueDriver(connection: IConnection, table: str = "jobs") -> None

RedisQueueDriver(
    config: RedisConfig | None = None,
    *,
    client: Redis | None = None,
) -> None
```

Estas son firmas de referencia, no instrucciones de construcción para copiar como una llamada. Importa las clases desde `orionis.queues.drivers.sync`, `.database` o `.redis`. `RedisConfig` es `orionis.foundation.config.queue.Redis` y `Redis` es el cliente `redis.asyncio.Redis`. El administrador construye cada driver por ti a partir de [la configuración](/es/queues/configuration).

`SyncQueueDriver` necesita el contenedor, el serializador, el nombre de conexión y un resolver async de fallos. Database necesita una conexión SQL compartida con soporte de restricciones únicas; valida el nombre lógico de tabla y crea su esquema al necesitarlo. Redis acepta una configuración o usa sus valores predeterminados; si recibe `client`, no es propietario del cliente y no lo cierra. Un nombre lógico de tabla inválido produce `QueueConfigurationError`. Database sin restricciones únicas y Redis con un tipo de configuración o namespace inválidos producen `QueueStorageError`; las entidades de configuración también pueden lanzar `TypeError` o `ValueError`.

Las variantes difieren en durabilidad y reservas: consulta [`sync`](/es/queues/drivers-and-configuration#driver-sync), [Database](/es/queues/drivers-and-configuration#driver-database) y [Redis](/es/queues/drivers-and-configuration#driver-redis).

Pasa una conexión ORM desechable, un cliente Redis de prueba y el repositorio de fallos. La prueba es responsable del cliente Redis externo.

```python
from orionis.queues.drivers.database import DatabaseQueueDriver
from orionis.queues.drivers.redis import RedisQueueDriver
from orionis.queues.drivers.sync import SyncQueueDriver
from orionis.queues.serializer import JobSerializer


async def inspect_test_drivers(app, connection, client, failures):
    async def resolve_failures():
        return failures
    drivers = (
        DatabaseQueueDriver(connection, table="demo_jobs"),
        RedisQueueDriver(client=client),
        SyncQueueDriver(app, JobSerializer(), "sync", resolve_failures, retry_after=90),
    )
    try:
        return [type(driver).__name__ for driver in drivers]
    finally:
        for driver in drivers:
            await driver.close()
```

<a id="driver-push"></a>

## Guardar: push()

```text
async def push(self, envelope: JobEnvelope, delay: float = 0) -> str: ...
```

El valor predeterminado de `delay` es `0.0` en Sync y `0` en el contrato, Database y Redis. Acepta segundos finitos no negativos. Al guardar un mensaje nuevo, devuelve su ID. Los backends persistentes inician `attempts` en cero. El administrador registra y valida el job antes de llamar a `push()`.

Sync espera un único intento y rechaza demoras distintas de cero con `QueueDispatchError`. Los errores de `handle()` pueden propagarse. Database y Redis serializan el envelope y almacenan su disponibilidad. Redis traduce errores del cliente a `QueueStorageError`. Database puede propagar excepciones de su conexión SQL.

Para [evitar jobs duplicados](/es/queues/jobs-and-dispatch#jobs-unicos) usa `await Queue.dispatch(job, unique_id=record_id)`. El administrador calcula `JobEnvelope.unique_key` con SHA-256 a partir de la conexión, la cola, la clase y el identificador con su tipo. Reutilizar el UUID de un [envelope](/es/queues/jobs-and-dispatch#job-envelope) puede provocar un error de almacenamiento.

Database y Redis comprueban la clave y encolan el mensaje en una operación atómica. Si la clave ya tiene dueño, `push()` devuelve el ID del job activo sin sustituir el mensaje ni reprogramarlo. Sync solo evita ejecuciones simultáneas en la misma instancia del driver cuando se mantiene la clave durante la ejecución.

Usa una conexión y un canal exclusivos de prueba. Confirma las reservas solo tras procesarlas con éxito. Vaciar el canal elimina todos los trabajos pendientes.

```python
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues import JobEnvelope


async def submit_envelope(driver: IQueueDriver, envelope: JobEnvelope):
    return await driver.push(envelope, delay=5)
```

<a id="driver-reserve"></a>

## Reservar: reserve()

```text
async def reserve(
    self, queues: tuple[str, ...], retry_after: float,
) -> ReservedJob | None: ...
```

Examina canales en orden de prioridad y devuelve una reserva del primer mensaje elegible, o `None`. El argumento `retry_after` define la duración predeterminada de la reserva en segundos positivos. Si el mensaje incluye `JobEnvelope.retry_after`, el driver usa ese valor para el job. Database utiliza una actualización condicional y Redis scripts Lua; la reserva incluye un token nuevo y aumenta `attempts`. Mensajes demorados o con una reserva vigente no son elegibles. Sync siempre devuelve `None`.

Con `unique_until_processing=True`, la primera reserva libera la clave de inmediato. Puede entrar otro job con la misma clave antes de que termine `handle()`.

Database rechaza reservar dentro de una transacción activa de la conexión en el contexto actual: necesita publicar inmediatamente la reserva. No mantiene un bloqueo SQL durante todo `handle()`. No existe renovación automática del plazo. La [reserva](/es/queues/workers#reserved-job) describe todos sus campos y el [worker](/es/queues/workers) administra su ejecución.

```python
from orionis.queues.contracts.driver import IQueueDriver


async def reserve_demo(driver: IQueueDriver):
    return await driver.reserve(("queues_demo",), retry_after=90)
```

<a id="driver-release"></a>

## Liberar: release()

```text
async def release(self, reserved: ReservedJob, delay: float = 0) -> bool: ...
```

Sync declara `delay=0.0`; el contrato y los drivers persistentes, `delay=0`. Una liberación conserva el mensaje y los intentos, elimina la reserva y establece una nueva disponibilidad. Devuelve `True` únicamente si el token aún pertenece a una reserva vigente; un token antiguo o plazo vencido devuelve `False`. Los segundos deben ser finitos y no negativos. Sync lanza `QueueDispatchError` porque no puede devolver un mensaje a una cola persistente.

La unicidad de ciclo completo se mantiene al liberar el job, al vencer una reserva y durante los reintentos. Si la clave se liberó en la primera reserva, reintentar el mensaje no vuelve a adquirirla.

Desde un job utiliza [`JobContext.release()`](/es/queues/failures-and-retries#job-context-release), que actualiza también el estado del intento; hacerlo directamente sobre el driver no marca el contexto como finalizado.

```python
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues.entities.reserved_job import ReservedJob


async def defer_demo(driver: IQueueDriver, reserved: ReservedJob):
    return await driver.release(reserved, delay=30)
```

<a id="driver-delete"></a>

## Confirmar: delete()

```text
async def delete(self, reserved: ReservedJob) -> bool: ...
```

Database y Redis eliminan únicamente el mensaje cuya reserva sigue vigente y coincide con el token. Al eliminarlo, liberan la clave de unicidad solo si aún le pertenece. Devuelven `False` si el job fue recuperado por otro consumidor, borrado o venció. Sync devuelve `True`. No revierte un efecto externo que ya haya ocurrido en `handle()`.

En ejecución normal el worker confirma automáticamente un job correcto. Dentro de `handle()` utiliza [`JobContext.delete()`](/es/queues/failures-and-retries#job-context-delete) para mantener coordinado su estado.

```python
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues.entities.reserved_job import ReservedJob


async def acknowledge(driver: IQueueDriver, reserved: ReservedJob):
    return await driver.delete(reserved)
```

<a id="driver-size"></a>

## Contar: size()

```text
async def size(self, queue: str) -> int: ...
```

Cuenta todos los mensajes del canal, incluidos demorados y reservados. Database crea el esquema si hace falta y consulta la tabla; Redis cuenta el hash de payloads. No es una consulta únicamente de mensajes listos ni garantiza un valor estable mientras otros procesos trabajan. Sync devuelve cero.

```python
from orionis.queues.contracts.driver import IQueueDriver


async def pending_count(driver: IQueueDriver):
    return await driver.size("queues_demo")
```

<a id="driver-clear"></a>

## Vaciar: clear()

```text
async def clear(self, queue: str) -> int: ...
```

Elimina los mensajes listos, demorados y **con reservas activas** del canal, junto con sus claves de unicidad. Devuelve el número de mensajes eliminados. El código que ya se ejecuta puede completar un efecto externo y fallar después al confirmar. Los registros de fallos se conservan. Sync devuelve cero.

Los nombres de canal deben ser válidos. En Redis las operaciones de modificación utilizan scripts y traducen fallos de almacenamiento; en Database pueden propagarse los errores SQL. El [comando `queue:clear`](/es/queues/workers#command-clear) permite hacer esta operación desde consola.

Usa una conexión y un canal exclusivos de prueba. Confirma las reservas solo tras procesarlas con éxito. Vaciar el canal elimina todos los trabajos pendientes.

```python
from orionis.queues.contracts.driver import IQueueDriver


async def clear_fixture(driver: IQueueDriver):
    return await driver.clear("queues_demo")
```

<a id="driver-close"></a>

## Cerrar: close()

```text
async def close(self) -> None: ...
```

Sync solicita la parada de su worker interno. Database reinicia su indicador de esquema preparado, conservando la conexión SQL compartida. Redis cierra su cliente únicamente si lo creó el propio driver. Ninguno elimina mensajes como parte del cierre. Normalmente el administrador realiza esta operación al apagarse la aplicación.

```python
from orionis.queues.contracts.driver import IQueueDriver


async def close_owned_driver(driver: IQueueDriver):
    await driver.close()
```

<a id="eligible-clauses"></a>

## Predicados de elegibilidad SQL

```text
def eligible_clauses(queue: str, now: float) -> list[WhereClause]: ...
```

Esta función de `orionis.queues.drivers.database` construye los filtros para el canal, `available_at <= now` y reserva ausente o vencida. Devuelve objetos de planificación del ORM; no ejecuta SQL, no adquiere una reserva ni valida por sí sola los argumentos. Es una utilidad para construir el plan que utiliza Database, no un filtro que debas agregar a tus tablas de negocio.

```python
from orionis.queues.drivers.database import eligible_clauses
from orionis.queues.functions import current_time

conditions = eligible_clauses("queues_demo", current_time())
print(len(conditions))
```

## Esquemas y entidades

Las funciones públicas [`validate_table_name()`, `build_jobs_table()`, `build_unique_jobs_table()` y `build_failed_jobs_table()`](/es/queues/drivers-and-configuration#schema-functions) exponen la validación y los esquemas utilizados por los repositorios. Consulta sus columnas, índices y firmas en esa guía.

Los contratos de datos son [`JobEnvelope`](/es/queues/jobs-and-dispatch#job-envelope), [`ReservedJob`](/es/queues/workers#reserved-job) y [`FailedJob`](/es/queues/failures-and-retries#failed-job). No intercambies el ID de un fallo con el ID de su job ni construyas una reserva inventando un token.

```python
from orionis.queues.schema import (
    validate_table_name, build_jobs_table, build_unique_jobs_table, build_failed_jobs_table,
)

table = "demo_jobs"
validate_table_name(table)
schemas = (
    build_jobs_table(table),
    build_unique_jobs_table("demo_unique_jobs"),
    build_failed_jobs_table("demo_failed_jobs"),
)
print(len(schemas))
```

<a id="helper-validate-name"></a>

## Validar nombres

```text
def validate_name(value: str, label: str) -> str: ...
```

De `orionis.queues.functions`. Acepta un nombre ASCII de 1 a 128 caracteres, que empieza por letra o dígito y continúa con letras, dígitos, `_`, `.` o `-`. Conserva mayúsculas y no recorta espacios. `label` identifica el campo en el error; un valor inválido produce `QueueConfigurationError`.

```python
from orionis.queues.functions import validate_name

channel = validate_name("reports", "queue")
print(channel)
```

<a id="helper-validate-seconds"></a>

## Validar segundos

```text
def validate_seconds(value: float, label: str, *, positive: bool = False) -> float: ...
```

Acepta `int` o `float` finitos, excluye `bool` y devuelve `float`. Por defecto permite cero; con `positive=True` exige un valor mayor que cero. No acepta cadenas numéricas. Los valores inválidos producen `QueueConfigurationError`.

```python
from orionis.queues.functions import validate_seconds

lease = validate_seconds(90, "retry_after", positive=True)
print(lease)
```

<a id="helper-current-time"></a>

## Obtener tiempo epoch

```text
def current_time() -> float: ...
```

Utiliza `DateTime.now().timestamp()` de la aplicación y devuelve segundos epoch. Se usa para disponibilidad, vencimientos y políticas de reintento; no es un reloj monotónico ni una duración. Ejecútalo con los servicios del framework inicializados.

```python
from orionis.queues.functions import current_time
from orionis.support.facades.datetime import DateTime

deadline = current_time() + 300
print(deadline - DateTime.now().timestamp())
```

<a id="queue-types"></a>

## Tipos de callbacks

| Tipo público | Firma y función |
| --- | --- |
| `orionis.queues.types.DispatchCallback` | `Callable[[BaseJob, str \| None, str \| None, float], Awaitable[str]]` para `(job, connection, queue, delay)` sin opciones de tiempo ni de unicidad por envío. |
| `orionis.queues.types.TimedDispatchCallback` | Protocolo para el mismo callback con `**timing: Unpack[DispatchTiming]`. [`PendingDispatch`](/es/queues/jobs-and-dispatch#pending-construction) pasa únicamente las opciones definidas en ese envío. |
| `orionis.queues.types.DispatchTiming` | `TypedDict` con claves opcionales `timeout: float`, `retry_after: float`, `backoff: tuple[float, ...]`, `unique: bool`, `unique_id: str \| int` y `unique_until_processing: bool`. |
| `orionis.queues.context.FailureCallback` | `Callable[[ReservedJob, Exception], Awaitable[bool]]`: registra el fallo y finaliza una reserva. |
| `orionis.queues.worker.FailedResolver` | `Callable[[], Awaitable[IFailedJobRepository]]`: obtiene el repositorio de fallos cuando se necesita. |

El administrador y el worker construyen estos callbacks en el uso normal. Si construyes `PendingDispatch`, `JobContext` o un driver manualmente, respeta tanto la firma como el significado de su resultado; un callback que devuelve `True` sin guardar el fallo y finalizar la reserva rompe el contrato del worker.

<a id="exceptions"></a>

## Excepciones públicas

Todas se importan de `orionis.queues.exceptions` y derivan de `QueueError`, que extiende `RuntimeError`:

| Excepción | Cuándo es relevante |
| --- | --- |
| `QueueError` | Captura común de errores propios del subsistema. |
| `QueueConfigurationError` | Destino, nombres, tiempos, opciones de unicidad o configuración de runtime inválidos. |
| `QueuePayloadError` | Estado o envelope inválido, tipo no permitido o tamaño excesivo. |
| `UnknownJobError` | Identidad no registrada; extiende `QueuePayloadError`. |
| `QueueStorageError` | Fallos de operaciones de almacenamiento que el driver envuelve. |
| `QueueLeaseError` | El contexto ya finalizó o no puede completar una transición con una reserva válida. |
| `QueueDispatchError` | Operación pendiente ya iniciada o función incompatible con Sync. |
| `QueueRetryError` | Reintento bloqueado por la política, un plazo vencido, un registro de fallo inexistente u otro job activo con la misma clave. |

No todos los errores externos se convierten a `QueueError`: también pueden propagarse excepciones SQL, de validación y del propio job. El [flujo de excepciones y reintentos](/es/queues/failures-and-retries) distingue estos casos.

<a id="provider"></a>

## Proveedor nativo

```text
def register(self) -> None: ...
async def boot(self) -> None: ...
```

Estos métodos de `orionis.queues.provider.QueueProvider` registran `IQueueManager` y `IJobSerializer` como singletons. Durante `boot()` descubre jobs, registra el cierre del manager en `Lifespan.SHUTDOWN` y fija la fachada. Un módulo de job inválido puede impedir el arranque; no se oculta para dejar que el consumidor intente importar código arbitrario del mensaje.

En una prueba con una aplicación nueva, ejecuta el proveedor antes de resolver el servicio. Omite este paso en el arranque normal.

```python
from orionis.queues.provider import QueueProvider


async def install_for_test(app):
    provider = QueueProvider(app)
    provider.register()
    await provider.boot()
```

<a id="facade-accessor"></a>

## Accesor de la fachada

```text
@classmethod
def getFacadeAccessor(cls) -> type[IQueueManager]: ...
```

`Queue.getFacadeAccessor()` devuelve `IQueueManager`. Es el enlace entre la fachada y el contenedor; para enviar utiliza los métodos del servicio. Importa `Queue` desde `orionis.support.facades`.

Un adaptador propio debe implementar todo `IQueueDriver` y conservar codificación de sobres, tokens, verificación de reservas activas, expiración y contadores. También debe respetar la adquisición atómica de claves de unicidad y su liberación según la política del job. El `QueueManager` incluido reconoce únicamente `sync`, `database` y `redis`; no ofrece un registro `extend`. Para sustituir el manager, registra una implementación de `IQueueManager` mediante el provider del proyecto e implementa todos sus métodos abstractos, incluidos `migrate()` y `close()`. Un nombre de driver o campo extra de configuración no lo registra.

```python
from orionis.support.facades import Queue
from orionis.queues.contracts.manager import IQueueManager

assert Queue.getFacadeAccessor() is IQueueManager
```
