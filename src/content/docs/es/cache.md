---
title: "Caché"
description: "Configurar caché con Orionis, reutilizar valores, invalidar claves y comprender expiración, concurrencia y bloqueos con ejemplos completos."
editUrl: true
lastUpdated: false
---

La caché guarda resultados que puedes reconstruir: consultas frecuentes, resúmenes o cálculos costosos. En un **hit** reutilizas un resultado existente; en un **miss** debes obtenerlo de su fuente. Decide cuánto tiempo puede quedar desactualizado y cuándo invalidarlo. La base de datos conserva la información permanente; la caché no la sustituye.

El ejemplo principal cachea una respuesta con el almacén que tu aplicación ya selecciona. Ese backend conserva sus requisitos habituales de infraestructura. Los ejercicios opcionales de Memory y File temporal funcionan sin servidores externos de caché ni tablas SQL.

## Conceptos antes de empezar

| Concepto | Significado |
| --- | --- |
| Store / almacén | Backend seleccionado: `memory`, `file`, `redis`, `memcached` o `database`. |
| Repository | API asíncrona que aplica un prefijo y delega al backend. |
| Clave | Identificador del resultado, por ejemplo `catalog:summary:v1`. |
| Prefijo | Namespace añadido a la clave; no es una barrera de permisos ni limita `clear()`. |
| TTL | Tiempo de vida de la entrada, en segundos; `None` solicita ausencia de expiración. |
| Resolver | Callable sin argumentos que obtiene el resultado en un miss. |
| Bloqueo / lease | Coordinación con alcance y caducidad dependientes del backend. No es una transacción de negocio. |

<a id="cache-demo"></a>

<a id="preparar-una-aplicación-reproducible"></a>

## Usar la aplicación existente

Usa el componente dentro de tu aplicación Orionis existente y conserva su entorno, versión de dependencias, claves y servicios registrados. El controlador siguiente consume directamente el manager de la aplicación; integra su acción en una ruta o servicio actual cuando ya sea responsable de esa operación.

Añade los registros HTTP al archivo de rutas que ya carga el bootstrap y conserva sus middlewares y demás rutas. Los ejemplos CLI y módulos `TestCase` posteriores son comprobaciones opcionales; incorpóralos a las rutas de comandos/pruebas del proyecto solo si vas a utilizarlos. El servidor y los dispatchers existentes gestionan el arranque y el cierre.

Conserva `CACHE_STORE`, su prefijo y las rutas actuales. El controlador llama a `cache.store()` para respetar esa selección; elige otro almacén ya configurado de forma explícita solo cuando la operación lo necesite. Un prefijo separa claves, pero no limita `clear()`. Los ejercicios nativos opcionales indican cuándo seleccionan `memory` o `file`.


Si un archivo, una clase, una firma de comando o una ruta del ejemplo ya existe en tu aplicación, conserva su implementación y elige otro nombre para el ejercicio; actualiza sus imports y registros de forma consistente. Los generadores no requieren sobrescribir archivos actuales. Para las vistas, añade archivos nuevos bajo la ruta configurada y conserva cualquier plantilla existente.

<a id="primera-operación-desde-un-controlador"></a>

## Cachear una respuesta de la aplicación

Crea `app/http/controllers/cache_demo_controller.py`:

```python title="app/http/controllers/cache_demo_controller.py"
"""Read and invalidate a synthetic summary through an injected cache manager."""

from uuid import uuid4

from orionis.cache.contracts import ICacheManager
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class CacheDemoController(BaseController):
    """Expose cache hits and invalidation for one known demonstration key."""

    def __init__(self, cache: ICacheManager) -> None:
        """Retain the cache manager supplied by the application container.

        Parameters
        ----------
        cache : ICacheManager
            Singleton selecting the configured default repository.

        Returns
        -------
        None
            Store the dependency for both actions.
        """
        self._cache = cache.store()

    async def show(self) -> JSONResponse:
        """Reuse the summary or generate it on a cache miss.

        Returns
        -------
        JSONResponse
            Product count and a marker generated only when rebuilding the value.
        """
        async def load_summary() -> dict[str, int | str]:
            """Create a new marker for the synthetic source result.

            Returns
            -------
            dict of str to int or str
                Fixed count and a distinct generation identifier.
            """
            return {"products": 42, "generation": uuid4().hex}

        value = await self._cache.rememberOnce(
            "docs:intro:http:v1", 30, load_summary,
        )
        return JSONResponse(value)

    async def invalidate(self) -> JSONResponse:
        """Delete only the synthetic summary's key.

        Returns
        -------
        JSONResponse
            Whether an entry was removed by the selected backend.
        """
        removed = await self._cache.delete("docs:intro:http:v1")
        return JSONResponse({"deleted": removed})
```


