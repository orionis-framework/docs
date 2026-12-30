---
title: "Comandos de workers y scheduler"
description: "Referencia de comandos de colas, scheduler y servidores MCP locales: opciones, salidas y errores."
editUrl: true
lastUpdated: false
---

`queue:work`, `schedule:work` y `mcp:start` son procesos de consumo o servicio; no se sustituyen entre sí. Los demás comandos inspeccionan o modifican sus registros. Cada uno se ejecuta desde la raíz del proyecto, mediante `uv run orionis`.

Todas las firmas admiten `-h` / `--help`. Las políticas de reintento/persistencia pertenecen al servicio de Queues o al scheduler: no infieras flags de otros sistemas de workers.

<a id="command-mcp-list"></a>

## mcp:list

Lista servidores MCP HTTP y locales.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Consulta `IMcpManager.servers()` y muestra transporte, endpoint o handle y clase de servidor. Sin registros informa que no hay servidores; no inicia ninguno ni recibe filtros.

```shell
uv run orionis mcp:list
```

Pasa un administrador MCP inicializado y el comando de listado a esta prueba aislada.

```python
async def list_servers(manager, command):
    entries = manager.servers()
    await command.handle(manager)
    return entries
```

<a id="command-mcp-start"></a>

## mcp:start

Inicia un servidor MCP local mediante STDIO.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Handle local de servidor registrado. |

`name` es el handle local obligatorio registrado en MCP, no una URL ni una clase. Comprueba su existencia y ejecuta `IMcpManager.startLocal(name)`. Un handle ausente/inválido devuelve `1`; la finalización normal devuelve `0`. El proceso utiliza STDIN/STDOUT para el protocolo y redirige diagnósticos de arranque/comando/apagado a STDERR. No ejecuta un servidor HTTP ni recibe `--host`, `--port` o `--transport`. Consulta la guía MCP para registrar el handle y la revisión de protocolo implementada.

```shell
uv run orionis mcp:start catalog
```

Dentro de un proceso STDIO dedicado con el registro de ejemplo de Slim MCP.

```python
async def serve_local(manager):
    await manager.startLocal("example")
```

<a id="command-queue-clear"></a>

## queue:clear

Vacía una cola, incluidos jobs retrasados o reservados.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `connection` | str, opcional | Conexión predeterminada | Nombre de conexión de colas. |
| `--queue` | str, opcional | `default` | Nombre de una sola cola. |

`connection` es opcional y usa la conexión predeterminada al omitirse. `--queue` usa el nombre literal `default` aunque la conexión configure otro nombre. El comando elimina los jobs listos, retrasados y reservados, y muestra el número de mensajes eliminados. Conserva los registros de fallos. Devuelve `0` o `1` ante `QueueError`.

**El borrado es inmediato.** No pide confirmación ni admite `--force`. También libera las claves de unicidad de la cola. Otro envío con la misma clave podría entrar mientras un `handle()` anterior sigue ejecutándose.

```shell
uv run orionis queue:clear database --queue reports
```

<a id="command-queue-failed"></a>

## queue:failed

Lista los jobs con fallo terminal.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

No admite conexión, paginación ni flags. Consulta el repositorio SQL de fallos configurado en `queue.failed`, aunque el backend de jobs sea Redis o sync. Muestra ID del registro fallido, ID del job, conexión/cola, intentos y excepción. Usa el primer ID para retry/forget. Devuelve `0` si la consulta termina y `1` ante `QueueError`.

```shell
uv run orionis queue:failed
```

<a id="command-queue-forget"></a>

## queue:forget

Elimina un registro de fallo.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `id` | str, obligatorio | — | ID del registro fallido, no el ID del job. |

`id` es una cadena posicional obligatoria del repositorio de fallos. No reintenta el job ni borra trabajo de las colas activas. Devuelve `0` al eliminarlo y `1` si no existe o se produce `QueueError`.

```shell
uv run orionis queue:forget 866a127d-3185-4e5c-b21c-65eef9cd78a8
```

