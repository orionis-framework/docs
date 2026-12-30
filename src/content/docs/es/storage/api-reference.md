---
title: "Referencia técnica de Storage"
description: "Contratos, constructores, helpers y excepciones de Storage."
editUrl: true
lastUpdated: false
---

Esta referencia complementa los ejemplos de las guías; la aplicación utiliza normalmente la fachada `Storage` o `IStorageManager`, no el driver directamente.

## Superficie pública

La API de Storage incluye contratos, implementaciones de drivers, configuración y fachada, además de constructores y protocolos de contexto asíncrono. Los aliases de compatibilidad se enumeran al final de esta referencia.

| API | Referencia práctica |
| --- | --- |
| `Storage / IStorageManager / StorageManager` | [Fachada e inyección](/es/storage/manager-and-injection) |
| `Disk / IDisk; File / IFile; Directory / IDirectory; FileInfo; Visibility` | [Archivos y directorios](/es/storage/files-and-directories) |
| `AsyncStream / IStorageStream; UploadedFile / IUploadedFile` | [Streams y uploads](/es/storage/streaming-and-uploads) |
| `Filesystems; Disks; Local; Public; S3; Azure; GCS; DiskName` | [Configuración](/es/storage/configuration) |
| `LocalStorageDriver; MemoryStorageDriver; S3StorageDriver; AzureStorageDriver; GoogleStorageDriver` | [Drivers](/es/storage/disks-and-drivers) |

| Importar desde | Entradas públicas |
| --- | --- |
| `orionis.support.facades` | `Storage` |
| `orionis.storage` | `StorageManager`, `Disk`, `File`, `Directory`, `FileInfo`, `Visibility`, `AsyncStream`, `UploadedFile`, `LocalStorageDriver`, `MemoryStorageDriver`, `S3StorageDriver`, `AzureStorageDriver`, `GoogleStorageDriver` |
| `orionis.storage.contracts` | `IStorageManager`, `IStorageDriver`, `IDisk`, `IFile`, `IDirectory`, `IStorageStream`, `IUploadedFile` |
| `orionis.storage.exceptions` | `StorageException` y las excepciones específicas listadas más adelante. |

<a id="driver-contract"></a>

## IStorageDriver

Contrato de bajo nivel para integrar drivers. Cada método recibe una ruta relativa a la raíz y devuelve el resultado indicado en su firma; `File`, `Directory` y `Disk` ofrecen las referencias de aplicación y normalizan sus rutas. Los cinco drivers nativos implementan los métodos de contenido, metadatos y directorios siguientes. Sus `readStream` son generadores async y los defaults `_CHUNK_SIZE` de sus firmas equivalen a `65536`. `open()` devuelve concretamente `AsyncStream`, compatible con `IStorageStream`.

Las expresiones de ejemplo muestran el equivalente de alto nivel en un método async de la aplicación, con `from orionis.support.facades import Storage`. `chunks` representa un `AsyncIterable[bytes]` del ejemplo de streaming; `destination` es una ruta local controlada por la aplicación. Los casos completos están en las guías enlazadas.

<a id="driver-read"></a>

### read

```text
async read(path: str) -> bytes
```

Lee el contenido completo; devuelve bytes y puede lanzar StorageFileNotFoundException.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").read()`.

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

Produce bloques mediante un iterador async. No se espera el iterador con await. El tamaño lo aplica el driver; Azure utiliza los bloques del SDK.

Equivalente de aplicación: `Storage.disk().file("exports/data.bin").readStream(chunk_size=65536)`.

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

Escribe bytes o texto UTF-8, reemplazando contenido; retorna None en el driver, a diferencia de File.write, que devuelve IFile.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").write("Report ready")`.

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

Consume AsyncIterable[bytes] y guarda contenido. La memoria, el staging y la publicación dependen del driver.

Equivalente de aplicación: `await Storage.disk().file("exports/data.bin").writeStream(chunks)`.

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

Elimina un archivo y devuelve si existía. No elimina directorios recursivamente.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").delete()`.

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

