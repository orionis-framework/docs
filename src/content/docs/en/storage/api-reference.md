---
title: "Storage technical reference"
description: "Storage contracts, constructors, helpers and exceptions."
editUrl: true
lastUpdated: false
---

This reference complements the guide examples; application code normally uses the `Storage` facade or `IStorageManager` rather than a driver directly.

## Public API

This reference covers contracts, driver implementations, configuration, the facade, constructors and asynchronous context protocols. Compatibility aliases are listed at the end.

| API | Practical reference |
| --- | --- |
| `Storage / IStorageManager / StorageManager` | [Facade and injection](/en/storage/manager-and-injection) |
| `Disk / IDisk; File / IFile; Directory / IDirectory; FileInfo; Visibility` | [Files and directories](/en/storage/files-and-directories) |
| `AsyncStream / IStorageStream; UploadedFile / IUploadedFile` | [Streams and uploads](/en/storage/streaming-and-uploads) |
| `Filesystems; Disks; Local; Public; S3; Azure; GCS; DiskName` | [Configuration](/en/storage/configuration) |
| `LocalStorageDriver; MemoryStorageDriver; S3StorageDriver; AzureStorageDriver; GoogleStorageDriver` | [Drivers](/en/storage/disks-and-drivers) |

| Import from | Public entry points |
| --- | --- |
| `orionis.support.facades` | `Storage` |
| `orionis.storage` | `StorageManager`, `Disk`, `File`, `Directory`, `FileInfo`, `Visibility`, `AsyncStream`, `UploadedFile`, `LocalStorageDriver`, `MemoryStorageDriver`, `S3StorageDriver`, `AzureStorageDriver`, `GoogleStorageDriver` |
| `orionis.storage.contracts` | `IStorageManager`, `IStorageDriver`, `IDisk`, `IFile`, `IDirectory`, `IStorageStream`, `IUploadedFile` |
| `orionis.storage.exceptions` | `StorageException` and the specific exceptions listed below. |

<a id="driver-contract"></a>

## IStorageDriver

Low-level contract for driver integrations. Each method receives a root-relative path and returns the result in its signature; `File`, `Directory`, and `Disk` provide application references and normalize paths. The five native drivers implement the content, metadata, and directory methods below. Their `readStream` implementations are async generators and their `_CHUNK_SIZE` signature defaults equal `65536`. `open()` concretely returns `AsyncStream`, compatible with `IStorageStream`.

Examples show the high-level equivalent inside an async application method using `from orionis.support.facades import Storage`, after `await Storage.pin()`. `chunks` denotes an `AsyncIterable[bytes]` from the streaming example; `destination` is an application-controlled local path. Linked guides provide complete examples.

<a id="driver-read"></a>

### read

```text
async read(path: str) -> bytes
```

Reads the entire content as bytes; may raise StorageFileNotFoundException.

Application equivalent: `await Storage.disk().file("reports/42.txt").read()`.

```python
from orionis.storage.contracts import IStorageDriver


async def read_report(driver: IStorageDriver):
    return (await driver.read("reports/42.csv")).decode("utf-8")
```

<a id="driver-readstream"></a>

### readStream

```text
readStream(path: str, chunk_size: int=65536) -> AsyncIterator[bytes]
```

Produces chunks through an async iterator. Do not await the iterator itself. Chunk size is driver-specific; Azure uses SDK chunks.

Application equivalent: `Storage.disk().file("exports/data.bin").readStream(chunk_size=65536)`.

```python
from orionis.storage.contracts import IStorageDriver


async def measure_export(driver: IStorageDriver):
    total = 0
    async for chunk in driver.readStream("reports/42.csv", chunk_size=8192):
        total += len(chunk)
    return total
```

<a id="driver-write"></a>

### write

```text
async write(path: str, contents: bytes | str, visibility: str | None=None) -> None
```

Writes bytes or UTF-8 text, replacing content; returns None at driver level, unlike File.write, which returns IFile.

Application equivalent: `await Storage.disk().file("reports/42.txt").write("Report ready")`.

```python
from orionis.storage.contracts import IStorageDriver


async def create_report(driver: IStorageDriver):
    await driver.write("reports/42.csv", "id,total\n42,80\n", visibility="private")
    return await driver.size("reports/42.csv")
```

<a id="driver-writestream"></a>

### writeStream