<a id="command-queue-migrate"></a>

## queue:migrate

Crea las tablas faltantes de todas las conexiones de colas con driver `database` y el repositorio SQL central de fallos. Prepara también la tabla auxiliar `<tabla>_unique` para las claves de unicidad de cada cola SQL. Por ejemplo, si la tabla de jobs es `jobs`, crea `jobs_unique` si falta.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Usa la configuración de colas de la aplicación y respeta las conexiones SQL, nombres de tablas y prefijos configurados. Incluye las conexiones Database que no son la predeterminada y prepara el almacenamiento de fallos incluso si los jobs usan `sync` o `redis`. Crea columnas e índices y conserva los datos existentes; no compara ni actualiza una estructura antigua incompatible. No abre clientes Redis ni inicia workers. La creación perezosa en el primer uso sigue disponible.

El usuario SQL necesita permisos de creación y el motor debe imponer restricciones únicas. No admite `--database`, una conexión posicional ni `--force`. Una ejecución correcta imprime `Queue tables migrated successfully.` y devuelve `0`; un `DatabaseException` o `QueueError` capturado devuelve `1`. Consulta [preparación de tablas](/es/queues/drivers-and-configuration#command-migrate) y [`Queue.migrate()`](/es/queues/manager-and-injection#manager-migrate).

```shell
uv run orionis queue:migrate
```

```python
from orionis.support.facades import Queue


async def prepare_queue_storage():
    await Queue.migrate()
```

<a id="command-queue-retry"></a>

## queue:retry

Reenvía un job fallido identificado.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `id` | str, obligatorio | — | ID del registro fallido, no el ID del job. |

Usa el `id` del registro mostrado por `queue:failed`. El comando reencola el envelope en su conexión y cola originales, conserva el ID y la política de unicidad del job y reinicia los intentos. Tras el envío elimina el registro de fallo en [un paso separado](/es/queues/manager-and-injection#manager-retryfailed). No acepta `all`, `--all` ni una conexión.

Si otro job tiene la misma clave activa, el comando devuelve `1` y **conserva el registro de fallo**. Puedes reintentarlo cuando se libere la clave, siempre que siga vigente `retryUntil()`. Un registro inexistente o un plazo vencido también devuelven `1`.

```shell
uv run orionis queue:retry 866a127d-3185-4e5c-b21c-65eef9cd78a8
```

<a id="command-queue-work"></a>

## queue:work

Consume jobs persistidos en una conexión de colas.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `connection` | str, opcional | Conexión predeterminada | Nombre de conexión de colas. |
| `--queue` | str, opcional | Cola de la conexión | Nombre de cola; queue:work acepta nombres separados por comas. |
| `--concurrency` | int, opcional | `queue.worker.concurrency` | Consumidores concurrentes; entero positivo. |
| `--max-jobs` | int, opcional | Sin límite | Máximo de intentos reservados; entero positivo. |
| `--stop-when-empty` | Bandera, opcional | `False` | Terminar cuando la reserva no encuentra trabajo listo. |

`connection` es una cadena posicional opcional (`None`: conexión predeterminada). `--queue` acepta una cadena de nombres separados por comas; se eliminan espacios alrededor de cada nombre y se conserva el orden de prioridad. Omitida usa la cola configurada en la conexión. `--concurrency` es un entero positivo opcional (por defecto `queue.worker.concurrency`); `--max-jobs` limita la cantidad de intentos reservados con un entero positivo, y omitido no fija un límite. `--stop-when-empty` (`False` por defecto) termina cuando no hay trabajo listo en el momento de consultar: puede dejar jobs retrasados o reservados pendientes.

La conexión `sync` no permite crear workers. Los handlers de señales solicitan una parada ordenada. El comando muestra el número de intentos y devuelve `0` al terminar correctamente o `1` si captura un `QueueError`.

El comando no admite `--tries`, `--timeout`, `--backoff`, `--sleep` ni `--retry-after`. Define los valores predeterminados en la [configuración de colas](/es/queues/configuration). Puedes ajustar `timeout`, `backoff` y `retry_after` en la clase del job o [en cada envío](/es/queues/jobs-and-dispatch#pending-timing).

Configura los [jobs únicos](/es/queues/jobs-and-dispatch#jobs-unicos) en la clase o en `dispatch()`. No se requieren opciones adicionales de `queue:work`.

Para colas SQL, ejecuta `uv run orionis queue:migrate` y reinicia los workers antes de que los productores envíen jobs únicos. Mantén productores y workers en la misma versión.

**Antes de habilitar la unicidad en los productores**, ejecuta [`queue:migrate`](#command-queue-migrate) si usas colas SQL y actualiza y reinicia todos los workers. Las versiones anteriores pueden rechazar los campos nuevos y dejar claves sin liberar. Los mensajes ya encolados sin clave seguirán siendo independientes.

```shell
uv run orionis queue:work database --queue critical,default --concurrency 2 --max-jobs 100 --stop-when-empty
```

```python
from orionis.support.facades import Queue


async def enqueue(job):
    deadline = job.retryUntil()
    message_id = await Queue.dispatch(job)
    return message_id, deadline
```

<a id="command-schedule-list"></a>

## schedule:list

Inspecciona las tareas definidas por el scheduler.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Obtiene `app.getScheduler()`, resuelve `ISchedule` e invoca `tasks(schedule=...)` mediante el contenedor antes de consultar `info()`. Muestra firma, argumentos, propósito, random delay, coalescing, máximo de instancias, tolerancia de misfire y fechas. No ejecuta `boot()` del servicio ni procesa las tareas. El método `tasks()` sí se evalúa, por lo que debe concentrarse en declarar la programación.

```shell
uv run orionis schedule:list
```

```python
async def read_agenda(app, schedule):
    scheduler = await app.getScheduler()
    await scheduler.tasks(schedule=schedule)
    return await schedule.info()
```

<a id="command-schedule-migrate"></a>

## schedule:migrate

Crea la tabla configurada para tareas sin iniciar el scheduler.

No recibe argumentos ni opciones propias. La conexión y tabla proceden de `scheduler.stores.database`, aunque el store predeterminado seleccionado sea memory o Redis. Crea el esquema faltante y conserva las filas, sin aplicar migraciones de la aplicación ni reparar tablas existentes incompatibles. Devuelve `0` al preparar la tabla o `1` ante una `DatabaseException` o un `RuntimeError` capturado, incluida la ausencia de configuración del store de base de datos o un backend no compatible.

```shell
uv run orionis schedule:migrate
```

<a id="command-schedule-work"></a>

## schedule:work

Inicia el proceso del scheduler.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Carga el scheduler registrado, exige `tasks()` invocable, registra las tareas y los listeners `onStarted`, `onPaused`, `onResumed` y `onShutdown`, ejecuta `ISchedule.boot()` y espera con `wait()`. Permanece activo hasta el apagado; no es un tick ni un comando que deba lanzarse cada minuto. No acepta `--once`, `--queue` ni flags de driver: la persistencia procede de la configuración de tareas.

Si ya inició y recibe `KeyboardInterrupt` o cancelación, llama a `shutdown()` y espera el cierre. Los errores reconocidos de conexión, persistencia y sistema de archivos se muestran con estado `1`; otras excepciones se propagan. Las excepciones de jobs programados y sus listeners se explican en la guía del scheduler.

```shell
uv run orionis schedule:work
```

Consulta [Workers de colas](/es/queues/workers), [Reintentos y fallos](/es/queues/failures-and-retries), [Programación de tareas](/es/console/task-scheduling) y [MCP](/es/mcp) para configurar los servicios y sus componentes.

En una prueba aislada del programador, apágalo justo después de comprobar el inicio.

```python
async def check_clock(schedule):
    await schedule.boot()
    try:
        return schedule.isRunning()
    finally:
        schedule.shutdown(wait=0)
        await schedule.wait()
```