Comprueba un archivo; no es una operación atómica con una lectura posterior.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").exists()`.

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

Copia entre dos rutas del mismo driver y devuelve None; la capa Disk devuelve IFile.

Equivalente de aplicación: `await Storage.disk().copy("reports/42.txt", "archive/42.txt")`.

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

Mueve dentro del mismo driver. En cloud puede implementar copia y borrado, sin transacción global.

Equivalente de aplicación: `await Storage.disk().move("reports/42.txt", "archive/42.txt")`.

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

Consulta tamaño en bytes; un archivo ausente puede producir StorageFileNotFoundException.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").size()`.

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

Obtiene o infiere MIME según el driver; puede ser None. No valida por sí mismo que el contenido sea seguro ni coincida con una extensión.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").mimeType()`.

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

Los cinco drivers nativos devuelven un `datetime` en la zona de `config/app.py`. El disco local usa la fecha del sistema de archivos, el de memoria usa la registrada al escribir y los drivers de S3, Azure y GCS convierten la fecha de modificación que informa el SDK. Si falta ese metadato en la nube, devuelven la hora actual de la aplicación.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").lastModified()`.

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

Crea un directorio y padres; en object storage puede escribir un marcador de prefijo.

Equivalente de aplicación: `await Storage.disk().directory("reports").create()`.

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

Elimina recursivamente y devuelve si existía. La ruta vacía representa la raíz.

Equivalente de aplicación: `await Storage.disk().directory("reports").delete()`.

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

Comprueba una ruta de directorio; en cloud puede deducirse de objetos bajo un prefijo.

Equivalente de aplicación: `await Storage.disk().directory("reports").exists()`.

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

Devuelve rutas de archivos ordenadas. recursive es keyword-only; el listado se materializa como una lista.

Equivalente de aplicación: `await Storage.disk().directory("reports").files()`.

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

Devuelve directorios ordenados, directos o recursivos, según recursive.

Equivalente de aplicación: `await Storage.disk().directory("reports").directories()`.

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

Construye la URL del archivo; no concede permisos. Sin URL disponible puede lanzar UnsupportedStorageOperationException.

Equivalente de aplicación: `await Storage.disk("public").file("images/logo.png").url()`.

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

Genera una URL firmada durante expires_in segundos. Local y Memory rechazan la operación; los SDK cloud necesitan capacidad de firma.

Equivalente de aplicación: `await Storage.disk("s3").file("reports/42.txt").temporaryUrl(300)`.

Usa un controlador de nube configurado para firmar enlaces de descarga.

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

Consulta public/private según el medio; en Azure el valor describe el contenedor.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").visibility()`.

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

Cambia visibilidad donde se soporte; Azure rechaza cambios por archivo. Puede lanzar UnsupportedStorageOperationException.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").setVisibility("private")`.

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

Copia a una ubicación física del servidor y devuelve Path. No genera una respuesta HTTP ni limita el destino a la raíz del disco.

Equivalente de aplicación: `await file.download(destination)`.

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

Calcula un digest hexadecimal con hashlib. Los algoritmos desconocidos y los de longitud variable, como SHAKE, generan `UnsupportedStorageOperationException`. El driver local comprueba primero el archivo de origen; el orden de fallos no es necesariamente idéntico entre adapters. Usa un digest de longitud fija como `sha256` o `sha512`. No equivale a `FileInfo.checksum` o `etag`.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").hash("sha256")`.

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

Devuelve un snapshot FileInfo. Sus checksums, ETag, timestamps y URL dependen del driver; consulta la tabla de metadatos de la guía de archivos.

Equivalente de aplicación: `await Storage.disk().file("reports/42.txt").info()`.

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

Devuelve un IStorageStream lazy y binario; úsalo con async with. No es una transacción ni un generador de archivos temporales públicos.

Equivalente de aplicación: `Storage.disk().file("reports/42.txt").open("rb")`.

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

### Rutas del sistema de archivos

