---
title: "Filesystem configuration"
description: "Reference for disks, entities, environment variables, defaults, and storage configuration validation."
editUrl: true
lastUpdated: false
---

The following configuration blocks are references for deliberately adapting your application's options. Merge only the required fields into its existing factories; retain other connections, disks, credentials and the current default. Do not replace an entire configuration file or switch a shared backend just to run an exercise.

`config/filesystems.py` defines `BootstrapFilesystems`, an immutable dataclass extending `Filesystems`. The Storage service reads this configuration when resolved; it constructs and caches each disk on first selection.

<a id="filesystems"></a>

## Select a disk: Filesystems

| Field | Type and default | Effect |
|---|---|---|
| `default` | `DiskName \| str`; `FILESYSTEM_DISK`, default `local`. | Disk selected by `Storage.disk()` and `Storage.default()`. |
| `disks` | `Disks \| dict`; `Disks(...)` factory. | Configuration for the five storage entries. |

<a id="diskname"></a>

### Names and normalization

`DiskName` contains `LOCAL`, `PUBLIC`, `S3`, `AZURE`, and `GCS`, with values `local`, `public`, `s3`, `azure`, and `gcs`. Strings in `default` are trimmed and normalized: `" S3 "` becomes `"s3"`. Other names raise `ValueError`; types other than a string or `DiskName` raise `TypeError`.

```dotenv
FILESYSTEM_DISK=s3
```

The preceding block illustrates selecting a prepared remote backend. Keep the application's existing default for these exercises: they explicitly select `local`, as in the [introduction](/en/storage#storage-demo), and need no S3 configuration or SDK.

Disk selection leaves the default intact. The optional command at the end verifies that selection against your local configuration.


Explicit selection uses the name as received; use `"s3"`, rather than `"S3"` or `"aws"`. An unconfigured name raises `DiskNotFoundException`. `disk(None)` and `disk("")` use the default. `disk()` and `default()` are synchronous; await the disk or file's I/O operations.

```python
from orionis.storage.contracts import IStorageManager


def configured_disks(storage: IStorageManager):
    return storage.default().name(), storage.disk("local").name()
```

<a id="disks"></a>

## Entities and entries: Disks

The public module exports these entities:

```python
from orionis.foundation.config.filesystems import (
    GCS, S3, Azure, DiskName, Disks, Filesystems, Local, Public,
)
```

| `Disks` field | Accepted value | Default driver |
|---|---|---|
| `local` | `Local \| dict` | `local` |
| `public` | `Public \| dict` | `local` |
| `s3` | `S3 \| dict` | `aws` |
| `azure` | `Azure \| dict` | `azure` |
| `gcs` | `GCS \| dict` | `gcs` |

All constructor fields are optional; omitted entries use their factories. `Disks(local={...})` converts that dictionary to `Local(...)`, and the same applies to the other entries. Other object types, including `None`, raise `TypeError`. Instances do not share the entities created by their factories.

The five declared entries are converted from dictionaries into typed disk configurations. `Disks(archive={"driver": "memory"})` retains the extra value as a plain dictionary. The manager reads the driver as an attribute, so `disk("archive")` on that configuration raises `DriverNotSupportedException`. The typed default rejects `"archive"`. For an in-memory disk, set `driver="memory"` on a declared entry and select its name. Use `extend()` to register a driver factory.

<a id="local"></a>

## Private disk: Local

| Field | Variable and default | Type and effect |
|---|---|---|
| `driver` | No variable; `"local"`. | Nonempty `str`. Selects the implementation. |
| `path` | `LOCAL_PATH`; `"storage/app/private"`. | Nonempty `str`. Absolute root or path relative to the application. |

`Local` has no `url` field. Changing `driver` to `memory` still validates `path`, although that driver does not use the path.

<a id="public"></a>

## Public disk: Public

| Field | Variable and default | Type and effect |
|---|---|---|
| `driver` | No variable; `"local"`. | Nonempty `str`. Selects the implementation. |
| `path` | `PUBLIC_PATH`; `"storage/app/public"`. | Nonempty `str`. Public disk root. |
| `url` | `PUBLIC_URL`; `"/static"`. | Nonempty `str`. Base used by `file.url()`. |

`Public.url` remains required by its entity when selecting another driver. Configuration validation does not create directories. The local driver creates its root when constructed and required parents when writing. A URL does not register a static route: the application or server must publish the directory.

```python
from orionis.storage.contracts import IStorageManager


async def logo_url(storage: IStorageManager):
    return await storage.disk("public").file("logo.svg").url()
```

<a id="s3"></a>

## Amazon S3: S3

| Field | Variable and default | Type and effect |
|---|---|---|
| `driver` | No variable; `"aws"`. | Nonempty `str`; built-in aliases `aws` and `s3`. |
| `key` | `S3_KEY`; `""`. | `str`. Access identifier, used with `secret`. |
| `secret` | `S3_SECRET`; `""`. | `str`. Access secret, used with `key`. |
| `region` | `S3_REGION`; `"us-east-1"`. | Nonempty `str`. Client and derived URL region. |
| `bucket` | `S3_BUCKET`; `""`. | `str`. Object bucket. |
| `url` | `S3_URL`; `None`. | `str \| None`. Public base or CDN used to generate URLs. |
| `endpoint` | `S3_ENDPOINT`; `None`. | `str \| None`. S3 or compatible service API endpoint. |
| `use_path_style_endpoint` | `S3_USE_PATH_STYLE_ENDPOINT`; `False`. | `bool`. Enables boto3 `addressing_style="path"`. |

