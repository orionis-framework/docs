---
title: "Cachear artefactos derivados de fuentes"
description: "Construye artefactos locales con invalidación por fuentes y utiliza el Serializer enriquecido del framework."
editUrl: true
lastUpdated: false
---

`FileBasedCache` conserva un diccionario completo y lo invalida al cambiar los metadatos de sus fuentes. Está orientado a índices y metadatos compilados, como los que necesita un componente durante su arranque o para resolver información repetidamente. Sus operaciones son **síncronas**; no utiliza los stores de `Cache` ni su TTL.

| Necesidad | API adecuada |
| --- | --- |
| Guardar valores independientes por clave, TTL o backend configurable. | `Cache` / `CacheRepository`: [referencia de API](/es/cache/api-reference). |
| Guardar un diccionario derivado de archivos y reconstruirlo al cambiar esas fuentes. | `FileBasedCache`. |
| Conservar tipos Python mediante marcadores en un artefacto JSON de confianza. | `orionis.cache.serializer.Serializer`. |

El `MsgspecSerializer` de la caché de valores es otra clase: codifica JSON común y no utiliza los marcadores de tipo de este `Serializer`. No presupongas que guardar un objeto en `Cache` preserva sus tipos exactamente igual que un artefacto.

## Un índice de archivos desde un servicio async

Guarda el siguiente servicio en `app/services/service_index.py`. Recibe la aplicación mediante DI, conserva sus rutas configuradas y mueve construcción, lectura, huellas y escritura del artefacto a un hilo:

```python
"""Build a regenerable service index on a worker thread."""

import asyncio
from pathlib import Path

from orionis.cache import FileBasedCache
from orionis.foundation.contracts.application import IApplication


class ServiceIndex:
    """Index configured Python services without blocking the request loop."""

    def __init__(self, app: IApplication) -> None:
        """Retain validated application paths without creating an artifact yet.

        Parameters
        ----------
        app : IApplication
            Current application supplying its storage and services paths.

        Returns
        -------
        None
            Retain the paths for worker-owned I/O.
        """
        storage = app.path("storage")
        services = app.path("app_services")
        if not isinstance(storage, Path) or not isinstance(services, Path):
            raise RuntimeError("Application paths are not configured")
        self.services = services
        self.directory = storage / "framework" / "cache" / "artifacts"

    async def get(self) -> dict[str, object]:
        """Load or rebuild the complete index outside the event loop.

        Returns
        -------
        dict of str to object
            Cached or freshly compiled service module names.
        """
        return await asyncio.to_thread(self._loadOrBuild)

    async def clear(self) -> bool:
        """Remove this service's artifact outside the event loop.

        Returns
        -------
        bool
            Whether the existing artifact was removed.
        """
        return await asyncio.to_thread(self._clearArtifact)

    def _newArtifact(self) -> FileBasedCache:
        """Construct an artifact with a fresh source-fingerprint interval.

        Returns
        -------
        FileBasedCache
            Reader and writer for this service's single dictionary.
        """
        return FileBasedCache(
            path=self.directory, filename="service-index.cache",
            monitored_dirs=[self.services],
        )

    def _loadOrBuild(self) -> dict[str, object]:
        """Reuse a valid artifact or publish current module names.

        Returns
        -------
        dict of str to object
            Sorted service paths relative to the configured services directory.
        """
        artifact = self._newArtifact()
        cached = artifact.get()
        if cached is not None:
            return cached
        data = {"modules": sorted(
            file.relative_to(self.services).as_posix()
            for file in self.services.rglob("*.py")
        )}
        artifact.save(data)
        return data

    def _clearArtifact(self) -> bool:
        """Remove only the service-index artifact.

        Returns
        -------
        bool
            Whether that file existed before removal.
        """
        return self._newArtifact().clear()
```

`storage` y `app_services` son claves reales del registro de rutas; `app.path()` devuelve un `Path` configurado o `None` si no existe la clave. El constructor de `FileBasedCache` crea su directorio base cuando lo ejecuta el worker. Todas las rutas proceden del registro de la aplicación. Los artefactos generados se guardan en `storage/framework/cache/artifacts`, fuera de las fuentes bootstrap monitorizadas. Cada consulta construye una instancia nueva para no conservar la huella memoizada durante 0.5 segundos entre peticiones.

