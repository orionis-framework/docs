---
title: "Configuración de filesystems"
description: "Referencia de discos, entidades, variables de entorno, valores predeterminados y validación del almacenamiento."
editUrl: true
lastUpdated: false
---

Los bloques de configuración siguientes son referencias para adaptar opciones de tu aplicación cuando esa sea tu intención. Integra únicamente los campos necesarios en sus fábricas existentes; conserva las demás conexiones, discos, credenciales y el predeterminado actual. No reemplaces un archivo de configuración completo ni cambies el backend compartido para ejecutar un ejercicio.

`config/filesystems.py` define `BootstrapFilesystems`, una dataclass inmutable que hereda de `Filesystems`. El servicio de Storage lee esta configuración al resolverse; cada disco se construye y se conserva en caché al solicitarlo por primera vez.

<a id="filesystems"></a>

## Seleccionar el disco: Filesystems

| Campo | Tipo y predeterminado | Efecto |
|---|---|---|
| `default` | `DiskName \| str`; `FILESYSTEM_DISK`, por defecto `local`. | Disco utilizado por `Storage.disk()` y `Storage.default()`. |
| `disks` | `Disks \| dict`; fábrica `Disks(...)`. | Configuración de las cinco entradas de almacenamiento. |

<a id="diskname"></a>

### Nombres y normalización

`DiskName` contiene `LOCAL`, `PUBLIC`, `S3`, `AZURE` y `GCS`, con valores `local`, `public`, `s3`, `azure` y `gcs`. Una cadena en `default` se recorta y normaliza: `" S3 "` se convierte en `"s3"`. Otros nombres producen `ValueError`; un tipo distinto de cadena o `DiskName` produce `TypeError`.

```dotenv
FILESYSTEM_DISK=s3
```

