---
title: "Fachada e inyección de Queue"
description: "API completa del administrador de colas, fachada Queue, inyección de dependencias y ciclo de vida."
editUrl: true
lastUpdated: false
---

<a id="facade"></a>

## Un servicio, dos formas de acceso

Importa la fachada mediante `from orionis.support.facades import Queue`, o inyecta el contrato mediante `from orionis.queues.contracts.manager import IQueueManager`.

`Queue` delega en el singleton `IQueueManager`. El proveedor nativo lo registra junto con `IJobSerializer`, descubre las clases de jobs en la ruta configurada `app_jobs` (normalmente `app/jobs`) durante el arranque y fija la fachada antes de utilizarla. No necesitas registrar otro proveedor para el uso habitual. Este arranque no inicia workers ni abre todas las conexiones: cada driver y el repositorio de fallos se resuelven cuando se solicitan.

Los ejemplos se ejecutan dentro de un controlador, comando u otro componente async de una aplicación arrancada. `dispatch()` construye un objeto pendiente; **el envío ocurre al esperarlo con `await`**. Consulta [el ejemplo completo de aplicación](/es/queues#queues-demo).

## Inyección por constructor y por método

Pide `IQueueManager` en el constructor de un servicio o en el método que ejecuta el contenedor. Con el [perfil SQL de ejemplo](/es/queues#queues-demo) y la clase [`QueuesDemoJob`](/es/queues/jobs-and-dispatch), pasa ese administrador y el UUID del registro a esta función para evitar envíos duplicados.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.queues.contracts.manager import IQueueManager


async def submit_demo(queue: IQueueManager, record_id: str) -> str:
    job = QueuesDemoJob(record_id)
    return await (
        queue.dispatch(job, unique_id=job.record_id)
        .onConnection("queues_demo")
        .onQueue("queues_demo")
    )
```

<a id="manager-construction"></a>

## Construcción del administrador

```text
QueueManager(app: IApplication, serializer: IJobSerializer) -> None
```

El contenedor proporciona `orionis.queues.manager.QueueManager`. Su constructor valida el diccionario de `app.config("queue")` mediante la entidad nativa `Queue`. Los atributos públicos adicionales válidos se conservan durante la normalización. El worker y los drivers leen sus opciones declaradas. Un nombre adicional inválido o un tipo incorrecto puede generar `TypeError`, y una opción o combinación inválida, `ValueError`. Los clientes de backend se resuelven al usarlos.

Para una prueba de integración aislada, pasa la aplicación y los servicios de la prueba. En un controlador usa el servicio inyectado.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.queues.manager import QueueManager
from orionis.queues.serializer import JobSerializer


async def test_manager(app: IApplication):
    manager = QueueManager(app, JobSerializer())
    try:
        await manager.boot()
        driver = await manager.connection("queues_demo")
        return await driver.size("queues_demo")
    finally:
        await manager.close()
```

<a id="manager-boot"></a>

## Descubrir jobs: boot()

```text
async def boot(self) -> None: ...
```

Importa los módulos de la ruta de aplicación `app_jobs`, identifica clases concretas de `BaseJob` definidas en esos módulos y las registra en el serializador. La ruta debe ser un `Path`; un error de importación se presenta como `QueueConfigurationError`. Las clases también deben cumplir las restricciones del serializador. El productor registra la clase al enviarla, pero un consumidor separado necesita descubrirla o registrarla en su propio proceso.

El proveedor llama a este método automáticamente; el código de aplicación normalmente le delega el descubrimiento.

No vuelve a leer la configuración ni arranca consumidores. Evita importar módulos de jobs con efectos secundarios: el descubrimiento los importa durante el inicio de cada proceso.

Gestiona únicamente el ciclo de vida del administrador creado por la prueba.

```python
from orionis.queues.contracts.manager import IQueueManager


async def prepare_manager(queue: IQueueManager):
    await queue.boot()
```

<a id="manager-dispatch"></a>

## Preparar y enviar: dispatch()

```text
def dispatch(
    self,
    job: BaseJob,
    *,
    timeout: float | None = None,
    retry_after: float | None = None,
    backoff: float | tuple[float, ...] | list[float] | None = None,
    unique: bool | None = None,
    unique_id: str | int | None = None,
    unique_until_processing: bool | None = None,
) -> PendingDispatch: ...
```

Tanto `IQueueManager.dispatch()` como `Queue.dispatch()` reciben una **instancia** de `BaseJob` y devuelven una operación configurable sin E/S. Pasar una clase u otro objeto produce `QueueConfigurationError`. Al esperar la operación, el manager registra la clase, serializa el job, envía el envelope al driver y devuelve el ID del job como `str`.

Define los [tiempos del envío](/es/queues/jobs-and-dispatch#pending-timing) por nombre o encadena `.timeout()`, `.retryAfter()` y `.backoff()`. Cada valor del envío tiene prioridad sobre el de la clase y este sobre la configuración. Omite el argumento o pasa `None` para heredarlo. Consulta cómo [enviar la misma instancia con tiempos distintos](/es/queues/jobs-and-dispatch#per-job-timing).

Puedes configurar [jobs únicos](/es/queues/jobs-and-dispatch#jobs-unicos) en la clase o en cada envío.

| Opción de `dispatch()` | Efecto |
| --- | --- |
| `unique=True` | Activa la unicidad con el identificador de `job.uniqueId()`. Si devuelve `None`, la clave abarca toda la clase. |
| `unique_id="informe-42"` | Activa la unicidad y sustituye el identificador. Acepta cadenas UTF-8 con al menos un carácter que no sea un espacio en blanco o enteros excepto `bool`. `42` y `"42"` son claves distintas. |
| `unique_until_processing=True` | Activa la unicidad y libera la clave al reservar el job por primera vez. |
| `unique=False` | Omite la política de la clase en este envío. Combinarlo con un identificador explícito o con `unique_until_processing=True` produce `QueueConfigurationError`. |

Si omites el modo de liberación, se hereda el de la clase. También puedes encadenar `.unique(record_id)` para mantener la clave durante los reintentos o `.uniqueUntilProcessing(record_id)` para liberarla en la primera reserva.

Mientras la clave siga activa para la misma conexión, cola, clase e identificador, `await` devuelve el ID del primer job. El duplicado no cambia los datos, la demora ni los tiempos del original.

`onConnection()` selecciona una conexión configurada, `onQueue()` un canal lógico y `delay()` los segundos antes de estar disponible. El driver `sync` rechaza una demora distinta de cero. Los errores de configuración, serialización o almacenamiento se producen al preparar o esperar la operación, según la validación. Con `sync` también puede propagarse la excepción de `handle()`; con un driver persistente se gestiona después en el worker.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    pending = queue.dispatch(job).onConnection("queues_demo").onQueue("queues_demo")
    return await pending.delay(10).timeout(15).retryAfter(90).backoff([5, 15])
```

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_once(queue: IQueueManager, job: BaseJob, until_processing: bool):
    key = job.uniqueId()
    pending = queue.dispatch(job).onConnection("queues_demo")
    if until_processing:
        return await pending.uniqueUntilProcessing(key)
    return await pending.unique(key)
```

<a id="manager-connection"></a>

## Obtener un driver: connection()

```text
async def connection(self, name: str | None = None) -> IQueueDriver: ...
```

`None` selecciona `queue.default`; una cadena vacía es inválida. Los nombres válidos tienen entre 1 y 128 caracteres ASCII: comienzan con letra o dígito y continúan con letras, dígitos, `_`, `.` o `-`. Una conexión inexistente produce `QueueConfigurationError`. La creación está protegida por un lock async y el driver se reutiliza dentro del administrador. Resolver Redis construye un cliente, sin comprobar conectividad.

`size()` incluye mensajes listos, demorados y reservados; no cuenta únicamente los que un worker puede tomar ahora. `clear()` elimina todos esos estados y debe usarse con la [semántica de cada driver](/es/queues/api-reference#driver-clear). No existe un método nativo `extend` para registrar drivers adicionales.

```python
from orionis.queues.contracts.manager import IQueueManager


async def count_reports(queue: IQueueManager):
    driver = await queue.connection("queues_demo")
    return await driver.size("queues_demo")
```

Usa una conexión y un canal exclusivos de prueba. Confirma las reservas solo tras procesarlas con éxito. Vaciar el canal elimina todos los trabajos pendientes.

```python
from orionis.queues.contracts.manager import IQueueManager


async def clear_test_channel(queue: IQueueManager):
    driver = await queue.connection("queues_demo")
    return await driver.clear("queues_demo")
```

<a id="manager-worker"></a>

## Crear un worker: worker()

```text
async def worker(
    self,
    connection: str | None = None,
    queues: tuple[str, ...] | None = None,
    concurrency: int | None = None,
) -> Worker: ...
```

En `IQueueManager`, el retorno está anotado como `IWorker`; la implementación devuelve `Worker`. Los argumentos `None` usan, respectivamente, la conexión predeterminada, su canal configurado y `queue.worker.concurrency`. `queues` debe ser una tupla no vacía de nombres válidos, en orden de prioridad; `concurrency`, un entero positivo distinto de `bool`. `sync` no admite workers de consumo.

Crear el worker no lo ejecuta. `run()` devuelve el número de reservas procesadas, incluidos intentos fallidos o liberados; no certifica el éxito de negocio. La configuración inválida puede producir `QueueConfigurationError` o los errores de validación de `WorkerOptions`. Consulta [workers y sus límites](/es/queues/workers).

```python
from orionis.queues.contracts.manager import IQueueManager


async def run_demo(queue: IQueueManager):
    worker = await queue.worker(connection="queues_demo", queues=("queues_demo",))
    return await worker.run(stop_when_empty=True, max_jobs=1)
```

<a id="manager-failed"></a>

## Obtener los fallos: failed()

```text
async def failed(self) -> IFailedJobRepository: ...
```

Resuelve y conserva el repositorio SQL definido por `queue.failed`. Puede utilizar una conexión de base de datos diferente de la de los mensajes. También se necesita cuando el backend principal es Redis o `sync`. La resolución no convierte un fallo de SQL en un registro en memoria.

El ID del registro fallido y el del job son diferentes. El [repositorio de fallos](/es/queues/failures-and-retries#failed-repository) documenta los métodos de consulta y eliminación, sus errores y los datos del traceback.

```python
from orionis.queues.contracts.manager import IQueueManager


async def failure_ids(queue: IQueueManager):
    repository = await queue.failed()
    return [row.id for row in await repository.all()]
```

<a id="manager-migrate"></a>

## Preparar el almacenamiento SQL: migrate()

```text
async def migrate(self) -> None: ...
```

Crea las tablas faltantes de todas las conexiones de colas con driver `database` y del repositorio `queue.failed`, con sus columnas e índices. Usa las conexiones SQL, nombres de tablas y prefijos configurados, incluso cuando la conexión de colas predeterminada sea `sync` o `redis`. Para cada tabla de jobs crea también `<tabla>_unique` (`jobs_unique` por defecto) si falta. Conserva las tablas y los datos existentes sin modificar estructuras antiguas incompatibles.

Una implementación propia de `IQueueManager` debe implementar el método asíncrono `migrate()`. Los servicios de la aplicación también pueden llamarlo mediante un `IQueueManager` inyectado.

La aplicación debe estar inicializada. No recibe selección de conexión ni devuelve un conteo; termina con `None`. No crea drivers ni abre clientes Redis ni inicia consumidores. Exige restricciones únicas y propaga los errores de Database o almacenamiento. El comando [`queue:migrate`](/es/queues/drivers-and-configuration#command-migrate) permite ejecutar esta misma preparación antes de iniciar los workers. La creación perezosa en el primer uso sigue disponible.

```python
from orionis.queues.contracts.manager import IQueueManager


async def prepare_tables(queue: IQueueManager):
    await queue.migrate()
```

<a id="manager-retryfailed"></a>

## Reencolar un fallo: retryFailed()

```text
async def retryFailed(self, failed_id: str) -> str: ...
```

Busca el registro, decodifica el envelope y comprueba `retry_until`. Reencola el job en su conexión y cola originales con el mismo ID y la misma política de unicidad. El backend reinicia los intentos. Si el envío tiene éxito, elimina el registro de fallo y devuelve el ID del job.

Si otro job tiene la clave de unicidad, `retryFailed()` lanza `QueueRetryError` y conserva el registro de fallo. Esta excepción también se produce si el registro no existe o el plazo venció. Una carga inválida o un error del backend también pueden impedir el reintento.

El envío y el borrado del fallo no forman una transacción común. Si el envío funciona y el borrado falla, el job ya puede estar en cola aunque el registro siga visible. Conserva operaciones de negocio repetibles y revisa el estado antes de volver a reintentar manualmente.

```python
from orionis.queues.contracts.manager import IQueueManager


async def retry_one(queue: IQueueManager, failed_id: str):
    return await queue.retryFailed(failed_id)
```

<a id="manager-close"></a>

## Liberar recursos: close()

```text
async def close(self) -> None: ...
```

Espera la inicialización admitida, separa las referencias almacenadas y trata de cerrar **todos** los recursos propios. Cierra clientes Redis solo si pertenecen al driver; los servicios SQL compartidos siguen bajo el ciclo de vida de la aplicación. La cancelación tiene prioridad entre errores; en otro caso propaga el primero tras intentar todos los cierres y comunica los secundarios centralmente. La cancelación del llamador espera a que termine la limpieza. Cerrar desde la propia inicialización genera `QueueConfigurationError`.

El proveedor registra `close()` en el apagado de la aplicación. **No lo llames al terminar cada petición**. Tampoco detiene ni espera automáticamente todos los workers creados: solicita su parada y espera su tarea antes de cerrar servicios que aún utiliza `handle()`.

Cerrar no detiene ni espera workers, no borra mensajes y no deshabilita permanentemente el manager: una resolución posterior puede crear otro driver. Detén los consumidores y espera sus tareas antes del cierre. Los comandos de aplicación no necesitan `boot()`, `close()` manual ni una segunda `Application`.

Gestiona únicamente el ciclo de vida del administrador creado por la prueba.

```python
from orionis.queues.contracts.manager import IQueueManager


async def shutdown_fixture(queue: IQueueManager):
    await queue.close()
```

## Comprobación opcional: inspeccionar servicios de colas

Completa [la demostración en la aplicación existente](/es/queues#queues-demo) y guarda `app/console/commands/queues_inspect_demo_command.py` con el contenido siguiente. El comando recibe `IQueueManager` por inyección en su acción; el monitor demuestra la inyección en constructor. Valida el archivo SQL reservado y el enrutamiento antes de abrir la conexión de demostración. La consola descubre comandos mediante la ruta `app_commands` existente.

```python
"""Inspect the queue demo through the existing application command runner."""

from pathlib import Path

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.foundation.contracts.application import IApplication
from orionis.queues.contracts.manager import IQueueManager
from orionis.support.facades import Queue

class QueuesDemoMonitor:
    """Inspect the demo channel through a constructor-injected manager."""

    def __init__(self, queue: IQueueManager) -> None:
        """Retain the application queue service.

        Parameters
        ----------
        queue : IQueueManager
            Shared queue manager resolved by the container.

        Returns
        -------
        None
            Retain the service for channel inspection.
        """
        self.queue = queue

    async def count(self) -> int:
        """Count ready, delayed and reserved demo messages.

        Returns
        -------
        int
            Number of messages stored in the demo channel.
        """
        driver = await self.queue.connection("queues_demo")
        return await driver.size("queues_demo")

class QueuesInspectDemoCommand(BaseCommand):
    """Inspect the reserved demo namespace using application injection."""

    signature: str = "queues:inspect-demo"
    description: str = "Inspect the isolated queues demo channel."
    timestamps: bool = False

    async def handle(
        self, app: IApplication, queue: IQueueManager, monitor: QueuesDemoMonitor,
        databases: IConnectionManager,
    ) -> int:
        """Check routing and inspect the demo with the existing runtime.

        Parameters
        ----------
        app : IApplication
            Current application supplying queue and database settings.
        queue : IQueueManager
            Shared queue manager injected into this command action.
        monitor : QueuesDemoMonitor
            Service constructed with the same manager.
        databases : IConnectionManager
            Application SQL service containing the provider's dedicated connection.

        Returns
        -------
        int
            Zero after inspecting the demo namespace.
        """
        options = app.config("queue.connections.queues_demo")
        expected = {
            "driver": "database", "connection": "queues_demo_db",
            "table": "queues_demo_jobs", "queue": "queues_demo",
        }
        if not isinstance(options, dict) or any(
            options.get(key) != value for key, value in expected.items()
        ):
            raise RuntimeError("Configure the isolated queues demo first.")
        database = databases.configFor("queues_demo_db")
        target = app.path("storage") / "framework" / "queues-demo" / "queue.sqlite"
        if (
            not isinstance(database, dict)
            or database.get("driver") != "sqlite"
            or database.get("url") != "sqlite:///" + str(database.get("database", ""))
            or Path(database.get("database", "")).resolve() != target.resolve()
            or database.get("prefix", "") != ""
        ):
            raise RuntimeError("Use the demo's dedicated SQLite file.")
        assert queue is monitor.queue
        assert queue is await Queue.resolve()
        assert await queue.connection("queues_demo") is await Queue.connection("queues_demo")
        self.info(f"Demo messages: {await monitor.count()}")
        return 0
```

```shell
uv run orionis queues:inspect-demo
```

El recuento incluye mensajes disponibles, diferidos y reservados; puede cambiar mientras actúan productores y consumidores. El comando crea de forma diferida la tabla propia de jobs si falta, sin consultar fallos ni vaciar mensajes. El provider gestiona arranque y cierre. La acción de un controlador o `handle()` de un job pueden solicitar el mismo contrato con anotaciones visibles en runtime. Los constructores de jobs solo reciben estado serializable; la restauración no ejecuta `__init__`.
