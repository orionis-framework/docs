---
title: "Mail facade and injection"
description: "Use Mail and IMailManager in controllers, services, providers and Mailable constructors."
editUrl: true
lastUpdated: false
---

From your existing application root, see the [application context guide](/en/mail#mail-demo). Run examples from that application with Orionis, its native provider and a configured `file` mailer.

<a id="facade"></a>

## Facade in a booted application

`MailProvider` boots with the native providers, registers the manager and pins the facade. Fluent methods are synchronous; terminal methods `send()`, `raw()` and `html()` require `await`.

```python
from orionis.http import JSONResponse
from orionis.support.facades import Mail


class PreviewMailController:
    """Publish a local preview from a booted HTTP application."""

    async def __call__(self) -> JSONResponse:
        """Compose and store this synthetic message as local MIME.

        Returns
        -------
        JSONResponse
            JSON response reporting local storage status.
        """
        result = await (
            Mail.mailer("file")
            .fromAddress("notifications@example.com", "Example App")
            .to("ana@example.com", "Ana")
            .subject("Preview")
            .raw("This message is stored locally.")
        )
        return JSONResponse({"status": result.status.value})
```

No global sender is required here because the chain supplies one. It selects `file`, publishing an `.eml` without sending to an SMTP server. See [configuration](/en/mail/configuration) for the directory and filesystem requirements.

If a custom bootstrap has not pinned the facade yet, resolve `mail = await Mail.resolve()` before chaining `mail.to(...)`. Importing the class in an external script does not boot the application or its services. Standard startup already pins the mail facade through its provider.

<a id="injection"></a>

## Constructor injection

Receive the contract when several controller operations need mail. Save this example in `app/http/controllers/receipt_mail_controller.py`:

```python
from orionis.http import JSONResponse
from orionis.mail.contracts import IMailManager


class ReceiptMailController:
    """Compose synthetic receipt previews using constructor injection."""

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

    async def preview(self, order_id: int) -> JSONResponse:
        """Publish a synthetic message through the file mailer.

        Parameters
        ----------
        order_id : int
            Synthetic order identifier included in the preview.

        Returns
        -------
        JSONResponse
            JSON response containing the stored message identifier and status.
        """
        result = await (
            self.mail.mailer("file")
            .fromAddress("billing@example.com", "Billing")
            .to("ana@example.com")
            .subject(f"Receipt {order_id}")
            .raw(f"Your order number is {order_id}.")
        )
        return JSONResponse({
            "message_id": result.message_id,
            "status": result.status.value,
        })
```

Register the action in the configured API route file:

```python
from app.http.controllers.receipt_mail_controller import ReceiptMailController
from orionis.support.facades import Route

Route.post("/receipts/{order_id:int}/mail-preview", [ReceiptMailController, "preview"])
```

The container constructs the controller, resolves `IMailManager` and supplies `order_id` from the route. `mail` is not a request field. Authorization and business recipient selection belong to the consuming component; this example demonstrates a local preview with explicit data.

## Method injection

If only one action needs mail, declare the dependency on it:

```python
from orionis.http import JSONResponse
from orionis.mail.contracts import IMailManager


class AnnouncementController:
    """Publish a local HTML announcement using method injection."""

    async def __call__(self, mail: IMailManager) -> JSONResponse:
        """Compose and store this synthetic message as local MIME.

        Parameters
        ----------
        mail : IMailManager
            Native mail manager supplied by the application container.

        Returns
        -------
        JSONResponse
            JSON response reporting local storage status.
        """
        result = await (
            mail.mailer("file")
            .fromAddress("news@example.com")
            .to("ana@example.com")
            .subject("Announcement")
            .html("<h1>New features</h1><p>Your account is ready.</p>")
        )
        return JSONResponse({"status": result.status.value})
```

Register it as an invokable controller following [controllers](/en/http/controllers). Injection happens when the container invokes the action. Calling `controller.__call__()` directly requires supplying the argument yourself.

## Application services

The same contract works in service constructors built by the container. Controllers, commands, jobs or MCP components supporting injection can consume them:

```python
from orionis.mail import Content, MailResult
from orionis.mail.contracts import IMailManager


class ReceiptMailer:
    """Compose local receipt messages for consuming application services."""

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

    async def preview(self, order_id: int, recipient: str) -> MailResult:
        """Publish a synthetic message through the file mailer.

        Parameters
        ----------
        order_id : int
            Synthetic order identifier included in the preview.
        recipient : str
            Explicit mailbox selected by the consuming component.

        Returns
        -------
        MailResult
            Local storage result including the published MIME file path.
        """
        return await (
            self.mail.mailer("file")
            .fromAddress("billing@example.com")
            .to(recipient)
            .subject(f"Receipt {order_id}")
            .send(Content(text=f"Receipt for order {order_id}."))
        )
```

Receive `ReceiptMailer` in the consuming component and await its operation. The manager is shared, but each fluent configuration returns a new chain: keep that chain. A callback's `Message` belongs to one operation and mutates differently; see [sending and results](/en/mail/sending-and-results).

## Dependencies in a Mailable class

When sending **the class**, the manager calls `app.build()` to construct a fresh instance and resolve constructor dependencies:

```python
from orionis.mail import Content, Envelope, Mailable, MailResult
from orionis.mail.contracts import IMailManager


class PublicStatus:
    """Provide dependency-free public status text."""

    def description(self) -> str:
        """Return the synthetic public status text.

        Returns
        -------
        str
            Fixed text requiring no external service or asynchronous I/O.
        """
        return "All services are operational."


class StatusMail(Mailable):
    """Declare status mail using a constructor-injected service."""

    def __init__(self, status: PublicStatus) -> None:
        """Retain the dependency supplied by the application container.

        Parameters
        ----------
        status : PublicStatus
            Public status service used by the synchronous content hook.

        Returns
        -------
        None
            Store the dependency for subsequent message composition.
        """
        self.status = status

    def envelope(self) -> Envelope:
        """Declare the subject for the status message.

        Returns
        -------
        Envelope
            Subject declaration leaving sender and recipients to the chain.
        """
        return Envelope(subject="Service status")

    def content(self) -> Content:
        """Build literal content from the retained status service.

        Returns
        -------
        Content
            Literal text body containing the current service description.
        """
        return Content(text=self.status.description())


class StatusMailer:
    """Publish a status Mailable through the native manager."""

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

    async def preview(self) -> MailResult:
        """Publish a synthetic message through the file mailer.

        Returns
        -------
        MailResult
            Local storage result including the published MIME file path.
        """
        return await (
            self.mail.mailer("file")
            .fromAddress("status@example.com")
            .to("ana@example.com")
            .send(StatusMail)
        )
```

`PublicStatus` is a concrete dependency-free service the container can construct. For a custom contract, register its implementation as explained in the [container guide](/en/application/container).

The hooks `envelope()`, `content()` and `attachments()` are **synchronous** and receive no extra arguments. They are called directly, without method injection or awaiting their results. If you need data from asynchronous I/O, prepare it in your service and pass a Mailable **instance** holding those values. Sending an instance does not rebuild it or retroactively inject its dependencies.

```python
from orionis.mail import Mailable
from orionis.foundation.contracts.application import IApplication


async def inspect_notice(app: IApplication, notice_type: type[Mailable]):
    notice = await app.build(notice_type)
    return notice.envelope().subject, len(notice.attachments())
```

<a id="manager-construction"></a>

## Manager lifecycle

```text
MailManager(app: IApplication, composer: MailComposer) -> None
```

Retains the application, composer and a factory registry. Inherits from `PendingMail` to provide fluent and terminal operations and implements `IMailManager`. The [sending API](/en/mail/sending-and-results) documents all those methods; [extend()](/en/mail/transports-and-extensions#custom-transports) registers additional implementations.

On each delivery, the manager reads `app.config("mail")`, selects the mailer and driver, adds a global sender when absent, composes the entire message and then constructs the transport. It retains **factories**, not an SMTP connection or transport instance reused across sends. A factory may be synchronous or asynchronous and must return an `IMailTransport`.

```python
from orionis.mail.contracts import IMailManager
from orionis.mail.transports.file import create_file_transport


def install_archive(mail: IMailManager):
    mail.extend("archive", create_file_transport)
```

```python
from orionis.foundation.contracts.application import IApplication


def configured_driver(app: IApplication):
    return app.config("mail.default")
```

For an isolated integration test, supply the application and services owned by the fixture. In a controller, use the injected service.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.mail.manager import MailManager
from orionis.mail.composer import MailComposer


def preview_chain(app: IApplication, composer: MailComposer):
    manager = MailManager(app, composer)
    return manager.mailer("file").to("reader@example.com")
```

## Using it from a provider

The native provider binds `MailComposer → MailComposer` and `IMailManager → MailManager` as singletons; the composer needs `IViewEngine` and `IStorageManager`. You do not need to repeat these bindings.

If a custom provider configures a driver, use `mail = await self.app.make(IMailManager)` in its asynchronous hook and call `mail.extend(...)` with a real factory. The `register()` and `boot()` hooks do not receive automatic dependencies like HTTP actions. Register extensions before using them and see the [complete transport example](/en/mail/transports-and-extensions#custom-transports).

In a test that owns a fresh application, run the provider before any consumer resolves the service. Skip this step during normal startup.

```python
from orionis.mail.provider import MailProvider


async def install_for_test(app):
    provider = MailProvider(app)
    provider.register()
    await provider.boot()
```

<a id="verify-injection-from-a-command"></a>

## Optional check: Verify injection from a command

Save the following complete module as `app/console/commands/mail_dependencies_demo_command.py`. Run `uv run orionis mail:dependencies-demo` from the root. The container injects `IApplication` and `IMailManager`, constructs the mail class with its dependency and compares that path with an explicitly constructed instance.

```python
# ruff: noqa: S101
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Verify native mail injection and class construction with local file delivery."""

from email import policy
from email.parser import BytesParser

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.mail import Content, Envelope, Mailable, MailStatus
from orionis.mail.contracts import IMailManager
from orionis.support.facades import Mail


class PublicMailStatus:
    """Provide dependency-free status text for the container to construct."""

    def description(self) -> str:
        """Return the synthetic public status used by this demonstration.

        Returns
        -------
        str
            Fixed text requiring no database or external service.
        """
        return "All services are operational."


class InjectedStatusMail(Mailable):
    """Declare a message using a constructor dependency supplied by the container."""

    def __init__(self, status: PublicMailStatus) -> None:
        """Retain the status service used by the synchronous content hook.

        Parameters
        ----------
        status : PublicMailStatus
            Service built by the container or supplied explicitly to an instance.

        Returns
        -------
        None
            Store the dependency for message composition.
        """
        self.status = status

    def envelope(self) -> Envelope:
        """Declare the subject while leaving sender and recipients to the chain.

        Returns
        -------
        Envelope
            Subject declaration without performing I/O.
        """
        return Envelope(subject="Service status")

    def content(self) -> Content:
        """Build a literal text body from the retained status service.

        Returns
        -------
        Content
            Plain-text body containing the synthetic service status.
        """
        return Content(text=self.status.description())


class MailDependenciesDemoCommand(BaseCommand):
    """Compare native injection, facade identity and Mailable construction."""

    signature: str = "mail:dependencies-demo"
    description: str = "Verify mail dependencies using two local MIME files."
    timestamps: bool = False

    async def handle(self, app: IApplication, mail: IMailManager) -> int:
        """Store two independent messages through the shared application manager.

        Parameters
        ----------
        app : IApplication
            Booted application supplying the native service container.
        mail : IMailManager
            Mail singleton injected into the command action.

        Returns
        -------
        int
            Zero after checking identities, recipients and parsed message bodies.
        """
        assert await Mail.resolve() is mail
        assert await app.make(IMailManager) is mail
        base = mail.mailer("file").fromAddress("status@example.com")
        first = await base.to("ana@example.com").send(InjectedStatusMail)
        second = await base.to("bob@example.com").send(
            InjectedStatusMail(PublicMailStatus()),
        )
        assert first.recipients == ("ana@example.com",)
        assert second.recipients == ("bob@example.com",)
        for result in (first, second):
            assert result.status is MailStatus.STORED
            assert result.file_path is not None
            parsed = BytesParser(policy=policy.default).parsebytes(
                result.file_path.read_bytes(),
            )
            assert parsed["Subject"] == "Service status"
            assert (
                parsed.get_body(preferencelist=("plain",)).get_content().strip()
                == "All services are operational."
            )
            self.writeLine(f"stored={result.file_path.name}")
        self.writeLine(
            "same_manager=True; class_and_instance=True; isolated_recipients=True",
        )
        return 0
```


The command prints two `.eml` names and ends with `same_manager=True; class_and_instance=True; isolated_recipients=True`. Files are stored under `MAIL_FILE_PATH`; inspect and remove them when finished. They are not sent through SMTP. Each branch retains independent recipients although both start from the same manager.

The `Mail` facade and `IMailManager` contract access the same application manager. Import the facade from `orionis.support.facades`; use `orionis.mail.contracts.manager.IMailManager` for injection.