Conserva `api="routes/api.py"` en `bootstrap/app.py`. Añade estas importaciones y rutas a `routes/api.py`, manteniendo las existentes:

```python
"""Register the synthetic summary and its targeted invalidation action."""

from app.http.controllers.cache_demo_controller import CacheDemoController
from orionis.support.facades import Route


Route.get("/api/demo/cache/summary", [CacheDemoController, "show"])
Route.delete("/api/demo/cache/summary", [CacheDemoController, "invalidate"])
```


El prefijo `/api` está declarado explícitamente; la categoría del archivo de rutas no lo añade. El contenedor inyecta `ICacheManager` y resuelve su provider diferido. No necesitas construir un gestor en cada petición.

Si deseas comprobar la acción por HTTP, usa el servidor y el origen que ya atienden esta aplicación. La URL local siguiente es ilustrativa: adapta su origen y los requisitos actuales de autenticación/middleware.

Desde otra terminal ejecuta:

```shell
curl http://127.0.0.1:8000/api/demo/cache/summary
curl http://127.0.0.1:8000/api/demo/cache/summary
curl -X DELETE http://127.0.0.1:8000/api/demo/cache/summary
curl http://127.0.0.1:8000/api/demo/cache/summary
```

Cada GET devuelve estado 200 y un objeto con `products: 42` y `generation`, una cadena de 32 caracteres hexadecimales. Si ambas lecturas llegan a la misma entrada del backend antes de sus 30 segundos de vida, sin invalidación ni expulsión, reutilizan su generación. Memory pertenece a cada worker: peticiones atendidas por distintos workers pueden observar generaciones diferentes. DELETE devuelve `{"deleted":true}` si se eliminó una entrada; el siguiente GET genera otro identificador. Una entrada caducada puede producir `false` si ya no existe o `true` si el backend todavía conserva sus datos y los elimina. Ese booleano no demuestra que el TTL siguiera vigente.

El marcador cambia solo dentro del resolver; permite observar la reconstrucción sin inventar una consulta SQL. Este endpoint usa una clave sintética conocida, no claves arbitrarias de clientes. Para información protegida, realiza la [autorización](/es/authentication/authorization) antes de devolver un hit y no mezcles datos de distintos usuarios en una clave común. Después de confirmar una escritura en la fuente, invalida sus resultados o acepta la desactualización permitida por el TTL.

## Expiración, errores y concurrencia

TTL de valores, espera de adquisición y duración de un lease son tiempos diferentes. Utiliza TTL positivos para datos que deben caducar; los valores especiales o fraccionarios tienen diferencias documentadas por [backend](/es/cache/stores-and-drivers). `rememberForever()` solicita TTL `None`, pero no convierte la caché en almacenamiento permanente: borrados, evicción o reinicios pueden perderla.

`remember()` puede ejecutar varios resolvers ante misses simultáneos. `rememberOnce()` coordina un ámbito local y admite un lease opcional según el backend. Su `wait_timeout` no es un límite total del resolver ni de toda la E/S. Diseña los efectos del resolver para poder repetirse: un lease puede vencer mientras su propietario sigue trabajando. Un resolver síncrono corre en el loop que llama; para trabajo bloqueante utiliza un resolver asíncrono que lo delegue a un worker.

