---
title: "Discos, drivers y dependencias"
description: "Elige almacenamiento local, en memoria, S3, Azure Blob o Google Cloud y conoce sus capacidades y requisitos reales."
editUrl: true
lastUpdated: false
---

Los bloques de configuración siguientes son referencias para adaptar opciones de tu aplicación cuando esa sea tu intención. Integra únicamente los campos necesarios en sus fábricas existentes; conserva las demás conexiones, discos, credenciales y el predeterminado actual. No reemplaces un archivo de configuración completo ni cambies el backend compartido para ejecutar un ejercicio.

Comienza con el [contexto de la aplicación existente](/es/storage#storage-demo). Los ejemplos cloud son configuraciones de despliegue para recursos y permisos que debes provisionar: no crean cuentas, buckets ni contenedores. Los ejemplos locales y en memoria no requieren extras. Los placeholders de credenciales no son valores funcionales.

Un **disco** es una entrada de `config/filesystems.py`: identifica la configuración que seleccionas con `Storage.disk("s3")`. Un **driver** implementa sus operaciones: decide dónde viven los archivos y cómo se leen, escriben o publican. Varios discos pueden utilizar el mismo driver; `local` y `public` usan `local` con raíces diferentes.

## Drivers disponibles

| Driver en la configuración | Implementación | Dependencia adicional |
|---|---|---|
| `local` | `LocalStorageDriver`: archivos del sistema operativo. | Ninguna. |
| `memory` | `MemoryStorageDriver`: contenido en memoria de la instancia. | Ninguna. |
| `aws` o `s3` | `S3StorageDriver`: Amazon S3 y servicios compatibles con su API. | Extra `s3`: `boto3`. |
| `azure` | `AzureStorageDriver`: Azure Blob Storage. | Extra `azure`: `azure-storage-blob`. |
| `gcs` o `google` | `GoogleStorageDriver`: Google Cloud Storage. | Extra `gcs`: `google-cloud-storage`. |

Los aliases pertenecen al **driver**: el disco para S3 se llama `s3`, aunque su entidad utiliza `driver="aws"`. `Storage.disk("aws")` no selecciona automáticamente ese disco. Los drivers se comparan literalmente: utiliza los valores en minúsculas.

Las entradas incluidas son `local`, `public`, `s3`, `azure` y `gcs`. `memory` es un driver que puedes asignar a una de ellas, no un disco predefinido. La [configuración de filesystems](/es/storage/configuration) detalla todos sus campos, variables de entorno y validación.

<a id="packages"></a>

<a id="instalar-dependencias-con-reactor"></a>

## Instalar dependencias opcionales con uv

Desde la raíz de tu aplicación, con el Python de su entorno:

```bash
uv run orionis packages
```

Para consultar el catálogo sin instalar:

```bash
uv run orionis packages --list
```

El comando lee los extras y grupos de dependencias del manifiesto de Orionis, muestra un catálogo numerado y permite seleccionar nombres o números separados por espacios o comas. Después solicita confirmación; `0` cancela. Prioriza el manifiesto incluido con el framework o su repositorio y utiliza el `pyproject.toml` de la aplicación como alternativa si aquellos no existen.

```text
packages [options ...] [--list] [--yes | -y]
```

| Argumento u opción | Predeterminado | Uso |
|---|---|---|
| `options` | Sin selección. | Cero o más nombres, números o claves `extra:NAME` / `group:NAME`. Un nombre simple debe identificar una única opción. |
| `--list` | `False` | Muestra el catálogo y termina sin instalar. |
| `--yes`, `-y` | `False` | Confirma las opciones seleccionadas sin preguntar. |
| `-h`, `--help` | — | Muestra la ayuda del comando. |

```bash
uv run orionis packages --list
uv run orionis packages s3 --yes
uv run orionis packages azure --yes
uv run orionis packages gcs --yes
```

Puedes instalar varios extras juntos. `storage` reúne los tres SDK cloud:

```bash
uv run orionis packages extra:s3 extra:gcs -y
uv run orionis packages storage --yes
```

En una terminal no interactiva debes indicar las opciones y `--yes`. Sin selección, el comando solo muestra el catálogo; con opciones pero sin confirmación termina con error. También rechaza nombres desconocidos, números fuera del catálogo y nombres ambiguos. Para automatizar, utiliza nombres en vez de posiciones numéricas.

`uv` debe estar disponible en `PATH`. El comando ejecuta `uv pip install --python <intérprete de Reactor> -- <dependencias>`: instala en el entorno del Python que ejecuta el comando y elimina requisitos duplicados. No modifica las dependencias declaradas de la aplicación ni actualiza `uv.lock`. La declaración persistente en el proyecto es un cambio deliberado de dependencias separado:

Para declarar la dependencia de forma persistente, añade solo el extra elegido (`s3`, `azure`, `gcs` o `storage`) a la dependencia `orionis` existente y conserva su restricción de versión actual. Resuelve el lockfile mediante el flujo habitual del proyecto. Un driver ya configurado con su SDK instalado no requiere cambios de dependencias.

Instalar un extra no cambia `FILESYSTEM_DISK`, no configura credenciales ni crea buckets o contenedores.

<a id="driver-local"></a>

## Almacenamiento local

`local` resuelve raíces relativas desde la raíz de la aplicación y conserva las absolutas. El driver crea su directorio raíz al construirse por primera vez. Las entidades de configuración no crean directorios.

```dotenv
FILESYSTEM_DISK=local
LOCAL_PATH=storage/app/private
PUBLIC_PATH=storage/app/public
PUBLIC_URL=/static
```

```python
from orionis.http import JSONResponse
from orionis.support.facades import Storage


class ManifestController:
    """Write a synthetic public manifest and return its location."""

    async def publish(self) -> JSONResponse:
        """Write the synthetic manifest without configuring HTTP publication.

        Returns
        -------
        JSONResponse
            Result of the documented storage operation.
        """
        await Storage.pin()
        manifest = await Storage.disk("public").put(
            "build/manifest.json",
            '{"ready": true}',
            visibility="public",
        )
        return JSONResponse({"url": await manifest.url()})
```

`url()` une `PUBLIC_URL` y la ruta codificada; no registra una ruta estática ni comprueba la existencia del archivo. Tu aplicación o servidor debe exponer el directorio correspondiente. La entrada `local` incluida no tiene URL base: `file.url()` lanza `UnsupportedStorageOperationException`.

La visibilidad aplica permisos POSIX al archivo: `public` utiliza `0644` y `private`, `0600`. Los directorios se crean con los permisos predeterminados del sistema; la visibilidad del archivo no cambia los de sus padres. El efecto depende del sistema operativo y no sustituye la configuración HTTP. No admite URL firmadas.

<a id="driver-memory"></a>

## Almacenamiento en memoria

Puedes asignar `memory` a una entrada existente en la fábrica de `disks`:

```python
from orionis.foundation.config.filesystems import Disks, Local


def memory_disks() -> Disks:
    """Build filesystem entries with an ephemeral local driver.

    Returns
    -------
    Disks
        Result of the documented storage operation.
    """
    return Disks(local=Local(driver="memory", path="storage/app/private"))
```

Utiliza `memory_disks` como `default_factory` del campo `disks` de `BootstrapFilesystems`. `path` sigue siendo validado por `Local`, aunque este driver no lo utiliza.

Cada instancia mantiene sus propios archivos: no comparte datos entre procesos ni persiste al reiniciar. Los flujos de escritura se reúnen en memoria. La visibilidad es metadato, sin permisos de sistema. Solo genera URL si la entrada expone `url`, como `public`; esa dirección no publica los bytes. No admite URL firmadas.

<a id="driver-s3"></a>

## Amazon S3 y servicios compatibles

Instala el extra `s3` y configura:

```dotenv
FILESYSTEM_DISK=s3
S3_BUCKET=example-media
S3_REGION=us-east-1
S3_KEY=replace-with-access-key
S3_SECRET=replace-with-secret
```

El driver entrega credenciales explícitas a boto3 únicamente cuando **ambas** están presentes; en caso contrario utiliza la cadena de credenciales del SDK. Para un endpoint compatible puedes añadir:

```dotenv
S3_ENDPOINT=http://localhost:9000
S3_USE_PATH_STYLE_ENDPOINT=bool:true
```

`endpoint` configura la API; `url` cambia únicamente la dirección pública generada. `url()` prioriza `S3_URL`, después compone `<endpoint>/<bucket>/<archivo>` y, sin ambos, `https://<bucket>.s3.<region>.amazonaws.com/<archivo>`. Construirla no utiliza el SDK.

La visibilidad explícita se traduce a ACL `public-read` o `private`; con `None` la escritura omite la ACL. Las políticas del bucket deben admitirlas. `visibility()` inspecciona los permisos ACL del objeto, no todas las políticas de acceso posibles. `temporaryUrl()` firma una operación `get_object`.

<a id="driver-azure"></a>

## Azure Blob Storage

Instala el extra `azure` y utiliza una cadena de conexión:

```dotenv
FILESYSTEM_DISK=azure
AZURE_CONNECTION_STRING="DefaultEndpointsProtocol=https;AccountName=exampleaccount;AccountKey=replace-with-key;EndpointSuffix=core.windows.net"
AZURE_CONTAINER=documents
```

También puedes omitir `AZURE_CONNECTION_STRING` o usar `str:` y configurar `AZURE_ACCOUNT_NAME`, `AZURE_ACCOUNT_KEY` y `AZURE_CONTAINER`. La cadena tiene prioridad para crear el cliente. El driver extrae su nombre y clave de cuenta si los campos correspondientes están vacíos.

`url()` prioriza `AZURE_URL`; sin ella compone `https://<cuenta>.blob.core.windows.net/<contenedor>/<archivo>`. Sin cadena de conexión el cliente utiliza el endpoint de cuenta y la clave indicada, o `None` si falta.

La escritura ignora `visibility`: Azure no tiene visibilidad por blob en esta implementación. `visibility()` consulta el acceso del contenedor y `setVisibility()` lanza `UnsupportedStorageOperationException`. Configura el contenedor en Azure. `temporaryUrl()` genera un SAS de lectura y exige una clave de cuenta, incluida la que se extraiga de la cadena de conexión.

<a id="driver-gcs"></a>

## Google Cloud Storage

Instala el extra `gcs` y configura:

```dotenv
FILESYSTEM_DISK=gcs
GCS_PROJECT_ID=example-project
GCS_BUCKET=example-media
GCS_KEY_FILE=/secure/service-account.json
```

Con `GCS_KEY_FILE`, el SDK crea el cliente desde el archivo de cuenta de servicio. Sin él, utiliza `storage.Client(project=...)` y Application Default Credentials. El driver entrega la ruta directamente al SDK; no la resuelve contra la raíz de Storage. El constructor con archivo toma la información del proyecto desde ese archivo, en lugar de recibir `project_id` como argumento.

`url()` prioriza `GCS_URL` y, en su ausencia, compone `https://storage.googleapis.com/<bucket>/<archivo>`. La escritura con visibilidad explícita utiliza las ACL predefinidas `publicRead` o `private`; `setVisibility()` llama a `make_public()` o `make_private()`. `visibility()` revisa la ACL `allUsers`. Las políticas y credenciales del bucket deben permitir estas operaciones. `temporaryUrl()` solicita una firma V4 de lectura: las credenciales deben poder firmar.

## Diferencias entre backends

| Capacidad | Comportamiento |
|---|---|
| Directorios | Local usa directorios físicos. Memory mantiene entradas y padres implícitos. Cloud usa prefijos y objetos vacíos terminados en `/` como directorios explícitos. |
| URL pública | Local y memory necesitan una URL base; cloud deriva una dirección del proveedor. No comprueba acceso ni existencia. |
| URL temporal | Solo S3, Azure y GCS. El método del archivo recibe `expires_in=3600`, en segundos. |
| Metadatos | Fechas, ETags y checksums varían por backend. Un ETag no es necesariamente un hash del contenido; `hash()` lee los bytes para calcularlo. |
| I/O cloud | Los SDK se importan al primer uso que los necesita y sus llamadas bloqueantes se ejecutan en threads. Pueden propagarse errores del SDK de red, credenciales o permisos. |

Los constructores cloud no se conectan ni aprovisionan recursos. Resolver un disco puede funcionar y su primer I/O fallar por falta del SDK (`MissingStorageDependencyException`), configuración incompleta o permisos. Orionis no añade una política común de reintentos, failover ni transacciones entre archivos; los SDK conservan su comportamiento propio.

Pasa un archivo de prueba en la nube cuyo controlador admita acceso privado y enlaces firmados.

```python
from orionis.storage.contracts import IFile


async def review_cloud_export(report: IFile):
    await report.setVisibility("private")
    return {
        "visibility": await report.visibility(),
        "digest": await report.hash("sha256"),
        "link": await report.temporaryUrl(expires_in=300),
    }
```

<a id="custom-drivers"></a>

## Registrar un driver desde un provider

`Storage.extend(driver, factory)` registra una fábrica síncrona que recibe la entidad de configuración y devuelve un `IStorageDriver`. Para una implementación nueva, implementa el [contrato completo de drivers](/es/storage/api-reference). También puedes registrar un alias de una implementación existente.

Cambia el `driver` de la entrada `local` usando esta fábrica para el campo `disks` de `BootstrapFilesystems`:

```python
from orionis.foundation.config.filesystems import Disks, Local


def scratch_disks() -> Disks:
    """Select the custom scratch driver for the local entry.

    Returns
    -------
    Disks
        Result of the documented storage operation.
    """
    return Disks(local=Local(driver="scratch", path="storage/app/private"))
```

Asigna `default_factory=scratch_disks` al definir ese campo. La entidad acepta `scratch` como nombre de driver; el provider siguiente registra su implementación.

Registra la fábrica en un provider de la aplicación:

```python
from orionis.container.providers import ServiceProvider
from orionis.storage import MemoryStorageDriver
from orionis.storage.contracts import IStorageManager


class StorageDriversProvider(ServiceProvider):
    """Register the custom storage implementation during startup."""

    async def boot(self) -> None:
        """Resolve storage and register the synchronous driver factory.

        Returns
        -------
        None
            Result of the documented storage operation.
        """
        storage: IStorageManager = await self.app.make(IStorageManager)
        storage.extend("scratch", lambda config: MemoryStorageDriver())
```

Añade `StorageDriversProvider` a la llamada existente a `app.withProviders(...)` en `bootstrap/app.py`. Después, `Storage.disk("local")` utiliza memoria con ese alias; registrar `scratch` no crea un disco llamado `scratch`.

La fábrica no es una corrutina ni recibe la aplicación; puede capturar dependencias resueltas en `boot()`. Los providers reciben `boot(self)` sin inyección de argumentos: utiliza `await self.app.make(...)`.

La fábrica tiene prioridad sobre los drivers incorporados, incluso si reutiliza un nombre existente. `extend()` vacía la caché para resoluciones posteriores; referencias a discos o archivos ya conservadas mantienen el driver anterior. Registra extensiones durante el arranque, antes de atender peticiones.

Continúa con la [configuración completa](/es/storage/configuration) y las [operaciones sobre archivos y directorios](/es/storage/files-and-directories).

Los fragmentos `memory_disks()` y `scratch_disks()` son alternativas para el campo `disks` de `config/filesystems.py`, usando el archivo completo de [configuración](/es/storage/configuration#personalizar-configfilesystemspy). Define una de esas funciones antes de `BootstrapFilesystems` y utiliza `disks: Disks | dict = field(default_factory=memory_disks)` o `field(default_factory=scratch_disks)`; conserva las importaciones `dataclass` y `field` y el campo `default` del archivo. No agregues un disco llamado `memory` o `scratch`. Para `scratch`, guarda el provider como `app/providers/storage_drivers_provider.py`, impórtalo en `bootstrap/app.py` y añádelo al `app.withProviders(...)` existente antes del arranque. En una aplicación que use estos overrides, las escrituras locales son efímeras.

Los ejemplos cloud describen el contrato del driver; no acreditan conectividad ni permisos reales. Antes de desplegar, comprueba escritura, lectura, borrado, ACL y firma con recursos propios y las credenciales del entorno objetivo.

Integra estas opciones en el arranque existente. Conserva los demás registros y la única llamada final que crea la aplicación.

```python
from orionis.foundation.contracts.application import IApplication
from app.providers.storage_drivers_provider import StorageDriversProvider


def configure(app: IApplication):
    return app.withProviders(StorageDriversProvider)
```

## Verificar un objeto remoto con la API común

Después de instalar el extra correspondiente, provisionar el recurso y configurar uno de los bloques cloud anteriores, guarda `app/console/commands/storage_cloud_command.py` con este módulo. Conserva `FILESYSTEM_DISK`; selecciona el disco preparado mediante `--disk s3`, `--disk azure` o `--disk gcs`. Ejecuta `uv run orionis storage:cloud-demo --disk s3` únicamente en tu entorno de prueba cloud preparado:

```python
"""Verify an owned cloud object through the configured default disk."""

from typing import ClassVar
from uuid import uuid4

from orionis.console.args.argument import Argument

from orionis.console.base import BaseCommand
from orionis.storage.contracts import IStorageManager


class StorageCloudCommand(BaseCommand):
    """Write and read one synthetic object before removing only that object."""

    signature: str = "storage:cloud-demo"
    arguments: ClassVar[list[Argument]] = [Argument(
        name_or_flags="--disk", type_=str, required=True,
        choices=("s3", "azure", "gcs"), dest="disk",
        help="Configured cloud disk to check without changing the default.",
    )]
    description: str = "Verify an explicitly selected configured cloud disk."
    timestamps: bool = False

    async def handle(self, storage: IStorageManager) -> int:
        """Use the selected cloud disk with its provisioned resources and credentials.

        Parameters
        ----------
        storage : IStorageManager
            Application manager retaining its existing default and configured cloud disks.

        Returns
        -------
        int
            Zero after the write, read and cleanup succeed.
        """
        disk = storage.disk(self.getArgument("disk"))
        if disk.name() not in {"s3", "azure", "gcs"}:
            raise ValueError("Select a configured cloud disk with --disk")
        file = await disk.put(f"orionis-docs-check/{uuid4().hex}.txt", b"cloud check")
        try:
            assert await file.read() == b"cloud check"
            self.writeLine(f"disk={disk.name()}")
            self.writeLine(f"path={file.path()}")
            self.writeLine(f"bytes={await file.size()}")
        finally:
            await file.delete()
        return 0
```

La salida incluye el disco elegido, una clave única bajo `orionis-docs-check/` y `bytes=11`. El comando no solicita publicación pública ni genera un enlace firmado; necesita permisos de escritura, lectura, metadatos y borrado. El `finally` intenta borrar solo su propio objeto si el guardado devolvió una referencia. Si un servicio falla durante escritura o limpieza, revisa el recurso: no existe rollback automático y puede quedar un objeto. No imprimas credenciales ni URLs firmadas en logs públicos. Este módulo no se ha ejecutado contra cuentas reales como parte de la validación de la documentación.

Azure no crea automáticamente un `DefaultAzureCredential`; fuera de la cadena de conexión utiliza la clave de cuenta suministrada o `None` para el SDK. Si la lectura de la política del contenedor falla con un error HTTP de Azure, `visibility()` informa el fallo al sistema de observabilidad y devuelve `private`; ese valor no demuestra que una política se haya comprobado con éxito. En S3, las credenciales explícitas solo incluyen key/secret: para roles o credenciales temporales utiliza la cadena nativa de boto3, sin inventar opciones `S3_*` no declaradas.

El manager publica un único disco por nombre aun con resoluciones concurrentes desde threads. Esto no hace intercambiables los loops asíncronos de un driver ni crea locks de negocio. Los movimientos cloud copian y después borran: un fallo al borrar puede dejar ambas claves. No hay transacciones multiarchivo ni una operación común de compare-and-swap; usa una estrategia propia para escrituras concurrentes sobre la misma clave.
