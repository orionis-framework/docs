---
title: "Storage"
description: "Save and read application files with Orionis, inject storage into controllers and services, and understand disks, paths and resource ownership."
editUrl: true
lastUpdated: false
---

Storage is the asynchronous Orionis API for saving, reading, copying, moving and deleting files. It supports local files, memory, Amazon S3, Azure Blob Storage and Google Cloud Storage. The common API organizes operations while each driver retains its own requirements, permissions, URLs and limitations.

The application flow below saves and reads one private report through an injected `IStorageManager`. Reuse that operation in your current controller or service. Memory exercises, CLI commands and native tests are optional ways to inspect the same API; they require no database or cloud credentials.

## Disks, drivers, and references

| Concept | Meaning |
| --- | --- |
| Disk | Name of a configuration, such as `local` or `public`; not a folder passed as a disk name. |
| Driver | Implementation working with local files, memory or a remote service. |
| Logical path | Key inside the disk, such as `reports/42.txt`. Store the disk name with this path. |
| `File` | File-path reference that can exist before its content. |
| `Directory` | Folder or prefix reference; `""` selects the root. |
| Physical path | Operating-system address available only for local files. |
| URL | Access address; distinct from the logical path and not an authorization grant. |

```mermaid
flowchart TD
    A["config/filesystems.py"] --> B["IStorageManager: configuration and cached disks"]
    C["Storage facade: await pin()"] --> B
    D["IStorageManager injection"] --> B
    B --> E["Disk: name and driver"]
    E --> F["File: logical file path"]
    E --> G["Directory: logical directory path"]
    F --> H["IStorageDriver"]
    G --> H
    H --> I["Local / Memory / S3 / Azure / GCS"]
    F --> J["open(): IStorageStream and async with"]
```


`Storage.disk()`, `disk.file(path)` and `disk.directory(path)` are synchronous. Building a reference does not create its file or check existence. Resolving a local disk for the first time **can create its root directory**. Await I/O operations; consume `readStream()` using `async for`.

The facade is deferred: use `await Storage.pin()` before its synchronous selectors, when using it from application code. Alternatively, inject `IStorageManager`, as the controller below does. The native provider is already registered; do not register it again.

<a id="storage-demo"></a>

<a id="prepare-a-local-application"></a>

## Use your application's local disk

Work from the root of your **existing Orionis application**, using its current environment and configuration. Preserve `bootstrap/app.py`, routes, providers and configured disks. Following this guide requires no change to `FILESYSTEM_DISK` or `LOCAL_PATH`.

The persistent flow explicitly selects your application's `local` disk and uses only the reserved `docs-storage-demo/reports/42.txt` key. Check that this disk is configured as local, private and writable, and that the reserved path belongs to this exercise. If you use another disk or custom paths, adapt names throughout the components. A relative disk root resolves against the current application's root. Local and Memory need no optional dependencies.

<a id="first-http-workflow"></a>

## Use Storage from an application controller

Create `app/http/controllers/storage_demo_controller.py`:

```python title="app/http/controllers/storage_demo_controller.py"
"""Create and read a synthetic report through an injected storage manager."""

from orionis.http import JSONResponse
from orionis.http.base import BaseController
from orionis.storage.contracts import IStorageManager
from orionis.storage.exceptions import StorageFileNotFoundException


class StorageDemoController(BaseController):
    """Expose one known report without accepting arbitrary storage paths."""

    def __init__(self, storage: IStorageManager) -> None:
        """Retain the application-managed storage service.

        Parameters
        ----------
        storage : IStorageManager
            Manager resolved by the application container.

        Returns
        -------
        None
            Store the dependency for both report actions.
        """
        self._storage = storage

    async def store(self) -> JSONResponse:
        """Create or replace the synthetic report with fixed content.

        Returns
        -------
        JSONResponse
            Disk name, logical path and size of the persisted report.
        """
        disk = self._storage.disk("local")
        existing = disk.file("docs-storage-demo/reports/42.txt")
        if await existing.exists() and await existing.read() != b"Report ready":
            message = "The reserved documentation path contains other data"
            raise RuntimeError(message)
        report = await disk.put(
            "docs-storage-demo/reports/42.txt", "Report ready", visibility="private",
        )
        return JSONResponse({
            "disk": disk.name(), "path": report.path(), "size": await report.size(),
        })

    async def show(self) -> JSONResponse:
        """Read the known report and handle absence at the actual read.

        Returns
        -------
        JSONResponse
            UTF-8 demonstration content or a 404 response when missing.
        """
        report = self._storage.disk("local").file("docs-storage-demo/reports/42.txt")
        try:
            content = await report.read()
        except StorageFileNotFoundException:
            return JSONResponse({"error": "Demo report not found."}, status_code=404)
        return JSONResponse({
            "disk": "local", "path": report.path(), "content": content.decode("utf-8"),
        })
```


