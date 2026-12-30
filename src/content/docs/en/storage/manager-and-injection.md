---
title: "Storage facade and injection"
description: "Use Storage or IStorageManager from controllers and services and understand every manager method."
editUrl: true
lastUpdated: false
---

The facade and injection access the same service registered by the application. Import the facade with `from orionis.support.facades import Storage`. For injection, annotate the dependency with `IStorageManager`, exported by `orionis.storage.contracts`.

Start with the [existing application context](/en/storage#storage-demo). The following approaches are alternatives: the facade provides static access to the service, while injection receives the same contract. The service exposes no `put`, `close`, `update` or configuration-reload method; its four public operations are `disk`, `default`, `extend` and `uploaded`.

## Using the facade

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

The manager selects disks; file operations belong to a disk and its references. Use `await Storage.disk().put(...)`, not `Storage.put(...)`. `disk()` and `default()` are synchronous after the native provider has booted and pinned the facade. Importing the module alone does not start the container; run these examples within the application flow.

With a custom bootstrap where the deferred provider has not resolved yet, first obtain `storage = await Storage.resolve()` and continue with `storage.disk(...)`. This asynchronous call resolves the service and completes its provider; it avoids treating the facade's initial dispatcher as an already-resolved disk. Injecting `IStorageManager` also performs that resolution. Application startup alone need not resolve a deferred provider: explicitly pin before synchronous facade selectors, as the examples do.

## Constructor injection

Use the constructor when several actions need storage. Save this example as `app/http/controllers/report_controller.py`:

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

Register both actions in your configured API routing file:

```python
from app.http.controllers.report_controller import ReportController
from orionis.support.facades import Route

Route.post("/reports/{report_id:int}", [ReportController, "store"])
Route.get("/reports/{report_id:int}", [ReportController, "show"])
```

The container builds the controller, resolves `IStorageManager`, and supplies the route parameter to its action. A `POST /reports/42` followed by `GET /reports/42` exercises writing and reading. Errors such as a missing file propagate to the HTTP flow unless you handle them.

## Method injection

When only one action needs Storage, receive it in that action:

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

Register the class as an invokable controller following the [controller guide](/en/http/controllers). `storage` is a server dependency, not a field the client sends. Calling `controller.__call__()` directly in Python does not activate injection: the container must invoke it or you must supply its argument.

## Services and other components

The same contract works in constructors of services built by the container. Consume them from HTTP, commands, or MCP components:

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

Receive `ReportArchive` in the consuming component. To resolve explicitly from a provider with `self.app`, use `storage = await self.app.make(IStorageManager)`. Provider `register()` and `boot()` hooks are called without extra arguments: they do not use HTTP action injection. See [providers and facades](/en/application/container/providers).

## Complete manager API

<a id="manager-construction"></a>

### Construction and registration

`StorageManager(app: IApplication) -> None` reads `app.basePath` and `app.config("filesystems")`. It converts a dictionary to `Filesystems` and retains existing entities. Reading configuration does not open every disk or contact providers.

The native `StorageProvider` registers `IStorageManager → StorageManager` as a singleton and pins the facade during its asynchronous `boot()`. You do not need to register this provider or construct managers per request. The singleton and cache belong to the application instance.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.storage.contracts import IStorageManager


async def storage_settings(app: IApplication):
    manager = await app.make(IStorageManager)
    return app.config("filesystems.default"), manager.default().name()
```

In a test that owns a fresh application, run the provider before any consumer resolves the service. Skip this step during normal startup.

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

Resolves and caches a disk by name. `None` and the empty string select the default (`name or self._default`). The first resolution builds the driver; subsequent resolutions return the same `IDisk`. Cloud initialization is lazy: constructing a disk does not check connectivity or credentials yet.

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

An unconfigured name raises `DiskNotFoundException`; a driver without an implementation raises `DriverNotSupportedException`. Configuration validation can also fail before any disk is resolved. Disk and driver names are not interchangeable: `Storage.disk("memory")` requires a disk of that name. Native configuration exposes the five [filesystem slots](/en/storage/configuration).

<a id="manager-default"></a>

### default() → IDisk

Equivalent to `disk()`. Uses `Filesystems.default`, which the bootstrap reads from `FILESYSTEM_DISK` with a `local` fallback. It does not change the default disk.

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

Registers a **synchronous** factory receiving a disk configuration entity and returning an `IStorageDriver`. It takes precedence over a native driver with the same name. It does not add disks to configuration by itself.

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

This registers a distinct driver name. Choose a name not already used by the application. Only a disk deliberately configured with `driver="docs_memory"` selects it; the built-in `local` and `public` implementations remain selected by their current settings. Register it once during initialization when you need that extension. A direct `configure()` call receives the existing manager explicitly.

`extend()` clears the **entire** disk cache. Existing references retain their previous driver; data is not migrated and old resources are not closed. Register extensions before other components retain disks. The [custom driver guide](/en/storage/disks-and-drivers#custom-drivers) shows provider integration.

<a id="manager-uploaded"></a>

### uploaded(source: IHttpUploadedFile) → IUploadedFile

Adapts an HTTP multipart file for storage on this manager's disks. It retains the source; construction does not read, save, or validate content.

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

The result uses the **Storage** upload contract, distinct from the original HTTP payload. See [uploads](/en/storage/streaming-and-uploads) for `store`, `storeAs`, `copy`, `move`, metadata, and closing behavior.

The manager has no global close operation: close opened streams with `async with`/`aclosing` according to their contract. `extend()` does not close SDKs, migrate data or retarget retained references. Restarting the application reconstructs the service from new configuration; editing `.env` does not reconfigure an existing singleton.

## Optional check: inspect manager resolution

Save this complete module as `app/console/commands/storage_manager_command.py` and run `uv run orionis storage:manager-demo`. It checks the native service and uses an isolated manager with the same application object to demonstrate overrides only in memory; the application's singleton drivers remain unchanged:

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

Output ends with `application_drivers_unchanged=True`; every check must pass. Constructing an owned manager here demonstrates extensions and is not the per-request pattern. The following HTTP examples are alternative modules invoked through their stated routes, not additional command instructions.

<a id="facade"></a>
