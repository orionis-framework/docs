---
title: "Fachada e inyección de Storage"
description: "Utiliza Storage o IStorageManager desde controladores y servicios y conoce todos los métodos del manager."
editUrl: true
lastUpdated: false
---

La fachada y la inyección acceden al mismo servicio registrado por la aplicación. Importa la fachada con `from orionis.support.facades import Storage`. Para inyección, anota la dependencia con `IStorageManager`, exportado por `orionis.storage.contracts`.

Comienza con el [contexto de la aplicación existente](/es/storage#storage-demo). Las siguientes opciones son alternativas: la fachada es acceso estático al servicio; la inyección recibe ese mismo contrato. El servicio no expone `put`, `close`, `update` ni un método para volver a cargar configuración; sus cuatro operaciones públicas son `disk`, `default`, `extend` y `uploaded`.

## Uso de la fachada

```python
from orionis.http import JSONResponse
from orionis.support.facades import Storage


class SaveReportController:
    """Save a report through the resolved Storage facade."""

    async def __call__(self) -> JSONResponse:
        """Store a synthetic file and return its logical location.

        Returns
        -------
        JSONResponse
            Result of the documented storage operation.
        """
        await Storage.pin()
        disk = Storage.disk("local")
        file = await disk.put("reports/42.txt", "Report ready")
        return JSONResponse({"disk": disk.name(), "path": file.path()})
```

El manager selecciona discos; las operaciones de archivos pertenecen al disco y sus referencias. Usa `await Storage.disk().put(...)`, no `Storage.put(...)`. `disk()` y `default()` son síncronos después de que el provider nativo haya iniciado y fijado la fachada. Importar el módulo por sí solo no inicia el contenedor; utiliza los ejemplos dentro del flujo de la aplicación.

Si utilizas un arranque personalizado y el provider diferido todavía no se ha resuelto, obtén primero `storage = await Storage.resolve()` y continúa con `storage.disk(...)`. Esta llamada asíncrona resuelve el servicio y completa su provider; evita tratar el dispatcher inicial de la fachada como si ya fuera un disco. La inyección de `IStorageManager` también realiza esa resolución. El arranque por sí solo no garantiza resolver un provider diferido: fija la fachada antes de sus selectores síncronos, como hacen los ejemplos.

## Inyección en el constructor

Utiliza el constructor cuando varias acciones necesitan almacenamiento. Guarda este ejemplo en `app/http/controllers/report_controller.py`:

```python
from orionis.http import JSONResponse
from orionis.storage.contracts import IStorageManager


class ReportController:
    """Store and retrieve a report through injected storage."""

    def __init__(self, storage: IStorageManager) -> None:
        """Retain the storage manager supplied by the container.

        Parameters
        ----------
        storage : IStorageManager
            Manager resolved by the application container.

        Returns
        -------
        None
            Result of the documented storage operation.
        """
        self.storage = storage

    async def store(self, report_id: int) -> JSONResponse:
        """Store the synthetic report under the supplied identifier.

        Parameters
        ----------
        report_id : int
            Report identifier supplied by the route or caller.

        Returns
        -------
        JSONResponse
            Result of the documented storage operation.
        """
        file = await self.storage.disk("local").put(
            f"reports/{report_id}.txt", "Report ready",
        )
        return JSONResponse({"path": file.path()})

    async def show(self, report_id: int) -> JSONResponse:
        """Read the existing report and return its decoded content.

        Parameters
        ----------
        report_id : int
            Report identifier supplied by the route or caller.

        Returns
        -------
        JSONResponse
            Result of the documented storage operation.
        """
        file = self.storage.disk("local").file(f"reports/{report_id}.txt")
        return JSONResponse({"content": (await file.read()).decode("utf-8")})
```

Registra ambas acciones en el archivo de rutas API configurado:

```python
from app.http.controllers.report_controller import ReportController
from orionis.support.facades import Route

Route.post("/reports/{report_id:int}", [ReportController, "store"])
Route.get("/reports/{report_id:int}", [ReportController, "show"])
```

El contenedor construye el controlador, resuelve `IStorageManager` y aporta el parámetro de ruta a la acción. Un `POST /reports/42` seguido de `GET /reports/42` comprueba escritura y lectura. Los errores, como un archivo ausente, se propagan al flujo HTTP si no los manejas.

## Inyección en un método

Si solo una acción necesita Storage, recíbelo en esa acción:

```python
from orionis.http import JSONResponse
from orionis.storage.contracts import IStorageManager


class StoreExportController:
    """Store a synthetic export through method injection."""

    async def __call__(self, storage: IStorageManager) -> JSONResponse:
        """Store a synthetic file and return its logical location.

        Parameters
        ----------
        storage : IStorageManager
            Manager resolved by the application container.

        Returns
        -------
        JSONResponse
            Result of the documented storage operation.
        """
        file = await storage.disk("local").put("exports/latest.txt", "Export")
        return JSONResponse({"path": file.path()})
```

Registra la clase como un controlador invokable según la guía de [controladores](/es/http/controllers). `storage` es una dependencia del servidor, no un campo que envía el cliente. Una llamada Python directa a `controller.__call__()` no activa inyección: el contenedor debe invocarlo o debes aportar el argumento.

## Servicios y otros componentes

El mismo contrato sirve en los constructores de servicios que el contenedor construya. Puedes consumirlos desde HTTP, comandos o componentes MCP:

```python
from orionis.storage.contracts import IStorageManager


class ReportArchive:
    """Keep report persistence behind an injected application service."""

    def __init__(self, storage: IStorageManager) -> None:
        """Retain the storage manager supplied by the container.

        Parameters
        ----------
        storage : IStorageManager
            Manager resolved by the application container.

        Returns
        -------
        None
            Result of the documented storage operation.
        """
        self.storage = storage

    async def save(self, report_id: int, contents: bytes) -> str:
        """Store supplied bytes and return the logical file path.

        Parameters
        ----------
        report_id : int
            Report identifier supplied by the route or caller.
        contents : bytes
            Bytes supplied by the application.

        Returns
        -------
        str
            Result of the documented storage operation.
        """
        file = await self.storage.disk("local").put(
            f"archive/{report_id}.bin", contents,
        )
        return file.path()
```

Recibe `ReportArchive` en el componente consumidor. Para resolver explícitamente desde un provider que dispone de `self.app`, usa `storage = await self.app.make(IStorageManager)`. Los hooks `register()` y `boot()` se llaman sin parámetros adicionales: no utilizan la inyección de una acción HTTP. Consulta [providers y fachadas](/es/application/container/providers).

## API completa del manager

<a id="manager-construction"></a>

### Construcción y registro

`StorageManager(app: IApplication) -> None` lee `app.basePath` y `app.config("filesystems")`. Convierte un diccionario a `Filesystems` y conserva entidades ya construidas. No abre todos los discos ni contacta a proveedores durante esa lectura.

El `StorageProvider` nativo registra `IStorageManager → StorageManager` como singleton y fija la fachada durante su `boot()` asíncrono. No necesitas registrar ese provider ni crear managers por petición. El singleton y su caché pertenecen a la instancia de aplicación.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.storage.contracts import IStorageManager


async def storage_settings(app: IApplication):
    manager = await app.make(IStorageManager)
    return app.config("filesystems.default"), manager.default().name()
```

En una prueba con una aplicación nueva, ejecuta el proveedor antes de resolver el servicio. Omite este paso en el arranque normal.

```python
from orionis.storage.provider import StorageProvider


async def install_for_test(app):
    provider = StorageProvider(app)
    provider.register()
    await provider.boot()
    return provider.provides()
```

<a id="manager-disk"></a>

### disk(name: str | None = None) → IDisk

Resuelve y conserva un disco por nombre. `None` y la cadena vacía seleccionan el predeterminado (`name or self._default`). La primera resolución construye el driver; las siguientes devuelven el mismo `IDisk`. La inicialización cloud es lazy: construir el disco no verifica todavía conectividad o credenciales.

```python
from orionis.support.facades import Storage


class SaveOnSelectedDisk:
    """Save bytes on an explicitly selected configured disk."""

    async def save(self, contents: bytes) -> str:
        """Store supplied bytes and return the logical file path.

        Parameters
        ----------
        contents : bytes
            Bytes supplied by the application.

        Returns
        -------
        str
            Result of the documented storage operation.
        """
        await Storage.pin()
        disk = Storage.disk("local")
        assert disk is Storage.disk("local")
        return (await disk.put("documents/latest.bin", contents)).path()
```

Un nombre no configurado produce `DiskNotFoundException`; un driver sin implementación, `DriverNotSupportedException`. También pueden existir errores al validar la configuración antes de resolver discos. Los nombres de disco y driver no son intercambiables: `Storage.disk("memory")` no funciona sin un disco con ese nombre. La configuración nativa expone los cinco slots de [filesystems](/es/storage/configuration).

<a id="manager-default"></a>

### default() → IDisk

Equivale a `disk()`. Utiliza `Filesystems.default`, que el bootstrap obtiene de `FILESYSTEM_DISK` con fallback `local`. No cambia el disco predeterminado.

```python
from orionis.support.facades import Storage


class SaveOnDefaultDisk:
    """Save text on the configured default disk."""

    async def save(self) -> str:
        """Store supplied bytes and return the logical file path.

        Returns
        -------
        str
            Result of the documented storage operation.
        """
        await Storage.pin()
        file = await Storage.default().put("notes/latest.txt", "Saved")
        return file.path()
```

<a id="manager-extend"></a>

### extend(driver: str, factory: Callable[[object], IStorageDriver]) → None

Registra una factoría **síncrona** que recibe la entidad de configuración del disco y devuelve un `IStorageDriver`. Tiene prioridad sobre un driver nativo del mismo nombre. No agrega por sí misma discos a la configuración.

```python
from orionis.storage import MemoryStorageDriver
from orionis.storage.contracts import IStorageManager


def build_memory_driver(_config: object) -> MemoryStorageDriver:
    """Build a memory driver only when a disk selects the extension.

    Parameters
    ----------
    _config : object
        Disk configuration accepted by the factory; memory needs no options.

    Returns
    -------
    MemoryStorageDriver
        Independent backend for the selected disk.
    """
    return MemoryStorageDriver()


class MemoryDriverRegistration:
    """Register a distinct driver name during application initialization."""

    def configure(self, storage: IStorageManager) -> None:
        """Register the extension without replacing built-in drivers.

        Parameters
        ----------
        storage : IStorageManager
            Manager supplied by the existing application container.

        Returns
        -------
        None
            Make the factory available to deliberately configured disks.
        """
        storage.extend("docs_memory", build_memory_driver)
```

El ejemplo registra un nombre de driver distinto. Elige uno que no esté en uso en la aplicación. Solo lo selecciona un disco configurado deliberadamente con `driver="docs_memory"`; las opciones actuales siguen seleccionando las implementaciones de `local` y `public`. Regístralo una vez durante la inicialización si necesitas esa extensión. Una llamada directa a `configure()` recibe explícitamente el manager existente.

`extend()` vacía **toda** la caché de discos. Las referencias existentes conservan su driver anterior; no se migran datos ni se cierran recursos antiguos. Registra extensiones antes de que otros componentes conserven discos. La guía de [drivers personalizados](/es/storage/disks-and-drivers#custom-drivers) muestra su uso en un provider.

<a id="manager-uploaded"></a>

### uploaded(source: IHttpUploadedFile) → IUploadedFile

Adapta un archivo multipart HTTP para guardarlo en los discos de este manager. Conserva su origen; construir el adaptador no lee, guarda ni valida contenido.

```python
from orionis.http.payload.uploaded_file import UploadedFile
from orionis.storage.contracts import IStorageManager


class UploadArchive:
    """Adapt an already validated HTTP upload for storage."""

    def __init__(self, storage: IStorageManager) -> None:
        """Retain the storage manager supplied by the container.

        Parameters
        ----------
        storage : IStorageManager
            Manager resolved by the application container.

        Returns
        -------
        None
            Result of the documented storage operation.
        """
        self.storage = storage

    async def save(self, source: UploadedFile) -> str:
        """Store supplied bytes and return the logical file path.

        Parameters
        ----------
        source : UploadedFile
            HTTP upload validated by the caller.

        Returns
        -------
        str
            Result of the documented storage operation.
        """
        file = await self.storage.uploaded(source).store("incoming", disk="local")
        return file.path()
```

El resultado usa el contrato de uploads de **Storage**, distinto del payload HTTP original. Consulta [uploads](/es/storage/streaming-and-uploads) para `store`, `storeAs`, `copy`, `move`, metadatos y cierre.

El manager no tiene cierre global: cierra los streams abiertos con `async with`/`aclosing` según su contrato. `extend()` tampoco cierra SDKs, migra datos ni cambia referencias retenidas. Reiniciar la aplicación reconstruye el servicio con configuración nueva; modificar `.env` no reconfigura un singleton ya construido.

## Comprobación opcional: inspeccionar la resolución del manager

Guarda este módulo completo como `app/console/commands/storage_manager_command.py` y ejecuta `uv run orionis storage:manager-demo`. Comprueba el servicio nativo y usa un manager aislado con el mismo objeto de aplicación para demostrar overrides solo en memoria; no modifica los drivers del singleton de la aplicación:

```python
# ruff: noqa: S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Check facade resolution and manager cache behavior without cloud access."""

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.storage import MemoryStorageDriver, StorageManager
from orionis.storage.contracts import IStorageDriver, IStorageManager
from orionis.support.facades import Storage


def build_memory_driver(config: object) -> IStorageDriver:
    """Create an independent driver while preserving an optional URL base.

    Parameters
    ----------
    config : object
        Existing disk entity supplied synchronously by the manager.

    Returns
    -------
    IStorageDriver
        Empty memory driver owned by the newly resolved disk.
    """
    return MemoryStorageDriver(base_url=getattr(config, "url", None))


class StorageManagerCommand(BaseCommand):
    """Verify native injection and cache invalidation in an owned manager."""

    signature: str = "storage:manager-demo"
    description: str = "Check storage manager lifecycle and extension factories."
    timestamps: bool = False

    async def handle(self, app: IApplication, storage: IStorageManager) -> int:
        """Compare the application singleton with an isolated extension registry.

        Parameters
        ----------
        app : IApplication
            Booted application supplying the validated filesystem configuration.
        storage : IStorageManager
            Native singleton injected without replacing its configured drivers.

        Returns
        -------
        int
            Zero after checking facade identity and disk cache behavior.
        """
        await Storage.pin()
        assert Storage.disk("local") is storage.disk("local")
        assert await Storage.resolve() is storage
        isolated = StorageManager(app)
        isolated.extend("local", build_memory_driver)
        first = isolated.disk("local")
        assert first is isolated.disk("local")
        await first.put("check.txt", "old driver")
        isolated.extend("local", build_memory_driver)
        second = isolated.disk("local")
        assert second is not first
        assert not await second.file("check.txt").exists()
        assert await first.file("check.txt").read() == b"old driver"
        self.writeLine("facade_and_injection=True")
        self.writeLine("cached=True; invalidated=True; retained_reference=True")
        self.writeLine("application_drivers_unchanged=True")
        return 0
```

La salida termina en `application_drivers_unchanged=True`; todas las comprobaciones deben pasar. Construir un manager propio aquí es una demostración de extensiones, no el patrón recomendado por petición. Los ejemplos HTTP siguientes son módulos alternativos para ejecutar mediante las rutas indicadas, no instrucciones adicionales para el comando.

<a id="facade"></a>