No existe un fallback uniforme de errores. El almacén File de valores puede tratar ciertas lecturas ilegibles o malformadas como un miss y observar esos fallos mediante el sistema de excepciones. Los errores de adquisición, escritura, serialización o del resolver y los de otros backends pueden propagarse; define la política de fallo de tu aplicación. Esto no implica que FileBasedCache trate un artefacto JSON truncado como un miss. `pull()` tampoco es un consumo atómico: lee y borra en operaciones separadas. La guía de [valores](/es/cache/caching-values) y la de [bloqueos](/es/cache/locks) ejecutan casos de cancelación, timeouts y concurrencia con garantías concretas.

Los almacenes de valores usan JSON de msgspec. Favorece datos simples: una tupla puede volver como lista y otros tipos pueden cambiar o no ser serializables. El serializer enriquecido de artefactos es otra API y otro formato.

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

```python
from orionis.support.facades import Cache


async def report_summary():
    cache = await Cache.resolve()
    async with cache.lock("report:42", timeout=5):
        name = await cache.remember("report:42:name", 60, lambda: "Invoices")
        unit = await cache.rememberForever("report:unit", lambda: "USD")
        return name, unit, await cache.pull("report:42:notice")
```

## Cómo se organiza el servicio

```mermaid
flowchart TD
  accTitle: Acceder a la caché de Orionis
  Config["config/cache.py"] --> Manager["CacheManager singleton"]
  Access["Fachada Cache o inyección de ICacheManager"] --> Manager
  Manager --> Repo["CacheRepository: aplica el prefijo"]
  Repo --> Backend["Backend seleccionado"]
  Repo --> Locks["CacheLock: coordinación según el backend"]
  Backend --> Values["Lecturas y escrituras asíncronas"]
```


El gestor conserva un repositorio por almacén seleccionado. La fachada y `ICacheManager` acceden al mismo servicio; `store()` y `lock()` construyen/seleccionan objetos de forma síncrona, sin adquirir el bloqueo al construirlo. Para esos selectores utiliza una fachada inicializada, `manager = await Cache.resolve()` o inyección. La adquisición del bloqueo ocurre al entrar en `async with`.

Los archivos de valores File se pueden compartir entre procesos que acceden a su directorio, pero `repository.lock()` en File coordina un event loop, directorio resuelto y clave. Los bloqueos de sistema usados internamente para operaciones de archivos son otra capa. Redis, Memcached y Database tienen estrategias y leases distintos; no intercambies sus garantías.

`FileBasedCache` es una API síncrona independiente para **un diccionario derivado de fuentes**, con invalidación por metadatos de archivos. No es el almacén File de valores y no usa su TTL ni prefijo. Su serialización enriquecida debe trabajar con artefactos locales confiables; no sirve para deserializar payloads recibidos de clientes.

<a id="primer-ejercicio-sin-arrancar-la-aplicación"></a>

<a id="usar-el-almacén-de-memoria-de-la-aplicación"></a>

## Comprobación opcional: Usar el almacén de memoria de la aplicación

Desde la raíz de tu aplicación existente, añade este módulo completo como `app/console/commands/cache_memory_demo_command.py` (o al directorio equivalente que ya descubre tu bootstrap). Ejecútalo con `uv run orionis cache:memory-demo`. El comando recibe sus servicios del contenedor activo; no inicia ni cierra otra aplicación. Las claves del almacén de la aplicación usan UUID y se eliminan individualmente; las comprobaciones de bajo nivel que llaman a `clear()` poseen backends y archivos separados.

```python
# ruff: noqa: S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

import asyncio
from uuid import uuid4

from orionis.cache.contracts import ICacheManager
from orionis.console.base import BaseCommand


class CacheMemoryDemoCommand(BaseCommand):
    """Coalesce requests through the application memory store."""

    signature: str = "cache:memory-demo"
    description: str = "Coalesce requests through the application memory store."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:
        """Coalesce requests through the application memory store.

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
        namespace = f"docs-memory:{uuid4().hex}"
        summary_key, null_key, missing_key = (
            f"{namespace}:{name}" for name in ("summary", "null", "missing")
        )
        calls = 0

        async def load_summary() -> dict[str, int]:
            """Produce the synthetic count once for overlapping consumers.

            Returns
            -------
            dict[str, int]
                Fixed summary used by this command.
            """
            nonlocal calls
            calls += 1
            await asyncio.sleep(0.01)
            return {"products": 42}

        try:
            results = await asyncio.gather(
                *(
                    repository.rememberOnce(summary_key, 30, load_summary)
                    for _ in range(5)
                ),
            )
            assert results == [{"products": 42}] * 5
            assert calls == 1
            await repository.set(null_key, None, ttl=30)
            assert await repository.get(null_key) is None
            assert await repository.get(missing_key) is None
            self.writeLine(f"clients={len(results)}; resolver_calls={calls}")
            self.writeLine(f"cached_null_present={await repository.has(null_key)}")
            self.writeLine(f"missing_present={await repository.has(missing_key)}")
        finally:
            for key in (summary_key, null_key, missing_key):
                await repository.delete(key)
        return 0
```

