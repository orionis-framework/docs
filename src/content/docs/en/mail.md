---
title: "Mail"
description: "Create and inspect messages with Orionis: Mailable, alternative bodies, configuration, facade, injection and local previews without SMTP."
editUrl: true
lastUpdated: false
---

Orionis builds **MIME** email: headers, plain-text and/or HTML bodies, and attachments. It then passes the bytes and recipients to the selected transport. You can publish an `.eml` file for local inspection or use an SMTP server to attempt delivery.

Compose the notification in a `Mailable` and call the existing mail manager from the application action below. This local preview selects `file` explicitly, preserving the application's normal transport. CLI inspection and tests are optional and send no Internet email.

## Vocabulary before the first send

| Concept | Meaning |
| --- | --- |
| Mailer | Entry in `config/mail.py`, selected through `mailer("file")` or `MAIL_MAILER`. |
| Driver / transport | Implementation publishing the message; built-in drivers are `file` and `smtp`. |
| `Envelope` | Subject, sender, and `To`, `Cc`, `Bcc` and `Reply-To` groups. |
| `Content` | Literal text/HTML or view names and their context. |
| `Mailable` | Class declaring envelope, content and attachments synchronously, without sending. |
| `PendingMail` | Options chain for a send; fluent methods return another chain. |
| `MailResult` | Confirmed transport outcome, interpreted according to its status. |

`STORED` means a complete `.eml` exists; `ACCEPTED` means SMTP acceptance for all intended recipients; `PARTIAL` means acceptance for some recipients and rejection for others. **None confirms reading or arrival in the mailbox.**

<a id="mail-demo"></a>

<a id="prepare-a-reproducible-application"></a>

## Use the existing application

Use the component in your existing Orionis application, keeping its environment, dependency version, keys and registered services. The following controller consumes the application's manager directly; adapt its action to an existing route or service when that already owns the operation.

Add HTTP registrations to the route file the current bootstrap already loads, retaining its middleware and other routes. The CLI examples and `TestCase` modules later in the guide are optional checks; place them under the project's configured command/test paths only when using them. The existing server and dispatchers own startup and cleanup.

For the practice sends, check that `config/mail.py` contains a `file` mailer using the `file` driver and a writable output directory. Examples select it explicitly: there is no need to change `MAIL_MAILER` or the application SMTP configuration. If an example supplies no sender, use your existing global sender or add `.fromAddress("notifications@example.com")` to that chain.

The File output filesystem must support hard links, such as NTFS. Published `.eml` files remain available until your retention policy removes them; they contain the complete message. Keep that directory outside public static content.


If an example file, class, command signature or route already exists in your application, retain its implementation and choose another name for the exercise; update imports and registrations consistently. Generators do not require overwriting current files. For views, add new files under the configured path and retain existing templates.

## Declare a reusable message

Save the following class as `app/notifications/welcome_mail.py`, under the current `app_notifications` path. If a notification already performs this operation, incorporate the declaration there; otherwise use an available filename and class name:

```python title="app/notifications/welcome_mail.py"
"""Declare a welcome message without performing delivery work."""

from html import escape

from orionis.mail import Content, Envelope, Mailable


class WelcomeMail(Mailable):
    """Describe a welcome message with plain-text and HTML alternatives."""

    def __init__(self, name: str) -> None:
        """Retain the recipient's display name for this declaration.

        Parameters
        ----------
        name : str
            Display name, distinct from the recipient's email address.

        Returns
        -------
        None
            Store the name without reading files or sending mail.
        """
        self._name = name

    def envelope(self) -> Envelope:
        """Declare the subject while leaving sender and recipients to the caller.

        Returns
        -------
        Envelope
            Headers augmented by the sending chain and configured sender.
        """
        return Envelope(subject="Welcome to Example App")

    def content(self) -> Content:
        """Declare both body alternatives and escape the literal HTML value.

        Returns
        -------
        Content
            Plain text and explicitly escaped HTML for the same message.
        """
        return Content(
            text=f"Welcome, {self._name}.",
            html=f"<p>Welcome, {escape(self._name)}.</p>",
        )
```


Constructing `WelcomeMail("Ana")` does not render views or open connections. `envelope()` and `content()` are **synchronous** methods evaluated during sending. Here the sender comes from `.env` and recipients come from the chain. The name is body data, distinct from the email address.

