---
title: "Elegir y configurar un backend"
description: "Compara sync, database y redis, comprende su persistencia y el ciclo de las reservas antes de elegir una conexión de colas."
editUrl: true
lastUpdated: false
---

Orionis incluye tres drivers de colas: `sync`, `database` y `redis`. Una **conexión de colas** selecciona un driver y sus ajustes; una **cola** es un canal lógico dentro de esa conexión, por ejemplo `reports` o `notifications`. Distintas colas pueden compartir el mismo backend.

La conexión predeterminada es `sync`: esperar un dispatch ejecuta el job en ese mismo proceso. Para enviar trabajo a un consumidor independiente, utiliza `database` o `redis` y ejecuta un [worker](/es/queues/workers).

## Comparar los drivers

| Driver | Almacenamiento | Cuándo se ejecuta | Uso y consideraciones |
|---|---|---|---|
| `sync` | Ninguno para los jobs pendientes. | Durante el `await` del dispatch. | Útil cuando necesitas que el intento termine antes de continuar o quieres verificar el flujo sin un consumidor. El dispatch devuelve el ID del job, no el retorno de `handle()`. El productor asume su tiempo de ejecución; no admite delay ni reintentos persistentes. |
| `database` | Una tabla de jobs y otra de unicidad en [Database](/es/database). | Cuando un worker reserva el registro disponible. | Reutiliza infraestructura SQL y puede insertar el job en la misma transacción que tus datos. Las consultas, escrituras y reservas añaden carga a esa base de datos. |
| `redis` | Conjuntos ordenados y hashes en Redis. | Cuando un worker reserva el job disponible. | Permite transiciones atómicas mediante Lua y separa el transporte de la base de datos de negocio. Necesita un servidor Redis y una política de persistencia adecuada a tus necesidades. |

La [configuración](/es/queues/configuration) explica cada campo, las variables de entorno y las conexiones con nombre.