Keep `api="routes/api.py"` in `bootstrap/app.py`. Add these imports and routes to `routes/api.py`, preserving existing routes:

```python
"""Register both actions for the synthetic storage report."""

from app.http.controllers.storage_demo_controller import StorageDemoController
from orionis.support.facades import Route


Route.post("/api/demo/storage/report", [StorageDemoController, "store"])
Route.get("/api/demo/storage/report", [StorageDemoController, "show"])
```


The paths explicitly include `/api`; the route-file category does not add it. The container injects the manager and loads its deferred provider. This does not need the facade or another manager instance.

If you want to check the action over HTTP, use the server and origin already serving this application. The localhost URL below is illustrative; adapt its origin and existing authentication/middleware requirements.

From another terminal, create or replace the report, then read it:

```shell
curl -X POST http://127.0.0.1:8000/api/demo/storage/report
curl http://127.0.0.1:8000/api/demo/storage/report
```

POST returns status 200:

```json
{"disk":"local","path":"docs-storage-demo/reports/42.txt","size":12}
```

GET returns status 200:

```json
{"disk":"local","path":"docs-storage-demo/reports/42.txt","content":"Report ready"}
```

A GET before saving returns 404 with `{"error":"Demo report not found."}`. The controller handles absence at the actual read: checking `exists()` first cannot prevent another process from deleting the file between operations. Permission and disk failures do not become a generic 404.

These endpoints deliberately expose one synthetic report and accept no arbitrary paths. For real data, check [authentication and authorization](/en/authentication/authorization) before resolving its reference. This JSON reply is not a binary download; `file.download(destination)` writes on the **server**, rather than sending a browser response. [Streams and uploads](/en/storage/streaming-and-uploads) provides a complete HTTP file workflow.

## What the common API provides

- Text writes encode as UTF-8; reads return bytes. `info()` is a snapshot, not a view updated by later writes.
- `copyTo()` and `moveTo()` operate within the same disk and return a new reference. The original reference keeps its path. For another disk, transfer content or chunks explicitly.
- Logical paths are normalized and escapes above the root are rejected. The local driver also checks physical boundaries. This does not replace business permissions or make a client-supplied filename suitable for storage.
- `Directory.delete()` is recursive and an empty path selects the root: always use a scope owned by your operation. The test examples own their complete resources.
- `async with file.open(...)` manages a handle without promising rollback on failure. Remote drivers can preload an entire object when opening it or spool before uploading; streaming does not imply constant memory on every medium.
- A public URL does not change provider ACLs by itself. A signed temporary URL is not a temporary file; signing, visibility and supported operations depend on the driver.

Use a private destination directory chosen by the application.

```python
from orionis.storage.contracts import IFile


async def archive_copy(report: IFile, destination: str):
    copy = await report.copyTo("staging/42.csv")
    archived = await copy.moveTo("archive/42.csv")
    async with archived.open("rb") as stream:
        header = await stream.read(32)
    return header, await archived.download(destination)
```

<a id="first-exercise-in-memory"></a>

## Optional check: First exercise in memory

Save `app/console/commands/storage_memory_demo_command.py` with this complete module and run `uv run orionis storage:memory-demo`:

