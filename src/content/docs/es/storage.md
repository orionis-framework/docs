---
title: "Storage"
description: "Guardar y leer archivos de la aplicación con Orionis, inyectar storage en controladores y servicios y comprender discos, rutas y recursos."
editUrl: true
lastUpdated: false
---

Storage es la API asíncrona de Orionis para guardar, leer, copiar, mover y eliminar archivos. Puedes usar almacenamiento local, memoria, Amazon S3, Azure Blob Storage o Google Cloud Storage. La API común organiza las operaciones, pero cada driver conserva sus requisitos, permisos, URLs y límites.

El flujo de aplicación siguiente guarda y consulta un informe privado mediante `IStorageManager` inyectado. Reutiliza esa operación en tu controlador o servicio actual. Los ejercicios en memoria, comandos CLI y pruebas nativas son comprobaciones opcionales de la misma API; no necesitan base de datos ni credenciales de nube.

## Discos, drivers y referencias

| Concepto | Significado |
| --- | --- |
| Disco | Nombre de una configuración, por ejemplo `local` o `public`. No es una carpeta que pases como nombre. |
| Driver | Implementación que trabaja con archivos locales, memoria o un servicio remoto. |
| Ruta lógica | Clave dentro del disco, como `reports/42.txt`. Guarda el nombre del disco junto con esta ruta. |
| `File` | Referencia a una ruta de archivo; puede existir antes que el contenido. |
| `Directory` | Referencia a una carpeta o prefijo; `""` selecciona la raíz. |
| Ruta física | Dirección del sistema operativo, disponible solo para archivos locales. |
| URL | Dirección de acceso; no es la ruta lógica ni concede autorización por sí misma. |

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


`Storage.disk()`, `disk.file(path)` y `disk.directory(path)` son síncronos. Construir una referencia no crea el archivo ni verifica su existencia. Resolver un disco local por primera vez **sí puede crear su directorio raíz**. Espera sus operaciones de E/S con `await`; `readStream()` se consume con `async for`.

La fachada es un servicio diferido: antes de sus selectores síncronos utiliza `await Storage.pin()`, como hará el comando. La alternativa es inyectar `IStorageManager`, como hará el controlador. El provider nativo ya está registrado; no lo registres de nuevo.

<a id="storage-demo"></a>

<a id="preparar-una-aplicación-local"></a>

## Usar el disco local de tu aplicación

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su entorno y configuración actuales. Conserva `bootstrap/app.py`, las rutas, los providers y los discos configurados. No cambies `FILESYSTEM_DISK` ni `LOCAL_PATH` para seguir esta guía.

El flujo persistente selecciona explícitamente el disco `local` de tu aplicación y utiliza solo la clave reservada `docs-storage-demo/reports/42.txt`. Comprueba que ese disco esté configurado como local, sea privado y escribible, y que la ruta reservada pertenezca a este ejercicio. Si utilizas otro disco o rutas personalizadas, adapta los nombres en todos los componentes. Una ruta relativa de su configuración se resuelve contra la raíz actual de la aplicación. Local y Memory no necesitan dependencias opcionales.

<a id="primer-recorrido-http"></a>

## Usar Storage desde un controlador de la aplicación

Crea `app/http/controllers/storage_demo_controller.py`:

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


Conserva `api="routes/api.py"` en `bootstrap/app.py`. Añade estas importaciones y rutas a `routes/api.py`, manteniendo las existentes:

```python
"""Register both actions for the synthetic storage report."""

from app.http.controllers.storage_demo_controller import StorageDemoController
from orionis.support.facades import Route


Route.post("/api/demo/storage/report", [StorageDemoController, "store"])
Route.get("/api/demo/storage/report", [StorageDemoController, "show"])
```


El prefijo `/api` está escrito en las rutas; la categoría del archivo no lo agrega. El contenedor inyecta el gestor y carga su provider diferido. Aquí no se necesita llamar a la fachada ni crear otro gestor.

Si deseas comprobar la acción por HTTP, usa el servidor y el origen que ya atienden esta aplicación. La URL local siguiente es ilustrativa: adapta su origen y los requisitos actuales de autenticación/middleware.

Desde otra terminal, crea o reemplaza el informe y luego léelo:

```shell
curl -X POST http://127.0.0.1:8000/api/demo/storage/report
curl http://127.0.0.1:8000/api/demo/storage/report
```

El POST responde con estado 200:

```json
{"disk":"local","path":"docs-storage-demo/reports/42.txt","size":12}
```

El GET responde con estado 200:

```json
{"disk":"local","path":"docs-storage-demo/reports/42.txt","content":"Report ready"}
```

Si consultas antes de guardar, el GET devuelve 404 con `{"error":"Demo report not found."}`. El controlador captura la ausencia en la lectura real: comprobar `exists()` antes no evita que otro proceso elimine el archivo entre ambas operaciones. Los fallos de permisos o disco no se convierten en un 404 genérico.

