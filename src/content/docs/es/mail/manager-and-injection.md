---
title: "Fachada e inyección de Mail"
description: "Utiliza Mail e IMailManager en controladores, servicios, providers y constructores de clases Mailable."
editUrl: true
lastUpdated: false
---

Desde la raíz de tu aplicación existente, consulta la [guía de contexto](/es/mail#mail-demo). Ejecuta los ejemplos desde esa aplicación con Orionis, su proveedor nativo y el mailer `file` configurado.

<a id="facade"></a>

## Fachada en una aplicación iniciada

`MailProvider` se inicia con los providers nativos, registra el manager y fija la fachada. Sus métodos fluidos son síncronos; los terminales `send()`, `raw()` y `html()` requieren `await`.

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

El ejemplo no necesita remitente global porque lo declara en la cadena. Selecciona `file`, que publica un `.eml` y no envía a un servidor SMTP. La guía de [configuración](/es/mail/configuration) explica el directorio y los requisitos del filesystem.

Si utilizas un arranque personalizado y todavía no se ha fijado la fachada, resuelve `mail = await Mail.resolve()` antes de encadenar `mail.to(...)`. Importar la clase en un script externo no inicia la aplicación ni sus servicios. En el arranque estándar la fachada ya queda fijada por el provider de correo.

<a id="injection"></a>

## Inyección por constructor

Recibe el contrato cuando varias operaciones del controlador necesitan correo. Guarda este ejemplo en `app/http/controllers/receipt_mail_controller.py`:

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

Registra la acción en el archivo de rutas API configurado:

```python
from app.http.controllers.receipt_mail_controller import ReceiptMailController
from orionis.support.facades import Route

Route.post("/receipts/{order_id:int}/mail-preview", [ReceiptMailController, "preview"])
```

El contenedor construye el controlador, resuelve `IMailManager` y aporta `order_id` a la acción desde la ruta. `mail` no es un campo de la petición. Aplicar autorización y elegir el destinatario según tu negocio corresponde al componente que llama al servicio; este ejemplo muestra una previsualización local con datos explícitos.

## Inyección por método

Si solo una acción necesita correo, declara la dependencia en ella:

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

Registra la clase como controlador invokable según [controladores](/es/http/controllers). La inyección ocurre cuando el contenedor invoca la acción. Una llamada Python directa a `controller.__call__()` requiere que tú aportes el argumento.

## Servicios de aplicación

El mismo contrato funciona en constructores de servicios que construya el contenedor. Estos pueden consumirse desde controladores, comandos, jobs o MCP con soporte de inyección:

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

Recibe `ReceiptMailer` en el componente consumidor y espera su operación. El manager es compartido, pero cada configuración fluida devuelve una cadena nueva: conserva esa cadena. Un `Message` de callback pertenece a una sola operación y se modifica de forma distinta; consulta [envío y resultados](/es/mail/sending-and-results).

## Dependencias en una clase Mailable

Cuando envías **la clase**, el manager llama a `app.build()` para construir una instancia nueva y resolver sus dependencias de constructor:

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

`PublicStatus` es un servicio concreto sin dependencias que el contenedor puede construir. Si utilizas un contrato propio, registra su implementación como explica el [contenedor](/es/application/container).

Los hooks `envelope()`, `content()` y `attachments()` son **síncronos**, sin parámetros adicionales. Se llaman directamente, sin inyección de método; tampoco se espera un resultado awaitable. Si necesitas datos obtenidos con I/O asíncrono, prepáralos en tu servicio y pasa una **instancia** de Mailable con esos datos. Enviar una instancia no vuelve a construirla ni inyecta retroactivamente sus dependencias.

```python
from orionis.mail import Mailable
from orionis.foundation.contracts.application import IApplication


async def inspect_notice(app: IApplication, notice_type: type[Mailable]):
    notice = await app.build(notice_type)
    return notice.envelope().subject, len(notice.attachments())
```

<a id="manager-construction"></a>

## Ciclo de vida del manager

```text
MailManager(app: IApplication, composer: MailComposer) -> None
```

Conserva la aplicación, el composer y un registro de factorías. Hereda de `PendingMail` para ofrecer las operaciones fluidas y terminales, y cumple `IMailManager`. La [API de envío](/es/mail/sending-and-results) documenta todos esos métodos; [extend()](/es/mail/transports-and-extensions#custom-transports) registra implementaciones adicionales.

El manager lee `app.config("mail")` en cada entrega, selecciona mailer y driver, incorpora el remitente global si falta, compone todo el mensaje y después construye el transporte. Conserva las **factorías**, no una conexión SMTP ni una instancia de transporte reutilizada entre envíos. La factoría puede ser síncrona o asíncrona y debe devolver un `IMailTransport`.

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

Para una prueba de integración aislada, pasa la aplicación y los servicios de la prueba. En un controlador usa el servicio inyectado.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.mail.manager import MailManager
from orionis.mail.composer import MailComposer


def preview_chain(app: IApplication, composer: MailComposer):
    manager = MailManager(app, composer)
    return manager.mailer("file").to("reader@example.com")
```

## Utilizarlo desde un provider

El provider nativo registra `MailComposer → MailComposer` e `IMailManager → MailManager` como singletons; el composer requiere `IViewEngine` e `IStorageManager`. No necesitas repetir estos bindings.

Si un provider propio necesita configurar un driver, utiliza `mail = await self.app.make(IMailManager)` dentro de su hook asíncrono y llama a `mail.extend(...)` con una factoría real. Los hooks `register()` y `boot()` no reciben automáticamente dependencias como las acciones HTTP. Registra extensiones antes de utilizarlas y consulta el [ejemplo completo de transporte](/es/mail/transports-and-extensions#custom-transports).

En una prueba con una aplicación nueva, ejecuta el proveedor antes de resolver el servicio. Omite este paso en el arranque normal.

```python
from orionis.mail.provider import MailProvider


async def install_for_test(app):
    provider = MailProvider(app)
    provider.register()
    await provider.boot()
```

<a id="comprobar-la-inyección-desde-un-comando"></a>

## Comprobación opcional: Comprobar la inyección desde un comando

Guarda el siguiente módulo completo como `app/console/commands/mail_dependencies_demo_command.py`. Ejecuta `uv run orionis mail:dependencies-demo` desde la raíz. El contenedor inyecta `IApplication` e `IMailManager`, construye la clase de correo con su dependencia y compara ese flujo con una instancia creada explícitamente.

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


El comando imprime dos nombres `.eml` y termina con `same_manager=True; class_and_instance=True; isolated_recipients=True`. Los archivos se guardan en `MAIL_FILE_PATH`; puedes inspeccionarlos y eliminarlos cuando termines. No se envían por SMTP. Los destinatarios de cada rama son independientes aunque ambas parten del mismo manager.

La fachada `Mail` y el contrato `IMailManager` acceden al mismo manager de la aplicación. Importa la fachada desde `orionis.support.facades`; para inyección utiliza `orionis.mail.contracts.manager.IMailManager`.
