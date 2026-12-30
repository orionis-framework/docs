---
title: "Temporary files and contexts"
description: "Understand driver buffers and staging, close streams, and manage working files through Storage."
editUrl: true
lastUpdated: false
---

Use the configured Storage manager from the current application. The working-file helper below is consumed by an application controller; the final native command is an optional isolated check of stream publication and cleanup.

An operation can use an internal temporary file without creating a temporary file visible to your application. Storage also lets you save a working file at a logical path and remove it when finished. Their lifecycles differ: closing a stream releases its handle, but does not delete the file saved on the disk.

There is no public `Storage.temporaryFile()`, `tempfile`, or temporary context on `IFile`. `temporaryUrl()` produces an expiring access URL when supported by the driver; expiration does not delete the object. For working files, use the real `file()`, `write()`/`writeStream()`, `open()`, and `delete()` operations.

## Where temporary content lives

| Source | Intermediate storage | Release or publication |
| --- | --- | --- |
| Local `write()`/`writeStream()` | Sibling file named `<destination>.<16 hex>.tmp`. | Replaces the destination on completion; staging ceases to exist after replacement. |
| Local `open()` | The destination file itself. | Its handle closes; the file and its changes remain. |
| S3, Azure, or GCS `writeStream()` | `SpooledTemporaryFile`: memory first, then a system temporary file above 8 MiB. | The SDK receives the complete buffer, then `finally` attempts closure, including after upload failure. |
| S3, Azure, or GCS `open()` | `SpooledTemporaryFile` with an 8 MiB threshold. | Writable modes upload all content on close; the buffer closes in `finally`, including after upload failure. |
| Memory | Driver-held `bytes`; `bytearray` during `writeStream()` and `BytesIO` during `open()`. | Stream closure persists the buffer in the driver; the file remains until `delete()` or that instance/process is lost. |
| HTTP multipart upload | `SpooledTemporaryFile` with a request-configured threshold. | Closes when the request finishes or earlier through `move()`; closing removes its physical temporary file if it spilled to disk. |

Python/operating-system configuration determines where `tempfile` temporaries live; they need not be under `storage/app`. Storage does not expose their physical path or the cloud threshold as `open()`/`writeStream()` arguments.

```python
from orionis.storage.contracts import IDisk


async def finish_export(disk: IDisk):
    staged = await disk.put("stage/42.csv", b"id,total\n42,80\n")
    ready = await disk.move(staged.path(), "exports/42.csv")
    return ready.path()
```

```python
from orionis.storage.contracts import IFile


async def share_for_review(cloud_file: IFile):
    return await cloud_file.temporaryUrl(expires_in=300)
```

### Local staging and publication

Local uses unique names so concurrent writers do not share staging. `write()` creates the temporary file, writes content, and replaces the destination; it removes staging if that sequence raises `OSError`. `writeStream()` writes each chunk into its temporary file and replaces the destination only after the producer finishes normally.

`writeStream()` attempts to remove its staging file in `finally`, including when the producer, publication, or visibility operation fails. Native operations finish before cancellation propagates and cleanup runs. A failure after publication does not roll back the destination, and an operating-system cleanup failure can still prevent removal.

Local file listings omit only internal names ending in `.<16 lowercase hexadecimal characters>.tmp`. Application files such as `report.tmp` are listed. There is no public staging inspection or automatic garbage collector after process termination.

Replacement avoids publishing incomplete chunks when a write fails before commit; it is not a transaction with other operations or a durability guarantee against machine interruption. `open("wb")` does not use staging: it opens and truncates the destination directly on entry or first operation.

### Cloud buffers

S3, Azure, and GCS first consume the complete `writeStream()` producer into a buffer. It retains the first 8 MiB in memory and spills to disk above that threshold; the buffer is then rewound for SDK upload. Producer failure attempts to close the spool before propagating. Upload failure also attempts closure in `finally`.

`open("rb")` and `open("rb+")` download the complete object before returning the handle. `ab` and `ab+` also download existing content and position at the end, tolerating a missing object. `wb` and `wb+` begin with an empty buffer. Every mode other than `rb` uploads the complete buffer again on close, even if you wrote no additional bytes. Use `readStream()` for incremental reading.

