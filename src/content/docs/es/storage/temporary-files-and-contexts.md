---
title: "Archivos temporales y contextos"
description: "Comprende los buffers y staging de cada driver, cierra los streams y administra archivos de trabajo con Storage."
editUrl: true
lastUpdated: false
---

Usa el manager de Storage configurado en la aplicación actual. El helper de archivos de trabajo siguiente se consume desde un controlador de la aplicación; el comando nativo del final es una comprobación aislada opcional de publicación y limpieza de streams.

Una operación puede utilizar un temporal interno sin crear un archivo temporal visible para tu aplicación. Storage también permite guardar un archivo de trabajo en una ruta lógica y eliminarlo cuando termines. Son ciclos de vida distintos: cerrar un stream libera su handle, pero no elimina el archivo guardado en el disco.

No existe una API pública `Storage.temporaryFile()`, `tempfile` ni un contexto temporal sobre `IFile`. `temporaryUrl()` genera una URL de acceso con vencimiento cuando el driver lo admite; no elimina el objeto al vencer. Para un archivo de trabajo utiliza las operaciones reales `file()`, `write()`/`writeStream()`, `open()` y `delete()`.

## Dónde viven los temporales

| Origen | Almacenamiento intermedio | Cuándo se libera o publica |
| --- | --- | --- |
| Escritura local con `write()`/`writeStream()` | Archivo hermano con nombre `<destino>.<16 hex>.tmp`. | Se reemplaza el destino al terminar la escritura; el staging deja de existir después del reemplazo. |
| `open()` local | El propio archivo de destino. | Se cierra su handle; el archivo y sus cambios permanecen. |
| `writeStream()` de S3, Azure o GCS | `SpooledTemporaryFile`: primero memoria, después archivo temporal del sistema al superar 8 MiB. | El SDK recibe el buffer completo y después se intenta cerrar en `finally`, también si falla la carga. |
| `open()` de S3, Azure o GCS | `SpooledTemporaryFile` con umbral de 8 MiB. | Los modos de escritura cargan todo el contenido al cerrar; el buffer se cierra en `finally`, también si falla la carga. |
| Memory | `bytes` almacenados por el driver; `bytearray` durante `writeStream()` y `BytesIO` durante `open()`. | Cerrar el stream persiste el buffer en el driver; el archivo permanece hasta `delete()` o hasta perder esa instancia/proceso. |
| Upload multipart HTTP | `SpooledTemporaryFile` con umbral configurado para la petición. | Se cierra al finalizar la petición o antes mediante `move()`; cerrar elimina su temporal físico si había pasado a disco. |

Los temporales de `tempfile` se ubican según la configuración del sistema operativo/Python; no se guardan necesariamente dentro de `storage/app`. La API de Storage no expone su ruta física ni el umbral cloud como argumentos de `open()` o `writeStream()`.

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

### Staging local y publicación

Local utiliza nombres únicos para que dos escritores no compartan su staging. `write()` crea el temporal, escribe y ejecuta un reemplazo del destino; elimina el temporal si esa secuencia produce un `OSError`. `writeStream()` escribe cada bloque en su temporal y solo reemplaza el destino cuando el productor termina normalmente.

`writeStream()` intenta eliminar el staging en `finally`, también cuando falla el productor, la publicación o la operación de visibilidad. Las operaciones nativas terminan antes de propagar la cancelación y ejecutar la limpieza. Un fallo posterior a publicar no revierte el destino, y un error de limpieza del sistema operativo aún puede impedir la eliminación.

Los listados locales solo omiten nombres internos terminados en `.<16 caracteres hexadecimales minúsculos>.tmp`. Los archivos de la aplicación como `report.tmp` se listan. No hay una operación pública para inspeccionar el staging ni un recolector automático tras terminar el proceso.

El reemplazo evita publicar los bloques incompletos durante una escritura que falla antes del commit; no es una transacción con otras operaciones ni una garantía de durabilidad ante una interrupción del equipo. `open("wb")` no utiliza este staging: abre y trunca directamente el destino al entrar o realizar la primera operación.

### Buffers cloud

S3, Azure y GCS consumen primero todo el productor de `writeStream()` en un buffer. Este conserva los primeros 8 MiB en memoria y pasa a disco si se supera ese umbral; después se rebobina y el SDK realiza la carga. Si falla el productor, se intenta cerrar el spool antes de propagar el error. Si falla la carga, el `finally` intenta cerrarlo igualmente.