The entity accepts empty credentials and bucket strings to allow initial configuration. This does not demonstrate a usable service. If `key` **and** `secret` are not both present, boto3 resolves its own credentials. `url` and `endpoint` are different: a CDN base does not change the API client.

<a id="azure"></a>

## Azure Blob Storage: Azure

| Field | Variable and default | Type and effect |
|---|---|---|
| `driver` | No variable; `"azure"`. | Nonempty `str`. Selects the implementation. |
| `connection_string` | `AZURE_CONNECTION_STRING`; `""`. | `str`. Takes precedence when creating the client if present. |
| `account_name` | `AZURE_ACCOUNT_NAME`; `""`. | `str`. Account name, also extracted from the connection string. |
| `account_key` | `AZURE_ACCOUNT_KEY`; `""`. | `str`. Account key, also extracted from the connection string; required for SAS. |
| `container` | `AZURE_CONTAINER`; `""`. | `str`. Blob container. |
| `url` | `AZURE_URL`; `None`. | `str \| None`. Public base overriding the derived address. |

The entity validates types without requiring a complete connection string, account, or container. The client and service detect connection or authorization errors on use. `url` does not override the Azure connection endpoint.

<a id="gcs"></a>

## Google Cloud Storage: GCS

| Field | Variable and default | Type and effect |
|---|---|---|
| `driver` | No variable; `"gcs"`. | Nonempty `str`; built-in aliases `gcs` and `google`. |
| `project_id` | `GCS_PROJECT_ID`; `""`. | `str`. Project for the constructor without a key file. |
| `key_file` | `GCS_KEY_FILE`; `None`. | `str \| None`. Service-account JSON file, passed directly to the SDK. |
| `bucket` | `GCS_BUCKET`; `""`. | `str`. Object bucket. |
| `url` | `GCS_URL`; `None`. | `str \| None`. Public base overriding `storage.googleapis.com`. |

An empty or `None` `key_file` selects Application Default Credentials. A nonempty path selects `Client.from_service_account_json(...)`; its existence and contents are checked when creating the SDK client, rather than when constructing the entity.

## Customize config/filesystems.py

Keep factories using `Env.get(...)` to resolve environment values. You can specify only changed entries and leave the rest at their defaults. This complete reference shows the two root factories. Merge the required fields into your existing factories, retaining custom disk entries and other options:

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

Omitted entities such as `S3` or `Azure` retain their environment factories. To customize them, add their documented fields to `Disks(...)`. Change `driver` fields in Python: the included file defines no environment variables for them.

### Dictionary configuration

Equivalent dictionaries are supported. The manager converts the root to `Filesystems`; that entity converts `disks` and its entries to their corresponding entities:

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

Native `Filesystems`, `Disks` and disk entities accept additional public attributes. `toDict()` includes them. For example, a custom driver factory can read an application-defined attribute on a declared disk. A private name, Python keyword, invalid identifier or existing method name raises `TypeError`. The project template’s `BootstrapFilesystems` constructor accepts its declared top-level fields. In Python pass a boolean such as `True` for `use_path_style_endpoint`.

```python
from orionis.foundation.config.filesystems import Filesystems

settings = Filesystems()
print(settings.toDict()["default"])
```

## Validation and resolution

Validation checks the types listed above and rejects required strings that are empty or contain only whitespace. Optional cloud fields accept `None` where indicated; drivers treat their empty strings as absent. Validation does not check URL formats, buckets, credentials, or connectivity.

A nonempty `driver` can be an extension, so the entity accepts a name not yet registered. If no built-in implementation or factory resolves it, disk selection raises `DriverNotSupportedException`. Register its factory with [`Storage.extend(...)`](/en/storage/disks-and-drivers#custom-drivers).

The manager retains its resolved configuration and default disk. Changing an environment variable after obtaining the service does not rebuild disks; configure them before startup. Entities are immutable. `extend()` invalidates the disk cache so later resolutions use the registered factory, but does not reread the environment.

Continue with [drivers and dependencies](/en/storage/disks-and-drivers) for backend authentication and differences in publishing and temporary URLs.


Environment values preserve types: omit unused variables to retain their defaults. `S3_KEY=` becomes `None`, not an empty string, and the entity requires `str`; use `S3_KEY=str:` for an explicit empty value. The same applies to credential/bucket fields declared as `str`. Prefix literal strings resembling numbers, booleans or null values with `str:`. Boolean options can use `S3_USE_PATH_STYLE_ENDPOINT=bool:true`. Fields declared `str | None` allow null values. Do not print complete configuration because it includes credentials.

```python
from orionis.storage import MemoryStorageDriver
from orionis.storage.contracts import IStorageManager


def configure_scratch(storage: IStorageManager):
    storage.extend("scratch", lambda config: MemoryStorageDriver())
```

## Check validation without starting the application

Save this module as `storage_configuration_check.py` and run `uv run python storage_configuration_check.py`. It accesses no backend and uses no credentials:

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

## Optional check: inspect the configured local disk

Start with the [existing application context](/en/storage#storage-demo). Save the following module as `app/console/commands/storage_config_command.py` and run `uv run orionis storage:config-demo`. With a writable `LOCAL_PATH`, output includes `selected=local`, `cached=True` and `bytes=19`; only its uniquely named file is removed afterwards. It prints no credentials and requires no cloud SDK.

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