Puedes consultar el índice desde un controlador con inyección en la acción:

```python
"""Expose the synthetic service-index demonstration through application DI."""

from app.services.service_index import ServiceIndex
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class ServiceIndexController(BaseController):
    """Read a trusted artifact through an injected indexing service."""

    async def show(self, index: ServiceIndex) -> JSONResponse:
        """Read or rebuild the index and return its module names.

        Parameters
        ----------
        index : ServiceIndex
            Service constructed with the current application's paths.

        Returns
        -------
        JSONResponse
            Relative Python module names from this demonstration application.
        """
        return JSONResponse(await index.get())
```

Guarda el controlador en `app/http/controllers/service_index_controller.py` y agrega esta ruta al `routes/api.py` preparado, conservando las existentes:

```python
"""Register the development service-index demonstration route."""

from app.http.controllers.service_index_controller import ServiceIndexController
from orionis.support.facades import Route


Route.get("/api/demo/cache/service-index", [ServiceIndexController, "show"])
```

Como comprobación opcional, consulta la acción mediante el servidor actual de tu aplicación: `curl http://127.0.0.1:8000/api/demo/cache/service-index`. Sustituye el origen ilustrativo por tu dirección actual y conserva su autenticación y middleware. La respuesta contiene `modules`, una lista de rutas `.py` relativas, incluido `service_index.py`. El prefijo `/api` es explícito; la categoría del archivo no lo agrega. Este endpoint de desarrollo muestra módulos de tu aplicación: no expongas metadatos internos a usuarios no autorizados. El contenedor construye `ServiceIndex` e inyecta `IApplication` sin registro personalizado. La reconstrucción no incluye bloqueo entre peticiones ni una instantánea atómica de las fuentes.

## API completa de FileBasedCache

<a id="artifact-construction"></a>
### Constructor

```text
FileBasedCache(
    path: Path,
    filename: str,
    monitored_dirs: list[Path] | None = None,
    monitored_files: list[Path] | None = None,
) -> None
```

| Parámetro | Comportamiento |
| --- | --- |
| `path` | Directorio del artefacto; debe ser un `pathlib.Path`, o lanza `TypeError`. Se crea con padres si no existe. |
| `filename` | Nombre obligatorio, unido con `path / filename`. No tiene un valor predeterminado. |
| `monitored_dirs=None` | Lista de directorios; recorre recursivamente solo `*.py`. `None` equivale a no monitorizar directorios. |
| `monitored_files=None` | Lista de rutas explícitas, incluidas extensiones distintas de `.py`. `None` equivale a no declarar archivos. |

Las rutas monitorizadas inexistentes se omiten. Las coincidencias se resuelven a rutas absolutas, se deduplican y ordenan; se excluye el propio archivo de caché. Si ambas listas están vacías, el hash representa un conjunto vacío y los cambios de tu código no invalidan el artefacto.

`filename` debe ser un string no vacío con un único nombre de archivo: nombres vacíos, `.`/`..`, separadores de directorio, `:` y bytes nulos producen `ValueError`; un valor que no sea string produce `TypeError`. El directorio se resuelve al construir el objeto, de modo que cambiar después el directorio de trabajo no mueve el artefacto. Utiliza objetos `Path` configurados para las fuentes monitorizadas.

Para añadir un archivo de configuración concreto además de los servicios, puedes construir el artefacto así:

```python
from pathlib import Path

from orionis.cache import FileBasedCache
from orionis.foundation.contracts.application import IApplication


def configured_artifact(app: IApplication) -> FileBasedCache:
    """Monitor service modules and one explicit application configuration file.

    Parameters
    ----------
    app : IApplication
        Booted application supplying configured paths.

    Returns
    -------
    FileBasedCache
        Synchronous artifact with Python and explicit non-Python inputs.
    """
    storage = app.path("storage")
    services = app.path("app_services")
    config = app.path("config")
    if not isinstance(storage, Path) or not isinstance(services, Path) or not isinstance(config, Path):
        raise RuntimeError("Application paths are not configured")
    return FileBasedCache(
        path=storage / "framework" / "cache" / "artifacts", filename="configured-index.cache",
        monitored_dirs=[services], monitored_files=[config / "app.py"],
    )
```

