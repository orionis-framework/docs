---
title: "Bloqueos y concurrencia"
description: "Coordina reconstrucciones de caché y comprende espera, lease, propietarios y diferencias entre backends."
editUrl: true
lastUpdated: false
---

Un bloqueo de caché coordina a los consumidores que utilizan la misma clave, store y prefijo. Su alcance depende del backend: el store `file` coordina tareas del mismo event loop; los demás utilizan leases o filas de base de datos con garantías distintas. No convierte una secuencia de caché en una transacción de negocio.

Para elegir y configurar el backend consulta [stores](/es/cache/stores-and-drivers) y [configuración](/es/cache/configuration). Esta página desarrolla el funcionamiento real de los bloqueos y su uso para reducir reconstrucciones duplicadas.

## Obtener un bloqueo

<a id="lock-construction"></a>
Las implementaciones concretas exponen estas firmas:

```text
CacheManager.lock(key: str, timeout: float | None = None) -> CacheLock
CacheRepository.lock(key: str, timeout: float | None = None) -> CacheLock
CacheLock(backend: Any, key: str, timeout: float | None = None) -> None
```

`CacheManager.lock()` utiliza el store predeterminado. `CacheRepository.lock()` utiliza el store seleccionado y antepone el prefijo de claves del repositorio. Ambos construyen un objeto síncronamente: **no adquieren el bloqueo todavía**. El constructor de `CacheLock` recibe un backend interno; normalmente no necesitas utilizarlo directamente.

Resuelve primero el manager para obtener un repositorio síncrono: `cache = await Cache.resolve()` y después `cache.store("file")`. Esto también funciona cuando el provider diferido aún no se ha resuelto. No encadenes `Cache.store(...).lock(...)` suponiendo que la fachada ya está fijada. Consulta [manager e inyección](/es/cache/manager-and-injection).

Adquiere y libera el bloqueo con `async with`. Tanto `ICacheManager` como `ICacheRepository` exponen esta fábrica.

```python
from orionis.cache.locks.lock import CacheLock
from orionis.cache.stores.memory import build


async def test_lock():
    backend = build()
    async with CacheLock(backend, key="test:counter", timeout=5):
        await backend.set("test:counter", 1)
        return await backend.get("test:counter")
```

<a id="lock-context"></a>
### Entrar y salir del contexto

```text
async __aenter__() -> Self
async __aexit__(
    exc_type: type[BaseException] | None,
    exc_val: BaseException | None,
    exc_tb: types.TracebackType | None,
) -> None
```

`async with repository.lock(key, timeout=...) as acquired` devuelve la misma instancia de `CacheLock`; no devuelve un booleano que confirme propiedad distribuida. El bloque comienza cuando termina la estrategia de adquisición del backend. La salida libera según esa estrategia, también si el bloque termina con una excepción, y no la suprime. Un fallo al entrar impide ejecutar el bloque y no ejecuta su `__aexit__()`.

### Actualizar un valor bajo el bloqueo file

Este controlador coordina tareas del mismo event loop y directorio de caché. Sus operaciones de lectura y escritura comparten el bloqueo de aplicación; otros escritores deben utilizar la misma clave para participar:

```python
from orionis.http import JSONResponse
from orionis.support.facades import Cache


class RefreshCounterController:
    """Update a synthetic counter through a local file lock."""

    async def refresh(self) -> JSONResponse:
        """Update the synthetic refresh counter under a file-store lock.

        Returns
        -------
        JSONResponse
            Result of the stated cache operation.
        """
        cache = await Cache.resolve()
        repository = cache.store("file")
        try:
            async with repository.lock("reports:refresh-counter", timeout=2.0):
                current = await repository.get("reports:refresh-count")
                updated = int(current or 0) + 1
                await repository.set("reports:refresh-count", updated, ttl=60)
                return JSONResponse({"refreshes": updated})
        except TimeoutError:
            return JSONResponse(
                {"error": "Refresh is busy; retry later"},
                status_code=503,
                headers={"Retry-After": "2"},
            )
```

Guárdalo en `app/http/controllers/refresh_counter_controller.py` y agrega este registro a `routes/api.py`, conservando las rutas existentes:

```python
"""Register the synthetic cache-counter action."""

from app.http.controllers.refresh_counter_controller import RefreshCounterController
from orionis.support.facades import Route


Route.post("/api/demo/cache/refresh-counter", [RefreshCounterController, "refresh"])
```

Como comprobación HTTP opcional, envía `curl -X POST http://127.0.0.1:8000/api/demo/cache/refresh-counter` al servidor actual de tu aplicación. Adapta el origen ilustrativo, la autenticación y el middleware a esa aplicación. La primera respuesta contiene `refreshes=1`; las siguientes incrementan el contador sintético hasta expirar su TTL. Los consumidores deben compartir el ámbito previsto: el bloqueo file de aplicación no coordina event loops ni procesos distintos.

 El `except` trata un `TimeoutError` de todo el contexto; si introduces operaciones con sus propios timeouts dentro del bloque, distingue sus errores cuando necesites otra respuesta. El bloqueo no revierte `set()` si una operación posterior falla.

<a id="lock-timeouts"></a>
## Qué significa timeout en cada backend

Una **espera máxima** limita cuánto espera el consumidor para entrar. Un **lease** limita cuánto tiempo dura la reserva del propietario; al vencer, su código puede seguir ejecutándose mientras otro consumidor entra. La API utiliza un solo argumento `timeout`, pero no ofrece esos dos controles por separado.

| Store | Implementación y alcance | `timeout=None` | `timeout` positivo |
| --- | --- | --- | --- |
| `file` | `asyncio.Lock` por event loop, directorio canónico y clave prefijada. | Espera sin plazo; no tiene lease automático. | Límite de espera para `acquire`; no limita la duración del bloque. |
| `database` | Fila con clave única, propietario y vencimiento en la tabla configurada. | Espera sin plazo, con lease de 10 segundos. | Se utiliza tanto como plazo de espera como lease tras adquirir. |
| `memory` | `aiocache.RedLock` sobre la instancia de caché del proceso. | Lease de 10 segundos. | Lease y espera del evento local; vencer esa espera no lanza un error de contención. |
| `redis` | `aiocache.RedLock` sobre una instancia Redis. | Lease de 10 segundos. | Igual estrategia RedLock; no es exclusión estricta de recursos. |
| `memcached` | `aiocache.RedLock` con liberación sin comparación atómica de propietario. | Lease de 10 segundos. | Igual estrategia RedLock; utiliza segundos enteros admitidos por el cliente. |

Utiliza un valor estrictamente positivo o `None`. No hay validación común que normalice todos los valores: `0` no significa «intentar sin esperar» de manera portable. File puede lanzar `TimeoutError` incluso con el recurso libre; database realiza un intento con lease de 10 segundos y después comprueba su plazo; RedLock sustituye `0` por 10 segundos. Un valor negativo tampoco tiene un significado útil uniforme.

En Memcached el cliente puede rechazar un `float` como tiempo de expiración; utiliza, por ejemplo, `timeout=5`, en vez de `5.0`. Redis transforma leases `float` en milisegundos; evita valores positivos tan pequeños que se conviertan en cero. Estos tiempos son independientes del TTL de los datos guardados y del timeout de las operaciones del cliente de red.

<a id="lock-file"></a>
### File: alcance del bloqueo de aplicación

Los objetos que apuntan al mismo directorio resuelto, clave y event loop comparten un `asyncio.Lock`. Instancias con directorios diferentes o event loops distintos no comparten ese bloqueo. El registro utiliza referencias débiles para que los locks sin participantes no se acumulen.

El backend file también utiliza `FileLock` internos para ciertas mutaciones atómicas de sus archivos. Esos locks internos pueden coordinar procesos durante una operación individual, pero **no amplían** `repository.lock()` para proteger un bloque completo entre workers. No confundas ambos niveles.

<a id="lock-database"></a>
### Database: propietario y vencimiento

```text
async acquireLock(key: str, owner: str, lease: float) -> bool
async releaseLock(key: str, owner: str) -> None
```

