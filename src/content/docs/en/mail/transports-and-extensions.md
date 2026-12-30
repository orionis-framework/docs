---
title: "Configuring SMTP, file, and custom transports"
description: "How SMTP and file transports work, effective security settings, and custom transport registration."
editUrl: true
lastUpdated: false
---

From your existing application root, see the [application context guide](/en/mail#mail-demo) and its Orionis configuration. File examples expose real results without transmitting mail to a third party.

## Mailer and driver

A **mailer** is an entry in `mail.mailers`; a **driver** identifies its implementation. Multiple mailers can use `driver="file"` or `driver="smtp"` with different settings. Selecting `mailer("archive")` does not register a new transport.

The built-in drivers are `smtp` and `file`. The manager infers those drivers only for entries named exactly `smtp` or `file`; every other mailer needs an explicit `driver`.

| Driver | Dependencies | Confirmed result |
|---|---|---|
| `smtp` | Python's `smtplib`, `ssl`, and `email`; an accessible SMTP server. | Complete or partial SMTP acceptance rather than final mailbox receipt. |
| `file` | Writable filesystem supporting hard links. | MIME published as an `.eml` file rather than sent to a server. |

No Orionis extras are required for these transports. The view engine and Storage are integrated framework services; cloud storage drivers used by attachments retain their [own dependencies](/en/storage/disks-and-drivers). Installing another mail SDK does not automatically register it as a transport.

<a id="driver-smtp"></a>

## SMTP: connection and delivery

The transport uses effective `SmtpSettings`. Each send creates its own client and moves blocking work off the event loop through Orionis's executor:

1. Constructs `SMTP_SSL` for `SSL`, or `SMTP` for `TLS`/`none`.
2. Connects to host and port, requiring an SMTP 220 greeting.
3. Negotiates through `ehlo_or_helo_if_needed()`.
4. In `TLS` mode, runs STARTTLS and negotiates capabilities again.
5. Authenticates with username/password when a username is present.
6. Checks SMTPUTF8 and 8BITMIME when the message's addresses require them.
7. Calls `sendmail()` with the sender and recipient union from its envelope.
8. Closes the client in `finally`, including on errors.

The transport envelope includes Bcc even though MIME has no Bcc header. A Unicode display name is encoded as a header and does not alone require SMTPUTF8. International addresses remaining non-ASCII require both server extensions.

### Security modes

| Effective mode | Behavior |
|---|---|
| `TLS` / `MailEncryption.TLS` | Initial normal connection followed by mandatory STARTTLS. Failure does not continue in plaintext. |
| `SSL` / `MailEncryption.SSL` | Implicit TLS through `SMTP_SSL`. |
| `none` or empty string / `MailEncryption.NONE` | No transport-requested TLS. |

Modes are case-insensitive but whitespace is not trimmed. TLS uses the system trust context, verifies certificates and hostnames, and requires at least TLS 1.2. The transport exposes no option to bypass verification.

Username and password must both be present or both empty. No alternate authentication or encryption mode is detected after failure. `timeout` is a positive integer or `None`; `None` sets no explicit socket wait limit. It is not a global deadline for every stage of a send.

### Results, failures, and cancellation

A transaction with no rejected recipients returns `MailStatus.ACCEPTED`; mixed acceptance and rejection returns `PARTIAL`. Rejecting every recipient raises `MailTransportException`. The [results guide](/en/mail/sending-and-results) explains `MailResult` fields.

Connection, STARTTLS, authentication, and transaction failures become `MailTransportException` identifying the stage and SMTP code when available. Public diagnostics omit full server responses and credentials; rejection reasons are bounded, converted to one line, and redacted using known sensitive values.

There is no automatic retry. An exception or cancellation does not prove server rejection: it may have accepted the message before confirmation was lost. Canceling the caller also does not necessarily stop the worker or cancel an in-progress SMTP transaction. Define retries with partial acceptance and possible duplicates in mind.

<a id="smtp-batches"></a>

## Send prepared SMTP batches

`SmtpTransport.sendMany(messages, *, mailer, driver)` accepts an iterable of at most **100 `PreparedMail` objects** and returns `tuple[MailResult, ...]`. This is a transport API: `Mail`, `PendingMail` and `IMailTransport` expose single-message delivery. Prepare each envelope and MIME through [`MailComposer.prepare()`](/en/mail/api-reference#composer-prepare) before submitting the batch.

```python
from orionis.mail.entities.prepared import PreparedMail
from orionis.mail.entities.result import MailResult
from orionis.mail.entities.smtp_settings import SmtpSettings
from orionis.mail.transports.smtp import SmtpTransport


async def deliver_prepared(
    settings: SmtpSettings,
    messages: tuple[PreparedMail, ...],
) -> tuple[MailResult, ...]:
    """Send an already composed batch through one SMTP connection.

    Parameters
    ----------
    settings : SmtpSettings
        Validated connection settings with an appropriate socket timeout.
    messages : tuple[PreparedMail, ...]
        At most one hundred already composed message envelopes and MIME payloads.

    Returns
    -------
    tuple[MailResult, ...]
        Confirmed acceptance results in input order when the whole batch succeeds.
    """
    transport = SmtpTransport(settings)
    return await transport.sendMany(
        messages, mailer="notifications", driver="smtp",
    )
```

Supply validated settings from `SmtpSettings.fromConfig()` with a finite socket timeout and already prepared messages. The transport opens one connection, negotiates TLS and authenticates once, sends envelopes in order, then closes the connection. Connections are not shared across batches or credentials. Empty input returns `()`; more than 100 messages raises `ValueError` before sending. An iterable is consumed only up to the limit plus one item when checking its size.

The dedicated pool allows **4 running and 16 pending batches per process**; saturation raises `WorkQueueFullError`. A recipient-level partial acceptance still produces its normal `MailResult`. If a transaction fails, `MailBatchException.completed` contains earlier confirmed results and `failed_index` identifies the first unsuccessful or uncertain transaction; later messages are not attempted. Import that exception from `orionis.mail.exceptions`.

There is no automatic retry. Cancelling a running batch waits for native execution and cleanup and can allow the accepted batch to finish. Neither cancellation nor an exception proves non-delivery. Reconcile known results before deciding whether retrying could duplicate mail. Ordinary `send()` retains its single-message return type and execution path.

```python
from orionis.mail.composer import MailComposer
from orionis.mail import Content, Envelope


async def prepare_preview(composer: MailComposer):
    envelope = Envelope(from_address="team@example.com", to="reader@example.com", subject="Report")
    return await composer.prepare(envelope, Content(text="Report ready."), ())
```

<a id="smtp-settings"></a>

## SmtpSettings: effective options

`SmtpSettings.fromConfig(config: Mapping[str, object]) -> SmtpSettings` combines fields and URL, validates the result, and returns an immutable dataclass without connecting. Use this factory for operational settings; direct dataclass construction does not run that normalization.

| Result field | Meaning |
|---|---|
| `host` | Effective host from URL or individual field. |
| `port` | Effective integer port from 1 through 65535. |
| `encryption` | `MailEncryption.TLS`, `SSL`, or `NONE`. |
| `username` | Effective username; excluded from `repr`. |
| `password` | Effective password; excluded from `repr`. |
| `timeout` | Positive integer seconds or `None`. |
| `sensitive` | URL and credential variants used to redact diagnostics; excluded from `repr`. |

`smtps://` forces `SSL` and port 465 unless a port is explicit. `smtp://` retains configured encryption and port when the URL does not replace them. URL credentials replace both fields as a pair; timeout remains independent. See the [complete precedence table](/en/mail/configuration#config-smtp).

```python
from orionis.mail.entities.smtp_settings import SmtpSettings
from orionis.mail.enums.encryption import MailEncryption


def validate_smtp_options() -> SmtpSettings:
    """Resolve effective SMTP settings without connecting.

    Returns
    -------
    SmtpSettings
        Immutable effective settings without opening a connection.
    """
    settings = SmtpSettings.fromConfig({
        "url": "smtps://smtp.example.com",
        "port": 587,
        "encryption": "TLS",
        "username": "",
        "password": "",
        "timeout": 15,
    })
    assert settings.port == 465
    assert settings.encryption is MailEncryption.SSL
    return settings
```

Hiding fields from `repr` does not make configuration a secret store; avoid logging complete mappings, URLs, or the `sensitive` field.

<a id="driver-file"></a>

## File: preview or archive messages

Configure local storage before startup:

```dotenv
MAIL_MAILER=file
MAIL_FROM_ADDRESS=notifications@example.com
MAIL_FILE_PATH=storage/mail
```

This service receives the manager through injection and explicitly selects file; it only publishes a local file:

```python
from orionis.mail.contracts import IMailManager
from orionis.mail.entities.result import MailResult


class LocalMailPreview:
    """Store local MIME using an injected mail manager."""

    def __init__(self, mail: IMailManager) -> None:
        """Retain the dependency supplied by the application container.

        Parameters
        ----------
        mail : IMailManager
            Native mail manager supplied by the application container.

        Returns
        -------
        None
            Store the dependency for subsequent message composition.
        """
        self.mail = mail

    async def save(self) -> MailResult:
        """Publish a local preview without contacting SMTP.

        Returns
        -------
        MailResult
            Local storage result including the published file path.
        """
        return await (
            self.mail.mailer("file")
            .fromAddress("notifications@example.com", "Example")
            .to("reader@example.com")
            .subject("Preview")
            .raw("This message is stored locally.")
        )
```

The transport creates its output directory when publishing. Relative paths resolve from the application root; absolute paths are preserved. Its factory rejects anchored but relative Windows paths. It does not use a Storage disk to publish `.eml`: `MAIL_FILE_PATH` directly configures the destination.

### Publication and retention

The worker writes complete MIME to a private temporary file in the output directory, calls `flush` and `fsync`, then publishes a random filename through a hard link. It never replaces an existing file; a collision or filesystem lacking hard-link support raises `MailTransportException`. The temporary is removed in `finally` when possible. Cleanup is not guaranteed if the filesystem also rejects deletion.

Only after publication does it return `MailStatus.STORED` with `file_path`. This implies neither SMTP acceptance nor delivery. A new final directory is created with mode `0700`; effective permissions depend on the operating system, and existing directory permissions are not rewritten.

Files contain bodies, visible addresses, and every encoded attachment. Published `.eml` files have no automatic rotation, retention, or cleanup. Define those policies for the destination. Cancellation may return control to the caller while the worker finishes publishing and cleaning its temporary file.

<a id="custom-transports"></a>

## Register custom transports

The actual contract is:

```text
async IMailTransport.send(
    message: PreparedMail,
    *,
    mailer: str,
    driver: str,
) -> MailResult
```

The transport receives complete MIME, `message_id`, sender, recipients, and `smtp_utf8` through `PreparedMail`. It receives no views, controllers, or Storage paths. Use `message.sender` and `message.recipients` for the envelope; rebuilding recipients from visible headers would lose Bcc.

`extend(driver, factory)` accepts a synchronous or asynchronous factory with arguments `(app, normalized_config)`. It must return an **`IMailTransport` instance**, rather than just an object exposing `send`. The factory runs per send after MIME preparation. It can resolve container services; an implementation needing shared connections must manage their lifecycle.

```python
from orionis.mail.entities.prepared import PreparedMail
from orionis.mail.transports.file import create_file_transport


async def preview_delivery(app, message: PreparedMail):
    archive = create_file_transport(app, {"path": "storage/mail"})
    return await archive.send(message, mailer="file", driver="file")
```

### Reuse file through a custom driver

Save these helpers in `app/services/archive_mail.py`, choosing another name if that file already exists. From the asynchronous `boot()` of a provider your application already registers, import and call `await register_archive_driver(self.app)` once alongside its current work:

```python
"""Register one archive driver from the existing provider boot hook."""

from collections.abc import Mapping

from orionis.foundation.contracts.application import IApplication
from orionis.mail.contracts import IMailManager, IMailTransport
from orionis.mail.transports import create_file_transport


def create_archive_transport(app: IApplication, config: Mapping[str, object]) -> IMailTransport:
    """Build the archive transport from its selected configuration.

    Parameters
    ----------
    app : IApplication
        Existing application defining the output root.
    config : Mapping[str, object]
        Immutable settings supplied for the selected mailer.

    Returns
    -------
    IMailTransport
        Native file transport retaining atomic publication semantics.
    """
    return create_file_transport(app, config)


async def register_archive_driver(app: IApplication) -> None:
    """Register the archive driver once during the existing provider boot.

    Parameters
    ----------
    app : IApplication
        Application whose native mail provider has registered its services.

    Returns
    -------
    None
        Register the factory before concurrent sends begin.
    """
    mail = await app.make(IMailManager)
    mail.extend("custom_archive", create_archive_transport)
```

Keep the existing provider and `bootstrap/app.py`. In your current `config/mail.py` mailers factory, pass its existing mapping through this helper, retaining every other field and entry:

```python
"""Extend the application's existing mailer mapping without replacing it."""

from collections.abc import Mapping

from orionis.environment import Env
from orionis.foundation.config.mail import Mailers


def with_archive_mailer(current: Mailers | Mapping[str, object]) -> dict[str, object]:
    """Add a named archive entry while retaining every existing mailer.

    Parameters
    ----------
    current : Mailers | Mapping[str, object]
        Mailer mapping produced by the application's existing configuration factory.

    Returns
    -------
    dict[str, object]
        Existing entries plus the new archive destination.

    Raises
    ------
    ValueError
        If the example name would replace an existing mailer.
    """
    entries = current.toDict() if isinstance(current, Mailers) else dict(current)
    if "docs_archive" in entries:
        raise ValueError("Choose an unused archive mailer name")
    return {
        **entries,
        "docs_archive": {
            "driver": "custom_archive",
            "path": Env.get("MAIL_ARCHIVE_PATH", "storage/mail/archive"),
        },
    }
```

The existing provider registers the driver once per startup; a command or service selects `mail.mailer("docs_archive")` for that send. `MAIL_ARCHIVE_PATH` configures only the added destination. Keep `MAIL_MAILER`, the global sender and the other current mailers.

Registration rejects blank names, non-callable factories, duplicates, and the built-in `smtp`/`file` drivers rather than replacing them. Register extensions once during startup, before concurrent sends. The manager adds no retry, fallback, queue, or automatic closure for custom transports; their results must represent actual evidence of acceptance or storage.

See [attachments from Storage](/en/mail/attachments) for preparation before transport and the [technical reference](/en/mail/api-reference) for contracts.

Call the registration helper from your provider. To check its startup in an isolated test, pass the provider instance to the second function.

```python
from orionis.mail.contracts import IMailManager
from orionis.mail.transports.file import create_file_transport


def register_preview(mail: IMailManager) -> None:
    mail.extend("preview", create_file_transport)


async def test_boot(provider):
    await provider.boot()
```

<a id="run-a-real-transport-through-a-custom-driver"></a>

<a id="inspect-the-configured-file-transport"></a>

## Optional check: Inspect the configured file transport

From your existing application root, add this complete module as `app/console/commands/mail_transport_demo_command.py` (or the equivalent directory your bootstrap already discovers). Run `uv run orionis mail:transport-demo`. The command receives services from the active container; it neither starts nor closes another application. It selects the configured `file` mailer and retains its output for inspection.

```python
# ruff: noqa: S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

import asyncio
from email import policy
from email.parser import BytesParser

from orionis.console.base import BaseCommand
from orionis.mail import MailStatus
from orionis.mail.contracts import IMailManager


class MailTransportDemoCommand(BaseCommand):
    """Inspect concurrent publications through the configured file mailer."""

    signature: str = "mail:transport-demo"
    description: str = (
        "Inspect concurrent publications through the configured file mailer."
    )
    timestamps: bool = False

    async def handle(self, mail: IMailManager) -> int:
        """Inspect concurrent publications through the configured file mailer.

        Parameters
        ----------
        mail : IMailManager
            Native mail manager supplied by the existing application.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        base = (
            mail.mailer("file")
            .fromAddress("reports@example.com")
            .subject("Local report")
        )
        first, second = await asyncio.gather(
            base.to("ana@example.com").bcc("audit@example.com").raw("First report"),
            base.to("bob@example.com").raw("Second report"),
        )
        assert first.recipients == ("ana@example.com", "audit@example.com")
        assert second.recipients == ("bob@example.com",)
        assert first.file_path != second.file_path
        for result, body in ((first, "First report"), (second, "Second report")):
            assert result.status is MailStatus.STORED
            assert result.mailer == "file"
            assert result.driver == "file"
            assert result.accepted_recipients == ()
            assert result.file_path is not None
            parsed = BytesParser(policy=policy.default).parsebytes(
                result.file_path.read_bytes(),
            )
            assert parsed["Bcc"] is None
            assert (
                parsed.get_body(preferencelist=("plain",)).get_content().strip() == body
            )
        print("file: two independent MIME files; configured mailer and Bcc verified")
        return 0
```

Run `uv run orionis mail:transport-demo`. It should exit with code zero and print the checks described in its code. Published `.eml` files remain under your application retention policy; the command changes neither the default mailer nor SMTP settings. Composition errors occur before invoking the transport.