```python
# ruff: noqa: S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Exercise storage references without application or filesystem setup."""

from orionis.console.base import BaseCommand


from orionis.storage import Disk, MemoryStorageDriver


class StorageMemoryDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "storage:memory-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self) -> int:
        """Write and read a report on an isolated in-memory disk.

        Returns
        -------
        int
            Check the reference, byte count and cleanup before the process exits.
        """
        disk = Disk("scratch", MemoryStorageDriver())
        reference = disk.file("reports/summary.txt")
        assert not await reference.exists()
        report = await disk.put(
            "reports/summary.txt", "Report ready", visibility="private",
        )
        assert await reference.read() == b"Report ready"
        print(f"disk={disk.name()}")
        print(f"path={report.path()}")
        print(f"size={await report.size()}")
        print(f"content={(await report.read()).decode('utf-8')}")
        assert await report.delete()
        assert not await reference.exists()
        print("removed=True")
        return 0
```


```text
disk=scratch
path=reports/summary.txt
size=12
content=Report ready
removed=True
```

This native command runs in the existing application. It owns its `Disk` and memory driver without adding a configured disk called `scratch`. Content belongs to that backend instance. The CLI owns the event loop; the action awaits storage operations directly.

<a id="save-a-private-application-file"></a>

## Optional check: Save a private application file

Create `app/console/commands/storage_demo_command.py`:

```python
"""Persist the introductory report through the application Storage facade."""

from orionis.console.base import BaseCommand
from orionis.support.facades import Storage


class StorageDemoCommand(BaseCommand):
    """Create and read only the synthetic report owned by this exercise."""

    signature: str = "storage:demo"
    description: str = "Write and read the local demonstration report."
    timestamps: bool = False

    async def handle(self) -> int:
        """Initialize the facade and overwrite the demonstration report.

        Returns
        -------
        int
            Zero after validating the stored content and its byte count.
        """
        await Storage.pin()
        disk = Storage.disk("local")
        existing = disk.file("docs-storage-demo/reports/42.txt")
        if await existing.exists() and await existing.read() != b"Report ready":
            message = "The reserved documentation path contains other data"
            raise RuntimeError(message)
        report = await disk.put(
            "docs-storage-demo/reports/42.txt", "Report ready", visibility="private",
        )
        content = await report.read()
        if content != b"Report ready":
            message = "The demonstration report has unexpected content."
            raise RuntimeError(message)
        self.writeLine(f"disk={disk.name()}")
        self.writeLine(f"path={report.path()}")
        self.writeLine(f"size={await report.size()}")
        self.writeLine(f"content={content.decode('utf-8')}")
        self.writeLine(f"sha256_length={len(await report.hash())}")
        return 0
```


Your application's CLI discovers commands in its configured command directory. Run it twice:

```shell
uv run orionis storage:demo
uv run orionis storage:demo
```

Both executions include:

```text
disk=local
path=docs-storage-demo/reports/42.txt
size=12
content=Report ready
sha256_length=64
```

The file persists under the configured local root at `docs-storage-demo/reports/42.txt`. The command refuses to overwrite different existing content at that reserved key. `put()` replaces one file; it does not append or coordinate a database transaction.

Retain `("local", "docs-storage-demo/reports/42.txt")` as the reference, rather than this machine's physical path or a temporary URL. `read()` returns `bytes`; this exercise knows the content is UTF-8 text. `size()` counts bytes, not characters: `café` takes five UTF-8 bytes.

The private disk is not automatically published. A `private` value or operating-system permission does not implement controller authorization. On Windows, POSIX mode bits are not a complete ACL policy either.

<a id="test-without-touching-application-files"></a>

## Optional check: Test without touching application files

Create `tests/storage/test_storage_intro.py`:

```python
# ruff: noqa: PLR2004, PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Verify Storage with isolated in-memory and temporary local disks."""

import asyncio

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.storage import Disk, LocalStorageDriver, MemoryStorageDriver
from orionis.storage.exceptions import (
    StorageFileNotFoundException,
    StoragePathException,
)
from orionis.test import TestCase


class TestStorageIntro(TestCase):
    """Check storage behavior without using application files or cloud accounts."""

    async def testMemoryRoundTripAndSnapshot(self) -> None:
        """Store content and preserve an earlier metadata snapshot.

        Returns
        -------
        None
            Assert original bytes, snapshot stability and deletion results.
        """
        disk = Disk("test", MemoryStorageDriver())
        existing = disk.file("docs-storage-demo/reports/42.txt")
        if await existing.exists() and await existing.read() != b"Report ready":
            message = "The reserved documentation path contains other data"
            raise RuntimeError(message)
        report = await disk.put("reports/summary.txt", "Report ready")
        snapshot = await report.info()
        self.assertEqual(await report.read(), b"Report ready")
        await report.write("Changed")
        self.assertEqual(snapshot.size, 12)
        self.assertEqual(await report.size(), 7)
        self.assertTrue(await report.delete())
        self.assertFalse(await report.delete())

    async def testUtf8AndByteChunks(self) -> None:
        """Count encoded bytes and assemble a fully consumed stream.

        Returns
        -------
        None
            Assert that chunk concatenation preserves the UTF-8 content.
        """
        disk = Disk("test", MemoryStorageDriver())
        existing = disk.file("docs-storage-demo/reports/42.txt")
        if await existing.exists() and await existing.read() != b"Report ready":
            message = "The reserved documentation path contains other data"
            raise RuntimeError(message)
        report = await disk.put("text.txt", "café")
        self.assertEqual(await report.size(), 5)
        chunks = [chunk async for chunk in report.readStream(chunk_size=2)]
        self.assertTrue(all(len(chunk) <= 2 for chunk in chunks))
        self.assertEqual(b"".join(chunks), "café".encode())

    async def testLocalPaths(self) -> None:
        """Keep local content inside an owned temporary directory.

        Returns
        -------
        None
            Assert logical, absolute and application-relative path meanings.
        """
        with TemporaryDirectory(prefix="orionis-storage-intro-") as directory:
            base = Path(directory)
            disk = Disk("test", LocalStorageDriver(base / "private", base_path=base))
            report = await disk.put("reports/summary.txt", b"Ready")
            self.assertEqual(report.path(), "reports/summary.txt")
            self.assertEqual(report.relativePath(), "private/reports/summary.txt")
            self.assertEqual(
                await asyncio.to_thread(Path(report.absolutePath()).read_bytes),
                b"Ready",
            )
            self.assertTrue(await disk.directory("reports").delete())
            self.assertFalse(await report.exists())

    async def testMissingFilesAndInvalidPaths(self) -> None:
        """Distinguish missing data from invalid logical paths.

        Returns
        -------
        None
            Assert the specific storage exceptions for both conditions.
        """
        disk = Disk("test", MemoryStorageDriver())
        missing = disk.file("missing.txt")
        self.assertFalse(await missing.exists())
        with self.assertRaises(StorageFileNotFoundException):
            await missing.read()
        for path in ("../escape.txt", "", "C:/outside.txt"):
            with self.subTest(path=path), self.assertRaises(StoragePathException):
                disk.file(path)
```


```shell
uv run orionis tests --start-dir tests/storage --file-pattern test_storage_intro.py --no-panel
```

All four tests must pass. They use native `TestCase` with owned drivers per case. The local test writes only inside its `TemporaryDirectory`, which is removed afterwards; none deletes the application's configured disk. If the application registers its own `tests` command, use `uv run orionis test` for the built-in runner.

## Choose the next step

1. [Disks and drivers](/en/storage/disks-and-drivers): Local/Memory and optional S3, Azure and GCS requirements.
2. [Configuration](/en/storage/configuration): options, environment variables, validation and defaults.
3. [Files and directories](/en/storage/files-and-directories): paths, metadata, copies, moves and listings.
4. [Streams and uploads](/en/storage/streaming-and-uploads): validated multipart, file responses and chunk transfers.
5. [Temporary files and contexts](/en/storage/temporary-files-and-contexts): buffers, closure, publication and cleanup.
6. [Manager and injection](/en/storage/manager-and-injection): facade, contracts, cache and extensions.
7. [Technical reference](/en/storage/api-reference): complete API, constructors, helpers and exceptions.