La adquisición genera un token UUID y llama a `DatabaseCacheBackend.acquireLock(key, owner, lease)`. El backend intenta insertar una fila; si existe, puede actualizarla solo cuando pertenece al mismo propietario o ya venció. Devuelve `True` si obtuvo la fila y `False` si continúa ocupada. `CacheLock` repite el intento cada 0,05 segundos hasta conseguirla o detectar que venció el plazo; no garantiza orden FIFO ni un límite exacto de espera que excluya el tiempo de I/O.

El lease se calcula con `time.time()` del proceso que adquiere la fila. Compartir conexión, tabla y clave permite coordinar consumidores de distintos procesos mientras el lease sigue vigente; considera sus relojes y la duración de la operación. No se renueva automáticamente. El backend exige restricciones únicas realmente aplicadas y rechaza conexiones que no las garantizan, como Redshift.

`releaseLock(key: str, owner: str) -> None` elimina únicamente una fila que todavía tiene ese propietario. Si el lease venció y otro consumidor la adquirió, la salida del primero no elimina la reserva del segundo. El objeto público no expone el token; no accedas a sus atributos privados para transferir propiedad.

Ambas primitivas son asíncronas. Tras un INSERT con `QueryException`, la adquisición intenta actualizar una fila del mismo propietario o ya expirada. Si no cambia ninguna, comprueba si existe una fila competidora: la contención devuelve `False`, mientras que la ausencia vuelve a propagar el error de inserción. Los errores de actualización, liberación y conexión pueden propagarse. La fila de lock no coordina la transacción de negocio.

Usa un identificador de propietario distinto en cada intento.

```python
from orionis.cache.stores.database import DatabaseCacheBackend


async def refresh_status(backend: DatabaseCacheBackend, owner: str):
    if not await backend.acquireLock("status", owner, lease=10):
        return False
    try:
        return await backend.set("status", "ready", ttl=60)
    finally:
        await backend.releaseLock("status", owner)
```

<a id="lock-redlock"></a>
### Memory, Redis y Memcached: comportamiento RedLock

La implementación instalada de `aiocache.RedLock` intenta añadir una clave con sufijo `-lock`, un token aleatorio y un lease. Si ya existe, espera un evento del **proceso local**. Después de esa espera no vuelve a intentar adquirir la clave.

Consecuencias verificadas del flujo:

- Si vence el lease/tiempo de espera, los consumidores pendientes pueden entrar simultáneamente, sin una nueva adquisición. Ese vencimiento de contención se absorbe; no se convierte en `TimeoutError` para tu controlador.
- Si no existe un evento local para una clave ocupada —por ejemplo, porque la creó otro proceso— la espera puede terminar inmediatamente. Un backend remoto no transforma este comportamiento en exclusión distribuida estricta.
- Memory coordina solo esa instancia/proceso. Redis utiliza una comprobación y eliminación atómicas por token para liberar; ese mecanismo protege la liberación, pero no corrige la entrada de consumidores descrita antes.
- Memcached elimina la clave sin comparar atómicamente su token; una salida puede eliminar la reserva de otro propietario. No utilices este lock para operaciones cuya corrección dependa de propiedad exclusiva.

En Memory, Orionis antepone la identidad de la instancia de backend al construir RedLock: dos backends memory distintos no colisionan solo por compartir la clave del repositorio. En Redis y Memcached, el registro de eventos local al proceso todavía utiliza la clave final sin distinguir clientes independientes. Utiliza namespaces y nombres distintos entre clientes/stores remotos independientes: claves finales idénticas pueden interferir con la liberación y propagar `KeyError`.

Esta estrategia reduce trabajo duplicado cuando resulta aceptable volver a calcular un resultado; no constituye un mecanismo de garantía para pagos, unicidad de registros u otras invariantes. Para esas invariantes utiliza las restricciones y transacciones apropiadas de la base de datos.

## Evitar reconstrucciones duplicadas con doble comprobación

`remember()` por sí solo lee, calcula y guarda; no utiliza `lock()`. Dos misses simultáneos pueden ejecutar el resolver. Primero consulta el valor para evitar adquirir el bloqueo en un hit; después, **dentro** del contexto, llama a `remember()` para volver a comprobar antes de reconstruir.