These calls do not expose a remote transaction, a Storage `abort` operation, or visibility changes through `open()`. To provide visibility on publication, use `write()`/`writeStream()` or the file operations described in the [API reference](/en/storage/api-reference).

## A context manages a handle

`file.open(mode="rb")` is synchronous and lazy. Drivers return `AsyncStream`, implementing `IStorageStream`; `read`, `write`, `seek`, `close`, and its context are asynchronous. See its [signatures and modes](/en/storage/streaming-and-uploads#stream-construction).

```mermaid
flowchart TD
    A["file.open(mode): construct AsyncStream"] --> B["async with / first operation"]
    B --> C["opener on a worker: obtain the handle"]
    C --> D["await read / write / seek"]
    D --> E["Normal exit or block exception"]
    E --> F["close(): detach the handle"]
    F --> G{"on_close callback?"}
    G -->|No| H["Close the handle"]
    G -->|Yes| I["Persist buffer on a worker"]
    I -->|Success| H
    I -->|Failure| H
    H --> K["Preserve block error or propagate cleanup error"]
```

`async with` calls `close()` when leaving the block, both successfully and after an exception. With memory/cloud, that exit can **publish previously written bytes even when application logic failed**. Local already modified the actual file. The context does not interpret the exception as a rollback request.


When managing a stream manually, surround operations with `try/finally`. `close()` is idempotent between closures, but a later read can reopen it. There is no public `closed` state or public `flush` operation to publish a cloud buffer early.

```python
from orionis.support.facades import Storage


async def read_report_signature() -> bytes:
    """Read a report prefix and close the manually managed handle.

    Returns
    -------
    bytes
        Up to eight initial bytes.
    """
    await Storage.pin()
    stream = Storage.disk("local").file("docs-stream-demo/reports/stock.csv").open("rb")
    try:
        return await stream.read(8)
    finally:
        await stream.close()
```

`AsyncStream` serializes native reads, writes, seeks, opening, and closure with an asynchronous lock. A sequence of operations is not atomic, and chunk iteration releases that lock between reads. Use separate contexts for independent consumers rather than sharing a mutable file position.

## Create and remove a working file

This is an application helper, not a framework-provided function. Save it in `app/services/temporary_files.py`. It accepts the injected manager and uses a random name beneath `docs-stream-demo/work/`, a private local disk, and public Storage operations:

```python
"""Keep an application-owned CSV available only within its context."""

from collections.abc import AsyncIterable, AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from orionis.storage.contracts import IFile, IStorageManager


@asynccontextmanager
async def temporary_csv(
    storage: IStorageManager, chunks: AsyncIterable[bytes],
) -> AsyncIterator[IFile]:
    """Write a uniquely named CSV and attempt deletion on context exit.

    Parameters
    ----------
    storage : IStorageManager
        Manager injected into the calling action or service.
    chunks : AsyncIterable[bytes]
        Producer containing the complete CSV content.

    Yields
    ------
    IFile
        Working file valid only while the caller's context remains active.
    """
    file = storage.disk("local").file(
        f"docs-stream-demo/work/export-{uuid4().hex}.csv",
    )
    try:
        await file.writeStream(chunks, visibility="private")
        yield file
    finally:
        await file.delete()
```

The path is disk-relative; it does not create a `Path` outside Storage. The `try` covers both writing and using the file. A successful write provides a normal `IFile` to the consumer; on exit, `delete()` removes that file and returns `False` if it no longer exists. Write or consumer exceptions attempt the same deletion. A failing `delete()` also propagates its exception.

Consume it from a service or controller:

```python
from orionis.storage.contracts import IStorageManager
from collections.abc import AsyncIterator
from app.services.temporary_files import temporary_csv


async def inspect_temporary_export(storage: IStorageManager) -> dict[str, int | str]:
    """Inspect a working export before its context deletes it.

    Parameters
    ----------
    storage : IStorageManager
        Manager injected by the application.

    Returns
    -------
    dict[str, int | str]
        CSV header and working-file byte count.
    """
    async def rows() -> AsyncIterator[bytes]:
        """Yield the synthetic CSV header and row.

        Yields
        ------
        bytes
            One UTF-8 CSV row.
        """
        yield b"product,quantity\n"
        yield b"keyboard,4\n"

    async with temporary_csv(storage, rows()) as file:
        async with file.open("rb") as stream:
            header = await stream.read(16)
        return {"header": header.decode("utf-8"), "bytes": await file.size()}
```

Returning the result first closes the handle, then removes the file. Do not return this `IFile` for later use: its context will already have ended. This pattern deletes the logical path chosen by your application; driver staging cleanup remains the driver's responsibility.

### Keep a temporary file throughout an HTTP download

`StreamingResponse` consumes chunks after the action returns the response object. Its context therefore belongs **inside the content generator**, rather than around response construction in the controller:

```python
"""Stream a working CSV while retaining its context until delivery ends."""

from collections.abc import AsyncIterator
from contextlib import aclosing

from app.services.temporary_files import temporary_csv
from orionis.http import StreamingResponse
from orionis.http.base import BaseController
from orionis.storage.contracts import IStorageManager


class CsvExportController(BaseController):
    """Keep the working file alive inside the response's content generator."""

    async def download(self, storage: IStorageManager) -> StreamingResponse:
        """Return a CSV whose working file is deleted after transmission.

        Parameters
        ----------
        storage : IStorageManager
            Manager injected by the current application.

        Returns
        -------
        StreamingResponse
            CSV bytes with an attachment filename.
        """
        async def rows() -> AsyncIterator[bytes]:
            """Yield two deterministic CSV rows.

            Yields
            ------
            bytes
                UTF-8 header or inventory row.
            """
            yield b"product,quantity\n"
            yield b"keyboard,4\n"

        async def content() -> AsyncIterator[bytes]:
            """Own the working file and reader for the duration of delivery.

            Yields
            ------
            bytes
                CSV chunks read before the working file is removed.
            """
            async with temporary_csv(storage, rows()) as file:
                async with aclosing(file.readStream(chunk_size=65536)) as chunks:
                    async for chunk in chunks:
                        yield chunk

        return StreamingResponse(
            content(), media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="export.csv"'},
        )
```

Save the controller in `app/http/controllers/csv_export_controller.py` and add this route to the prepared `routes/api.py`:

```python
"""Register the temporary CSV response demonstration."""

from app.http.controllers.csv_export_controller import CsvExportController
from orionis.support.facades import Route


Route.get("/api/demo/storage/temporary-csv", [CsvExportController, "download"])
```

With the server running, request `curl http://127.0.0.1:8000/api/demo/storage/temporary-csv`. The body is `product,quantity` then `keyboard,4`, each followed by a newline. Its working file is removed when delivery completes; the directory itself may remain. HTTP adapters close the response iterator during cleanup. Closing `content()` makes its contexts attempt reader closure and file deletion. Do not delete the working file immediately after `return StreamingResponse(...)`, or open a handle in a context that ends before transmission.

For this small report, you could yield rows directly into `StreamingResponse`; an intermediate file is useful when a consumer must reread, seek, or check the result before delivery.

## Exceptions, cancellation, and cleanup

Distinguish the guarantees of each operation:

- `AsyncStream` always attempts handle closure after its persistence callback. During exceptional context exit, secondary cleanup errors are observed and the original block error is preserved. No rollback is implied.
- Local, S3, and GCS close their native chunk readers in `finally`; Azure closes its SDK iterator when it supplies `close()`. Exhaust or explicitly close the generator, using `aclosing()` for early exit.
- Storage drains owned native I/O before propagating cancellation and releasing its buffers. Cancellation does not forcibly stop a thread or undo an SDK upload; a write may complete while cancellation is being handled. Configure finite SDK/network timeouts.
- The application helper above still uses ordinary `finally` for deleting its working file. A cleanup error, repeated cancellation of that application code, or abrupt process termination can leave a working file; design restart recovery when needed.

Keep each operation and its cleanup under the same task's control; await completion before reusing/deleting its files. If a service needs restart recovery, keep a record of its working files and implement a cleanup policy for paths owned by that service. Storage assigns no TTL and provides no automatic collector.

I/O and SDK exceptions propagate. Native stream cleanup preserves an existing operation exception and reports secondary failures through the [exception system](/en/exceptions). The example helper's separate `delete()` may still fail and needs its own application policy. Neither stream cleanup nor the helper makes multiple operations transactional.

## HTTP upload lifetime

`Request.form()` receives files through the multipart parser. Its spool threshold comes from `HTTPBodyLimits.memory_threshold`, configured through `HTTP_UPLOAD_MEMORY_THRESHOLD` and defaulting to **256 KiB per file**. Directly constructing `orionis.http.payload.uploaded_file.UploadedFile(...)` uses a different default: **1 MiB**. Neither threshold is the maximum permitted upload size.

The parser separately limits received bytes, each part's size, and multipart memory. When a file write uses disk, its helper waits for the worker even during cancellation before continuing cleanup. Parsing failure or cancellation attempts to close the current file part and previously collected files.

After `FormData` is built, `Request.close()` closes its files through `FormData.close()`. The kernel runs it in `finally` after response delivery in ASGI and RSGI flows. The synchronous `with form:` context also closes them on exit; do not end it while another consumer still needs an upload.

`Storage.uploaded(source)` references the same buffer without extending its lifetime. `store()`, `storeAs()`, and `copy()` keep it open; `move()` saves and then closes it. Persist within the request and pass subsequent jobs the saved file's logical path, rather than the HTTP object. See [Request and payloads](/en/http/requests) and the [upload adapter reference](/en/storage/streaming-and-uploads#upload-construction).

```python
from orionis.http import Request
from orionis.http.payload.uploaded_file import UploadedFile
from orionis.storage.contracts import IStorageManager


async def keep_upload(request: Request, storage: IStorageManager):
    form = await request.form()
    source = form.get("document")
    if not isinstance(source, UploadedFile):
        return None
    upload = storage.uploaded(source)
    saved = await upload.store("inbox", disk="local")
    backup = await upload.copy("backups", disk="local")
    return saved.path(), backup.path()
```

Use a unique filename generated by the application.

```python
from orionis.storage.contracts import IUploadedFile


async def save_review_copy(upload: IUploadedFile, filename: str):
    file = await upload.storeAs("review", filename, disk="local")
    return file.path()
```

## Optional check: verify stream publication and cleanup

Save this complete command as `app/console/commands/storage_context_demo_command.py` and run `uv run orionis storage:context-demo`. It creates only owned temporary local and memory disks, verifies publication after an exception, failed staging cleanup, and lazy reopening:

```python
# ruff: noqa: S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Verify stream publication and local staging using owned temporary disks."""

import asyncio

from orionis.console.base import BaseCommand

from collections.abc import AsyncIterator
from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.storage import Disk, LocalStorageDriver, MemoryStorageDriver
import contextlib


async def broken_chunks() -> AsyncIterator[bytes]:
    """Yield incomplete content and simulate a producer failure.

    Yields
    ------
    bytes
        Partial content that must not replace the previous staged destination.

    Raises
    ------
    ValueError
        Signal the deliberate producer failure.
    """
    yield b"incomplete"
    message = "Producer failed"
    raise ValueError(message)


class StorageContextDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "storage:context-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self) -> int:
        """Check context writes, failed staging and lazy handle reopening.

        Returns
        -------
        int
            Assert the persisted bytes and release every owned handle and directory.
        """
        with TemporaryDirectory(prefix="orionis-stream-context-") as directory:
            local = Disk("local-demo", LocalStorageDriver(Path(directory)))
            memory = Disk("memory-demo", MemoryStorageDriver())
            for disk in (local, memory):
                file = await disk.put("example.bin", b"before")
                try:
                    async with file.open("wb") as stream:
                        await stream.write(b"partial")
                        message = "Application failed"
                        raise ValueError(message)
                except ValueError:
                    pass
                assert await file.read() == b"partial"
                print(f"{disk.name()}: context error keeps published bytes")
            target = await local.put("staged.bin", b"before")
            with contextlib.suppress(ValueError):
                await target.writeStream(broken_chunks())
            assert await target.read() == b"before"
            assert not await asyncio.to_thread(
                lambda: list(Path(directory).glob("*.tmp")),
            )
            handle = target.open("rb")
            try:
                assert await handle.read(2) == b"be"
                await handle.close()
                await handle.close()
                assert await handle.read(2) == b"be"
            finally:
                await handle.close()
            print(
                "local-demo: producer failure preserves original; closed "
                "handle can reopen",
            )
        return 0
```