`Content(html=...)` contains literal HTML: Orionis neither escapes that string nor interprets it as a template. This example explicitly uses `html.escape()`. Continue with [content and views](/en/mail/content-and-views) for Jinja and template-based alternatives.

<a id="use-the-service-from-http"></a>

## Send a Mailable from an application action

Create `app/http/controllers/mail_preview_controller.py`:

```python
"""Expose a local-only mail preview through a synthetic HTTP action."""

from app.notifications.welcome_mail import WelcomeMail
from orionis.http import JSONResponse
from orionis.http.base import BaseController
from orionis.mail.contracts import IMailManager


class MailPreviewController(BaseController):
    """Store a fixed example message through the injected mail service."""

    async def preview(self, mail: IMailManager) -> JSONResponse:
        """Await local publication before returning the operation's result.

        Parameters
        ----------
        mail : IMailManager
            Booted application's native mail singleton.

        Returns
        -------
        JSONResponse
            Stored status and message ID without a filesystem path or recipients.
        """
        result = await (
            mail.mailer("file")
            .to("ana@example.com", "Ana")
            .bcc("archive@example.com")
            .send(WelcomeMail("Ana"))
        )
        return JSONResponse({
            "status": result.status.value,
            "message_id": result.message_id,
        })
```


Add this registration to `routes/api.py`, the API file registered by `bootstrap/app.py`; preserve your other routes:

```python
"""Register the synthetic mail preview in the application's API route file."""

from app.http.controllers.mail_preview_controller import MailPreviewController
from orionis.support.facades import Route


Route.post("/api/demo/mail/preview", [MailPreviewController, "preview"])
```


If you want to check the action over HTTP, use the server and origin already serving this application. The localhost URL below is illustrative; adapt its origin and existing authentication/middleware requirements.

```shell
curl -X POST http://127.0.0.1:8000/api/demo/mail/preview
```

The response is HTTP **200** with `status: "stored"` and a `message_id` generated for that operation. Each POST stores a new file; it neither returns an internal path nor sends to the example recipients. Use `curl.exe` if PowerShell resolves `curl` to an alias.

The kernel injects `IMailManager` into the action; the optional command uses the same service through its facade. You do not need to construct a manager or register the native providers again. This route is a local exercise with fixed addresses: before exposing real sending, apply [authorization](/en/authentication/authorization), validate inputs and control who can initiate sends.

<a id="delivery-flow"></a>

## Send lifecycle

```mermaid
flowchart TD
  accTitle: Mail composition and transport lifecycle
  Access["Mail facade or IMailManager injection"] --> Pending["Independent PendingMail chain"]
  Pending --> Declare["Await send / raw / html"]
  Declare --> Composer["MailComposer: render and read attachments"]
  Composer --> MIME["PreparedMail: separate MIME and recipients"]
  MIME --> Transport["Selected mailer's transport"]
  Transport --> Result["MailResult: accepted / partial / stored"]
```


1. Fluent methods such as `to()` and `subject()` are synchronous: retain the chain they return.
2. Await a terminal: `raw(text)` for text, `html(html)` for HTML, or `send(...)` for a view, `Content` or `Mailable`.
3. The manager selects and normalizes the mailer; the composer renders views and reads attachments before constructing and invoking the transport.
4. The transport returns `MailResult` or an exception propagates. The module neither schedules jobs nor retries automatically.

For actual sending, configure [SMTP](/en/mail/transports-and-extensions) and select `.mailer("smtp")`. Changing only `MAIL_MAILER` does not alter an example explicitly selecting `file`. Acceptance or failure can affect only some recipients; cancellation or a network error can leave the outcome uncertain. Avoid indiscriminately resending a message that might have been accepted.

Declare attachments with `Attachment.fromStorage(...)` and a path relative to a configured disk. They are read during preparation, rather than declaration, and materialized in memory along with MIME. Your application still owns the source: Mail neither deletes it nor provides inline/CID attachments. The [attachments](/en/mail/attachments) guide covers files, streams and persisted uploads.

First save the PDF on the local disk.

```python
from orionis.mail.contracts import IMailManager
from orionis.mail import Attachment


async def preview_report(mail: IMailManager):
    report = Attachment.fromStorage("reports/42.pdf", disk="local")
    preview = mail.mailer("file").to("reader@example.com").attach(report)
    return await preview.html("<p>Report attached.</p>")
```