Para `open("rb")` y `open("rb+")` se descarga el objeto completo antes de entregar el handle. `ab` y `ab+` también descargan el contenido existente y sitúan el cursor al final; toleran un objeto ausente. `wb` y `wb+` comienzan con un buffer vacío. Cualquier modo distinto de `rb` vuelve a cargar el buffer completo al cerrar, incluso si no escribiste ningún byte adicional. Para lectura incremental utiliza `readStream()`.

Estas llamadas no exponen una transacción remota, una operación `abort` de Storage ni un cambio de visibilidad mediante `open()`. Si necesitas visibilidad explícita al publicar, usa `write()`/`writeStream()` o las operaciones del archivo documentadas en la [referencia de API](/es/storage/api-reference).

## Un contexto administra un handle

`file.open(mode="rb")` es síncrono y lazy. Los drivers devuelven `AsyncStream`, que implementa `IStorageStream`; sus métodos `read`, `write`, `seek`, `close` y su contexto son asíncronos. Consulta sus [firmas y modos](/es/storage/streaming-and-uploads#stream-construction).

```mermaid
flowchart TD
    A["file.open(mode): construye AsyncStream"] --> B["async with / primera operación"]
    B --> C["opener en hilo: obtiene el handle"]
    C --> D["await read / write / seek"]
    D --> E["Salida normal o excepción del bloque"]
    E --> F["close(): separa el handle"]
    F --> G{"¿Callback on_close?"}
    G -->|No| H["Cierra el handle"]
    G -->|Sí| I["Persiste el buffer en hilo"]
    I -->|Éxito| H
    I -->|Fallo| H
    H --> K["Conserva el error del bloque o propaga el de limpieza"]
```

`async with` llama a `close()` al abandonar el bloque, tanto con éxito como con una excepción. En memory/cloud esa salida puede **publicar los bytes ya escritos aunque tu lógica haya fallado**. En local ya se modificó directamente el archivo. El contexto no interpreta la excepción como una orden de rollback.


Cuando administras el stream manualmente, utiliza `try/finally` alrededor de las operaciones. `close()` es idempotente entre cierres, pero una lectura posterior puede volver a abrirlo. No hay un estado público `closed` ni un método público `flush` para adelantar la publicación cloud.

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

`AsyncStream` serializa lecturas, escrituras, seeks, apertura y cierre nativos con un lock asíncrono. Una secuencia de operaciones no es atómica y la iteración por bloques libera el lock entre lecturas. Usa contextos separados para consumidores independientes en lugar de compartir una posición de archivo mutable.

## Crear un archivo de trabajo y eliminarlo

Este es un helper de tu aplicación, no una función incorporada por el framework. Guárdalo en `app/services/temporary_files.py`. Recibe el manager inyectado y usa un nombre aleatorio bajo `docs-stream-demo/work/`, un disco local privado y las operaciones públicas de Storage:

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

La ruta es relativa al disco; no crea un `Path` fuera de Storage. El `try` incluye la escritura y el uso del archivo. Si la escritura devuelve correctamente, el consumidor recibe un `IFile` normal; al salir, `delete()` elimina ese archivo y devuelve `False` si ya no existe. Si la escritura o el consumidor lanzan una excepción, se intenta la misma eliminación. Si `delete()` falla, su excepción también se propaga.

Puedes consumirlo desde un servicio o controlador:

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

Al devolver el resultado, primero se cierra el handle y después se elimina el archivo. No devuelvas ese `IFile` para usarlo más tarde: su contexto ya habrá terminado. Este patrón elimina la ruta lógica elegida por tu aplicación; la limpieza del staging corresponde al driver.

### Mantener el temporal durante una descarga HTTP

`StreamingResponse` consume sus bloques después de que la acción devuelve el objeto de respuesta. Por eso el contexto debe estar **dentro del generador de contenido**, no alrededor de la construcción de la respuesta en el controlador:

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

Guarda el controlador en `app/http/controllers/csv_export_controller.py` y añade esta ruta a `routes/api.py`:

```python
"""Register the temporary CSV response demonstration."""

from app.http.controllers.csv_export_controller import CsvExportController
from orionis.support.facades import Route


Route.get("/api/demo/storage/temporary-csv", [CsvExportController, "download"])
```

Con el servidor activo, ejecuta `curl http://127.0.0.1:8000/api/demo/storage/temporary-csv`. El cuerpo contiene `product,quantity` y `keyboard,4`, cada uno seguido de un salto de línea. El archivo de trabajo se elimina al terminar la entrega; el directorio puede permanecer. Los adaptadores HTTP cierran el iterador de la respuesta en su limpieza. Al cerrarse `content()`, sus contextos intentan cerrar la lectura y eliminar el archivo. No elimines el temporal justo después de `return StreamingResponse(...)`, ni abras un handle en un contexto que termine antes de transmitirlo.

Para este informe pequeño podrías producir las filas directamente en `StreamingResponse`; el archivo intermedio es útil cuando un consumidor necesita releer, buscar posiciones o comprobar el resultado antes de entregarlo.

## Excepciones, cancelación y limpieza

Distingue las garantías de cada operación:

- `AsyncStream` siempre intenta cerrar el handle después del callback de persistencia. Durante una salida excepcional, observa los fallos secundarios de limpieza y conserva el error original del bloque. Esto no implica rollback.
- Local, S3 y GCS cierran los lectores nativos en `finally`; Azure cierra el iterador del SDK cuando dispone de `close()`. Agota o cierra explícitamente el generador; usa `aclosing()` si sales antes del final.
- Storage espera el I/O nativo que posee antes de propagar la cancelación y liberar sus buffers. Cancelar no detiene forzosamente un hilo ni revierte una carga del SDK; una escritura puede completarse mientras se gestiona la cancelación. Configura timeouts finitos de SDK/red.
- El helper de aplicación anterior aún utiliza un `finally` normal para eliminar su archivo de trabajo. Un fallo de limpieza, cancelaciones repetidas de ese código o terminar abruptamente el proceso pueden dejar un archivo; diseña recuperación al reiniciar si la necesitas.

Mantén cada operación y su limpieza bajo el control de la misma tarea; espera su finalización antes de reutilizar/eliminar sus archivos. Si tu servicio necesita recuperación tras reinicios, conserva un registro de sus archivos de trabajo y aplica una política propia de limpieza de rutas que pertenezcan a ese servicio. Storage no les asigna un TTL ni proporciona un recolector automático.

Las excepciones de I/O o del SDK se propagan. La limpieza de streams nativos conserva una excepción de operación existente y observa los fallos secundarios mediante el [sistema de excepciones](/es/exceptions). El `delete()` independiente del helper aún puede fallar y requiere una política de aplicación. Ni la limpieza ni el helper hacen transaccionales varias operaciones.

## Vida útil del upload HTTP

`Request.form()` recibe los archivos a través del parser multipart. Su umbral de spool procede de `HTTPBodyLimits.memory_threshold`, configurado mediante `HTTP_UPLOAD_MEMORY_THRESHOLD` y con valor predeterminado de **256 KiB por archivo**. Crear directamente `orionis.http.payload.uploaded_file.UploadedFile(...)` utiliza un valor predeterminado distinto: **1 MiB**. Ninguno de esos umbrales es el tamaño máximo permitido de una carga.

El parser limita por separado los bytes recibidos, tamaño de cada parte y memoria multipart. Cuando escribir un archivo utiliza disco, su helper espera al hilo incluso ante cancelación antes de continuar con la limpieza. Si el parsing falla o se cancela, intenta cerrar las partes de archivo actuales y las ya acumuladas.

Una vez creado `FormData`, `Request.close()` cierra sus archivos mediante `FormData.close()`. El kernel lo ejecuta en `finally` después de la entrega de respuesta en los flujos ASGI y RSGI. El contexto síncrono `with form:` también los cierra al salir; no lo termines mientras otro consumidor necesite el upload.

El adaptador `Storage.uploaded(source)` referencia el mismo buffer: no prolonga su vida. `store()`, `storeAs()` y `copy()` lo mantienen abierto; `move()` guarda y después lo cierra. Persiste dentro de la petición y pasa a trabajos posteriores la ruta lógica del archivo guardado, no el objeto HTTP. Consulta [Request y payloads](/es/http/requests) y la [referencia del adaptador de uploads](/es/storage/streaming-and-uploads#upload-construction).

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

Usa un nombre único generado por la aplicación.

```python
from orionis.storage.contracts import IUploadedFile


async def save_review_copy(upload: IUploadedFile, filename: str):
    file = await upload.storeAs("review", filename, disk="local")
    return file.path()
```

## Comprobación opcional: verificar publicación y limpieza de streams

Guarda este comando completo como `app/console/commands/storage_context_demo_command.py` y ejecuta `uv run orionis storage:context-demo`. Usa solo discos local/memoria temporales propios y comprueba publicación tras un error, limpieza del staging fallido y reapertura lazy:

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
