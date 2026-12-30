---
title: "Transmitir contenido y guardar uploads"
description: "Lee y escribe por bloques, utiliza AsyncStream y persiste archivos multipart desde controladores y servicios."
editUrl: true
lastUpdated: false
---

Storage ofrece dos formas de procesar contenido progresivamente: iteradores de bloques con `readStream()`/`writeStream()` y un handle binario con `open()`. Para archivos recibidos por HTTP, `Storage.uploaded()` adapta el payload multipart y lo guarda mediante la misma API de archivos.

Usa el [contexto de la aplicación existente](/es/storage#storage-demo). Estas acciones seleccionan su disco `local` configurado; confirma que su raíz y permisos sean adecuados para informes privados y subidas antes de añadir las rutas. Los módulos no necesitan base de datos ni credenciales cloud. Importa la fachada desde `from orionis.support.facades import Storage`. Para configurar otro disco o inyectar el manager, consulta [configuración](/es/storage/configuration) y [manager e inyección](/es/storage/manager-and-injection).

<a id="stream-file-operations"></a>
## Elegir cómo procesar el contenido

| Operación de `IFile` | Resultado y uso |
| --- | --- |
| `async read() -> bytes` | Carga el archivo completo en memoria. |
| `async write(contents: bytes \| str, visibility: str \| None = None) -> IFile` | Reemplaza el contenido; los textos se codifican en UTF-8. Devuelve el mismo archivo. |
| `readStream(chunk_size: int = 65536) -> AsyncIterator[bytes]` | Devuelve un iterador; se consume con `async for`, sin `await` al construirlo. |
| `async writeStream(stream: AsyncIterable[bytes], visibility: str \| None = None) -> IFile` | Consume un productor asíncrono de bloques binarios y devuelve el mismo archivo cuando termina. |
| `open(mode: str = "rb") -> IStorageStream` | Construye un handle lazy; sus operaciones y su contexto son asíncronos. |

`visibility=None` delega en el backend: local conserva el comportamiento del sistema operativo, memory conserva la visibilidad existente o crea con `private`, S3/GCS utilizan su configuración remota y Azure no aplica visibilidad por blob. Los valores explícitos habituales son `"private"` y `"public"`; el soporte depende del [driver](/es/storage/disks-and-drivers).

### Generar un archivo y descargarlo desde un controlador

Guarda este controlador en `app/http/controllers/storage_stream_controller.py`. El generador entrega una fila cada vez; `writeStream()` espera cada escritura antes de solicitar la siguiente. La descarga entrega el iterador a `StreamingResponse`, sin reunir todos sus bloques en una lista.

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

Registra las acciones en un archivo de rutas cargado por la aplicación, por ejemplo `routes/api.py`:

```python
"""Register the two synthetic CSV demonstration actions."""

from app.http.controllers.storage_stream_controller import StorageStreamController
from orionis.support.facades import Route


Route.post("/api/demo/storage/stream-report", [StorageStreamController, "create"])
Route.get("/api/demo/storage/stream-report", [StorageStreamController, "download"])
```

Primero ejecuta `POST /api/demo/storage/stream-report`; después descarga con `GET /api/demo/storage/stream-report`. La comprobación `exists()` permite responder 404 antes de iniciar la transmisión, aunque otro proceso todavía podría eliminar el archivo entre ambas operaciones. Un error después de enviar las cabeceras no puede convertirse en una nueva respuesta JSON.

### Leer solo una parte y liberar el iterador

Usa un `chunk_size` entero positivo, sin booleanos; los drivers incluidos rechazan valores inválidos con `ValueError`. Si interrumpes una lectura antes de agotar el iterador, ciérralo explícitamente con `aclosing()`; `break` no sustituye el cierre.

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

Los iteradores nativos local, S3 y GCS liberan su handle en `finally`. Azure consume el iterador de bloques del SDK y lo cierra cuando expone `close()`; no añade un handle Storage seekable ni garantiza un cierre independiente del downloader. Memory recorre contenido ya conservado por el proceso.

### Transferir contenido entre dos discos

Guarda este comando nativo completo como `app/console/commands/storage_transfer_demo_command.py` y ejecuta `uv run orionis storage:transfer-demo`. Crea su propio origen y destino, sin configuración de aplicación ni archivos previos:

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

Solo copia contenido: no transfiere timestamps, ACL ni metadatos, no elimina el origen y no abre una transacción entre discos. `aclosing` cierra el lector incorporado aunque falle el destino. El disco de memoria ya contiene todos sus bytes; el ejemplo no implica memoria constante para todos los drivers.

## Referencia de AsyncStream

`open()` devuelve el contrato `IStorageStream`; las implementaciones nativas utilizan `AsyncStream`, exportado por `orionis.storage`. No hay que escribir `await file.open(...)`: entra con `async with file.open(...) as stream`.

<a id="stream-construction"></a>
### Construcción lazy

```text
AsyncStream(
    opener: Callable[[], BinaryIO],
    on_close: Callable[[BinaryIO], None] | None = None,
) -> None
```

Esta es la firma del constructor para adaptadores propios. Los drivers proporcionan ambas funciones; en el uso habitual obtienes el objeto mediante `file.open()`. Construirlo no abre el handle. La primera operación o `__aenter__()` ejecuta `opener` en un hilo y conserva el handle para las operaciones siguientes. `on_close`, si existe, es una función síncrona que también se ejecuta en un hilo.

```python
from io import BytesIO
from orionis.storage import AsyncStream


async def preview_buffer():
    async with AsyncStream(lambda: BytesIO(b"orders")) as stream:
        return await stream.read(3)
```

<a id="stream-chunks"></a>

### Recorrer un handle binario en bloques con buffer

`IStorageStream` y `AsyncStream` exponen `chunks(size: int = 65536, *, buffer_size: int = 1048576) -> AsyncIterator[bytes]`. Ambos tamaños deben ser enteros positivos sin booleanos; un valor inválido produce `ValueError`. El método comienza en la posición actual del handle y entrega bloques hasta EOF:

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

El contexto asíncrono exterior administra el handle y lo cierra al salir antes de tiempo o ante errores. No intercales la iteración con `seek()`, `write()` u otras lecturas del mismo handle. Las implementaciones personalizadas de `IStorageStream` heredan un lector compatible; `AsyncStream` también agrupa lecturas nativas dentro del presupuesto de buffer. El bloque final puede ser menor que `size`.

`readStream()` de local, S3 y GCS lee primero un bloque lógico y después agrupa lecturas dentro de **1 MiB**, o al menos un bloque solicitado si es mayor. Azure agrupa hasta **16 bloques del SDK**, deteniéndose al llegar a 1 MiB; un solo bloque del SDK puede superar ese límite. Ningún productor sigue leyendo mientras el consumidor está pausado. La cancelación espera la operación nativa actual antes de cerrar el handle o iterador que permita cierre. Define timeouts finitos de SDK/red y utiliza `aclosing()` al abandonar un iterador de driver antes de agotarlo.

Estos límites de lectura no restringen el tamaño de objetos ya cargados en memoria ni el comportamiento de archivos temporales de `open()` en la nube. Ten en cuenta las [semánticas de cada driver](/es/storage/disks-and-drivers) al elegir entre `open()` y `readStream()`.

<a id="stream-read"></a>
### read(size: int = -1) -> bytes

`await stream.read(size)` lee desde la posición actual. `-1` consume hasta EOF; devuelve `b""` cuando no quedan datos. A diferencia de `UploadedFile.read()`, no rebobina automáticamente.

```python
from orionis.storage.contracts import IStorageStream


async def read_header(stream: IStorageStream):
    return await stream.read(size=80)
```

<a id="stream-write"></a>
### write(data: bytes) -> int

`await stream.write(data)` escribe bytes y devuelve el número escrito por el handle subyacente. No codifica textos: usa `text.encode("utf-8")`. No equivale a publicar un objeto remoto; memory y cloud guardan su buffer al cerrar.

```python
from orionis.storage.contracts import IStorageStream


async def write_header(stream: IStorageStream):
    return await stream.write(b"id,total\n")
```

<a id="stream-seek"></a>
### seek(offset: int, whence: int = 0) -> int

`await stream.seek(offset, whence)` devuelve la posición absoluta resultante. `whence=0` toma como origen el principio, `1` la posición actual y `2` el final. Los desplazamientos deben ser válidos para el handle binario. No existen métodos públicos `tell`, `truncate` ni `flush` en este contrato.

```python
from orionis.storage.contracts import IStorageStream


async def rewind(stream: IStorageStream):
    await stream.seek(0)
    return await stream.read(8)
```

<a id="stream-close"></a>
### close() -> None

`await stream.close()` separa el handle del objeto, ejecuta `on_close` y después cierra el handle. Cerrar un stream aún no abierto o cerrarlo dos veces seguidas no hace nada. Si vuelves a leer/escribir después, la apertura lazy puede crear otro handle: no reutilices un stream cerrado como si tuviera un estado terminal, especialmente con `wb`, que volvería a truncar el archivo local.

El handle se cierra en `finally`, incluso si falla el callback de persistencia. Un fallo de callback o cierre se propaga cuando no existe un error anterior. Durante una salida excepcional del contexto, los fallos de limpieza se observan mediante el sistema de fallos y se conserva la excepción original del bloque. Es limpieza de recursos, no rollback: los callbacks de cloud y memory aún pueden publicar bytes. Consulta [contextos, errores y cancelación](/es/storage/temporary-files-and-contexts).

```python
from orionis.storage.contracts import IStorageStream


async def read_and_close(stream: IStorageStream):
    try:
        return await stream.read(16)
    finally:
        await stream.close()
```

<a id="stream-context"></a>
### Contexto asíncrono

Las firmas son `async __aenter__() -> IStorageStream` y `async __aexit__(exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None`. La entrada abre el handle; la salida llama a `close()` también cuando el bloque lanza una excepción. No suprime la excepción del bloque y no utiliza sus argumentos para descartar las escrituras.

Este servicio utiliza `write`, las tres referencias de `seek`, `read` y cierre automático. Debe invocarse desde una acción o servicio async de la aplicación:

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

### Modos binarios

| Modo | Contenido inicial y posición | Uso |
| --- | --- | --- |
| `rb` | Archivo existente; posición inicial 0. | Lectura. |
| `wb` | Contenido vacío; posición inicial 0. | Reemplazar o crear. |
| `ab` | Contenido existente si lo hay; posición inicial al final. | Añadir o crear. |
| `rb+` | Archivo existente; posición inicial 0. | Leer y modificar. |
| `wb+` | Contenido vacío; posición inicial 0. | Crear/reemplazar y leer el resultado. |
| `ab+` | Contenido existente si lo hay; posición inicial al final. | Añadir y leer tras un `seek`. |

Los modos de texto, `r+b`, `w+b`, `a+b`, `x` y otros valores no incluidos en la tabla generan `UnsupportedStorageOperationException`. Usa `rb+`, `wb+` y `ab+` con ese orden exacto.

Local abre el archivo real; memory y cloud envuelven sus buffers para aplicar los mismos permisos del modo binario. `rb` rechaza escrituras, `wb`/`ab` rechazan lecturas y los modos `+` permiten ambas. En append, cada escritura se fuerza al final incluso después de un seek; una operación no permitida genera `io.UnsupportedOperation`. La publicación remota aún carga todo el buffer escribible al cerrar.

## Persistir archivos recibidos por HTTP

Hay dos tipos con el mismo nombre:

- `orionis.http.payload.uploaded_file.UploadedFile`: payload multipart con metadatos y operaciones síncronas sobre su buffer.
- `orionis.storage.UploadedFile`: adaptador async que referencia ese payload y lo persiste en un disco.

<a id="upload-construction"></a>
### Obtener el adaptador con Storage.uploaded()

La firma del manager es `uploaded(source: IHttpUploadedFile) -> IUploadedFile`. El constructor concreto es `UploadedFile(source: IHttpUploadedFile, manager: IStorageManager) -> None`. Utiliza `Storage.uploaded(source)` para asociarlo al manager configurado; no copia ni guarda el contenido al construirlo y no cambia quién es dueño del buffer HTTP.

El siguiente controlador recibe un campo multipart llamado `document`. Rechaza archivos vacíos o mayores de 2 MiB antes de persistir y conserva solo una ruta lógica en la respuesta:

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

Guarda el controlador como `app/http/controllers/storage_upload_controller.py`. Acepta exactamente un valor multipart llamado `document`, exige de **1 byte a 2 MiB**, comprueba `.txt`, decodifica UTF-8 y rechaza bytes NUL. Admite cualquier MIME declarado: el encabezado del cliente no valida el contenido. Lee como máximo 2 MiB para validar y después guarda mediante el productor de chunks del upload, que vuelve al inicio.

Añade esta ruta a `routes/api.py`:

```python
"""Register the multipart text-upload demonstration endpoint."""

from app.http.controllers.storage_upload_controller import StorageUploadController
from orionis.support.facades import Route


Route.post("/api/demo/storage/uploads", [StorageUploadController, "store"])
```

Para una comprobación opcional de la subida, crea un archivo local propio de forma exclusiva; si el nombre ya está en uso, elige otro y adapta la petición. Usa el servidor y el origen de la aplicación que ya están en ejecución:

```shell
uv run python -c "from pathlib import Path; stream = Path('demo-upload.txt').open('xb'); stream.write(b'Orionis\n'); stream.close()"
```

Desde otra terminal en ese proyecto ejecuta:

```shell
curl -X POST http://127.0.0.1:8000/api/demo/storage/stream-report
curl http://127.0.0.1:8000/api/demo/storage/stream-report
curl -F "document=@demo-upload.txt;type=text/plain" http://127.0.0.1:8000/api/demo/storage/uploads
```

La primera respuesta informa un CSV de 38 bytes en `docs-stream-demo/reports/stock.csv`; GET devuelve `product,quantity`, `keyboard,4` y `monitor,2` en líneas separadas. El upload responde **201** con `disk="local"`, una ruta como `docs-stream-demo/uploads/<40 caracteres hex>.txt`, el nombre de presentación y `bytes=8`. Cada upload obtiene un nombre nuevo; crear el reporte reemplaza únicamente el archivo de esta demostración. La categoría del archivo de rutas no añade `/api`; aquí se escribe explícitamente en las rutas.

Archivo ausente, texto en lugar de archivo, valores `document` repetidos, archivo vacío/demasiado grande, otra extensión, UTF-8 inválido o bytes NUL producen **422** sin guardar ese upload. El controlador se ejecuta después del parser: un multipart inválido puede fallar antes y los límites de cuerpo/parte pueden producir **413**. En `config/http.py`, `HTTP_MAX_BODY_SIZE` parte de 16 MiB incluyendo framing, `HTTP_MAX_PART_SIZE` de 10 MiB y `HTTP_UPLOAD_MEMORY_THRESHOLD` de 256 KiB por archivo. El umbral controla el spool, no el tamaño aceptado; dimensiona también la concurrencia. Consulta [límites HTTP](/es/http/requests) y [configuración](/es/storage/configuration).

`source` es el payload HTTP original y funciona con las reglas de archivo/imagen de [schemas](/es/validation). No entregues el adaptador Storage a reglas que esperan `read()` síncrono, `filename` y `size` entero. La comprobación UTF-8 define el formato de texto de este ejemplo; no valida PDF, imágenes ni ejecutables. Una acción real debe autorizar al usuario y validar el formato que admita.

### Metadatos y nombre de almacenamiento

<a id="upload-originalname"></a>
`originalName() -> str` devuelve el nombre del cliente, sanitizado por HTTP: se eliminan componentes de ruta, caracteres prohibidos y puntos iniciales. Un nombre vacío se sustituye por `"upload"`. Consérvalo como metadato de presentación si tu aplicación lo necesita.

<a id="upload-extension"></a>
`extension() -> str` devuelve el sufijo en minúsculas con el punto (`".pdf"`) o `""` si no hay extensión.

<a id="upload-size"></a>
`size() -> int` devuelve los bytes del payload; no es una consulta al archivo de destino.

<a id="upload-mimetype"></a>
`mimeType() -> str | None` devuelve el `Content-Type` declarado por el cliente; puede faltar.

<a id="upload-hashname"></a>
`hashName() -> str` genera `secrets.token_hex(20) + extension()`: 40 caracteres hexadecimales más el sufijo. Se calcula una vez por adaptador. Adaptar nuevamente el mismo payload crea otro adaptador con un nombre aleatorio independiente. No reserva la ruta ni garantiza una escritura exclusiva.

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

`await upload.read()` ejecuta el `read()` del payload HTTP en un hilo. Ese payload rebobina y devuelve **todo** el archivo, incluso si antes se había leído una parte. Úsalo cuando el contenido sea suficientemente pequeño; para persistir no necesitas materializarlo antes.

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

`await upload.store(...)` utiliza `hashName()`. `directory=""` escribe en la raíz lógica; `disk=None` selecciona el disco predeterminado. Devuelve un `IFile`, no una ruta ni un booleano. Puedes obtener su ruta con `stored.path()` y continuar con su [API](/es/storage/api-reference). El controlador anterior muestra su uso con disco y visibilidad explícitos.

```python
from orionis.storage.contracts import IUploadedFile


async def save_upload(upload: IUploadedFile):
    stored = await upload.store("inbox", disk="local", visibility="private")
    return stored.path()
```

<a id="upload-storeas"></a>
### storeAs(directory: str, name: str, disk: str | None = None, visibility: str | None = None) -> IFile

Usa un nombre determinado por tu aplicación, por ejemplo para reemplazar un documento identificado. `directory` y `name` son obligatorios, aunque el directorio puede ser `""`. Un nombre vacío, un segmento punto (`.`/`..`) o que contenga `/` o `\\` genera `StoragePathException`; la ruta resultante también pasa por la validación de Storage. Los directorios pertenecen a `directory`, no a `name`.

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

Este ejemplo presupone que ya validaste el contenido como PDF y autorizaste reemplazar ese documento. `storeAs()` no convierte el formato ni impide sobrescribir un destino existente.

<a id="upload-copy"></a>
### copy(directory: str, name: str | None = None, disk: str | None = None) -> IFile

Persiste otra copia y conserva abierto el payload. `name=None` o `name=""` utiliza `hashName()`. No acepta un argumento `visibility`; para indicarlo utiliza `store()` o `storeAs()`.

```python
from orionis.storage.contracts import IUploadedFile


async def copy_upload(upload: IUploadedFile):
    backup = await upload.copy("backups", disk="local")
    return backup.path()
```

<a id="upload-move"></a>
### move(directory: str, name: str | None = None, disk: str | None = None) -> IFile

Primero ejecuta `storeAs()` y, únicamente si termina correctamente, cierra el payload en un hilo. Es una persistencia seguida de cierre del buffer; no renombra un archivo local de origen. Si falla el guardado, no llega a cerrar el origen. Si falla el cierre, la escritura ya puede haberse completado y la excepción se propaga. No acepta `visibility`.

El siguiente servicio conserva primero una copia de recepción y después guarda una segunda copia cerrando el origen. Ambos nombres explícitos son conocidos por la aplicación:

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

Después de `move()`, no vuelvas a leer o guardar ese payload, incluso desde otro adaptador creado con el mismo origen. Las copias persistidas continúan disponibles. Las dos escrituras del ejemplo son independientes; si falla la segunda, la primera permanece.

### La misma operación mediante inyección

El contenedor proporciona `IStorageManager`. Este servicio usa el mismo manager que la fachada; no necesita construirlo ni configurar un provider adicional:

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

Puedes inyectar `DocumentStorage` en el constructor o la acción de un controlador. Para el flujo completo del contenedor, consulta [manager e inyección](/es/storage/manager-and-injection).

<a id="stream-driver-behavior"></a>
## Memoria, publicación y errores

`writeStream()` del adaptador consume `source.chunks()` en bloques de 64 KiB, avanzando el iterador síncrono en un hilo. El origen ya fue recibido y almacenado en un buffer por el parser: guardar el upload no transmite directamente los bytes del socket a la nube.

| Backend | Lectura con `readStream()` | Escritura con `writeStream()` y uso de `open()` |
| --- | --- | --- |
| Local | Lecturas del archivo por bloques; cierre en `finally`. | `writeStream()` prepara un `.tmp` y reemplaza al terminar. `open()` utiliza directamente el destino. |
| Memory | Fragmenta un `bytes` ya almacenado. | Acumula todos los bloques; `open()` usa `BytesIO` y persiste al cerrar. |
| S3 | Lee el `Body` remoto por bloques. | Spool completo antes de `upload_fileobj`; `open()` descarga para lectura/append y vuelve a cargar al cerrar modos de escritura. |
| Azure | Valida `chunk_size`, pero entrega bloques del tamaño elegido por el SDK. | Spool completo antes de `upload_blob(overwrite=True)`; `open()` también usa un spool completo. |
| GCS | Lee con el handle de `blob.open("rb")`. | Spool completo antes de `upload_from_file`; `open()` también usa un spool completo. |

Los buffers cloud pasan a disco al superar 8 MiB; no es un límite máximo del archivo ni una garantía de memoria constante para todo el proceso/SDK. Para vida útil, cancelación y limpieza, continúa con [archivos temporales y contextos](/es/storage/temporary-files-and-contexts).

Una ruta inválida genera `StoragePathException`; un disco desconocido, `DiskNotFoundException`; abrir en un modo no soportado, `UnsupportedStorageOperationException`. Un archivo ausente puede generar `StorageFileNotFoundException` al empezar a leer, no al construir el iterador/handle. Los SDK opcionales pueden generar `MissingStorageDependencyException`; otros errores de sistema operativo, SDK, red, productores o buffers cerrados se propagan. El adaptador no los convierte en `False` ni coordina rollback con la base de datos.

`store()`, `storeAs()` y `copy()` conservan abierto el origen. El kernel HTTP cierra los uploads al finalizar la entrega de la respuesta; no conserves el payload para una tarea desligada de la petición. Guarda el archivo antes y entrega a esa tarea su disco y ruta lógica. Consulta [Request y payloads](/es/http/requests) para el parsing y [archivos temporales y contextos](/es/storage/temporary-files-and-contexts) para el ciclo de vida completo.
