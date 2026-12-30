---
title: "Caching source-derived artifacts"
description: "Build local artifacts invalidated by source changes and use the framework's enriched Serializer."
editUrl: true
lastUpdated: false
---

`FileBasedCache` stores a complete dictionary and invalidates it when source metadata changes. It serves compiled indexes and metadata, such as information a component needs during startup or repeated resolution. Its operations are **synchronous**; it does not use `Cache` stores or their TTL.

| Need | Appropriate API |
| --- | --- |
| Independent keys, TTL, or configurable storage backend. | `Cache` / `CacheRepository`: [API reference](/en/cache/api-reference). |
| A dictionary derived from files, rebuilt when those sources change. | `FileBasedCache`. |
| Preserve Python types through markers in a trusted JSON artifact. | `orionis.cache.serializer.Serializer`. |

The value cache's `MsgspecSerializer` is a different class: it encodes ordinary JSON without this `Serializer`'s type markers. Do not assume storing an object through `Cache` preserves its types exactly as an artifact does.

## A file index from an asynchronous service

Save this service in `app/services/service_index.py`. It receives the application through DI, retains configured paths, and moves artifact construction, reading, fingerprinting and writing onto a worker thread:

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

`storage` and `app_services` are real path-registry keys; `app.path()` returns a configured `Path`, or `None` for an unknown key. The `FileBasedCache` constructor creates its base directory when the worker constructs it. All example paths come from the application registry. Generated artifacts belong in `storage/framework/cache/artifacts`, outside monitored bootstrap sources. Each lookup constructs a fresh artifact reader to avoid retaining the 0.5-second fingerprint memoization between requests.

Query the index from a controller with action injection:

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

Save the controller as `app/http/controllers/service_index_controller.py` and add the following route to the prepared `routes/api.py`, preserving existing routes:

```python
"""Register the development service-index demonstration route."""

from app.http.controllers.service_index_controller import ServiceIndexController
from orionis.support.facades import Route


Route.get("/api/demo/cache/service-index", [ServiceIndexController, "show"])
```

Optionally check the action through your application's current server: `curl http://127.0.0.1:8000/api/demo/cache/service-index`. Replace the illustrative origin with your current address and preserve its authentication and middleware. The response contains a `modules` list of relative `.py` paths, including `service_index.py`. `/api` is explicit; route-file categories do not add it. The development endpoint lists your application's modules; do not expose internal application metadata to unauthorized callers. The container builds `ServiceIndex` and injects `IApplication` without a custom registration. This service rebuilds an absent or invalidated artifact; corrupt files follow the policy described below. It provides no cross-request compilation lock or atomic source snapshot.

## Complete FileBasedCache API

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

| Parameter | Behavior |
| --- | --- |
| `path` | Artifact directory; must be a `pathlib.Path`, otherwise raises `TypeError`. Creates missing parents. |
| `filename` | Required name, joined as `path / filename`. No default. |
| `monitored_dirs=None` | Directories recursively scanned for `*.py` only. `None` means no monitored directories. |
| `monitored_files=None` | Explicit paths, including non-`.py` extensions. `None` means no explicit files. |

Missing monitored paths are omitted. Matches are resolved to absolute paths, deduplicated, and sorted; the cache file itself is excluded. With both lists empty, the hash represents an empty set and application-code changes do not invalidate the artifact.

`filename` must be a single nonempty string: empty names, `.`/`..`, directory separators, drive separators (`:`), and null bytes raise `ValueError`; non-string values raise `TypeError`. The directory is resolved at construction, so a later working-directory change does not relocate the artifact. Use configured `Path` objects for monitored sources.

To include a specific configuration file alongside services, construct the artifact as follows:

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

Reads and deserializes the file on every call. Returns its `__data__` dictionary when version and hash match. Returns `None` for missing/unreadable/empty files, an unusable decoded envelope, missing metadata, a version mismatch or changed sources. Malformed JSON and reconstruction errors still propagate, as explained below. A saved empty `{}` is valid: check `is not None`, as `ServiceIndex` does, instead of truthiness.

Only the source fingerprint is memoized; the dictionary is not a live in-memory cache. Changing a result does not update the file: call `save()` to persist it. `get()` verifies that the outer value, metadata, and returned data have dictionary shapes; it does not validate the application-specific contents.

```python
from orionis.cache import FileBasedCache


def known_routes(index: FileBasedCache):
    cached = index.get()
    return cached.get("routes", []) if cached is not None else []
```

<a id="artifact-save"></a>
### save(data: dict) -> tuple[int, str]

