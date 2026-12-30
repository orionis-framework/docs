---
title: "Referencia técnica de caché"
description: "Contratos, factorías de backends, serialización, provider y errores de caché."
editUrl: true
lastUpdated: false
---

Para operaciones de aplicación utiliza la [fachada o ICacheManager](/es/cache/manager-and-injection) y la [API completa de valores](/es/cache/caching-values). Esta referencia reúne los contratos y componentes de nivel inferior. Los backends reciben claves completas: si los utilizas directamente, no agregan el prefijo configurado.

## Contratos y exports

`orionis.cache` exporta `CacheManager`, `CacheRepository` y `FileBasedCache`. `orionis.cache.contracts` exporta `ICacheManager`, `ICacheRepository` e `IFileBasedCache`.

| Contrato | Superficie pública |
| --- | --- |
| `ICacheManager` | `store()` y los catorce proxies asíncronos de valores de la [guía del manager](/es/cache/manager-and-injection#manager-proxies). `store()` anota `ICacheRepository`, mientras que la implementación retorna `CacheRepository`. |
| `ICacheRepository` | Quince operaciones asíncronas: los catorce proxies de valores y `replace()`. |
| `IFileBasedCache` | Interfaz estructural que la clase nativa cumple sin heredar esta ABC: `get() -> dict \| None`, `save(data: dict) -> tuple[int, str]` y `clear() -> bool`, todos síncronos. |

`ICacheManager` e `ICacheRepository` exponen la fábrica síncrona `lock(key, timeout=None) -> CacheLock`. `ICacheManager.lock()` delega en el almacén predeterminado. Un repositorio personalizado debe implementar `lock()` para admitirlo, pues el método base lanza `NotImplementedError`. El proveedor nativo registra `ICacheManager` para inyección.

```python
from orionis.cache import FileBasedCache


def read_index(index: FileBasedCache):
    data = index.get()
    if data is None:
        data = {"routes": ["orders"]}
        index.save(data)
    return data
```

## Construir repositorios y contextos de bloqueo

```text
from orionis.cache import CacheRepository
from orionis.cache.locks.lock import CacheLock

CacheRepository(backend: Any, prefix: str = "") -> None
CacheLock(backend: Any, key: str, timeout: float | None = None) -> None
async CacheLock.__aenter__() -> Self
async CacheLock.__aexit__(
    exc_type: type[BaseException] | None,
    exc_val: BaseException | None,
    exc_tb: types.TracebackType | None,
) -> None
```

`CacheRepository` envuelve el backend recibido sin configurarlo ni clonarlo. Añade `prefix:` solo si el prefijo no está vacío. `CacheLock` recibe un backend raw y una clave completa; en aplicación usa `repository.lock(...)` para aplicar el prefijo. Se entra con `async with`: construirlo no lo adquiere. La salida libera su implementación y conserva un fallo previo del bloque cuando también falla la limpieza. Consulta los tiempos y leases específicos en [bloqueos](/es/cache/locks).

```python
from orionis.cache import CacheRepository
from orionis.cache.stores.memory import build


async def guarded_update():
    repository = CacheRepository(build(), prefix="reports")
    async with repository.lock("summary", timeout=5):
        await repository.set("ready", False)
        return await repository.replace("ready", True)
```

```python
from orionis.cache.locks.lock import CacheLock
from orionis.cache.stores.memory import build


async def test_lock():
    backend = build()
    async with CacheLock(backend, key="test:counter", timeout=5):
        await backend.set("test:counter", 1)
        return await backend.get("test:counter")
```

<a id="backend-file"></a>

## FileCacheBackend

```text
from orionis.cache.stores.file import FileCacheBackend
FileCacheBackend(path: Path) -> None
```

Resuelve `path`, crea sus directorios y prepara los locks internos por archivos. El I/O de sus métodos asíncronos se delega a hilos. No utiliza el contrato de discos de Storage: es el backend interno de caché y su configuración vive en `config/cache.py`.

<a id="backend-locknamespace"></a>

`lockNamespace` es una **propiedad** de solo lectura que retorna el directorio absoluto como `Path`. `CacheLock` la utiliza para distinguir almacenes. No la invoques como un método. Los locks de archivo internos coordinan operaciones sobre entradas entre procesos; el contexto de negocio `repository.lock()` tiene un [alcance diferente](/es/cache/locks).

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.cache.stores.file import FileCacheBackend


def test_directory():
    with TemporaryDirectory() as root:
        store = FileCacheBackend(Path(root))
        return store.lockNamespace == Path(root).resolve()
```

<a id="backend-database"></a>

## DatabaseCacheBackend y su factoría

```text
from orionis.cache.stores.database import DatabaseCacheBackend, build
DatabaseCacheBackend(connection: IConnection, table: str, lock_table: str | None = None) -> None
build(connection: IConnection, table: str, lock_table: str | None = None) -> DatabaseCacheBackend
```

`build()` solo construye el backend. La conexión debe ofrecer restricciones únicas efectivas; de lo contrario se lanza `QueryException`. La primera operación que necesita esquema prepara las tablas de entradas y locks, con fallback `cache_locks` para `lock_table`. Las claves y los tokens owner usan columnas de longitud 255. Se requieren nombres de tabla distintos y permisos de creación; el constructor directo no aplica las validaciones de las entidades de configuración.

El método público `async migrate() -> None` prepara ambas tablas por la misma inicialización diferida y no devuelve historial de migraciones. Es independiente de las migraciones de esquema de la aplicación.

La ruta habitual para usarlo es `cache.store("database")`, que resuelve la conexión del ORM y aplica el prefijo. Consulta la [configuración de Database](/es/cache/configuration#config-database).

Pasa la conexión del ORM destinada a esta caché.

```python
from orionis.cache.stores.database import build


async def prepare_tables(connection):
    backend = build(connection, "report_cache", lock_table="report_locks")
    await backend.migrate()
    return backend
```

Usa una conexión de prueba con permiso para crear estas tablas.

```python
from orionis.cache.stores.database import DatabaseCacheBackend


async def make_test_store(connection):
    backend = DatabaseCacheBackend(connection, "demo_entries", lock_table="demo_locks")
    await backend.migrate()
    return backend
```

## API común de los backends File y Database

Las firmas siguientes existen en ambas implementaciones. Son asíncronas y reciben claves `str`. `value`, `default` y los elementos de lotes son `Any`; el contenido debe poder codificarse mediante JSON de msgspec. Los retornos de `delete()` y los lotes son distintos de los métodos del repositorio.

<a id="backend-get"></a>

### get(key: str, default: Any = None) → Any

Devuelve el valor o `default` si la entrada falta o expiró. Un `None` guardado se conserva como valor presente. La expiración se limpia al leer; File y Database usan segundos Unix epoch del reloj de pared. La lectura ordinaria de File trata los errores de E/S o de JSON como ausencia. `add` exige una lectura más estricta. Database propaga errores SQL y convierte un payload JSON inválido a `None`.

```python
from orionis.cache.stores.file import FileCacheBackend


async def read_total(backend: FileCacheBackend):
    return await backend.get("report:42:total", default=0)
```

<a id="backend-set"></a>

### set(key: str, value: Any, ttl: float | None = None) → bool

Guarda o reemplaza el valor y su expiración, devolviendo `True` al completar. `None` elimina el TTL; cero vence inmediatamente. File publica mediante archivo temporal y renombrado bajo su lock. Database intenta actualizar y, si no afectó filas, insertar; ante un conflicto de inserción intenta actualizar otra vez. No ofrece una transacción de varias operaciones.

```python
from orionis.cache.stores.file import FileCacheBackend


async def store_total(backend: FileCacheBackend):
    return await backend.set("report:42:total", 80, ttl=300)
```

<a id="backend-replace"></a>

### replace(key: str, value: Any, ttl: float | None = None) → bool

Reemplaza solamente una entrada vigente y devuelve si se actualizó. File comprueba y publica bajo el mismo lock por archivo. Database ejecuta un `UPDATE` condicionado a clave y expiración. No crea una entrada eliminada o vencida. Esta operación se expone en `CacheRepository`, no como proxy del manager.

```python
from orionis.cache.stores.file import FileCacheBackend


async def update_total(backend: FileCacheBackend):
    return await backend.replace("report:42:total", 81, ttl=300)
```

<a id="backend-exists"></a>

### exists(key: str) → bool

Consulta con un sentinel; distingue un `None` almacenado de una ausencia. Puede eliminar una entrada expirada durante la consulta.

```python
from orionis.cache.stores.file import FileCacheBackend


async def is_cached(backend: FileCacheBackend):
    return await backend.exists("report:42:total")
```

<a id="backend-delete"></a>

### delete(key: str) → int

File retorna `1` si eliminó el archivo y `0` si faltaba; Database retorna las filas eliminadas. La eliminación no comprueba primero que el valor siga vigente. El repositorio convierte este número a `bool`.

```python
from orionis.cache.stores.file import FileCacheBackend


async def remove_total(backend: FileCacheBackend):
    return await backend.delete("report:42:total") == 1
```

<a id="backend-clear"></a>

### clear() → bool

File elimina los `*.json` y temporales `*.tmp` de su directorio; conserva los archivos internos de locks. Database elimina todas las filas de la tabla de entradas, sin borrar la tabla de locks. Devuelven `True` al completar. No filtran por prefijo ni coordinan globalmente todos los escritores.

```python
from orionis.cache.stores.file import FileCacheBackend


async def reset_fixture():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as folder:
        backend = FileCacheBackend(Path(folder))
        await backend.set("sample", 80)
        await backend.clear()
        return await backend.exists("sample")
```

<a id="backend-multiget"></a>

### multiGet(keys: list[str], default: Any = None) → list[Any]

`multiGet([])` devuelve `[]`. File lee las entradas en secuencia. Database agrupa hasta 500 claves solicitadas por lote y consulta mediante `IN` con las claves distintas de cada lote. Una solicitud de 501 claves necesita dos lotes. Un lote con coincidencias exactas requiere una lectura. Para otras grafías equivalentes según la intercalación de la base de datos, se necesitan hasta dos lecturas más por lote. La limpieza de filas caducadas puede requerir consultas adicionales.

Ambos backends devuelven una lista en el orden solicitado, incluidos los duplicados. Las claves ausentes o expiradas reciben `default`. Un `None` almacenado sigue siendo `None`. El repositorio utiliza el alias `multi_get` y devuelve un diccionario desde `getMany()`, donde cada clave repetida aparece una sola vez.

```python
from orionis.cache.stores.file import FileCacheBackend


async def read_batch(backend: FileCacheBackend):
    return await backend.multiGet(["report:42", "report:43"], default=0)
```

<a id="backend-multiset"></a>

### multiSet(pairs: list[tuple[str, Any]], ttl: float | None = None) → bool

Aplica un TTL común y devuelve `True` si tiene éxito. File escribe cada par en orden en una sola ejecución del worker. Database usa lotes de hasta 300 pares en SQLite y PostgreSQL fuera de una transacción del llamador. Recurre a escrituras individuales en orden con otros drivers, dentro de una transacción explícita o ante el rechazo recuperable de un lote. Si se repite una clave, prevalece el último valor. Tras un error pueden quedar escrituras previas. El repositorio usa el alias `multi_set = multiSet`.

```python
from orionis.cache.stores.file import FileCacheBackend


async def write_batch(backend: FileCacheBackend):
    return await backend.multiSet([("report:42", 80), ("report:43", 95)], ttl=60)
```

<a id="backend-add"></a>

### add(key: str, value: Any, ttl: float | None = None) → bool

Devuelve `True` al crear la entrada. Una entrada vigente provoca `ValueError`, que el repositorio convierte en `False`. File comprueba la entrada y publica su reemplazo bajo el mismo bloqueo entre procesos. Puede sustituir una entrada expirada o un JSON dañado. Un error de lectura como `PermissionError` se propaga y deja intacto el archivo anterior. Database elimina primero la fila vencida e intenta insertar bajo una restricción única. Si falla el SQL y la clave no existe, se propaga el error.

```python
from orionis.cache.stores.file import FileCacheBackend


async def claim_export(backend: FileCacheBackend):
    return await backend.add("export:42", "queued", ttl=120)
```

<a id="backend-increment"></a>

### increment(key: str, delta: int = 1) → int

Suma `delta` al entero almacenado; crea el contador con ese valor si falta. Admite un delta negativo. Mantiene la expiración de una entrada existente. File protege lectura, conversión con `int()` y escritura bajo su lock; Database realiza hasta 25 intentos de comparar y actualizar el payload anterior. Si agota esa contención lanza `QueryException`. Los valores no convertibles a entero producen errores de conversión. Para restar, el repositorio invoca este mismo método con `-amount`.

```python
from orionis.cache.stores.file import FileCacheBackend


async def count_batch(backend: FileCacheBackend):
    return await backend.increment("report:rows", delta=50)
```

## acquireLock(key: str, owner: str, lease: float) → bool

Método asíncrono exclusivo de `DatabaseCacheBackend`: realiza **un intento**, sin esperar. Inserta una fila con expiración `time.time() + lease`; ante un conflicto intenta actualizar solo si expiró o ya pertenece al mismo `owner`. Retorna si consiguió la fila. Utiliza un token de propietario único por intento lógico. El código captura cualquier `QueryException` de la inserción y prueba esa actualización; no clasifica su causa. Los errores de la actualización pueden propagarse.

```python
from orionis.cache.stores.database import DatabaseCacheBackend


async def claim_rebuild(backend: DatabaseCacheBackend):
    from uuid import uuid4
    owner = uuid4().hex
    if not await backend.acquireLock("reports", owner, lease=15):
        return False
    try:
        return await backend.set("reports:ready", True, ttl=60)
    finally:
        await backend.releaseLock("reports", owner)
```

<a id="backend-releaselock"></a>

## releaseLock(key: str, owner: str) → None

Elimina asíncronamente la fila solo cuando coinciden clave y owner. No retorna un indicador ni renueva el lease. `CacheLock` administra token, espera, reintentos y liberación; utiliza su [contexto](/es/cache/locks) en vez de implementar estos detalles en cada consumidor.

Pasa el identificador de propietario creado al adquirir el bloqueo.

```python
from orionis.cache.stores.database import DatabaseCacheBackend


async def finish_rebuild(backend: DatabaseCacheBackend, owner: str):
    await backend.releaseLock("reports", owner)
```

<a id="backend-memory"></a>

## Factoría memory

```text
from orionis.cache.stores.memory import build
build() -> SimpleMemoryCache
```

Construye `aiocache.SimpleMemoryCache(serializer=MsgspecSerializer())`. Cada llamada crea un backend independiente; la reutilización por nombre la aporta el manager. Su `clear()` solo vacía esa instancia. Sus métodos pertenecen a aiocache; la API estable de aplicación explicada aquí es la del repositorio de Orionis.

```python
from orionis.cache.stores.memory import build


async def read_memory():
    backend = build()
    try:
        return await backend.get("report:42")
    finally:
        await backend.close()
```

<a id="backend-redis"></a>

## Factoría redis

```text
from orionis.cache.stores.redis import build
build(endpoint: str = "127.0.0.1", port: int = 6379, db: int = 0, password: str | None = None) -> RedisCache
```

Construye `aiocache.RedisCache` con `MsgspecSerializer`, convierte `port` y `db` mediante `int()`, normaliza una contraseña vacía a `None` y fuerza protocolo Redis 2 mediante `connection_pool_kwargs`. No ofrece parámetros Orionis de TLS, cluster, username o socket Unix. `clear()` termina en `FLUSHDB`, sin restringirse a un prefijo.

```python
from orionis.cache.stores.redis import build


async def read_redis():
    backend = build(endpoint="127.0.0.1", port=6379, db=0)
    try:
        return await backend.get("report:42")
    finally:
        await backend.close()
```

<a id="backend-memcached"></a>

## Factoría memcached

```text
from orionis.cache.stores.memcached import build
build(endpoint: str = "127.0.0.1", port: int = 11211) -> MemcachedCache
```

Construye `aiocache.MemcachedCache` con `MsgspecSerializer` y convierte `port` a entero. No agrega opciones de autenticación o TLS. `clear()` ejecuta `flush_all` sobre el servicio compartido. Los TTL se trasladan a `exptime`: utiliza enteros y considera sus [límites específicos](/es/cache/stores-and-drivers#driver-memcached).

```python
from orionis.cache.stores.memcached import build


async def read_memcached():
    backend = build(endpoint="127.0.0.1", port=11211)
    try:
        return await backend.get("report:42")
    finally:
        await backend.close()
```

<a id="msgspec-serializer"></a>

## MsgspecSerializer

Extiende `aiocache.serializers.BaseSerializer`. `DEFAULT_ENCODING = None` conserva bytes sin decodificación UTF-8 adicional. Lo usan las tres factorías anteriores; File y Database codifican directamente con msgspec. Esta clase no es el `Serializer` enriquecido de [artefactos](/es/cache/source-artifacts).

<a id="msgspec-dumps"></a>

### dumps(value: Any) → bytes

Ejecuta `msgspec.json.encode(value)`. Admite los tipos que ese codificador puede representar; no garantiza reconstruir tipos Python con identidad original. Un objeto no soportado produce un error de codificación.

```python
from orionis.cache.serializers.json import MsgspecSerializer

encoded = MsgspecSerializer().dumps({"count": 3})
print(len(encoded))
```

<a id="msgspec-loads"></a>

<a id="loadsdata-bytes--str--float--none--any"></a>

### loads(data: object) → Any

`None` permanece `None`; convierte `str` a bytes y decodifica bytes, bytearray o memoryview como JSON. Otros valores nativos se retornan directamente, para contadores de memoria que evitan `dumps()`. JSON inválido genera error de decodificación.

```python
from orionis.cache.serializers.json import MsgspecSerializer

serializer = MsgspecSerializer()
payload = serializer.dumps({"ready": True, "count": 3})
assert isinstance(payload, bytes)
assert serializer.loads(payload) == {"ready": True, "count": 3}
assert serializer.loads(None) is None
```

<a id="provider"></a>

## CacheProvider

`provides() -> list[type]` es un método de clase que retorna `[ICacheManager]`. `register() -> None` enlaza ese contrato como singleton a `CacheManager`. `async boot() -> None` ejecuta `await CacheFacade.pin()` para fijar la fachada al servicio resuelto. El provider se incluye en el registro nativo y es diferido; su ciclo no supone abrir todos los almacenes ni comprobar servidores externos.

En una prueba con una aplicación nueva, ejecuta el proveedor antes de resolver el servicio. Omite este paso en el arranque normal.

```python
from orionis.cache.provider import CacheProvider


async def install_for_test(app):
    provider = CacheProvider(app)
    provider.register()
    await provider.boot()
    return provider.provides()
```

<a id="facade-accessor"></a>

## Cache.getFacadeAccessor() → type

Este método de clase retorna `ICacheManager`. Es el punto de enlace de la fachada con el contenedor; no es un método de acceso a valores ni requiere invocación manual. La clase base aporta `resolve()` y la resolución de llamadas; consulta el [uso de la fachada](/es/cache/manager-and-injection#facade).

```python
from orionis.support.facades import Cache
from orionis.cache.contracts import ICacheManager

assert Cache.getFacadeAccessor() is ICacheManager
```

```python
from orionis.support.facades import Cache


async def check_facade():
    await Cache.pin()
    manager = await Cache.resolve()
    return manager.store()
```

<a id="exceptions"></a>

## Errores y límites del contrato

`CacheException` hereda de `Exception`; `CacheStoreException` hereda de ella y señala almacenes desconocidos, configuración ausente o un backend personalizado sin reemplazo atómico. No existe una conversión universal de errores externos a estas clases. Las lecturas de valores File reportan los `OSError` de lectura y el JSON inválido y retornan una ausencia; los sobres inutilizables también retornan una ausencia. Los fallos de escritura o limpieza pueden propagarse. Database reporta un payload JSON inválido y retorna `None`; los errores SQL se propagan. `MsgspecSerializer.loads()` directo propaga errores de decodificación. El comportamiento de los artefactos `FileBasedCache`/`Serializer` es [independiente](/es/cache/source-artifacts#serializer-loadfromfile). Los timeouts, fallos de conexión, conversión numérica y `QueryException` pueden conservar su tipo original.

El manager no implementa un fallback automático a memoria si un servidor falla. Define explícitamente cómo debe responder tu aplicación si no puede leer, calcular o guardar una entrada; no captures indiscriminadamente errores del resolver como si fueran simples ausencias de caché.

## Ejecución por lotes de File

`FileCacheBackend.multiGet()` y `multiSet()` ejecutan el lote completo mediante una invocación al worker. Conservan el orden de las claves, duplicados en lecturas, valores predeterminados, bloqueos por archivo y TTL por clave. Las escrituras siguen siendo secuenciales y sin rollback; la cancelación se detiene entre entradas después de completar la operación nativa en curso. Database agrupa las lecturas de `multiGet()` en lotes de hasta 500 claves y puede agrupar las [escrituras de `multiSet()`](#backend-multiset). Estos métodos retornan listas o booleanos; `getMany()` del repositorio sigue retornando un diccionario.

## Comprobación opcional: inspeccionar contratos del backend

Desde la raíz de tu aplicación existente, añade este módulo completo como `app/console/commands/cache_backend_demo_command.py` (o al directorio equivalente que ya descubre tu bootstrap). Ejecútalo con `uv run orionis cache:backend-demo`. El comando recibe sus servicios del contenedor activo; no inicia ni cierra otra aplicación. Las claves del almacén de la aplicación usan UUID y se eliminan individualmente; las comprobaciones de bajo nivel que llaman a `clear()` poseen backends y archivos separados.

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
from orionis.cache.serializers.json import MsgspecSerializer
from orionis.cache.stores.file import FileCacheBackend
from orionis.cache.stores.memory import build
from orionis.console.base import BaseCommand


class CacheBackendDemoCommand(BaseCommand):
    """Inspect isolated backend contracts from an application command."""

    signature: str = "cache:backend-demo"
    description: str = "Inspect isolated backend contracts from an application command."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:  # noqa: PLR0915
        """Inspect isolated backend contracts from an application command.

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
        memory = build()
        try:
            repository = CacheRepository(memory, prefix="docs")
            assert await repository.set("value", {"ready": True}, ttl=30)
            assert await memory.get("docs:value") == {"ready": True}
            assert await memory.get("value") is None
            serializer = MsgspecSerializer()
            assert serializer.loads(memoryview(serializer.dumps({"ready": True}))) == {
                "ready": True,
            }
            assert serializer.loads(7) == 7
            assert serializer.loads(None) is None
            with TemporaryDirectory(prefix="orionis-backend-demo-") as directory:
                backend = FileCacheBackend(Path(directory))
                assert backend.lockNamespace == (
                    await asyncio.to_thread(Path(directory).resolve)
                )
                assert await backend.set("null", None, ttl=30)
                sentinel = object()
                assert await backend.get("missing", default=sentinel) is sentinel
                assert await backend.exists("null")
                assert await backend.get("null", default=sentinel) is None
                assert await backend.multiSet([("a", 1), ("b", 2)], ttl=30)
                assert await backend.multi_get(
                    ["b", "missing", "a", "a"],
                    default="absent",
                ) == [2, "absent", 1, 1]
                assert await backend.replace("a", 3, ttl=30)
                assert not await backend.replace("missing", 3)
                assert await backend.add("new", 1)
                try:
                    await backend.add("new", 2)
                except ValueError:
                    pass
                else:
                    message = "Raw add must report an existing live key"
                    raise AssertionError(message)
                assert await backend.increment("counter", 2) == 2
                assert await backend.increment("counter", -1) == 1
                assert await backend.delete("new") == 1
                assert await backend.delete("new") == 0
                repository = CacheRepository(backend, prefix="docs")
                assert await repository.setMany({"a": 1, "b": 2}, ttl=30)
                assert await repository.getMany(["b", "missing"]) == {
                    "b": 2,
                    "missing": None,
                }
                assert await repository.replace("a", 3, ttl=30)
                assert not await repository.add("a", 4)
                assert await repository.delete("a") is True
                assert await backend.clear()
                assert await backend.multiGet(["a", "docs:b"]) == [None, None]
            print(
                "backend: raw keys, prefixes, nulls, batches, replacement and "
                "counters: OK",
            )
        finally:
            await memory.close()
        return 0
```

Ejecuta `uv run orionis cache:backend-demo`. Debe terminar con código cero y mostrar las comprobaciones descritas en el código. El comando utiliza el arranque existente. Los directorios temporales contienen exclusivamente recursos de las comprobaciones de bajo nivel, y salen del contexto después de completar las operaciones esperadas; no contienen otro proyecto Orionis.


<a id="backend-acquirelock"></a>
