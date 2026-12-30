---
title: "Streaming content and saving uploads"
description: "Read and write chunks, use AsyncStream, and persist multipart uploads from controllers and services."
editUrl: true
lastUpdated: false
---

Storage provides two ways to process content progressively: chunk iterators with `readStream()`/`writeStream()` and a binary handle with `open()`. For files received over HTTP, `Storage.uploaded()` adapts the multipart payload and saves it through the same file API.

Use the [existing application context](/en/storage#storage-demo). These actions select its configured `local` disk; confirm that its root and permissions suit private reports and uploads before adding the routes. The modules require no database or cloud credentials. Import the facade with `from orionis.support.facades import Storage`. For another disk or manager injection, see [configuration](/en/storage/configuration) and [manager and injection](/en/storage/manager-and-injection).

<a id="stream-file-operations"></a>
## Choose how to process content

| `IFile` operation | Result and purpose |
| --- | --- |
| `async read() -> bytes` | Loads the complete file into memory. |
| `async write(contents: bytes \| str, visibility: str \| None = None) -> IFile` | Replaces content; strings use UTF-8. Returns the same file. |
| `readStream(chunk_size: int = 65536) -> AsyncIterator[bytes]` | Returns an iterator consumed with `async for`; do not await its construction. |
| `async writeStream(stream: AsyncIterable[bytes], visibility: str \| None = None) -> IFile` | Consumes an asynchronous producer of binary chunks and returns the same file on completion. |
| `open(mode: str = "rb") -> IStorageStream` | Constructs a lazy handle with asynchronous operations and context management. |

`visibility=None` delegates to the backend: local retains operating-system behavior, memory keeps existing visibility or creates with `private`, S3/GCS use remote configuration, and Azure does not apply per-blob visibility. The usual explicit values are `"private"` and `"public"`; support depends on the [driver](/en/storage/disks-and-drivers).

### Generate and download a file from a controller

Save this controller in `app/http/controllers/storage_stream_controller.py`. Its producer yields one row at a time; `writeStream()` awaits each write before requesting the next. The download passes the iterator to `StreamingResponse` without gathering all chunks into a list. The injected manager is ready for synchronous disk selectors; facade-based helpers below explicitly pin the deferred service first.

```python
"""Create and stream a synthetic CSV using the configured local disk."""

from collections.abc import AsyncIterator

from orionis.http import JSONResponse, Response, StreamingResponse
from orionis.http.base import BaseController
from orionis.storage.contracts import IStorageManager


class StorageStreamController(BaseController):
    """Create and download only the synthetic report owned by this example."""

    async def create(self, storage: IStorageManager) -> JSONResponse:
        """Write the complete CSV before returning its logical path.

        Parameters
        ----------
        storage : IStorageManager
            Manager injected by the application's container.

        Returns
        -------
        JSONResponse
            Logical path and size of the persisted synthetic report.
        """
        async def rows() -> AsyncIterator[bytes]:
            """Yield the CSV header and two synthetic inventory rows.

            Yields
            ------
            bytes
                One UTF-8 encoded CSV row.
            """
            yield b"product,quantity\n"
            for product, quantity in (("keyboard", 4), ("monitor", 2)):
                yield f"{product},{quantity}\n".encode("utf-8")

        stored = await storage.disk("local").file(
            "docs-stream-demo/reports/stock.csv",
        ).writeStream(rows(), visibility="private")
        return JSONResponse({"path": stored.path(), "bytes": await stored.size()})

    async def download(self, storage: IStorageManager) -> Response:
        """Stream the synthetic report or return its absence before headers.

        Parameters
        ----------
        storage : IStorageManager
            Manager injected by the application's container.

        Returns
        -------
        Response
            CSV stream, or a JSON response with status 404.
        """
        file = storage.disk("local").file("docs-stream-demo/reports/stock.csv")
        if not await file.exists():
            return JSONResponse({"error": "Report not found"}, status_code=404)
        return StreamingResponse(
            file.readStream(chunk_size=65536),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="stock.csv"'},
        )
```

Register the actions in a route file loaded by your application, such as `routes/api.py`:

```python
"""Register the two synthetic CSV demonstration actions."""

from app.http.controllers.storage_stream_controller import StorageStreamController
from orionis.support.facades import Route


Route.post("/api/demo/storage/stream-report", [StorageStreamController, "create"])
Route.get("/api/demo/storage/stream-report", [StorageStreamController, "download"])
```

First send `POST /api/demo/storage/stream-report`, then download with `GET /api/demo/storage/stream-report`. Checking `exists()` allows a 404 response before transmission starts, although another process could still remove the file between those operations. An error after headers have been sent cannot become a new JSON response.

### Read only part of a file and release the iterator

Use a positive integer `chunk_size`, excluding booleans; built-in drivers reject invalid values with `ValueError`. If you stop before exhausting a reader, explicitly close the generator with `aclosing()`; `break` does not replace closure.

```python
from contextlib import aclosing
from orionis.support.facades import Storage


async def first_report_block() -> bytes:
    """Read the first report block and release its iterator.

    Returns
    -------
    bytes
        First bytes, or an empty byte string for an empty file.
    """
    await Storage.pin()
    file = Storage.disk("local").file("docs-stream-demo/reports/stock.csv")
    async with aclosing(file.readStream(chunk_size=128)) as chunks:
        async for chunk in chunks:
            return chunk
    return b""
```

Native local, S3, and GCS iterators release their handle in `finally`. Azure consumes the SDK chunk iterator and closes that iterator when it exposes `close()`; this does not add a seekable Storage handle or guarantee a separate downloader close. Memory traverses content already held by the process.

### Transfer content between two disks

Save this complete native command as `app/console/commands/storage_transfer_demo_command.py` and run `uv run orionis storage:transfer-demo`. It creates its own source and destination; no application configuration or existing file is assumed:

```python
# ruff: noqa: S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Transfer content between owned disks without collecting reader chunks."""

from orionis.console.base import BaseCommand

from contextlib import aclosing
from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.storage import Disk, LocalStorageDriver, MemoryStorageDriver


class StorageTransferDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "storage:transfer-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self) -> int:
        """Copy memory content to a local disk and retain the source.

        Returns
        -------
        int
            Verify the transfer and release its reader and owned directory.
        """
        with TemporaryDirectory(prefix="orionis-transfer-demo-") as directory:
            origin = Disk("origin", MemoryStorageDriver())
            destination = Disk("destination", LocalStorageDriver(Path(directory)))
            source = await origin.put("incoming.bin", b"alpha-beta")
            async with aclosing(source.readStream(chunk_size=3)) as chunks:
                copied = await destination.file("archive/copied.bin").writeStream(
                    chunks,
                    visibility="private",
                )
            assert await copied.read() == b"alpha-beta"
            assert await source.exists()
            print("transfer=True; source_retained=True")
        return 0
```

This copies content only. It does not transfer timestamps, ACLs or metadata, remove the source, or open a transaction between disks. `aclosing` closes the built-in reader even if the destination fails. The memory source already holds all its content; this example makes no general constant-memory claim.

## AsyncStream reference

`open()` returns the `IStorageStream` contract; native implementations use `AsyncStream`, exported by `orionis.storage`. Do not write `await file.open(...)`: enter with `async with file.open(...) as stream`.

<a id="stream-construction"></a>
### Lazy construction

```text
AsyncStream(
    opener: Callable[[], BinaryIO],
    on_close: Callable[[BinaryIO], None] | None = None,
) -> None
```

This is the constructor signature for custom adapters. Drivers supply both functions; normally you obtain the object through `file.open()`. Construction does not open a handle. The first operation or `__aenter__()` runs `opener` on a worker thread and retains the handle for subsequent operations. An optional `on_close` is also a synchronous function run on a worker thread.

```python
from io import BytesIO
from orionis.storage import AsyncStream


async def preview_buffer():
    async with AsyncStream(lambda: BytesIO(b"orders")) as stream:
        return await stream.read(3)
```

<a id="stream-chunks"></a>

### Iterate a binary handle in buffered chunks

`IStorageStream` and `AsyncStream` expose `chunks(size: int = 65536, *, buffer_size: int = 1048576) -> AsyncIterator[bytes]`. Both sizes must be positive integers excluding booleans; invalid values raise `ValueError`. This method starts at the current handle position and yields byte chunks until EOF:

```python
from orionis.support.facades import Storage


async def count_report_bytes() -> int:
    """Count report bytes from the handle's current position.

    Returns
    -------
    int
        Total number of bytes consumed.
    """
    await Storage.pin()
    total = 0
    file = Storage.disk("local").file("docs-stream-demo/reports/stock.csv")
    async with file.open("rb") as stream:
        async for chunk in stream.chunks(65536, buffer_size=1048576):
            total += len(chunk)
    return total
```

The surrounding async context owns the handle and closes it after early exit or failure. Do not interleave iteration with `seek()`, `write()` or other reads on that handle. Custom `IStorageStream` implementations inherit a compatible reader; the native `AsyncStream` also groups native reads within the buffer budget. The final chunk can be smaller than `size`.

Native local, S3 and GCS `readStream()` first read one logical chunk, then group reads within a **1 MiB** budget, or at least one requested chunk if larger. Azure groups up to **16 SDK chunks**, stopping at 1 MiB; a single SDK chunk can exceed that budget. No producer continues reading while the consumer is paused. Cancellation waits for the current native operation before closing the owned handle or closable iterator. Set finite SDK/network timeouts and use `aclosing()` when leaving a driver iterator early.

These read budgets do not limit the size of objects already loaded into memory or the temporary-file behavior of cloud `open()`. Keep the [driver-specific storage semantics](/en/storage/disks-and-drivers) when choosing between `open()` and `readStream()`.

<a id="stream-read"></a>
### read(size: int = -1) -> bytes

`await stream.read(size)` reads from the current position. `-1` reads through EOF; `b""` means no data remains. Unlike `UploadedFile.read()`, it does not rewind automatically.

```python
from orionis.storage.contracts import IStorageStream


async def read_header(stream: IStorageStream):
    return await stream.read(size=80)
```

<a id="stream-write"></a>
### write(data: bytes) -> int

`await stream.write(data)` writes bytes and returns the count reported by the underlying handle. It does not encode strings: use `text.encode("utf-8")`. Writing is not equivalent to publishing a remote object; memory and cloud save their buffer on close.

```python
from orionis.storage.contracts import IStorageStream


async def write_header(stream: IStorageStream):
    return await stream.write(b"id,total\n")
```

<a id="stream-seek"></a>
### seek(offset: int, whence: int = 0) -> int

`await stream.seek(offset, whence)` returns the resulting absolute position. `whence=0` anchors at the beginning, `1` at the current position, and `2` at the end. Offsets must be valid for the binary handle. This contract has no public `tell`, `truncate`, or `flush` methods.

```python
from orionis.storage.contracts import IStorageStream


async def rewind(stream: IStorageStream):
    await stream.seek(0)
    return await stream.read(8)
```

<a id="stream-close"></a>
### close() -> None

`await stream.close()` detaches the handle, runs `on_close`, then closes the handle. Closing an unopened stream or closing it twice in succession does nothing. Reading/writing again can lazily open another handle: do not treat a closed stream as having terminal state, especially with `wb`, which would truncate the local file again.

The handle is closed in `finally`, including when its persistence callback fails. A callback or close failure propagates when no earlier operation failed. During exceptional context exit, cleanup failures are observed through the failure runtime and the original block exception is preserved. This is resource cleanup, not rollback: cloud and memory callbacks may still publish bytes. See [contexts, errors, and cancellation](/en/storage/temporary-files-and-contexts).

```python
from orionis.storage.contracts import IStorageStream


async def read_and_close(stream: IStorageStream):
    try:
        return await stream.read(16)
    finally:
        await stream.close()
```

<a id="stream-context"></a>
### Asynchronous context

The signatures are `async __aenter__() -> IStorageStream` and `async __aexit__(exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None`. Entry opens the handle; exit calls `close()` even if the block raises. It does not suppress the block exception or use its arguments to discard writes.

This service uses `write`, all three `seek` anchors, `read`, and automatic closure. Invoke it from an asynchronous application action or service:

```python
from orionis.support.facades import Storage


async def build_binary_report() -> dict[str, int | str]:
    """Build a binary report and verify its seek positions.

    Returns
    -------
    dict[str, int | str]
        Logical path, byte count and final position.
    """
    await Storage.pin()
    file = Storage.disk("local").file("docs-stream-demo/reports/sample.bin")
    async with file.open("wb+") as stream:
        written = await stream.write(b"HEADER:data")
        await stream.seek(7)
        prefix = await stream.read(2)
        await stream.seek(-2, 1)
        same_prefix = await stream.read(2)
        end = await stream.seek(0, 2)
        assert prefix == same_prefix == b"da"

    return {"path": file.path(), "written": written, "size": end}
```

### Binary modes

| Mode | Initial content and position | Purpose |
| --- | --- | --- |
| `rb` | Existing file; initial position 0. | Read. |
| `wb` | Empty content; initial position 0. | Replace or create. |
| `ab` | Existing content when present; initial position at the end. | Append or create. |
| `rb+` | Existing file; initial position 0. | Read and modify. |
| `wb+` | Empty content; initial position 0. | Create/replace and read the result. |
| `ab+` | Existing content when present; initial position at the end. | Append and read after seeking. |

Text modes, `r+b`, `w+b`, `a+b`, `x`, and other values outside this table raise `UnsupportedStorageOperationException`. Use `rb+`, `wb+`, and `ab+` in precisely that order.

Local opens the actual file; memory and cloud wrap their buffers to enforce the same binary mode permissions. `rb` rejects writes, `wb`/`ab` reject reads, and `+` modes permit both. Append modes force each write to the end even after a seek; unsupported operations raise `io.UnsupportedOperation`. Remote publication still uploads the complete writable buffer on close.

## Persist files received over HTTP

Two types share the same name:

- `orionis.http.payload.uploaded_file.UploadedFile`: the multipart payload with metadata and synchronous buffer operations.
- `orionis.storage.UploadedFile`: the asynchronous adapter referencing that payload and persisting it on a disk.

<a id="upload-construction"></a>
### Obtain the adapter with Storage.uploaded()

The manager signature is `uploaded(source: IHttpUploadedFile) -> IUploadedFile`. The concrete constructor is `UploadedFile(source: IHttpUploadedFile, manager: IStorageManager) -> None`. Use `Storage.uploaded(source)` to attach it to the configured manager; construction does not copy or save content, and does not change ownership of the HTTP buffer.

This controller accepts a multipart field named `document`. It rejects empty files or files larger than 2 MiB before persistence and returns a logical path:

```python
"""Validate and persist one bounded UTF-8 text upload."""

from orionis.http import JSONResponse, Request
from orionis.http.base import BaseController
from orionis.http.payload.uploaded_file import UploadedFile as HttpUploadedFile
from orionis.storage.contracts import IStorageManager


class StorageUploadController(BaseController):
    """Accept exactly one text document and generate its storage name."""

    async def store(self, request: Request, storage: IStorageManager) -> JSONResponse:
        """Validate the original multipart payload before publishing its bytes.

        Parameters
        ----------
        request : Request
            Current request containing multipart form data.
        storage : IStorageManager
            Application manager used to adapt and persist the payload.

        Returns
        -------
        JSONResponse
            Stored metadata with status 201, or a validation error with status 422.
        """
        form = await request.form()
        values = form.getAll("document")
        if len(values) != 1 or not isinstance(values[0], HttpUploadedFile):
            return JSONResponse({"error": "Submit exactly one document file"}, status_code=422)
        source = values[0]
        if source.size == 0 or source.size > 2 * 1024 * 1024:
            return JSONResponse({"error": "Document must contain 1 to 2097152 bytes"}, status_code=422)
        if source.extension != ".txt":
            return JSONResponse({"error": "Document must use a .txt extension"}, status_code=422)

        upload = storage.uploaded(source)
        try:
            text = (await upload.read()).decode("utf-8")
        except UnicodeDecodeError:
            return JSONResponse({"error": "Document must contain UTF-8 text"}, status_code=422)
        if "\x00" in text:
            return JSONResponse({"error": "Document must not contain NUL bytes"}, status_code=422)

        stored = await upload.store(
            "docs-stream-demo/uploads", disk="local", visibility="private",
        )
        return JSONResponse({
            "disk": "local", "path": stored.path(),
            "original_name": upload.originalName(), "bytes": upload.size(),
        }, status_code=201)
```

Save the controller as `app/http/controllers/storage_upload_controller.py`. It accepts exactly one multipart value named `document`, requires **1 byte to 2 MiB**, checks `.txt`, decodes UTF-8, and rejects NUL bytes. Its checks deliberately allow any declared MIME type: client MIME metadata is not a content validator. The example reads at most 2 MiB for validation; saving afterwards uses the upload's chunk producer, which rewinds the source.

Add the route to `routes/api.py`:

```python
"""Register the multipart text-upload demonstration endpoint."""

from app.http.controllers.storage_upload_controller import StorageUploadController
from orionis.support.facades import Route


Route.post("/api/demo/storage/uploads", [StorageUploadController, "store"])
```

For an optional upload check, create an owned local fixture exclusively; if that name is already in use, select another filename and adapt the request. Use the application server and origin that are already running:

```shell
uv run python -c "from pathlib import Path; stream = Path('demo-upload.txt').open('xb'); stream.write(b'Orionis\n'); stream.close()"
```

From another terminal in that project, run:

```shell
curl -X POST http://127.0.0.1:8000/api/demo/storage/stream-report
curl http://127.0.0.1:8000/api/demo/storage/stream-report
curl -F "document=@demo-upload.txt;type=text/plain" http://127.0.0.1:8000/api/demo/storage/uploads
```

The first response reports a 38-byte CSV at `docs-stream-demo/reports/stock.csv`; GET returns `product,quantity`, `keyboard,4` and `monitor,2` on separate lines. Upload returns **201** with `disk="local"`, a path such as `docs-stream-demo/uploads/<40 hex characters>.txt`, the display name and `bytes=8`. Each upload gets a new generated name; report creation intentionally replaces only this demonstration report. The API route-file category does not add `/api`; the registered paths include it explicitly.

Missing files, text instead of a file, repeated `document` values, empty/oversized files, a different extension, invalid UTF-8 or NUL bytes return **422** without persisting that upload. The handler runs after multipart parsing: invalid multipart can fail earlier, and request/part limits can return **413** before this validation. In the stock `config/http.py`, `HTTP_MAX_BODY_SIZE` is 16 MiB including framing, `HTTP_MAX_PART_SIZE` is 10 MiB and `HTTP_UPLOAD_MEMORY_THRESHOLD` is 256 KiB per file. The threshold controls spooling, not acceptance; choose limits for concurrent requests as well as individual files. See [HTTP request limits](/en/http/requests) and [configuration](/en/storage/configuration).

`source` is the original HTTP payload, suitable for the file/image rules in [schemas](/en/validation). Do not pass the storage adapter to rules expecting synchronous `read()`, `filename` and integer `size`. The UTF-8 check here defines this example's text format; it is not a general validator for PDF, image or executable content. A real document action must also authorize its caller and validate the format it accepts.

### Metadata and storage name

<a id="upload-originalname"></a>
`originalName() -> str` returns the client name sanitized by HTTP: directory components, forbidden characters, and leading dots are removed. An empty result becomes `"upload"`. Retain it as display metadata when needed.

<a id="upload-extension"></a>
`extension() -> str` returns the lowercase suffix including its dot (`".pdf"`), or `""` when absent.

<a id="upload-size"></a>
`size() -> int` returns payload bytes; it does not query the destination file.

<a id="upload-mimetype"></a>
`mimeType() -> str | None` returns the client-declared `Content-Type`, which may be absent.

<a id="upload-hashname"></a>
`hashName() -> str` generates `secrets.token_hex(20) + extension()`: 40 hexadecimal characters plus the suffix. It is computed once per adapter. Adapting the same payload again creates another adapter with an independent random name. It does not reserve the path or guarantee an exclusive write.

```python
from orionis.http.payload.uploaded_file import UploadedFile as HttpUploadedFile
from orionis.support.facades import Storage


async def describe_upload(source: HttpUploadedFile) -> dict[str, str | int | None]:
    """Describe a borrowed HTTP upload without saving it.

    Parameters
    ----------
    source : HttpUploadedFile
        Original HTTP payload already owned by the caller.

    Returns
    -------
    dict[str, str | int | None]
        Client metadata and the adapter's stable generated name.
    """
    await Storage.pin()
    upload = Storage.uploaded(source)
    return {
        "original": upload.originalName(),
        "extension": upload.extension(),
        "bytes": upload.size(),
        "declared_type": upload.mimeType(),
        "storage_name": upload.hashName(),
    }
```

<a id="upload-read"></a>
### read() -> bytes

`await upload.read()` runs the HTTP payload's `read()` on a worker thread. That payload rewinds and returns the **complete** file, including after a partial read. Use it for sufficiently small content; persistence does not require materializing the file first.

```python
from orionis.http.payload.uploaded_file import UploadedFile as HttpUploadedFile
from orionis.support.facades import Storage


async def read_small_text_upload(source: HttpUploadedFile) -> str:
    """Decode a bounded borrowed upload as UTF-8.

    Parameters
    ----------
    source : HttpUploadedFile
        Original HTTP payload already owned by the caller.

    Returns
    -------
    str
        Decoded text from the complete payload.
    """
    await Storage.pin()
    upload = Storage.uploaded(source)
    if upload.size() > 64 * 1024:
        raise ValueError("Text upload exceeds 64 KiB")
    return (await upload.read()).decode("utf-8")
```

<a id="upload-store"></a>
### store(directory: str = "", disk: str | None = None, visibility: str | None = None) -> IFile

`await upload.store(...)` uses `hashName()`. `directory=""` writes to the logical root; `disk=None` selects the default disk. It returns an `IFile`, not a path or boolean. Obtain its path with `stored.path()` and continue with its [API](/en/storage/api-reference). The controller above demonstrates an explicit disk and visibility.

```python
from orionis.storage.contracts import IUploadedFile


async def save_upload(upload: IUploadedFile):
    stored = await upload.store("inbox", disk="local", visibility="private")
    return stored.path()
```

<a id="upload-storeas"></a>
### storeAs(directory: str, name: str, disk: str | None = None, visibility: str | None = None) -> IFile

Use an application-selected name, for example when replacing an identified document. `directory` and `name` are required, although the directory may be `""`. An empty name, a dot segment (`.`/`..`), or one containing `/` or `\\` raises `StoragePathException`; the resulting path also passes Storage validation. Directories belong in `directory`, not `name`.

```python
from orionis.http.payload.uploaded_file import UploadedFile as HttpUploadedFile
from orionis.support.facades import Storage


async def replace_approved_document(source: HttpUploadedFile, document_id: int) -> str:
    """Replace a document already validated and authorized by the caller.

    Parameters
    ----------
    source : HttpUploadedFile
        Original HTTP payload already owned by the caller.
    document_id : int
        Authorized document identifier.

    Returns
    -------
    str
        Logical path of the saved document.
    """
    await Storage.pin()
    stored = await Storage.uploaded(source).storeAs(
        "approved", f"document-{document_id}.pdf", disk="local", visibility="private",
    )
    return stored.path()
```

This example assumes that you already validated the content as PDF and authorized replacing that document. `storeAs()` does not convert formats or prevent overwriting an existing destination.

<a id="upload-copy"></a>
### copy(directory: str, name: str | None = None, disk: str | None = None) -> IFile

Persists another copy while retaining the open payload. `name=None` or `name=""` uses `hashName()`. It has no `visibility` argument; use `store()` or `storeAs()` to supply one.

```python
from orionis.storage.contracts import IUploadedFile


async def copy_upload(upload: IUploadedFile):
    backup = await upload.copy("backups", disk="local")
    return backup.path()
```

<a id="upload-move"></a>
### move(directory: str, name: str | None = None, disk: str | None = None) -> IFile

First executes `storeAs()` and closes the payload on a worker thread **only after** successful persistence. It saves content then closes the buffer; it does not rename a local source file. A failed save does not reach source closure. If closing fails, the write may already have completed and the exception propagates. It has no `visibility` argument.

This service first keeps a received copy, then saves a second copy while closing the source. Both explicit names are known to the application:

```python
from orionis.http.payload.uploaded_file import UploadedFile as HttpUploadedFile
from orionis.support.facades import Storage


async def archive_then_release(source: HttpUploadedFile, document_id: int) -> dict[str, str]:
    """Persist two copies and close the borrowed payload after the second.

    Parameters
    ----------
    source : HttpUploadedFile
        Original HTTP payload already owned by the caller.
    document_id : int
        Authorized document identifier.

    Returns
    -------
    dict[str, str]
        Logical paths of the two independent copies.
    """
    await Storage.pin()
    upload = Storage.uploaded(source)
    received = await upload.copy("received", f"document-{document_id}.pdf", disk="local")
    archived = await upload.move("archived", f"document-{document_id}.pdf", disk="local")
    return {"received": received.path(), "archived": archived.path()}
```

After `move()`, do not read or save that payload again, even through another adapter referencing the same source. Persisted copies remain available. The two writes are independent: if the second fails, the first remains.

### The same operation with injection

The container provides `IStorageManager`. This service uses the same manager as the facade; it does not need to construct it or configure another provider:

```python
from orionis.http.payload.uploaded_file import UploadedFile as HttpUploadedFile
from orionis.storage.contracts.manager import IStorageManager


class DocumentStorage:
    """Store uploads through an injected application manager."""

    def __init__(self, storage: IStorageManager) -> None:
        """Retain the application's injected storage manager.

        Parameters
        ----------
        storage : IStorageManager
            Manager injected by the application.

        Returns
        -------
        None
            Store the manager used by this service.
        """
        self.storage = storage

    async def save(self, source: HttpUploadedFile) -> str:
        """Store an upload whose validation and authorization the caller owns.

        Parameters
        ----------
        source : HttpUploadedFile
            Original HTTP payload already owned by the caller.

        Returns
        -------
        str
            Logical path of the saved upload.
        """
        stored = await self.storage.uploaded(source).store(
            "documents", disk="local", visibility="private",
        )
        return stored.path()
```

Inject `DocumentStorage` into a controller constructor or action. For the container flow, see [manager and injection](/en/storage/manager-and-injection).

<a id="stream-driver-behavior"></a>
## Memory, publication, and errors

The upload adapter's `writeStream()` consumes `source.chunks()` in 64 KiB chunks, advancing the synchronous iterator on a worker thread. The parser already received and buffered the source: saving an upload does not directly relay socket bytes to cloud storage.

| Backend | Reading with `readStream()` | Writing with `writeStream()` and using `open()` |
| --- | --- | --- |
| Local | Chunked file reads; closure in `finally`. | `writeStream()` stages a `.tmp` and replaces on completion. `open()` accesses the destination directly. |
| Memory | Slices a stored `bytes` value. | Accumulates all chunks; `open()` uses `BytesIO` and persists on close. |
| S3 | Reads the remote `Body` in chunks. | Complete spool before `upload_fileobj`; `open()` downloads for reading/appending and uploads again when writable modes close. |
| Azure | Validates `chunk_size`, but yields SDK-selected chunk sizes. | Complete spool before `upload_blob(overwrite=True)`; `open()` also uses a complete spool. |
| GCS | Reads through the `blob.open("rb")` handle. | Complete spool before `upload_from_file`; `open()` also uses a complete spool. |

Cloud buffers spill to disk above 8 MiB; this is not a maximum file size or a constant-memory guarantee for the entire process/SDK. Continue with [temporary files and contexts](/en/storage/temporary-files-and-contexts) for lifetime, cancellation, and cleanup.

An invalid path raises `StoragePathException`; an unknown disk raises `DiskNotFoundException`; an unsupported opening mode raises `UnsupportedStorageOperationException`. A missing file can raise `StorageFileNotFoundException` when reading begins, rather than when constructing the iterator/handle. Optional SDKs can raise `MissingStorageDependencyException`; other operating-system, SDK, network, producer, or closed-buffer errors propagate. The adapter does not turn them into `False` or coordinate database rollback.

`store()`, `storeAs()`, and `copy()` retain the open source. The HTTP kernel closes uploads after response delivery finishes; do not retain a payload for a task detached from its request. Save the file first and give that task its disk and logical path. See [Request and payloads](/en/http/requests) for parsing, and [temporary files and contexts](/en/storage/temporary-files-and-contexts) for the complete lifecycle.