Este controlador calcula un resumen de archivos del disco local. Guarda un diccionario, por lo que un `None` exterior representa un miss válido para este caso:

```python
from orionis.http import JSONResponse
from orionis.support.facades import Cache, Storage


class DocumentSummaryController:
    """Cache a generated summary of local documents."""

    async def show(self) -> JSONResponse:
        """Return the cached local-document summary.

        Returns
        -------
        JSONResponse
            Result of the stated cache operation.
        """
        cache = await Cache.resolve()
        repository = cache.store("file")
        key = "documents:summary"
        cached = await repository.get(key)
        if cached is not None:
            return JSONResponse(cached)

        try:
            async with repository.lock("documents:summary:build", timeout=3.0):
                value = await repository.remember(key, 60, self._build)
                return JSONResponse(value)
        except TimeoutError:
            return JSONResponse({"error": "Summary is being rebuilt"}, status_code=503)

    async def _build(self) -> dict[str, int]:
        """Summarize the example document directory through Storage.

        Returns
        -------
        dict[str, int]
            Result of the stated cache operation.
        """
        storage = await Storage.resolve()
        files = await storage.disk("local").directory("documents").allFiles()
        return {"files": len(files), "bytes": sum([await file.size() for file in files])}
```

`remember()` distingue un `None` cacheado de una clave ausente en todos los stores configurados de Orionis, incluidos los que utilizan aiocache. La comprobación exterior con `get()` no ofrece esa distinción, lo que no afecta al diccionario de este ejemplo. Un resolver síncrono se ejecuta directamente; utiliza un resolver asíncrono para I/O o desplaza el trabajo bloqueante a un hilo.

```mermaid
flowchart TD
    accTitle: Reconstrucción de caché con doble comprobación
    A["Consultar valor"] --> B{"¿Hit?"}
    B -->|Sí| C["Devolver valor"]
    B -->|No| D["Entrar en lock de reconstrucción"]
    D --> E["remember(): segunda consulta"]
    E --> F{"¿Otro consumidor ya guardó?"}
    F -->|Sí| G["Devolver valor existente"]
    F -->|No| H["Ejecutar resolver y guardar con TTL"]
    G --> I["Salir del contexto"]
    H --> I
    I --> J["Liberar según el backend"]
```

Esta combinación mantiene las garantías del backend elegido: file solo coordina el event loop correspondiente y un lease agotado no impide que dos resolvers trabajen a la vez en RedLock/database. No promete ejecución única en todos los escenarios.

Guarda el controlador en `app/http/controllers/document_summary_controller.py` y agrega esta ruta a `routes/api.py`:

```python
"""Register the synthetic local-document summary action."""

from app.http.controllers.document_summary_controller import DocumentSummaryController
from orionis.support.facades import Route


Route.get("/api/demo/cache/documents-summary", [DocumentSummaryController, "show"])
```

Como comprobación HTTP opcional, consulta `curl http://127.0.0.1:8000/api/demo/cache/documents-summary`, adaptando el origen ilustrativo, la autenticación y el middleware a tu aplicación activa. Un directorio `documents` vacío o ausente en el disco local configurado produce `{"files":0,"bytes":0}`. Los archivos añadidos después se reflejan tras expirar o invalidar la entrada. Ambas rutas incluyen `/api` explícitamente; la categoría del archivo no lo añade. Estos ejemplos no autorizan el acceso a documentos reales de la aplicación.

### Utilizar inyección de dependencias

Un servicio puede recibir el manager real en el constructor y seleccionar el repositorio, sin acceder a la fachada:

```python
from collections.abc import Awaitable, Callable
from orionis.cache.contracts.cache_manager import ICacheManager


class CachedSummary:
    """Coordinate an injected summary resolver through the file store."""

    def __init__(self, cache: ICacheManager) -> None:
        """Retain the injected dependency for later cache operations.

        Parameters
        ----------
        cache : ICacheManager
            Application-managed cache dependency supplied by the container.

        Returns
        -------
        None
            Result of the stated cache operation.
        """
        self.cache = cache

    async def get(self, resolver: Callable[[], Awaitable[dict[str, object]]]) -> dict[str, object]:
        """Coordinate and cache the supplied summary resolver.

        Parameters
        ----------
        resolver : Callable[[], Awaitable[dict[str, object]]]
            Zero-argument asynchronous reader for the source summary.

        Returns
        -------
        dict[str, object]
            Result of the stated cache operation.
        """
        repository = self.cache.store("file")
        async with repository.lock("summary:build", timeout=3.0):
            return await repository.remember("summary:value", 60, resolver)
```