```text
async writeStream(path: str, stream: AsyncIterable[bytes], visibility: str | None=None) -> None
```

Consumes AsyncIterable[bytes] and stores content. Memory, staging, and publication depend on the driver.

Application equivalent: `await Storage.disk().file("exports/data.bin").writeStream(chunks)`.

```python
from orionis.storage.contracts import IStorageDriver


async def merge_rows(driver: IStorageDriver):
    async def rows():
        yield b"id,total\n"
        yield b"42,80\n"
    await driver.writeStream("reports/42.csv", rows())
    return await driver.exists("reports/42.csv")
```

<a id="driver-delete"></a>

### delete

```text
async delete(path: str) -> bool
```

Deletes a file and returns whether it existed. Does not recursively delete directories.

Application equivalent: `await Storage.disk().file("reports/42.txt").delete()`.

```python
from orionis.storage.contracts import IStorageDriver


async def discard_preview(driver: IStorageDriver):
    return await driver.delete("previews/42.csv")
```

<a id="driver-exists"></a>

### exists

```text
async exists(path: str) -> bool
```

Checks a file; the check is not atomic with a subsequent read.

Application equivalent: `await Storage.disk().file("reports/42.txt").exists()`.

```python
from orionis.storage.contracts import IStorageDriver


async def find_report(driver: IStorageDriver):
    if await driver.exists("reports/42.csv"):
        return await driver.read("reports/42.csv")
    return None
```

<a id="driver-copy"></a>

### copy

```text
async copy(source: str, target: str) -> None
```

Copies between two paths on the same driver and returns None; the Disk layer returns IFile.

Application equivalent: `await Storage.disk().copy("reports/42.txt", "archive/42.txt")`.

```python
from orionis.storage.contracts import IStorageDriver


async def save_snapshot(driver: IStorageDriver):
    target = "snapshots/42.csv"
    await driver.copy("reports/42.csv", target)
    return await driver.size(target)
```

<a id="driver-move"></a>

### move

```text
async move(source: str, target: str) -> None
```

Moves within the same driver. Cloud implementations may copy and delete without a global transaction.

Application equivalent: `await Storage.disk().move("reports/42.txt", "archive/42.txt")`.

```python
from orionis.storage.contracts import IStorageDriver


async def archive_report(driver: IStorageDriver):
    target = "archive/42.csv"
    await driver.move("reports/42.csv", target)
    return await driver.exists(target)
```

<a id="driver-size"></a>

### size

```text
async size(path: str) -> int
```

Returns byte size; a missing file may raise StorageFileNotFoundException.

Application equivalent: `await Storage.disk().file("reports/42.txt").size()`.

```python
from orionis.storage.contracts import IStorageDriver


async def fits_attachment(driver: IStorageDriver):
    return await driver.size("reports/42.csv") <= 1_000_000
```

<a id="driver-mimetype"></a>

### mimeType

```text
async mimeType(path: str) -> str | None
```

Obtains or guesses MIME according to the driver; may return None. Does not validate that content is safe or matches an extension.

Application equivalent: `await Storage.disk().file("reports/42.txt").mimeType()`.

```python
from orionis.storage.contracts import IStorageDriver


async def content_type(driver: IStorageDriver):
    return await driver.mimeType("reports/42.csv") or "application/octet-stream"
```

<a id="driver-lastmodified"></a>

### lastModified

```text
async lastModified(path: str) -> datetime
```

All five native drivers return a `datetime` in the timezone from `config/app.py`. The local disk uses the filesystem modification time, the memory disk uses the time recorded on write, and the S3, Azure and GCS drivers convert the SDK’s modification time. If that cloud metadata is missing, they return the current application time.

Application equivalent: `await Storage.disk().file("reports/42.txt").lastModified()`.

```python
from orionis.storage.contracts import IStorageDriver


async def modified_at(driver: IStorageDriver):
    return (await driver.lastModified("reports/42.csv")).isoformat()
```

<a id="driver-createdirectory"></a>

### createDirectory

```text
async createDirectory(path: str) -> None
```

Creates a directory and parents; object storage may write a prefix marker.

Application equivalent: `await Storage.disk().directory("reports").create()`.

```python
from orionis.storage.contracts import IStorageDriver


async def prepare_exports(driver: IStorageDriver):
    await driver.createDirectory("exports")
    return await driver.directoryExists("exports")
```

