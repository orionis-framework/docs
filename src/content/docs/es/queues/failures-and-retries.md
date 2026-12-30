---
title: "Reintentos, excepciones y jobs fallidos"
description: "Comprende intentos, backoff y deadlines, utiliza las transiciones de JobContext, inspecciona fallos durables y reintenta o elimina un evento."
editUrl: true
lastUpdated: false
---

Un intento fallido y un job con fallo terminal son estados distintos. Una excepción reintentable puede liberar el mismo job para otra reserva. Un fallo terminal se registra antes de que el worker intente eliminar la reserva actual.

La guía de [workers](/es/queues/workers) explica consumo, leases, timeout y parada gradual. Esta página desarrolla las decisiones posteriores a la ejecución y las APIs para inspeccionar su evidencia.

## Intentos y política de reintentos

El despacho almacena estos ajustes en el sobre:

| Ajuste | Significado |
| --- | --- |
| `max_tries` | Presupuesto total de reservas, incluido el primer intento. Procede de `tries` del job o de los predeterminados al despachar. |
| `backoff` | Tupla no vacía de segundos no negativos entre intentos fallidos reintentables. Al enviar, una demora individual o una lista se convierte en tupla y tiene prioridad sobre los valores de la clase y del worker. |
| `timeout` | Límite cooperativo de ejecución. Debe ser positivo, finito y menor que el `retry_after` efectivo. |
| `retry_after` | Duración opcional de la reserva en segundos. Si el envío y la clase la omiten, el driver usa el valor predeterminado de la conexión. |
| `retry_until` | Deadline epoch absoluto opcional devuelto por `retryUntil()`. No es un retraso relativo. |

`tries=3` permite un intento inicial y hasta dos reintentos automáticos. `JobContext.attempts` cuenta reservas, incluidas las recuperadas tras una caída; no coincide necesariamente con llamadas completadas a `handle`.

Con `backoff=(1.0, 5.0)`, el reintento del intento 1 espera un segundo, el del intento 2 espera cinco y los posteriores que sigan siendo elegibles reutilizan cinco. El índice es `min(attempts - 1, len(backoff) - 1)`.

