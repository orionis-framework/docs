---
title: "Attachments from Storage"
description: "Declare Storage files as attachments, select filenames and MIME types, and control reading and resource ownership."
editUrl: true
lastUpdated: false
---

Mail attachments declare files from Storage. They are validated when declared and read later during message preparation, before the transport runs. The same declaration can use a local or cloud disk through the Storage contract.

<a id="attachment"></a>

From your existing application root, see the [application context guide](/en/mail#mail-demo), using the existing configured runtime. The following components run inside that application; `Content`, `Envelope` and `Attachment` declarations can also be constructed without booting it.

## Attachment: declaration and fields

`Attachment` is exported from `orionis.mail`. It is an immutable dataclass accepting keyword-only arguments:

```text
Attachment(
    *,
    path: str,
    disk: str | None = None,
    name: str | None = None,
    mime_type: str | None = None,
)
```

| Field | Purpose and default |
|---|---|
| `path` | Required. Logical file path within the disk, normalized using Storage rules. |
| `disk` | `None` selects Storage's default disk. A string selects a configured disk and cannot be blank. |
| `name` | `None` uses the final path segment as the visible filename. Explicit names must be safe basenames without directories. |
| `mime_type` | `None` lets Storage metadata and inference choose. Explicit values must be parameter-free `type/subtype` pairs and are lowercased. |

```python
from orionis.mail import Attachment


report = Attachment(
    path="reports/monthly.csv",
    disk="local",
    name="monthly-report.csv",
    mime_type="text/csv",
)
```

The visible name does not rename or copy the original file. A valid declaration can refer to a file that does not yet exist; backend access is checked when preparing the send.

Path normalization does not authorize access to a user's documents. Resolve the disk and path from trusted data, verify that the recipient may receive that file and validate uploads before persisting them. Mail does not infer those rules from a client-provided `path`.

<a id="attachment-fromstorage"></a>

## fromStorage(): the available factory

```text
Attachment.fromStorage(
    path: str,
    *,
    disk: str | None = None,
    name: str | None = None,
    mime_type: str | None = None,
) -> Attachment
```

This class factory returns the same validated declaration as the constructor:

```python
from orionis.mail import Attachment


report = Attachment.fromStorage(
    "reports/monthly.csv",
    disk="local",
    name="monthly-report.csv",
    mime_type="text/csv",
)
```

Calling it neither reads the file, downloads a cloud object, nor materializes its bytes. `fromStorage()` is `Attachment`'s only native factory.

## Save and attach through facades

This service creates a file using Storage and selects the file transport to preview mail locally:

```python
from orionis.mail import Attachment, MailResult
from orionis.support.facades import Mail, Storage


class ReportPreview:
    """Create a CSV in Storage and store a message containing its bytes."""

    async def save(self) -> MailResult:
        """Store a message carrying the generated report.

        Returns
        -------
        MailResult
            Local publication outcome after Storage bytes have been read.
        """
        storage = await Storage.resolve()
        report = await storage.disk("local").put(
            "reports/monthly.csv",
            "month,total\nJanuary,120\n",
        )
        mail = await Mail.resolve()
        return await (
            mail.mailer("file")
            .fromAddress("reports@example.com")
            .to("reader@example.com")
            .subject("Monthly report")
            .attach(Attachment.fromStorage(
                report.path(),
                disk="local",
                name="monthly-report.csv",
                mime_type="text/csv",
            ))
            .raw("The report is attached.")
        )
```

Managers are resolved before calling synchronous selection methods. The example retains the report in Storage; Mail does not delete its source. The resulting `.eml` contains complete bytes and can be inspected without contacting an SMTP server.

## Bytes, streams, and other sources

| Available source | Implemented integration |
|---|---|
| Logical Storage path | `Attachment(...)` or `Attachment.fromStorage(...)`. |
| Generated `bytes` or text | Save with `disk.put(...)` or `file.write(...)`, then declare its path. |
| Asynchronous byte producer | Persist through `file.writeStream(...)`, then attach the Storage file. |
| HTTP upload | Validate and persist through the [Storage upload API](/en/storage/streaming-and-uploads) before declaring it. |
| External native path, open handle, or URL | No direct factory accepts these sources. Import content into a configured disk before attaching it. |

`attach()` takes an `Attachment` instance; `bytes`, `File`, `Path`, and stream objects are not automatically converted. There are no `fromBytes()`, `fromPath()`, `fromStream()`, or `fromUrl()` methods in this API.

```python
from orionis.storage.contracts import IFile


async def save_preview(report: IFile):
    saved = await report.write(b"id,total\n42,80\n", visibility="private")
    return saved.path()
```

### Injection and temporary working files

This component receives both services through its constructor, generates CSV chunks, and removes its working file when the operation finishes:

```python
from collections.abc import AsyncIterator
from uuid import uuid4
from orionis.mail import Attachment, MailResult
from orionis.mail.contracts import IMailManager
from orionis.storage.contracts import IStorageManager


async def report_chunks() -> AsyncIterator[bytes]:
    """Yield the generated report as binary chunks.

    Yields
    ------
    bytes
        One CSV header or data row.
    """
    yield b"id,total\n"
    yield b"1,120\n"


class GeneratedReportPreview:
    """Create a working CSV and release it after message preparation."""

    def __init__(self, mail: IMailManager, storage: IStorageManager) -> None:
        """Store the data and dependencies needed by the notification.

        Parameters
        ----------
        mail : IMailManager
            Configured mail manager supplied by the container.
        storage : IStorageManager
            Storage manager selecting the report's disk.

        Returns
        -------
        None
            Retain inputs without sending a message.
        """
        self.mail = mail
        self.storage = storage

    async def save(self) -> MailResult:
        """Store a message carrying the generated report.

        Returns
        -------
        MailResult
            Local publication outcome after Storage bytes have been read.
        """
        report = self.storage.disk("local").file(f"mail-work/{uuid4().hex}.csv")
        try:
            await report.writeStream(report_chunks())
            return await (
                self.mail.mailer("file")
                .fromAddress("reports@example.com")
                .to("reader@example.com")
                .subject("Generated report")
                .attach(Attachment.fromStorage(
                    report.path(),
                    disk="local",
                    name="report.csv",
                    mime_type="text/csv",
                ))
                .raw("The generated report is attached.")
            )
        finally:
            await report.delete()
```

Cleanup belongs to the component that created the file. Deletion errors can propagate; this is neither a mail transaction nor a delivery rollback. For retries, retain the source or ensure it can be regenerated. See [Storage contexts and temporary files](/en/storage/temporary-files-and-contexts).

## Attachments in a Mailable

Return a sequence from the **synchronous** `attachments()` method:

```python
from orionis.mail import Attachment, Content, Envelope, Mailable


class MonthlyReportMail(Mailable):
    """Declare a monthly report notification with one Storage attachment."""

    def envelope(self) -> Envelope:
        """Declare the message subject and recipient options.

        Returns
        -------
        Envelope
            Headers augmented by explicit sending options.
        """
        return Envelope(subject="Monthly report")

    def content(self) -> Content:
        """Declare the notification's literal bodies or template context.

        Returns
        -------
        Content
            Content rendered only when the message is prepared.
        """
        return Content(
            text="The report is attached.",
            html="<p>The report is attached.</p>",
        )

    def attachments(self) -> tuple[Attachment, ...]:
        """Declare the Storage files to read during message preparation.

        Returns
        -------
        tuple[Attachment, ...]
            Deferred attachment declarations in their MIME order.
        """
        return (
            Attachment.fromStorage(
                "reports/monthly.csv",
                disk="local",
                mime_type="text/csv",
            ),
        )
```

The send must supply a sender and recipients through configuration or a manager chain. Mailable attachments precede those added through `.attach(...)`, retaining their order. They are not deduplicated: declaring the same file twice produces two MIME parts. See [message composition](/en/mail/composing-mail).

## Reading, MIME, and resource ownership

During preparation, the composer selects `storage.disk(attachment.disk).file(attachment.path)`. Without an explicit MIME type, it queries `file.mimeType()`; if the driver reports that operation unsupported, preparation continues without that metadata.

MIME selection follows this priority:

1. Explicit declaration `mime_type`.
2. Storage-provided type.
3. Type inferred from the visible attachment filename.
4. `application/octet-stream` when none is available.

Storage metadata must also be a valid `type/subtype` pair; invalid metadata fails rather than being treated as missing. This selection does not verify that the bytes match the declared type.

The composer opens the file with `open("rb")`, reads every byte, and closes the stream. Empty files are valid attachments. Opening, reading, metadata, or closure errors interrupt preparation with `MailAttachmentException`; no transport is opened for that message.

Mail creates and closes its own stream rather than taking ownership of a handle you opened. Reading does not delete or move the source. If the caller is canceled, Mail waits for its owned reading task to finish and release the stream before propagating cancellation.

Even if generated or stored in chunks, composition **materializes every attachment and the final MIME in memory**. It is not a chunked SMTP transfer from Storage. Apply attachment-count and combined-size limits in the application before preparation, allowing for MIME encoding overhead and server limits. For large documents, consider an authorized download link with suitable access control and validity.

```python
from orionis.storage.contracts import IStorageManager


async def inspect_attachment(storage: IStorageManager):
    report = storage.disk("local").file("reports/42.pdf")
    async with report.open("rb") as stream:
        signature = await stream.read(4)
    return await report.mimeType(), signature
```

### Safe metadata

Paths are logically normalized, rejecting escapes above the disk root and forbidden characters. Visible names must be nonempty basenames: separators `/`, `\`, `:`, the names `.`/`..`, and control characters are rejected. MIME parameters such as `text/plain; charset=utf-8` are unsupported.

## Inline image and CID limits

Every part is generated with `Content-Disposition: attachment` and a filename. There are no `disposition`/`cid` fields, no generated `Content-ID`, and no `inline()` method. Attaching an image does not make an HTML reference such as `cid:logo` a working embedded image.

For a remote HTML image, use an accessible HTTP URL and publish the resource separately, for example through a public Storage disk. The mail client decides whether to load remote images; Mail neither creates that URL nor grants access. A custom transport receives already-composed MIME, so registering one does not itself add inline composition support.

<a id="run-a-complete-attachment-from-storage"></a>

## Optional check: Run a complete attachment from Storage

From your existing application root, add this complete module as `app/console/commands/mail_attachments_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis mail:attachments-demo`. The command receives services from the active container; it neither starts nor closes another application. It selects the configured `file` mailer and retains its output for inspection. It uses your configured `local` disk; if your application uses another name, update the selector and attachment `disk=` declarations consistently. Only the example UUID source files are created and deleted.

```python
# ruff: noqa: PLR2004, S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

from email import policy
from email.parser import BytesParser
from uuid import uuid4

from orionis.console.base import BaseCommand
from orionis.mail import Attachment, Content, MailStatus
from orionis.mail.contracts import IMailManager
from orionis.mail.exceptions import MailAttachmentException
from orionis.storage.contracts import IStorageManager


class MailAttachmentsDemoCommand(BaseCommand):
    """Inspect attachments from the configured Storage disk."""

    signature: str = "mail:attachments-demo"
    description: str = "Inspect attachments from the configured Storage disk."
    timestamps: bool = False

    async def handle(self, storage: IStorageManager, mail: IMailManager) -> int:
        """Inspect attachments from the configured Storage disk.

        Parameters
        ----------
        storage : IStorageManager
            Configured Storage manager supplied by the existing application.
        mail : IMailManager
            Native mail manager supplied by the existing application.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        report = Attachment.fromStorage(
            f"docs-mail/{uuid4().hex}.csv",
            disk="local",
            name="report.csv",
            mime_type="text/csv",
        )
        disk = storage.disk("local")
        payload = b"month,total\nJanuary,120\n"
        source = None
        empty = None
        try:
            source = await disk.put(report.path, payload)
            empty = await disk.put(f"docs-mail/{uuid4().hex}.bin", b"")
            branch = (
                mail.mailer("file")
                .fromAddress("reports@example.test")
                .to("reader@example.test")
            )
            result = (
                await branch.subject("Monthly report")
                .attach(report)
                .attach(Attachment.fromStorage(empty.path(), disk="local"))
                .send(
                    Content(
                        text="The report is attached.",
                        html="<p>The report is attached.</p>",
                    ),
                )
            )
            assert result.status is MailStatus.STORED
            assert result.file_path is not None
            mime = BytesParser(policy=policy.default).parsebytes(
                result.file_path.read_bytes(),
            )
            assert mime.get_content_type() == "multipart/mixed"
            parts = tuple(mime.iter_attachments())
            assert len(parts) == 2
            assert parts[0].get_filename() == "report.csv"
            assert parts[0].get_content_type() == "text/csv"
            assert parts[0].get_payload(decode=True) == payload
            assert parts[1].get_payload(decode=True) == b""
            assert await source.exists()
            await source.delete()
            await empty.delete()
            assert result.file_path.is_file()
            try:
                await branch.attach(report).raw("Try reading the deleted source")
            except MailAttachmentException as error:
                assert error.__cause__ is not None  # noqa: PT017
            else:
                message = "A missing attachment must fail before transport"
                raise AssertionError(message)
            for options in (
                {"path": "../secret.txt"},
                {"path": "x", "name": "dir/x"},
                {"path": "x", "mime_type": "text/plain; charset=utf-8"},
            ):
                try:
                    Attachment(**options)
                except MailAttachmentException:
                    pass
                else:
                    message = "Unsafe attachment metadata must be rejected"
                    raise AssertionError(message)
            print("attachments: two parts, exact bytes, empty file and MIME verified")
            print(
                "source deletion: stored message retained; missing source: no "
                "publication",
            )
        finally:
            if source is not None and await source.exists():
                await source.delete()
            if empty is not None and await empty.exists():
                await empty.delete()
        return 0
```

Run `uv run orionis mail:attachments-demo`. It should exit with code zero and print the checks described in its code. Published `.eml` files remain under your application retention policy; the command changes neither the default mailer nor SMTP settings. Composition errors occur before invoking the transport.