Accepts only `dict`; other input raises `TypeError`. Values must be supported by the `Serializer` described here. Computes the fingerprint, compares existing content, and skips rewriting when **version, hash, and data** all match.

Returns `(FileBasedCache.CACHE_VERSION, sources_hash)` whether it publishes or skips writing; this result does not count writes. The payload contains:

```text
__meta__:
    version: CACHE_VERSION
    generatedAt: integer Unix timestamp
    sourcesHash: hexadecimal hash
__data__:
    application dictionary
```

`generatedAt` records generation time. Each writer stages a separate sibling `.tmp` file, then replaces the destination atomically. Concurrent compilations can still replace one another. On Windows, a `PermissionError` with `winerror` 5, 32 or 33 during replacement allows up to five retries after the first attempt. Other I/O errors propagate immediately. If replacement ultimately fails, the previous artifact remains intact and the writer attempts to remove its temporary file before propagating the error.

```python
from orionis.cache import FileBasedCache


def publish_routes(index: FileBasedCache):
    version, fingerprint = index.save({"routes": ["orders", "reports"]})
    return version, fingerprint
```

<a id="artifact-clear"></a>
### clear() -> bool

Removes only this artifact's file. Returns `True` if removed and `False` if absent; other filesystem errors propagate. It neither clears a `Cache` store nor removes directories or resets fingerprint memoization.

This asynchronous service reuses the earlier example to force data rebuilding:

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

The public constant is currently `1` and identifies the **internal artifact format**, not a framework release. `get()` compares the stored value against it; a different format produces a miss. Use the constant and `save()` result instead of duplicating that number in your application.

<a id="artifact-sources"></a>
## How source invalidation works

`IFileBasedCache` describes the synchronous method surface structurally; the built-in class does not inherit that ABC. Do not rely on `isinstance(artifact, IFileBasedCache)` to recognize it.

The hash is SHA-1 used as a change identifier, not a security check. For each sorted file, it combines the absolute POSIX path, `st_mtime_ns`, and size. It **does not read or hash file content**. Renaming, adding, deleting, or changing metadata of monitored sources can invalidate it; changed content preserving size and mtime can go unnoticed.

The fingerprint is reused for 0.5 seconds per instance, measured with a monotonic clock. A change may remain unseen during that interval; it is not a data TTL. A new instance computes its own fingerprint, and `clear()` does not force the existing instance to recompute.

Directories contribute only `*.py`; explicitly include JSON, templates, or other formats through `monitored_files`. Explicit relative paths resolve against the working directory, so `app.path()` avoids depending on where a command started.

```mermaid
flowchart TD
    accTitle: Validating an artifact against version and sources
    A["get(): read and deserialize"] --> B{"Valid metadata and version?"}
    B -->|No| C["None: rebuild"]
    B -->|Yes| D["Get source fingerprint"]
    D --> E{"Matching sourcesHash?"}
    E -->|No| C
    E -->|Yes| F["Return __data__"]
    C --> G["Compute application dictionary"]
    G --> H["save(): compare and publish if changed"]
```

Sources and results are not captured atomically. Files changing during compilation can produce data representing a different state from the saved hash. Compile against stable sources or coordinate the operation when required. `FileBasedCache` provides no TTL, independent keys, locks, or asynchronous API; see [locks and concurrency](/en/cache/locks) for explicit coordination, respecting the selected backend's scope.

## Serializer: enriched JSON for artifacts

Import `Serializer` from `orionis.cache.serializer`. Its methods are static and synchronous.

<a id="serializer-dumps"></a>
### dumps(data: Any, indent: int | None = None) -> str

Transforms supported types into JSON data with markers and returns `str`. `indent=None` uses `msgspec.json` for compact output; an explicit `indent` uses `json.dumps` with that indentation. Unsupported objects raise `TypeError`. For portable results, use finite numbers and dictionary `str` keys: keys do not undergo value transformation, and JSON can turn numeric keys into strings.

```python
from orionis.cache.serializer import Serializer

raw = Serializer.dumps({"routes": ("orders", "reports")}, indent=2)
print(raw)
```

<a id="serializer-loads"></a>
### loads(raw: str | bytes) -> Any

Decodes JSON through `msgspec.json`, then reconstructs markers recursively. Returns the restored object: a dictionary, collection, or primitive. Invalid JSON propagates `msgspec.DecodeError`; unknown markers raise `ValueError`. Incomplete markers or incompatible values can also raise `KeyError`, `TypeError`, `ValueError`, or converter-specific errors.