`delay` pospone la disponibilidad inicial. `backoff` determina la espera tras un fallo reintentable. `retry_after` empieza a contar al reservar el job y determina cuándo otro worker puede recuperar un intento abandonado. Consulta el ejemplo de [dos tiempos de reintento en una misma cola](/es/queues/jobs-and-dispatch#per-job-timing).

Por defecto, un [job único](/es/queues/jobs-and-dispatch#jobs-unicos) conserva su clave durante los reintentos automáticos, las esperas de `JobContext.release()` y la recuperación de reservas vencidas. Si queda un `backoff` de 240 segundos, otro envío con la misma clave devuelve el ID original y respeta la espera. La clave se libera cuando el driver elimina el job, incluso tras un fallo terminal. Si falla esa eliminación, el registro de fallo por sí solo no libera la clave.

Con `unique_until_processing=True`, la primera reserva libera la clave antes de `handle()`. Los reintentos automáticos del mismo job no vuelven a adquirirla.

### Qué reintenta automáticamente el worker

Después de una excepción ordinaria y mientras el contexto no haya terminado, libera la reserva únicamente si:

1. `raise_errors` es `False`.
2. El sobre se decodificó correctamente.
3. `attempts < max_tries`.
4. La excepción no es `QueuePayloadError`, `QueueConfigurationError` ni `QueueRetryError`, incluidas sus subclases.
5. Si hay deadline, `current_time + selected_backoff < retry_until`.

En otro caso intenta registrar un fallo terminal. `UnknownJobError` es un `QueuePayloadError`, por lo que un job no registrado no se trata como una indisponibilidad temporal del negocio.

Antes de invocar `handle` también rechaza una reserva cuyos intentos ya exceden el presupuesto o cuyo deadline se alcanzó. Por tanto, un claim recuperado o liberado explícitamente puede registrarse con un conteo superior a `max_tries` sin volver a ejecutar el handler.

Un timeout se transforma en `TimeoutError` y puede reintentarse con esas reglas. Una confirmación fallida también puede llevar a otro intento aunque el handler ya haya completado su operación de negocio.

### Declarar una política de reintentos limitada

El job completo `QueuesDemoJob` de [escribir y enviar jobs](/es/queues/jobs-and-dispatch) declara `tries=3`, `timeout=10.0` y `backoff=(1.0, 5.0)`. El prerrequisito común configura `retry_after=90.0`, superior a ese timeout. No cambies los predeterminados de otros jobs para ejecutar el ejemplo.

Para un plazo adicional, implementa `retryUntil() -> float | None` y devuelve un instante epoch absoluto calculado antes del envío; conserva ese instante como campo del job si necesitas consultarlo al ejecutar. Se almacena en el sobre. Un reintento manual posterior no recalcula el plazo ni abre otra ventana.

La prueba completa [más abajo](#isolated-transitions) usa un presupuesto de dos intentos y backoff cero para verificar el reintento sin esperar ni producir efectos externos.

```python
from orionis.queues import BaseJob


def inspect_deadline(job: BaseJob):
    deadline = job.retryUntil()
    return deadline if deadline is not None else "unlimited"
```

<a id="job-context"></a>
<a id="job-context-construction"></a>

## JobContext: inspeccionar y completar la reserva actual

Orionis registra un `JobContext` nuevo dentro del scope DI aislado de cada job. Recíbelo como argumento anotado de `handle`, como en la prueba completa de abajo. No lo serialices en el constructor ni lo reutilices fuera de esa ejecución.

Su constructor avanzado es:

```text
JobContext(
    driver: IQueueDriver,
    reserved: ReservedJob,
    connection: str,
    fail: FailureCallback,
) -> None

FailureCallback = Callable[[ReservedJob, Exception], Awaitable[bool]]
```

Los cuatro argumentos son obligatorios. El worker proporciona el driver, el claim real con fencing, la conexión lógica y el callback que registra fallos terminales. El constructor establece `finished=False` y `failure=None`; no adquiere una reserva.

Usa una reserva de prueba y un controlador aislado. El callback registra los fallos en memoria.

```python
from orionis.queues import JobContext
from orionis.queues.entities.reserved_job import ReservedJob


async def test_failure(driver, reserved: ReservedJob):
    events = []
    async def record_failure(job, error):
        events.append((job.id, str(error)))
        return True
    context = JobContext(driver, reserved, "queues_demo", record_failure)
    await context.fail(ValueError("Invalid report id"))
    return context.finished, events
```

### Propiedades de solo lectura

<a id="job-context-id"></a>
<a id="job-context-attempts"></a>
<a id="job-context-queue"></a>
<a id="job-context-connection"></a>
<a id="job-context-finished"></a>
<a id="job-context-failure"></a>

| Propiedad | Tipo | Significado |
| --- | --- | --- |
| `id` | `str` | Identificador original del despacho. |
| `attempts` | `int` | Conteo de reservas de esta ejecución, empezando en uno. |
| `queue` | `str` | Canal lógico de la reserva. |
| `connection` | `str` | Conexión lógica de colas seleccionada por el worker. |
| `finished` | `bool` | Si se completó una operación explícita del ciclo de vida. Inicialmente `False`. |
| `failure` | `Exception \| None` | Excepción de un `fail` explícito completado. Inicialmente `None`. |

La prueba `TransitionJob` recibe `JobContext` mediante DI. En una aplicación también puedes añadir `ILogger` a `handle()` y registrar `context.id`, `attempts`, `connection` y `queue`; esos datos operativos no forman parte del estado serializado.

<a id="job-context-release"></a>

### release: programar explícitamente otra reserva

```text
async release(delay: float = 0.0) -> None
```

`delay` es opcional y representa segundos finitos no negativos; booleanos, valores negativos, NaN e infinito generan `QueueConfigurationError`. Llama a la liberación del driver sobre el claim actual. Si termina correctamente, `finished` cambia a `True` y se omite la confirmación automática.

Una transición repetida o un `False` del driver por propiedad perdida/expirada genera `QueueLeaseError`. Las excepciones del backend pueden propagarse; una operación fallida no marca el contexto como terminado.

Es una liberación explícita, no el backoff automático de una excepción. Utiliza el delay indicado y no comprueba por sí misma el presupuesto ni el deadline. La siguiente reserva realiza esas validaciones. Retorna inmediatamente de `handle` después de liberar:

En `TransitionJob`, el modo `release` libera la primera reserva con delay cero y retorna; la siguiente termina normalmente.

Utiliza una conexión durable: `sync` no permite liberar para ejecutar después.

```python
from orionis.queues import JobContext


async def retry_later(context: JobContext):
    await context.release(delay=30)
    return context.finished
```

<a id="job-context-delete"></a>

### delete: confirmar un job completado u omitido intencionalmente

```text
async delete() -> None
```

No recibe argumentos. Elimina la reserva propia y establece `finished=True`. Una transición repetida o propiedad rechazada genera `QueueLeaseError`; los errores de almacenamiento se propagan.

La finalización normal de `handle` ya lo invoca automáticamente. Úsalo explícitamente cuando quieras confirmar una rama y retornar:

El modo `delete` del fixture confirma la reserva y retorna inmediatamente. Una comprobación de existencia en un servicio de negocio no reemplaza un lock distribuido atómico.

Una escritura de negocio exitosa sigue ocurriendo antes de la confirmación automática.

```python
from orionis.queues import JobContext


async def skip_duplicate(context: JobContext):
    await context.delete()
    return context.finished
```

<a id="job-context-fail"></a>

### fail: registrar una decisión terminal de aplicación

```text
async fail(exception: Exception) -> None
```

`exception` es obligatorio. El callback del worker la registra antes de intentar eliminar la reserva. Si termina correctamente, `failure` contiene esa misma excepción y `finished=True`. Un fallo explícito completado no produce otro reintento automático.

Una transición repetida o un callback que devuelve `False` genera `QueueLeaseError`. Pueden propagarse errores de repositorio no disponible, resolución, SQL o eliminación. Si se registra el fallo pero no se elimina la reserva, pueden coexistir un evento de fallo y el job en cola.

El modo `fail` captura un `ValueError`, lo pasa a `context.fail(error)` y retorna. La prueba inspecciona solo el repositorio temporal que le pertenece.

No existe un hook `failed()` en `IJob`, `BaseJob` ni en el flujo del worker. Implementa la decisión explícita en `handle` con `context.fail` o inspecciona el repositorio de fallos; no dependas de un callback de otro framework.

Después de un `release`, `delete` o `fail` exitoso, deja de ejecutar esa rama del handler. El framework no interrumpe por ti el flujo de Python. Una excepción posterior se observa, pero un contexto terminado conserva su transición y no recibe otro reintento automático.

```python
from orionis.queues import JobContext


async def reject_invalid(context: JobContext):
    await context.fail(ValueError("Invalid export identifier"))
    return context.finished
```

<a id="job-handle-exceptions"></a>

## Capturar una excepción dentro de handle

Captura un error cuando el job pueda tomar una decisión explícita sobre su ciclo de vida:

El fixture completo de abajo captura el `ValueError` de `int("invalid")` y conserva su traceback al pasarlo a `context.fail(error)`. El modo `error` deja que la excepción llegue al worker y verifica el reintento automático.

El `ValueError` capturado conserva su traceback original al pasarlo a `context.fail(error)`. El `return` posterior termina esa rama. Los errores fuera del bloque capturado siguen llegando al worker para su política de reintentos.

Capturar y suprimir una excepción sin `fail` ni `release` hace que el handler parezca exitoso, salvo que ocurra otra excepción. La finalización normal provoca entonces la confirmación automática. Para conservar el manejo de errores del worker desde un bloque `except`, utiliza `raise` sin argumentos y propaga la excepción original.

## Secuencia de fallo terminal y problemas de almacenamiento

```mermaid
flowchart TD
    accTitle: Ciclo de procesamiento de jobs
    A["Excepción con JobContext sin terminar"] --> B{"¿Reintento automático elegible?"}
    B -->|"Sí"| C["Liberar claim actual con backoff seleccionado"]
    B -->|"No"| D{"¿La reserva no expiró?"}
    D -->|"No"| E["Conservar sin confirmar; no registrar otro fallo"]
    D -->|"Sí"| F["Resolver repositorio de fallos"]
    F --> G["Registrar payload y excepción originales"]
    G --> H["Eliminar reserva actual con fencing"]
    C --> I["Otra reserva comprueba intentos y deadline"]
    H --> J["Transición terminal completada"]
```

El worker comprueba la expiración antes de registrar el fallo; la eliminación nativa comprueba después la propiedad/fencing. Registrar y eliminar de la cola son operaciones separadas y pueden utilizar distintos almacenes. Una recuperación competidora o fallo intermedio del backend puede dejar simultáneamente el registro durable y el job.

El worker normal ofrece los errores de liberación, resolución del repositorio, registro o eliminación al runtime de excepciones. Si la captura no devuelve un recibo, intenta escribirlos en el log como alternativa. Cuando no puede finalizar de forma segura, conserva el claim sin confirmar cuando es posible para recuperar tras expirar el lease. Esa recuperación puede repetir efectos de negocio ya realizados. Aplica idempotencia de negocio o reconciliación: la confirmación de cola no es una transacción de ejecución única con un sistema externo.

El driver `sync` utiliza `execute(..., raise_errors=True)`: intenta una ejecución inmediata, omite los reintentos automáticos y propaga el error original. Puede seguir necesitando SQL para registrar el fallo terminal. Consulta [modos de ejecución](/es/queues/execution-modes).

### Observación central de fallos

Cada intento se ejecuta en una operación aislada `queue` con el ID del job como correlación. Los fallos de ejecución, reserva, recuperación, registro terminal y liberación por cancelación se ofrecen al [handler de excepciones](/es/exceptions); los errores recuperados conservan su excepción original. Un registro terminal completado también emite un evento de resultado `failed` con metadatos de confirmación. Esa observación es independiente del repositorio SQL de fallos y no reemplaza reintentos, fencing ni idempotencia.

Si falla el repositorio o la liberación, ese error de recuperación se observa por separado y `raise_errors=True` conserva el error original del job. La cancelación se propaga después de intentar liberar una reserva no terminada, incluso ante cancelaciones repetidas.

<a id="isolated-transitions"></a>

## Verificar transiciones con almacenamiento propio

Guarda el módulo completo en `tests/test_queue_transitions.py` de la aplicación existente. El runner nativo arranca el bootstrap actual e inyecta `IApplication`; no crea otra aplicación ni sustituye sus servicios/configuración. Este fixture construye un `Worker`, driver y repositorio dedicados sobre un archivo SQL temporal que solo él posee. Es una prueba de bajo nivel deliberada: `queue:work` usa, en cambio, el repositorio global configurado en `queue.failed`.

Solo esta tabla temporal se lista y limpia. Verifica liberación explícita, delete, dos intentos por excepción, fallo explícito con traceback, ID de evento frente a job, replay con intentos reiniciados disponibilidad demorada, deadline vencido y liberación al cancelar `execute`. La secuencia replay del fixture (`push` y después `forget`) ilustra el orden real, pero no sustituye una prueba de `Queue.retryFailed` sobre la configuración de producción.

```python
# ruff: noqa: PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Verify real queue transitions using SQL storage owned by each case."""

import asyncio
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar
from uuid import uuid4
from orionis.database.connection import Connection
from orionis.foundation.contracts.application import IApplication
from orionis.queues import BaseJob, JobContext, JobEnvelope
from orionis.queues.drivers.database import DatabaseQueueDriver
from orionis.queues.failed.repository import DatabaseFailedJobRepository
from orionis.queues.serializer import JobSerializer
from orionis.queues.worker import Worker, WorkerOptions
from orionis.test import TestCase


class TransitionJob(BaseJob):
    """Select an explicit transition or a controlled application error."""

    __slots__ = ("mode",)
    mode: str
    entered: ClassVar[asyncio.Event | None] = None

    def __init__(self, mode: str) -> None:
        """Store primitive input for the selected transition.

        Parameters
        ----------
        mode : str
            Transition selected by the owning test.

        Returns
        -------
        None
            Retain the operation in serializable state.
        """
        self.mode = mode

    async def handle(self, context: JobContext) -> None:
        """Complete the selected transition and return immediately.

        Parameters
        ----------
        context : JobContext
            Current reservation injected by the real worker.

        Returns
        -------
        None
            Finish normally after an explicit transition or recovery.

        Raises
        ------
        ValueError
            If the test selects an automatic retry.
        """
        if self.mode == "release" and context.attempts == 1:
            await context.release(delay=0.0)
            return
        if self.mode == "delete":
            await context.delete()
            return
        if self.mode == "fail":
            try:
                int("invalid")
            except ValueError as error:
                await context.fail(error)
                return
        if self.mode == "error":
            message = "Controlled retry demonstration"
            raise ValueError(message)
        if self.mode == "wait":
            if self.entered is not None:
                self.entered.set()
            await asyncio.sleep(30.0)


class TestQueueTransitions(TestCase):
    """Exercise a real worker without modifying application queue settings."""

    async def testTransitions(self, app: IApplication) -> None:  # noqa: PLR0915
        """Verify release, delete, retry, failure replay and cancellation.

        Parameters
        ----------
        app : IApplication
            Existing application used for scopes and method injection.

        Returns
        -------
        None
            Assert transitions against a temporary SQLite database.
        """
        with TemporaryDirectory(prefix="orionis-queue-case-") as directory:
            connection = Connection(
                "queue_case",
                {
                    "driver": "sqlite",
                    "database": str(Path(directory) / "queue.sqlite"),
                    "prefix": "",
                    "journal_mode": "WAL",
                    "busy_timeout": 5000,
                },
            )
            driver = DatabaseQueueDriver(connection, "case_jobs")
            failed = DatabaseFailedJobRepository(connection, "case_failed_jobs")
            serializer = JobSerializer()
            serializer.register(TransitionJob)
            worker = Worker(
                app,
                driver,
                serializer,
                WorkerOptions(
                    "queue_case",
                    queues=("case",),
                    retry_after=90.0,
                    sleep=0.0,
                ),
                failed,
            )
            try:
                for mode, expected_attempts in (
                    ("release", 2),
                    ("delete", 1),
                    ("error", 2),
                    ("fail", 1),
                ):
                    identity, payload = serializer.encode(TransitionJob(mode))
                    envelope = JobEnvelope(
                        id=str(uuid4()),
                        job=identity,
                        payload=payload,
                        connection="queue_case",
                        queue="case",
                        max_tries=2,
                        timeout=10.0,
                        backoff=(0.0,),
                    )
                    await driver.push(envelope)
                    self.assertEqual(
                        await worker.run(stop_when_empty=True, max_jobs=2),
                        expected_attempts,
                    )
                    self.assertEqual(await driver.size("case"), 0)
                    if mode in ("error", "fail"):
                        events = await failed.all()
                        self.assertEqual(len(events), 1)
                        event = events[0]
                        self.assertEqual(event.job_id, envelope.id)
                        self.assertNotEqual(event.id, event.job_id)
                        self.assertEqual(event.attempts, expected_attempts)
                        self.assertIn("ValueError", event.traceback)
                        self.assertIsNotNone(await failed.find(event.id))
                        restored = serializer.decodeEnvelope(event.payload)
                        self.assertEqual(await driver.push(restored), envelope.id)
                        self.assertTrue(await failed.forget(event.id))
                        replay = await driver.reserve(("case",), 90.0)
                        self.assertIsNotNone(replay)
                        self.assertEqual(replay.attempts, 1)
                        self.assertTrue(await driver.delete(replay))
                identity, payload = serializer.encode(TransitionJob("complete"))
                delayed = JobEnvelope(
                    id=str(uuid4()),
                    job=identity,
                    payload=payload,
                    connection="queue_case",
                    queue="case",
                    max_tries=2,
                    timeout=10.0,
                    backoff=(0.0,),
                )
                await driver.push(delayed, delay=1.0)
                self.assertEqual(await worker.run(stop_when_empty=True), 0)
                self.assertEqual(await driver.size("case"), 1)
                await asyncio.sleep(1.05)
                self.assertEqual(await worker.run(stop_when_empty=True), 1)
                expired = JobEnvelope(
                    id=str(uuid4()),
                    job=identity,
                    payload=payload,
                    connection="queue_case",
                    queue="case",
                    max_tries=2,
                    timeout=10.0,
                    backoff=(0.0,),
                    retry_until=time.time() - 1.0,
                )
                await driver.push(expired)
                self.assertEqual(await worker.run(stop_when_empty=True), 1)
                events = await failed.all()
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0].job_id, expired.id)
                self.assertIn("QueueRetryError", events[0].exception_type)
                self.assertTrue(await failed.forget(events[0].id))
                identity, payload = serializer.encode(TransitionJob("wait"))
                await driver.push(
                    JobEnvelope(
                        id=str(uuid4()),
                        job=identity,
                        payload=payload,
                        connection="queue_case",
                        queue="case",
                        max_tries=2,
                        timeout=10.0,
                        backoff=(0.0,),
                    ),
                )
                reserved = await driver.reserve(("case",), 90.0)
                self.assertIsNotNone(reserved)
                TransitionJob.entered = asyncio.Event()
                attempt = asyncio.create_task(worker.execute(reserved))
                try:
                    await asyncio.wait_for(TransitionJob.entered.wait(), 5.0)
                finally:
                    attempt.cancel()
                    with self.assertRaises(asyncio.CancelledError):
                        await attempt
                recovered = await driver.reserve(("case",), 90.0)
                self.assertIsNotNone(recovered)
                self.assertEqual(recovered.attempts, 2)
                self.assertTrue(await driver.delete(recovered))
            finally:
                TransitionJob.entered = None
                await driver.close()
                await failed.close()
                await connection.disconnect()
```

```shell
uv run --no-sync orionis tests --start-dir tests/test_queue_transitions.py --no-panel --verbosity 1
```

<a id="command-failed"></a>

## queue:failed: listar eventos de fallo

`uv run --no-sync orionis queue:failed` es una referencia de inspección global; puede mostrar eventos ajenos a la demostración. No lo necesitas para el fixture aislado.

No tiene argumentos posicionales ni opciones específicas de colas; dispone de `-h`/`--help`. Lista cronológicamente todos los eventos almacenados con este formato:

```text
FAILURE_ID | job=JOB_ID | CONNECTION/QUEUE | attempts=N | EXCEPTION_TYPE: MESSAGE
```

No imprime el payload ni el traceback guardado. Un repositorio vacío muestra `No failed jobs.`. Devuelve `0` al terminar o `1` ante un `QueueError` capturado; ese bloque no convierte otras excepciones SQL/de infraestructura.

El primer ID es un **identificador del evento de fallo**, distinto de `job=...`. Utilízalo en `queue:retry` o `queue:forget`.

<a id="command-retry"></a>

## queue:retry: reencolar un evento registrado

`uv run --no-sync orionis queue:retry FAILURE_ID` se limita aquí a un ID de fallo propio, verificado por su job y enrutamiento.

`id` es un `str` posicional obligatorio. Sustituye `FAILURE_ID` por uno listado en `queue:failed`. No existe argumento especial `all`, flag `--all` ni una opción para cambiar la conexión.

Llama a `retryFailed(failed_id: str) -> str` del manager:

1. Busca el fallo; si falta, genera `QueueRetryError`.
2. Decodifica el sobre original y rechaza un deadline original vencido.
3. Intenta insertarlo en su conexión y cola originales, sin añadir delay de despacho.
4. Elimina ese evento de fallo **después** de una inserción exitosa.
5. Devuelve el ID conservado del job; el estado de intentos del backend vuelve al inicial de una inserción.

Para un job único, el reintento manual usa la clave y el modo de liberación guardados en el mensaje original. Si otro job tiene esa clave, `await Queue.retryFailed(failed_id)` lanza `QueueRetryError` y `queue:retry` devuelve `1`. El job activo sigue su curso y el registro de fallo se conserva. Cuando la clave quede libre, puedes volver a usar el mismo ID de fallo si el plazo original sigue vigente.

El sobre conserva los datos del job, ID, máximo de intentos, timeout, backoff, deadline y el `retry_after` si se definió. Cambiar los predeterminados actuales no reemplaza esos valores. Un payload corrupto, conexión no configurada, deadline vencido o inserción fallida conserva el registro para inspección.

El comando imprime `Job JOB_ID queued for retry.` y devuelve `0`; un `QueueError` capturado devuelve `1`. No ejecuta inmediatamente un job persistente: debe consumirlo un worker. Una conexión original `sync` es la excepción porque su `push` ejecuta en ese momento.

Insertar y eliminar el fallo no forman una transacción entre almacenes. Si la inserción funciona y falla la eliminación del registro, el job puede estar en cola aunque el comando informe un error. Inspecciona la cola y el evento antes de repetir ciegamente la acción administrativa.

La prueba completa usa estas operaciones sobre un repositorio SQL temporal propio; nunca recorre ni elimina eventos del repositorio compartido de la aplicación.

```python
from orionis.queues.contracts.manager import IQueueManager


async def retry_one(queue: IQueueManager, failed_id: str):
    failures = await queue.failed()
    if await failures.find(failed_id) is None:
        return None
    return await queue.retryFailed(failed_id)
```

<a id="command-forget"></a>

## queue:forget: eliminar un registro de fallo

`uv run --no-sync orionis queue:forget FAILURE_ID` elimina únicamente un evento propio verificado; no borres listados completos.

`id` es un `str` posicional obligatorio. Elimina únicamente la evidencia del fallo; no ejecuta el job ni vacía una cola durable.

Una eliminación imprime `Failed job deleted.` y devuelve `0`. Un registro inexistente imprime `Failed job not found.` y devuelve `1`. Los `QueueError` capturados también devuelven `1`. No hay confirmación interactiva, borrado por lotes ni opción `--force`.

Para borrar jobs listos, retrasados y reservados, consulta [queue:clear](/es/queues/workers#command-clear).

<a id="failed-repository"></a>

## API del repositorio de jobs fallidos

`await manager.failed()` devuelve el `IFailedJobRepository` compartido, implementado de forma nativa por `DatabaseFailedJobRepository`. Los fallos utilizan una conexión de base de datos del framework incluso cuando los jobs proceden de Redis o sync. Su configuración es independiente de la persistencia de los jobs durables.

### Construcción

<a id="failed-repository-construction"></a>

```text
DatabaseFailedJobRepository(
    connection: IConnection,
    table: str = "failed_jobs",
) -> None
```

`connection` es obligatorio; `table` vale `"failed_jobs"` de forma predeterminada. Es un nombre lógico: la capa DB aplica el prefijo de la conexión. Un identificador SQL inválido genera `QueueConfigurationError`.

El constructor define el esquema sin crear una tabla. El primer `record`, `all`, `find` o `forget` asegura que exista. Por eso los errores de permisos SQL o conexión pueden aparecer al utilizar por primera vez un comando de inspección. La creación es diferida y se protege por repositorio; utiliza el ciclo de vida compartido de la conexión en lugar de abrir otra por llamada.

Usa una conexión de prueba que admita restricciones de unicidad.

```python
from orionis.queues.failed.repository import DatabaseFailedJobRepository


async def count_test_failures(connection):
    repository = DatabaseFailedJobRepository(connection, table="demo_failed_jobs")
    try:
        return len(await repository.all())
    finally:
        await repository.close()
```

<a id="failed-repository-record"></a>

### record: persistir el fallo de una reserva

```text
async record(
    reserved: ReservedJob,
    connection: str,
    exception: BaseException,
) -> FailedJob
```

Todos los argumentos son obligatorios. Conserva el sobre codificado original, enrutamiento, intentos, tipo cualificado de excepción, mensaje, traceback formateado y momento del fallo.

El ID es determinista para la conexión de colas, ID del job y token de reserva. Registrar de nuevo el mismo claim devuelve el evento existente, sin reemplazar sus diagnósticos originales. Otro token produce un evento distinto aunque corresponda al mismo job.

Este método por sí solo **no valida el lease, elimina el job ni invoca un hook**. El worker coordina esos pasos. Utilízalo directamente solo al implementar una integración operativa de ese tipo:

La prueba completa usa estas operaciones sobre un repositorio SQL temporal propio; nunca recorre ni elimina eventos del repositorio compartido de la aplicación.

Los errores SQL se propagan salvo que, tras un conflicto de inserción, pueda recuperarse el evento determinista existente. Una excepción recién creada y nunca lanzada tiene tipo/mensaje formateados, no un stack de ejecución que nunca adquirió.

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository
from orionis.queues.entities.reserved_job import ReservedJob


async def save_failure(repository: IFailedJobRepository, reserved: ReservedJob, error: Exception):
    event = await repository.record(reserved, "queues_demo", error)
    return event.id
```

<a id="failed-repository-all"></a>

### all: consultar todos los eventos

```text
async all() -> tuple[FailedJob, ...]
```

No recibe argumentos. Devuelve una tupla inmutable ordenada por `failed_at` y después `id`. Un repositorio vacío devuelve `()`. No incorpora argumentos de paginación ni filtros.

La prueba completa usa estas operaciones sobre un repositorio SQL temporal propio; nunca recorre ni elimina eventos del repositorio compartido de la aplicación.

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository


async def list_failures(repository: IFailedJobRepository):
    return [event.id for event in await repository.all()]
```

<a id="failed-repository-find"></a>

### find: recuperar un evento

```text
async find(failed_id: str) -> FailedJob | None
```

Devuelve el evento o `None`. El identificador es el del fallo, no el del job. No decodifica ni ejecuta el job almacenado.

La prueba completa usa estas operaciones sobre un repositorio SQL temporal propio; nunca recorre ni elimina eventos del repositorio compartido de la aplicación.

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository


async def find_failure(repository: IFailedJobRepository, failed_id: str):
    event = await repository.find(failed_id)
    return event.exception_type if event else None
```

<a id="failed-repository-forget"></a>

### forget: eliminar un evento

```text
async forget(failed_id: str) -> bool
```

Devuelve `True` únicamente cuando elimina una fila coincidente; en otro caso, `False`. No modifica la persistencia de jobs listos/reservados ni realiza reintentos.

La prueba completa usa estas operaciones sobre un repositorio SQL temporal propio; nunca recorre ni elimina eventos del repositorio compartido de la aplicación.

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository


async def forget_resolved(repository: IFailedJobRepository, failed_id: str):
    return await repository.forget(failed_id)
```

<a id="failed-repository-close"></a>

### close: reiniciar la marca de preparación del repositorio

```text
async close() -> None
```

No recibe argumentos. La implementación nativa reinicia su marca de esquema preparado. **No desconecta la conexión DB compartida**, elimina filas ni desactiva permanentemente el repositorio. Una operación posterior vuelve a asegurar el esquema.

El cierre de aplicación normalmente coordina esto mediante el manager. La prueba cierra solo los recursos que crea:

La prueba completa usa estas operaciones sobre un repositorio SQL temporal propio; nunca recorre ni elimina eventos del repositorio compartido de la aplicación.

El contrato y el repositorio SQL admiten `await repo.find(failed_id=failure.id)` y `await repo.forget(failed_id=failure.id)`. Pasa el ID del registro de fallo por nombre o posición. La implementación SQL también acepta el alias `failure_id`. Si usas ambos nombres o pasas un valor que no sea de tipo `str`, obtendrás `TypeError`. El método `record` recibe `BaseException` y `JobContext.fail` recibe `Exception`. Consulta la [referencia de API](/es/queues/api-reference).

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository


async def close_test_repository(repository: IFailedJobRepository):
    await repository.close()
```

<a id="failed-job"></a>

## Campos de FailedJob y evidencia sensible

Este `msgspec.Struct` inmutable, con argumentos exclusivamente por nombre, tiene diez campos obligatorios:

```text
FailedJob(
    *,
    id: str,
    job_id: str,
    connection: str,
    queue: str,
    payload: bytes,
    exception_type: str,
    exception_message: str,
    traceback: str,
    failed_at: float,
    attempts: int,
)
```

| Campo | Significado |
| --- | --- |
| `id` | Identificador estable de este evento/token de fallo. |
| `job_id` | ID original del despacho, conservado al reintentar manualmente. |
| `connection` | Conexión lógica de colas en la que ocurrió el fallo. |
| `queue` | Canal lógico. |
| `payload` | Bytes del sobre original, con estado serializado y política de reintentos. |
| `exception_type` | Nombre de clase de excepción cualificado con su módulo en el repositorio nativo. |
| `exception_message` | `str(exception)`, sin ocultamiento automático de información. |
| `traceback` | Excepción formateada y traceback disponible, sin ocultamiento automático. |
| `failed_at` | Segundos epoch del reloj. |
| `attempts` | Conteo de reservas asociado al evento registrado. |

Los payloads, mensajes y tracebacks pueden contener datos de negocio o secretos. El repositorio no los sanea automáticamente ni proporciona un hook de notificación de fallos. Restringe el acceso a los endpoints de inspección y aplica tu política de retención; eliminar un evento también elimina su evidencia de recuperación.

Esta API no tiene un comando de depuración automática de registros antiguos. El worker ofrece las excepciones ordinarias al runtime de excepciones; `orionis.queues.worker` sirve como log alternativo cuando la captura no devuelve un recibo. Inspecciona el handler de excepciones configurado y los logs disponibles además de los registros durables cuando no esté disponible el propio almacenamiento de fallos.

Estos datos solo sirven para probar los campos de presentación. Para reintentos usa una carga serializada real.

```python
from orionis.queues.entities.failed_job import FailedJob

failure = FailedJob(
    id="failure-42",
    job_id="export-42",
    connection="queues_demo",
    queue="queues_demo",
    payload=b"{}",
    exception_type="ValueError",
    exception_message="Invalid report id",
    traceback="",
    failed_at=1_750_000_000.0,
    attempts=2,
)
assert failure.id != failure.job_id
```