Ejecuta `uv run orionis cache:memory-demo`. Debe terminar con código cero y mostrar las comprobaciones descritas en el código. El comando utiliza el arranque existente. Los directorios temporales contienen exclusivamente recursos de las comprobaciones de bajo nivel, y salen del contexto después de completar las operaciones esperadas; no contienen otro proyecto Orionis. Los cinco consumidores comparten el repositorio de memoria de la aplicación, clave y event loop. `rememberOnce()` agrupa esos misses; no establece una única ejecución entre procesos. No se cierra ni se limpia globalmente el backend compartido. `get()` devuelve `None` tanto para un miss como para un nulo almacenado; `has()` distingue la presencia en ese instante, con las carreras propias de dos operaciones.

<a id="usar-caché-desde-un-comando"></a>

## Comprobación opcional: Usar caché desde un comando

Crea `app/console/commands/cache_demo_command.py`:

```python
"""Resolve a synthetic result through the application's configured File store."""

from uuid import uuid4

from orionis.console.base import BaseCommand
from orionis.cache.contracts import ICacheManager


class CacheDemoCommand(BaseCommand):
    """Demonstrate cache-aside while owning one disposable key."""

    signature: str = "cache:demo"
    description: str = "Generate and reuse a synthetic cached summary."
    timestamps: bool = False

    async def handle(self, cache: ICacheManager) -> int:
        """Reuse the configured File repository before removing the owned key.

        Parameters
        ----------
        cache : ICacheManager
            Application cache manager selecting the configured File store.

        Returns
        -------
        int
            Zero after confirming the resolver ran only once.
        """
        repository = cache.store("file")
        key = f"docs:intro:cli:{uuid4().hex}"
        calls = 0

        async def load_summary() -> dict[str, int]:
            """Return the known synthetic product count.

            Returns
            -------
            dict of str to int
                Example data supplied instead of a database query.
            """
            nonlocal calls
            calls += 1
            return {"products": 42}

        try:
            await repository.delete(key)
            first = await repository.rememberOnce(key, 30, load_summary)
            second = await repository.rememberOnce(key, 30, load_summary)
            if first != {"products": 42} or second != first or calls != 1:
                raise RuntimeError("The cache demonstration did not match its contract.")
            self.writeLine(f"first={first}")
            self.writeLine(f"second={second}")
            self.writeLine(f"resolver_calls={calls}")
            return 0
        finally:
            await repository.delete(key)
```


```shell
uv run orionis cache:demo
uv run orionis cache:demo
```

Cada ejecución incluye:

```text
first={'products': 42}
second={'products': 42}
resolver_calls=1
```

El comando elimina únicamente su clave de demostración antes y después del recorrido. El resolver produce datos sintéticos, sin consultar una tabla. En una aplicación real, reemplázalo por la lectura asíncrona de tu fuente autorizada; incluye en la clave los argumentos, tenant, locale y versión que cambien el resultado.

El comando recibe `ICacheManager` del contenedor existente y selecciona `file` explícitamente. El provider nativo ya está registrado. Las operaciones asíncronas como `await Cache.get(...)` también pueden resolver el servicio diferido al esperarlas; importar `Cache` por sí solo no lo inicia. El CLI ya administra el event loop activo.

<a id="probar-sin-tocar-la-caché-de-la-aplicación"></a>

## Comprobación opcional: Probar sin tocar la caché de la aplicación