Estos endpoints exponen deliberadamente un único informe sintético y no aceptan rutas arbitrarias. Para datos reales, comprueba [autenticación y autorización](/es/authentication/authorization) antes de resolver su referencia. Esta respuesta JSON no es una descarga binaria; `file.download(destination)` escribe en el **servidor**, no envía una respuesta al navegador. La guía de [streams y subidas](/es/storage/streaming-and-uploads) incluye un flujo HTTP de archivos completo.

## Qué esperar de la API común

- Escribir texto lo codifica como UTF-8; leerlo devuelve bytes. `info()` es una instantánea, no una vista que se actualiza después de otra escritura.
- `copyTo()` y `moveTo()` trabajan dentro del mismo disco y devuelven una nueva referencia. La referencia anterior conserva su ruta. Para otro disco, transfiere contenido o chunks explícitamente.
- Las rutas lógicas se normalizan y se rechazan escapes de la raíz. El driver local comprueba también los límites físicos. Esto no sustituye permisos de negocio ni hace que un nombre enviado por un cliente sea adecuado para guardarlo.
- `Directory.delete()` es recursivo y una ruta vacía apunta a la raíz: utiliza siempre un ámbito que pertenezca a tu operación. Los ejemplos de pruebas poseen sus recursos completos.
- `async with file.open(...)` administra un handle. No promete rollback al fallar. Los drivers remotos pueden cargar el objeto completo al abrirlo o usar un archivo de spool antes de subirlo; streaming no implica memoria constante en todos los medios.
- Una URL pública no cambia por sí sola las ACL del proveedor. Una URL firmada temporal no es un archivo temporal; firma, visibilidad y soporte de operaciones dependen del driver.

Usa una carpeta de destino privada elegida por la aplicación.

```python
from orionis.storage.contracts import IFile


async def archive_copy(report: IFile, destination: str):
    copy = await report.copyTo("staging/42.csv")
    archived = await copy.moveTo("archive/42.csv")
    async with archived.open("rb") as stream:
        header = await stream.read(32)
    return header, await archived.download(destination)
```

<a id="primer-ejercicio-en-memoria"></a>

## Comprobación opcional: Primer ejercicio en memoria

Guarda `app/console/commands/storage_memory_demo_command.py` con este módulo completo y ejecútalo mediante `uv run orionis storage:memory-demo`:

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

Este comando nativo se ejecuta dentro de la aplicación existente. Posee su propio `Disk` y driver en memoria; no añade un disco configurado llamado `scratch`. El contenido pertenece a esa instancia. El CLI posee el event loop y la acción espera directamente las operaciones de Storage.

<a id="guardar-un-archivo-privado-de-la-aplicación"></a>

## Comprobación opcional: Guardar un archivo privado de la aplicación

Crea `app/console/commands/storage_demo_command.py`:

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


El CLI descubre comandos en el directorio configurado de tu aplicación. Ejecuta dos veces:

```shell
uv run orionis storage:demo
uv run orionis storage:demo
```

Ambas ejecuciones incluyen:

```text
disk=local
path=docs-storage-demo/reports/42.txt
size=12
content=Report ready
sha256_length=64
```

El archivo permanece en `docs-storage-demo/reports/42.txt`, dentro de la raíz local configurada. El comando rechaza sobrescribir contenido distinto que ya ocupe esa clave reservada. `put()` sustituye un archivo; no añade contenido ni coordina una transacción SQL.

Conserva `("local", "docs-storage-demo/reports/42.txt")` como referencia; no guardes la ruta física de esta máquina ni una URL temporal como identidad del recurso. `read()` devuelve `bytes`; en este ejercicio conocemos que el contenido es texto UTF-8. `size()` cuenta bytes, no caracteres: `café` ocupa cinco bytes en UTF-8.

El disco privado no se publica automáticamente. Un valor `private` o un permiso del sistema operativo no implementa la autorización de tu controlador. En Windows los bits POSIX tampoco equivalen a una política completa de ACL.

<a id="probar-sin-tocar-archivos-de-la-aplicación"></a>

## Comprobación opcional: Probar sin tocar archivos de la aplicación

Crea `tests/storage/test_storage_intro.py`:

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

Los cuatro tests deben pasar. Utilizan el `TestCase` nativo con drivers propios por caso. El test local escribe únicamente dentro de su `TemporaryDirectory`, que se elimina al terminar; ninguno borra el disco configurado de la aplicación. Si tu aplicación tiene un comando propio `tests`, usa `uv run orionis test` para el runner incorporado.

## Elegir el siguiente paso

1. [Discos y drivers](/es/storage/disks-and-drivers): Local/Memory y requisitos opcionales de S3, Azure y GCS.
2. [Configuración](/es/storage/configuration): opciones, variables de entorno, validación y defaults.
3. [Archivos y directorios](/es/storage/files-and-directories): rutas, metadatos, copias, movimientos y listados.
4. [Streams y subidas](/es/storage/streaming-and-uploads): multipart validado, respuestas de archivo y transferencia por chunks.
5. [Archivos temporales y contextos](/es/storage/temporary-files-and-contexts): buffers, cierre, publicación y limpieza.
6. [Gestor e inyección](/es/storage/manager-and-injection): fachada, contratos, caché y extensiones.
7. [Referencia técnica](/es/storage/api-reference): API completa, constructores, helpers y excepciones.