<a id="artifact-get"></a>
### get() -> dict | None

Lee y deserializa el archivo en cada llamada. Devuelve el diccionario de `__data__` cuando su versión y hash coinciden. Retorna `None` ante un archivo ausente, ilegible o vacío, un sobre decodificado inutilizable, metadatos ausentes, versión diferente o fuentes modificadas. El JSON inválido y los errores de reconstrucción se propagan, como se explica más adelante. Un diccionario vacío `{}` guardado es válido: comprueba `is not None`, como hace `ServiceIndex`, en lugar de usar su valor booleano.

Solo la huella de fuentes se memoiza; el diccionario no se mantiene como una caché viva en memoria. Modificar el resultado no actualiza el archivo: llama a `save()`. `get()` comprueba que el valor exterior, los metadatos y los datos devueltos sean diccionarios; no valida el contenido específico de la aplicación.

```python
from orionis.cache import FileBasedCache


def known_routes(index: FileBasedCache):
    cached = index.get()
    return cached.get("routes", []) if cached is not None else []
```

<a id="artifact-save"></a>
### save(data: dict) -> tuple[int, str]

Solo admite `dict`; otro tipo genera `TypeError`. Sus valores deben poder serializarse con el `Serializer` descrito en esta página. Calcula el hash, compara el archivo existente y evita reescribir si **versión, hash y datos** son iguales.

Devuelve `(FileBasedCache.CACHE_VERSION, sources_hash)` tanto si publica como si evita la escritura; ese resultado no indica cuántas escrituras realizó. El payload contiene:

```text
__meta__:
    version: CACHE_VERSION
    generatedAt: timestamp Unix entero
    sourcesHash: hash hexadecimal
__data__:
    diccionario de la aplicación
```

`generatedAt` registra el momento de generación. Cada escritor prepara su propio archivo `.tmp` junto al destino y lo reemplaza de forma atómica. Dos compilaciones concurrentes aún pueden sustituirse entre sí. En Windows, si el reemplazo lanza `PermissionError` con `winerror` 5, 32 o 33, Orionis reintenta hasta cinco veces tras el primer intento. Los demás errores de E/S se propagan de inmediato. Si el reemplazo falla definitivamente, se conserva el artefacto anterior y se intenta eliminar el temporal antes de propagar el error.

```python
from orionis.cache import FileBasedCache


def publish_routes(index: FileBasedCache):
    version, fingerprint = index.save({"routes": ["orders", "reports"]})
    return version, fingerprint
```

<a id="artifact-clear"></a>
### clear() -> bool

Elimina únicamente el archivo de este artefacto. Devuelve `True` si lo eliminó y `False` si no existía; otros errores de filesystem se propagan. No limpia un store de `Cache`, no borra directorios y no reinicia la memoización interna de la huella.

Este servicio async reutiliza el ejemplo anterior para forzar una reconstrucción de sus datos:

```python
from app.services.service_index import ServiceIndex
from orionis.foundation.contracts.application import IApplication


async def rebuild_service_index(app: IApplication) -> dict[str, object]:
    """Clear and rebuild the service's artifact through its async methods.

    Parameters
    ----------
    app : IApplication
        Current application supplying the service paths.

    Returns
    -------
    dict of str to object
        Removal status and the rebuilt index.
    """
    index = ServiceIndex(app)
    removed = await index.clear()
    return {"removed_previous_artifact": removed, "index": await index.get()}
```

<a id="artifact-version"></a>
### CACHE_VERSION

La constante pública vale actualmente `1` y representa el **formato interno del artefacto**, no una versión del framework. `get()` compara el valor almacenado con esa constante; un formato distinto produce un miss. Utiliza la constante y el resultado de `save()` en vez de duplicar ese número en tu aplicación.

<a id="artifact-sources"></a>
## Cómo se invalidan las fuentes

`IFileBasedCache` describe la interfaz síncrona de forma estructural; la clase nativa no hereda esa ABC. No uses `isinstance(artifact, IFileBasedCache)` para reconocerla.

El hash es SHA-1 utilizado como identificador de cambios, no como comprobación de seguridad. Combina, para cada archivo ordenado, su ruta absoluta POSIX, `st_mtime_ns` y tamaño. **No lee ni hashea su contenido**. Renombrar, añadir, eliminar o cambiar los metadatos de una fuente monitorizada puede invalidarlo; un cambio de contenido que conserve tamaño y mtime puede pasar inadvertido.

