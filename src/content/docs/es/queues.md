---
title: "Colas y jobs"
description: "Declara y envía jobs, evita duplicados y configura tiempos por envío. Prueba colas persistentes y workers con un ejemplo en SQLite."
editUrl: true
lastUpdated: false
---

Un **job** declara una tarea y los datos que necesita para ejecutarse. Una **cola persistente** guarda su mensaje hasta que un **worker** pueda reservarlo y ejecutar su método asíncrono `handle()`. Por ejemplo, una petición puede solicitar un informe y recibir sus identificadores antes de que ese informe se haya generado.

Usa los jobs, la selección de cola y la política de workers de tu aplicación existente. El job y la acción siguientes solicitan un informe mediante esa configuración. Conserva `.env`, claves, versión de dependencias, modelos, rutas y base de datos actuales. Más abajo se ofrece un perfil SQLite separado y módulos CLI/pruebas solo como comprobación reproducible opcional.

Puedes evitar que dos peticiones encolen la misma tarea. Con `await Queue.dispatch(job, unique_id="informe:42")`, los envíos de la misma clase a la misma conexión y cola devuelven el UUID original mientras la clave siga ocupada. Consulta [jobs únicos](/es/queues/jobs-and-dispatch#jobs-unicos) para elegir la clave y cuándo liberarla.

Puedes [enviar la misma instancia dos veces a una cola](/es/queues/jobs-and-dispatch#per-job-timing) con tiempos distintos. `timeout` limita cada intento, `backoff` fija la espera tras un fallo y `retry_after` determina cuándo otro worker puede recuperar una reserva abandonada. También puedes definir los tres valores en la clase del job.

## Elegir el mecanismo

| Mecanismo | Cuándo se ejecuta | Persistencia y uso |
| --- | --- | --- |
| Cola con driver `sync` | Durante el `await` del productor. | No conserva trabajo pendiente para otro proceso; el productor espera el intento. |
| Cola con driver `database` o `redis` | Cuando un worker reserva un mensaje disponible. | Conserva mensajes en el backend elegido; requiere consumidores, configuración e idempotencia. |
| `BackgroundTask` / `BackgroundTasks` | Después del paso de envío de una respuesta, si el adaptador alcanza su hook, o al esperarlos explícitamente. | Callbacks del proceso actual, sin almacenamiento durable ni reintentos automáticos. |
| Scheduler | Cuando corresponde ejecutar un comando programado. | Puede despachar jobs; no consume una cola por sí mismo. |

`database` es un driver; una conexión de cola selecciona un backend configurado y un canal identifica el trabajo que consume. La comprobación aislada opcional usa `queues_demo` para su conexión de cola/canal y `queues_demo_db` para su conexión SQL propia; el flujo principal de la aplicación no requiere esos nombres.

<a id="queues-demo"></a>

## Trabajar dentro de la aplicación actual

Ejecuta los comandos desde la raíz que contiene `pyproject.toml` y `bootstrap/app.py`. Añade los módulos a las rutas que ya utiliza tu aplicación: normalmente `app/jobs`, `app/console/commands`, `app/providers` y el archivo API registrado. Si un nombre de clase, firma, archivo, ruta o conexión ya pertenece a tu aplicación, elige otro y actualiza sus referencias; conserva el original.

La acción principal respeta `queue.default`. Con `sync`, el productor espera el intento del job; con un backend durable espera la entrega y el worker configurado procesa el mensaje. El job usa el disco Storage `local` de la aplicación: conserva su raíz actual y selecciona un disco existente adecuado en el job si tu proyecto utiliza otro nombre.

```mermaid
flowchart TD
    accTitle: Productor, almacenamiento y consumidor de colas
    Producer["Comando o petición de la aplicación"] --> Pending["Esperar PendingDispatch"]
    Pending --> Driver{"Driver elegido"}
    Driver --> Sync["sync: intento en el productor"]
    Driver --> Store["database / redis: mensaje persistido"]
    Store --> Worker["Worker: reserva con token y caducidad"]
    Worker --> Handle["Scope e inyección en handle"]
    Sync --> Handle
    Handle --> Effect["Efecto del negocio y transición de la reserva"]
```

<a id="2-generar-y-completar-un-job"></a>

## Declarar el job de la aplicación

Añade el job completo siguiente bajo la ruta `app_jobs` de la aplicación, normalmente `app/jobs/docs_export_job.py`. Si ya existe un job responsable de esa exportación, integra allí el comportamiento sin reemplazarlo. Este ejemplo utiliza una clase `DocsExportJob` con nombre libre:

```python title="app/jobs/docs_export_job.py"
"""Write an owned export artifact through an injected storage service."""

from typing import ClassVar
from uuid import UUID

from orionis.queues import BaseJob
from orionis.storage.contracts import IStorageManager


class DocsExportJob(BaseJob):
    """Describe one repeatable export using only its persistent identifier."""

    __slots__ = ("export_id",)
    export_id: str
    tries: ClassVar[int] = 3
    timeout: ClassVar[float] = 30.0
    backoff: ClassVar[tuple[float, ...]] = (1.0, 5.0)

    def __init__(self, export_id: str) -> None:
        """Store the synthetic export identifier without resolving services.

        Parameters
        ----------
        export_id : str
            Canonical 32-character UUID hex string generated by the producer.

        Returns
        -------
        None
            Retain the state that another process can restore.
        """
        self.export_id = export_id

    async def handle(self, storage: IStorageManager) -> None:
        """Validate the restored identifier and write its deterministic artifact.

        Parameters
        ----------
        storage : IStorageManager
            Existing application service injected for this job attempt.

        Returns
        -------
        None
            Retain the same bytes when the same export is attempted again.

        Raises
        ------
        ValueError
            If the restored identifier is not canonical UUID hex.
        RuntimeError
            If the owned path already contains unexpected data.
        """
        if UUID(self.export_id).hex != self.export_id:
            message = "The export identifier must be canonical UUID hex"
            raise ValueError(message)
        target = storage.disk("local").file(f"docs/queues/{self.export_id}.txt")
        payload = f"Export {self.export_id}\n".encode()
        if await target.exists() and await target.read() != payload:
            message = "Refusing to replace unrelated export content"
            raise RuntimeError(message)
        await target.write(payload, visibility="private")
```


El job conserva solo `export_id`. Storage se inyecta en `handle()` dentro del scope de cada intento; no se guarda en el payload. El consumidor restaura el estado **sin llamar a `__init__`**, por eso el handler valida el identificador restaurado antes de construir una ruta. El UUID del productor no procede de una ruta de archivo recibida del cliente.

Repetir el mismo job escribe los mismos bytes en su archivo propio. Esa operación es repetible, pero no proporciona una transacción distribuida ni garantiza un único efecto externo. Para datos de negocio utiliza sus permisos e idempotencia; la comprobación de contenido no es un lock entre el `read()` y el `write()`. No cambies de nombre o elimines la clase mientras existan mensajes que dependan de su identidad importable.

<a id="3-enviar-desde-un-controlador"></a>

## Solicitar una exportación desde una acción de la aplicación

Para solicitar el job desde la aplicación, guarda `app/http/controllers/queue_export_controller.py`:

```python
"""Submit a fixed kind of export from an existing application's API action."""

from uuid import uuid4

from app.jobs.docs_export_job import DocsExportJob
from orionis.http import JSONResponse
from orionis.queues.contracts.manager import IQueueManager


class QueueExportController:
    """Submit an export through the application's configured queue."""

    async def store(self, queue: IQueueManager) -> JSONResponse:
        """Generate an export identifier and await the configured queue.

        Parameters
        ----------
        queue : IQueueManager
            Native singleton injected into the current HTTP action.

        Returns
        -------
        JSONResponse
            HTTP 202 with identifiers after the selected driver responds.
        """
        export_id = uuid4().hex
        job_id = await queue.dispatch(DocsExportJob(export_id))
        return JSONResponse({"job_id": job_id, "export_id": export_id}, status_code=202)
```


Añade la ruta al archivo API que ya registra tu bootstrap, conservando sus demás rutas:

```python
from app.http.controllers.queue_export_controller import QueueExportController
from orionis.support.facades import Route


Route.post("/api/demo/queues/exports", [QueueExportController, "store"])
```


Usa tu servidor y origen actuales para una comprobación HTTP opcional; adapta la URL local ilustrativa siguiente. La petición debe satisfacer la autenticación y los middleware que ya tenga tu aplicación; añade sus encabezados o credenciales habituales. La petición de ejemplo es:

```shell
curl -X POST http://127.0.0.1:8000/api/demo/queues/exports
```

Responde HTTP **202** con `job_id` y `export_id`, después de que responda el driver configurado. Un backend durable confirma la entrega; `sync` ya habrá esperado el intento. El recibo por sí solo no demuestra el resultado de negocio. Cada POST crea un UUID nuevo. Si varios POST deben compartir el mismo trabajo, utiliza un [identificador estable](/es/queues/jobs-and-dispatch#jobs-unicos) para esa operación. Antes de exponer una operación real, integra la [autorización](/es/authentication/authorization), validación y límites de uso de tu aplicación. En PowerShell, utiliza `curl.exe` si `curl` está definido como alias.

## Alcance y siguientes pasos

El driver `sync` no separa productor y consumidor: ejecuta un intento durante el envío y no conserva reintentos. Database y Redis permiten recuperaciones de reservas vencidas, pero no renuevan automáticamente el lease ni garantizan ejecución única. Mantén el timeout por debajo de `retry_after` y diseña handlers que puedan repetirse. Una excepción, un timeout o una pérdida de conexión puede ocurrir después de un efecto externo.

Las [tareas tras responder](/es/queues/background-tasks) viven en el proceso HTTP y no conservan trabajo para otro worker. Las [tareas programadas](/es/console/task-scheduling) pueden despachar jobs, pero no sustituyen a los consumidores persistentes.

<a id="1-seleccionar-persistencia"></a>

## Comprobación opcional: 1. Seleccionar persistencia

Usa este perfil separado solo si deseas reproducir las comprobaciones SQL/worker sin tocar una cola existente. Si la aplicación ya dispone de una conexión durable y un consumidor adecuados, utiliza esos y omite este perfil. Reserva los nombres y rutas siguientes para esta comprobación; no se sustituye la conexión predeterminada ni ninguna cola actual.



### Añadir una conexión SQL propia

Guarda este módulo completo como `app/providers/queues_documentation_provider.py`:

```python
"""Add a dedicated SQL target without replacing application connections."""

from orionis.container.providers import ServiceProvider
from orionis.database.contracts import IConnectionManager
from orionis.foundation.config.database import SQLite


class QueuesDocumentationProvider(ServiceProvider):
    """Register the reserved SQL connection used by queue examples."""

    async def boot(self) -> None:
        """Add one lazy SQLite connection through the current application.

        Returns
        -------
        None
            Register the dedicated connection without running migrations.

        Raises
        ------
        RuntimeError
            If the reserved name already belongs to another connection.
        """
        manager = await self.app.make(IConnectionManager)
        if manager.hasConnection("queues_demo_db"):
            raise RuntimeError("Choose an unused SQL name for the queue examples")
        directory = self.app.path("storage") / "framework" / "queues-demo"
        directory.mkdir(parents=True, exist_ok=True)
        manager.addConnection(
            "queues_demo_db",
            SQLite(database=str(directory / "queue.sqlite"), url=None, prefix="").toDict(),
        )
```


Añade `QueuesDocumentationProvider` a la lista **existente** de `app.withProviders(...)` en `bootstrap/app.py`, importándolo desde `app.providers.queues_documentation_provider`. Conserva los demás providers y registra este una sola vez, antes de `app.create()`. Si tus providers se registran en otro archivo, intégralo allí.

La conexión `queues_demo_db` utiliza `framework/queues-demo/queue.sqlite` respecto a `app.path("storage")`: en la estructura estándar resulta `storage/framework/queues-demo/queue.sqlite`. El directorio necesita permisos de escritura. Reserva esa ruta para estos ejemplos; si ya contiene datos ajenos, elige otra. El provider mantiene intacta la conexión SQL predeterminada y no aplica migraciones de tu aplicación.

Integra estas opciones en el arranque existente. Conserva los demás registros y la única llamada final que crea la aplicación.

```python
from orionis.foundation.contracts.application import IApplication
from app.providers.queues_documentation_provider import QueuesDocumentationProvider


def configure(app: IApplication):
    app.withProviders(QueuesDocumentationProvider)
    return app.create()
```

### Añadir un backend sin reemplazar los actuales

En `config/queue.py`, integra los imports y el helper siguientes **a nivel de módulo**. El helper copia el resultado de tu fábrica actual y añade solo una entrada:

```python
from orionis.foundation.config.queue import Connections, Database, Queue as QueueConfig


def with_queue_example(connections: Connections | dict) -> dict:
    """Add the example backend while retaining all existing connection settings.

    Parameters
    ----------
    connections : Connections or dict
        Original value produced by the application's connection factory.

    Returns
    -------
    dict
        Copy containing the original backends and the dedicated SQL backend.

    Raises
    ------
    ValueError
        If the reserved queue connection name is already declared.
    """
    settings = connections.toDict() if isinstance(connections, Connections) else dict(connections)
    if "queues_demo" in settings:
        raise ValueError("Choose an unused queue connection name")
    settings["queues_demo"] = Database(
        connection="queues_demo_db",
        table="queues_demo_jobs",
        queue="queues_demo",
        retry_after=90.0,
    )
    return settings
```


Dentro de la clase **existente** `BootstrapQueue`, añade este método. Conserva todos sus campos y fábricas. Si ya tienes `__post_init__`, integra la combinación antes de su validación, sin declarar un segundo método ni perder su lógica:

```python
def __post_init__(self: QueueConfig) -> None:
    """Merge the example backend before validating the complete configuration.

    Returns
    -------
    None
        Retain application defaults, failure storage and worker settings.
    """
    object.__setattr__(self, "connections", with_queue_example(self.connections))
    QueueConfig.__post_init__(self)
```


`QueueConfig.__post_init__(self)` valida todas las conexiones después de combinarlas. La llamada explícita funciona también con la dataclass `slots=True` de la plantilla. El método conserva `default`, `failed` y `worker`.

El `retry_after` de esta conexión debe superar `worker.timeout` y el timeout de los jobs que hereden su reserva. Si solo un job necesita más tiempo, puedes ampliar su reserva [en la clase o al enviarlo](/es/queues/jobs-and-dispatch#pending-timing) y mantener los 90 segundos para los demás.

Reinicia los procesos productores y consumidores después de cambiar configuración o clases. Si utilizas bootstrap compilado, sigue el [procedimiento de actualización de caché](/es/application/paths-and-caching). Los procesos deben cargar el mismo código importable y la misma configuración.

El driver crea `queues_demo_jobs` al usar la cola y `queues_demo_jobs_unique` cuando necesita gestionar claves de unicidad. Si faltan estas tablas, requiere permiso para crearlas. `uv run orionis queue:migrate` permite preparar tablas anticipadamente, pero alcanza **todas las conexiones de cola SQL configuradas y el repositorio compartido de fallos**, sin filtro para este ejemplo. Revisa ese alcance en [drivers y migración](/es/queues/drivers-and-configuration#command-migrate) antes de ejecutarlo en una aplicación existente. No sustituye al Migrator de la aplicación ni modifica esquemas incompatibles existentes.

<a id="despachar-e-inspeccionar-desde-comandos"></a>

## Comprobación opcional: Despachar e inspeccionar desde comandos

Guarda `app/console/commands/queue_submit_command.py`:

```python
"""Dispatch one synthetic export through the current application's queue manager."""

from uuid import uuid4

from app.jobs.docs_export_job import DocsExportJob
from orionis.console.base import BaseCommand
from orionis.queues.contracts.manager import IQueueManager


class QueueSubmitCommand(BaseCommand):
    """Persist a synthetic export without running its handler."""

    signature: str = "docs:queue-submit"
    description: str = "Submit one export to the dedicated queue."
    timestamps: bool = False

    async def handle(self, queue: IQueueManager) -> int:
        """Await durable submission and print its independent identifiers.

        Parameters
        ----------
        queue : IQueueManager
            Native queue singleton of the existing application.

        Returns
        -------
        int
            Zero after the SQL backend confirms submission.
        """
        export_id = uuid4().hex
        job_id = await (
            queue.dispatch(DocsExportJob(export_id))
            .onConnection("queues_demo")
            .onQueue("queues_demo")
        )
        self.writeLine(f"job_id={job_id}")
        self.writeLine(f"export_id={export_id}")
        return 0
```


Guarda `app/console/commands/queue_verify_command.py`:

```python
"""Inspect only the synthetic export named by the user."""

from typing import ClassVar
from uuid import UUID

from orionis.console.args.argument import Argument
from orionis.console.base import BaseCommand
from orionis.storage.contracts import IStorageManager


class QueueVerifyCommand(BaseCommand):
    """Inspect the business artifact without inventing a queue status API."""

    signature: str = "docs:queue-verify"
    description: str = "Check the artifact for one export identifier."
    timestamps: bool = False
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="export_id", type_=str, required=True),
    ]

    async def handle(self, storage: IStorageManager) -> int:
        """Check one owned path and validate any existing bytes.

        Parameters
        ----------
        storage : IStorageManager
            Native storage service supplied by the console dispatcher.

        Returns
        -------
        int
            Zero after reporting presence; absence is not a failure diagnosis.
        """
        export_id = self.getArgument("export_id")
        if UUID(export_id).hex != export_id:
            raise ValueError("Use the canonical export_id printed by submission")
        target = storage.disk("local").file(f"docs/queues/{export_id}.txt")
        exists = await target.exists()
        if exists:
            assert await target.read() == f"Export {export_id}\n".encode()
        self.writeLine(f"artifact_exists={exists}")
        return 0
```


Envía un job y conserva sus dos identificadores:

```shell
uv run orionis docs:queue-submit
```

```text
job_id=<UUID del mensaje>
export_id=<32 caracteres hexadecimales del informe>
```

Son identificadores distintos. El primero identifica el mensaje; el segundo, nuestro archivo de negocio. Sustituye `EXPORT_ID` por el valor real de `export_id`, sin los signos `< >`:

```shell
uv run orionis docs:queue-verify EXPORT_ID
```

Antes de arrancar un consumidor para este canal, el resultado esperado es `artifact_exists=False`. El ID de envío confirma la operación del backend, no la ejecución del handler. Si ya existe un worker consumiendo ese canal, puede terminar antes de la comprobación.

<a id="4-ejecutar-el-consumidor"></a>

## Comprobación opcional: 4. Ejecutar el consumidor

En otra terminal del **mismo proyecto**, realiza una pasada acotada sobre el canal reservado:

```shell
uv run orionis queue:work queues_demo --queue queues_demo --concurrency 1 --stop-when-empty --max-jobs 100
```

El worker reserva mensajes disponibles y ejecuta el job con los servicios de esa aplicación. La salida `Worker stopped after N attempt(s)` cuenta reservas procesadas, incluidos reintentos y fallos; no es un recuento de jobs exitosos. `--stop-when-empty` significa que no había trabajo listo en una consulta: puede dejar mensajes demorados o en backoff.

Vuelve a verificar el `export_id` del envío original:

```shell
uv run orionis docs:queue-verify EXPORT_ID
```

Tras un intento exitoso debe imprimir `artifact_exists=True` y comprobar los bytes del archivo. El verificador inspecciona un resultado del negocio; no consulta una API de estado de jobs ni demuestra por sí solo que su reserva fue reconocida. Para seguir consumiendo nuevos mensajes, deja un worker continuo:

```shell
uv run orionis queue:work queues_demo --queue queues_demo --concurrency 1
```

Detén el worker con `Ctrl+C` y deja terminar sus intentos activos antes de cerrar servicios o desplegar otro código. No ejecutes `queue:clear` sobre canales ajenos: también elimina reservas activas. El almacenamiento de fallos configurado en `queue.failed` sigue compartido entre las conexiones; necesita SQL cuando un intento termina definitivamente. Consulta [fallos y reintentos](/es/queues/failures-and-retries) antes de provocar fallos o reencolar mensajes.

<a id="probar-las-declaraciones-con-el-runner-nativo"></a>

## Comprobación opcional: Probar las declaraciones con el runner nativo

Guarda `tests/queues/test_queue_intro.py`:

```python
# ruff: noqa: PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Check declared queue state through the existing application's native runner."""

from uuid import uuid4

from app.jobs.docs_export_job import DocsExportJob
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues.exceptions import QueuePayloadError
from orionis.queues.serializer import JobSerializer
from orionis.test import TestCase


class TestQueueIntro(TestCase):
    """Verify serialized state and deferred submission without creating jobs."""

    def testRoundTrip(self) -> None:
        """Restore an importable job and retain its declared identifier.

        Returns
        -------
        None
            Assert the restored class and payload without storage I/O.
        """
        serializer = JobSerializer()
        serializer.register(DocsExportJob)
        original = DocsExportJob(uuid4().hex)
        identity, payload = serializer.encode(original)
        restored = serializer.decode(identity, payload)
        self.assertIsInstance(restored, DocsExportJob)
        self.assertIsNot(restored, original)
        self.assertEqual(restored.export_id, original.export_id)

    def testInvalidState(self) -> None:
        """Reject a field whose value violates its declared type.

        Returns
        -------
        None
            Assert strict state validation using an owned serializer.
        """
        serializer = JobSerializer()
        serializer.register(DocsExportJob)
        invalid = DocsExportJob(uuid4().hex)
        object.__setattr__(invalid, "export_id", 42)
        with self.assertRaises(QueuePayloadError):
            serializer.encode(invalid)

    async def testDiscardedPending(self, queue: IQueueManager) -> None:
        """Construct and discard a pending dispatch without pushing a job.

        Parameters
        ----------
        queue : IQueueManager
            Native singleton supplied by the existing application runner.

        Returns
        -------
        None
            Assert that an isolated channel retains its original stored count.
        """
        channel = f"docs-no-push-{uuid4().hex}"
        driver = await queue.connection("queues_demo")
        before = await driver.size(channel)
        queue.dispatch(DocsExportJob(uuid4().hex)).onConnection("queues_demo").onQueue(
            channel,
        )
        self.assertEqual(await driver.size(channel), before)
```


```shell
uv run orionis tests --start-dir tests/queues --file-pattern test_queue_intro.py --no-panel
```

Las tres pruebas deben pasar dentro de la aplicación actual. Las dos primeras usan un serializador propio; la tercera consulta un canal UUID del backend dedicado y comprueba que descartar un `PendingDispatch` no envía nada. No consumen jobs ni limpian colas compartidas. Si existe un comando propio `tests`, utiliza `uv run orionis test` para el runner incorporado.

## Recorrido de la documentación

| Necesidad | Guía |
| --- | --- |
| Comparar persistencia, tablas y requisitos | [Drivers y persistencia](/es/queues/drivers-and-configuration) |
| Configurar conexiones, canales y políticas | [Configuración](/es/queues/configuration) |
| Declarar datos, serialización y opciones de envío | [Escribir y enviar jobs](/es/queues/jobs-and-dispatch) |
| Evitar envíos duplicados por clase o identificador | [Jobs únicos](/es/queues/jobs-and-dispatch#jobs-unicos) |
| Reintentar a los 5 o 240 segundos en la misma cola | [Tiempos por envío](/es/queues/jobs-and-dispatch#per-job-timing) |
| Elegir ejecución inmediata o consumidores | [Formas de ejecución](/es/queues/execution-modes) |
| Gestionar consumidores, reservas y señales | [Workers](/es/queues/workers) |
| Interpretar errores y reencolar un fallo propio | [Reintentos y excepciones](/es/queues/failures-and-retries) |
| Resolver la fachada y el manager | [Fachada e inyección](/es/queues/manager-and-injection) |
| Consultar contratos y tipos públicos | [Referencia técnica](/es/queues/api-reference) |