Inyecta `CachedSummary` en la acción y pasa a `get()` una función que devuelva un awaitable.

## Excepciones, cancelación y liberación

File utiliza `asyncio.wait_for()` cuando se indicó un timeout: si vence antes de adquirir, propaga `TimeoutError`. Database lanza `TimeoutError` al detectar su plazo después de un intento fallido. RedLock absorbe el vencimiento de su espera por contención, pero errores del backend, validación, red o timeouts propios del cliente pueden propagarse igualmente.

Si cancelas una tarea que espera un lock file, la espera termina sin liberar el lock de su propietario. La salida del contexto libera file inmediatamente y espera la liberación database/RedLock incluso ante cancelaciones repetidas. Una adquisición database cancelada también intenta liberar por token de propietario antes de propagar la cancelación. Los errores del backend aún pueden impedir la liberación; el lease remoto permite recuperar la disponibilidad.

No suprimas `CancelledError` para continuar como si hubieras adquirido. Usa un objeto de contexto por participante y evita adquisiciones anidadas de la misma clave: estos locks no proporcionan reentrada por tarea. No dependen de un destructor que libere automáticamente, ni la salida de un proceso ejecuta necesariamente `__aexit__()`.

Un error de liberación se propaga cuando el bloque terminó normalmente. Si el bloque ya falló, el sistema de fallos observa el error original y el fallo de limpieza y conserva la excepción original. Un lease no deshace trabajo, un bloqueo no impide escrituras externas sin participación y ningún contexto confirma ni revierte transacciones. Consulta la [referencia de API](/es/cache/api-reference).