Crea `tests/cache/test_cache_intro.py`:

```python
# ruff: noqa: PT009
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Verify cache behavior with owned Memory and temporary File backends."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.cache import CacheRepository
from orionis.cache.stores.file import FileCacheBackend
from orionis.cache.stores.memory import build
from orionis.test import TestCase


class TestCacheIntro(TestCase):
    """Check cache contracts without clearing the application's stores."""

    async def testCachedNullAndMiss(self) -> None:
        """Distinguish stored null from missing data through entry existence.

        Returns
        -------
        None
            Assert the read values and their different existence results.
        """
        backend = build()
        cache = CacheRepository(backend)
        try:
            await cache.set("nullable", None, ttl=30)
            self.assertIsNone(await cache.get("nullable"))
            self.assertIsNone(await cache.get("missing"))
            self.assertTrue(await cache.has("nullable"))
            self.assertFalse(await cache.has("missing"))
        finally:
            await cache.clear()
            await backend.close()

    async def testJsonRoundTripAndExpiration(self) -> None:
        """Observe JSON conversion and a short-lived memory entry.

        Returns
        -------
        None
            Assert tuple conversion and absence after expiration.
        """
        backend = build()
        cache = CacheRepository(backend)
        try:
            await cache.set("pair", (1, 2), ttl=30)
            self.assertEqual(await cache.get("pair"), [1, 2])
            await cache.set("short", "value", ttl=0.05)
            await asyncio.sleep(0.1)
            self.assertFalse(await cache.has("short"))
        finally:
            await cache.clear()
            await backend.close()

    async def testPrefixDoesNotScopeClear(self) -> None:
        """Show backend-wide clearing only on a test-owned backend.

        Returns
        -------
        None
            Assert distinct prefixed values and removal across both prefixes.
        """
        backend = build()
        first = CacheRepository(backend, prefix="first")
        second = CacheRepository(backend, prefix="second")
        try:
            await first.set("key", "one", ttl=30)
            await second.set("key", "two", ttl=30)
            self.assertEqual(await first.get("key"), "one")
            self.assertEqual(await second.get("key"), "two")
            await first.clear()
            self.assertFalse(await second.has("key"))
        finally:
            await first.clear()
            await backend.close()

    async def testFileValuesAcrossBackendInstances(self) -> None:
        """Read one stored value through two independent File backend objects.

        Returns
        -------
        None
            Assert shared directory data without implying a distributed lock.
        """
        with TemporaryDirectory(prefix="orionis-cache-intro-") as directory:
            path = Path(directory)
            first = CacheRepository(FileCacheBackend(path), prefix="docs")
            second = CacheRepository(FileCacheBackend(path), prefix="docs")
            await first.set("summary", {"products": 42}, ttl=30)
            self.assertEqual(await second.get("summary"), {"products": 42})
            self.assertTrue(await first.delete("summary"))
            self.assertIsNone(await second.get("summary"))
```


```shell
uv run orionis tests --start-dir tests/cache --file-pattern test_cache_intro.py --no-panel
```

Los cuatro tests deben pasar. Usan `TestCase` nativo, backends de memoria propios y un directorio temporal independiente para File. No ejecutan `clear()` contra el almacén configurado de la aplicación ni contactan servicios externos. Si tienes un comando propio `tests`, usa `uv run orionis test` para el runner incorporado.

## Elegir el siguiente paso

- [Almacenes y dependencias](/es/cache/stores-and-drivers): alcance, requisitos y diferencias de los cinco backends.
- [Configuración](/es/cache/configuration): propiedades, variables de entorno, validación y defaults.
- [Guardar y reconstruir valores](/es/cache/caching-values): API completa, nulos, TTL, lotes y contadores.
- [Bloqueos y concurrencia](/es/cache/locks): contextos, espera, leases y fallos.
- [Artefactos derivados de fuentes](/es/cache/source-artifacts): fingerprints y serialización enriquecida.
- [Fachada e inyección](/es/cache/manager-and-injection): servicio, providers y resolución diferida.
- [Referencia técnica](/es/cache/api-reference): contratos, constructores, backends y excepciones.
