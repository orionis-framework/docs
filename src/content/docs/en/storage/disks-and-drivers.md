---
title: "Disks, drivers, and dependencies"
description: "Choose local, in-memory, S3, Azure Blob, or Google Cloud storage and understand their actual capabilities and requirements."
editUrl: true
lastUpdated: false
---

The following configuration blocks are references for deliberately adapting your application's options. Merge only the required fields into its existing factories; retain other connections, disks, credentials and the current default. Do not replace an entire configuration file or switch a shared backend just to run an exercise.

Start with the [existing application context](/en/storage#storage-demo). Cloud examples are deployment configuration for resources and permissions you must provision; they do not create accounts, buckets or containers. Local and memory examples need no extras. Credential placeholders are not functional values.

A **disk** is an entry in `config/filesystems.py`: it identifies the configuration selected through `Storage.disk("s3")`. A **driver** implements its operations, determining where files live and how they are read, written, or published. Multiple disks can share a driver; `local` and `public` use `local` with different roots.

## Available drivers

| Configuration driver | Implementation | Additional dependency |
|---|---|---|
| `local` | `LocalStorageDriver`: operating-system files. | None. |
| `memory` | `MemoryStorageDriver`: contents in the instance's memory. | None. |
| `aws` or `s3` | `S3StorageDriver`: Amazon S3 and API-compatible services. | Extra `s3`: `boto3`. |
| `azure` | `AzureStorageDriver`: Azure Blob Storage. | Extra `azure`: `azure-storage-blob`. |
| `gcs` or `google` | `GoogleStorageDriver`: Google Cloud Storage. | Extra `gcs`: `google-cloud-storage`. |

Aliases belong to the **driver**: the S3 disk is named `s3`, although its entity uses `driver="aws"`. `Storage.disk("aws")` does not automatically select that disk. Driver names are compared literally; use the lowercase values above.

The included disk entries are `local`, `public`, `s3`, `azure`, and `gcs`. `memory` is a driver you can assign to one of them, rather than a predefined disk. [Filesystem configuration](/en/storage/configuration) covers every field, environment variable, and validation rule.

<a id="packages"></a>

<a id="install-dependencies-with-reactor"></a>

## Install optional dependencies with uv

From your application root, using its environment's Python:

```bash
uv run orionis packages
```

To inspect the catalog without installing:

```bash
uv run orionis packages --list
```

The command reads dependency extras and groups from the Orionis manifest, displays a numbered catalog, and accepts names or numbers separated by spaces or commas. It then asks for confirmation; `0` cancels selection. It prefers the framework's bundled or source manifest and falls back to the application's `pyproject.toml` if neither exists.

```text
packages [options ...] [--list] [--yes | -y]
```

| Argument or option | Default | Purpose |
|---|---|---|
| `options` | No selection. | Zero or more names, numbers, or `extra:NAME` / `group:NAME` keys. A bare name must identify exactly one option. |
| `--list` | `False` | Display the catalog and exit without installing. |
| `--yes`, `-y` | `False` | Confirm selected options without prompting. |
| `-h`, `--help` | — | Display command help. |

```bash
uv run orionis packages --list
uv run orionis packages s3 --yes
uv run orionis packages azure --yes
uv run orionis packages gcs --yes
```

You can install multiple extras together. `storage` includes all three cloud SDKs:

```bash
uv run orionis packages extra:s3 extra:gcs -y
uv run orionis packages storage --yes
```

Non-interactive installations require explicit options and `--yes`. With no selection, the command only displays the catalog; with options but no confirmation, it fails. It also rejects unknown names, numbers outside the catalog, and ambiguous bare names. Prefer names over numeric positions in automation.

`uv` must be available on `PATH`. The command executes `uv pip install --python <Reactor interpreter> -- <requirements>`: it targets the environment of the Python running the command and deduplicates requirements. It does not change the application's declared dependencies or update `uv.lock`. A persistent project declaration is a separate deliberate dependency change:

For a persistent dependency declaration, add only the chosen extra (`s3`, `azure`, `gcs` or `storage`) to the existing `orionis` dependency and retain its current version constraint. Resolve the lockfile through the project's normal workflow. An already configured driver with its SDK installed needs no dependency change.

Installing an extra does not change `FILESYSTEM_DISK`, configure credentials, or create buckets or containers.

<a id="driver-local"></a>

## Local storage

`local` resolves relative roots from the application root and preserves absolute roots. The driver creates its root directory when first constructed. Configuration entities themselves do not create directories.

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

`url()` joins `PUBLIC_URL` and the encoded path; it does not register a static route or check file existence. Your application or server must expose the corresponding directory. The included `local` entry has no base URL: `file.url()` raises `UnsupportedStorageOperationException`.

Visibility applies POSIX permissions to the file: `public` uses `0644` and `private` uses `0600`. Directories use the operating system's default permissions; file visibility does not change their parents. The effect depends on the operating system and does not replace HTTP configuration. Signed URLs are unsupported.

<a id="driver-memory"></a>

## In-memory storage

Assign `memory` to an existing entry in the `disks` factory:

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

Use `memory_disks` as the `default_factory` of `BootstrapFilesystems.disks`. `Local` still validates `path`, although this driver does not use it.

Each instance owns its files: data is neither shared between processes nor persisted after restart. Streaming writes are assembled in memory. Visibility is metadata rather than an operating-system permission. URLs require an entry exposing `url`, such as `public`; that address does not publish the bytes. Signed URLs are unsupported.

<a id="driver-s3"></a>

## Amazon S3 and compatible services

Install the `s3` extra and configure:

```dotenv
FILESYSTEM_DISK=s3
S3_BUCKET=example-media
S3_REGION=us-east-1
S3_KEY=replace-with-access-key
S3_SECRET=replace-with-secret
```

The driver passes explicit credentials to boto3 only when **both** are present; otherwise, it uses the SDK credential chain. For a compatible endpoint, you can add:

```dotenv
S3_ENDPOINT=http://localhost:9000
S3_USE_PATH_STYLE_ENDPOINT=bool:true
```

`endpoint` configures the API; `url` only overrides the generated public address. `url()` prefers `S3_URL`, then builds `<endpoint>/<bucket>/<file>`, or `https://<bucket>.s3.<region>.amazonaws.com/<file>` when neither is configured. Building it does not use the SDK.

Explicit visibility maps to `public-read` or `private` ACLs; with `None`, writes omit the ACL. Bucket policies must permit those operations. `visibility()` inspects the object's ACL grants, rather than every possible access policy. `temporaryUrl()` signs a `get_object` operation.

<a id="driver-azure"></a>

## Azure Blob Storage

Install the `azure` extra and use a connection string:

```dotenv
FILESYSTEM_DISK=azure
AZURE_CONNECTION_STRING="DefaultEndpointsProtocol=https;AccountName=exampleaccount;AccountKey=replace-with-key;EndpointSuffix=core.windows.net"
AZURE_CONTAINER=documents
```

Alternatively, omit `AZURE_CONNECTION_STRING` or set it to `str:` and configure `AZURE_ACCOUNT_NAME`, `AZURE_ACCOUNT_KEY`, and `AZURE_CONTAINER`. The connection string takes precedence when creating the client. The driver extracts its account name and key when the corresponding fields are empty.

`url()` prefers `AZURE_URL`; otherwise it builds `https://<account>.blob.core.windows.net/<container>/<file>`. Without a connection string, the client uses the account endpoint and provided key, or `None` if absent.

Writes ignore `visibility`: this implementation does not provide per-blob visibility. `visibility()` checks container access, and `setVisibility()` raises `UnsupportedStorageOperationException`. Configure container access in Azure. `temporaryUrl()` generates a read-only SAS and requires an account key, including a key extracted from the connection string.

<a id="driver-gcs"></a>

## Google Cloud Storage

Install the `gcs` extra and configure:

```dotenv
FILESYSTEM_DISK=gcs
GCS_PROJECT_ID=example-project
GCS_BUCKET=example-media
GCS_KEY_FILE=/secure/service-account.json
```

With `GCS_KEY_FILE`, the SDK creates its client from the service-account file. Otherwise, it uses `storage.Client(project=...)` and Application Default Credentials. The driver passes the path directly to the SDK; it does not resolve it from the Storage root. The file-based constructor takes project information from that file rather than receiving `project_id` as an argument.

`url()` prefers `GCS_URL`, falling back to `https://storage.googleapis.com/<bucket>/<file>`. Writes with explicit visibility use `publicRead` or `private` predefined ACLs; `setVisibility()` calls `make_public()` or `make_private()`. `visibility()` checks the `allUsers` ACL. Bucket policies and credentials must allow these operations. `temporaryUrl()` requests a V4 read signature: credentials must support signing.

## Backend differences

| Capability | Behavior |
|---|---|
| Directories | Local uses physical directories. Memory tracks entries and implicit parents. Cloud uses prefixes and empty objects ending in `/` for explicit directories. |
| Public URL | Local and memory require a base URL; cloud derives a provider address. URL construction does not check access or existence. |
| Temporary URL | S3, Azure, and GCS only. The file method takes `expires_in=3600`, in seconds. |
| Metadata | Dates, ETags, and checksums vary by backend. An ETag is not necessarily a content hash; `hash()` reads bytes to calculate one. |
| Cloud I/O | SDKs load on first use requiring them, and blocking calls run on worker threads. Network, credential, and permission errors from the SDK may propagate. |

Cloud constructors do not connect or provision resources. Disk resolution can succeed while its first I/O fails due to a missing SDK (`MissingStorageDependencyException`), incomplete configuration, or permissions. Orionis adds no common retry, failover, or multi-file transaction policy; the SDKs retain their own behavior.

Pass a disposable cloud file whose driver supports private access and signed links.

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

## Register a driver from a provider

`Storage.extend(driver, factory)` registers a synchronous factory receiving the configuration entity and returning an `IStorageDriver`. A new implementation must implement the [complete driver contract](/en/storage/api-reference). You can also register an alias for an existing implementation.

Change the `driver` of the `local` entry using this factory for `BootstrapFilesystems.disks`:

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

Set `default_factory=scratch_disks` when declaring that field. The entity accepts `scratch` as a driver name; the provider below registers its implementation.

Register the factory in an application provider:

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

Add `StorageDriversProvider` to the existing `app.withProviders(...)` call in `bootstrap/app.py`. `Storage.disk("local")` then uses memory through this alias; registering `scratch` does not create a disk named `scratch`.

The factory is not a coroutine and receives no application argument; it can capture dependencies resolved in `boot()`. Providers receive `boot(self)` without injected arguments, so use `await self.app.make(...)`.

Factories take precedence over built-in drivers, even when reusing an existing name. `extend()` clears the disk cache for subsequent resolutions; previously retained disk or file references keep their earlier driver. Register extensions during startup, before serving requests.

Continue with [complete configuration](/en/storage/configuration) and [file and directory operations](/en/storage/files-and-directories).

The `memory_disks()` and `scratch_disks()` fragments are alternatives for the `disks` field in `config/filesystems.py`, using the complete [configuration file](/en/storage/configuration#customize-configfilesystemspy). Define one function before `BootstrapFilesystems`, then use `disks: Disks | dict = field(default_factory=memory_disks)` or `field(default_factory=scratch_disks)`; retain the file's `dataclass` and `field` imports and its `default` field. Do not add a disk named `memory` or `scratch`. For `scratch`, save the provider as `app/providers/storage_drivers_provider.py`, import it in `bootstrap/app.py` and add it to the existing `app.withProviders(...)` before startup. Local writes in an application using these overrides become ephemeral.

Cloud examples describe driver contracts; they do not establish live connectivity or permissions. Before deployment, verify write, read, delete, ACL and signing against owned resources and credentials in the target environment.

Merge these options into the existing bootstrap before startup. Preserve the other registrations and the single final call that creates the application.

```python
from orionis.foundation.contracts.application import IApplication
from app.providers.storage_drivers_provider import StorageDriversProvider


def configure(app: IApplication):
    return app.withProviders(StorageDriversProvider)
```

## Verify a remote object through the common API

After installing the appropriate extra, provisioning the resource and applying one of the cloud configurations above, save this module as `app/console/commands/storage_cloud_command.py`. Keep `FILESYSTEM_DISK` unchanged. Select the prepared disk with `--disk s3`, `--disk azure` or `--disk gcs`; run `uv run orionis storage:cloud-demo --disk s3` only in your prepared cloud test environment:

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

Output includes the selected disk, a unique key under `orionis-docs-check/` and `bytes=11`. The command requests neither public publication nor a signed URL; it needs write, read, metadata and delete permissions. Its `finally` attempts to delete only its own object after saving returns a reference. If the service fails during writing or cleanup, inspect that resource: no automatic rollback exists and an object can remain. Do not log credentials or signed URLs publicly. This module was not run against live accounts as part of documentation validation.

Azure does not automatically construct `DefaultAzureCredential`; outside a connection string, it passes the supplied account key or `None` to the SDK. If reading container access policy raises an Azure HTTP error, `visibility()` reports that failure through observability and returns `private`; that value does not establish a successful policy check. Explicit S3 credentials include only key/secret: use boto3's native credential chain for roles or temporary credentials rather than inventing undeclared `S3_*` settings.

The manager publishes one disk per name even with concurrent thread resolutions. That does not make a driver interchangeable across async loops or add business locks. Cloud moves copy then delete: deletion failure can leave both keys. There are no multi-file transactions or shared compare-and-swap operation; choose an application strategy for concurrent writes to the same key.
