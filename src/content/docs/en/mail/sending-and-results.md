---
title: "Sending messages and handling results"
description: "Complete MailManager, PendingMail, and Message APIs: fluent composition, callbacks, terminal overloads, delivery results, and concurrency."
editUrl: true
lastUpdated: false
---

From your existing application root, see the [application context guide](/en/mail#mail-demo), using Orionis. A terminal method starts the operation when awaited: building `.to(...)` or `.subject(...)` alone sends nothing.

## Facade, manager, and independent chains

Import `Mail` from `orionis.support.facades`. `MailProvider` is an **eager** core provider: it registers singleton `MailComposer` and `IMailManager` services, then pins the facade during normal application startup. It does not open SMTP connections or validate every configured mailer at boot.

`manager = await Mail.resolve()` retrieves the manager explicitly and makes the examples usable even when custom startup has not pinned the facade. Do this before relying on a first synchronous facade builder. Before pinning, `Mail.to(...)` can produce a deferred dispatcher rather than a `PendingMail` that supports chaining.

`MailManager` inherits the eleven public fluent/terminal methods of `PendingMail` and adds `extend`. A fluent call returns a **new `PendingMail`**, leaving the manager and the previous chain unchanged. Save the return value or chain the call. Calling `base.to(...)` and discarding its result does not add recipients to `base`.

A `Message` received by a callback behaves differently: its seven mutators update that operation's configuration and return the **same `Message`**. It has no terminal send methods or body setters.

For constructor/method injection of `IMailManager`, see [manager and injection](/en/mail/manager-and-injection).

## Fluent API: headers, recipients, and attachments

The signatures omit `self`. Each operation is synchronous. The `MailManager`/`PendingMail` signature returns `PendingMail`; where listed, the corresponding `Message` signature returns `Self`. That distinction changes how you retain the result, not the mailbox validation rules.

The recipient alias is:

```text
Recipients = str | Address | list[str | Address] | tuple[str | Address, ...]
```

Use one mailbox such as `"ana@example.com"`, an `Address("ana@example.com", "Ana")`, or a list/tuple of such values. A comma-separated string, display-name syntax inside the address string, a set, or a generator is not a recipient collection. `name` is accepted only with a single string mailbox; combining it with an `Address` or collection raises `MailCompositionException`.

Addresses normalize domains to lowercase IDNA form and preserve local-part case. Recipient lists are deduplicated by the normalized mailbox while preserving their first declaration. The final transport union contains To, Cc, and Bcc; Reply-To is excluded. An address cannot be both visible (To/Cc) and Bcc in the final envelope.

<a id="manager-mailer"></a>
<a id="pending-mailer"></a>

### `mailer`: select a configuration entry

```text
mailer(name: str) -> PendingMail
```

`name` is required. It selects a key under `mail.mailers`, not necessarily a driver name. For example, a configured `archive` mailer may use the `file` driver. The last selection on a derived chain wins; an unselected chain uses `mail.default` when sent.

A non-string or blank name raises `MailConfigurationException` immediately. A nonblank name is retained exactly, without trimming or case normalization; an undefined entry fails when the terminal is awaited.

```python
from orionis.mail.contracts import IMailManager


async def preview_mailer(mail: IMailManager):
    preview = mail.mailer("file")
    return await preview.to("reader@example.com").raw("Report ready.")
```

<a id="manager-fromaddress"></a>
<a id="pending-fromaddress"></a>
<a id="message-fromaddress"></a>

### `fromAddress`: replace the sender

```text
fromAddress(address: str | Address, name: str | None = None) -> PendingMail
Message.fromAddress(address: str | Address, name: str | None = None) -> Self
```

`address` is required; `name` defaults to `None`. Sets both the From header and transport sender. The last explicit sender replaces the previous one. The global `mail.from_address` is used only when the final envelope has none.

Invalid mailboxes or ambiguous names raise `MailCompositionException`. The framework needs one final sender before preparing a message.

```python
from orionis.mail.contracts import IMailManager


async def preview_fromaddress(mail: IMailManager):
    preview = mail.mailer("file").fromAddress("team@example.com", "Team")
    return await preview.to("reader@example.com").raw("Report ready.")
```

<a id="manager-to"></a>
<a id="pending-to"></a>
<a id="message-to"></a>

### `to`: append primary recipients

```text
to(addresses: Recipients, name: str | None = None) -> PendingMail
Message.to(addresses: Recipients, name: str | None = None) -> Self
```

Appends the required `addresses` instead of replacing previous To recipients. `name=None` follows the single-string rule above. You can call `to` repeatedly or supply one list/tuple. Mailbox validation failures raise `MailCompositionException`.

```python
from orionis.mail.contracts import IMailManager


async def preview_to(mail: IMailManager):
    preview = mail.mailer("file").to("reader@example.com")
    return await preview.raw("Report ready.")
```

<a id="manager-cc"></a>
<a id="pending-cc"></a>
<a id="message-cc"></a>

### `cc`: append visible copies

```text
cc(addresses: Recipients, name: str | None = None) -> PendingMail
Message.cc(addresses: Recipients, name: str | None = None) -> Self
```

Appends Cc recipients using the same accepted inputs and validation as `to`. They appear in the MIME Cc header and belong to the transport recipient union.

```python
from orionis.mail.contracts import IMailManager


async def preview_cc(mail: IMailManager):
    preview = mail.mailer("file").cc("reviewer@example.com")
    return await preview.to("reader@example.com").raw("Report ready.")
```

<a id="manager-bcc"></a>
<a id="pending-bcc"></a>
<a id="message-bcc"></a>

### `bcc`: append hidden recipients

```text
bcc(addresses: Recipients, name: str | None = None) -> PendingMail
Message.bcc(addresses: Recipients, name: str | None = None) -> Self
```

Appends hidden transport recipients. The composer does not write a Bcc header into the MIME bytes. A Bcc-only message is valid: To is not mandatory if Cc or Bcc provides recipients.

A visible/Bcc collision in the merged envelope raises `MailCompositionException` at sending. Avoid exposing `MailResult.recipients` indiscriminately: it includes hidden recipients.

```python
from orionis.mail.contracts import IMailManager


async def preview_bcc(mail: IMailManager):
    preview = mail.mailer("file").bcc("audit@example.com")
    return await preview.to("reader@example.com").raw("Report ready.")
```

<a id="manager-replyto"></a>
<a id="pending-replyto"></a>
<a id="message-replyto"></a>

### `replyTo`: append reply destinations

```text
replyTo(addresses: Recipients, name: str | None = None) -> PendingMail
Message.replyTo(addresses: Recipients, name: str | None = None) -> Self
```

Appends mailboxes to the Reply-To header. These mailboxes do not receive the original message unless also declared in To, Cc, or Bcc. Accepted inputs, `name=None`, and validation are the same as `to`.

```python
from orionis.mail.contracts import IMailManager


async def preview_replyto(mail: IMailManager):
    preview = mail.mailer("file").replyTo("support@example.com")
    return await preview.to("reader@example.com").raw("Report ready.")
```

<a id="manager-subject"></a>
<a id="pending-subject"></a>
<a id="message-subject"></a>

### `subject`: replace the subject

```text
subject(value: str) -> PendingMail
Message.subject(value: str) -> Self
```

`value` is required. The last value wins, including an intentionally empty string. Subject text is literal; it is not a template. Non-string values or control characters, including CR/LF, raise `MailCompositionException`.

```python
from orionis.mail.contracts import IMailManager


async def preview_subject(mail: IMailManager):
    preview = mail.mailer("file").subject("Report ready")
    return await preview.to("reader@example.com").raw("Report ready.")
```

<a id="manager-attach"></a>
<a id="pending-attach"></a>
<a id="message-attach"></a>

### `attach`: append a deferred storage attachment

```text
attach(attachment: Attachment) -> PendingMail
Message.attach(attachment: Attachment) -> Self
```

`attachment` must be an `Attachment` declaration; a path string alone raises `MailCompositionException`. Repeated calls append attachments in order. Declarations validate logical storage paths and metadata without opening a file. The file is read during the awaited terminal; an unreadable attachment produces `MailAttachmentException` before transport.

This complete service demonstrates all eight fluent methods, including a file created through `Storage`:

```python
from orionis.mail import Address, Attachment, Content, MailResult
from orionis.support.facades import Mail, Storage


class MonthlyReportService:
    """Publish a multipart report with every fluent envelope option."""

    async def publish(self) -> MailResult:
        """Create and publish a synthetic report with an attachment.

        Returns
        -------
        MailResult
            File-publication outcome including every intended recipient.
        """
        storage = await Storage.resolve()
        await storage.disk("local").file("reports/monthly.txt").write(
            "Monthly total: 42\n",
        )
        manager = await Mail.resolve()
        return await (
            manager.mailer("file")
            .fromAddress(Address("reports@example.com", "Example Reports"))
            .to(["ana@example.com", Address("luis@example.com", "Luis")])
            .cc("audit@example.com")
            .bcc("archive@example.com")
            .replyTo("support@example.com", "Support")
            .subject("Monthly report")
            .attach(
                Attachment.fromStorage(
                    "reports/monthly.txt",
                    disk="local",
                    name="monthly-report.txt",
                    mime_type="text/plain",
                ),
            )
            .send(
                Content(
                    text="Your report is attached.",
                    html="<p>Your report is attached.</p>",
                ),
            )
        )
```

The `local` disk must be configured. Its logical path is not a process-relative filesystem path. For disk selection, filenames, MIME precedence, and streams, see [attachments](/en/mail/attachments).

```python
from orionis.mail.contracts import IMailManager
from orionis.mail import Attachment


async def preview_attach(mail: IMailManager):
    preview = mail.mailer("file").attach(Attachment.fromStorage("reports/42.pdf", disk="local"))
    return await preview.to("reader@example.com").raw("Report ready.")
```

## Terminal methods

These methods are asynchronous and return `MailResult`. Building a chain performs no rendering, attachment reads, or transport I/O. Awaiting a terminal starts that work; each terminal call is a separate send, even when the same chain or Mailable is reused.

<a id="manager-send"></a>
<a id="pending-send"></a>

### `send`: Mailable, view, or Content

The three supported overloads are:

```text
async send(mailable: Mailable | type[Mailable], /) -> MailResult
async send(
    view: str, /,
    data: Mapping[str, object] | None = None,
    callback: MessageCallback | None = None,
) -> MailResult
async send(
    content: Content, /, *,
    callback: MessageCallback | None = None,
) -> MailResult
```

The first argument is positional-only. The runtime implementation distinguishes omitted optional arguments with `MISSING`:

```text
async send(
    value: Mailable | type[Mailable] | str | Content, /,
    data: object = MISSING,
    callback: object = MISSING,
) -> MailResult
```

| First argument | Context | Callback |
| --- | --- | --- |
| Mailable instance | Owned by `content()`; extra `data` is rejected. | Rejected, even `callback=None`. |
| Mailable class | Constructed per send through the application container. | Rejected, even `callback=None`. |
| View name string | Optional mapping with string keys; `None` means an empty context. | Optional sync/async configurator. |
| `Content` | Already owned by the content object; extra `data` is rejected, even `None`. | Pass using `callback=...`. |

Invalid types or argument combinations raise `MailCompositionException`. Do not pass `data=None` with a Mailable or Content merely to fill an argument position.

```python
from orionis.mail.contracts import IMailManager
from orionis.mail import Mailable


async def send_preview(mail: IMailManager, notice: Mailable):
    return await mail.mailer("file").to("reader@example.com").send(notice)
```

#### Send a reusable declaration or its class

```python
from orionis.mail import Content, Envelope, MailResult, Mailable
from orionis.support.facades import Mail


class StatusMail(Mailable):
    """Declare a reusable service-status message."""

    def envelope(self) -> Envelope:
        """Declare the service-status sender and subject.

        Returns
        -------
        Envelope
            Reusable envelope without operation-specific recipients.
        """
        return Envelope(
            from_address="status@example.com",
            subject="Service status",
        )

    def content(self) -> Content:
        """Declare the literal service-status body.

        Returns
        -------
        Content
            Plain text for the reusable message.
        """
        return Content(text="All systems operational.")


class StatusNotificationService:
    """Publish instance and container-built status declarations."""

    async def fromInstance(self, recipient: str) -> MailResult:
        """Publish an existing status declaration.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.

        Returns
        -------
        MailResult
            File-publication outcome for the supplied recipient.
        """
        manager = await Mail.resolve()
        return await manager.mailer("file").to(recipient).send(StatusMail())

    async def fromContainer(self, recipient: str) -> MailResult:
        """Build and publish a status declaration through the container.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.

        Returns
        -------
        MailResult
            File-publication outcome for a fresh declaration.
        """
        manager = await Mail.resolve()
        return await manager.mailer("file").to(recipient).send(StatusMail)
```

Passing an instance uses it as supplied. Passing a class asks `app.build` for a fresh Mailable, allowing constructor injection; construction failures are wrapped as `MailCompositionException` with their cause. A standalone `PendingMail` without a Mailable builder cannot resolve a class.

`envelope()`, `content()`, and `attachments()` are synchronous declarations returning `Envelope`, `Content`, and a `Sequence[Attachment]` respectively. An async declaration is rejected. Prepare business data before creating an instance when its constructor requires values such as an order number. See [composing reusable mail](/en/mail/composing-mail).

```python
from orionis.mail import Mailable


def attachment_names(notice: Mailable):
    return [item.path for item in notice.attachments()]
```

#### Send an HTML view

With the default view path, create `resources/views/emails/welcome.html`:

```html
<p>Hello, {{ name }}.</p>
```

Then send the view identifier and explicit context:

```python
from orionis.mail import MailResult
from orionis.support.facades import Mail


class WelcomeNotificationService:
    """Render and publish a welcome HTML template."""

    async def publish(self, recipient: str, name: str) -> MailResult:
        """Render the welcome template with the supplied name.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.
        name : str
            Display value supplied to the welcome template.

        Returns
        -------
        MailResult
            File-publication outcome for the rendered HTML message.
        """
        manager = await Mail.resolve()
        return await (
            manager.mailer("file")
            .fromAddress("welcome@example.com")
            .to(recipient)
            .subject("Welcome")
            .send("emails.welcome", {"name": name})
        )
```

A string passed to `send` identifies an HTML view, not a literal body. The composer calls the configured view engine without constructing an HTTP response. Missing templates or rendering failures become `MailCompositionException`. See [content and views](/en/mail/content-and-views) for text templates, context snapshots, and alternatives.

#### Send explicit Content

```python
from orionis.mail import Content, MailResult
from orionis.support.facades import Mail


class AccountNotificationService:
    """Publish explicit plain-text and HTML alternatives."""

    async def publish(self, recipient: str) -> MailResult:
        """Publish a message with explicit text and HTML bodies.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.

        Returns
        -------
        MailResult
            File-publication outcome for both MIME alternatives.
        """
        manager = await Mail.resolve()
        return await (
            manager.mailer("file")
            .fromAddress("accounts@example.com")
            .to(recipient)
            .subject("Account ready")
            .send(
                Content(
                    text="Your account is ready.",
                    html="<p>Your account is ready.</p>",
                ),
            )
        )
```

`Content` allows at most one declaration per body type: HTML is `view` or `html`; plain text is `text_view` or `text`. At least one body is required, but an empty literal string is valid. Supplying both text and HTML creates MIME alternatives.

<a id="manager-raw"></a>
<a id="pending-raw"></a>

### `raw`: literal plain text

```text
async raw(text: str, callback: MessageCallback | None = None) -> MailResult
```

`text` is required; `callback=None` is optional. The text is never interpreted as a template, including strings containing `{{ ... }}`. It follows the same configuration, preparation, callback, and transport pipeline as `send(Content(text=...))`. An invalid body or callback raises `MailCompositionException`.

```python
from orionis.mail.contracts import IMailManager


async def preview_text(mail: IMailManager):
    return await mail.mailer("file").to("reader@example.com").raw("Your report is ready.")
```

<a id="manager-html"></a>
<a id="pending-html"></a>

### `html`: literal HTML

```text
async html(html: str, callback: MessageCallback | None = None) -> MailResult
```

`html` is required; `callback=None` is optional. Sends literal HTML without template rendering or automatic creation of a plain-text alternative. For untrusted variables, use a view with the configured escaping policy.

```python
from orionis.mail import MailResult
from orionis.support.facades import Mail


class LiteralNotificationService:
    """Publish literal bodies without template rendering."""

    async def plain(self, recipient: str) -> MailResult:
        """Publish plain text while retaining literal template syntax.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.

        Returns
        -------
        MailResult
            File-publication outcome for the plain-text message.
        """
        manager = await Mail.resolve()
        return await (
            manager.mailer("file")
            .fromAddress("notices@example.com")
            .to(recipient)
            .raw("Literal template syntax: {{ name }}")
        )

    async def rich(self, recipient: str) -> MailResult:
        """Publish literal HTML without creating a text alternative.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.

        Returns
        -------
        MailResult
            File-publication outcome for the HTML message.
        """
        manager = await Mail.resolve()
        return await (
            manager.mailer("file")
            .fromAddress("notices@example.com")
            .to(recipient)
            .html("<p>Your export is ready.</p>")
        )
```

## Callbacks and the Message configurator

A direct-send callback receives exactly one operation-local `Message` initialized from its pending chain. It runs once before mailer resolution, rendering, or transport. A synchronous callback can return `None` or that same `Message`. If its result is awaitable, Orionis awaits it and applies the same return rule.

```text
MessageCallback = Callable[
    [Message],
    Message | Awaitable[Message | None] | None,
]
```

Returning `False` does not cancel sending: it is a `MailCompositionException`. Returning another `Message` or any other value also fails. An existing `MailCompositionException` propagates unchanged; other ordinary callback exceptions are wrapped as `MailCompositionException` with their cause. Cancellation propagates instead of being converted.

This callback uses every `Message` mutator; each returns the same configurator:

```python
from orionis.mail import Attachment, MailResult, Message
from orionis.support.facades import Mail, Storage


class CallbackNotificationService:
    """Configure one report send using its mutable Message."""

    async def publish(self, recipient: str) -> MailResult:
        """Create a report and configure its send with a callback.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.

        Returns
        -------
        MailResult
            File-publication outcome for the report attachment.
        """
        storage = await Storage.resolve()
        await storage.disk("local").file("reports/summary.txt").write(
            "Summary total: 42\n",
        )

        def configure(message: Message) -> Message:
            """Set headers and attach the report on this operation.

            Parameters
            ----------
            message : Message
                Mutable configurator exclusive to the current direct send.

            Returns
            -------
            Message
                The same configurator containing the report declarations.
            """
            return (
                message.fromAddress("reports@example.com", "Reports")
                .to(recipient)
                .cc("audit@example.com")
                .bcc("archive@example.com")
                .replyTo("support@example.com")
                .subject("Summary")
                .attach(
                    Attachment.fromStorage("reports/summary.txt", disk="local"),
                )
            )

        manager = await Mail.resolve()
        return await manager.mailer("file").raw("Summary attached.", configure)
```

An asynchronous callback can load operation-specific metadata before finalizing the message:

```python
from collections.abc import Awaitable, Callable

from orionis.mail import MailResult, Message
from orionis.support.facades import Mail


class AsyncCallbackNotificationService:
    """Load a subject before configuring one notification."""

    async def publish(
        self,
        recipient: str,
        load_subject: Callable[[], Awaitable[str]],
    ) -> MailResult:
        """Load the notification subject through an asynchronous callback.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.
        load_subject : Callable[[], Awaitable[str]]
            Asynchronous callable returning the notification subject.

        Returns
        -------
        MailResult
            File-publication outcome after the configurator completes.
        """
        async def configure(message: Message) -> None:
            """Load and apply the subject to the current configurator.

            Parameters
            ----------
            message : Message
                Mutable configurator exclusive to the current direct send.

            Returns
            -------
            None
                Configure the recipient and subject before preparation.
            """
            message.to(recipient).subject(await load_subject())

        manager = await Mail.resolve()
        return await (
            manager.mailer("file")
            .fromAddress("notices@example.com")
            .raw("Your notification is ready.", callback=configure)
        )
```

A callback can be a function, bound method, or callable object. It is not automatically resolved through the dependency container: capture dependencies or use a bound method of an injected service. Do not share the mutable `Message` between operations. A snapshot is detached before preparation, so later mutations do not alter the sent envelope.

## Merge rules and precedence

| Field | Repeated fluent calls | Direct-send callback | Mailable plus pending chain |
| --- | --- | --- | --- |
| Mailer | Last selection wins. | `Message` has no mailer setter. | Chain selects it; otherwise the global default applies. |
| Sender | Last explicit sender wins. | Overrides the chain sender. | Explicit chain sender overrides `envelope()`. Global sender only fills a remaining absence. |
| Subject | Last value wins, including `""`. | Overrides the chain subject. | Explicit chain subject overrides `envelope()`, including `""`. |
| To/Cc/Bcc/Reply-To | Append to the same collection. | Appends after the chain's entries. | Declared recipients first, then chain entries. |
| Attachments | Append in order. | Appends after chain attachments. | Mailable attachments first, then chain attachments. |
| Bodies/context | Supplied by the terminal. | No body/context setters. | Mailable owns `content()`; no extra data or callback accepted. |

There is no fluent method for clearing a recipient collection. Start a different chain when it needs different base recipients. Merging rebuilds an `Envelope`, so a visibility/Bcc conflict cannot bypass validation.

## What happens when you await a terminal

```mermaid
flowchart TD
    accTitle: Mail preparation and delivery lifecycle
    A["Await send / raw / html"] --> B["Resolve Mailable declarations or run direct callback"]
    B --> C["Resolve selected mailer and driver; fill missing global sender"]
    C --> D["Validate final sender and recipients"]
    D --> E["Render text, then HTML"]
    E --> F["Read attachments sequentially and close streams"]
    F --> G["Compose complete MIME bytes on a worker"]
    G --> H["Run transport factory; await it when necessary"]
    H --> I["Validate IMailTransport and await send"]
    I --> J["MailResult"]
```

Preparation completes before resolving a transport instance. Invalid declarations, failed views, or unreadable attachments do not open SMTP connections or publish mail files. The selected name and driver are checked before preparation; transport-specific settings are validated when its factory is invoked.

Native transports run blocking SMTP or file publication on workers. A shared factory can return a shared custom transport, but its implementation must isolate operation state. The manager itself retains no per-send envelope, content, or attachment payloads.

<a id="mail-result"></a>

## MailResult: interpret the actual outcome

All terminals return the same frozen, slotted result. Its keyword-only constructor is:

```text
MailResult(
    *,
    message_id: str,
    mailer: str,
    driver: str,
    status: MailStatus,
    recipients: tuple[str, ...],
    accepted_recipients: tuple[str, ...] = (),
    rejected_recipients: Mapping[str, tuple[int, str]] = <factory>,
    file_path: Path | None = None,
) -> None
```

| Field | Meaning |
| --- | --- |
| `message_id` | Message-ID generated during this send's MIME composition. |
| `mailer` | Selected configuration entry name. |
| `driver` | Transport implementation name. |
| `status` | Confirmed native outcome, described below. |
| `recipients` | Intended, deduplicated transport recipients, including Bcc. |
| `accepted_recipients` | SMTP-confirmed recipients; an empty tuple for file publication. |
| `rejected_recipients` | Read-only mapping `address -> (SMTP code, reason)`; empty for file publication. |
| `file_path` | Published `Path` for file results; `None` for SMTP. |

Recipient collections are copied to tuples. Rejections are copied into a read-only mapping; reasons are reduced to a bounded single line of at most 512 characters. The native SMTP transport redacts known credentials before constructing the result. Custom transports must also redact secrets; the result constructor does not know their credentials.

| Status | Confirmed evidence | Limit |
| --- | --- | --- |
| `MailStatus.ACCEPTED` / `"accepted"` | SMTP accepted every intended recipient. | Does not prove final mailbox delivery or reading. |
| `MailStatus.PARTIAL` / `"partial"` | SMTP accepted some recipients and rejected others. | A retry to everyone can duplicate already accepted mail. |
| `MailStatus.STORED` / `"stored"` | A complete `.eml` was published by the file transport. | No SMTP acceptance is claimed. |

If SMTP rejects every recipient, the native transport raises `MailTransportException` rather than returning a fourth status. There is no `failed` result status or built-in `success` helper.

Process the returned result in application logic without inventing an outcome:

```python
from orionis.mail import MailResult, MailStatus


class DeliverySummaryService:
    """Summarize a transport outcome without exposing recipients."""

    async def summarize(self, result: MailResult) -> dict[str, object]:
        """Report status and counts without disclosing recipient addresses.

        Parameters
        ----------
        result : MailResult
            Transport outcome returned by an awaited mail terminal.

        Returns
        -------
        dict[str, object]
            Outcome metadata for a suitably authorized application caller.
        """
        return {
            "message_id": result.message_id,
            "mailer": result.mailer,
            "driver": result.driver,
            "status": result.status.value,
            "accepted_count": len(result.accepted_recipients),
            "rejected_count": len(result.rejected_recipients),
            "needs_recipient_review": result.status is MailStatus.PARTIAL,
            "stored_path": str(result.file_path) if result.file_path else None,
        }
```

Keep recipient details and rejection diagnostics in appropriately scoped application records rather than exposing them in a public response.

These status guarantees describe native transports. `MailResult(...)` copies collections and sanitizes reasons but does not validate consistency between status, accepted/rejected recipients and path; manually constructing it does not prove delivery. A custom transport must supply coherent data reflecting its confirmed outcome. The manager trusts the return contract of `IMailTransport.send()` and adds no such validation.

Model a successful SMTP response in a unit test without contacting a server.

```python
from orionis.mail import MailResult, MailStatus

result = MailResult(
    message_id="<preview@example.com>",
    mailer="smtp",
    driver="smtp",
    status=MailStatus.ACCEPTED,
    recipients=("reader@example.com",),
    accepted_recipients=("reader@example.com",),
)
assert result.accepted_recipients == result.recipients
```

## Errors and cancellation

| Exception | Typical stage |
| --- | --- |
| `MailConfigurationException` | Invalid/unknown mailer, unregistered driver, invalid native transport settings, duplicate extension, or factory returning a non-`IMailTransport`. |
| `MailCompositionException` | Invalid addresses/headers/content, incompatible `send` arguments, invalid Mailable declarations, callback failure, view failure, or MIME encoding error. |
| `MailAttachmentException` | Invalid storage attachment declaration or failure opening, inspecting, reading, or closing its stream. Subclass of `MailCompositionException`. |
| `MailTransportException` | Native SMTP failure, total recipient rejection, or file publication failure. |
| `asyncio.CancelledError` | Cancellation remains cancellation; it is not converted to a mail failure result. |

These mail exceptions inherit from `MailException`. Custom callbacks, factories, and transports can execute application code; custom factory/transport exceptions are not universally normalized by the manager.

Cancellation during a callback stops the pipeline before transport. During an attachment read, the composer shields its owned storage task and waits for stream cleanup before propagating cancellation, so cancellation can take time.

Once a native SMTP/file worker is running, cancelling the awaiting coroutine does not stop that synchronous worker. A file may still be published or SMTP may already have accepted the message. Disconnection likewise does not prove non-delivery. There are no automatic retries, durable send records, idempotency keys, or `Mail.queue`/batch terminal methods. Decide retry and deduplication policy in application code; retain accepted/rejected recipient evidence for a partial outcome.

## Concurrent sends

Branch a reusable pending chain instead of mutating shared operation state:

```python
import asyncio

from orionis.mail import MailResult
from orionis.support.facades import Mail


class IndependentNotificationsService:
    """Publish independent recipient branches concurrently."""

    async def publish(self) -> list[MailResult]:
        """Publish two branches without mixing their recipients.

        Returns
        -------
        list[MailResult]
            Separate publication outcomes in the order supplied to gather.
        """
        manager = await Mail.resolve()
        base = (
            manager.mailer("file")
            .fromAddress("notices@example.com")
            .subject("Notice")
        )
        first = base.to("ana@example.com")
        second = base.to("luis@example.com")
        return await asyncio.gather(
            first.raw("Hello, Ana."),
            second.raw("Hello, Luis."),
        )
```

Both derivations retain their own recipients. Every awaited send invokes the transport factory; native SMTP uses one connection per message, and native file publication uses unique output files. There is no shared SMTP connection pool or automatic parallelization inside one preparation.

Reusing a Mailable does not mutate it in the framework. Its own declaration methods and any user objects captured in context must still be safe for concurrent access: owned containers are snapshotted, but arbitrary application objects retain their identity.

<a id="manager-extend"></a>

## extend: register a transport factory

```text
extend(driver: str, factory: TransportFactory) -> None

TransportFactory = Callable[
    [IApplication, Mapping[str, object]],
    IMailTransport | Awaitable[IMailTransport],
]
```

Register during provider startup, before concurrent sends. `driver` is a required, nonblank string retained exactly. `factory` is required and callable. Built-in `smtp`/`file` names and previously registered names cannot be replaced; invalid/duplicate registration raises `MailConfigurationException`.

Registration performs no I/O and does not invoke the factory. At sending, it receives the application and a snapshot of the selected mailer configuration, including `driver`: mappings are read-only, and lists, tuples and sets become immutable containers. Nested application objects retain their identity and may remain mutable. Its result is awaited when necessary and must implement `IMailTransport`. The factory runs per send; only its registration is retained.

An application startup component can receive its concrete factory and register it through the resolved manager:

```python
from orionis.mail.types import TransportFactory
from orionis.support.facades import Mail


class MailDriverRegistration:
    """Register one transport factory before application sends."""

    async def register(self, driver: str, factory: TransportFactory) -> None:
        """Register a factory on the resolved mail manager.

        Parameters
        ----------
        driver : str
            Unique implementation name referenced by a configured mailer.
        factory : TransportFactory
            Callable constructing a transport for one selected mailer.

        Returns
        -------
        None
            Retain the factory without constructing a transport.
        """
        manager = await Mail.resolve()
        manager.extend(driver, factory)
```

A configured mailer must then select that driver. The consumer facade stub intentionally focuses on composition and terminal methods; use the resolved manager or injected `IMailManager` for `extend`. See [transports and extensions](/en/mail/transports-and-extensions) for complete implementations.

## Operation snapshots and advanced construction

Normal application code obtains the manager through the facade or injection. These constructors describe the public components used by the pipeline; they do not boot an application or configure a transport.

<a id="manager-construction"></a>

### MailManager

```text
MailManager(app: IApplication, composer: MailComposer) -> None
```

Retains the application's configuration/container and shared composer, initializes an empty pending chain, and defers transport factories. The composer needs configured view and storage engines even for a send containing literal text and no attachments.

For an isolated integration test, supply the application and services owned by the fixture. In a controller, use the injected service.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.mail.manager import MailManager
from orionis.mail.composer import MailComposer


def preview_chain(app: IApplication, composer: MailComposer):
    manager = MailManager(app, composer)
    return manager.mailer("file").to("reader@example.com")
```

<a id="pending-construction"></a>

### PendingMail

```text
PendingMail(
    delivery: Delivery,
    options: MailOptions | None = None,
    mailable_builder: Callable[[type[Mailable]], Awaitable[Mailable]] | None = None,
) -> None

Delivery = Callable[
    [str | None, Envelope, Content, tuple[Attachment, ...]],
    Awaitable[MailResult],
]
```

`delivery` is required and owns the actual preparation/transport pipeline. `options=None` creates empty `MailOptions`. `mailable_builder=None` means a Mailable instance is accepted, but passing its class cannot be resolved. Construction does not perform I/O or validate an entire delivery implementation.

The delivery callback is a test double and never contacts a transport.

```python
from orionis.mail.pending import PendingMail
from orionis.mail import MailResult, MailStatus


async def test_pending():
    async def deliver(mailer, envelope, content, attachments):
        recipients = envelope.recipients()
        return MailResult(
            message_id="<fixture@example.com>",
            mailer=mailer or "test",
            driver="test",
            status=MailStatus.ACCEPTED,
            recipients=recipients,
            accepted_recipients=recipients,
        )
    pending = PendingMail(deliver)
    result = await pending.to("reader@example.com").raw("Preview")
    return result.accepted_recipients
```

<a id="message-construction"></a>

### Message

```text
Message(options: MailOptions | None = None) -> None
```

`options=None` starts an empty configurator. PendingMail creates a new one per direct send using the chain's snapshot. Its public methods are the seven mutators documented above; snapshot extraction is internal to the pipeline.

```python
from orionis.mail import Message

message = Message()
assert message.to("reader@example.com").subject("Report") is message
```

<a id="delivery-options"></a>

### MailOptions

`MailOptions` is exported from `orionis.mail.entities`. It is a frozen, slotted snapshot with these constructor fields:

```text
MailOptions(
    mailer: str | None = None,
    from_address: Address | None = None,
    subject: str | None = None,
    to: tuple[Address, ...] = (),
    cc: tuple[Address, ...] = (),
    bcc: tuple[Address, ...] = (),
    reply_to: tuple[Address, ...] = (),
    attachments: tuple[Attachment, ...] = (),
) -> None
```


| Field | Type | Default |
| --- | --- | --- |
| `mailer` | `str \| None` | `None` |
| `from_address` | `Address \| None` | `None` |
| `subject` | `str \| None` | `None` |
| `to` | `tuple[Address, ...]` | `()` |
| `cc` | `tuple[Address, ...]` | `()` |
| `bcc` | `tuple[Address, ...]` | `()` |
| `reply_to` | `tuple[Address, ...]` | `()` |
| `attachments` | `tuple[Attachment, ...]` | `()` |

`envelope(base: Envelope | None = None) -> Envelope` constructs a new validated envelope. `None` scalar options preserve the base declaration; explicit subject/sender values override it, and recipient tuples are appended. `base=None` starts from an empty `Envelope`. A visible/Bcc conflict raises `MailCompositionException`.

```python
from orionis.mail import Address, Envelope
from orionis.mail.entities import MailOptions


class DeliveryOptionsService:
    """Merge explicit delivery options into a base envelope."""

    async def envelopeFor(self, recipient: str) -> Envelope:
        """Apply an empty subject and recipient to a base envelope.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.

        Returns
        -------
        Envelope
            New validated envelope containing the explicit overrides.
        """
        options = MailOptions(
            subject="",
            to=(Address(recipient),),
        )
        return options.envelope(
            Envelope(
                from_address="notices@example.com",
                subject="Original subject",
            ),
        )
```

The resulting envelope intentionally has an empty subject and the new recipient. The snapshot's `mailer` and `attachments` are consumed separately by PendingMail; `envelope()` does not send anything.

```python
from orionis.mail.entities import MailOptions

options = MailOptions(mailer="file", subject="Report")
assert options.envelope().subject == "Report"
```

<a id="prepared-mail"></a>

### PreparedMail

`PreparedMail`, exported from `orionis.mail.entities`, is the frozen, slotted value passed to a transport:

```text
PreparedMail(
    *,
    message_id: str,
    sender: str,
    recipients: tuple[str, ...],
    mime: bytes,
    smtp_utf8: bool,
) -> None
```

All five fields are required and keyword-only. `sender` is the transport mailbox; `recipients` is the deduplicated To/Cc/Bcc union. `mime` contains complete MIME bytes without a Bcc header. `smtp_utf8` indicates international mailbox requirements; a Unicode display name alone does not require SMTPUTF8. Transports receive no templates, logical attachment paths, or mutable `EmailMessage`.

Use the [API reference](/en/mail/api-reference) for contracts and helpers and [content and views](/en/mail/content-and-views) to continue with body declarations.

For already composed messages, use [SMTP batches at the transport boundary](/en/mail/transports-and-extensions#smtp-batches). The facade remains a single-message API.

Construct MIME directly only for a transport fixture. Normal mail uses the composer.

```python
from email.message import EmailMessage
from email.policy import SMTP
from orionis.mail.entities import PreparedMail

sample = EmailMessage()
sample["From"] = "team@example.com"
sample["To"] = "reader@example.com"
sample["Message-ID"] = "<preview@example.com>"
sample["Subject"] = "Report"
sample.set_content("Ready")
prepared = PreparedMail(
    message_id=str(sample["Message-ID"]),
    sender=str(sample["From"]),
    recipients=(str(sample["To"]),),
    mime=sample.as_bytes(policy=SMTP),
    smtp_utf8=False,
)
assert b"Subject: Report" in prepared.mime
```

<a id="run-every-format-without-an-smtp-account"></a>

## Optional check: Run every format without an SMTP account

From your existing application root, add this complete module as `app/console/commands/mail_sending_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis mail:sending-demo`. The command receives services from the active container; it neither starts nor closes another application. It selects the configured `file` mailer and retains its output for inspection. First add `resources/views/emails/docs_mail_sending.html` without overwriting an existing file:

```html
<p>Hello, {{ name }}.</p>
```

```python
# ruff: noqa: PLR2004, S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

import asyncio
from email import policy
from email.parser import BytesParser

from orionis.console.base import BaseCommand
from orionis.mail import Content, Envelope, Mailable, MailResult, MailStatus, Message
from orionis.mail.contracts import IMailManager
from orionis.mail.exceptions import MailCompositionException


class NoticeMail(Mailable):
    """Declare a reusable notice with no constructor dependencies."""

    def envelope(self) -> Envelope:
        """Declare the reusable notice subject.

        Returns
        -------
        Envelope
            Subject declaration; the sending chain supplies the recipient.
        """
        return Envelope(subject="Reusable notice")

    def content(self) -> Content:
        """Declare a literal plain-text notice.

        Returns
        -------
        Content
            Body reused by instance and container-built sends.
        """
        return Content(text="The notice is ready.")


def configure_copy(message: Message) -> Message:
    """Add a hidden copy to one operation's mutable configurator.

    Parameters
    ----------
    message : Message
        Configurator created for the current direct send.

    Returns
    -------
    Message
        The same configurator after adding its Bcc recipient.
    """
    return message.bcc("archive@example.com")


async def configure_subject(message: Message) -> None:
    """Override one operation's subject through an asynchronous callback.

    Parameters
    ----------
    message : Message
        Configurator created for the current direct send.

    Returns
    -------
    None
        Update the subject without returning a different configurator.
    """
    await asyncio.sleep(0)
    message.subject("Async callback")


class MailSendingDemoCommand(BaseCommand):
    """Inspect mail terminals in the existing application."""

    signature: str = "mail:sending-demo"
    description: str = "Inspect mail terminals in the existing application."
    timestamps: bool = False

    async def handle(self, manager: IMailManager) -> int:
        """Inspect mail terminals in the existing application.

        Parameters
        ----------
        manager : IMailManager
            Native mail manager supplied by the existing application.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        base = (
            manager.mailer("file").fromAddress("notices@example.com").subject("Notice")
        )
        results: list[MailResult] = [
            await base.to("ana@example.com").raw("Literal {{ name }}"),
            await base.to("ben@example.com").html(
                "<p>Literal HTML.</p>",
                callback=configure_subject,
            ),
            await base.to("chen@example.com").send(
                Content(text="Report ready.", html="<p>Report ready.</p>"),
                callback=configure_copy,
            ),
            await base.to("dana@example.com").send(
                "emails.docs_mail_sending",
                {"name": "Dana"},
            ),
            await base.to("eli@example.com").send(NoticeMail()),
            await base.to("fatima@example.com").send(NoticeMail),
        ]
        for result in results:
            assert result.status is MailStatus.STORED
            assert result.mailer == "file"
            assert result.driver == "file"
            assert result.accepted_recipients == ()
            assert not result.rejected_recipients
            assert result.file_path is not None
        messages = [
            BytesParser(policy=policy.default).parsebytes(result.file_path.read_bytes())
            for result in results
        ]
        assert "{{ name }}" in messages[0].get_content()
        assert messages[1]["Subject"] == "Async callback"
        assert messages[2].get_body(preferencelist=("plain",)) is not None
        assert messages[2].get_body(preferencelist=("html",)) is not None
        assert messages[2]["Bcc"] is None
        assert results[2].recipients == ("chen@example.com", "archive@example.com")
        assert "Hello, Dana." in messages[3].get_content()
        assert messages[4]["Subject"] == "Notice"
        assert messages[5]["Subject"] == "Notice"
        try:
            await base.to("ana@example.com").send(NoticeMail(), callback=None)
        except MailCompositionException:
            pass
        else:
            message = "A mailable must reject an extra callback"
            raise AssertionError(message)
        branches = await asyncio.gather(
            base.to("one@example.com").raw("First branch."),
            base.to("two@example.com").raw("Second branch."),
        )
        assert [result.recipients for result in branches] == [
            ("one@example.com",),
            ("two@example.com",),
        ]
        assert len({result.file_path for result in [*results, *branches]}) == 8
        print("terminals=6; callback_modes=2; independent_branches=2; stored=8")
        print("bcc_hidden=True; invalid_mailable_arguments_publish_nothing=True")
        return 0
```

Run `uv run orionis mail:sending-demo`. It should exit with code zero and print the checks described in its code. Published `.eml` files remain under your application retention policy; the command changes neither the default mailer nor SMTP settings. Composition errors occur before invoking the transport.