Para coordinar fallos de caché, [`rememberOnce(..., lease=...)`](/es/cache/caching-values#repository-rememberonce) añade admisión limitada y limpieza Redis con comprobación del propietario. Su polling Redis no modifica el contrato de `repository.lock()`/RedLock descrito arriba.

```python
from orionis.cache.contracts import ICacheManager


async def cached_count(cache: ICacheManager):
    return await cache.rememberOnce("reports:count", 60, lambda: 42, wait_timeout=2)
```

<a id="ejecutar-comprobaciones-de-concurrencia-local"></a>

## Comprobación opcional: Ejecutar comprobaciones de concurrencia local

Desde la raíz de tu aplicación existente, añade este módulo completo como `app/console/commands/cache_locks_demo_command.py` (o al directorio equivalente que ya descubre tu bootstrap). Ejecútalo con `uv run orionis cache:locks-demo`. El comando recibe sus servicios del contenedor activo; no inicia ni cierra otra aplicación. Las claves del almacén de la aplicación usan UUID y se eliminan individualmente; las comprobaciones de bajo nivel que llaman a `clear()` poseen backends y archivos separados.

```python
# ruff: noqa: PLR2004, S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from orionis.cache import CacheRepository
from orionis.cache.contracts import ICacheManager
from orionis.cache.stores.file import FileCacheBackend
from orionis.cache.stores.memory import build
from orionis.console.base import BaseCommand


async def verify_file_lock(directory: Path) -> None:
    """Coordinate two file backends sharing one directory and event loop.

    Parameters
    ----------
    directory : Path
        Owned temporary directory for every cache entry in this exercise.

    Returns
    -------
    None
        Assert serialized updates, admission timeout and release after failure.
    """
    first = CacheRepository(FileCacheBackend(directory), prefix="docs")
    second = CacheRepository(FileCacheBackend(directory), prefix="docs")
    await first.set("total", 0)

    async def increment(index: int) -> None:
        """Read and write the synthetic counter under a shared file lock.

        Parameters
        ----------
        index : int
            Index selecting a wrapper around the same canonical directory.

        Returns
        -------
        None
            Persist one increment before releasing the application lock.
        """
        repository = first if index % 2 else second
        async with repository.lock("total:update", timeout=5):
            current = await repository.get("total")
            await asyncio.sleep(0)
            await repository.set("total", int(current) + 1)

    await asyncio.gather(*(increment(index) for index in range(20)))
    assert await first.get("total") == 20
    async with first.lock("occupied", timeout=1):
        try:
            async with second.lock("occupied", timeout=0.02):
                message = "A waiter must not enter the held file lock"
                raise AssertionError(message)
        except TimeoutError:
            pass
    async with second.lock("occupied", timeout=1):
        pass
    try:
        async with first.lock("failure", timeout=1):
            await first.set("written-before-error", value=True)
            message = "application failed"
            raise ValueError(message)
    except ValueError:
        pass
    assert await first.get("written-before-error") is True
    async with second.lock("failure", timeout=1):
        pass
    print(
        "file: shared directory/loop lock, total=20, timeout and "
        "release without rollback: OK",
    )


async def verify_memory_lease() -> None:
    """Show that lease expiry can admit a waiter while the first body runs.

    Returns
    -------
    None
        Assert overlap after expiry without treating memory locks as mutexes.
    """
    backend = build()
    other_backend = build()
    repository = CacheRepository(backend, prefix="docs")
    independent = CacheRepository(other_backend, prefix="docs")
    first_entered = asyncio.Event()
    overlap = asyncio.Event()
    release = asyncio.Event()

    async def holder() -> None:
        """Keep the first protected body active beyond its lease.

        Returns
        -------
        None
            Leave only after the waiter demonstrates admission.
        """
        async with repository.lock("lease", timeout=0.03):
            first_entered.set()
            await release.wait()

    async def waiter() -> None:
        """Enter after the local RedLock wait expires without reacquisition.

        Returns
        -------
        None
            Signal overlap while the holder is still inside its body.
        """
        await first_entered.wait()
        async with repository.lock("lease", timeout=0.03):
            overlap.set()
            release.set()

    tasks = [asyncio.create_task(holder()), asyncio.create_task(waiter())]
    try:
        await asyncio.wait_for(asyncio.gather(*tasks), 2)
        assert overlap.is_set()
        async with (
            repository.lock("independent", timeout=1),
            independent.lock("independent", timeout=1),
        ):
            pass
        print(
            "memory: expiry permits overlap; independent backends keep "
            "distinct lock identities: OK",
        )
    finally:
        release.set()
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await backend.close()
        await other_backend.close()


class CacheLocksDemoCommand(BaseCommand):
    """Inspect application locks and isolated lease boundaries."""

    signature: str = "cache:locks-demo"
    description: str = "Inspect application locks and isolated lease boundaries."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:
        """Inspect application locks and isolated lease boundaries.

        Parameters
        ----------
        cache : ICacheManager
            Native cache manager supplied by the existing application.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        repository = cache.store("memory")
        key = f"docs-command:{uuid4().hex}"
        try:
            async with repository.lock(f"{key}:lock", timeout=5):
                await repository.set(key, {"ready": True}, ttl=30)
                assert await repository.get(key) == {"ready": True}
        finally:
            await repository.delete(key)
        with TemporaryDirectory(prefix="orionis-cache-locks-") as directory:
            await verify_file_lock(Path(directory))
        await verify_memory_lease()
        return 0
```

Ejecuta `uv run orionis cache:locks-demo`. Debe terminar con código cero y mostrar las comprobaciones descritas en el código. El comando utiliza el arranque existente. Los directorios temporales contienen exclusivamente recursos de las comprobaciones de bajo nivel, y salen del contexto después de completar las operaciones esperadas; no contienen otro proyecto Orionis.

Vacía solo un backend aislado. Este ejemplo crea su propio almacén en memoria.

```python
from orionis.cache import CacheRepository
from orionis.cache.stores.memory import build


async def reset_test_store():
    store = CacheRepository(build())
    await store.set("report:42", "sample")
    await store.clear()
    return await store.has("report:42")
```