El bloque anterior es una referencia para seleccionar un backend remoto ya preparado. Conserva el disco predeterminado actual: los ejercicios seleccionan `local` expresamente, como en la [introducción](/es/storage#storage-demo), y no necesitan configurar S3 ni instalar su SDK.

Puedes seleccionar otro disco sin cambiar el predeterminado:


La selección explícita usa el nombre tal como se recibe; utiliza `"s3"`, no `"S3"` ni `"aws"`. Un nombre no configurado produce `DiskNotFoundException`. `disk(None)` y `disk("")` usan el predeterminado. `disk()` y `default()` son síncronos; espera con `await` las operaciones de I/O del disco o archivo.

```python
from orionis.storage.contracts import IStorageManager


def configured_disks(storage: IStorageManager):
    return storage.default().name(), storage.disk("local").name()
```

<a id="disks"></a>

## Entidades y entradas: Disks

El módulo público expone las entidades:

```python
from orionis.foundation.config.filesystems import (
    GCS, S3, Azure, DiskName, Disks, Filesystems, Local, Public,
)
```

| Campo de `Disks` | Valor admitido | Driver predeterminado |
|---|---|---|
| `local` | `Local \| dict` | `local` |
| `public` | `Public \| dict` | `local` |
| `s3` | `S3 \| dict` | `aws` |
| `azure` | `Azure \| dict` | `azure` |
| `gcs` | `GCS \| dict` | `gcs` |

Todos son opcionales en el constructor; los omitidos se crean mediante su fábrica. `Disks(local={...})` convierte ese diccionario en `Local(...)`, y lo mismo ocurre con las demás entradas. Un objeto de otro tipo, incluso `None`, produce `TypeError`. Las instancias no comparten las entidades generadas por sus fábricas.

Las cinco entradas declaradas se convierten de diccionarios a configuraciones de disco tipadas. `Disks(archive={"driver": "memory"})` conserva el valor adicional como diccionario. El administrador lee el driver como atributo, por lo que `disk("archive")` con esa configuración lanza `DriverNotSupportedException`. El campo de disco predeterminado rechaza `"archive"`. Para un disco en memoria, asigna `driver="memory"` a una entrada declarada y selecciónala por nombre. Usa `extend()` para registrar una fábrica de drivers.

<a id="local"></a>

## Disco privado: Local

| Campo | Variable y predeterminado | Tipo y efecto |
|---|---|---|
| `driver` | Sin variable; `"local"`. | `str` no vacía. Selecciona la implementación. |
| `path` | `LOCAL_PATH`; `"storage/app/private"`. | `str` no vacía. Raíz absoluta o relativa a la aplicación. |

`Local` no tiene un campo `url`. Si cambias `driver` a `memory`, la entidad sigue validando `path`, aunque ese driver no utilice la ruta.

<a id="public"></a>

## Disco público: Public

| Campo | Variable y predeterminado | Tipo y efecto |
|---|---|---|
| `driver` | Sin variable; `"local"`. | `str` no vacía. Selecciona la implementación. |
| `path` | `PUBLIC_PATH`; `"storage/app/public"`. | `str` no vacía. Raíz del disco público. |
| `url` | `PUBLIC_URL`; `"/static"`. | `str` no vacía. Base utilizada por `file.url()`. |

`Public.url` sigue siendo obligatorio para su entidad si seleccionas otro driver. Las entidades no crean directorios al validarse. El driver local crea la raíz al construirse y los padres necesarios al escribir. Configurar una URL tampoco registra una ruta estática: la aplicación o servidor debe publicar el directorio.

```python
from orionis.storage.contracts import IStorageManager


async def logo_url(storage: IStorageManager):
    return await storage.disk("public").file("logo.svg").url()
```

<a id="s3"></a>

## Amazon S3: S3

| Campo | Variable y predeterminado | Tipo y efecto |
|---|---|---|
| `driver` | Sin variable; `"aws"`. | `str` no vacía; aliases incorporados `aws` y `s3`. |
| `key` | `S3_KEY`; `""`. | `str`. Identificador de acceso; se utiliza con `secret`. |
| `secret` | `S3_SECRET`; `""`. | `str`. Clave de acceso; se utiliza con `key`. |
| `region` | `S3_REGION`; `"us-east-1"`. | `str` no vacía. Región del cliente y de la URL derivada. |
| `bucket` | `S3_BUCKET`; `""`. | `str`. Bucket de los objetos. |
| `url` | `S3_URL`; `None`. | `str \| None`. Base pública o CDN para generar URL. |
| `endpoint` | `S3_ENDPOINT`; `None`. | `str \| None`. Endpoint de la API para S3 o servicios compatibles. |
| `use_path_style_endpoint` | `S3_USE_PATH_STYLE_ENDPOINT`; `False`. | `bool`. Activa `addressing_style="path"` en boto3. |

Las credenciales y el bucket vacíos son aceptados por la entidad para permitir la configuración inicial. No demuestran que el servicio se pueda utilizar. Cuando no están presentes `key` **y** `secret`, boto3 resuelve sus propias credenciales. `url` y `endpoint` no son equivalentes: una base CDN no cambia el cliente de la API.

<a id="azure"></a>

## Azure Blob Storage: Azure

| Campo | Variable y predeterminado | Tipo y efecto |
|---|---|---|
| `driver` | Sin variable; `"azure"`. | `str` no vacía. Selecciona la implementación. |
| `connection_string` | `AZURE_CONNECTION_STRING`; `""`. | `str`. Tiene prioridad al crear el cliente si está presente. |
| `account_name` | `AZURE_ACCOUNT_NAME`; `""`. | `str`. Nombre de cuenta; se puede extraer de la cadena de conexión. |
| `account_key` | `AZURE_ACCOUNT_KEY`; `""`. | `str`. Clave de cuenta; se puede extraer de la cadena de conexión y se necesita para SAS. |
| `container` | `AZURE_CONTAINER`; `""`. | `str`. Contenedor de blobs. |
| `url` | `AZURE_URL`; `None`. | `str \| None`. Base pública que sustituye la dirección derivada. |

La entidad valida tipos, sin exigir que la cadena, cuenta o contenedor estén completos. El cliente y el servicio detectan errores de conexión o autorización al utilizarlos. `url` no sustituye el endpoint de conexión de Azure.

<a id="gcs"></a>

## Google Cloud Storage: GCS

| Campo | Variable y predeterminado | Tipo y efecto |
|---|---|---|
| `driver` | Sin variable; `"gcs"`. | `str` no vacía; aliases incorporados `gcs` y `google`. |
| `project_id` | `GCS_PROJECT_ID`; `""`. | `str`. Proyecto para el constructor sin archivo de clave. |
| `key_file` | `GCS_KEY_FILE`; `None`. | `str \| None`. Archivo JSON de cuenta de servicio, entregado directamente al SDK. |
| `bucket` | `GCS_BUCKET`; `""`. | `str`. Bucket de los objetos. |
| `url` | `GCS_URL`; `None`. | `str \| None`. Base pública que sustituye `storage.googleapis.com`. |

Si `key_file` está vacío o es `None`, el driver utiliza Application Default Credentials. Una ruta no vacía selecciona `Client.from_service_account_json(...)`; su existencia y contenido se comprueban al crear el cliente del SDK, no al construir la entidad.

## Personalizar config/filesystems.py

Conserva las fábricas con `Env.get(...)` para resolver valores del entorno. Puedes definir solo las entradas que cambian y dejar las demás con sus predeterminados. Esta referencia completa muestra las dos factories de raíces. Integra los campos necesarios en tus factories actuales y conserva los discos personalizados y las demás opciones:

```python
from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.filesystems import (
    DiskName, Disks, Filesystems, Local, Public,
)


@dataclass(frozen=True, kw_only=True)
class BootstrapFilesystems(Filesystems):
    """Declare immutable application filesystem options."""

    default: DiskName | str = field(
        default_factory=lambda: Env.get("FILESYSTEM_DISK", DiskName.LOCAL),
    )
    disks: Disks | dict = field(
        default_factory=lambda: Disks(
            local=Local(path=Env.get("LOCAL_PATH", "storage/app/private")),
            public=Public(
                path=Env.get("PUBLIC_PATH", "storage/app/public"),
                url=Env.get("PUBLIC_URL", "/static"),
            ),
        ),
    )
```

Las entidades omitidas, como `S3` o `Azure`, mantienen sus fábricas de entorno. Para personalizarlas añádelas a `Disks(...)` utilizando sus campos documentados. Los campos `driver` se cambian en Python: el archivo incluido no define variables de entorno para ellos.

### Configuración con diccionarios

También se admite un diccionario equivalente. El manager convierte la raíz en `Filesystems`; esta convierte `disks` y cada entrada en sus entidades:

```python
from orionis.foundation.config.filesystems import Filesystems


settings = Filesystems(
    default="public",
    disks={
        "local": {"driver": "local", "path": "storage/app/private"},
        "public": {
            "driver": "local",
            "path": "storage/app/public",
            "url": "/static",
        },
    },
)
```

Las entidades nativas `Filesystems`, `Disks` y las de cada disco aceptan atributos públicos adicionales. `toDict()` los incluye. Por ejemplo, una fábrica de drivers propia puede leer un atributo definido por la aplicación en un disco declarado. Un nombre privado, palabra reservada de Python, identificador inválido o nombre de un método existente produce `TypeError`. El constructor de `BootstrapFilesystems` de la plantilla acepta sus campos declarados en el nivel superior. En Python, pasa un booleano como `True` para `use_path_style_endpoint`.

```python
from orionis.foundation.config.filesystems import Filesystems

settings = Filesystems()
print(settings.toDict()["default"])
```

## Validación y resolución

La validación comprueba los tipos de las tablas y rechaza cadenas obligatorias vacías o compuestas solo por espacios. Los campos cloud opcionales admiten `None` donde se indica; el driver interpreta sus cadenas vacías como ausencia. No comprueba formato de URL, buckets, credenciales ni conectividad.

Un `driver` no vacío puede ser una extensión, por lo que la entidad acepta un nombre aún no registrado. Si no existe implementación incorporada o fábrica, resolver el disco produce `DriverNotSupportedException`. Registra la fábrica con [`Storage.extend(...)`](/es/storage/disks-and-drivers#custom-drivers).

El manager conserva la configuración y el disco predeterminado resueltos. Cambiar una variable de entorno después de obtener el servicio no reconstruye los discos: ajusta la configuración antes del arranque. Las entidades son inmutables. `extend()` invalida la caché de discos para permitir nuevas resoluciones con la fábrica registrada, pero no vuelve a leer el entorno.

Continúa con [drivers y dependencias](/es/storage/disks-and-drivers) para autenticar cada backend y conocer sus diferencias de publicación y URL temporales.


El entorno conserva tipos: omite las variables no utilizadas para aplicar sus defaults. `S3_KEY=` se convierte en `None`, no en una cadena vacía, y la entidad exige `str`; utiliza `S3_KEY=str:` si necesitas un vacío explícito. Lo mismo aplica a campos de credenciales/bucket declarados como `str`. Para cadenas literales que parezcan números, booleanos o nulos utiliza `str:valor`. En opciones booleanas puedes usar `S3_USE_PATH_STYLE_ENDPOINT=bool:true`. Los campos `str | None` admiten un valor nulo. No imprimas la configuración completa porque incluye credenciales.

```python
from orionis.storage import MemoryStorageDriver
from orionis.storage.contracts import IStorageManager


def configure_scratch(storage: IStorageManager):
    storage.extend("scratch", lambda config: MemoryStorageDriver())
```

## Comprobar validación sin arrancar la aplicación

Guarda `storage_configuration_check.py` con este módulo y ejecuta `uv run python storage_configuration_check.py`. No accede a un backend ni utiliza credenciales:

```python
"""Check filesystem entity validation without starting an application."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.foundation.config.filesystems import Disks, Filesystems, Local, S3


settings = Filesystems(default=" S3 ", disks={"local": {"path": "unused"}})
assert settings.default == "s3"
assert isinstance(settings.disks, Disks)
assert isinstance(settings.disks.local, Local)
assert S3(key="", secret="", bucket="").bucket == ""
with TemporaryDirectory(prefix="orionis-config-") as directory:
    root = Path(directory) / "not-created"
    entity = Local(path=str(root))
    assert entity.path == str(root) and not root.exists()
for invalid in ({"default": "memory"}, {"disks": {"local": None}}):
    try:
        Filesystems(**invalid)
    except (TypeError, ValueError):
        pass
    else:
        raise AssertionError("Invalid filesystem configuration must be rejected")
print("normalization, mapping conversion, lazy paths and invalid values: OK")
```

## Comprobación opcional: inspeccionar el disco local configurado

Comienza con el [contexto de la aplicación existente](/es/storage#storage-demo). Guarda el módulo siguiente como `app/console/commands/storage_config_command.py` y ejecuta `uv run orionis storage:config-demo`. Con `LOCAL_PATH` escribible, imprime `selected=local`, `cached=True` y `bytes=19`; elimina únicamente su archivo de nombre único al terminar. No imprime credenciales ni necesita un SDK cloud.

```python
# ruff: noqa: S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Verify configured disk selection without leaving a demonstration file."""

from uuid import uuid4

from orionis.console.base import BaseCommand
from orionis.storage.contracts import IStorageManager


class StorageConfigCommand(BaseCommand):
    """Inspect the configured local disk through native injection."""

    signature: str = "storage:config-demo"
    description: str = "Check local disk selection and configuration."
    timestamps: bool = False

    async def handle(self, storage: IStorageManager) -> int:
        """Write, verify and remove one uniquely named demonstration file.

        Parameters
        ----------
        storage : IStorageManager
            Application singleton resolved by the command container.

        Returns
        -------
        int
            Zero after verifying the selected disk and persisted bytes.
        """
        disk = storage.disk("local")
        file = await disk.put(
            f"docs-storage-config-{uuid4().hex}.txt",
            "configuration ready",
            visibility="private",
        )
        try:
            assert await file.read() == b"configuration ready"
            self.writeLine(f"selected={disk.name()}")
            self.writeLine(f"cached={disk is storage.disk('local')}")
            self.writeLine(f"bytes={await file.size()}")
        finally:
            await file.delete()
        return 0
```