<a id="prepare-and-inspect-your-first-message"></a>

<a id="prepare-and-inspect-the-first-message"></a>

## Optional check: Prepare and inspect the first message

Create `app/console/commands/mail_demo_command.py` with this complete module. Use the command directory your application already discovers:

```python
"""Publish and inspect one local welcome message through the native CLI."""

from email import policy
from email.parser import BytesParser

from app.notifications.welcome_mail import WelcomeMail
from orionis.console.base import BaseCommand
from orionis.mail import MailStatus
from orionis.support.facades import Mail


class MailDemoCommand(BaseCommand):
    """Publish one synthetic welcome message without contacting SMTP."""

    signature: str = "mail:demo"
    description: str = "Store and inspect a local welcome message."
    timestamps: bool = False

    async def handle(self) -> int:
        """Store the MIME file and verify its bodies and hidden recipients.

        Returns
        -------
        int
            Zero after the stored message passes the inspection.
        """
        result = await (
            Mail.mailer("file")
            .to("ana@example.com", "Ana")
            .bcc("archive@example.com")
            .send(WelcomeMail("Ana"))
        )
        assert result.status is MailStatus.STORED
        assert result.accepted_recipients == ()
        assert result.recipients == ("ana@example.com", "archive@example.com")
        path = result.file_path
        assert path is not None and path.is_file()
        message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
        assert message["Bcc"] is None
        assert str(message["Message-ID"]) == result.message_id
        plain = message.get_body(preferencelist=("plain",))
        html = message.get_body(preferencelist=("html",))
        assert plain is not None and html is not None
        assert plain.get_content().strip() == "Welcome, Ana."
        assert html.get_content().strip() == "<p>Welcome, Ana.</p>"
        self.writeLine(f"status={result.status.value}; intended_recipients=2")
        self.writeLine("plain_and_html=True; bcc_header_absent=True")
        self.writeLine(f"file={path}")
        return 0
```


Run:

```shell
uv run orionis mail:demo
```

Expect these first two lines, followed by `file=` with the new `.eml`'s absolute path:

```text
status=stored; intended_recipients=2
plain_and_html=True; bcc_header_absent=True
```

Open that file in an email client or editor. The command retains its output for inspection; each invocation publishes another file. The parser verifies the text, HTML and actual message identifier, beyond checking that a file exists.

**Bcc is omitted from MIME headers**, although `result.recipients` retains that delivery recipient. An `.eml` is not a complete record of the transport envelope. Protect its content and keep the mail directory out of public static files. See [composition](/en/mail/composing-mail) for recipient groups and their conflicts.

<a id="test-the-journey-with-the-native-runner"></a>

## Optional check: Test the journey with the native runner

Save this module as `tests/mail/test_mail_intro.py`. It reuses the previous `WelcomeMail` and removes only the files each test creates:

