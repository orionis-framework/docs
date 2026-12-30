---
title: "Configuración de caché"
description: "Referencia de config/cache.py: stores, drivers, prefijos, variables de entorno y validación de cada backend."
editUrl: true
lastUpdated: false
---

Desde la raíz de tu aplicación existente, consulta la [guía de contexto](/es/cache#cache-demo). Ejecuta los comandos siguientes desde su raíz. Los ejemplos no requieren Redis ni Memcached; la configuración de esos servicios se presenta aparte y requiere una instancia aprovisionada por ti.

<a id="config-cache"></a>

## Configuración general: Cache

| Campo | Tipo y predeterminado | Efecto |
|---|---|---|
| `default` | `Drivers \| str`; `CACHE_STORE`, por defecto `file`. | Selecciona el repositorio utilizado por las operaciones del manager y por `store()` sin nombre. |
| `prefix` | `str`; `CACHE_PREFIX`, por defecto `""` en `BootstrapCache`. | Antepone `<prefix>:` a cada clave cuando no está vacío. |
| `stores` | `Stores \| dict`; fábrica `Stores(...)`. | Define las opciones de cada backend. Los diccionarios se convierten en entidades. |

La entidad base `Cache`, si la construyes directamente, usa `"orionis"` como prefijo por defecto. El archivo incluido `BootstrapCache` lo sustituye por `""`. En ambos casos, un valor definido en `CACHE_PREFIX` tiene prioridad.

```dotenv
CACHE_STORE=file
CACHE_PREFIX=shop
```

Con este prefijo, `products:featured` se entrega al backend como `shop:products:featured`. No se recorta ni se añade un separador distinto: `prefix="shop:"` produciría `shop::products:featured`. Se admite la cadena vacía; otros tipos producen `TypeError`. En `.env`, usa `CACHE_PREFIX=str:` para una cadena vacía explícita: un valor desnudo `CACHE_PREFIX=` se interpreta como `None` y no supera esta validación.

El prefijo separa nombres de claves, pero **no limita `clear()`**. Esa operación no recibe el prefijo: limpia todos los datos del backend seleccionado. En Redis afecta a la base de datos configurada y en Memcached a la instancia. Revisa [alcance y aislamiento](/es/cache/stores-and-drivers#namespace) antes de compartir un backend.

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

<a id="config-drivers"></a>

### Nombres de almacén

`Drivers` expone `FILE`, `MEMORY`, `REDIS`, `MEMCACHED` y `DATABASE`, con valores `file`, `memory`, `redis`, `memcached` y `database`.

El campo `default` acepta un miembro de ese enum o una cadena. La cadena se recorta y normaliza: `" REDIS "` se convierte en `"redis"`. Un nombre desconocido produce `ValueError`; un tipo distinto de cadena o `Drivers` produce `TypeError`.

La selección explícita mediante `manager.store("redis")` no aplica esa normalización; utiliza los nombres canónicos. `store(None)` y `store("")` seleccionan el predeterminado. Un nombre desconocido produce `CacheStoreException`, sin cambiar al store `file`.

```python
from orionis.support.facades import Cache


async def report_store():
    cache = await Cache.resolve()
    return cache.store("memory")
```

<a id="config-stores"></a>

## Entradas de Stores

Importa las entidades desde el módulo público:

```python
from orionis.foundation.config.cache import Cache, Database, Drivers, File, Memcached, Memory, Redis, Stores
```

| Campo | Valor admitido | Valor omitido |
|---|---|---|
| `file` | `File \| dict`. | Nueva entidad `File()`. No admite `None`. |
| `memory` | `Memory \| dict \| None`. | Nueva entidad `Memory()`. |
| `redis` | `Redis \| dict \| None`. | Nueva entidad `Redis()`. |
| `memcached` | `Memcached \| dict \| None`. | Nueva entidad `Memcached()`. |
| `database` | `Database \| dict \| None`. | Nueva entidad `Database()`. |

Cada diccionario se convierte en su entidad y pasa por su validación. Las fábricas crean instancias independientes; no se comparte una configuración mutable entre construcciones.

`Stores(redis=None)`, `Stores(memcached=None)` y `Stores(database=None)` dejan esas entradas sin configurar: seleccionarlas produce `CacheStoreException`. `memory=None` es aceptado por la entidad, pero el manager construye el backend de memoria sin consultar ese campo; no desactiva `store("memory")`.

El administrador nativo resuelve cinco nombres de almacén. `Stores(secondary={"driver": "memory"})` conserva `secondary` como atributo adicional, pero `manager.store("secondary")` lanza `CacheStoreException` porque el administrador carece de un backend para ese nombre. Selecciona `manager.store("memory")` para usar el backend de memoria incorporado.

<a id="config-file"></a>

## Archivos: File

| Campo | Variable y predeterminado | Tipo y validación |
|---|---|---|
| `driver` | Sin variable; `"file"`. | Debe ser exactamente `"file"`; otro valor produce `TypeError`. |
| `path` | `CACHE_FILE_PATH`; `"storage/framework/cache/data"`. | `str` no vacía ni compuesta solo por espacios. Tipo incorrecto: `TypeError`; ruta vacía: `ValueError`. |

Una ruta relativa se resuelve contra `app.basePath`; una absoluta se conserva y el backend la normaliza con `resolve()`. El directorio se crea al construir el backend, no al construir `File(...)`.

```dotenv
CACHE_STORE=file
CACHE_FILE_PATH=storage/framework/cache/data
```

Utiliza un directorio dedicado a caché. Sus entradas son archivos JSON cuyo nombre deriva de la clave; `clear()` elimina los archivos `.json` y `.tmp` del directorio. El path también identifica el espacio de los locks de archivo dentro del mismo event loop.

<a id="config-memory"></a>

## Memoria: Memory

| Campo | Variable y predeterminado | Tipo y validación |
|---|---|---|
| `driver` | Sin variable; `"memory"`. | Debe ser exactamente `"memory"`; otro valor produce `TypeError`. |

No tiene parámetros de conexión, límite de capacidad ni política de expulsión configurables en esta entidad. Cada backend mantiene sus propios datos en memoria.

```dotenv
CACHE_STORE=memory
```

<a id="config-redis"></a>

## Redis: Redis

| Campo | Variable y predeterminado | Tipo y validación |
|---|---|---|
| `driver` | Sin variable; `"redis"`. | Debe ser exactamente `"redis"`; otro valor produce `ValueError`. |
| `endpoint` | `REDIS_HOST`; `"127.0.0.1"`. | `str \| None`. `None` o `""` se resuelven a `127.0.0.1` al construir el backend. |
| `port` | `REDIS_PORT`; `6379`. | `int` entre 1 y 65535; no acepta booleanos ni cadenas numéricas. |
| `db` | `REDIS_DB`; `0`. | `int` mayor o igual que cero; no acepta booleanos. |
| `password` | `REDIS_PASSWORD`; `None`. | `str \| None`; la cadena vacía se entrega al cliente como `None`. |

Los tipos inválidos producen `TypeError`; puertos fuera de rango o `db` negativo, `ValueError`. Se valida el tipo de `endpoint`, no que sea una dirección accesible. Las cadenas compuestas por espacios no se normalizan a localhost.

```dotenv
CACHE_STORE=redis
CACHE_PREFIX=shop
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_DB=0
```

Define `REDIS_PASSWORD` cuando el servidor requiera contraseña. El constructor Redis nativo pasa al cliente la dirección, el puerto, la base y la contraseña, y configura RESP 2. Los atributos adicionales de la entidad, como `tls`, no tienen efecto en esa conexión.

<a id="config-memcached"></a>

## Memcached: Memcached

| Campo | Variable y predeterminado | Tipo y validación |
|---|---|---|
| `driver` | Sin variable; `"memcached"`. | Debe ser exactamente `"memcached"`; otro valor produce `ValueError`. |
| `endpoint` | `MEMCACHED_HOST`; `"127.0.0.1"`. | `str \| None`. `None` o `""` se resuelven a `127.0.0.1`. |
| `port` | `MEMCACHED_PORT`; `11211`. | `int` entre 1 y 65535; no acepta booleanos ni cadenas numéricas. |

Tipo incorrecto: `TypeError`; puerto fuera de rango: `ValueError`. La entidad no expone autenticación, TLS, una lista de servidores ni un namespace propio del cliente.

```dotenv
CACHE_STORE=memcached
CACHE_PREFIX=shop
MEMCACHED_HOST=127.0.0.1
MEMCACHED_PORT=11211
```

<a id="config-database"></a>

## Base de datos: Database

| Campo | Variable y predeterminado | Tipo y validación |
|---|---|---|
| `driver` | Sin variable; `"database"`. | Debe ser exactamente `"database"`; otro valor produce `ValueError`. |
| `connection` | `DB_CACHE_CONNECTION`; `None`. | `str \| None`. Nombre de una conexión del sistema Database. `None` utiliza la resolución de conexión predeterminada. |
| `table` | `DB_CACHE_TABLE`; `"cache"`. | `str` que coincide con `[a-z_]+`: solo minúsculas ASCII y guiones bajos, sin dígitos ni espacios. |
| `lock_table` | `DB_CACHE_LOCK_TABLE`; `"cache_locks"`. | El mismo formato de nombre o `None`; el backend utiliza `cache_locks` si recibe `None`. |

Un tipo incorrecto produce `TypeError`; un nombre de tabla inválido, `ValueError`. Utiliza **nombres distintos** para entradas y locks. Aunque la entidad no rechaza que sean iguales, sus tablas requieren columnas diferentes y no constituyen una configuración válida para utilizar ambos componentes.

```dotenv
CACHE_STORE=database
CACHE_PREFIX=shop
DB_CACHE_TABLE=application_cache
DB_CACHE_LOCK_TABLE=application_cache_locks
```

Para una conexión específica, define `DB_CACHE_CONNECTION` con un nombre declarado en `config/database.py`. Entradas y locks utilizan esa misma conexión; no existe un campo `lock_connection`.

[`cache:migrate`](/es/database/commands#cache-migrate) permite preparar ambas tablas SQL antes de usarlas. Lee esta configuración del store de base de datos aunque haya otro store activo, conserva los datos existentes y no admite `--database`.

Las tablas se crean de forma diferida en la primera operación de I/O, con protección para conservar las existentes. La conexión debe poder crear las que falten. El backend no modifica tablas incompatibles ya existentes: reserva nombres exclusivos con la estructura que describe [el driver database](/es/cache/stores-and-drivers#driver-database). Requiere claves únicas efectivas y rechaza conexiones como Amazon Redshift, que no ofrecen esa garantía.

## Personalizar el archivo completo

Solo si decides elegir Memory como predeterminado del proyecto, esta referencia muestra esa configuración. No la requieren el controlador de la aplicación ni las comprobaciones opcionales. Integra los campos deseados en las factories existentes; en otro caso conserva el predeterminado, prefijos, backends y rutas actuales:

```python
from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.cache import Cache, Drivers, File, Memory, Stores

@dataclass(frozen=True, kw_only=True)
class BootstrapCache(Cache):
    """Define BootstrapCache for the cache integration example."""

    default: Drivers | str = field(default_factory=lambda: Env.get('CACHE_STORE', Drivers.MEMORY))
    prefix: str = field(default_factory=lambda: Env.get('CACHE_PREFIX', 'shop'))
    stores: Stores | dict = field(default_factory=lambda: Stores(file=File(path=Env.get('CACHE_FILE_PATH', 'storage/framework/cache/data')), memory=Memory()))
```

Las entradas omitidas se crean con sus valores y variables de entorno. Para desactivar Redis, por ejemplo, pasa `redis=None` explícitamente. El manager conserva los repositorios ya construidos: cambiar el entorno después no los reconstruye ni cambia su prefijo.

### Diccionarios equivalentes

```python
from orionis.foundation.config.cache import Cache
settings = Cache(default='memory', prefix='shop', stores={'file': {'driver': 'file', 'path': 'storage/framework/cache/data'}, 'memory': {'driver': 'memory'}, 'redis': None, 'memcached': None, 'database': None})
```

Las entidades nativas `Cache`, `Stores` y las de cada almacén conservan los atributos públicos adicionales en `toDict()`. Las opciones declaradas siguen validándose. Usa enteros para los puertos y `db`. Un nombre adicional debe ser un identificador Python, no puede ser una palabra reservada, empezar por guion bajo ni ocultar un miembro como `toDict`. La subclase `BootstrapCache` de la plantilla genera su propio constructor y acepta sus campos declarados en el nivel superior.

Consulta [drivers y almacenes](/es/cache/stores-and-drivers) para elegir su alcance y [fachada e inyección](/es/cache/manager-and-injection) para utilizarlos desde tus componentes.

```python
from orionis.foundation.config.cache import Cache

print(Cache().toDict()["default"])
```

## Variables y arranque

Establece las variables antes del arranque. `Env` interpreta enteros y booleanos sin prefijo; la configuración de aplicación no necesita `cast()`. Para una contraseña de apariencia numérica usa `REDIS_PASSWORD=str:12345`, evitando convertirla en entero. Omite una credencial o nombre de conexión opcional si deseas su valor `None` predeterminado. No imprimas credenciales efectivas para depurar. Cambiar `.env` después de resolver el gestor no reconstruye clientes ni prefijos.

<a id="validar-opciones-sin-abrir-un-backend"></a>

## Comprobación opcional: Validar opciones sin abrir un backend

Desde la raíz de tu aplicación existente, añade este módulo completo como `app/console/commands/cache_config_demo_command.py` (o al directorio equivalente que ya descubre tu bootstrap). Ejecútalo con `uv run orionis cache:config-demo`. El comando recibe sus servicios del contenedor activo; no inicia ni cierra otra aplicación.

```python
# ruff: noqa: S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

from orionis.console.base import BaseCommand
from orionis.foundation.config.cache import Cache as CacheConfig
from orionis.foundation.config.cache import Database, File, Redis
from orionis.foundation.contracts.application import IApplication


class CacheConfigDemoCommand(BaseCommand):
    """Validate cache entities using the existing command runner."""

    signature: str = "cache:config-demo"
    description: str = "Validate cache entities using the existing command runner."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Validate cache entities using the existing command runner.

        Parameters
        ----------
        app : IApplication
            Current application supplying paths, configuration and container services.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        assert app.config("cache.default") is not None
        settings = CacheConfig(
            default=" MEMORY ",
            prefix="catalog",
            stores={
                "file": {"path": "storage/framework/cache/catalog"},
                "redis": None,
                "memcached": None,
                "database": None,
            },
        )
        assert settings.default == "memory"
        assert settings.prefix == "catalog"
        assert settings.stores.file.path == "storage/framework/cache/catalog"
        assert settings.stores.redis is None
        for constructor, arguments, expected in (
            (CacheConfig, {"default": "unknown"}, ValueError),
            (CacheConfig, {"prefix": 42}, TypeError),
            (File, {"path": " "}, ValueError),
            (Redis, {"port": "6379"}, TypeError),
            (Database, {"table": "cache-entries"}, ValueError),
        ):
            try:
                constructor(**arguments)
            except expected:
                pass
            else:
                message = "An invalid cache setting was accepted"
                raise AssertionError(message)
        print(
            "configuration: normalization, nested entities and invalid fields verified",
        )
        return 0
```


`config/cache.py` define `BootstrapCache`, una dataclass inmutable que hereda de `Cache`. Esta configuración selecciona el almacén predeterminado, el prefijo de las claves y los parámetros de los cinco backends incorporados. El manager lee la configuración al construirse y crea cada repositorio cuando se solicita por primera vez.
