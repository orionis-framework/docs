---
title: "Saving files and listing directories"
description: "Use application disk references for paths, reads, writes, relocation, metadata, visibility and directory listings, with an optional isolated verification."
editUrl: true
lastUpdated: false
---

A disk owns a storage root and driver; a file or directory reference identifies one logical location on that disk. The API separates reference construction from I/O. Use the [existing application context](/en/storage#storage-demo) and its configured disk. The command at the end is an optional isolated check; save it as `app/console/commands/storage_files_demo_command.py` only if you want to run that check.

## References and paths

| Object | Responsibility | Contract |
| --- | --- | --- |
| `Disk` | Named backend and factories for files/directories. | `IDisk` |
| `File` | Operations on one normalized, nonempty file path. | `IFile` |
| `Directory` | Operations on a directory or the disk root. | `IDirectory` |

The contracts are exported from `orionis.storage.contracts`. Creating a reference does not create or check its target. References keep their path and driver; they do not cache contents or metadata.

### Path normalization

`normalize_path(path: str) -> str` and `normalize_file_path(path: str) -> str`, from `orionis.storage.paths`, implement the rules applied by object factories:

- Convert backslashes to `/`; remove leading, trailing and repeated separators.
- Remove `.` segments and resolve internal `..` segments.
- Reject traversal above the disk root, null bytes and `:` in any segment with `StoragePathException`.
- Return `""` for the root; the file normalizer additionally rejects that result.

| Input | Canonical path / result |
| --- | --- |
| `"/reports//annual.txt/"` | `"reports/annual.txt"` |
| `r"reports\drafts\..\annual.txt"` | `"reports/annual.txt"` |
| `"reports/.."` | Directory root `""`; invalid for a file. |
| `"../annual.txt"`, `"reports/a:stream"` | `StoragePathException` |

A leading slash means the **storage root**, not the host filesystem root. Paths are logical keys, not URLs, disk names or absolute operating-system paths.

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

Normalization itself is lexical. The native local driver also resolves the candidate beneath its configured root inside filesystem operations and rejects escapes through symbolic links or Windows junctions. Recursive listings do not descend into junctions or follow directory symlinks. A link entry itself can still appear as a file reference in a recursive listing; this does not guarantee it is a readable regular file. This is not a replacement for application authorization or protection against a hostile process concurrently modifying the filesystem: keep the root and its links under application control.

```python
from orionis.storage.paths import normalize_path, normalize_file_path

assert normalize_path("/reports//") == "reports"
assert normalize_file_path("reports/./a.csv") == "reports/a.csv"
```

## Disk reference

<a id="disk-construction"></a>

### Construction and resolution

The implementation constructor is `Disk(name: str, driver: IStorageDriver) -> None`; it stores both arguments. Application code normally uses `Storage.disk(name)` rather than constructing drivers.

All path parameters below are strings. Invalid logical paths raise `StoragePathException`. Native filesystem and SDK errors can propagate: operations do not convert every failure into `False`.

<a id="disk-name"></a>

### `name() -> str`

Returns the configured disk name without I/O. Example: `disk_name = Storage.disk("local").name()`.

```python
from orionis.storage.contracts import IDisk


def disk_label(disk: IDisk):
    return disk.name()
```

<a id="disk-file"></a>

### `file(path: str) -> IFile`

Creates a normalized file reference. The required path cannot resolve to the root. Example: `report = disk.file("reports/annual.txt")`. An absent target does not raise merely because this reference was created.

```python
from orionis.storage.contracts import IDisk


def report_path(disk: IDisk):
    return disk.file("reports/42.csv").path()
```

<a id="disk-directory"></a>

### `directory(path: str = "") -> IDirectory`

Creates a directory reference; omit the path for the root. Example: `reports = disk.directory("reports")`; `root = disk.directory()`. Neither call creates directories.

```python
from orionis.storage.contracts import IDisk


def report_folder(disk: IDisk):
    return disk.directory("reports").path()
```

<a id="disk-put"></a>

### `async put(path: str, contents: bytes | str, visibility: str | None = None) -> IFile`

Creates or replaces contents through `file(path).write(contents, visibility)` and returns the written reference. Strings use UTF-8; `None` delegates visibility to the backend. Example: `report = await disk.put("reports/annual.txt", "Annual report", "private")`.

```python
from orionis.storage.contracts import IDisk


async def write_export(disk: IDisk):
    report = await disk.put("reports/42.csv", "id,total\n42,80\n")
    return report.path()
```

<a id="disk-exists"></a>

### `async exists(path: str) -> bool`

Checks for a **file**, returning `False` when absent. Example: `available = await disk.exists("reports/annual.txt")`. For a directory, use its `exists()` method.

```python
from orionis.storage.contracts import IDisk


async def report_ready(disk: IDisk):
    return await disk.exists("reports/42.csv")
```

<a id="disk-delete"></a>

### `async delete(path: str) -> bool`

Deletes one file: `True` if removed, `False` if absent. Example: `removed = await disk.delete("reports/obsolete.txt")`. This is not recursive directory deletion.

```python
from orionis.storage.contracts import IDisk


async def drop_preview(disk: IDisk):
    return await disk.delete("previews/42.csv")
```

<a id="disk-copy"></a>

### `async copy(source: str, target: str) -> IFile`

Copies within this disk and returns the target reference, retaining the source. Example: `backup = await disk.copy("reports/annual.txt", "backups/annual.txt")`. A missing source raises `StorageFileNotFoundException`; both paths are normalized.

```python
from orionis.storage.contracts import IDisk


async def snapshot_report(disk: IDisk):
    saved = await disk.copy("reports/42.csv", "snapshots/42.csv")
    return saved.path()
```

<a id="disk-move"></a>

### `async move(source: str, target: str) -> IFile`

Moves within this disk and returns the new reference. Example: `archived = await disk.move("reports/annual.txt", "archive/annual.txt")`. A missing source raises `StorageFileNotFoundException`. Atomicity and metadata preservation depend on the driver; see [relocation](#file-copyto).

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

## File content

<a id="file-construction"></a>

### Construction

`File(driver: IStorageDriver, path: str) -> None` normalizes its path immediately. Obtain it with `Storage.disk().file(path)` or retain the `IFile` returned by `put()`.

<a id="file-path"></a>

### `path() -> str`

Returns the canonical relative key without I/O. Example: `key = report.path()`. Persist the disk name with the key when a specific disk must be resolved later.

```python
from orionis.storage.contracts import IFile


def report_key(report: IFile):
    return report.path()
```

<a id="file-filesystem-paths"></a>

### `absolutePath() -> str` and `relativePath() -> str`

These synchronous methods expose filesystem locations on the built-in local driver, including the configured `local` and `public` disks. They do not create the referenced file or require it to exist. `absolutePath()` returns an absolute path with operating-system separators. `relativePath()` returns a path from `app.basePath` using `/` separators; `path()` always remains the disk-relative storage key.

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

With a disk root of `<application>/storage/app`, the relative result for report 42 is `storage/app/reports/42.csv`. A root outside the application can produce leading `..` segments; locations on different Windows drives raise `StoragePathException`. Local resolution rejects paths or symbolic links escaping the disk root.

Memory, S3, Azure and GCS raise `UnsupportedStorageOperationException` for both methods: an object key or URL is not a local filesystem path. When constructing `LocalStorageDriver` yourself, pass `base_path=Path(...)` to enable `relativePath()`; the manager supplies `app.basePath` automatically. Use these paths for trusted local integrations, and store the disk name plus `path()` for portable references.

<a id="file-read"></a>

### `async read() -> bytes`

Reads the complete contents into memory. Example: `contents = await report.read()`; decode text explicitly with `contents.decode("utf-8")`. A missing file raises `StorageFileNotFoundException`.

```python
from orionis.storage.contracts import IFile


async def csv_text(report: IFile):
    return (await report.read()).decode("utf-8")
```

<a id="file-write"></a>

### `async write(contents: bytes | str, visibility: str | None = None) -> IFile`

Creates or replaces contents and returns the **same** reference. Example: `await report.write("Updated report", visibility="private")`. Local creates missing parents; object stores accept nested keys. This replaces rather than appends. `None` does not guarantee private visibility or preservation of earlier permissions on every backend.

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

Consume its result with `async for`, without awaiting the factory. Example: `async for chunk in report.readStream(131072): ...`. Missing-file errors can occur during iteration. Supply a positive chunk size: zero/negative values have no shared validation or uniform driver behavior.

```python
from orionis.storage.contracts import IFile


async def first_bytes(report: IFile):
    from contextlib import aclosing
    async with aclosing(report.readStream(chunk_size=256)) as chunks:
        return await anext(chunks, b"")
```

<a id="file-writestream"></a>

### `async writeStream(stream: AsyncIterable[bytes], visibility: str | None = None) -> IFile`

Consumes asynchronous byte chunks, replaces contents and returns the same reference. Example: `await target.writeStream(source.readStream(), visibility="private")`. It transfers contents, not source visibility or metadata. Memory collects the chunks, local uses an intermediate file, and cloud drivers can spool before uploading.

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

Pass configured disk names and distinct source/destination keys. No transaction spans both disks. See [streams and uploads](/en/storage/streaming-and-uploads) for buffering and large transfers.

<a id="file-open"></a>

### `open(mode: str = "rb") -> IStorageStream`

Returns a lazily opened binary stream: use `async with`, without awaiting `open()`. Modes are `rb`, `wb`, `ab`, `rb+`, `wb+` and `ab+`; text modes raise `UnsupportedStorageOperationException`. A missing read target raises `StorageFileNotFoundException` when entering the context. Write modes create/replace data; append modes preserve the prefix.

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

The [stream guide](/en/storage/streaming-and-uploads) explains cursors, flushing and backend differences.

<a id="file-exists"></a>

### `async exists() -> bool`

Checks the current stored state. Example: `available = await report.exists()`. Absence returns `False`; permission/connectivity errors do not mean absence. Another operation can remove the file after the check.

```python
from orionis.storage.contracts import IFile


async def download_available(report: IFile):
    return await report.exists()
```

<a id="file-delete"></a>

### `async delete() -> bool`

Deletes the file and reports whether it existed. Example: `removed = await report.delete()`. A second deletion normally returns `False`. The reference keeps its path; a later write can create that target again.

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

## Copy, move and rename

<a id="file-copyto"></a>

### `async copyTo(target: str) -> IFile`

Copies to a normalized file target on the **same disk**, returning a new reference and keeping the source. Example: `backup = await report.copyTo("backups/annual.txt")`. Invalid targets raise `StoragePathException`; missing sources raise `StorageFileNotFoundException`.

```python
from orionis.storage.contracts import IFile


async def make_copy(report: IFile):
    backup = await report.copyTo("backups/42.csv")
    return backup.path()
```

<a id="file-moveto"></a>

### `async moveTo(target: str) -> IFile`

Moves within the same disk. Example: `archived = await report.moveTo("archive/annual.txt")`. Returns a new reference; the original still points to its old path. Use the returned object afterwards. Invalid paths and missing sources have the same errors as copying.

```python
from orionis.storage.contracts import IFile


async def publish_report(report: IFile):
    final = await report.moveTo("final/42.csv")
    return final.path()
```

<a id="file-rename"></a>

### `async rename(name: str) -> IFile`

Builds a target from the current parent and new name, then calls `moveTo()`. Example: `renamed = await archived.rename("annual-final.txt")`. Empty names and directory separators raise `StoragePathException`. The dot segments `.` and `..` are explicitly rejected as basenames; normal file-path validation also applies. Missing sources raise `StorageFileNotFoundException`.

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

A move to the same normalized key preserves content in the native memory and cloud drivers after checking that the source exists; the local driver's same-path replacement also leaves the file in place. This does not make all same-path copies identical: a local copy can raise the native same-file error. For local copies, target a file rather than an existing directory, which the underlying copy operation treats as a container.

Cloud moves copy then delete, so they are not atomic renames. If deletion fails, both copies can remain. Existing targets can be overwritten; preservation of timestamps, visibility and provider metadata is backend-specific. Reapply required visibility where supported.

## Metadata and visibility

<a id="file-size"></a>

### `async size() -> int`

Returns bytes, not text characters. Example: `byte_count = await report.size()`. A missing file raises `StorageFileNotFoundException`.

```python
from orionis.storage.contracts import IFile


async def attachment_fits(report: IFile):
    return await report.size() <= 1_000_000
```

<a id="file-mimetype"></a>

### `async mimeType() -> str | None`

Returns a MIME type or `None` when unknown. Example: `content_type = await report.mimeType()`. Local/memory guess from the extension without checking existence; cloud drivers consult metadata and can raise `StorageFileNotFoundException`. This is not content inspection or upload validation.

```python
from orionis.storage.contracts import IFile


async def response_type(report: IFile):
    return await report.mimeType() or "application/octet-stream"
```

<a id="file-lastmodified"></a>

### `async lastModified() -> datetime`

Returns the modification time in the timezone from `config/app.py`. For example, with `America/Bogota`, a file modified at `2026-11-24T02:00:00Z` returns `2026-11-23T21:00:00-05:00` from `(await report.lastModified()).isoformat()`. A missing file raises `StorageFileNotFoundException`.

```python
from orionis.storage.contracts import IFile


async def last_change(report: IFile):
    return (await report.lastModified()).isoformat()
```

<a id="file-hash"></a>

### `async hash(algorithm: str = "sha256") -> str`

Reads contents and returns a hexadecimal digest. Example: `digest = await report.hash("sha512")`; omission selects SHA-256. Unknown algorithms raise `UnsupportedStorageOperationException`; missing files raise `StorageFileNotFoundException`. Use fixed-output algorithms accepted by `hashlib.new`: no output-length argument exists for SHAKE digests. Hashing a cloud file transfers its contents to the application.

```python
from orionis.storage.contracts import IFile


async def export_checksum(report: IFile):
    return await report.hash(algorithm="sha256")
```

<a id="visibility"></a>

### Visibility values

`Visibility`, exported by `orionis.storage`, is a `StrEnum` with `Visibility.PUBLIC = "public"` and `Visibility.PRIVATE = "private"`. Members or their strings can be passed to the API. Visibility does not create an HTTP route or make a storage medium accessible through a URL.

<a id="file-visibility"></a>

### `async visibility() -> str`

Returns the backend's interpretation of public/private access. Example: `level = await report.visibility()`. Requires an existing file and otherwise raises `StorageFileNotFoundException`; SDK errors can also propagate.

```python
from orionis.storage.contracts import IFile


async def is_public(report: IFile):
    return await report.visibility() == "public"
```

<a id="file-setvisibility"></a>

### `async setVisibility(visibility: str) -> IFile`

Changes visibility and returns the same reference. Example: `await report.setVisibility("private")`. Local, memory, S3 and GCS reject unsupported levels with `UnsupportedStorageOperationException`; missing targets raise `StorageFileNotFoundException`. Azure always rejects this operation because Orionis has no per-blob implementation.

| Driver | Actual behavior |
| --- | --- |
| Local | Explicit private/public levels use `0600`/`0644`; group/other readability is classified as public. Without a level, permissions follow OS defaults. Platform permission support matters. |
| Memory | New files default to private; rewriting with `None` preserves the existing level. This is stored metadata, not network access control. |
| S3 | Explicit levels use object ACLs; omission sends no ACL. Reads check public read grants, not every bucket/IAM policy. |
| GCS | Explicit levels use predefined object ACLs; subsequent changes use SDK public/private operations. Access policies can reject them. |
| Azure | Writes ignore visibility. Reads use the container's public access policy; changing one blob is unsupported. |

Use public/private deliberately. There is no shared validator enforcing identical treatment of other values across all write implementations. An operation that fails does not guarantee that its content write was rolled back.

```python
from orionis.storage.contracts import IFile


async def make_private(report: IFile):
    updated = await report.setVisibility("private")
    return await updated.visibility()
```

<a id="file-info"></a>

### `async info() -> FileInfo`

Returns an immutable snapshot; missing files raise `StorageFileNotFoundException`. Example: `snapshot = await report.info()`. `FileInfo` is a frozen, slotted dataclass with keyword-only fields. The first four fields below are required; the others default to `None`.

| Field | Type | Meaning |
| --- | --- | --- |
| `path` | `str` | Canonical storage path. |
| `size` | `int` | Bytes of content. |
| `lastModified` | `datetime` | Last modification in the application timezone. |
| `visibility` | `str` | Backend-reported access level. |
| `mimeType` | `str \| None` | Metadata/extension-derived content type. |
| `createdAt` | `datetime \| None` | Creation time in the application timezone, when available. |
| `etag` | `str \| None` | Entity tag; not universally an MD5. |
| `checksum` | `str \| None` | Driver-provided checksum; algorithm varies. |
| `url` | `str \| None` | Constructed public URL when available. |

| Driver | `createdAt` | `etag` | `checksum` |
| --- | --- | --- | --- |
| Local | Filesystem birth time when available; otherwise `None`. | Calculated MD5. | Calculated SHA-256. |
| Memory | In-memory creation time. | Calculated MD5. | Calculated SHA-256. |
| S3 | `None`. | Provider ETag. | `None`. |
| Azure | SDK creation time. | Provider ETag. | Stored content MD5 in hexadecimal, when supplied. |
| GCS | SDK creation time. | Provider ETag. | Stored MD5 decoded to hexadecimal, when supplied. |

Local/memory `info()` calculates digests; the local driver computes these in bounded 64 KiB reads, while memory already retains the complete content. Request `size()` or `lastModified()` when sufficient. A snapshot does not update after writes, copies or visibility changes.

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

## URLs and local downloads

<a id="file-url"></a>

### `async url() -> str`

Builds an unsigned URL. Example: `url = await report.url()`. Local/memory require a base URL, otherwise raising `UnsupportedStorageOperationException`; cloud drivers use provider configuration. Reserved characters are URL-encoded while slashes remain separators.

It does not check existence, grant public access, upload a file or configure static serving. A memory disk's base URL does not serve its contents through HTTP. A private cloud object can have an unsigned URL that denies anonymous access.

```python
from orionis.storage.contracts import IFile


async def asset_link(report: IFile):
    return await report.url()
```

<a id="file-temporaryurl"></a>

### `async temporaryUrl(expires_in: int = 3600) -> str`

Builds a signed URL with a lifetime in seconds. Example: `url = await report.temporaryUrl(expires_in=300)`. Local/memory always raise `UnsupportedStorageOperationException`. S3 signs GET URLs; Azure creates read SAS URLs and requires the account key; GCS requests V4 GET signatures with signing-capable credentials. SDK errors can propagate. No common framework range check exists for the lifetime; signing does not check existence.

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

Call `privateLink()` with a configured signing-capable cloud disk, after authorizing access to the report.

<a id="file-download"></a>

### `async download(destination: str | Path) -> Path`

Copies to the **application server's filesystem**, returning the absolute local path. Example: `saved = await report.download(destination)`. An existing directory receives the original basename; any other destination is treated as a file path. Missing parents are created and target contents can be replaced. Missing sources raise `StorageFileNotFoundException`; destination/permission errors can remain native.

The destination is a host path, outside storage normalization. Supply an application-controlled target. This method does not send an HTTP attachment.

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

The temporary directory is removed when the context exits. See [streams and uploads](/en/storage/streaming-and-uploads) for HTTP delivery.

## Directory operations

<a id="directory-construction"></a>

### Construction

`Directory(driver: IStorageDriver, path: str = "") -> None` normalizes its path. Obtain references through `disk.directory(path)`. They can target absent directories; creation is a separate operation.

<a id="directory-path"></a>

### `path() -> str`

Returns the canonical key without I/O. Example: `key = reports.path()`. The root is `""`, not a slash.

```python
from orionis.storage.contracts import IDirectory


def directory_key(folder: IDirectory):
    return folder.path()
```

<a id="directory-create"></a>

### `async create() -> IDirectory`

Creates the directory and applicable parents, returning the same reference. Example: `reports = await disk.directory("reports/2026").create()`. Local creates physical directories; cloud writes empty prefix markers; memory keeps explicit entries. A colliding local file can cause a native filesystem error.

```python
from orionis.storage.contracts import IDirectory


async def prepare_folder(folder: IDirectory):
    created = await folder.create()
    return created.path()
```

<a id="directory-exists"></a>

### `async exists() -> bool`

Checks backend-specific existence. Example: `available = await reports.exists()`. Cloud prefixes exist through markers or descendant objects. Memory/cloud report the root as present; local checks its physical root, which can become absent after deletion.

```python
from orionis.storage.contracts import IDirectory


async def folder_ready(folder: IDirectory):
    return await folder.exists()
```

<a id="directory-files"></a>

### `async files() -> list[IFile]`

Lists sorted file references for direct children. Example: `names = [item.path() for item in await reports.files()]`. Excludes nested files and cloud directory markers. Results are objects, not strings or content bytes.

Call `await item.info()` on a file returned by `files()` or `allFiles()` to read its timestamps in the application timezone.

Local listings exclude only internal staging names ending in `.<16 lowercase hexadecimal characters>.tmp`. Ordinary application files such as `report.tmp` remain visible, including in recursive listings.

For S3, Azure and Google Cloud, listing `reports` requests keys under `reports/`. A sibling such as `reports-old/archive.txt` is outside that prefix. Listing the root uses an empty prefix. On cancellation Orionis waits for the blocking SDK call to finish, so a timeout can take longer than the configured deadline.

```python
from orionis.storage.contracts import IDirectory


async def direct_files(folder: IDirectory):
    return [entry.path() for entry in await folder.files()]
```

<a id="directory-allfiles"></a>

### `async allFiles() -> list[IFile]`

Lists sorted file references throughout the subtree. Example: `keys = [item.path() for item in await reports.allFiles()]`. The complete list is materialized: no public pagination/cursor parameter exists. Backend list failures propagate.

```python
from orionis.storage.contracts import IDirectory


async def all_exports(folder: IDirectory):
    return [entry.path() for entry in await folder.allFiles()]
```

<a id="directory-directories"></a>

### `async directories() -> list[IDirectory]`

Lists sorted direct-child directory references. Example: `folders = [item.path() for item in await reports.directories()]`. Object stores derive them from markers and key prefixes.

```python
from orionis.storage.contracts import IDirectory


async def direct_children(folder: IDirectory):
    return [child.path() for child in await folder.directories()]
```

<a id="directory-alldirectories"></a>

### `async allDirectories() -> list[IDirectory]`

Lists sorted directory references at every descendant depth, excluding the queried directory itself. Example: `folders = [item.path() for item in await reports.allDirectories()]`. Built-in drivers return empty lists for empty/nonexistent trees; authorization/connectivity failures are not suppressed.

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

For `reports/summary.txt` and `reports/2026/annual.txt`, `files()` lists only the first; `allFiles()` lists both. Returned paths remain relative to the **disk root**, not the queried directory.

<a id="directory-delete"></a>

### `async delete() -> bool`

Recursively deletes the directory and descendants. Example: `removed = await disk.directory("reports/obsolete").delete()`. An absent target/cloud prefix with no objects returns `False`. Cloud failures can leave partial work. No dry-run or recursive parameter exists.

:::caution[The root is a valid target]
`await disk.directory().delete()` targets the entire disk. Local removes its root directory; memory clears contents and explicit directories; cloud removes objects from the configured bucket/container scope, retaining the bucket/container. There is no confirmation or root protection. Delete an explicit, application-controlled subtree when removing a business resource.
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

## Handle failures at the operation boundary

`StoragePathException` identifies rejected logical paths; `StorageFileNotFoundException` identifies missing files; `UnsupportedStorageOperationException` identifies unsupported capabilities, modes, visibility levels or hash algorithms where validated. All inherit from `StorageException`.

Catch the relevant failure rather than treating `exists()` as a guarantee. OS permissions, file/directory collisions and SDK failures can remain native exceptions. A stored file and a database row do not share a transaction: coordinate their lifecycle in application code.

Continue with [disk configuration and drivers](/en/storage/disks-and-drivers), [streams and uploads](/en/storage/streaming-and-uploads), or the [Storage overview](/en/storage).

<a id="run-a-complete-isolated-file-lifecycle"></a>

## Optional check: Run a complete isolated file lifecycle

The command uses a real local directory and an independent memory disk. It creates every required source, checks results and removes only its own `TemporaryDirectory`; it does not change application files or require cloud credentials or a database.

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

Expected output: `files: UTF-8, snapshots, paths, relocation, listings and cleanup: OK`. Temporary filesystem paths vary by machine. The local constructor creates its root; constructing a file reference creates neither the file nor its parent directory. The URL uses a reserved example hostname and is only a string: the command publishes no HTTP server.

The reference below retains focused application fragments for each API. They run inside a booted application with its configured disks, and explicitly pin the deferred facade before synchronous selection. A fragment reading or moving `reports/annual.txt` assumes you saved that exact key first; these fragments are independent reference illustrations, while the optional verification command creates all of its own inputs. Do not run `asyncio.run()` inside an existing controller or command: await the operation there.

`disk()`, `name()`, `file()`, `directory()` and `path()` are synchronous. Await I/O methods. `readStream()` returns an async iterator and `open()` an async context manager; do not await those factories themselves. Persist the disk name and `file.path()` together, rather than a host-specific absolute path.