```python
from orionis.storage.contracts import IDisk


async def prepare_report_dir(disk: IDisk):
    folder = await disk.directory("reports").create()
    return folder.path()
```

<a id="driver-deletedirectory"></a>

### deleteDirectory

```text
async deleteDirectory(path: str) -> bool
```

Deletes recursively and returns whether it existed. An empty path denotes the root.

Application equivalent: `await Storage.disk().directory("reports").delete()`.

```python
from orionis.storage.contracts import IStorageDriver


async def remove_empty_batch(driver: IStorageDriver):
    return await driver.deleteDirectory("scratch/empty-batch")
```

<a id="driver-directoryexists"></a>

### directoryExists

```text
async directoryExists(path: str) -> bool
```

Checks a directory path; cloud storage may infer it from objects under a prefix.

Application equivalent: `await Storage.disk().directory("reports").exists()`.

```python
from orionis.storage.contracts import IStorageDriver


async def list_if_ready(driver: IStorageDriver):
    if await driver.directoryExists("exports"):
        return await driver.files("exports")
    return []
```

<a id="driver-files"></a>

### files

```text
async files(path: str='', *, recursive: bool=False) -> list[str]
```

Returns sorted file paths. recursive is keyword-only; results are materialized as a list.

Application equivalent: `await Storage.disk().directory("reports").files()`.

```python
from orionis.storage.contracts import IStorageDriver


async def csv_paths(driver: IStorageDriver):
    paths = await driver.files("reports", recursive=True)
    return [path for path in paths if path.endswith(".csv")]
```

<a id="driver-directories"></a>

### directories

```text
async directories(path: str='', *, recursive: bool=False) -> list[str]
```

Returns sorted direct or recursive directories according to recursive.

Application equivalent: `await Storage.disk().directory("reports").directories()`.

```python
from orionis.storage.contracts import IStorageDriver


async def first_level(driver: IStorageDriver):
    return sorted(await driver.directories("reports", recursive=False))
```

<a id="driver-url"></a>

### url

```text
async url(path: str) -> str
```

Builds the file URL without granting access. May raise UnsupportedStorageOperationException when URLs are unavailable.

Application equivalent: `await Storage.disk("public").file("images/logo.png").url()`.

```python
from orionis.storage.contracts import IStorageDriver


async def logo_link(driver: IStorageDriver):
    return await driver.url("public/logo.svg")
```

<a id="driver-temporaryurl"></a>

### temporaryUrl

```text
async temporaryUrl(path: str, expires_in: int) -> str
```

Generates a signed URL for expires_in seconds. Local and Memory reject it; cloud SDKs need signing capability.

Application equivalent: `await Storage.disk("s3").file("reports/42.txt").temporaryUrl(300)`.

Use a cloud driver configured to sign download links.

```python
from orionis.storage.contracts import IStorageDriver


async def short_link(driver: IStorageDriver):
    return await driver.temporaryUrl("reports/42.csv", expires_in=300)
```

<a id="driver-visibility"></a>

### visibility

```text
async visibility(path: str) -> str
```

Returns public/private according to the medium; Azure reports container-level access.

Application equivalent: `await Storage.disk().file("reports/42.txt").visibility()`.

```python
from orionis.storage.contracts import IStorageDriver


async def is_private(driver: IStorageDriver):
    return await driver.visibility("reports/42.csv") == "private"
```

<a id="driver-setvisibility"></a>

### setVisibility

```text
async setVisibility(path: str, visibility: str) -> None
```

Changes visibility where supported; Azure rejects per-file changes. May raise UnsupportedStorageOperationException.

Application equivalent: `await Storage.disk().file("reports/42.txt").setVisibility("private")`.

```python
from orionis.storage.contracts import IStorageDriver


async def restrict_report(driver: IStorageDriver):
    await driver.setVisibility("reports/42.csv", "private")
    return await driver.visibility("reports/42.csv")
```

<a id="driver-download"></a>

### download

```text
async download(path: str, destination: str | Path) -> Path
```

Copies to a physical server location and returns Path. Does not create an HTTP response or restrict the destination to the disk root.

Application equivalent: `await file.download(destination)`.

```python
from orionis.storage.contracts import IStorageDriver


async def stage_download(driver: IStorageDriver):
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as folder:
        local = await driver.download("reports/42.csv", folder)
        return local.name
```