La huella se reutiliza durante 0,5 segundos por instancia, medidos con un reloj monotónico. Un cambio puede no verse durante esa ventana; no es un TTL para los datos. Una nueva instancia calcula su propia huella y `clear()` no obliga a recalcular la huella de la instancia anterior.

El directorio solo aporta archivos `*.py`; para JSON, plantillas u otros formatos decláralos en `monitored_files`. Las rutas explícitas relativas se resuelven respecto al directorio de trabajo, por lo que utilizar `app.path()` evita depender de dónde se ejecutó el comando.

```mermaid
flowchart TD
    accTitle: Validación de un artefacto por versión y fuentes
    A["get(): leer y deserializar"] --> B{"¿Metadata y versión válidas?"}
    B -->|No| C["None: reconstruir"]
    B -->|Sí| D["Obtener huella de fuentes"]
    D --> E{"¿Coincide sourcesHash?"}
    E -->|No| C
    E -->|Sí| F["Devolver __data__"]
    C --> G["Calcular diccionario de la aplicación"]
    G --> H["save(): comparar y publicar si cambió"]
```

No hay un snapshot atómico de fuentes y resultado. Si los archivos cambian mientras compilas, puedes calcular datos con un estado distinto al hash usado al guardarlos. Compila sobre fuentes estables o coordina esa operación cuando lo necesites. `FileBasedCache` no proporciona TTL, claves independientes, locks ni una API async: para coordinación explícita consulta [bloqueos y concurrencia](/es/cache/locks), teniendo en cuenta el alcance del backend elegido.

## Serializer: JSON enriquecido para artefactos

Importa `Serializer` desde `orionis.cache.serializer`. Sus métodos son estáticos y síncronos.

<a id="serializer-dumps"></a>
### dumps(data: Any, indent: int | None = None) -> str

Transforma los tipos soportados en datos JSON con marcadores y devuelve un `str`. `indent=None` utiliza `msgspec.json` para una salida compacta; un `indent` explícito utiliza `json.dumps` con esa indentación. Un objeto no soportado genera `TypeError`. Para resultados portables utiliza números finitos y claves `str` en diccionarios: las claves no atraviesan la transformación de valores y JSON puede convertir una clave numérica en texto.

```python
from orionis.cache.serializer import Serializer

raw = Serializer.dumps({"routes": ("orders", "reports")}, indent=2)
print(raw)
```

<a id="serializer-loads"></a>
### loads(raw: str | bytes) -> Any

Decodifica el JSON con `msgspec.json` y reconstruye los marcadores recursivamente. Devuelve el objeto restaurado: puede ser un diccionario, una colección o un valor simple. JSON inválido propaga `msgspec.DecodeError`; un marcador desconocido genera `ValueError`. Un marcador incompleto o un valor incompatible también puede generar `KeyError`, `TypeError`, `ValueError` u otros errores del conversor.

```python
from orionis.cache.serializer import Serializer

raw = Serializer.dumps({"count": 4})
assert Serializer.loads(raw)["count"] == 4
```

### equivalent(left: Any, right: Any) -> bool

Compara los valores codificados, incluida la zona y la ocurrencia de una hora local repetida. `FileBasedCache.save()` usa esta comparación para decidir si cambiaron los datos. Un valor no admitido genera `TypeError`.

```python
from datetime import datetime
from zoneinfo import ZoneInfo
from orionis.cache.serializer import Serializer

first = datetime(2024, 11, 3, 1, 30, tzinfo=ZoneInfo("America/New_York"))
second = first.replace(fold=1)
assert not Serializer.equivalent(first, second)
assert Serializer.loads(Serializer.dumps(second)).fold == 1
```

<a id="serializer-types"></a>
### Tipos soportados y ejemplo completo

