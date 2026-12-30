---
title: "Fachada e inyección de Cache"
description: "Utiliza Cache e ICacheManager en controladores y servicios y conoce toda la API del manager."
editUrl: true
lastUpdated: false
---

Desde la raíz de tu aplicación existente, consulta la [guía de contexto](/es/cache#cache-demo). Ejecuta los comandos siguientes desde su raíz. Los ejemplos no requieren Redis ni Memcached; la configuración de esos servicios se presenta aparte y requiere una instancia aprovisionada por ti.

<a id="facade"></a>

## Fachada y resolución diferida

Importa siempre `from orionis.support.facades import Cache`. Los métodos asíncronos pueden ser la primera operación: su `await` resuelve el servicio diferido.

```python
from orionis.http import JSONResponse
from orionis.support.facades import Cache

class CachedBannerController:
    """Define CachedBannerController for the cache integration example."""

    async def __call__(self) -> JSONResponse:
        """Generate the demonstrated cache response.

        Returns
        -------
        JSONResponse
            Response containing the cached home-banner message.

        """
        banner = await Cache.remember('home:banner:v1', 300, lambda: {'message': 'Welcome'})
        return JSONResponse(banner)
```

`store()` y `lock()` son factorías **síncronas** del servicio ya resuelto. Para disponer explícitamente del manager y encadenar métodos del repositorio desde la primera operación, resuélvelo antes:

```python
from orionis.http import JSONResponse
from orionis.support.facades import Cache

class StoreExampleController:
    """Define StoreExampleController for the cache integration example."""

    async def __call__(self) -> JSONResponse:
        """Generate the demonstrated cache response.

        Returns
        -------
        JSONResponse
            Response containing the readiness value read from memory.

        """
        cache = await Cache.resolve()
        repository = cache.store('memory')
        await repository.set('example:status', {'ready': True}, ttl=60)
        return JSONResponse(await repository.get('example:status'))
```

El provider nativo es diferido. Hasta resolverlo, una llamada síncrona a través de la fachada produce un dispatcher, no un repositorio con el que puedas encadenar `.get()`. Después de `await Cache.resolve()` puedes usar también `Cache.store(...)` o `Cache.lock(...)`. El dispatcher también soporta `async with Cache.lock(...)` con resolución diferida al entrar al contexto. No necesitas llamar a `resolve()` antes de cada operación ni registrar el provider manualmente.

<a id="injection"></a>

## Inyección por constructor

Utiliza `ICacheManager`, exportado por `orionis.cache.contracts`, cuando varias acciones del componente consuman caché. Guarda el ejemplo en `app/http/controllers/catalog_cache_controller.py`:

```python
from orionis.cache.contracts import ICacheManager
from orionis.http import JSONResponse

class CatalogCacheController:
    """Define CatalogCacheController for the cache integration example."""

    def __init__(self, cache: ICacheManager) -> None:
        """Retain the cache manager supplied by the container.

        Parameters
        ----------
        cache : ICacheManager
            Native cache manager supplied by the application container.

        Returns
        -------
        None
            Retain the injected manager for subsequent cache operations.

        """
        self.cache = cache

    async def show(self, product_id: int) -> JSONResponse:
        """Read the synthetic catalog item through its cache key.

        Parameters
        ----------
        product_id : int
            Catalog item identifier included in the cache key.

        Returns
        -------
        JSONResponse
            Response containing the synthetic catalog item for the requested ID.

        """
        key = f'catalog:product:{product_id}:v1'
        value = await self.cache.remember(key, 120, lambda: {'id': product_id, 'label': 'Example'})
        return JSONResponse(value)

    async def invalidate(self, product_id: int) -> JSONResponse:
        """Remove the synthetic catalog item's cache entry.

        Parameters
        ----------
        product_id : int
            Catalog item identifier included in the cache key.

        Returns
        -------
        JSONResponse
            Response indicating whether the catalog cache entry was removed.

        """
        deleted = await self.cache.delete(f'catalog:product:{product_id}:v1')
        return JSONResponse({'deleted': deleted})
```

Registra las acciones en tu archivo de rutas API:

```python
from app.http.controllers.catalog_cache_controller import CatalogCacheController
from orionis.support.facades import Route
Route.get('/catalog-cache/{product_id:int}', [CatalogCacheController, 'show'])
Route.delete('/catalog-cache/{product_id:int}', [CatalogCacheController, 'invalidate'])
```

El contenedor construye el controlador, resuelve el contrato y aporta `product_id` desde la ruta. El resolver del ejemplo devuelve datos de demostración; en una aplicación puede ser una función asíncrona que consulte tu servicio de catálogo. No recibe argumentos: captura los que necesites en su cierre.

## Inyección por método

Si solo una acción necesita caché, recíbela en el método:

```python
from orionis.cache.contracts import ICacheManager
from orionis.http import JSONResponse

class VisitCounterController:
    """Define VisitCounterController for the cache integration example."""

    async def __call__(self, cache: ICacheManager) -> JSONResponse:
        """Generate the demonstrated cache response.

        Parameters
        ----------
        cache : ICacheManager
            Native cache manager supplied by the application container.

        Returns
        -------
        JSONResponse
            Response containing this memory backend's updated visit count.

        """
        visits = await cache.store('memory').increment('demo:visits')
        return JSONResponse({'visits_in_this_store': visits})
```

Registra la clase como controlador invokable según la guía de [controladores](/es/http/controllers). El contador del ejemplo es local al backend en memoria de esta aplicación; otros procesos tienen el suyo. `cache` es una dependencia del servidor, no un parámetro del payload. La llamada Python directa a un método no activa inyección: debes proporcionar el argumento o dejar que lo invoque el contenedor.

## Servicios y providers

El contrato funciona también en constructores de servicios que construya el contenedor, consumidos por HTTP, comandos, jobs, MCP u otros componentes con inyección:

```python
from orionis.cache.contracts import ICacheManager

class CachedSettings:
    """Define CachedSettings for the cache integration example."""

    def __init__(self, cache: ICacheManager) -> None:
        """Retain the cache manager supplied by the container.

        Parameters
        ----------
        cache : ICacheManager
            Native cache manager supplied by the application container.

        Returns
        -------
        None
            Retain the injected manager for subsequent cache operations.

        """
        self.cache = cache

    async def read(self) -> dict[str, object]:
        """Retrieve the cached public settings.

        Returns
        -------
        dict[str, object]
            Cached public settings, rebuilt from the synthetic source on a miss.

        """
        return await self.cache.remember('settings:public:v1', 60, lambda: {'signup_enabled': True})
```

En un provider con acceso a `self.app`, resuelve explícitamente `cache = await self.app.make(ICacheManager)`. Los hooks `register()` y `boot()` no reciben automáticamente dependencias de método. Consulta [providers y fachadas](/es/application/container/providers). Usa `ICacheManager` como dependencia general: `ICacheRepository` y `IFileBasedCache` definen contratos, pero el provider nativo no registra instancias para ellos.

<a id="manager-construction"></a>

## Construcción y ciclo de vida

```text
CacheManager(app: IApplication) -> None
```

Lee `app.basePath` y `app.config("cache")`; convierte un diccionario a la entidad `Cache` y conserva una entidad ya construida. Retiene `default`, `prefix` y una caché de repositorios inicialmente vacía. La configuración se captura al crear el singleton: cambiar variables de entorno después no reconstruye sus repositorios.

El `CacheProvider` nativo registra `ICacheManager → CacheManager` como singleton y fija la fachada al ejecutarse su `boot()` asíncrono durante la resolución diferida. No crea todos los backends al iniciar. El manager no expone un método público para cerrar, purgar sus referencias o registrar drivers adicionales.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.cache.contracts import ICacheManager


async def inspect_cache(app: IApplication):
    manager = await app.make(ICacheManager)
    return app.config("cache.default"), manager.store()
```

En una prueba con una aplicación nueva, ejecuta el proveedor antes de resolver el servicio. Omite este paso en el arranque normal.

```python
from orionis.cache.provider import CacheProvider


async def install_for_test(app):
    provider = CacheProvider(app)
    provider.register()
    await provider.boot()
    return provider.provides()
```

Para una prueba de integración aislada, pasa la aplicación y los servicios de la prueba. En un controlador usa el servicio inyectado.

```python
from orionis.cache import CacheManager
from orionis.foundation.contracts.application import IApplication


def test_manager(app: IApplication):
    manager = CacheManager(app)
    return manager.store() is manager.store()
```

<a id="manager-store"></a>

## store(name: str | None = None) → CacheRepository

Devuelve el repositorio del nombre indicado; `None` y `""` eligen el predeterminado (`name or default`). Conserva una instancia por nombre: llamadas posteriores devuelven el mismo repositorio. Acepta `file`, `memory`, `redis`, `memcached` y `database`, en minúsculas y sin normalizar el argumento.

```python
from orionis.cache.contracts import ICacheManager

class CacheStores:
    """Define CacheStores for the cache integration example."""

    def __init__(self, cache: ICacheManager) -> None:
        """Retain the cache manager supplied by the container.

        Parameters
        ----------
        cache : ICacheManager
            Native cache manager supplied by the application container.

        Returns
        -------
        None
            Retain the injected manager for subsequent cache operations.

        """
        self.cache = cache

    async def example(self) -> bool:
        """Verify reuse of the named repository.

        Returns
        -------
        bool
            Whether storing the readiness value succeeded.

        """
        repository = self.cache.store('memory')
        assert repository is self.cache.store('memory')
        return await repository.set('demo:ready', True, ttl=30)
```

El driver se elige por ese nombre fijo; el campo `driver` de una entidad no crea un almacén con un nombre arbitrario. `file` resuelve las rutas relativas contra `app.basePath` y crea el directorio al construir el backend. `database` resuelve una conexión del ORM; sus tablas se preparan al operar. Redis y Memcached no verifican conectividad al seleccionar el repositorio.

Un nombre desconocido o la ausencia de configuración necesaria para Redis, Memcached o Database produce `CacheStoreException`. También se propagan errores de configuración, permisos, conexión o restricciones del motor. Consulta [drivers](/es/cache/stores-and-drivers) y [configuración](/es/cache/configuration).

<a id="manager-proxies"></a>

## Todas las operaciones delegadas

Estos métodos llaman al repositorio predeterminado. Sus parámetros, retornos y errores son los de la [API de valores](/es/cache/caching-values); el manager no agrega otra capa de almacenamiento. `Callable` representa un resolver sin argumentos, síncrono o asíncrono.

| Firma del manager | Propósito y resultado |
| --- | --- |
| `async get(key: str) -> Any` | [Leer](/es/cache/caching-values#repository-get); valor o `None`. |
| `async set(key: str, value: Any, ttl: float \| None = None) -> bool` | [Guardar](/es/cache/caching-values#repository-set) con TTL opcional. |
| `async has(key: str) -> bool` | [Comprobar existencia](/es/cache/caching-values#repository-has). |
| `async delete(key: str) -> bool` | [Eliminar una entrada](/es/cache/caching-values#repository-delete). |
| `async clear() -> bool` | [Vaciar el backend](/es/cache/caching-values#repository-clear), sin limitarse al prefijo. |
| `async getMany(keys: list[str]) -> dict[str, Any]` | [Leer un lote](/es/cache/caching-values#repository-getmany). |
| `async setMany(values: dict[str, Any], ttl: float \| None = None) -> bool` | [Guardar un lote](/es/cache/caching-values#repository-setmany). |
| `async remember(key: str, ttl: float \| None, resolver: Callable) -> Any` | [Calcular ante una ausencia](/es/cache/caching-values#repository-remember). |
| `async rememberOnce(key, ttl, resolver, *, wait_timeout=10, lease=None) -> Any` | [Compartir fallos simultáneos](/es/cache/caching-values#repository-rememberonce). |
| `async rememberForever(key: str, resolver: Callable) -> Any` | [Calcular sin TTL](/es/cache/caching-values#repository-rememberforever). |
| `async pull(key: str) -> Any` | [Leer y luego eliminar](/es/cache/caching-values#repository-pull); no es atómico. |
| `async add(key: str, value: Any, ttl: float \| None = None) -> bool` | [Agregar si falta](/es/cache/caching-values#repository-add). |
| `async increment(key: str, amount: int = 1) -> int` | [Incrementar](/es/cache/caching-values#repository-increment). |
| `async decrement(key: str, amount: int = 1) -> int` | [Decrementar](/es/cache/caching-values#repository-decrement). |
| `lock(key: str, timeout: float \| None = None) -> CacheLock` | Crea de forma síncrona un [contexto de bloqueo](/es/cache/locks) para el almacén predeterminado. |

Usa `await cache.store().replace(...)` para un reemplazo condicional. Para bloquear una clave en un almacén concreto, usa `async with cache.store(name).lock(key)`.

```python
from orionis.cache.contracts import ICacheManager


async def track_report(cache: ICacheManager):
    async with cache.lock("report:42", timeout=5):
        await cache.add("report:pending", 0, ttl=300)
        await cache.increment("report:pending")
        try:
            await cache.setMany({"report:42:rows": 8, "report:42:total": 80}, ttl=300)
            metrics = await cache.getMany(["report:42:rows", "report:42:total"])
            await cache.set("report:42:state", "ready", ttl=300)
            if await cache.has("report:42:state"):
                await cache.store().replace("report:42:state", "published", ttl=300)
            return metrics, await cache.get("report:42:state")
        finally:
            await cache.decrement("report:pending")
            await cache.delete("report:42:state")
```

```python
from orionis.cache.contracts import ICacheManager


async def report_labels(cache: ICacheManager):
    title = await cache.remember("report:42:title", 60, lambda: "Invoices")
    unit = await cache.rememberForever("report:unit", lambda: "USD")
    count = await cache.rememberOnce("report:42:count", 60, lambda: 8)
    notice = await cache.pull("report:42:notice")
    return title, count, unit, notice
```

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

## Mantener coherencia con los datos permanentes

Utiliza claves que incluyan el recurso, su identificador y, cuando sea necesario, la identidad o el ámbito autorizado. Después de confirmar una modificación permanente, elimina o reemplaza su entrada. El manager no escucha cambios del ORM ni invalida claves automáticamente; `remember()` tampoco coordina cálculos simultáneos. Define esa política en el servicio que conoce la operación y consulta las garantías de [locks](/es/cache/locks) antes de apoyarte en ellos.

El gestor no tiene `setDefault`, `extend`, `close` ni recarga de configuración públicos. Declara otro default antes del arranque; utiliza `CacheRepository(backend, prefix=...)` para integrar un backend propio o registra una implementación de `ICacheManager` mediante un provider. Un wrapper no crea un ámbito separado para `clear()`. Cierra los backends que construyas si su API lo permite; no cierres clientes de la aplicación por petición.

<a id="ejecutar-identidad-y-selección-de-almacenes"></a>

## Comprobación opcional: Ejecutar identidad y selección de almacenes

Guarda este módulo completo como `app/console/commands/cache_manager_demo_command.py` y ejecuta `uv run orionis cache:manager-demo`. Comprueba el singleton real, repositorios reutilizados, nombres canónicos y acceso por fachada. Elimina únicamente su entrada con UUID, nunca llama a `clear()` sobre almacenes de la aplicación e imprime dos líneas de éxito.

```python
# ruff: noqa: S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Verify the application cache service without clearing shared stores."""

from uuid import uuid4

from orionis.cache.contracts import ICacheManager
from orionis.cache.exceptions import CacheStoreException
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.support.facades import Cache


class CacheManagerDemoCommand(BaseCommand):
    """Compare native injection, facade identity and cached repositories."""

    signature: str = "cache:manager-demo"
    description: str = "Check cache manager identity and named stores."
    timestamps: bool = False

    async def handle(self, app: IApplication, cache: ICacheManager) -> int:
        """Check repository reuse and clean up only this command's entry.

        Parameters
        ----------
        app : IApplication
            Booted application containing the effective cache configuration.
        cache : ICacheManager
            Native singleton supplied by the container.

        Returns
        -------
        int
            Zero after identity, selection and payload checks pass.

        """
        assert await Cache.resolve() is cache
        await Cache.pin()
        repository = cache.store("memory")
        assert repository is cache.store("memory")
        assert Cache.store("memory") is repository
        assert cache.store() is cache.store(app.config("cache.default"))
        key = f"docs-manager:{uuid4().hex}"
        try:
            await repository.set(key, {"ready": True}, ttl=30)
            assert await repository.get(key) == {"ready": True}
            try:
                cache.store("secondary")
            except CacheStoreException:
                pass
            else:
                message = "An unknown store must not silently fall back"
                raise AssertionError(message)
        finally:
            await repository.delete(key)
        self.writeLine("facade_and_injection=True; repository_reused=True")
        self.writeLine("unknown_store_rejected=True; owned_entry_removed=True")
        return 0
```


La fachada `Cache` y el contrato `ICacheManager` acceden al mismo singleton de la aplicación. El manager selecciona repositorios; cada repositorio aplica el prefijo y ejecuta las operaciones en su backend.