```python
# ruff: noqa: PT009, PT027, S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Verify mail declarations and local publication using the native test runner."""

import asyncio
from email import policy
from email.parser import BytesParser

from app.notifications.welcome_mail import WelcomeMail
from orionis.mail import Content, Envelope, MailStatus
from orionis.mail.contracts import IMailManager
from orionis.mail.exceptions import MailCompositionException
from orionis.test import TestCase


class TestMailIntro(TestCase):
    """Inspect owned MIME files without contacting an SMTP server."""

    async def testStoredPlainText(self, mail: IMailManager) -> None:
        """Inspect a stored plain-text message and remove only its output.

        Parameters
        ----------
        mail : IMailManager
            Application mail service injected by the native test runner.

        Returns
        -------
        None
            Assert the local outcome, MIME content and result identity.
        """
        result = await (
            mail.mailer("file")
            .fromAddress("notifications@example.com")
            .to("reader@example.com")
            .subject("Test message")
            .raw("Only a local preview.")
        )
        path = result.file_path
        self.assertIsNotNone(path)
        assert path is not None
        try:
            message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
            self.assertIs(result.status, MailStatus.STORED)
            self.assertEqual(result.accepted_recipients, ())
            self.assertEqual(str(message["Message-ID"]), result.message_id)
            self.assertEqual(message.get_content().strip(), "Only a local preview.")
        finally:
            path.unlink()

    async def testAlternativesAndHiddenRecipient(self, mail: IMailManager) -> None:
        """Inspect escaped HTML and keep Bcc outside the stored MIME headers.

        Parameters
        ----------
        mail : IMailManager
            Application mail service injected by the native test runner.

        Returns
        -------
        None
            Assert both bodies and intended recipients, then remove the output.
        """
        result = await (
            mail.mailer("file")
            .fromAddress("notifications@example.com")
            .to("reader@example.com")
            .bcc("archive@example.com")
            .send(WelcomeMail("<Ana>"))
        )
        path = result.file_path
        self.assertIsNotNone(path)
        assert path is not None
        try:
            message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
            self.assertIsNone(message["Bcc"])
            self.assertEqual(
                result.recipients, ("reader@example.com", "archive@example.com"),
            )
            plain = message.get_body(preferencelist=("plain",))
            html = message.get_body(preferencelist=("html",))
            assert plain is not None
            assert html is not None
            self.assertEqual(plain.get_content().strip(), "Welcome, <Ana>.")
            self.assertIn("&lt;Ana&gt;", html.get_content())
        finally:
            path.unlink()

    async def testConcurrentBranches(self, mail: IMailManager) -> None:
        """Publish independent branches concurrently without sharing recipients.

        Parameters
        ----------
        mail : IMailManager
            Application mail service injected by the native test runner.

        Returns
        -------
        None
            Assert three independent outcomes and remove each owned file.
        """
        base = (
            mail.mailer("file")
            .fromAddress("notifications@example.com")
            .subject("Branch")
        )

        async def publish(index: int) -> str:
            """Check one branch and remove its own published message.

            Parameters
            ----------
            index : int
                Distinct synthetic recipient number.

            Returns
            -------
            str
                Generated message ID for the independent operation.
            """
            recipient = f"reader{index}@example.com"
            result = await base.to(recipient).raw(f"Branch {index}")
            path = result.file_path
            assert path is not None
            try:
                self.assertEqual(result.recipients, (recipient,))
                self.assertIs(result.status, MailStatus.STORED)
                self.assertTrue(path.is_file())
                return result.message_id
            finally:
                path.unlink()

        identifiers = await asyncio.gather(*(publish(index) for index in range(3)))
        self.assertEqual(len(set(identifiers)), 3)

    def testInvalidDeclarations(self) -> None:
        """Reject conflicting bodies and visible recipients duplicated in Bcc.

        Returns
        -------
        None
            Assert declaration failures without writing files or opening sockets.
        """
        with self.assertRaises(MailCompositionException):
            Content(view="emails.welcome", html="<p>Conflicting body</p>")
        with self.assertRaises(MailCompositionException):
            Envelope(to="reader@example.com", bcc="reader@example.com")
        with self.assertRaises(MailCompositionException):
            Envelope(subject="Welcome\r\nBcc: injected@example.com")
```


```shell
uv run orionis tests --start-dir tests/mail --file-pattern test_mail_intro.py --no-panel
```

All four tests must pass. They verify text, alternatives, escaped HTML, Bcc, concurrent chains and rejected declarations. They explicitly select `file` without requiring an SMTP server. The output directory must be writable and support hard links. If the application registers its own `tests` command, use `uv run orionis test` for the built-in runner.

<a id="documentation-path"></a>

## Documentation journey

- [Configuration](/en/mail/configuration): every property, environment variable and validation.
- [Transports and extensions](/en/mail/transports-and-extensions): SMTP, files, batches and custom drivers.
- [Mailable classes](/en/mail/composing-mail): declarations, recipients and option precedence.
- [Content and views](/en/mail/content-and-views): text, HTML, alternatives and template context.
- [Storage attachments](/en/mail/attachments): save, attach, inspect and clean up owned files.
- [Sending and results](/en/mail/sending-and-results): terminals, callbacks, results and errors.
- [Facade and injection](/en/mail/manager-and-injection): services, providers and class construction.
- [Technical reference](/en/mail/api-reference): contracts, signatures, helpers and exceptions.

If work must survive a process restart, use a [persistent job](/en/queues) that reconstructs and sends the message from serializable data. A database transaction and email sending are separate effects; a rollback cannot undo accepted delivery.