| Tipo original | Restauración |
| --- | --- |
| `str`, `int`, `float`, `bool`, `None` | Valores JSON simples. |
| `dict`, `list` | Contenedores con valores procesados recursivamente. |
| `bytes` | Base64, restaurado como `bytes`. |
| `Path` y sus variantes de plataforma | Ruta reconstruida con `Path`. |
| `datetime`, `date`, `time` | Representación ISO. Para fechas con hora y horas conserva el identificador de `ZoneInfo` y el atributo `fold` que distingue una hora local repetida. La zona IANA debe estar disponible al leer. Las entradas antiguas que solo guardan el desplazamiento conservan un desplazamiento fijo. |
| `timedelta` | Días, segundos y microsegundos. |
| `Decimal`, `UUID`, `complex` | Se restauran sus tipos y valores. |
| `tuple`, `set`, `frozenset` | Marcadores que conservan el tipo de colección y procesan sus elementos. |
| `enum.Enum` | Referencia importable a la clase y su valor. |
| `type` | Referencia importable al tipo. |
| `MISSING` | Se restaura el sentinel del framework. |

Guarda este módulo completo como `app/services/artifact_values.py` en la raíz del proyecto. El enum queda en un módulo importable para reconstruir su referencia:

```python
# ruff: noqa: S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Define importable rich values for the trusted artifact serializer."""

from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum
from pathlib import Path
from uuid import UUID
from zoneinfo import ZoneInfo

from orionis.cache.serializer import Serializer
from orionis.support.types.sentinel import MISSING


class ArtifactKind(Enum):
    """Identify the importable kind stored in the synthetic artifact."""

    INDEX = "index"


def serializer_roundtrip() -> dict[str, object]:
    """Encode and restore all supported value families using trusted input.

    Returns
    -------
    dict of str to object
        Restored values after verifying their types and named timezone.
    """
    original = {
        "text": "service index",
        "count": 3,
        "ratio": 0.5,
        "ready": True,
        "optional": None,
        "list": [1, {"enabled": True}],
        "bytes": b"\x00\xff",
        "path": Path("synthetic") / "services",
        "datetime": datetime(2026, 1, 2, 12, 30, tzinfo=UTC),
        "date": date(2026, 1, 2),
        "time": time(12, 30),
        "duration": timedelta(days=1, seconds=30, microseconds=5),
        "price": Decimal("12.50"),
        "uuid": UUID("12345678-1234-5678-1234-567812345678"),
        "complex": complex(2, 3),
        "tuple": (1, "a"),
        "set": {1, 2},
        "frozenset": frozenset({3, 4}),
        "kind": ArtifactKind.INDEX,
        "type": Path,
        "missing": MISSING,
        "fold": datetime(
            2024, 11, 3, 1, 30, tzinfo=ZoneInfo("America/New_York"), fold=1,
        ),
    }
    restored = Serializer.loads(Serializer.dumps(original, indent=2).encode("utf-8"))
    assert restored == original
    assert restored["missing"] is MISSING
    assert restored["kind"] is ArtifactKind.INDEX
    assert restored["type"] is Path
    assert restored["fold"].fold == 1
    assert restored["fold"].tzinfo.key == "America/New_York"
    return restored
```

Añade `app/console/commands/cache_serializer_demo_command.py` y ejecuta `uv run orionis cache:serializer-demo`; debe imprimir `rich_types=22`:

```python
"""Inspect enriched serialization through the existing application CLI."""

from app.services.artifact_values import serializer_roundtrip
from orionis.console.base import BaseCommand


class CacheSerializerDemoCommand(BaseCommand):
    """Verify rich values without creating another application."""

    signature: str = "cache:serializer-demo"
    description: str = "Verify supported artifact values."
    timestamps: bool = False

    async def handle(self) -> int:
        """Round-trip the importable helper values in the current runtime.

        Returns
        -------
        int
            Zero after the helper verifies its supported families.
        """
        self.writeLine(f"rich_types={len(serializer_roundtrip())}")
        return 0
```

No es un serializador general de instancias arbitrarias, modelos o dataclasses. Algunos subtipos admitidos —como dict/list y tuple— se reconstruyen como el contenedor base, no como tu clase personalizada. No presupongas soporte para cualquier subtipo de un primitivo solo porque el tipo base esté en la tabla.

Los tipos y enums se resuelven por módulo y nombre de clase. Usa clases importables y valores de enum admitidos por el serializador, como una tupla o un UUID. Una clase local a una función no se puede importar mediante su nombre cualificado. Las funciones, closures, bytearrays y objetos de usuario no tienen un conversor público configurable en esta API.