Conserva la conexión que ya utiliza tu aplicación. Si quieres una comprobación SQL aislada opcional, sigue [el ejercicio de cola dedicada](/es/queues#queues-demo) para añadir una conexión persistente separada; no es un requisito de esta referencia ni del dispatch actual. Su recorrido exitoso crea únicamente su tabla de jobs de forma diferida. `queue:migrate` tiene mayor alcance: accede también a las colas SQL existentes y al repositorio global de fallos actual. Las secciones Redis describen el backend; para probarlo utiliza un servidor local de pruebas identificado y un prefijo dedicado.

## Dependencias incluidas

Orionis ya incluye los clientes Python necesarios para estos drivers: `redis[hiredis]`, `msgspec`, `sqlalchemy[asyncio]` y `aiosqlite` forman parte de sus dependencias principales. No necesitas instalar un extra de colas para Redis ni para SQLite.

Debes disponer de un **servidor Redis accesible** para utilizar `redis`. Para `database`, configura una conexión SQL del proyecto; si el motor requiere un driver opcional, sigue la guía de [drivers de Database](/es/database/drivers). El cliente de Redis incluido no instala ni inicia un servidor Redis.

Los fallos terminales se guardan en SQL mediante `failed`, incluso si los jobs se procesan con `sync` o `redis`. Esa conexión se resuelve cuando se necesita el repositorio de fallos; consulta [fallos y reintentos](/es/queues/failures-and-retries).

<a id="driver-sync"></a>

## `sync`: ejecución inmediata

`SyncQueueDriver.push()` serializa el envelope, construye una reserva con `attempts=1` y utiliza el mismo pipeline de ejecución que los workers. El productor espera a que termine `handle()`; el identificador se devuelve después de una ejecución correcta. Si el job falla, el dispatch propaga su excepción original tras el tratamiento del fallo.

Con `unique=True` y `unique_until_processing=False`, un envío duplicado devuelve de inmediato el ID del job que ya está ejecutando esa instancia del driver. Consulta los [modos de ejecución](/es/queues/execution-modes) para elegir el alcance de la unicidad.

Este backend tiene las siguientes particularidades:

- `delay` debe ser cero; otro valor produce `QueueDispatchError`.
- Se realiza un único intento inmediato, aunque el job declare varios intentos. No existe almacenamiento del que otro worker pueda recuperar un reintento.
- `reserve()` devuelve `None`; `size()` y `clear()` devuelven `0`.
- `release()` siempre lanza `QueueDispatchError`; `delete()` confirma la ejecución devolviendo `True`.
- `close()` solicita la parada de su worker interno; no cierra los servicios de la aplicación ni espera a que termine un job en curso.

No se debe crear un worker para una conexión `sync`: `Queue.worker()` rechaza esa combinación con `QueueConfigurationError`.

En una prueba unitaria, pasa un trabajo cuyo manejador no requiera inyección. En producción envíalo mediante el administrador.

```python
from orionis.queues import BaseJob


async def run_unit_test(job: BaseJob):
    await job.handle()
    return job.uniqueId()
```

<a id="driver-database"></a>

## `database`: persistencia SQL

El driver utiliza una conexión del servicio Database. `QUEUE_DB_CONNECTION` es el nombre de esa **conexión SQL**, mientras que `database` es, por defecto, el nombre de la **conexión de colas**.

Si omites `QUEUE_DB_CONNECTION`, se utiliza la conexión SQL predeterminada. Configura la conexión de Database antes de enviar o consumir trabajo.

### Creación de la tabla y compatibilidad

La tabla se crea de forma perezosa, en la primera operación que necesita el esquema (`push`, `reserve`, `size` o `clear`). También puedes prepararla con [`queue:migrate`](#command-migrate). Su nombre lógico recibe el prefijo de la conexión SQL, cuando está configurado. No necesitas generar un archivo de migración de colas para obtener el esquema incluido; el usuario SQL necesita permisos para crearlo.

Si otro proceso crea la tabla a la vez, el driver comprueba que sus columnas sean consultables. Esta comprobación no migra ni actualiza una tabla antigua incompatible. Si la creación ocurre dentro de una transacción, el driver no considera definitivo el esquema hasta que deje de estar en esa transacción.

La conexión debe imponer restricciones únicas: `DatabaseQueueDriver` rechaza una conexión cuyo `supportsUniqueConstraints()` devuelve `False`, como Redshift. Los planes y los esquemas incluidos tienen pruebas de compilación para SQLite, MySQL, PostgreSQL, Oracle y SQL Server; esto no sustituye la configuración y los requisitos del motor elegido.

Pasa la conexión del ORM elegida para la cola.

```python
def can_migrate(connection):
    return connection.supportsUniqueConstraints()
```

<a id="command-migrate"></a>

### Preparar las tablas: queue:migrate

Ejecuta desde la raíz del proyecto existente tras comprobar **todos** los destinos SQL configurados y la conexión global de fallos:

```shell
uv run orionis queue:migrate
```

No recibe argumentos ni opciones propias; admite `-h` / `--help`. Lee la configuración de colas de la aplicación y crea las tablas faltantes con sus columnas e índices:

- La tabla de jobs y su tabla auxiliar `<tabla>_unique` para **cada** conexión con driver `database`, aunque no sea la predeterminada. Los nombres predeterminados son `jobs` y `jobs_unique`.
- La tabla del repositorio central `queue.failed`, incluso si los jobs utilizan únicamente `sync` o `redis`.

Respeta la conexión SQL, el nombre lógico de tabla y el prefijo configurados para cada definición. No abre clientes Redis ni inicia workers. Las tablas existentes y sus registros se conservan; repetirlo no vacía jobs ni fallos. No compara ni actualiza estructuras antiguas incompatibles, ni ejecuta las migraciones de aplicación de `migrate`. No acepta `--database` ni una conexión posicional: su alcance son todas las definiciones SQL de colas configuradas.

El usuario SQL necesita permisos para crear las tablas faltantes y el motor debe imponer restricciones únicas. Una ejecución correcta imprime `Queue tables migrated successfully.` y devuelve `0`. Un `DatabaseException` o `QueueError` capturado se muestra como error y devuelve `1`. La API equivalente es [`await Queue.migrate()`](/es/queues/manager-and-injection#manager-migrate).

Este comando prepara el almacenamiento de colas; consulta también los [comandos de tokens, cache, scheduler y sesiones](/es/database/migrations#framework-storage-tables).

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

<a id="schema-jobs"></a>

### Qué se guarda

`build_jobs_table(table)` construye este esquema:

| Columna | Definición | Propósito |
|---|---|---|
| `id` | `String(36)`, clave primaria. | Identificador del dispatch. |
| `queue` | `String(255)`. | Canal lógico. |
| `payload` | `LargeBinary()`. | Envelope JSON codificado como bytes, incluyendo el estado serializado del job y sus opciones de ejecución. |
| `attempts` | `Integer()`. | Reservas realizadas; se inserta en `0`. |
| `available_at` | `Double()`. | Instante a partir del cual puede reservarse, en segundos de época. |
| `reserved_until` | `Double().nullable()`. | Vencimiento de la reserva actual. |
| `reservation_token` | `String(32).nullable()`. | Identifica al propietario de una reserva activa. Mientras el job espera, puede contener una marca interna de unicidad. |
| `created_at` | `Double()`. | Instante de inserción. |

Un índice compuesto sobre `queue`, `available_at` y `reserved_until` acompaña a la clave primaria. Los tiempos conservan fracciones de segundo.

El driver guarda las claves de los [jobs únicos](/es/queues/jobs-and-dispatch#jobs-unicos) en una tabla auxiliar sin cambiar las columnas de `jobs`. La crea cuando la necesita si aún no existe. `jobs_unique` tiene como clave primaria `unique_key` (SHA-256 en hexadecimal), guarda `job_id`, `queue` y `until_processing`, e incluye índices separados sobre `job_id` y `queue`.

El driver guarda el mensaje y su clave en una sola transacción. Un rollback revierte ambas inserciones. Si otro envío ya tiene la clave, el driver devuelve el ID del job activo sin insertar una segunda copia.

```python
from orionis.orm.schema.types import Double, String

reservation_fields = {
    "reserved_until": Double().nullable(),
    "reservation_token": String(32).nullable(),
}
print(list(reservation_fields))
```

### Reserva, confirmación y transacciones

El driver busca primero en la cola de mayor prioridad indicada al worker. Dentro de una cola ordena candidatos por `available_at`, `created_at` e `id`. Solo considera registros disponibles cuya reserva no exista o haya vencido.

La búsqueda inicial no bloquea la fila mediante `FOR UPDATE`. La propiedad se obtiene con un `UPDATE` condicional que comprueba el identificador, el contador de intentos observado y la elegibilidad vigente. Un único ganador incrementa `attempts`, genera un token y fija el vencimiento; si pierde la carrera, el driver vuelve a buscar, con un límite de 100 rondas por cola en esa llamada.

`delete()` y `release()` solo tienen efecto si coinciden el identificador y el token y la reserva sigue vigente. Devuelven `False` cuando el consumidor perdió la propiedad. `release()` conserva los intentos y establece una nueva disponibilidad; `delete()` elimina el registro confirmado.

Una inserción utiliza la [transacción SQL de la tarea](/es/database/transactions) cuando comparte la misma conexión: un rollback también revierte el job y otros consumidores lo ven después del commit. No hay una opción general `afterCommit`. Redis y otras conexiones quedan fuera de esa unidad de trabajo.

**Reservar dentro de una transacción activa no está permitido**: produce `QueueStorageError`, porque el worker necesita una reserva confirmada antes de ejecutar el job. Cerrar el driver no desconecta la conexión SQL compartida; solo reinicia su comprobación del esquema.

Usa una conexión y un canal exclusivos de prueba. Confirma las reservas solo tras procesarlas con éxito. Vaciar el canal elimina todos los trabajos pendientes.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import JobEnvelope


async def check_reservations(queue: IQueueManager, envelope: JobEnvelope):
    driver = await queue.connection("queues_demo")
    await driver.push(envelope)
    reserved = await driver.reserve(("queues_demo",), retry_after=90)
    if reserved is not None:
        await driver.release(reserved, delay=0)
    return await driver.size("queues_demo")
```

<a id="driver-redis"></a>

## `redis`: persistencia y transiciones atómicas

Añade `REDIS_PASSWORD` cuando el servidor la requiera. La configuración utiliza campos separados; no existe un campo `url` en la entidad Redis de colas. El driver construye un cliente asíncrono con `protocol=2` y establece la conexión de red al utilizarlo, no al construir el manager.

Para el prefijo `example:queues` y la cola `reports`, se utilizan estas claves:

| Clave | Tipo Redis | Contenido |
|---|---|---|
| `example:queues:{reports}:ready` | Sorted set. | Identificadores ordenados por disponibilidad, incluidos los jobs retrasados. |
| `example:queues:{reports}:reserved` | Sorted set. | Identificadores ordenados por vencimiento de reserva. |
| `example:queues:{reports}:payloads` | Hash. | Envelope serializado de cada job. |
| `example:queues:{reports}:attempts` | Hash. | Contador de reservas de cada job. |
| `example:queues:{reports}:tokens` | Hash. | Propietario de cada reserva vigente. |
| `example:queues:{reports}:unique` | Hash. | Asocia cada clave de unicidad con el ID del job y el evento que la libera. |

El hash tag `{reports}` coloca juntas las claves que necesita cada transición. El prefijo no puede contener `{` ni `}`; el constructor del driver lo rechaza con `QueueStorageError`. Este formato de claves no implica que el manager configure un cliente Redis Cluster.

`push`, `reserve`, `release` y `delete` usan scripts Lua con `EVALSHA` y recurren una vez a `EVAL` solo ante `NOSCRIPT` (consulta [la recuperación de scripts](#redis-script-cache)). Comprueban los tipos de las seis claves antes de modificar el estado. El servidor y sus permisos deben permitir las operaciones utilizadas por esos scripts. Los errores de transporte o de script se presentan como `QueueStorageError`, conservando la excepción Redis como causa.

Al reservar, el script recupera hasta 100 reservas vencidas y las devuelve al conjunto de disponibles. En esa operación prefiere un job ya disponible frente a uno de los vencidos que está recuperando. Después incrementa el contador, asigna un token nuevo y fija la reserva de un job. La selección entre colas respeta el orden de prioridad configurado; no hay una promesa de orden global entre colas.

Un `release()` o `delete()` atrasado devuelve `False` si su token ya no es propietario o la reserva venció. Si llamas directamente a `push()` con un ID de mensaje ya almacenado, obtienes `QueueStorageError`.

Cuando dos mensajes con IDs distintos comparten una clave de unicidad activa, el script Lua devuelve el ID del primer job sin añadir otro mensaje. El hash `:unique` se actualiza junto con el resto de la cola. Evita borrarlo o asignarle una caducidad independiente porque podrías admitir duplicados.

Los jobs permanecen en Redis hasta confirmarlos o limpiarlos; no se asigna un TTL al envelope. Su supervivencia a un reinicio del **servidor** depende de la persistencia y la política de memoria que configures en Redis. El driver no habilita AOF, RDB ni una política de evicción.

`close()` cierra el cliente creado por el propio driver. Si construyes un `RedisQueueDriver` con `client=...` para una integración explícita o una prueba, ese cliente conserva un ciclo de vida bajo tu responsabilidad.

## Ciclo de un job persistente

```mermaid
flowchart TD
    accTitle: Ciclo de procesamiento de jobs
    A[Envío aceptado] --> B[Guardar envelope e intentos en cero]
    B --> C[Esperar available_at]
    C --> D[Worker adquiere token e incrementa intentos]
    D --> E[Ejecutar handle]
    E -->|Éxito y reserva vigente| F[Confirmar: eliminar job]
    E -->|Error con reintento permitido| G[Liberar con nueva disponibilidad]
    G --> C
    E -->|Fallo terminal| H[Guardar diagnóstico en SQL y confirmar reserva]
    D -->|Reserva vencida sin confirmación| C
```

La reserva protege las transiciones del transporte; no hace transaccionales los efectos externos de `handle()`. Si el proceso cae después de realizar una acción y antes de confirmar el job, otro consumidor puede repetirla al vencer la reserva. Diseña esas acciones para tolerar una repetición y mantén el timeout del job estrictamente por debajo de `retry_after`. El framework no renueva la reserva mediante un heartbeat.

## Consultar y limpiar una cola

Estos métodos están en el **driver** devuelto por `Queue.connection()`. No existen `Queue.size()` ni `Queue.clear()` en el manager incluido.

Consulta el comando completo de inspección con inyección en [fachada e inyección](/es/queues/manager-and-injection#facade).

`size(queue)` cuenta todos los jobs persistidos de ese canal: disponibles, retrasados y reservados. `clear(queue)` elimina también las reservas y claves de unicidad correspondientes. Devuelve solo el número de jobs eliminados. No detiene el código de un job que ya está ejecutándose; su confirmación posterior deja de tener una reserva válida. Úsalo cuando quieras descartar deliberadamente el contenido completo de ese canal.

Usa una conexión y un canal exclusivos de prueba. Confirma las reservas solo tras procesarlas con éxito. Vaciar el canal elimina todos los trabajos pendientes.

```python
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues.entities.reserved_job import ReservedJob


async def reset_test_driver(driver: IQueueDriver, reserved: ReservedJob):
    try:
        await driver.delete(reserved)
        return await driver.clear("queues_demo")
    finally:
        await driver.close()
```

<a id="schema-failed"></a>

## Esquema de fallos y API de infraestructura

`build_failed_jobs_table(table)` define `id` como clave primaria, `job_id`, `connection`, `queue`, `payload`, `attempts`, `exception_type`, `exception_message`, `traceback` y `failed_at`, además de un índice por `failed_at`. Los identificadores usan `String(36)`, conexión/cola/tipo de excepción `String(255)`, payload `LargeBinary`, mensajes y traceback `Text`, intentos `Integer` y fecha `Double`.

El repositorio de fallos crea su tabla cuando la necesita. En la misma conexión, reserva un nombre distinto de los de las tablas de jobs y de unicidad. Cada conexión de colas comparte el repositorio `failed` de la aplicación; no existe un repositorio nativo de fallos en Redis.

Consulta la [referencia de API](/es/queues/api-reference) para las firmas de `IQueueDriver`, `SyncQueueDriver`, `DatabaseQueueDriver` y `RedisQueueDriver`. Cada uno expone `push`, `reserve`, `release`, `delete`, `size`, `clear` y `close` asíncronos. Implementar `IQueueDriver` por sí solo no añade un driver a la resolución del manager incluido.

<a id="schema-functions"></a>

### Funciones de esquema

| Función | Resultado | Validación |
|---|---|---|
| `validate_table_name(table: str) -> str` | Devuelve el nombre lógico sin modificarlo. | Solo acepta un identificador SQL ASCII sin calificación, como `jobs` o `report_jobs`; otro valor produce `QueueConfigurationError`. |
| `build_jobs_table(table: str) -> TableDefinition` | Definición completa de jobs, con clave e índice. | Llama a `validate_table_name()`. No ejecuta DDL por sí misma. |
| `build_unique_jobs_table(table: str) -> TableDefinition` | Definición de la tabla auxiliar de unicidad. | Recibe el nombre lógico de la tabla de jobs, lo valida y añade `_unique`. |
| `build_failed_jobs_table(table: str) -> TableDefinition` | Definición completa de fallos, con clave e índice. | Llama a `validate_table_name()`. No ejecuta DDL por sí misma. |

Se importan desde `orionis.queues.schema`. Son herramientas de infraestructura; el uso habitual de la fachada no requiere construir tablas ni envelopes manualmente.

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

<a id="redis-script-cache"></a>

## Recuperación de la caché de scripts Redis

Las transiciones de cola intentan primero `EVALSHA` con el digest del script. Si el nodo Redis responsable devuelve `NOSCRIPT`, el driver vuelve a intentar esa transición una vez con `EVAL`, que ejecuta y cachea el mismo script. La siguiente llamada utiliza de nuevo `EVALSHA`; los reinicios de Redis y la expulsión de scripts no requieren un indicador global de carga en la aplicación.

Esta recuperación solo aplica a `NOSCRIPT`, cuando Redis no ejecutó el script ausente. El driver no convierte otros errores de transporte en una repetición incondicional; sigue aplicándose la política de reintentos configurada en el cliente Redis. No cambian las claves, hash tags, tokens de reserva ni comprobaciones de propiedad. El digest identifica código Lua cacheado; no es un mecanismo de seguridad ni autenticación.

Si una creación concurrente de esquema o inserción de fallo produce un error, la recuperación comprueba si otra operación ya la completó. Si también falla la consulta de recuperación, Orionis conserva el error SQL original y su causa, informa del error secundario centralmente y no confirma que el esquema o fallo esté persistido.