<a id="driver-hash"></a>

### hash

```text
async hash(path: str, algorithm: str='sha256') -> str
```

Computes a hexadecimal hashlib digest. Unknown algorithms and variable-length algorithms such as SHAKE raise `UnsupportedStorageOperationException`. The local driver checks its source first; failure ordering need not be identical across adapters. Use a fixed-output digest such as `sha256` or `sha512`. This differs from `FileInfo.checksum` or `etag`.

Application equivalent: `await Storage.disk().file("reports/42.txt").hash("sha256")`.

```python
from orionis.storage.contracts import IStorageDriver


async def compare_exports(driver: IStorageDriver):
    original = await driver.hash("reports/42.csv", algorithm="sha256")
    return original == await driver.hash("archive/42.csv", algorithm="sha256")
```

<a id="driver-info"></a>

### info

```text
async info(path: str) -> FileInfo
```

Returns a FileInfo snapshot. Checksums, ETag, timestamps, and URL depend on the driver; see the file guide metadata table.

Application equivalent: `await Storage.disk().file("reports/42.txt").info()`.

```python
from orionis.storage.contracts import IStorageDriver


async def describe_report(driver: IStorageDriver):
    info = await driver.info("reports/42.csv")
    return {"path": info.path, "bytes": info.size}
```

<a id="driver-open"></a>

### open

```text
open(path: str, mode: str='rb') -> IStorageStream
```

Returns a lazy binary IStorageStream; use async with. It is neither a transaction nor a public temporary-file generator.

Application equivalent: `Storage.disk().file("reports/42.txt").open("rb")`.

```python
from orionis.storage.contracts import IStorageDriver


async def sample_report(driver: IStorageDriver):
    async with driver.open("reports/42.csv", mode="rb") as stream:
        return await stream.read(40)
```

```python
from orionis.storage.contracts import IStorageStream


async def measure_stream(stream: IStorageStream):
    total = 0
    async for part in stream.chunks(size=8192):
        total += len(part)
    return total
```

### Filesystem paths