<a id="serializer-dumptofile"></a>
### dumpToFile(data: Any, file_path: Path) -> None

Escribe JSON enriquecido compacto en un temporal `<nombre>.<16 hex>.tmp` junto al destino antes del reemplazo. No crea directorios padre ni devuelve un booleano. Los errores de serialización se propagan. Solo se reintentan los errores de Windows descritos arriba durante el reemplazo. Ante un error de E/S definitivo se intenta eliminar el temporal y se propaga el error.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.cache.serializer import Serializer

with TemporaryDirectory() as folder:
    path = Path(folder) / "routes.json"
    Serializer.dumpToFile({"count": 4}, path)
    assert path.is_file()
```

<a id="serializer-loadfromfile"></a>
### loadFromFile(file_path: Path) -> Any

Lee y restaura el archivo. Devuelve `None` ante cualquier `OSError` al leer —incluye archivo ausente, directorio o permisos insuficientes— o si está vacío. Ese `None` también puede ser el valor `null` legítimamente guardado: la API no distingue esos casos. Otros errores de lectura también se reportan al runtime de fallos activo, si existe. JSON inválido y errores de reconstrucción no se absorben.

Este servicio prepara los padres con una ruta de aplicación y ejecuta el I/O síncrono en un hilo:

```python
import asyncio
from pathlib import Path

from orionis.cache.serializer import Serializer
from orionis.foundation.contracts.application import IApplication


async def save_artifact_metadata(app: IApplication) -> dict[str, object]:
    """Prepare the parent and publish one trusted metadata artifact on a worker.

    Parameters
    ----------
    app : IApplication
        Current application supplying its storage path.

    Returns
    -------
    dict of str to object
        Stored metadata restored from its file.
    """
    storage = app.path("storage")
    if not isinstance(storage, Path):
        raise RuntimeError("Storage path is not configured")
    target = storage / "framework" / "cache" / "artifacts" / "metadata.cache"

    def write_and_read() -> dict[str, object]:
        """Publish and restore the complete metadata dictionary.

        Returns
        -------
        dict of str to object
            Restored dictionary after verifying its outer shape.
        """
        target.parent.mkdir(parents=True, exist_ok=True)
        Serializer.dumpToFile({"modules": ("billing", "catalog")}, target)
        restored = Serializer.loadFromFile(target)
        if not isinstance(restored, dict):
            raise RuntimeError("Stored metadata is not a dictionary")
        return restored

    return await asyncio.to_thread(write_and_read)
```

## Formato de confianza, errores y ciclo de vida

Los marcadores reservados son `__type__` y `__value__`. Un diccionario que contenga `__type__` se interpreta como un objeto tipado al deserializarlo; no uses esos nombres para mapas de negocio que deban volver intactos.

La reconstrucción de tipos/enums puede importar módulos por nombre. Utiliza este formato solo con artefactos de tu aplicación que estén bajo tu control; no deserialices cuerpos HTTP ni archivos modificables por clientes. No incluye firma, cifrado ni un hash que autentique el contenido.

`FileBasedCache.get()` y `save()` llaman al mismo deserializador. Un sobre decodificado con metadatos mal formados o datos que no sean un diccionario se trata como ausencia; `save()` puede reemplazarlo. Un JSON truncado, tags desconocidos o módulos eliminados aún pueden propagar errores de decodificación o reconstrucción. Decide si debes eliminar y reconstruir un artefacto dañado o detener la compilación, registrando primero el error original. No confundas fallos de tu compilador con datos de caché inválidos.

Las operaciones cierran sus archivos al terminar; `FileBasedCache` y `Serializer` no requieren `close` ni ofrecen contextos de archivo. Las lecturas/escrituras siguen siendo bloqueantes: usa `asyncio.to_thread` desde componentes async cuando el coste importe. Cancelar esa espera no detiene una escritura ya iniciada en el hilo, y el reemplazo puede completarse después de la cancelación. La publicación con temporal evita mezclar dos escrituras en el mismo staging; no garantiza durabilidad tras un corte del proceso ni consistencia del cálculo con otras operaciones.

<a id="ejecutar-una-invalidación-completa-sin-aplicación"></a>

<a id="ejecutar-la-invalidación-desde-un-comando-de-aplicación"></a>

## Comprobación opcional: Ejecutar la invalidación desde un comando de aplicación

Desde la raíz de tu aplicación existente, añade este módulo completo como `app/console/commands/cache_artifact_demo_command.py` (o al directorio equivalente que ya descubre tu bootstrap). Ejecútalo con `uv run orionis cache:artifact-demo`. El comando recibe sus servicios del contenedor activo; no inicia ni cierra otra aplicación.

```python
# ruff: noqa: PLR2004, S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from msgspec import DecodeError
from orionis.cache import FileBasedCache
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


