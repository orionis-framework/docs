---
title: "Escribir y enviar jobs"
description: "Evita jobs duplicados en Orionis con claves de texto o enteras. Configura la unicidad y los tiempos por clase o al hacer el dispatch."
editUrl: true
lastUpdated: false
---

Un job representa una unidad de trabajo con datos propios y un método `handle()` asíncrono. El productor construye la instancia y envía sus datos; el consumidor reconstruye ese estado y ejecuta `handle()` mediante el contenedor. La conexión determina si esto sucede durante el envío (`sync`) o en un worker separado (`database` o `redis`).

Puedes [evitar jobs duplicados](#jobs-unicos) con `await Queue.dispatch(job, unique_id="informe:42")`. La unicidad es opcional. Si la omites tanto en la clase como en el envío, cada llamada independiente a `dispatch()` puede crear un mensaje.

:::note[Antes de activar la unicidad]
Para colas SQL, prepara [las tablas de colas](/es/queues/drivers-and-configuration#command-migrate) con `uv run orionis queue:migrate`. Reinicia primero todos los workers, incluidos los procesos que reintentan o eliminan jobs. Después despliega los productores con las mismas dependencias y activa la unicidad. Los mensajes sin clave siguen procesándose por separado.

Los [tiempos por envío](#per-job-timing) y `BaseJob.retry_after` funcionan de forma independiente a la unicidad. Comprueba la versión de cada proceso con `uv run --no-sync python -c "from orionis.metadata import VERSION; print(VERSION)"`.
:::

<a id="job-construction"></a>

## Estructura y política del job

Importa `BaseJob` desde `orionis.queues` y extiéndelo con una clase concreta, importable y definida fuera de funciones locales. `BaseJob` no recibe argumentos propios de construcción; cada job declara su `__init__()` para guardar los datos que necesitará después.

`__slots__` declara campos de instancia y evita un diccionario de atributos cuando la jerarquía tampoco lo aporta. Las anotaciones públicas también declaran campos persistentes; los slots y las anotaciones heredadas se recogen conjuntamente. `ClassVar` excluye los atributos de clase del estado serializado de la instancia.

| Opción de clase | Valor en `BaseJob` | Uso |
| --- | --- | --- |
| `tries: ClassVar[int \| None]` | `None` | Máximo de reservas/intentos. Un entero positivo; `True` y `False` no son válidos. |
| `timeout: ClassVar[float \| None]` | `None` | Tiempo de ejecución positivo y finito, en segundos. |
| `retry_after: ClassVar[float \| None]` | `None` | Duración positiva y finita de la reserva, en segundos. |
| `backoff: ClassVar[tuple[float, ...] \| None]` | `None` | Tupla no vacía de demoras finitas y no negativas entre intentos. |
| `unique: ClassVar[bool]` | `False` | Mantiene la clave hasta que se elimina el mensaje. |
| `unique_until_processing: ClassVar[bool]` | `False` | Activa la unicidad y libera la clave en la primera reserva. |

En `tries`, `timeout` y `backoff`, `None` selecciona los valores predeterminados de `queue.worker` al enviar el job. Son `3`, `60.0` y `(0.0,)`, respectivamente. La plantilla generada establece `timeout=30.0` y `backoff=(1.0, 5.0)`.

Define `retry_after` en la clase o [al enviar el job](#per-job-timing) para guardar en el envelope la duración de la reserva de cada intento. Si ambos lo omiten, el driver usa el valor predeterminado de la conexión al reservar el job. Declara las opciones de política en la clase. Para las opciones de unicidad, usa una asignación simple o una anotación `ClassVar`.

<a id="job-handle"></a>

### `async handle(...) -> None`

Es el punto de entrada obligatorio. El contrato base declara `async handle(self) -> None`; tu implementación puede incorporar parámetros tipados que el contenedor resolverá durante la ejecución, como el `ILogger` de la plantilla.

El worker espera a que `handle()` termine. Su valor de retorno no es un resultado recuperable de la cola: al finalizar correctamente se confirma y elimina el trabajo, salvo que `JobContext` haya efectuado otra transición. Lanza una excepción para que el worker aplique la política de errores, o utiliza los controles explícitos de [`JobContext`](/es/queues/workers).

Después de añadir la clase siguiente, prueba su manejador en un espacio temporal de la aplicación.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.foundation.contracts.application import IApplication
from uuid import uuid4


async def test_export(app: IApplication):
    job = QueuesDemoJob(str(uuid4()))
    await job.handle(app)
```

<a id="job-retryuntil"></a>

### `retryUntil() -> float | None`

Devuelve un instante absoluto Unix en segundos, o `None` para no establecer una fecha límite adicional. El manager llama a este método al enviar y persiste el resultado. El worker verifica la fecha antes de ejecutar y antes de programar un reintento.

La fecha límite y `tries` se aplican a la vez. Un plazo vencido puede impedir incluso el primer intento. Si decides el plazo al crear el job, guarda la fecha como un número finito de segundos desde el inicio de la época Unix.

```python
from orionis.queues import BaseJob


def submission_deadline(job: BaseJob):
    return job.retryUntil()
```

### Relación entre timeout, backoff y reserva

Al enviar, el gestor toma cada opción del envío, de la clase o de la configuración, en ese orden. El worker lee la política guardada en el mensaje y usa la reserva de la conexión si el mensaje omite `retry_after`. Ambos exigen `timeout < retry_after`. El worker también limita la ejecución al 95 % del tiempo restante de la reserva, incluida la resolución de dependencias.

El backoff de la primera excepción usa el primer elemento de la tupla; las siguientes avanzan y repiten el último si faltan valores. `tries` cuenta reservas, incluida la primera, no solamente reintentos. Consulta [reintentos y fallos](/es/queues/failures-and-retries) para la decisión completa.

## Datos en el constructor, servicios en `handle()`

Este job completo ilustra el estado del constructor y la inyección durante la ejecución. Para los comandos opcionales posteriores, usa el [perfil SQL aislado](/es/queues#queues-demo) o adapta su conexión/canal a un backend existente. El propio job no necesita otra aplicación ni sustituir la configuración global. Reserva sus archivos y el espacio de nombres de resultados antes de añadirlo.

Guarda este módulo completo en `app/jobs/queues_demo_job.py` (o bajo la ruta `app_jobs` real):

```python
"""Write one application-owned queue demonstration result."""

from typing import ClassVar
from uuid import UUID
from orionis.foundation.contracts.application import IApplication
from orionis.queues import BaseJob


class QueuesDemoJob(BaseJob):
    """Write a stable result for a demonstration identifier."""

    __slots__ = ("record_id",)
    record_id: str
    tries: ClassVar[int] = 3
    timeout: ClassVar[float] = 10.0
    backoff: ClassVar[tuple[float, ...]] = (1.0, 5.0)

    def __init__(self, record_id: str) -> None:
        """Store the result identifier.

        Parameters
        ----------
        record_id : str
            UUID belonging to this demonstration run.

        Returns
        -------
        None
            Retain primitive state for serialization.
        """
        self.record_id = str(UUID(record_id))

    async def handle(self, app: IApplication) -> None:
        """Write the same content when an attempt is repeated.

        Parameters
        ----------
        app : IApplication
            Existing application injected into this attempt.

        Returns
        -------
        None
            Leave a local result for the verification command.
        """
        record_id = str(UUID(self.record_id))
        directory = app.path("storage") / "framework" / "queues-demo" / "results"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f"{record_id}.txt").write_text("done\n", encoding="utf-8")
```

El productor ejecuta el constructor normalmente. El consumidor restaura `record_id` mediante `object.__new__` y asignación de campos: no ejecuta `__init__`. Por eso `handle()` vuelve a validar el UUID. Solo ese string viaja en el mensaje; `IApplication` se resuelve mediante DI durante cada intento, dentro de un scope aislado. Otros servicios concretos pueden recibir sus propias dependencias por constructor.

La ruta local sale de `app.path("storage")`. Al reutilizar un UUID de registro se escribe el mismo contenido en el mismo archivo. Es una demostración de efecto repetible, no una operación atómica con la confirmación del backend. No almacenes clientes, modelos vivos, requests ni credenciales en el job. Una llamada Python directa a `handle` no activa el runtime de colas.

<a id="per-job-timing"></a>

### Enviar la misma instancia dos veces a una cola

Este ejemplo deja la unicidad desactivada y llama a `Queue.dispatch()` una vez por mensaje. El primer envío usa argumentos por nombre y el segundo encadena métodos de `PendingDispatch`. Cada envío tiene sus propios tiempos e ID. Ambos usan la misma instancia de `QueuesDemoJob` y heredan `tries=3`.

```python
from uuid import uuid4
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.support.facades import Queue


async def submit_twice() -> tuple[str, str]:
    job = QueuesDemoJob(str(uuid4()))

    slow = (
        Queue.dispatch(job, timeout=180, retry_after=210, backoff=240)
        .onConnection("queues_demo")
        .onQueue("queues_demo")
    )
    quick = (
        Queue.dispatch(job)
        .onConnection("queues_demo")
        .onQueue("queues_demo")
        .timeout(10)
        .retryAfter(30)
        .backoff(5)
    )
    return await slow, await quick
```

Llama a `await submit_twice()` desde un comando async con el [perfil SQL aislado](/es/queues#queues-demo). Ambos mensajes contienen el mismo ID de registro. Como el ejemplo escribe dos veces el mismo contenido, usa los dos ID devueltos para distinguir los envíos.

| Envío | Límite de ejecución | Reserva desde el inicio de cada intento | Espera tras un fallo reintentable o timeout |
| --- | --- | --- | --- |
| `slow` | 180 s | 210 s | 240 s |
| `quick` | 10 s | 30 s | 5 s |

**La espera puede superar la duración de la reserva.** Si falla `slow`, el worker libera la reserva y programa el siguiente intento para 240 segundos después del fallo. Si el worker se cae sin liberarla, otro puede recuperar el mensaje a los 210 segundos desde la reserva original, sin sumar los 240 segundos.

Las opciones pertenecen al envío. Una nueva llamada a `Queue.dispatch(job)` vuelve a heredar los valores de la clase. Esperar dos veces el mismo `PendingDispatch` devuelve el mismo ID y envía un único mensaje.

### Definir valores predeterminados por clase

Para probar dos políticas con el mismo `handle()`, guarda este módulo en `app/jobs/report_jobs.py` junto a `QueuesDemoJob`. Llama a `await submit_reports()` desde un comando async con el [perfil SQL aislado](/es/queues#queues-demo) y un worker que consuma `queues_demo`.

```python
from uuid import uuid4
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.support.facades import Queue


class BatchReportJob(QueuesDemoJob):
    tries = 3
    timeout = 180.0
    retry_after = 210.0
    backoff = (240.0,)


class QuickReportJob(QueuesDemoJob):
    tries = 3
    timeout = 10.0
    retry_after = 30.0
    backoff = (5.0,)


async def submit_reports() -> None:
    for job_type in (BatchReportJob, QuickReportJob):
        await (
            Queue.dispatch(job_type(str(uuid4())))
            .onConnection("queues_demo")
            .onQueue("queues_demo")
        )
```

Tras un fallo reintentable o un timeout, `BatchReportJob` vuelve a estar disponible a los 240 segundos y `QuickReportJob` a los 5. Cada uno admite hasta dos reintentos. Si el worker cae sin liberar el job, la reserva vence a los 210 o 30 segundos **desde el inicio del intento**. El driver puede entonces recuperar el job sin sumar `backoff`.

<a id="jobs-unicos"></a>

## Evitar envíos duplicados con jobs únicos

Si dos peticiones solicitan la misma exportación, usa una clave estable para ese trabajo. Mientras haya un job activo con esa clave, **el segundo envío devuelve el UUID del primero y conserva el mensaje original**. El primer envío decide los datos, la demora, los tiempos de reintento y cuándo se libera la clave.

### Elegir la clave al hacer el dispatch

Prueba este ejemplo desde un comando asíncrono con el [perfil SQL de demostración](/es/queues#queues-demo) y sin un worker consumiendo el canal durante la prueba. Puedes indicar la clave con `unique_id` o encadenar `.unique()`.

```python
from uuid import uuid4

from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.support.facades import Queue


async def submit_once() -> str:
    record_id = str(uuid4())
    key = f"export:{record_id}"

    first = await (
        Queue.dispatch(QueuesDemoJob(record_id), unique_id=key, backoff=240)
        .onConnection("queues_demo")
        .onQueue("queues_demo")
    )
    second = await (
        Queue.dispatch(QueuesDemoJob(record_id))
        .onConnection("queues_demo")
        .onQueue("queues_demo")
        .unique(key)
        .backoff(5)
    )
    assert second == first
    return first
```

Llama a `await submit_once()`. Queda un solo mensaje y, si falla, su primer reintento espera **240 segundos**. La segunda llamada no cambia la espera a 5 segundos. El ejemplo genera un UUID para simular un registro nuevo. En tu aplicación, reutiliza el identificador del registro en todas las peticiones que correspondan al mismo trabajo.

La clave tiene en cuenta la **conexión, la cola, la clase del job y el identificador con su tipo**. Se admiten enteros, incluido `0`, y cadenas UTF-8 con al menos un carácter distinto de un espacio en blanco. `42` y `"42"` identifican trabajos diferentes. Si cada organización tiene su propia numeración, incluye también el identificador de la organización, por ejemplo `f"tenant:{tenant_id}:report:{report_id}"`.

### Definir la unicidad en la clase

Para que todos los productores apliquen la misma regla, guarda esta subclase en `app/jobs/unique_export_job.py`. Hereda el constructor y el método `handle()` del ejemplo anterior.

```python
from typing import ClassVar

from app.jobs.queues_demo_job import QueuesDemoJob


class UniqueExportJob(QueuesDemoJob):
    __slots__ = ()
    unique: ClassVar[bool] = True

    def uniqueId(self) -> str:
        return self.record_id
```

Con esa clase, `await Queue.dispatch(UniqueExportJob(record_id))` aplica la regla automáticamente. En una clase que hereda directamente de `BaseJob`, activar `unique = True` sin sobrescribir `uniqueId()` agrupa todas las instancias de la clase en una misma conexión y cola. El método devuelve `None` por defecto. La [plantilla de make:job](#generator) ya lo sobrescribe para devolver `record_id`.

### Elegir cuándo aceptar otro envío

| Necesidad | Opción de clase o de envío | Método fluido |
| --- | --- | --- |
| Mantener un único job mientras está pendiente, en ejecución o esperando un reintento | `unique=True` | `.unique(key)` |
| Permitir otro envío en cuanto un worker reserve el primero | `unique_until_processing=True` | `.uniqueUntilProcessing(key)` |
| Omitir la regla de la clase para un envío independiente | `unique=False` | `.unique(enabled=False)` |

Por ejemplo, `await Queue.dispatch(job, unique_id=42, unique_until_processing=True)` equivale a `await Queue.dispatch(job).uniqueUntilProcessing(42)`.

Con `unique=True` y `unique_until_processing=False`, la clave se libera al eliminar el mensaje por éxito, borrado explícito, fallo definitivo o vaciado de la cola. Una demora, un `release()` o el vencimiento de la reserva mantienen la clave. Con `unique_until_processing=True` se libera al reservar, antes de entrar en `handle()`. El job original puede coincidir con el siguiente y sus reintentos no recuperan la clave.

Con `database` o `redis` los productores comparten la clave en el backend. Con `sync` solo se agrupan ejecuciones simultáneas en la misma instancia del driver. Dos llamadas consecutivas con `await` se ejecutan ambas. Con `sync` y `unique_until_processing=True` cada llamada se ejecuta de inmediato, incluso cuando las llamadas se solapan. Como la reserva de un worker puede vencer y el mismo mensaje puede volver a ejecutarse, mantén los efectos de `handle()` idempotentes.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def until_reserved(queue: IQueueManager, job: BaseJob, key: str):
    return await queue.dispatch(job).onConnection("queues_demo").uniqueUntilProcessing(key)
```

<a id="enviar-desde-un-controlador"></a>

## Comprobación opcional desde la consola

Un controlador inicializado puede devolver el ID después de esperar el envío; registra su acción en las rutas existentes del proyecto. Para ejecutar y comprobar este ejemplo sin añadir una ruta HTTP, utiliza el comando nativo completo siguiente en `app/console/commands/queues_demo_command.py`. El descubrimiento de comandos y las rutas console existentes se mantienen. No se crea otra `Application`.

```python
"""Exercise dispatch and verification through the existing console lifecycle."""

from typing import ClassVar
from uuid import UUID, uuid4
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.console.args.argument import Argument
from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.queues.contracts.manager import IQueueManager


class QueuesDemoCommand(BaseCommand):
    """Submit or verify a local demonstration job."""

    signature: str = "queues:demo"
    description: str = "Submit or verify an isolated queue demonstration."
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="action", type_=str, choices=["dispatch", "sync", "verify"]),
        Argument(name_or_flags="--record-id", type_=str, default=None, dest="record_id"),
        Argument(name_or_flags="--delay", type_=float, default=0.0),
    ]

    async def handle(self, manager: IQueueManager, app: IApplication) -> int:
        """Dispatch once or inspect a result owned by this run.

        Parameters
        ----------
        manager : IQueueManager
            Native queue manager injected by the console.
        app : IApplication
            Existing application with its configured storage path.

        Returns
        -------
        int
            Zero on success, or one when verification finds no result.
        """
        action = self.getArgument("action")
        supplied = self.getArgument("record_id")
        if action == "verify" and supplied is None:
            self.error("verify requires --record-id", timestamp=False)
            return 1
        record_id = str(UUID(supplied)) if supplied else str(uuid4())
        path = app.path("storage") / "framework" / "queues-demo" / "results" / f"{record_id}.txt"
        if action == "verify":
            if not path.exists() or path.read_text(encoding="utf-8") != "done\n":
                self.error(f"No result: {record_id}", timestamp=False)
                return 1
            self.success(f"Result ready: {record_id}", timestamp=False)
            return 0
        connection = "sync" if action == "sync" else "queues_demo"
        pending = (
            manager.dispatch(QueuesDemoJob(record_id))
            .onConnection(connection)
            .onQueue("queues_demo")
            .delay(self.getArgument("delay"))
        )
        job_id = await pending
        if await pending != job_id:
            raise AssertionError("Repeated await must return the original job ID")
        self.info(f"record_id={record_id} job_id={job_id}", timestamp=False)
        return 0
```

Ejecuta cada línea desde la raíz del proyecto. Copia el `record_id` que imprime el primer comando; sustituye `RECORD_UUID` por ese valor. Si no hay otro worker consumiendo este canal, la primera verificación devuelve `1` porque aún no existe el resultado; después del worker devuelve `0`. Cada línea inicia un proceso independiente.

```shell
uv run --no-sync orionis queues:demo dispatch
uv run --no-sync orionis queues:demo verify --record-id RECORD_UUID
uv run --no-sync orionis queue:work queues_demo --queue queues_demo --stop-when-empty --max-jobs 1
uv run --no-sync orionis queues:demo verify --record-id RECORD_UUID
```

Un ID de despacho confirma la aceptación por el driver, no la finalización del trabajo. El job debe seguir siendo importable en el nuevo proceso. Conserva o elimina únicamente el archivo de resultado del UUID que acabas de crear. No vacíes colas compartidas para reiniciar la demostración.

### Enviar con el servicio inyectado

El método `handle(manager: IQueueManager, app: IApplication)` del comando recibe ambos servicios del contenedor. La fachada equivalente se importa desde `orionis.support.facades`: `Queue.dispatch(job)` devuelve la misma operación configurable. El provider nativo registra manager/serializer y fija la fachada durante el arranque. Para inyectar el manager por constructor consulta [servicio e inyección](/es/queues/manager-and-injection).

<a id="pending-construction"></a>

## Referencia de `PendingDispatch`

`Queue.dispatch(job, *, timeout=None, retry_after=None, backoff=None, unique=None, unique_id=None, unique_until_processing=None) -> PendingDispatch` es síncrono. Conserva la instancia y devuelve una operación configurable. Construirla no serializa el job, no abre el backend y no envía nada. Una instancia que no herede de `BaseJob` produce `QueueConfigurationError` inmediatamente.

Normalmente basta con `dispatch()`. Si construyes `PendingDispatch(submit, job, *, unique=None, unique_id=None, unique_until_processing=None)` directamente, el callback async recibe cuatro argumentos posicionales `(job, connection, queue, delay)` y devuelve el ID del job. Las opciones explícitas de tiempo y unicidad se pasan por nombre. Por ejemplo, `.retryAfter(30).backoff(5)` también pasa `retry_after=30.0` y `backoff=(5.0,)`. El callback debe aceptar las opciones utilizadas.

<a id="pending-onconnection"></a>

### `onConnection(name: str) -> PendingDispatch`

Selecciona una **conexión configurada**, no directamente un driver. Devuelve el mismo objeto para continuar la cadena. Si se omite, al enviar se usa `queue.default`. La existencia de la conexión se comprueba al enviar; un nombre sintácticamente inválido se rechaza al configurar la opción.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo")
```

<a id="pending-onqueue"></a>

### `onQueue(name: str) -> PendingDispatch`

Selecciona un canal lógico dentro de la conexión. No hace falta declararlo previamente en un registro de colas. Si se omite, se usa la propiedad `queue` de la conexión seleccionada.

Los nombres de conexiones y colas tienen entre 1 y 128 caracteres, comienzan con una letra ASCII o un dígito, y admiten después letras ASCII, dígitos, `.`, `_` y `-`. No se recortan espacios ni se convierten a minúsculas. Por ejemplo, `reports.high` es válido y `reports:high`, `../reports` o `monthly reports` no lo son.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo").onQueue("queues_demo")
```

<a id="pending-delay"></a>

### `delay(seconds: float) -> PendingDispatch`

Establece una demora finita y no negativa, relativa al momento del envío. Acepta `int` o `float`, pero no booleanos. El valor inicial es `0.0`; llamadas sucesivas sustituyen la demora.

Prueba el comando completo con `uv run --no-sync orionis queues:demo dispatch --delay 2`. En `database` y `redis` determina cuándo estará disponible el mensaje; no programa una ejecución exacta en ese instante. `sync` rechaza toda demora diferente de cero mediante `QueueDispatchError`. Cero significa disponible inmediatamente, y solo `sync` lo ejecuta durante ese mismo envío.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo").delay(30)
```

<a id="pending-timing"></a>

### Tiempos de ejecución y reintento por envío

La fachada e [`IQueueManager.dispatch()`](/es/queues/manager-and-injection#manager-dispatch) aceptan las mismas opciones por nombre. Los métodos equivalentes devuelven el mismo `PendingDispatch` para seguir encadenando llamadas.

| Argumento | Método | Valores admitidos en segundos |
| --- | --- | --- |
| `timeout` | `.timeout(180)` | Límite de ejecución positivo y finito. |
| `retry_after` | `.retryAfter(210)` | Duración positiva y finita de la reserva. |
| `backoff` | `.backoff(240)` | Una demora finita no negativa o una tupla o lista no vacía de esas demoras. La operación copia los valores a una tupla. |

Cada opción se resuelve por separado. Si omites el argumento o pasas `None`, se usa el valor de la clase. Si tampoco está definido, `timeout` y `backoff` provienen del worker y `retry_after` de la conexión. Cuando repites una opción, prevalece el último valor. Por ejemplo, `Queue.dispatch(job, backoff=240).backoff([5, 15])` usa `(5.0, 15.0)` para ese mensaje.

Cada valor se valida de inmediato. Los booleanos son inválidos. Al hacer `await`, el manager ya conoce ambos tiempos efectivos y comprueba que `timeout < retry_after`. Una opción inválida produce `QueueConfigurationError`.

```python
from orionis.queues import JobContext


async def defer_attempt(context: JobContext):
    await context.release(delay=60)
```

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo").timeout(10).retryAfter(90).backoff([5, 20])
```

<a id="pending-unique"></a>

### Unicidad por envío

- `.unique(identifier=None, *, enabled=True)` mantiene la clave hasta que se elimine el job.
- `.uniqueUntilProcessing(identifier=None, *, enabled=True)` la libera en la primera reserva.
- Ambos métodos devuelven el mismo `PendingDispatch`. El último método selecciona el modo. Si omites el identificador, conserva la clave explícita anterior o usa `job.uniqueId()`. Pasar `enabled=False` borra la clave explícita y desactiva la unicidad para este envío.

En `Queue.dispatch()`, `unique_id` activa la unicidad y sustituye a `job.uniqueId()`. Con `unique=True` se hereda el modo de la clase, salvo que también indiques `unique_until_processing`. Usa `unique=True, unique_until_processing=False` para mantener la clave hasta el final aunque la clase la libere al reservar.

Combinar `unique=False` con un identificador explícito o con `unique_until_processing=True` produce `QueueConfigurationError`. Los indicadores solo aceptan booleanos. Los identificadores rechazan booleanos, decimales y cadenas vacías o compuestas solo de espacios. Las opciones explícitas se validan al configurarlas y el resultado de `uniqueId()` al hacer `await`.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob, key: str):
    return await queue.dispatch(job).onConnection("queues_demo").unique(key)
```

<a id="pending-__await__"></a>

### `__await__() -> Generator[object, None, str]`

Usa `await pending`: este protocolo llama al callback una sola vez y devuelve el identificador `str`. No hay un método terminal `send`, ni un destructor que envíe automáticamente.

El comando anterior espera dos veces el mismo objeto y comprueba que el ID no cambia. La prueba siguiente comprueba el comportamiento concurrente y la cancelación sin acceder a un backend. Guárdala en `tests/test_queue_pending.py`:

```python
# ruff: noqa: PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Verify deferred submission and serialization without business effects."""

from __future__ import annotations
import asyncio
from orionis.queues import BaseJob, PendingDispatch
from orionis.queues.exceptions import QueueDispatchError, QueuePayloadError
from orionis.queues.serializer import JobSerializer
from orionis.test import TestCase


class PayloadJob(BaseJob):
    """Keep postponed primitive annotations available to the serializer."""

    __slots__ = ("value",)
    value: int

    def __init__(self, value: int) -> None:
        """Store the supplied value for a round trip.

        Parameters
        ----------
        value : int
            Primitive value validated during encoding.

        Returns
        -------
        None
            Retain the declared field.
        """
        self.value = value

    async def handle(self) -> None:
        """Complete without external effects.

        Returns
        -------
        None
            Keep this serializer fixture inert.
        """


class TestQueuePending(TestCase):
    """Check one submission, cancellation ownership and strict restoration."""

    async def testOneShotAndCancellation(self) -> None:
        """Share one result and retain the initiating cancellation.

        Returns
        -------
        None
            Assert that repeated awaits never resubmit.
        """
        calls: list[tuple[str | None, str | None, float]] = []
        entered, finish = asyncio.Event(), asyncio.Event()

        async def submit(
            job: BaseJob, connection: str | None, queue: str | None, delay: float,
        ) -> str:
            """Wait for the test to authorize a controlled result.

            Parameters
            ----------
            job : BaseJob
                Inert job supplied by the pending dispatch.
            connection : str | None
                Selected connection name.
            queue : str | None
                Selected channel name.
            delay : float
                Initial availability delay.

            Returns
            -------
            str
                Stable identifier for this fake submission.
            """
            self.assertIsInstance(job, PayloadJob)
            calls.append((connection, queue, delay))
            entered.set()
            await finish.wait()
            return "controlled-id"

        pending = (
            PendingDispatch(submit, PayloadJob(7))
            .onConnection("queues_demo")
            .onQueue("queues_demo")
            .delay(2.0)
        )
        self.assertEqual(calls, [])
        initiator = asyncio.ensure_future(pending)
        await entered.wait()
        follower = asyncio.ensure_future(pending)
        await asyncio.sleep(0)
        follower.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await follower
        self.assertFalse(initiator.done())
        finish.set()
        self.assertEqual(await initiator, "controlled-id")
        self.assertEqual(await pending, "controlled-id")
        self.assertEqual(calls, [("queues_demo", "queues_demo", 2.0)])
        with self.assertRaises(QueueDispatchError):
            pending.delay(0.0)

        entered.clear()
        finish.clear()
        cancelled = PendingDispatch(submit, PayloadJob(8))
        owner = asyncio.ensure_future(cancelled)
        await entered.wait()
        owner.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await owner
        with self.assertRaises(asyncio.CancelledError):
            await cancelled
        self.assertEqual(len(calls), 2)

    async def testSerializer(self) -> None:
        """Restore postponed annotations and reject an incompatible value.

        Returns
        -------
        None
            Assert strict field types without dispatching a job.
        """
        serializer = JobSerializer()
        serializer.register(PayloadJob)
        identity, payload = serializer.encode(PayloadJob(7))
        restored = serializer.decode(identity, payload)
        self.assertIsInstance(restored, PayloadJob)
        self.assertEqual(restored.value, 7)
        invalid = PayloadJob(7)
        invalid.value = "7"
        with self.assertRaises(QueuePayloadError):
            serializer.encode(invalid)
```

```shell
uv run --no-sync orionis tests --start-dir tests/test_queue_pending.py --no-panel --verbosity 1
```

Las esperas repetidas, incluso concurrentes, comparten el resultado o error de un único envío. Desde que comienza el primer `await`, cambiar cualquier opción produce `QueueDispatchError`. La operación sigue siendo inmutable aunque falle el envío. Para crear otro mensaje construye otra operación.

El job se conserva por referencia hasta iniciar el envío: no lo modifiques mientras se está enviando. La cancelación de una espera posterior no cancela la primera presentación; cancelar al iniciador deja esa operación cancelada y no provoca un segundo envío automático. Si una cancelación interrumpe una llamada de persistencia, el productor puede desconocer si el backend alcanzó a aceptarla; reintentar creando otro envío exige considerar duplicados.

<a id="serializer"></a>

## Qué estado se puede persistir

`JobSerializer` guarda datos explícitos y tipos registrados, no objetos Python arbitrarios. Cada productor y consumidor necesita la misma clase importable y la misma definición de campos.

### Campos y tipos admitidos

- Campos públicos declarados en `__slots__` o mediante anotaciones públicas, incluidos los heredados.
- `str`, `bytes`, `int`, `float` finito, `bool` y `None`.
- `list`, `tuple` y `dict` de esos valores, anidados; las claves de diccionarios deben ser `str`.
- Anotaciones de esos tipos, sus formas parametrizadas y uniones con `|`, por ejemplo `list[int]` o `float | None`. Los campos que solo figuran en slots no requieren una anotación, pero sus valores siguen sujetos a las mismas restricciones.

Las anotaciones se validan de forma estricta: `"42"` no sustituye a un campo `int`. Se rechazan objetos como `datetime`, `UUID`, modelos, servicios, sets, subclases de los contenedores admitidos, números no finitos y diccionarios con claves no string. Convierte esos objetos a identificadores o datos primitivos antes del envío.

Las anotaciones pospuestas, incluidas las de `from __future__ import annotations`, se resuelven en el módulo de la clase registrada. `ClassVar` sigue excluido y los tipos persistentes resueltos se validan estrictamente. Esto evalúa declaraciones de código de aplicación confiable, no nombres suministrados por un mensaje. `Any` no se admite; utiliza tipos concretos como `int | None`. La prueba anterior verifica anotaciones pospuestas y rechaza un string en un campo `int`.

Los campos privados, los slots que ocupen `tries` / `timeout` / `retry_after` / `backoff` y los atributos de instancia sin declarar se rechazan. Todos los campos persistentes deben existir al codificar. `ClassVar` queda excluido de la carga.

### Formato, tamaño y descubrimiento

El estado se codifica en **MessagePack** y conserva las tuplas mediante una extensión propia. El envelope exterior se codifica en **JSON**, representando su campo `bytes` mediante base64. Ninguno de los dos formatos es pickle. Tanto el estado codificado como el envelope completo tienen un límite de **1 MiB**; el envelope añade metadatos y base64, por lo que el estado útil debe dejar margen. La profundidad máxima del estado es **32**.

SQL y Redis codifican el sobre al insertar; el worker comprueba el límite exterior al decodificar. Un ID de despacho durable no demuestra que el sobre haya pasado esa comprobación. La profundidad de 32 incluye el mapa de estado.

El provider descubre durante el arranque los módulos dentro de la ruta `app_jobs` y registra sus clases concretas. La identidad estable es `modulo:Clase`, usando `__qualname__` para el nombre completo. Un tipo definido dentro de una función local no se admite. Las importaciones de los módulos deben funcionar en el worker y no deberían ejecutar efectos de negocio al importarse.

Enviar un job también registra su clase en el productor. Esto no registra la clase en otros procesos ni permite importar un módulo indicado por una carga externa: el consumidor solo reconstruye identidades que ya tiene registradas. Mover o renombrar clases, o modificar sus campos mientras existen mensajes pendientes, requiere conservar la compatibilidad del código que los consumirá.

Guarda documentos voluminosos en [Storage](/es/storage) y envía una ruta o identificador. Que `bytes` sea admisible no elimina el límite del envelope.

## API del serializer

El servicio nativo registra `IJobSerializer` con `JobSerializer` como singleton. Normalmente lo utiliza el manager; sus métodos están disponibles para integraciones que necesiten inspeccionar el formato sin cambiar la política de confianza.

<a id="serializer-construction"></a>

### `JobSerializer()`

Crea codecs reutilizables y un registro vacío. No importa automáticamente jobs de la aplicación ni abre conexiones.

```python
from orionis.queues.serializer import JobSerializer

serializer = JobSerializer()
print(type(serializer).__name__)
```

<a id="serializer-register"></a>

### `register(job_type: type[BaseJob]) -> None`

Registra una clase concreta con `async handle()` e inspecciona sus campos. Repetir la misma clase es válido. Rechaza clases abstractas, no importables por estar en funciones locales, handlers síncronos, anotaciones incompatibles o identidades ya ocupadas por una clase diferente, mediante `QueueConfigurationError`.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.queues.serializer import JobSerializer
from uuid import uuid4

serializer = JobSerializer()
serializer.register(QueuesDemoJob)
print(QueuesDemoJob.__name__)
```

<a id="serializer-encode"></a>

### `encode(job: BaseJob) -> tuple[str, bytes]`

Registra el tipo si hace falta y devuelve `(identidad, estado_MessagePack)`. Valida todos sus campos y el límite de tamaño. Un estado incompatible produce `QueuePayloadError`.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.queues.serializer import JobSerializer
from uuid import uuid4

serializer = JobSerializer()
serializer.register(QueuesDemoJob)
identity, payload = serializer.encode(QueuesDemoJob(str(uuid4())))
print(identity, len(payload))
```

<a id="serializer-decode"></a>

### `decode(identity: str, payload: bytes) -> BaseJob`

Restaura únicamente una identidad registrada. Valida que la carga contenga exactamente los campos esperados, crea el objeto sin ejecutar su constructor y asigna el estado restaurado. Una identidad desconocida genera `UnknownJobError`; una carga corrupta, incompatible o demasiado grande, `QueuePayloadError`.

La siguiente inspección puede ejecutarse dentro de un componente async de la aplicación; no presenta ni ejecuta el job:

La prueba `testSerializer` de `tests/test_queue_pending.py` registra, codifica y restaura un job sin ejecutarlo. Usa `JobSerializer` local para aislar el registro; la aplicación enlaza el contrato `IJobSerializer` al serializer singleton que usa su manager.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.queues.serializer import JobSerializer
from uuid import uuid4

serializer = JobSerializer()
serializer.register(QueuesDemoJob)
identity, payload = serializer.encode(QueuesDemoJob(str(uuid4())))
restored = serializer.decode(identity, payload)
print(restored.record_id)
```

<a id="serializer-encodeenvelope"></a>

### `encodeEnvelope(envelope: JobEnvelope) -> bytes`

Codifica el envelope inmutable como JSON y verifica el límite de 1 MiB. No envía ni reserva un job.

```python
from orionis.queues.serializer import JobSerializer
from orionis.queues import JobEnvelope


def check_envelope(envelope: JobEnvelope):
    serializer = JobSerializer()
    wire = serializer.encodeEnvelope(envelope)
    return len(wire)
```

<a id="serializer-decodeenvelope"></a>

### `decodeEnvelope(payload: bytes) -> JobEnvelope`

Valida bytes JSON y los campos del envelope sin resolver su clase. Rechaza campos desconocidos, formatos inválidos o un número de versión de formato no admitido mediante `QueuePayloadError`.

```python
from orionis.queues.serializer import JobSerializer
from orionis.queues import JobEnvelope


def check_envelope(envelope: JobEnvelope):
    serializer = JobSerializer()
    wire = serializer.encodeEnvelope(envelope)
    return serializer.decodeEnvelope(wire).id == envelope.id
```

<a id="job-envelope"></a>

## Envelope del envío

El manager construye `JobEnvelope` con argumentos nombrados. Es una estructura inmutable con campos extra prohibidos:

| Campo | Tipo y valor predeterminado | Contenido |
| --- | --- | --- |
| `id` | `str`, obligatorio | UUID del job. |
| `job` | `str`, obligatorio | Identidad registrada `modulo:Clase`. |
| `payload` | `bytes`, obligatorio | Estado MessagePack. |
| `connection` | `str`, obligatorio | Nombre de la conexión seleccionada. |
| `queue` | `str`, obligatorio | Nombre del canal lógico. |
| `max_tries` | `int`, obligatorio | Número positivo de intentos máximos. |
| `timeout` | `float \| None`, obligatorio | Plazo de ejecución; el manager siempre fija un número positivo. |
| `backoff` | `tuple[float, ...]`, obligatorio | Demoras no negativas; no puede estar vacía. |
| `retry_after` | `float \| msgspec.UnsetType = msgspec.UNSET` | Duración de la reserva en segundos. Se omite del JSON si no se define. |
| `retry_until` | `float \| None = None` | Fecha límite absoluta, finita. |
| `version` | `int = 1` | Versión interna del formato de envelope. |
| `unique_key` | `str \| msgspec.UnsetType = msgspec.UNSET` | Huella SHA-256 de la clave completa. Solo se incluye en los jobs únicos. |
| `unique_until_processing` | `bool \| msgspec.UnsetType = msgspec.UNSET` | El gestor envía `True` solo cuando la clave se libera al reservar. |

El campo `retry_after` por sí solo no requiere una tabla adicional. La unicidad utiliza una tabla auxiliar por conexión SQL. Si una clase antigua usaba `retry_after` como dato de instancia, cambia el nombre de ese campo y procesa los mensajes con el formato anterior antes de desplegar la nueva clase.

El constructor admite `timeout=None` en el formato, pero el worker lo rechaza al validar la reserva. La política normal de envío evita ese caso. La versión del envelope describe el formato de almacenamiento, no una versión del framework que debas fijar en la aplicación.

## Errores al enviar

Captura errores alrededor de `await Queue.dispatch(...)`: la serialización y la resolución de conexión ocurren al esperar, aunque algunas opciones se validan antes.

| Error | Causa en este flujo |
| --- | --- |
| `QueueConfigurationError` | Tipo de job, destino, anotaciones o política inválidos. |
| `QueuePayloadError` | Campos, valores, profundidad, formato o tamaño no admitidos. |
| `UnknownJobError` | El consumidor no tiene registrada la identidad persistida. |
| `QueueDispatchError` | Cambiar un envío iniciado o pedir demora al driver `sync`. |
| Error del backend | No se pudo completar la presentación al almacén. |

Un error de ejecución de `handle()` se observa durante el envío únicamente con `sync`. En las conexiones persistentes ocurre después, dentro del worker: usa el [manejo de fallos y excepciones](/es/queues/failures-and-retries). La confirmación del mensaje y los efectos externos no forman una única transacción automática; diseña el trabajo para poder repetirse.

<a id="generator"></a>

<a id="crear-un-job-con-el-cli"></a>

## Plantilla opcional: Crear un job con el CLI

Desde la raíz de tu aplicación existente, utiliza su entorno actual:

```shell
uv run --no-sync orionis make:job send_welcome
```


La sintaxis es `make:job name`. `name` es el único argumento propio, obligatorio y de tipo `str`; `-h` / `--help` muestra la ayuda. No existen opciones de sobrescritura ni de selección de plantilla.

El destino se resuelve mediante la ruta de aplicación `app_jobs`, cuyo valor predeterminado es `app/jobs`. El generador añade el sufijo `Job` a la clase y `_job` al archivo cuando el nombre todavía no termina en `job`.

| Entrada | Archivo dentro de `app/jobs` | Clase |
| --- | --- | --- |
| `send_welcome` | `send_welcome_job.py` | `SendWelcomeJob` |
| `send_welcome_job` | `send_welcome_job.py` | `SendWelcomeJob` |
| `emails/send_welcome` | `emails/send_welcome_job.py` | `SendWelcomeJob` |
| `SendWelcome` | `sendwelcome_job.py` | `SendWelcomeJob` |

Prefiere `snake_case`: el nombre del archivo se convierte a minúsculas, pero el generador no inserta guiones bajos entre las palabras de un nombre CamelCase. Los directorios también se convierten a minúsculas. Se admiten separadores `/` y `\`, y se elimina la extensión final antes de generar `.py`. Cada componente debe comenzar con una letra ASCII y contener únicamente letras, números o `_`. Las rutas absolutas, los componentes vacíos, `.` y `..` se rechazan.

Los directorios faltantes se crean automáticamente. Si el archivo existe, se informa el error y se conserva su contenido: la escritura es exclusiva y no hay `--force`.

### Código generado

Al ejecutar `uv run orionis make:job send_welcome` con Orionis, se genera `app/jobs/send_welcome_job.py`. Cambia `unique` a `True` para agrupar los envíos por `record_id`. Si omites el ID, todos los envíos sin ID comparten la misma clave en esa clase y cola.

```python
from typing import ClassVar
from orionis.logging.contracts.logger import ILogger
from orionis.queues import BaseJob

class SendWelcomeJob(BaseJob):
    """
    Log processing of the stored record identifier.

    Override timeout, retry_after and backoff per message with Queue.dispatch().
    Override retryUntil() to set an absolute retry deadline in Unix seconds.
    """

    __slots__ = ("record_id",)

    record_id: int | str | None

    # Set unique to True to coalesce pending and running jobs by uniqueId().
    unique: ClassVar[bool] = False

    # Set to True to allow a new dispatch once a worker reserves the job.
    unique_until_processing: ClassVar[bool] = False

    # Total attempts, including the first execution.
    tries: ClassVar[int] = 3

    # Execution limit in seconds per attempt.
    timeout: ClassVar[float] = 30.0

    # Reservation duration in seconds. Use None for the connection default
    # or set a value greater than timeout, such as 90.0.
    retry_after: ClassVar[float | None] = None

    # Seconds to wait after each failure before retrying.
    backoff: ClassVar[tuple[float, ...]] = (1.0, 5.0)

    def __init__(self, record_id: int | str | None = None) -> None:
        """
        Store the persistent record identifier.

        Parameters
        ----------
        record_id : int, str or None, optional
            Record identifier restored when the job is executed.
        """
        self.record_id = record_id

    def uniqueId(self) -> int | str | None:
        """
        Select the record used to identify duplicate submissions.

        Returns
        -------
        int, str or None
            A record identifier or None for one job per class and queue.
        """
        return self.record_id

    async def handle(self, logger: ILogger) -> None:
        """
        Log the record identifier through an injected application service.

        Parameters
        ----------
        logger : ILogger
            Application logger resolved for this job execution.
        """
        message = f"Queue job processed record {self.record_id}."
        logger.info(message)
```

La plantilla registra el identificador en el log. Implementa en `handle()` el trabajo real, como enviar el correo de bienvenida.