```python
from orionis.cache.serializer import Serializer

raw = Serializer.dumps({"count": 4})
assert Serializer.loads(raw)["count"] == 4
```

### equivalent(left: Any, right: Any) -> bool

Compares the encoded values, including the zone and occurrence of a repeated local time. `FileBasedCache.save()` uses this comparison to decide whether the data changed. Unsupported values raise `TypeError`.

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
### Supported types and complete example

| Original type | Restoration |
| --- | --- |
| `str`, `int`, `float`, `bool`, `None` | Simple JSON values. |
| `dict`, `list` | Containers with recursively processed values. |
| `bytes` | Base64, restored to `bytes`. |
| `Path` and platform variants | Path reconstructed through `Path`. |
| `datetime`, `date`, `time` | ISO representation. For datetimes and times, preserves a named `ZoneInfo` key and the DST `fold`. Reading a named zone requires that IANA timezone on the host. Older offset-only entries retain a fixed offset. |
| `timedelta` | Days, seconds, and microseconds. |
| `Decimal`, `UUID`, `complex` | Their types and values are restored. |
| `tuple`, `set`, `frozenset` | Markers preserve collection type and process elements. |
| `enum.Enum` | Importable class reference plus its value. |
| `type` | Importable type reference. |
| `MISSING` | Restores the framework sentinel. |

Save this complete code as `app/services/artifact_values.py` at the project root. The enum lives in that importable module so its reference can be reconstructed:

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

Add `app/console/commands/cache_serializer_demo_command.py` and run `uv run orionis cache:serializer-demo`; it must print `rich_types=22`:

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

This is not a general serializer for arbitrary instances, models, or dataclasses. Some supported subclasses—such as dict/list and tuple subclasses—are restored as their base container rather than the custom class. A primitive base type appearing above does not imply support for all its subclasses.

Types and enums resolve by module and class name. Use importable classes and enum values supported by the serializer, such as a tuple or a UUID. A function-local class cannot be imported by its qualified name. Functions, closures, bytearrays, and user objects have no configurable public converter in this API.

<a id="serializer-dumptofile"></a>
### dumpToFile(data: Any, file_path: Path) -> None

Writes compact enriched JSON to a sibling `<name>.<16 hex>.tmp` before replacement. It does not create parent directories or return a boolean. Serialization errors propagate. Replacement retries only the Windows errors described above. On an unrecoverable I/O error the writer attempts temporary-file cleanup and propagates the error.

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

Reads and restores the file. Returns `None` for any read `OSError`—including an absent file, directory, or insufficient permission—or empty content. Legitimately stored `null` also returns `None`; the API does not distinguish these cases. Non-missing read errors are also reported to the active failure runtime when available. Invalid JSON and reconstruction errors are not absorbed.

This service prepares parents using an application path and moves synchronous I/O to a worker:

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

## Trusted format, errors, and lifecycle

Reserved markers are `__type__` and `__value__`. A dictionary containing `__type__` is interpreted as a typed object during decoding; avoid these names for business maps requiring an unchanged round trip.

Reconstructing types/enums can import named modules. Use the format only for application-controlled artifacts; do not deserialize HTTP bodies or client-writable files. There is no signature, encryption, or hash authenticating file content.

`FileBasedCache.get()` and `save()` invoke the same deserializer. A decoded envelope with malformed metadata or a non-dictionary payload is a cache miss; `save()` can replace it. Truncated JSON, unknown tags, or removed modules can still propagate decoding or reconstruction errors. Decide whether damaged artifacts should fail compilation or be cleared and rebuilt, recording the original error first. Do not treat failures in your own compiler as invalid cached data.

Operations close their files on completion; `FileBasedCache` and `Serializer` require no `close` and expose no file contexts. Reads/writes remain blocking: use `asyncio.to_thread` from asynchronous components when cost matters. Cancelling that await does not stop a worker write already underway; replacement can finish after cancellation. Unique staging avoids concurrent writers mixing in one temporary file, but guarantees neither durability after process interruption nor consistency of computation with other operations.

<a id="run-complete-invalidation-without-an-application"></a>

<a id="run-invalidation-from-an-application-command"></a>

## Optional check: Run invalidation from an application command

From your existing application root, add this complete module as `app/console/commands/cache_artifact_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis cache:artifact-demo`. The command receives services from the active container; it neither starts nor closes another application.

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

Run `uv run orionis cache:artifact-demo`. It should exit with code zero and print the checks described in its code. The command uses the existing startup. Temporary directories contain only low-level resource fixtures and exit after their awaited operations complete; they do not contain another Orionis project.