def run_demo(root: Path) -> None:
    """Create inputs and verify invalidation, empty data and corruption policy.

    Parameters
    ----------
    root : Path
        Temporary workspace owned entirely by this invocation.

    Returns
    -------
    None
        Assert the artifact lifecycle without reading application files.
    """
    sources = root / "sources"
    sources.mkdir()
    source = sources / "feature.py"
    source.write_text("VALUE = 1\n", encoding="utf-8")
    settings = root / "settings.json"
    settings.write_text('{"enabled":true}', encoding="utf-8")
    target = root / "compiled" / "index.cache"

    def artifact() -> FileBasedCache:
        """Construct a fresh reader with an immediately refreshed fingerprint.

        Returns
        -------
        FileBasedCache
            Artifact monitoring Python inputs and one explicit JSON input.
        """
        return FileBasedCache(
            root / "compiled",
            "index.cache",
            monitored_dirs=[sources],
            monitored_files=[settings],
        )

    def load_index() -> dict[str, object]:
        """Read a valid dictionary or rebuild it from the current inputs.

        Returns
        -------
        dict of str to object
            Source names and sizes plus the synthetic settings text.
        """
        cache = artifact()
        result = cache.get()
        if result is None:
            result = {
                "modules": {
                    item.name: item.stat().st_size
                    for item in sorted(sources.glob("*.py"))
                },
                "settings": settings.read_text(encoding="utf-8"),
            }
            version, fingerprint = cache.save(result)
            assert version == FileBasedCache.CACHE_VERSION
            assert len(fingerprint) == 40
        return result

    assert artifact().get() is None
    artifact().save({})
    assert artifact().get() == {}
    assert artifact().clear()
    before = load_index()
    stamp = target.stat().st_mtime_ns
    artifact().save(before)
    assert target.stat().st_mtime_ns == stamp
    source.write_text("VALUE = 200\n", encoding="utf-8")
    assert artifact().get() is None
    after = load_index()
    assert after["modules"]["feature.py"] > before["modules"]["feature.py"]
    settings.write_text('{"enabled":false}', encoding="utf-8")
    assert artifact().get() is None
    assert load_index()["settings"] == '{"enabled":false}'
    (sources / "ignored.txt").write_text(
        "Not monitored by directory scans",
        encoding="utf-8",
    )
    assert artifact().get() is not None
    target.write_text("{truncated", encoding="utf-8")
    try:
        artifact().get()
    except DecodeError:
        artifact().clear()
    else:
        message = "Malformed JSON must not be treated as a normal miss"
        raise AssertionError(message)
    assert load_index()["settings"] == '{"enabled":false}'
    assert artifact().clear()
    assert not artifact().clear()
    print(
        "artifact: hit, no-op save, source/JSON invalidation and explicit recovery: OK",
    )


class CacheArtifactDemoCommand(BaseCommand):
    """Inspect a source artifact using isolated resource fixtures."""

    signature: str = "cache:artifact-demo"
    description: str = "Inspect a source artifact using isolated resource fixtures."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Inspect a source artifact using isolated resource fixtures.

        Parameters
        ----------
        app : IApplication
            Current application owning this command lifecycle.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        assert await asyncio.to_thread(app.basePath.is_dir)
        with TemporaryDirectory(prefix="orionis-artifact-demo-") as directory:
            await asyncio.to_thread(run_demo, Path(directory))
        return 0
```

Ejecuta `uv run orionis cache:artifact-demo`. Debe terminar con código cero y mostrar las comprobaciones descritas en el código. El comando utiliza el arranque existente. Los directorios temporales contienen exclusivamente recursos de las comprobaciones de bajo nivel, y salen del contexto después de completar las operaciones esperadas; no contienen otro proyecto Orionis.