`absolutePath(path: str) -> str` and `relativePath(path: str) -> str` are synchronous concrete methods on `IStorageDriver`. Their default implementation raises `UnsupportedStorageOperationException`; `LocalStorageDriver` implements them. The optional `base_path` enables application-relative filesystem paths; the manager supplies it automatically. [IFile](/en/storage/files-and-directories#file-filesystem-paths).

```python
from pathlib import Path
from orionis.storage import LocalStorageDriver
from orionis.storage.paths import normalize_path, normalize_file_path

from tempfile import TemporaryDirectory

with TemporaryDirectory() as root:
    base = Path(root)
    driver = LocalStorageDriver(base / "storage", base_path=base)
    folder = normalize_path("/reports//2026")
    key = normalize_file_path(f"{folder}/./42.csv")
    print(driver.absolutePath(key), driver.relativePath(key))
```

### FileInfo construction and clock normalization

`FileInfo` is a frozen, slotted dataclass constructed with keyword arguments. Its required fields are `path`, `size`, `lastModified` and `visibility`; `mimeType`, `createdAt`, `etag`, `checksum` and `url` default to `None`. Construction normalizes supplied modification/creation datetimes into the application timezone, but does not query the file or calculate missing checksums. Normally obtain it from `await file.info()`; the file guide lists every field and driver-specific meaning.

Custom drivers can use `modification_time(value: datetime | None) -> datetime`, from `orionis.storage.entities.file_info`, to normalize SDK modification metadata. `None` falls back to the current application clock, so a fallback timestamp is not evidence of a provider-reported modification instant.

```python
from datetime import datetime, UTC
from orionis.storage.entities.file_info import modification_time

stamp = modification_time(datetime(2026, 3, 1, tzinfo=UTC))
print(stamp.isoformat())
```

## Driver constructors

They are not services to inject without configuration. The manager builds them from a disk; these constructors support extensions and isolated tests.

| Constructor | Arguments |
| --- | --- |
| `LocalStorageDriver(root: Path, base_url: str \| None = None, *, base_path: Path \| None = None)` | Physical root; optional URL. The manager anchors relative roots to app.basePath. |
| `MemoryStorageDriver(base_url: str \| None = None)` | Optional URL; per-instance RAM data. |
| `S3StorageDriver(config: object)` | S3 entity; fields in configuration. |
| `AzureStorageDriver(config: object)` | Azure entity; fields in configuration. |
| `GoogleStorageDriver(config: object)` | GCS entity; fields in configuration. |

<a id="provider"></a>

## StorageProvider

Native deferred provider included in core providers. `provides() -> list[type]` returns `[IStorageManager]`; `register() -> None` registers the singleton; `async boot() -> None` runs `await StorageFacade.pin()`. It inherits `ServiceProvider(app)` construction. Do not register it again just to use Storage.

In a test that owns a fresh application, run the provider before any consumer resolves the service. Skip this step during normal startup.

```python
from orionis.storage.provider import StorageProvider


async def install_for_test(app):
    provider = StorageProvider(app)
    provider.register()
    await provider.boot()
    return provider.provides()
```

<a id="facade-accessor"></a>

### Storage.getFacadeAccessor() → type

This classmethod returns `IStorageManager` to the facade mechanism. It does not select a disk or perform I/O; use `Storage.disk()` or injection for application operations.

```python
from orionis.support.facades import Storage
from orionis.storage.contracts import IStorageManager

assert Storage.getFacadeAccessor() is IStorageManager
```

<a id="exceptions"></a>

## Exceptions and errors

| Exception | When it occurs |
| --- | --- |
| `StorageException` | Base of the six specific Storage exceptions. |
| `DiskNotFoundException` | Disk absent from resolved configuration. |
| `DriverNotSupportedException` | Driver name without a native or extended implementation. |
| `MissingStorageDependencyException` | An optional SDK import is unavailable; includes installation instructions. |
| `StoragePathException` | Malformed path, empty file path, or logical root traversal. |
| `StorageFileNotFoundException` | An operation needs a missing file. |
| `UnsupportedStorageOperationException` | Mode, visibility, or operation unsupported by the backend. |

Not every I/O exception becomes `StorageException`: OS/permission errors and SDK errors can propagate too. Catch conditions you can handle; do not interpret every cloud error as a missing file.

```python
from orionis.http import JSONResponse
from orionis.storage.exceptions import StorageFileNotFoundException
from orionis.support.facades import Storage


class ReadReportController:
    """Return a text report or an explicit missing-file response."""

    async def __call__(self, report_id: int) -> JSONResponse:
        """Read the report and return a JSON response or status 404.

        Parameters
        ----------
        report_id : int
        Identifier of the report already authorized by the application.

        Returns
        -------
        JSONResponse
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        file = Storage.disk("local").file(f"reports/{report_id}.txt")
        try:
            content = await file.read()
        except StorageFileNotFoundException:
            return JSONResponse({"error": "Report not found"}, status_code=404)
        return JSONResponse({"content": content.decode("utf-8")})
```

## Integration helpers

Ordinary facade use does not need them. They live in `orionis.storage.drivers.functions` and support driver implementations. The public normalizers `normalize_path(path: str) -> str` and `normalize_file_path(path: str) -> str` are explained in the file guide.

<a id="helper-import-driver-dependency"></a>

### import_driver_dependency

```text
import_driver_dependency(module: str, package: str, extra: str) -> ModuleType
```

Lazily imports the module; converts ImportError into MissingStorageDependencyException with installation instructions.

Run this check in an application that uses the S3 driver.

```python
from orionis.storage.drivers.functions import import_driver_dependency

sdk = import_driver_dependency("boto3", "boto3", "s3")
print(sdk.__name__)
```

<a id="helper-assert-binary-mode"></a>

### assert_binary_mode

```text
assert_binary_mode(mode: str) -> None
```

Accepts rb, wb, ab, rb+, wb+, ab+; other modes raise UnsupportedStorageOperationException.

```python
from orionis.storage.drivers.functions import assert_binary_mode

mode = "rb"
assert_binary_mode(mode)
print(mode)
```

<a id="helper-resolve-download-target"></a>

### resolve_download_target

```text
resolve_download_target(normalized: str, destination: str | Path) -> Path
```

If destination is an existing directory, appends the file name; creates parents and returns Path without requiring an absolute path or creating the content file.

```python
from tempfile import TemporaryDirectory
from orionis.storage.drivers.functions import resolve_download_target

with TemporaryDirectory() as folder:
    target = resolve_download_target("reports/42.csv", folder)
    print(target.name)
```

<a id="helper-filter-files"></a>

### filter_files

```text
filter_files(keys: Iterable[str], base: str, *, recursive: bool) -> list[str]
```

Filters keys under base, excludes markers ending in /, and sorts file paths.

```python
from orionis.storage.drivers.functions import filter_files

keys = ["reports/a.csv", "reports/old/b.csv"]
print(filter_files(keys, "reports", recursive=False))
```

<a id="helper-derive-directories"></a>

### derive_directories

```text
derive_directories(keys: Iterable[str], base: str, *, recursive: bool) -> list[str]
```

Derives directory prefixes, deduplicates, optionally filters direct children, and sorts.

```python
from orionis.storage.drivers.functions import (
    assert_binary_mode,
    derive_directories,
    filter_files,
)

assert_binary_mode("rb+")
keys = ["reports/", "reports/42.txt", "reports/year/summary.txt"]
assert filter_files(keys, "reports", recursive=False) == ["reports/42.txt"]
assert derive_directories(keys, "reports", recursive=True) == ["reports/year"]
```

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.storage.drivers.functions import resolve_download_target

with TemporaryDirectory() as workspace:
    target = resolve_download_target("reports/42.txt", Path(workspace))
    assert target.name == "42.txt"
    assert target.parent.is_dir()
    assert not target.exists()
```

```python
from orionis.storage.drivers.functions import import_driver_dependency
from orionis.storage.exceptions import MissingStorageDependencyException

try:
    sdk = import_driver_dependency("boto3", "boto3", "s3")
except MissingStorageDependencyException as error:
    installation_hint = str(error)
```

The modules retain compatibility aliases: `normalizePath`, `normalizeFilePath`, `importDriverDependency`, `assertBinaryMode`, `resolveDownloadTarget`, `filterFiles`, and `deriveDirectories`. They point to the corresponding snake_case functions; new examples use canonical names.

`IStorageStream.chunks(size=65536, *, buffer_size=1048576)` returns an async byte iterator. See [buffered handle iteration](/en/storage/streaming-and-uploads#stream-chunks) for validation, ownership and native read budgets.

## Buffered readers for driver extensions

The asynchronous helpers in `orionis.storage.buffering` support custom drivers:

| Helper | Behavior |
| --- | --- |
| `read_chunks(opener, chunk_size, *, buffer_size=1048576)` | Async byte iterator over a synchronous binary handle; closes the owned handle. Chunk and buffer sizes must be positive integers excluding booleans. |
| `iterate_chunks(opener)` | Async byte iterator over a synchronous SDK iterator; batches up to 16 chunks within the read budget and closes the iterator when it supplies `close()`. Empty chunks are preserved. |
| `await spool_stream(stream, *, max_size)` | Consume async byte chunks into a `SpooledTemporaryFile`, rewind and return its binary handle. `max_size` must be a positive integer excluding booleans. The caller owns and must close a successful result; failures close the spool. |

These helpers drain active native operations before propagating cancellation. A cloud write still needs its SDK timeout and application recovery policy.

```python
from io import BytesIO
from orionis.storage.buffering import read_chunks, iterate_chunks, spool_stream


async def compare_sources():
    parts = read_chunks(lambda: BytesIO(b"alpha"), 2)
    spool = await spool_stream(parts, max_size=1024)
    try:
        remote = iterate_chunks(lambda: iter([b"al", b"pha"]))
        return spool.read() == b"".join([part async for part in remote])
    finally:
        spool.close()
```

<a id="verify-the-low-level-contract-in-isolation"></a>

## Optional check: Verify the low-level contract in isolation

Application code normally stays with the high-level file/directory interfaces. Driver methods are useful for extensions and isolated tests: unlike `File.write`, `driver.write` returns `None`; driver listings return strings rather than reference objects. Save this complete module as `app/console/commands/storage_driver_demo_command.py` in your [existing application](/en/storage#storage-demo) only for that optional check.

```python
# ruff: noqa: PLR2004, S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Verify the low-level driver contract on owned local and memory disks."""

import asyncio

from orionis.console.base import BaseCommand

import hashlib
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.storage import LocalStorageDriver, MemoryStorageDriver
from orionis.storage.contracts import IStorageDriver
from orionis.storage.exceptions import UnsupportedStorageOperationException


async def byte_chunks() -> AsyncIterator[bytes]:
    """Yield the deterministic payload used by streamed writes.

    Yields
    ------
    bytes
        Consecutive pieces of the sample payload.
    """
    yield b"ab"
    yield b"cd"


async def verify_driver(driver: IStorageDriver, export: Path) -> None:
    """Exercise the common content, directory and metadata operations.

    Parameters
    ----------
    driver : IStorageDriver
        Driver whose root or in-memory state belongs to this exercise.
    export : Path
        Owned existing server directory receiving the downloaded file.

    Returns
    -------
    None
        Assert the contract without contacting a cloud service.
    """
    assert await driver.createDirectory("data/nested") is None
    assert await driver.directoryExists("data/nested")
    assert await driver.write("data/item.txt", "Hello", "private") is None
    assert await driver.read("data/item.txt") == b"Hello"
    assert await driver.writeStream("data/stream.txt", byte_chunks(), "private") is None
    assert (
        b"".join([chunk async for chunk in driver.readStream("data/stream.txt", 2)])
        == b"abcd"
    )
    assert await driver.exists("data/item.txt")
    assert await driver.size("data/item.txt") == 5
    assert isinstance(await driver.mimeType("data/item.txt"), str)
    assert isinstance(await driver.lastModified("data/item.txt"), datetime)
    assert await driver.setVisibility("data/item.txt", "private") is None
    assert await driver.visibility("data/item.txt") in ("public", "private")
    metadata = await driver.info("data/item.txt")
    assert metadata.path == "data/item.txt"
    assert metadata.size == 5
    assert metadata.checksum == hashlib.sha256(b"Hello").hexdigest()
    assert await driver.hash("data/item.txt") == metadata.checksum
    assert (
        await driver.url("missing name.txt")
        == "https://files.example.test/missing%20name.txt"
    )
    try:
        await driver.temporaryUrl("data/item.txt", 60)
    except UnsupportedStorageOperationException:
        pass
    else:
        message = "Local and memory cannot sign URLs"
        raise AssertionError(message)
    async with driver.open("data/item.txt", "rb+") as stream:
        assert await stream.read(2) == b"He"
        assert await stream.seek(0) == 0
        assert await stream.write(b"Y") == 1
    assert await driver.read("data/item.txt") == b"Yello"
    assert await driver.copy("data/item.txt", "data/nested/copy.txt") is None
    assert await driver.move("data/nested/copy.txt", "data/nested/moved.txt") is None
    assert await driver.files("data", recursive=False) == [
        "data/item.txt",
        "data/stream.txt",
    ]
    assert await driver.files("data", recursive=True) == [
        "data/item.txt",
        "data/nested/moved.txt",
        "data/stream.txt",
    ]
    assert await driver.directories("data", recursive=True) == ["data/nested"]
    downloaded = await driver.download("data/item.txt", export)
    assert downloaded.is_absolute()
    assert downloaded.read_bytes() == b"Yello"
    assert await driver.delete("data/stream.txt")
    assert not await driver.delete("data/stream.txt")
    assert await driver.deleteDirectory("data")
    assert not await driver.deleteDirectory("data")


class StorageDriverDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "storage:driver-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self) -> int:
        """Create two independent drivers and release their owned resources.

        Returns
        -------
        int
            Print successful checks for both native noncloud backends.
        """
        with TemporaryDirectory(prefix="orionis-driver-contract-") as directory:
            workspace = await asyncio.to_thread(Path(directory).resolve)
            export = workspace / "export"
            export.mkdir()
            local = LocalStorageDriver(workspace / "disk", "https://files.example.test")
            memory = MemoryStorageDriver("https://files.example.test")
            await verify_driver(local, export)
            await verify_driver(memory, export)
        print("driver contract: local and memory: OK")
        return 0
```

```shell
uv run orionis storage:driver-demo
```

Expected output: `driver contract: local and memory: OK`. Every file, directory and download target belongs to this command. It checks content, metadata, listings, streaming handles and unsupported signing without contacting any cloud service. The visibility assertion deliberately allows platform differences: POSIX mode bits are not a portable Windows access-control policy.

The signatures below describe the lower-level driver interface. References such as `Storage.disk()` assume a booted application and a prior `await Storage.pin()`; `chunks` and `destination` are reference variables, not undefined setup for the complete module above. Provider-specific capabilities remain documented in [drivers](/en/storage/disks-and-drivers).
