---
title: "Formas de ejecución de jobs"
description: "Ejecución inmediata, colas persistentes, workers continuos y procesamiento acotado de jobs."
editUrl: true
lastUpdated: false
---

Elige el modo de ejecución entre las conexiones de cola que ya tiene la aplicación. Los ejemplos literales con `queues_demo` son la [comprobación SQL aislada opcional](/es/queues#queues-demo), no sustituyen su predeterminado. Para reproducir esos comandos exactamente, usa su job/perfil propios; en otro caso selecciona la conexión existente y una política de job compatible. El driver `sync` también exige `timeout < retry_after` y usa la duración de reserva del job cuando este la define.

## Elegir dónde se ejecuta el trabajo

La API es async en todos los drivers. Eso no significa que todo envío utilice otro proceso: el backend determina cuándo se ejecuta `handle()`.

| Modalidad | Qué espera el productor al enviar un job nuevo | Qué ejecuta el job |
| --- | --- | --- |
| `sync` | La ejecución completa del intento. | El proceso y event loop que realiza el envío. |
| `database` | La inserción persistente del mensaje. | Un worker que consume la misma tabla y canal. |
| `redis` | La escritura del mensaje en Redis. | Un worker que consume el mismo namespace y canal. |

Con [jobs únicos](/es/queues/jobs-and-dispatch#jobs-unicos), un envío duplicado devuelve el ID del job que tiene la clave sin esperar a que termine. `database` y `redis` coordinan los envíos entre procesos que comparten la misma cola.

En `sync`, la clave solo protege llamadas simultáneas a la misma instancia del driver. Dos llamadas consecutivas con `await` ejecutan el job dos veces. Con `unique_until_processing=True`, la ejecución inmediata deja sin efecto la deduplicación.

Database depende de la durabilidad de la base configurada; una SQLite en memoria no sobrevive al proceso. Redis depende de su configuración de persistencia y recuperación. Consulta [drivers y persistencia](/es/queues/drivers-and-configuration).

## Ejecutar inmediatamente con sync

Selecciona explícitamente la conexión sync existente:

```shell
uv run --no-sync orionis queues:demo sync
```

El driver serializa el estado, prepara una reserva con un intento y pasa por `Worker.execute(raise_errors=True)`: se aplican el scope, la inyección de `handle()` y el timeout. Si termina correctamente devuelve el ID; una excepción de ejecución se registra como fallo cuando es posible y se propaga al productor. No utiliza el presupuesto normal de reintentos automáticos, no conserva una cola pendiente y rechaza `delay()` distinto de cero o `JobContext.release()`.

Sirve cuando necesitas que la operación termine antes de continuar, manteniendo la estructura de un job. No reduce el tiempo de una petición que espera ese trabajo ni crea un worker separado.

## Enviar ahora y procesar después

Para `database` o `redis`, productor y consumidor deben compartir configuración, canal y clases importables de jobs. Por ejemplo:

```shell
uv run --no-sync orionis queues:demo dispatch
```

Un envío correcto devuelve el ID antes de ejecutar `handle()`. La demora solo establece desde cuándo puede reservarse el mensaje; no garantiza su hora exacta de ejecución. Sin un worker, el mensaje permanece pendiente.

```mermaid
sequenceDiagram
    accTitle: Envío persistente y ejecución independiente
    participant P as Productor
    participant Q as Database o Redis
    participant W as Worker
    participant J as Job.handle
    P->>Q: await dispatch y guardar envelope
    Q-->>P: ID del job
    W->>Q: Reservar mensaje disponible
    Q-->>W: Payload, intento, token y vencimiento
    W->>J: Nuevo scope e inyección de servicios
    J-->>W: Terminar o lanzar excepción
    W->>Q: Borrar, liberar o gestionar fallo
```

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_later(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo").delay(30)
```

## Worker continuo mediante CLI

Desde la raíz del proyecto, en otro proceso:

```shell
uv run --no-sync orionis queue:work queues_demo --queue queues_demo --concurrency 2
```


El comando permanece activo esperando mensajes. La concurrencia es un número de consumidores async dentro del proceso; no crea ese número de procesos ni convierte operaciones Python bloqueantes en trabajo paralelo de CPU. El [manual del worker](/es/queues/workers#command-work) explica todos los argumentos, señales y valores predeterminados.

## Procesamiento acotado mediante CLI

Para procesar mensajes disponibles y salir cuando no haya ninguno listo:

```shell
uv run --no-sync orionis queue:work queues_demo --queue queues_demo --stop-when-empty
```


Para limitar el número de reservas procesadas:

```shell
uv run --no-sync orionis queue:work queues_demo --queue queues_demo --max-jobs 100 --stop-when-empty
```

`--stop-when-empty` puede terminar aunque existan mensajes demorados o reservados por otro consumidor. `--max-jobs` cuenta intentos reservados, no jobs únicos ni éxitos. Una salida correcta del comando no demuestra que todas las operaciones de negocio hayan tenido éxito: inspecciona los [fallos definitivos](/es/queues/failures-and-retries).

## Controlar el worker desde un componente async

Guarda este comando completo en `app/console/commands/queues_drain_demo_command.py`. El CLI arranca la aplicación e inyecta su manager; la conexión y los recursos siguen teniendo el ciclo de vida existente.

```python
"""Consume the demonstration channel using the native application manager."""

from orionis.console.base.command import BaseCommand
from orionis.queues.contracts.manager import IQueueManager


class QueuesDrainDemoCommand(BaseCommand):
    """Drain ready demonstration attempts through a bounded worker."""

    signature: str = "queues:drain-demo"
    description: str = "Consume up to ten ready demonstration reservations."

    async def handle(self, manager: IQueueManager) -> int:
        """Create and await a worker without taking over application shutdown.

        Parameters
        ----------
        manager : IQueueManager
            Native queue manager injected by the command runtime.

        Returns
        -------
        int
            Zero after a clean bounded run.
        """
        worker = await manager.worker(
            "queues_demo", queues=("queues_demo",), concurrency=1,
        )
        processed = await worker.run(stop_when_empty=True, max_jobs=10)
        self.info(f"Processed {processed} attempt(s).", timestamp=False)
        return 0
```

```shell
uv run --no-sync orionis queues:drain-demo
```

`worker()` crea el runtime y `run()` lo ejecuta. Un componente que ejecute `run()` continuamente debe supervisar su tarea, llamar al método síncrono `worker.stop()` cuando corresponda y esperar la tarea antes del apagado. Las señales del CLI nativo ya coordinan esa parada; consulta [workers](/es/queues/workers#worker-stop). La parada permite completar intentos activos y no revierte efectos.

`Worker.execute(reserved)` requiere un claim real del driver: no reserva ni inicia un bucle. La [prueba aislada de transiciones](/es/queues/failures-and-retries#isolated-transitions) muestra una llamada completa con reserva y limpieza propias.

Usa el mismo controlador que reservó el trabajo.

```python
from orionis.queues.worker import Worker
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues.entities.reserved_job import ReservedJob


async def process_reserved(worker: Worker, driver: IQueueDriver, reserved: ReservedJob, ready: bool):
    if not ready:
        return await driver.release(reserved, delay=10)
    await worker.execute(reserved, raise_errors=True)
    return True
```

```python
from orionis.queues.worker import Worker


def request_shutdown(worker: Worker):
    worker.stop()
```

## Relación con tareas de respuesta y programación

Una [tarea después de responder](/es/queues/background-tasks/response-tasks) se ejecuta en el proceso de la aplicación y no equivale por sí sola a un mensaje persistente. Puede enviar un job a Database o Redis, pero el envío también debe completarse y el worker debe estar activo.

El [programador de tareas](/es/console/task-scheduling) decide cuándo invocar un comando o callback. Si este envía jobs, sus consumidores continúan siendo independientes: programar el envío no arranca `queue:work` automáticamente.

Llamar directamente a `job.handle()` tampoco pasa por serialización, reservas, políticas, scopes ni gestión de fallos de la cola. Para esas garantías utiliza `await Queue.dispatch(job)` y el backend adecuado.
