---
title: "Guardar archivos y recorrer directorios"
description: "Usar referencias de los discos de la aplicación para rutas, lecturas, escrituras, movimiento, metadatos, visibilidad y listados, con una comprobación aislada opcional."
editUrl: true
lastUpdated: false
---

Un disco define una raíz de almacenamiento y un driver; una referencia de archivo o directorio identifica una ubicación lógica dentro de ese disco. La API separa construir referencias de realizar I/O. Usa el [contexto de la aplicación existente](/es/storage#storage-demo) y su disco configurado. El comando del final es una comprobación aislada opcional; guárdalo como `app/console/commands/storage_files_demo_command.py` solo si deseas ejecutarla.

## Referencias y rutas

| Objeto | Responsabilidad | Contrato |
| --- | --- | --- |
| `Disk` | Backend nombrado y fábricas de archivos/directorios. | `IDisk` |
| `File` | Operaciones sobre una ruta de archivo normalizada y no vacía. | `IFile` |
| `Directory` | Operaciones sobre un directorio o la raíz del disco. | `IDirectory` |

Los contratos se exponen desde `orionis.storage.contracts`. Crear una referencia no crea ni comprueba su destino. La referencia conserva su ruta y driver; no almacena en caché el contenido ni los metadatos.

<a id="path-normalization"></a>

### Normalización de rutas

`normalize_path(path: str) -> str` y `normalize_file_path(path: str) -> str`, disponibles en `orionis.storage.paths`, implementan las reglas aplicadas por las fábricas:

- Convierten las barras invertidas en `/` y eliminan separadores iniciales, finales y repetidos.
- Eliminan segmentos `.` y resuelven los segmentos `..` internos.
- Rechazan ascensos por encima de la raíz, bytes nulos y `:` en cualquier segmento mediante `StoragePathException`.
- Devuelven `""` para la raíz; el normalizador de archivos también rechaza ese resultado.

| Entrada | Ruta canónica / resultado |
| --- | --- |
| `"/reports//annual.txt/"` | `"reports/annual.txt"` |
| `r"reports\drafts\..\annual.txt"` | `"reports/annual.txt"` |
| `"reports/.."` | Raíz de directorio `""`; inválida para un archivo. |
| `"../annual.txt"`, `"reports/a:stream"` | `StoragePathException` |

Una barra inicial significa la **raíz del disco de Storage**, no la raíz del sistema operativo. Las rutas son claves lógicas, no URLs, nombres de disco ni rutas absolutas del servidor.

```python
from orionis.support.facades import Storage


class ReportReferences:
    """Inspect normalized references without creating their targets."""

    async def inspect(self) -> dict[str, object]:
        """Inspect the stored report or its normalized reference.

        Returns
        -------
        dict[str, object]
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        disk = Storage.disk("local")
        report = disk.file("reports\\drafts\\..\\annual.txt")
        folder = disk.directory("/reports//")
        return {
            "file": report.path(),
            "directory": folder.path(),
            "exists": await report.exists(),
        }
```

La normalización en sí es léxica. El driver local nativo también resuelve el destino bajo su raíz dentro de las operaciones del sistema de archivos y rechaza escapes por enlaces simbólicos o junctions de Windows. Los listados recursivos no entran en junctions ni siguen symlinks a directorios. La entrada del enlace puede aparecer como referencia de archivo en un listado recursivo; eso no garantiza que sea un archivo regular legible. Esto no sustituye autorización ni protege por sí solo frente a un proceso hostil que modifique concurrentemente el sistema de archivos: mantén la raíz y sus enlaces bajo control de la aplicación.

```python
from orionis.storage.paths import normalize_path, normalize_file_path

assert normalize_path("/reports//") == "reports"
assert normalize_file_path("reports/./a.csv") == "reports/a.csv"
```

## Referencia de Disk

<a id="disk-construction"></a>

### Construcción y resolución

El constructor de la implementación es `Disk(name: str, driver: IStorageDriver) -> None` y conserva ambos argumentos. El código de aplicación normalmente utiliza `Storage.disk(name)` en lugar de construir drivers.

Todos los parámetros de ruta siguientes son cadenas. Una ruta lógica inválida produce `StoragePathException`. Los errores nativos del sistema de archivos y del SDK pueden propagarse: las operaciones no convierten cualquier fallo en `False`.

<a id="disk-name"></a>

### `name() -> str`

Devuelve el nombre configurado del disco sin I/O. Ejemplo: `disk_name = Storage.disk("local").name()`.

```python
from orionis.storage.contracts import IDisk


def disk_label(disk: IDisk):
    return disk.name()
```

<a id="disk-file"></a>

### `file(path: str) -> IFile`

Crea una referencia de archivo normalizada. La ruta es obligatoria y no puede resolverse a la raíz. Ejemplo: `report = disk.file("reports/annual.txt")`. La ausencia del archivo no genera un error por el mero hecho de construir esta referencia.

```python
from orionis.storage.contracts import IDisk


def report_path(disk: IDisk):
    return disk.file("reports/42.csv").path()
```

<a id="disk-directory"></a>

### `directory(path: str = "") -> IDirectory`

Crea una referencia de directorio; omite la ruta para representar la raíz. Ejemplos: `reports = disk.directory("reports")` y `root = disk.directory()`. Ninguna llamada crea directorios.

```python
from orionis.storage.contracts import IDisk


def report_folder(disk: IDisk):
    return disk.directory("reports").path()
```

<a id="disk-put"></a>

### `async put(path: str, contents: bytes | str, visibility: str | None = None) -> IFile`

Crea o reemplaza contenido mediante `file(path).write(contents, visibility)` y devuelve la referencia escrita. Las cadenas se codifican en UTF-8; `None` delega la visibilidad al backend. Ejemplo: `report = await disk.put("reports/annual.txt", "Annual report", "private")`.

```python
from orionis.storage.contracts import IDisk


async def write_export(disk: IDisk):
    report = await disk.put("reports/42.csv", "id,total\n42,80\n")
    return report.path()
```

<a id="disk-exists"></a>

### `async exists(path: str) -> bool`

Comprueba un **archivo** y devuelve `False` si está ausente. Ejemplo: `available = await disk.exists("reports/annual.txt")`. Para directorios utiliza su método `exists()`.

```python
from orionis.storage.contracts import IDisk


async def report_ready(disk: IDisk):
    return await disk.exists("reports/42.csv")
```

<a id="disk-delete"></a>

### `async delete(path: str) -> bool`

Elimina un archivo: `True` si se retiró y `False` si estaba ausente. Ejemplo: `removed = await disk.delete("reports/obsolete.txt")`. No elimina directorios recursivamente.

```python
from orionis.storage.contracts import IDisk


async def drop_preview(disk: IDisk):
    return await disk.delete("previews/42.csv")
```

<a id="disk-copy"></a>

### `async copy(source: str, target: str) -> IFile`

Copia dentro del mismo disco y devuelve la referencia de destino, conservando el origen. Ejemplo: `backup = await disk.copy("reports/annual.txt", "backups/annual.txt")`. Un origen ausente produce `StorageFileNotFoundException`; ambas rutas se normalizan.

```python
from orionis.storage.contracts import IDisk


async def snapshot_report(disk: IDisk):
    saved = await disk.copy("reports/42.csv", "snapshots/42.csv")
    return saved.path()
```

<a id="disk-move"></a>

### `async move(source: str, target: str) -> IFile`

Mueve dentro del mismo disco y devuelve la nueva referencia. Ejemplo: `archived = await disk.move("reports/annual.txt", "archive/annual.txt")`. Un origen ausente produce `StorageFileNotFoundException`. La atomicidad y conservación de metadatos dependen del driver; consulta [reubicación](#file-copyto).

```python
from orionis.support.facades import Storage


class ReportArchive:
    """Copy and move application-owned reports on one disk."""

    async def archive(self, report_id: int) -> dict[str, str]:
        """Copy the report and move its original into the archive.

        Parameters
        ----------
        report_id : int
        Identifier of the report already authorized by the application.

        Returns
        -------
        dict[str, str]
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        disk = Storage.disk("local")
        source = f"reports/{report_id}.txt"
        backup = await disk.copy(source, f"backups/{report_id}.txt")
        archived = await disk.move(source, f"archive/{report_id}.txt")
        return {"backup": backup.path(), "archive": archived.path()}

    async def removeBackup(self, report_id: int) -> bool:
        """Remove the backup matching the supplied report identifier.

        Parameters
        ----------
        report_id : int
        Identifier of the report already authorized by the application.

        Returns
        -------
        bool
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        return await Storage.disk("local").delete(f"backups/{report_id}.txt")
```

## Contenido de File

<a id="file-construction"></a>

### Construcción

`File(driver: IStorageDriver, path: str) -> None` normaliza su ruta inmediatamente. Obtenlo mediante `Storage.disk().file(path)` o conserva el `IFile` que devuelve `put()`.

<a id="file-path"></a>

### `path() -> str`

Devuelve la clave relativa canónica sin I/O. Ejemplo: `key = report.path()`. Guarda el nombre del disco junto a esa clave si necesitas resolverlo después en un disco concreto.

```python
from orionis.storage.contracts import IFile


def report_key(report: IFile):
    return report.path()
```

<a id="file-filesystem-paths"></a>

### `absolutePath() -> str` y `relativePath() -> str`

Estos métodos síncronos exponen ubicaciones del sistema de archivos en el driver local, incluidos los discos configurados `local` y `public`. No crean el archivo referenciado ni exigen que exista. `absolutePath()` devuelve una ruta absoluta con los separadores del sistema operativo. `relativePath()` devuelve una ruta desde `app.basePath` con separadores `/`; `path()` siempre conserva la clave relativa al disco.

```python
from orionis.support.facades import Storage


async def report_locations(report_id: int) -> dict[str, str]:
    """Resolve logical, absolute and application-relative report paths.

    Parameters
    ----------
    report_id : int
    Identifier of the report already authorized by the application.

    Returns
    -------
    dict[str, str]
    Result of the operation on the application-owned report.
    """
    await Storage.pin()
    file = Storage.disk("local").file(f"reports/{report_id}.csv")
    return {
        "key": file.path(),
        "absolute": file.absolutePath(),
        "application_relative": file.relativePath(),
    }
```

Si la raíz del disco es `<aplicación>/storage/app`, el resultado relativo del reporte 42 es `storage/app/reports/42.csv`. Una raíz externa a la aplicación puede producir segmentos `..`; ubicaciones en distintas unidades de Windows generan `StoragePathException`. La resolución local rechaza rutas o enlaces simbólicos que escapen de la raíz del disco.

Memory, S3, Azure y GCS producen `UnsupportedStorageOperationException` con ambos métodos: una clave de objeto o URL no es una ruta de archivo local. Si construyes `LocalStorageDriver` directamente, pasa `base_path=Path(...)` para habilitar `relativePath()`; el manager suministra `app.basePath` automáticamente. Usa estas rutas en integraciones locales de confianza y guarda el disco junto con `path()` para referencias portables.

<a id="file-read"></a>

### `async read() -> bytes`

Lee el contenido completo en memoria. Ejemplo: `contents = await report.read()`; decodifica el texto explícitamente con `contents.decode("utf-8")`. Un archivo ausente produce `StorageFileNotFoundException`.

```python
from orionis.storage.contracts import IFile


async def csv_text(report: IFile):
    return (await report.read()).decode("utf-8")
```

<a id="file-write"></a>

### `async write(contents: bytes | str, visibility: str | None = None) -> IFile`

Crea o reemplaza el contenido y devuelve la **misma** referencia. Ejemplo: `await report.write("Updated report", visibility="private")`. Local crea los directorios padre necesarios; los object stores aceptan claves anidadas. Reemplaza, no añade al final. `None` no garantiza visibilidad privada ni conservación de permisos anteriores en todos los backends.

```python
from orionis.support.facades import Storage


class ReportText:
    """Replace the contents of an application-owned text report."""

    async def replace(self, report_id: int, contents: str) -> str:
        """Replace and reread the report's UTF-8 content.

        Parameters
        ----------
        report_id : int
        Identifier of the report already authorized by the application.
        contents : str
        Trusted report text to encode as UTF-8.

        Returns
        -------
        str
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        report = Storage.disk("local").file(f"reports/{report_id}.txt")
        await report.write(contents, visibility="private")
        return (await report.read()).decode("utf-8")
```

<a id="file-readstream"></a>

### `readStream(chunk_size: int = 65536) -> AsyncIterator[bytes]`

Consume el resultado con `async for`, sin esperar la fábrica con `await`. Ejemplo: `async for chunk in report.readStream(131072): ...`. El error de archivo ausente puede producirse durante la iteración. Utiliza un tamaño positivo: los valores cero/negativos no tienen validación común ni comportamiento uniforme entre drivers.

```python
from orionis.storage.contracts import IFile


async def first_bytes(report: IFile):
    from contextlib import aclosing
    async with aclosing(report.readStream(chunk_size=256)) as chunks:
        return await anext(chunks, b"")
```

<a id="file-writestream"></a>

### `async writeStream(stream: AsyncIterable[bytes], visibility: str | None = None) -> IFile`

Consume chunks de bytes asíncronos, reemplaza el contenido y devuelve la misma referencia. Ejemplo: `await target.writeStream(source.readStream(), visibility="private")`. Transfiere contenido, no la visibilidad ni los metadatos del origen. Memoria acumula los chunks; local utiliza un archivo intermedio; los drivers cloud pueden utilizar un spool antes de subirlos.

```python
from orionis.support.facades import Storage


class ReportTransfer:
    """Transfer report contents between explicitly selected disks."""

    async def copyContents(self, source_disk: str, target_disk: str) -> str:
        """Write the source report's chunks to the selected target disk.

        Parameters
        ----------
        source_disk : str
        Configured disk containing the source report.
        target_disk : str
        Configured disk receiving the copied contents.

        Returns
        -------
        str
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        source = Storage.disk(source_disk).file("reports/annual.csv")
        target = Storage.disk(target_disk).file("imports/annual.csv")
        await target.writeStream(source.readStream(), visibility="private")
        return target.path()
```

Pasa nombres de discos configurados y claves de origen/destino diferentes. No existe una transacción que abarque ambos discos. Consulta [streams y uploads](/es/storage/streaming-and-uploads) para buffering y transferencias grandes.

<a id="file-open"></a>

### `open(mode: str = "rb") -> IStorageStream`

Devuelve un stream binario de apertura diferida: utiliza `async with`, sin esperar `open()` con `await`. Los modos son `rb`, `wb`, `ab`, `rb+`, `wb+` y `ab+`; los modos de texto producen `UnsupportedStorageOperationException`. Un destino de lectura ausente produce `StorageFileNotFoundException` al entrar en el contexto. Los modos de escritura crean/reemplazan datos; los de append conservan el prefijo existente.

```python
from orionis.support.facades import Storage


class AuditLog:
    """Append application messages to an owned log file."""

    async def append(self, message: str) -> None:
        """Append one UTF-8 message to the application log.

        Parameters
        ----------
        message : str
        Application message to append.

        Returns
        -------
        None
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        log = Storage.disk("local").file("logs/business.log")
        async with log.open("ab") as stream:
            await stream.write((message + "\n").encode("utf-8"))
```

La [guía de streams](/es/storage/streaming-and-uploads) explica los cursores, el flush y las diferencias entre backends.

<a id="file-exists"></a>

### `async exists() -> bool`

Comprueba el estado almacenado actual. Ejemplo: `available = await report.exists()`. La ausencia devuelve `False`; los errores de permisos/conectividad no significan ausencia. Otra operación puede eliminar el archivo después de comprobarlo.

```python
from orionis.storage.contracts import IFile


async def download_available(report: IFile):
    return await report.exists()
```

<a id="file-delete"></a>

### `async delete() -> bool`

Elimina el archivo e indica si existía. Ejemplo: `removed = await report.delete()`. Una segunda eliminación normalmente devuelve `False`. La referencia conserva su ruta; una escritura posterior puede crear de nuevo ese destino.

```python
from orionis.storage.exceptions import StorageFileNotFoundException
from orionis.support.facades import Storage


class StoredReportReader:
    """Read or remove one application-owned report."""

    async def readIfAvailable(self, report_id: int) -> bytes | None:
        """Read the report and distinguish absence from other failures.

        Parameters
        ----------
        report_id : int
        Identifier of the report already authorized by the application.

        Returns
        -------
        bytes | None
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        report = Storage.disk("local").file(f"reports/{report_id}.txt")
        try:
            return await report.read()
        except StorageFileNotFoundException:
            return None

    async def delete(self, report_id: int) -> bool:
        """Remove the report matching the supplied identifier.

        Parameters
        ----------
        report_id : int
        Identifier of the report already authorized by the application.

        Returns
        -------
        bool
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        return await Storage.disk("local").file(f"reports/{report_id}.txt").delete()
```

## Copiar, mover y renombrar

<a id="file-copyto"></a>

### `async copyTo(target: str) -> IFile`

Copia a una ruta de archivo normalizada en el **mismo disco**, devuelve una nueva referencia y conserva el origen. Ejemplo: `backup = await report.copyTo("backups/annual.txt")`. Los destinos inválidos producen `StoragePathException` y los orígenes ausentes `StorageFileNotFoundException`.

```python
from orionis.storage.contracts import IFile


async def make_copy(report: IFile):
    backup = await report.copyTo("backups/42.csv")
    return backup.path()
```

<a id="file-moveto"></a>

### `async moveTo(target: str) -> IFile`

Mueve dentro del mismo disco. Ejemplo: `archived = await report.moveTo("archive/annual.txt")`. Devuelve una nueva referencia; la original sigue apuntando a su ruta anterior. Trabaja después con el objeto devuelto. Las rutas inválidas y los orígenes ausentes tienen los mismos errores que en una copia.

```python
from orionis.storage.contracts import IFile


async def publish_report(report: IFile):
    final = await report.moveTo("final/42.csv")
    return final.path()
```

<a id="file-rename"></a>

### `async rename(name: str) -> IFile`

Construye el destino a partir del directorio padre actual y el nuevo nombre, y llama a `moveTo()`. Ejemplo: `renamed = await archived.rename("annual-final.txt")`. Los nombres vacíos y los separadores de directorio producen `StoragePathException`. Los segmentos `.` y `..` se rechazan explícitamente como nombres; también se aplica la validación normal de rutas de archivo. Un origen ausente produce `StorageFileNotFoundException`.

```python
from orionis.support.facades import Storage


class ReportRelocation:
    """Keep the returned references after moving a report."""

    async def finalize(self) -> dict[str, str]:
        """Copy, move and rename the existing draft report.

        Returns
        -------
        dict[str, str]
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        report = Storage.disk("local").file("drafts/annual.txt")
        backup = await report.copyTo("backups/annual.txt")
        moved = await report.moveTo("published/annual.txt")
        renamed = await moved.rename("annual-final.txt")
        return {
            "old_reference": report.path(),
            "backup": backup.path(),
            "published": renamed.path(),
        }
```

Mover a la misma clave normalizada conserva el contenido en los drivers nativos de memoria y cloud tras comprobar el origen; el reemplazo local a la misma ruta también conserva el archivo. No significa que todas las copias a la misma ruta se comporten igual: una copia local puede producir el error nativo de mismo archivo. En una copia local utiliza un archivo de destino, no un directorio existente, que la operación subyacente interpreta como contenedor.

Los movimientos cloud copian y después eliminan; no son renombrados atómicos. Si falla la eliminación, pueden quedar ambas copias. Se pueden sobrescribir destinos existentes; conservar fechas, visibilidad y metadatos del proveedor depende del backend. Reaplica la visibilidad requerida cuando esté soportado.

## Metadatos y visibilidad

<a id="file-size"></a>

### `async size() -> int`

Devuelve bytes, no caracteres de texto. Ejemplo: `byte_count = await report.size()`. Un archivo ausente produce `StorageFileNotFoundException`.

```python
from orionis.storage.contracts import IFile


async def attachment_fits(report: IFile):
    return await report.size() <= 1_000_000
```

<a id="file-mimetype"></a>

### `async mimeType() -> str | None`

Devuelve un tipo MIME o `None` si se desconoce. Ejemplo: `content_type = await report.mimeType()`. Local/memoria lo deducen de la extensión sin comprobar existencia; los drivers cloud consultan metadatos y pueden producir `StorageFileNotFoundException`. No inspecciona el contenido ni valida uploads.

```python
from orionis.storage.contracts import IFile


async def response_type(report: IFile):
    return await report.mimeType() or "application/octet-stream"
```

<a id="file-lastmodified"></a>

### `async lastModified() -> datetime`

Devuelve la fecha de modificación con la zona de `config/app.py`. Por ejemplo, con `America/Bogota`, un archivo modificado a las `2026-11-24T02:00:00Z` devuelve `2026-11-23T21:00:00-05:00` al llamar a `(await report.lastModified()).isoformat()`. Si el archivo no existe, se lanza `StorageFileNotFoundException`.

```python
from orionis.storage.contracts import IFile


async def last_change(report: IFile):
    return (await report.lastModified()).isoformat()
```

<a id="file-hash"></a>

### `async hash(algorithm: str = "sha256") -> str`

Lee el contenido y devuelve un digest hexadecimal. Ejemplo: `digest = await report.hash("sha512")`; si se omite el argumento utiliza SHA-256. Los algoritmos desconocidos producen `UnsupportedStorageOperationException`; los archivos ausentes, `StorageFileNotFoundException`. Utiliza algoritmos de salida fija aceptados por `hashlib.new`: no existe un argumento de longitud para digests SHAKE. Calcular el hash de un archivo cloud transfiere su contenido a la aplicación.

```python
from orionis.storage.contracts import IFile


async def export_checksum(report: IFile):
    return await report.hash(algorithm="sha256")
```

<a id="visibility"></a>

### Valores de visibilidad

`Visibility`, expuesto desde `orionis.storage`, es un `StrEnum` con `Visibility.PUBLIC = "public"` y `Visibility.PRIVATE = "private"`. Puedes pasar los miembros o sus cadenas a la API. La visibilidad no crea una ruta HTTP ni expone por sí misma un medio de almacenamiento mediante una URL.

<a id="file-visibility"></a>

### `async visibility() -> str`

Devuelve la interpretación del backend sobre acceso público/privado. Ejemplo: `level = await report.visibility()`. Requiere un archivo existente; de lo contrario produce `StorageFileNotFoundException`. También pueden propagarse errores del SDK.

```python
from orionis.storage.contracts import IFile


async def is_public(report: IFile):
    return await report.visibility() == "public"
```

<a id="file-setvisibility"></a>

### `async setVisibility(visibility: str) -> IFile`

Cambia la visibilidad y devuelve la misma referencia. Ejemplo: `await report.setVisibility("private")`. Local, memoria, S3 y GCS rechazan niveles no soportados con `UnsupportedStorageOperationException`; los destinos ausentes producen `StorageFileNotFoundException`. Azure siempre rechaza esta operación porque Orionis no implementa visibilidad individual por blob.

| Driver | Comportamiento real |
| --- | --- |
| Local | Los niveles explícitos private/public utilizan `0600`/`0644`; la lectura de grupo/otros se clasifica como pública. Sin nivel explícito se aplican los permisos predeterminados del SO. Depende del soporte de permisos de la plataforma. |
| Memoria | Los archivos nuevos son privados; reescribir con `None` conserva el nivel existente. Es un metadato almacenado, no un control de acceso de red. |
| S3 | Los niveles explícitos utilizan ACL del objeto; al omitirlos no se envía una ACL. La lectura consulta concesiones de lectura pública, no todas las políticas del bucket/IAM. |
| GCS | Los niveles explícitos utilizan ACL predefinidas; los cambios posteriores usan las operaciones public/private del SDK. Las políticas de acceso pueden rechazarlos. |
| Azure | La escritura ignora la visibilidad. La lectura utiliza la política de acceso público del contenedor; cambiar un blob individual no está soportado. |

Utiliza public/private de forma deliberada. No hay un validador común que trate otros valores de manera idéntica en todas las implementaciones de escritura. Que una operación falle no garantiza que su escritura de contenido se haya revertido.

```python
from orionis.storage.contracts import IFile


async def make_private(report: IFile):
    updated = await report.setVisibility("private")
    return await updated.visibility()
```

<a id="file-info"></a>

### `async info() -> FileInfo`

Devuelve un snapshot inmutable; un archivo ausente produce `StorageFileNotFoundException`. Ejemplo: `snapshot = await report.info()`. `FileInfo` es una dataclass frozen, con slots y campos exclusivamente por nombre. Los cuatro primeros campos siguientes son obligatorios; los demás tienen `None` como valor predeterminado.

| Campo | Tipo | Significado |
| --- | --- | --- |
| `path` | `str` | Ruta canónica de almacenamiento. |
| `size` | `int` | Bytes de contenido. |
| `lastModified` | `datetime` | Última modificación, en la zona de la aplicación. |
| `visibility` | `str` | Nivel de acceso informado por el backend. |
| `mimeType` | `str \| None` | Tipo de contenido según metadatos/extensión. |
| `createdAt` | `datetime \| None` | Fecha de creación en la zona de la aplicación si está disponible. |
| `etag` | `str \| None` | Entity tag; no siempre es un MD5. |
| `checksum` | `str \| None` | Checksum del driver; el algoritmo varía. |
| `url` | `str \| None` | URL pública construida cuando está disponible. |

| Driver | `createdAt` | `etag` | `checksum` |
| --- | --- | --- | --- |
| Local | Fecha de nacimiento del archivo cuando existe; de lo contrario `None`. | MD5 calculado. | SHA-256 calculado. |
| Memoria | Fecha de creación en memoria. | MD5 calculado. | SHA-256 calculado. |
| S3 | `None`. | ETag del proveedor. | `None`. |
| Azure | Fecha de creación del SDK. | ETag del proveedor. | MD5 del contenido almacenado, hexadecimal, cuando se informa. |
| GCS | Fecha de creación del SDK. | ETag del proveedor. | MD5 almacenado decodificado a hexadecimal, cuando se informa. |

`info()` calcula digests en local/memoria; el driver local calcula los digests con lecturas acotadas de 64 KiB, mientras memoria ya conserva el contenido completo. Solicita `size()` o `lastModified()` cuando sean suficientes. El snapshot no se actualiza después de escribir, copiar o cambiar visibilidad.

```python
from orionis.support.facades import Storage


class ReportMetadata:
    """Inspect a stored report and its metadata snapshot."""

    async def inspect(self) -> dict[str, object]:
        """Inspect the stored report or its normalized reference.

        Returns
        -------
        dict[str, object]
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        report = Storage.disk("local").file("reports/annual.txt")
        await report.setVisibility("private")
        snapshot = await report.info()
        return {
            "path": snapshot.path,
            "bytes": await report.size(),
            "mime": await report.mimeType(),
            "modified": (await report.lastModified()).isoformat(),
            "visibility": await report.visibility(),
            "sha256": await report.hash(),
            "etag": snapshot.etag,
        }
```

## URLs y descargas locales

<a id="file-url"></a>

### `async url() -> str`

Construye una URL sin firma. Ejemplo: `url = await report.url()`. Local/memoria requieren una URL base; si falta producen `UnsupportedStorageOperationException`. Los drivers cloud utilizan la configuración del proveedor. Los caracteres reservados se codifican para URL y las barras conservan su papel de separador.

No comprueba existencia, concede acceso público, sube un archivo ni configura el servicio de archivos estáticos. La URL base de un disco de memoria no sirve su contenido por HTTP. Un objeto cloud privado puede tener una URL sin firma que rechace acceso anónimo.

```python
from orionis.storage.contracts import IFile


async def asset_link(report: IFile):
    return await report.url()
```

<a id="file-temporaryurl"></a>

### `async temporaryUrl(expires_in: int = 3600) -> str`

Construye una URL firmada con duración en segundos. Ejemplo: `url = await report.temporaryUrl(expires_in=300)`. Local/memoria siempre producen `UnsupportedStorageOperationException`. S3 firma URLs GET; Azure genera URLs SAS de lectura y requiere la clave de cuenta; GCS solicita firmas GET V4 con credenciales capaces de firmar. Los errores del SDK pueden propagarse. No hay una comprobación de rango común para la duración; generar la firma no comprueba existencia.

```python
from orionis.support.facades import Storage


class ReportLinks:
    """Build report links after the application authorizes access."""

    async def publicLink(self, disk_name: str) -> str:
        """Build the report's unsigned URL on the selected disk.

        Parameters
        ----------
        disk_name : str
        Configured disk selected by application policy.

        Returns
        -------
        str
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        return await Storage.disk(disk_name).file("reports/public.pdf").url()

    async def privateLink(self, disk_name: str) -> str:
        """Sign the authorized report URL for five minutes.

        Parameters
        ----------
        disk_name : str
        Configured disk selected by application policy.

        Returns
        -------
        str
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        report = Storage.disk(disk_name).file("reports/private.pdf")
        return await report.temporaryUrl(expires_in=300)
```

Llama a `privateLink()` con un disco cloud configurado y capaz de firmar, después de autorizar el acceso al reporte.

<a id="file-download"></a>

### `async download(destination: str | Path) -> Path`

Copia al **sistema de archivos del servidor de aplicación** y devuelve la ruta local absoluta. Ejemplo: `saved = await report.download(destination)`. Un directorio existente recibe el nombre original del archivo; cualquier otro destino se interpreta como ruta de archivo. Crea los directorios padre necesarios y puede reemplazar contenido existente. Un origen ausente produce `StorageFileNotFoundException`; los errores de destino/permisos pueden conservar su tipo nativo.

El destino es una ruta del servidor, fuera de la normalización de Storage. Utiliza uno controlado por la aplicación. El método no envía un adjunto HTTP al navegador.

```python
from tempfile import TemporaryDirectory
from orionis.support.facades import Storage


class ReportExport:
    """Copy a report into an owned local export directory."""

    async def inspectDownload(self) -> str:
        """Download a report into a temporary server directory.

        Returns
        -------
        str
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        report = Storage.disk("local").file("reports/annual.csv")
        with TemporaryDirectory() as destination:
            saved = await report.download(destination)
            return saved.name
```

El directorio temporal se elimina al salir del contexto. Consulta [streams y uploads](/es/storage/streaming-and-uploads) para la entrega por HTTP.

## Operaciones de Directory

<a id="directory-construction"></a>

### Construcción

`Directory(driver: IStorageDriver, path: str = "") -> None` normaliza su ruta. Obtén referencias mediante `disk.directory(path)`. Pueden apuntar a directorios ausentes: crearlos es una operación separada.

<a id="directory-path"></a>

### `path() -> str`

Devuelve la clave canónica sin I/O. Ejemplo: `key = reports.path()`. La raíz es `""`, no una barra.

```python
from orionis.storage.contracts import IDirectory


def directory_key(folder: IDirectory):
    return folder.path()
```

<a id="directory-create"></a>

### `async create() -> IDirectory`

Crea el directorio y los padres aplicables, y devuelve la misma referencia. Ejemplo: `reports = await disk.directory("reports/2026").create()`. Local crea directorios físicos; cloud escribe marcadores de prefijo vacíos; memoria conserva entradas explícitas. Un archivo local que ocupe esa ruta puede provocar un error nativo del sistema de archivos.

```python
from orionis.storage.contracts import IDirectory


async def prepare_folder(folder: IDirectory):
    created = await folder.create()
    return created.path()
```

<a id="directory-exists"></a>

### `async exists() -> bool`

Comprueba existencia según el backend. Ejemplo: `available = await reports.exists()`. Los prefijos cloud existen si contienen marcadores u objetos descendientes. Memoria/cloud informan que la raíz está presente; local comprueba su raíz física, que puede quedar ausente después de eliminarla.

```python
from orionis.storage.contracts import IDirectory


async def folder_ready(folder: IDirectory):
    return await folder.exists()
```

<a id="directory-files"></a>

### `async files() -> list[IFile]`

Lista referencias de archivos hijos directos, ordenadas por ruta. Ejemplo: `names = [item.path() for item in await reports.files()]`. Excluye archivos anidados y marcadores cloud de directorio. Los resultados son objetos, no cadenas ni bytes de contenido.

Consulta `await item.info()` sobre un archivo de `files()` o `allFiles()` para obtener sus fechas en la zona de la aplicación.

Los listados locales solo excluyen nombres de staging interno terminados en `.<16 caracteres hexadecimales minúsculos>.tmp`. Los archivos de la aplicación como `report.tmp` siguen siendo visibles, incluso en los listados recursivos.

En S3, Azure y Google Cloud, al listar `reports` se solicitan las claves bajo `reports/`. Una ruta como `reports-old/archive.txt` queda fuera de ese prefijo. La raíz usa un prefijo vacío. Si se cancela la tarea, Orionis espera a que finalice la llamada bloqueante del SDK, por lo que la operación puede tardar más que el límite configurado.

```python
from orionis.storage.contracts import IDirectory


async def direct_files(folder: IDirectory):
    return [entry.path() for entry in await folder.files()]
```

<a id="directory-allfiles"></a>

### `async allFiles() -> list[IFile]`

Lista referencias de archivos de todo el subárbol, ordenadas por ruta. Ejemplo: `keys = [item.path() for item in await reports.allFiles()]`. Materializa la lista completa: no existe parámetro público de paginación/cursor. Los errores de listado del backend se propagan.

```python
from orionis.storage.contracts import IDirectory


async def all_exports(folder: IDirectory):
    return [entry.path() for entry in await folder.allFiles()]
```

<a id="directory-directories"></a>

### `async directories() -> list[IDirectory]`

Lista referencias de directorios hijos directos, ordenadas por ruta. Ejemplo: `folders = [item.path() for item in await reports.directories()]`. Los object stores los deducen de marcadores y prefijos de claves.

```python
from orionis.storage.contracts import IDirectory


async def direct_children(folder: IDirectory):
    return [child.path() for child in await folder.directories()]
```

<a id="directory-alldirectories"></a>

### `async allDirectories() -> list[IDirectory]`

Lista referencias de directorios en todos los niveles descendientes, sin incluir el directorio consultado. Ejemplo: `folders = [item.path() for item in await reports.allDirectories()]`. Los drivers nativos devuelven listas vacías para árboles vacíos/inexistentes; los errores de autorización/conectividad no se suprimen.

```python
from orionis.support.facades import Storage


class ReportFolders:
    """Create and list application-owned report directories."""

    async def prepare(self) -> bool:
        """Create the report directory and check its existence.

        Returns
        -------
        bool
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        reports = await Storage.disk("local").directory("reports/2026").create()
        return await reports.exists()

    async def inventory(self) -> dict[str, object]:
        """List direct and recursive report files and directories.

        Returns
        -------
        dict[str, object]
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        reports = Storage.disk("local").directory("reports")
        return {
            "path": reports.path(),
            "files": [item.path() for item in await reports.files()],
            "all_files": [item.path() for item in await reports.allFiles()],
            "directories": [item.path() for item in await reports.directories()],
            "all_directories": [item.path() for item in await reports.allDirectories()],
        }
```

Para `reports/summary.txt` y `reports/2026/annual.txt`, `files()` lista sólo el primero y `allFiles()` lista ambos. Las rutas devueltas siguen siendo relativas a la **raíz del disco**, no al directorio consultado.

<a id="directory-delete"></a>

### `async delete() -> bool`

Elimina recursivamente el directorio y sus descendientes. Ejemplo: `removed = await disk.directory("reports/obsolete").delete()`. Un destino ausente o prefijo cloud sin objetos devuelve `False`. Los fallos cloud pueden dejar trabajo parcial. No existe un parámetro de simulación ni otro para activar recursividad.

:::caution[La raíz es un destino válido]
`await disk.directory().delete()` apunta al disco completo. Local elimina su directorio raíz; memoria vacía el contenido y los directorios explícitos; cloud retira los objetos del ámbito de bucket/contenedor configurado y conserva el bucket/contenedor. No hay confirmación ni protección de raíz. Elimina un subárbol explícito y controlado por la aplicación al retirar un recurso de negocio.
:::

```python
from orionis.support.facades import Storage


class ReportCleanup:
    """Remove only the explicit obsolete report subtree."""

    async def removeObsolete(self) -> bool:
        """Remove the application-controlled obsolete report directory.

        Returns
        -------
        bool
        Result of the operation on the application-owned report.
        """
        await Storage.pin()
        obsolete = Storage.disk("local").directory("reports/obsolete")
        return await obsolete.delete()
```

## Manejar errores en la operación

`StoragePathException` identifica rutas lógicas rechazadas; `StorageFileNotFoundException`, archivos ausentes; `UnsupportedStorageOperationException`, capacidades, modos, niveles de visibilidad o algoritmos de hash no soportados cuando se validan. Todas heredan de `StorageException`.

Captura el fallo pertinente en vez de tratar `exists()` como una garantía. Los permisos del SO, las colisiones entre archivos/directorios y los fallos del SDK pueden conservar sus excepciones nativas. Un archivo almacenado y una fila de base de datos no comparten transacción: coordina su ciclo de vida en la aplicación.

Continúa con [configuración y drivers](/es/storage/disks-and-drivers), [streams y uploads](/es/storage/streaming-and-uploads) o la [introducción a Storage](/es/storage).

<a id="ejecutar-un-ciclo-completo-de-archivos-aislados"></a>

## Comprobación opcional: Ejecutar un ciclo completo de archivos aislados

El comando utiliza un directorio local real y un disco de memoria independiente. Crea todos sus archivos de origen, verifica resultados y elimina únicamente su propio `TemporaryDirectory`; no modifica archivos de la aplicación ni necesita credenciales cloud ni base de datos.

```python
# ruff: noqa: PLR2004, S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Exercise file references on an owned temporary local disk."""

import asyncio

from orionis.console.base import BaseCommand

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.storage import Disk, LocalStorageDriver, MemoryStorageDriver
from orionis.storage.exceptions import (
    StorageFileNotFoundException,
    StoragePathException,
    UnsupportedStorageOperationException,
)
from orionis.storage.paths import normalize_file_path, normalize_path


class StorageFilesDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "storage:files-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self) -> int:  # noqa: C901, PLR0915
        """Create, inspect, relocate and remove only this example's files.

        Returns
        -------
        int
            Verify the lifecycle and remove the owned temporary workspace.
        """
        with TemporaryDirectory(prefix="orionis-storage-files-") as directory:
            project = await asyncio.to_thread(Path(directory).resolve)
            disk = Disk(
                "demo",
                LocalStorageDriver(
                    project / "disk",
                    base_url="https://files.example.test",
                    base_path=project,
                ),
            )
            reference = disk.file(r"/reports//drafts/../annual.txt")
            assert reference.path() == "reports/annual.txt"
            assert reference.relativePath() == "disk/reports/annual.txt"
            assert Path(reference.absolutePath()) == project / "disk/reports/annual.txt"
            assert not await reference.exists()
            try:
                await reference.read()
            except StorageFileNotFoundException:
                pass
            else:
                message = "A missing source must fail at read time"
                raise AssertionError(message)

            assert await reference.write("Café", visibility="private") is reference
            assert await reference.read() == "Café".encode()
            snapshot = await reference.info()
            assert snapshot.size == 5
            assert await reference.size() == 5
            assert snapshot.checksum == hashlib.sha256("Café".encode()).hexdigest()
            assert len(await reference.hash("sha512")) == 128
            assert snapshot.lastModified.tzinfo is not None
            assert await reference.write("Updated", visibility="private") is reference
            assert snapshot.size == 5
            assert (await reference.info()).size == 7

            backup = await reference.copyTo("backups/annual.txt")
            moved = await reference.moveTo("published/annual.txt")
            assert reference.path() == "reports/annual.txt"
            assert not await reference.exists()
            renamed = await moved.rename("annual-final.txt")
            assert renamed.path() == "published/annual-final.txt"
            assert not await moved.exists()
            assert await backup.read() == b"Updated"
            same = await renamed.moveTo("/published//annual-final.txt")
            assert await same.read() == b"Updated"
            for invalid_name in ("", ".", "..", "other/file.txt"):
                try:
                    await renamed.rename(invalid_name)
                except StoragePathException:
                    pass
                else:
                    message = "A rename requires a basename"
                    raise AssertionError(message)

            export = project / "export"
            export.mkdir()
            downloaded = await renamed.download(export)
            assert downloaded == export / "annual-final.txt"
            assert downloaded.read_bytes() == b"Updated"
            assert await disk.file("assets/my report.txt").url() == (
                "https://files.example.test/assets/my%20report.txt"
            )

            await disk.directory("reports/2026").create()
            await disk.put("reports/summary.txt", "Summary")
            await disk.put("reports/2026/january.txt", "January")
            await disk.put("reports/report.tmp", "Ordinary application file")
            reports = disk.directory("reports")
            assert [file.path() for file in await reports.files()] == [
                "reports/report.tmp",
                "reports/summary.txt",
            ]
            assert [file.path() for file in await reports.allFiles()] == [
                "reports/2026/january.txt",
                "reports/report.tmp",
                "reports/summary.txt",
            ]
            assert [folder.path() for folder in await reports.directories()] == [
                "reports/2026",
            ]
            assert [folder.path() for folder in await reports.allDirectories()] == [
                "reports/2026",
            ]
            assert await disk.directory("reports/2026").delete()
            assert not await disk.directory("reports/2026").delete()
            assert await backup.delete()
            assert not await backup.delete()

            memory = Disk("scratch", MemoryStorageDriver())
            item = await memory.put("notes/item.txt", b"Memory")
            assert await (await item.moveTo("notes/item.txt")).read() == b"Memory"
            try:
                item.absolutePath()
            except UnsupportedStorageOperationException:
                pass
            else:
                message = "Memory has no local filesystem path"
                raise AssertionError(message)

            assert normalize_path(r"reports\drafts\..\summary") == "reports/summary"
            assert normalize_file_path("/reports//summary.txt") == "reports/summary.txt"
            for invalid_path in ("../secret.txt", "a:stream", "\x00", ""):
                try:
                    disk.file(invalid_path)
                except StoragePathException:
                    pass
                else:
                    message = "An invalid file path must be rejected"
                    raise AssertionError(message)
        print("files: UTF-8, snapshots, paths, relocation, listings and cleanup: OK")
        return 0
```

```shell
uv run orionis storage:files-demo
```

Salida esperada: `files: UTF-8, snapshots, paths, relocation, listings and cleanup: OK`. Las rutas temporales del sistema varían entre equipos. El constructor local crea su raíz; construir una referencia no crea el archivo ni su directorio padre. La URL usa un dominio reservado de ejemplo y es solo una cadena: el comando no publica un servidor HTTP.

La referencia siguiente conserva fragmentos de aplicación para cada API. Se ejecutan dentro de una aplicación iniciada con sus discos configurados y fijan explícitamente la fachada diferida antes de los selectores síncronos. Un fragmento que lee o mueve `reports/annual.txt` supone que guardaste esa clave exacta antes; son ilustraciones independientes de referencia, mientras el comando completo crea todos sus propios datos de entrada. No ejecutes `asyncio.run()` dentro de un controlador o comando ya iniciado: allí espera la operación con `await`.

`disk()`, `name()`, `file()`, `directory()` y `path()` son síncronos. Espera los métodos de I/O. `readStream()` devuelve un iterador asíncrono y `open()` un gestor de contexto asíncrono; no esperes esas fábricas directamente. Guarda el nombre del disco junto con `file.path()`, en lugar de una ruta absoluta propia de la máquina.