`absolutePath(path: str) -> str` y `relativePath(path: str) -> str` son métodos concretos síncronos de `IStorageDriver`. Su implementación predeterminada genera `UnsupportedStorageOperationException`; `LocalStorageDriver` los implementa. El argumento opcional `base_path` habilita rutas relativas a la aplicación; el manager lo suministra automáticamente. [IFile](/es/storage/files-and-directories#file-filesystem-paths).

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

### Construcción de FileInfo y normalización del reloj

`FileInfo` es una dataclass inmutable, con slots y argumentos por nombre. Exige `path`, `size`, `lastModified` y `visibility`; `mimeType`, `createdAt`, `etag`, `checksum` y `url` tienen `None` como valor predeterminado. Construirla normaliza los instantes de modificación/creación a la zona de la aplicación, pero no consulta el archivo ni calcula checksums ausentes. Normalmente se obtiene con `await file.info()`; la guía de archivos describe todos los campos y sus diferencias por driver.

Un driver personalizado puede usar `modification_time(value: datetime | None) -> datetime`, de `orionis.storage.entities.file_info`, para normalizar metadatos del SDK. `None` utiliza el reloj actual de la aplicación: ese fallback no acredita un instante de modificación informado por el proveedor.

```python
from datetime import datetime, UTC
from orionis.storage.entities.file_info import modification_time

stamp = modification_time(datetime(2026, 3, 1, tzinfo=UTC))
print(stamp.isoformat())
```

## Constructores de drivers

No son servicios para inyectar sin configuración. El manager los construye desde el disco; estos constructores son útiles para extensiones y pruebas aisladas.

| Constructor | Argumentos |
| --- | --- |
| `LocalStorageDriver(root: Path, base_url: str \| None = None, *, base_path: Path \| None = None)` | Raíz física; URL opcional. La raíz relativa del manager se ancla a app.basePath. |
| `MemoryStorageDriver(base_url: str \| None = None)` | URL opcional; datos por instancia en RAM. |
| `S3StorageDriver(config: object)` | Entidad S3; campos en configuración. |
| `AzureStorageDriver(config: object)` | Entidad Azure; campos en configuración. |
| `GoogleStorageDriver(config: object)` | Entidad GCS; campos en configuración. |

<a id="provider"></a>

## StorageProvider

Provider nativo diferido, incluido en los core providers. `provides() -> list[type]` devuelve `[IStorageManager]`; `register() -> None` registra el singleton; `async boot() -> None` ejecuta `await StorageFacade.pin()`. Hereda el constructor de `ServiceProvider(app)`. No lo registres de nuevo para utilizar Storage.

En una prueba con una aplicación nueva, ejecuta el proveedor antes de resolver el servicio. Omite este paso en el arranque normal.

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

Es el classmethod que devuelve `IStorageManager` al mecanismo de fachadas. No selecciona un disco ni realiza E/S; utiliza `Storage.disk()` o la inyección para operaciones de aplicación.

```python
from orionis.support.facades import Storage
from orionis.storage.contracts import IStorageManager

assert Storage.getFacadeAccessor() is IStorageManager
```

<a id="exceptions"></a>

## Excepciones y errores

| Excepción | Cuándo aparece |
| --- | --- |
| `StorageException` | Base de las seis excepciones específicas de Storage. |
| `DiskNotFoundException` | Disco ausente en la configuración resuelta. |
| `DriverNotSupportedException` | Nombre de driver sin implementación nativa ni extend. |
| `MissingStorageDependencyException` | Importación de un SDK opcional no disponible; incluye comando de instalación. |
| `StoragePathException` | Ruta mal formada, ruta de archivo vacía o escape lógico de raíz. |
| `StorageFileNotFoundException` | Una operación necesita un archivo ausente. |
| `UnsupportedStorageOperationException` | Modo, visibilidad u operación que el backend no admite. |

No todas las excepciones de E/S se convierten a `StorageException`: también pueden propagarse errores de permisos/OS y errores de los SDK. Captura la condición que sabes manejar; no interpretes cualquier error cloud como «archivo ausente».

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

## Helpers de integración

No se necesitan en el uso habitual de la fachada. Viven en `orionis.storage.drivers.functions` y ayudan a implementar drivers. Los normalizadores públicos `normalize_path(path: str) -> str` y `normalize_file_path(path: str) -> str` se explican en la guía de archivos.

<a id="helper-import-driver-dependency"></a>

### import_driver_dependency

```text
import_driver_dependency(module: str, package: str, extra: str) -> ModuleType
```

Importa perezosamente el módulo; convierte ImportError en MissingStorageDependencyException con instrucciones.

Ejecuta esta comprobación en una aplicación que use el controlador S3.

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

Acepta rb, wb, ab, rb+, wb+, ab+; otros modos generan UnsupportedStorageOperationException.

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

Si destination es un directorio existente, agrega el nombre del archivo; crea padres y devuelve Path, sin exigir que sea absoluto ni crear el archivo de contenido.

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

Filtra claves bajo base, excluye marcadores terminados en / y ordena los archivos.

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

Deriva prefijos de directorio, elimina duplicados, filtra hijos directos si corresponde y ordena.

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

Los módulos conservan aliases de compatibilidad: `normalizePath`, `normalizeFilePath`, `importDriverDependency`, `assertBinaryMode`, `resolveDownloadTarget`, `filterFiles` y `deriveDirectories`. Apuntan a las funciones snake_case correspondientes; los ejemplos nuevos utilizan sus nombres canónicos.

`IStorageStream.chunks(size=65536, *, buffer_size=1048576)` retorna un iterador asíncrono de bytes. Consulta [iteración con buffer](/es/storage/streaming-and-uploads#stream-chunks) para validación, cierre y límites de lectura nativa.

## Lectores con buffer para extender drivers

Los helpers asíncronos de `orionis.storage.buffering` permiten construir drivers:

| Helper | Comportamiento |
| --- | --- |
| `read_chunks(opener, chunk_size, *, buffer_size=1048576)` | Iterador asíncrono de bytes sobre un handle binario síncrono; cierra el handle que posee. Los tamaños deben ser enteros positivos sin booleanos. |
| `iterate_chunks(opener)` | Iterador asíncrono de bytes sobre un iterador SDK síncrono; agrupa hasta 16 bloques dentro del presupuesto de lectura y cierra el iterador si expone `close()`. Conserva bloques vacíos. |
| `await spool_stream(stream, *, max_size)` | Consume bloques asíncronos en un `SpooledTemporaryFile`, rebobina y devuelve su handle binario. `max_size` debe ser entero positivo sin booleanos. El consumidor debe cerrar el resultado exitoso; los fallos cierran el spool. |

Estos helpers esperan las operaciones nativas activas antes de propagar la cancelación. Una escritura cloud aún requiere timeouts del SDK y una política de recuperación de aplicación.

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

<a id="verificar-el-contrato-de-bajo-nivel-aisladamente"></a>

## Comprobación opcional: Verificar el contrato de bajo nivel aisladamente

El código de aplicación normalmente utiliza las interfaces de archivo y directorio. Los métodos de un driver sirven para extensiones y pruebas aisladas: a diferencia de `File.write`, `driver.write` devuelve `None`; los listados del driver devuelven cadenas en lugar de referencias. Guarda este módulo completo como `app/console/commands/storage_driver_demo_command.py` en tu [aplicación existente](/es/storage#storage-demo) solo para esa comprobación opcional.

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

Salida esperada: `driver contract: local and memory: OK`. Todos los archivos, directorios y destinos de descarga pertenecen a este comando. Verifica contenido, metadatos, listados, handles y rechazo de firmas sin contactar servicios cloud. La comprobación de visibilidad admite diferencias de plataforma: los bits POSIX no constituyen una política portable de control de acceso en Windows.

Las firmas siguientes describen la interfaz de bajo nivel del driver. Las expresiones como `Storage.disk()` suponen una aplicación iniciada y un `await Storage.pin()` previo; `chunks` y `destination` son variables de referencia, no datos de preparación faltantes del módulo completo anterior. Las capacidades específicas se explican en [drivers](/es/storage/disks-and-drivers).
