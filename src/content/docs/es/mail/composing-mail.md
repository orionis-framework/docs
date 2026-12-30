---
title: "Crear clases de correo"
description: "Genera clases Mailable, declara destinatarios con Envelope y normaliza direcciones con Address."
editUrl: true
lastUpdated: false
---

Un `Mailable` reúne el asunto, los destinatarios, el contenido y los adjuntos de una notificación reutilizable. Sus métodos declaran el mensaje; el envío asíncrono se encarga después de renderizar las vistas, leer los adjuntos y entregar el MIME al transporte. Así puedes mantener una bienvenida o confirmación fuera del controlador.

Para un mensaje puntual, consulta [envío y resultados](/es/mail/sending-and-results). La selección del mailer se explica en [configuración](/es/mail/configuration).

Desde la raíz de tu aplicación existente, consulta la [guía de contexto](/es/mail#mail-demo), usando el runtime que ya configuraste. Los componentes siguientes se ejecutan dentro de esa aplicación; las declaraciones `Content`, `Envelope` y `Attachment` también pueden construirse sin arrancarla.

<a id="mailable-construction"></a>

## Definir una notificación con datos propios

Reemplaza el contenido de `app/notifications/personal_welcome_mail.py` por una declaración enfocada en tu caso de uso:

```python
from orionis.mail import Content, Envelope, Mailable


class PersonalWelcomeMail(Mailable):
    """Declare a reusable welcome notification with explicit business data."""

    __slots__ = ("recipient", "name")

    def __init__(self, recipient: str, name: str) -> None:
        """Store the data and dependencies needed by the notification.

        Parameters
        ----------
        recipient : str
            Mailbox receiving this notification.
        name : str
            Display name included in the message content.

        Returns
        -------
        None
            Retain inputs without sending a message.
        """
        self.recipient = recipient
        self.name = name

    def envelope(self) -> Envelope:
        """Declare the message subject and recipient options.

        Returns
        -------
        Envelope
            Headers augmented by explicit sending options.
        """
        return Envelope(subject="Welcome", to=self.recipient)

    def content(self) -> Content:
        """Declare the notification's literal bodies or template context.

        Returns
        -------
        Content
            Content rendered only when the message is prepared.
        """
        return Content(
            view="emails.personal_welcome",
            text=f"Welcome, {self.name}.",
            data={"name": self.name},
        )
```

Con la configuración de vistas predeterminada, crea `resources/views/emails/personal_welcome.html`:

```html
<p>Welcome, {{ name }}.</p>
```

`recipient` y `name` son datos del constructor de esta clase, no parámetros especiales del framework. `data` es el contexto que recibirá Jinja. Los atributos del mailable no se exponen automáticamente a las vistas. La [guía de contenido y vistas](/es/mail/content-and-views) desarrolla las alternativas HTML y texto.

En una aplicación iniciada, un controlador puede enviar la instancia:

```python
from app.notifications.personal_welcome_mail import PersonalWelcomeMail
from orionis.http import JSONResponse
from orionis.support.facades import Mail


class WelcomeController:
    """Store a welcome notification through the configured file mailer."""

    async def __call__(self) -> JSONResponse:
        """Store the welcome message and report its publication status.

        Returns
        -------
        JSONResponse
            JSON response identifying the stored outcome.
        """
        manager = await Mail.resolve()
        result = await (
            manager.mailer("file")
            .fromAddress("notifications@example.com", "Example App")
            .send(PersonalWelcomeMail("ana@example.com", "Ana"))
        )
        return JSONResponse({"status": result.status.value})
```

El ejemplo utiliza el mailer configurado con nombre `file`: guarda el mensaje y devuelve el estado `stored`. Cambia la selección conforme a tu [configuración](/es/mail/configuration). `send()` es la operación asíncrona; construir `PersonalWelcomeMail` no renderiza ni envía nada.

## Enviar una instancia o una clase

Al pasar una **instancia**, `send()` utiliza ese objeto. Su constructor ya se ejecutó y el framework no vuelve a inyectarle dependencias. Es la opción adecuada cuando has obtenido datos de negocio mediante una consulta o una operación asíncrona previa.

Al pasar una **clase derivada de `Mailable`**, el manager ejecuta `await app.build(Clase)` para cada envío. El contenedor construye una nueva instancia e inyecta las dependencias de su constructor. Esto también permite enviar la clase generada por `make:mail`, cuyo constructor recibe `IApplication`.

Guarda la siguiente clase completa en `app/notifications/project_notice_mail.py`. Utiliza la configuración de la aplicación y no requiere argumentos de negocio:

```python
from orionis.foundation.contracts.application import IApplication
from orionis.mail import Content, Envelope, Mailable


class ProjectNoticeMail(Mailable):
    """Declare a notice using application configuration."""

    __slots__ = ("application",)

    def __init__(self, application: IApplication) -> None:
        """Store the data and dependencies needed by the notification.

        Parameters
        ----------
        application : IApplication
            Booted application supplied by the container.

        Returns
        -------
        None
            Retain inputs without sending a message.
        """
        self.application = application

    def envelope(self) -> Envelope:
        """Declare the message subject and recipient options.

        Returns
        -------
        Envelope
            Headers augmented by explicit sending options.
        """
        return Envelope(subject="Project notice")

    def content(self) -> Content:
        """Declare the notification's literal bodies or template context.

        Returns
        -------
        Content
            Content rendered only when the message is prepared.
        """
        name = str(self.application.config("app.name"))
        return Content(text=f"A notification from {name}.")
```

Después de definir o importar `ProjectNoticeMail`, un servicio asíncrono puede enviarla así:

```python
from app.notifications.project_notice_mail import ProjectNoticeMail
from orionis.mail import MailResult
from orionis.support.facades import Mail


class ProjectNoticeService:
    """Store an application-built notification through the mail manager."""

    async def send(self) -> MailResult:
        """Store the application-built project notice locally.

        Returns
        -------
        MailResult
            Local publication outcome and the stored MIME file path.
        """
        manager = await Mail.resolve()
        return await (
            manager.mailer("file")
            .fromAddress("notifications@example.com", "Example App")
            .to("ana@example.com")
            .send(ProjectNoticeMail)
        )
```

No pases una clase que necesita `recipient: str` o `name: str` esperando que el manager invente esos valores; prepara una instancia como en `PersonalWelcomeMail`. Los fallos al construir la clase se presentan como `MailCompositionException` y conservan la causa original. Consulta [manager e inyección](/es/mail/manager-and-injection) para resolver servicios mediante contratos.

```python
from app.notifications.project_notice_mail import ProjectNoticeMail


async def build_notice(app):
    notice = await app.build(ProjectNoticeMail)
    return notice.envelope().subject
```

## Contrato completo de Mailable

`Mailable` es una clase abstracta con `__slots__ = ()`. Cada subclase decide sus atributos y puede declarar sus propios `__slots__`, como los ejemplos anteriores. No impone inmutabilidad a los objetos de aplicación.

<a id="mailable-envelope"></a>
### `envelope(self) -> Envelope`

Es obligatorio y devuelve los encabezados y destinatarios de la notificación. Debe ser síncrono y no recibe argumentos adicionales. Puede dejar el remitente o los destinatarios pendientes de la configuración y de las opciones del envío.

```python
from orionis.mail import Mailable


def check_subject(notice: Mailable):
    return notice.envelope().subject
```

<a id="mailable-content"></a>
### `content(self) -> Content`

Es obligatorio y devuelve la declaración del cuerpo. También es síncrono y sin parámetros. Devuelve `Content`, no una cadena, un objeto de respuesta HTTP ni una vista pendiente.

```python
from orionis.mail import Mailable


def preview_content(notice: Mailable):
    return notice.content()
```

<a id="mailable-attachments"></a>
### `attachments(self) -> Sequence[Attachment]`

Es opcional; la implementación base devuelve `()`. Para adjuntar un documento ya guardado en Storage, devuelve una lista o tupla de declaraciones:

```python
from collections.abc import Sequence
from orionis.mail import Attachment, Content, Envelope, Mailable


class GuideMail(Mailable):
    """Declare a notification carrying an existing Storage document."""

    __slots__ = ()

    def envelope(self) -> Envelope:
        """Declare the message subject and recipient options.

        Returns
        -------
        Envelope
            Headers augmented by explicit sending options.
        """
        return Envelope(subject="User guide", to="ana@example.com")

    def content(self) -> Content:
        """Declare the notification's literal bodies or template context.

        Returns
        -------
        Content
            Content rendered only when the message is prepared.
        """
        return Content(text="Your guide is attached.")

    def attachments(self) -> Sequence[Attachment]:
        """Declare the Storage files to read during message preparation.

        Returns
        -------
        Sequence[Attachment]
            Deferred attachment declarations in their MIME order.
        """
        return (
            Attachment.fromStorage(
                "documents/guide.pdf",
                disk="local",
                name="User Guide.pdf",
                mime_type="application/pdf",
            ),
        )
```

El path es lógico dentro del disco; la lectura ocurre al enviar. La [guía de adjuntos desde Storage](/es/mail/attachments) explica cómo guardar archivos mediante la fachada `Storage`, resolver discos y gestionar errores. Un generador o un iterador asíncrono no sustituye a la secuencia requerida.

```python
from orionis.mail import Mailable


def attachment_count(notice: Mailable):
    return len(notice.attachments())
```

### Orden de declaración y errores

El pipeline llama directamente a `envelope()`, después a `content()` y después a `attachments()`. Valida cada resultado antes de continuar. Ninguno se ejecuta mediante el inyector de métodos: no agregues parámetros `Request`, repositorios u otros servicios a sus firmas. Inyecta servicios en el constructor o prepara los datos antes del envío.

Una implementación `async def` devuelve una corrutina y se rechaza con `MailCompositionException`; el pipeline no la espera. Los tipos de retorno incorrectos y los errores producidos por las declaraciones también impiden llegar al transporte. Las excepciones de las declaraciones conservan la causa original.

Mantén los métodos repetibles. El pipeline no modifica el mailable, pero tampoco congela su estado: no cambies una instancia compartida mientras se utiliza en varios envíos.

<a id="envelope"></a>

## Envelope: asunto y grupos de destinatarios

Todos los argumentos son por nombre:

```text
Envelope(
    *,
    subject: str = "",
    from_address: str | Address | None = None,
    to: Recipients = (),
    cc: Recipients = (),
    bcc: Recipients = (),
    reply_to: Recipients = (),
)
```

`subject` es texto literal; una cadena vacía es válida. `from_address` es el remitente y puede quedar en `None` para utilizar la configuración. `to` identifica destinatarios visibles principales; `cc`, otros destinatarios visibles; `bcc`, destinatarios ocultos; `reply_to`, las direcciones para responder. El constructor transforma el remitente en `Address | None` y cada grupo en `tuple[Address, ...]`, copiando las colecciones de entrada.

```python
from orionis.mail import Address, Envelope

envelope = Envelope(
    subject="Monthly report",
    from_address=Address("notifications@example.com", "Example App"),
    to=[Address("ana@example.com", "Ana"), "ana@EXAMPLE.COM"],
    cc="ops@example.com",
    bcc="archive@example.com",
    reply_to="support@example.com",
)
assert len(envelope.to) == 1
assert envelope.to[0].name == "Ana"
assert envelope.recipients() == (
    "ana@example.com", "ops@example.com", "archive@example.com",
)
```

<a id="envelope-recipients"></a>
### `recipients(self) -> tuple[str, ...]`

Devuelve la unión sin duplicados de `To`, `Cc` y `Bcc`, en ese orden. Excluye `Reply-To`. Una dirección puede estar en `To` y `Cc` y conservar ambos encabezados; el transporte la recibe una vez. No puede estar simultáneamente en `Bcc` y en un grupo visible: esa combinación causa `MailCompositionException`.

Un `Envelope()` incompleto es válido como declaración. Antes del transporte se exige un remitente y al menos un destinatario entre `To`, `Cc` y `Bcc`. El compositor omite el encabezado `Bcc` del MIME y conserva esos destinatarios únicamente en el sobre de transporte.

```python
from orionis.mail import Envelope

envelope = Envelope(to="team@example.com", cc="audit@example.com")
print(envelope.recipients())
```

<a id="address"></a>

## Address y formas de declarar destinatarios

`Address(address: str, name: str | None = None)` es un objeto de valor inmutable para un buzón y su nombre visible. Usa `Address("ana@example.com", "Ana")`; no introduzcas `"Ana <ana@example.com>"` ni varias direcciones separadas por comas en `address`.

El dominio se normaliza a IDNA en minúsculas y se conserva la capitalización de la parte local. Se permiten buzones internacionales; que el transporte pueda enviarlos depende de su soporte de SMTPUTF8. La validación rechaza encabezados ambiguos y caracteres de control o separación de líneas. No consulta DNS ni comprueba que exista la cuenta.

<a id="address-asheader"></a>
### `asHeader(self) -> email.headerregistry.Address`

Convierte el objeto en un valor de encabezado de la biblioteca estándar; no envía el correo:

```python
from orionis.mail import Address

address = Address("Ana@EXAMPLE.COM", "Ana López")
assert address.address == "Ana@example.com"
assert address.asHeader().display_name == "Ana López"
assert address.asHeader().addr_spec == "Ana@example.com"
```

El alias `Recipients`, definido en `orionis.mail.types`, acepta `str | Address | list[str | Address] | tuple[str | Address, ...]`. No admite sets, generadores ni `None`. Una tupla `(email, nombre)` significa dos entradas de destinatarios, no una pareja buzón/nombre: utiliza `Address` para eso.

<a id="address-one_address"></a>
### `one_address(value: str | Address, name: str | None = None) -> Address`

Normaliza un único buzón. Un `Address` existente se devuelve tal cual si no añades `name`; un segundo nombre causa `MailCompositionException`.

```python
from orionis.mail.entities.address import one_address

owner = one_address("team@example.com", "Team")
print(owner.asHeader())
```

<a id="address-addresses"></a>
### `addresses(value: Recipients, name: str | None = None) -> tuple[Address, ...]`

Normaliza una declaración y elimina duplicados por dirección normalizada. Conserva el orden y el nombre de la primera aparición. `name` solo se permite al pasar una cadena individual, no una lista o tupla. Ambos helpers se importan de su módulo:

```python
from orionis.mail import Address
from orionis.mail.entities.address import addresses, one_address

ana = one_address("ana@example.com", "Ana")
assert one_address(ana) is ana
recipients = addresses([
    ana,
    "ana@EXAMPLE.COM",
    Address("ops@example.com", "Operations"),
])
assert recipients == (ana, Address("ops@example.com", "Operations"))
```

## Precedencia de las opciones del envío

Las opciones explícitas de la cadena se aplican sobre el `Envelope` del mailable:

- `fromAddress()` reemplaza su remitente. Si el resultado sigue siendo `None`, el manager utiliza `mail.from_address`.
- `subject()` reemplaza su asunto, incluso si el nuevo asunto es `""`.
- `to()`, `cc()`, `bcc()` y `replyTo()` añaden destinatarios después de los declarados; se normalizan y deduplican por grupo. Se vuelve a validar el conflicto entre destinatarios visibles y Bcc.
- Los adjuntos de la cadena se añaden después de los devueltos por `attachments()`.

El contenido procede exclusivamente de `content()`. `send(mailable)` no acepta un `data` ni un callback adicional, aunque sea `None`; esas variantes corresponden al envío directo y se documentan en [envío y resultados](/es/mail/sending-and-results).

`Envelope` y `Address` son inmutables. Sus validaciones producen `MailCompositionException`; la [referencia de API](/es/mail/api-reference) reúne firmas y errores del módulo.

<a id="ejecutar-una-notificación-completa-y-comprobar-el-mime"></a>

## Comprobación opcional: Ejecutar una notificación completa y comprobar el MIME

Desde la raíz de tu aplicación existente, añade este módulo completo como `app/console/commands/mail_composition_demo_command.py` (o al directorio equivalente que ya descubre tu bootstrap). Ejecútalo con `uv run orionis mail:composition-demo`. El comando recibe sus servicios del contenedor activo; no inicia ni cierra otra aplicación. Selecciona el mailer `file` ya configurado y conserva sus archivos para inspección.

```python
# ruff: noqa: S101, T201
# Keep explicit checks and diagnostic output in this runnable tutorial.
"""Run the documented checks within the existing application lifecycle."""

from email import policy
from email.parser import BytesParser

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.mail import Content, Envelope, Mailable, MailStatus
from orionis.mail.contracts import IMailManager


class WelcomeMail(Mailable):
    """Declare a welcome message using explicit notification data."""

    def __init__(self, recipient: str, name: str) -> None:
        """Store the recipient and display name for this notification.

        Parameters
        ----------
        recipient : str
            Mailbox receiving the welcome message.
        name : str
            Display name inserted into the plain-text body.

        Returns
        -------
        None
            Retain data without rendering or sending anything.
        """
        self.recipient = recipient
        self.name = name

    def envelope(self) -> Envelope:
        """Declare the default subject and visible recipient.

        Returns
        -------
        Envelope
            Notification headers augmented by sending options.
        """
        return Envelope(subject="Welcome", to=self.recipient)

    def content(self) -> Content:
        """Declare a literal plain-text welcome body.

        Returns
        -------
        Content
            Body requiring no template or HTTP request.
        """
        return Content(text=f"Welcome, {self.name}.")


class ProjectNoticeMail(Mailable):
    """Declare a notification whose constructor receives the application."""

    def __init__(self, application: IApplication) -> None:
        """Store the injected application for synchronous declarations.

        Parameters
        ----------
        application : IApplication
            Booted application supplied by the container.

        Returns
        -------
        None
            Retain the dependency without performing I/O.
        """
        self.application = application

    def envelope(self) -> Envelope:
        """Declare the notice subject while leaving recipients to the caller.

        Returns
        -------
        Envelope
            Headers completed by the sending branch.
        """
        return Envelope(subject="Project notice")

    def content(self) -> Content:
        """Read the application name into a plain-text declaration.

        Returns
        -------
        Content
            Body identifying the configured application.
        """
        return Content(
            text=f"A notification from {self.application.config('app.name')}.",
        )


class MailCompositionDemoCommand(BaseCommand):
    """Inspect reusable notifications in the existing application."""

    signature: str = "mail:composition-demo"
    description: str = "Inspect reusable notifications in the existing application."
    timestamps: bool = False

    async def handle(self, manager: IMailManager, app: IApplication) -> int:
        """Inspect reusable notifications in the existing application.

        Parameters
        ----------
        manager : IMailManager
            Native mail manager supplied by the existing application.
        app : IApplication
            Current application supplying paths, configuration and container services.

        Returns
        -------
        int
            Zero after the documented checks pass.
        """
        base = manager.mailer("file").fromAddress("notices@example.test", "Demo")
        notification = WelcomeMail("ana@example.test", "Ana")
        result = (
            await base.to("ana@EXAMPLE.TEST")
            .cc("ops@example.test")
            .bcc("archive@example.test")
            .replyTo("support@example.test")
            .subject("Account ready")
            .send(notification)
        )
        assert result.status is MailStatus.STORED
        assert result.recipients == (
            "ana@example.test",
            "ops@example.test",
            "archive@example.test",
        )
        assert result.file_path is not None
        mime = BytesParser(policy=policy.default).parsebytes(
            result.file_path.read_bytes(),
        )
        assert str(mime["Subject"]) == "Account ready"
        assert mime["Bcc"] is None
        assert "archive@example.test" not in str(mime)
        assert mime.get_content().strip() == "Welcome, Ana."
        assert notification.envelope().subject == "Welcome"
        other = await base.to("other@example.test").subject("Independent").raw("Ready")
        assert other.recipients == ("other@example.test",)
        injected = await base.to("owner@example.test").send(ProjectNoticeMail)
        assert injected.file_path is not None
        parsed = BytesParser(policy=policy.default).parsebytes(
            injected.file_path.read_bytes(),
        )
        assert (
            parsed.get_content().strip()
            == f"A notification from {app.config('app.name')}."
        )
        print("instance: merged options, deduplication and hidden Bcc verified")
        print("branches: isolated; class: application dependency injected")
        return 0
```

Ejecuta `uv run orionis mail:composition-demo`. Debe terminar con código cero y mostrar las comprobaciones descritas en el código. La aplicación conserva los `.eml` publicados según su política; el comando no altera el mailer predeterminado ni la configuración SMTP. Los errores de composición ocurren antes de llamar al transporte.

<a id="generar-una-clase"></a>

## Plantilla opcional: Generar una clase

Desde la raíz del proyecto, genera un archivo de ejemplo independiente del recorrido inicial:

```bash
uv run orionis make:mail personal_welcome
```

La sintaxis es `make:mail name`. `name` es un argumento posicional obligatorio de tipo `str`; el comando no incorpora opciones adicionales a `-h` / `--help` ni una opción para sobrescribir. El destino es `app.path("app_notifications")`, que en la estructura predeterminada corresponde a `app/notifications`.

| Entrada | Archivo predeterminado | Clase |
| --- | --- | --- |
| `personal_welcome` | `app/notifications/personal_welcome_mail.py` | `PersonalWelcomeMail` |
| `welcome` | `app/notifications/welcome_mail.py` | `WelcomeMail` |
| `billing/invoice` | `app/notifications/billing/invoice_mail.py` | `InvoiceMail` |
| `welcome_mail` | `app/notifications/welcome_mail.py` | `WelcomeMail` |

El generador acepta subdirectorios con `/` o `\`, crea los directorios necesarios y elimina una extensión indicada en el último componente. Convierte archivos y directorios a minúsculas y añade `_mail` al archivo y `Mail` a la clase cuando falta. La clase se forma a partir de componentes separados por `_`: usa `order_ready` para obtener `OrderReadyMail`. No convierte automáticamente CamelCase a snake_case: `WelcomeMail` produce `welcomemail.py`.

Los componentes normalizados deben cumplir `[a-z][a-z0-9_]*`. No se admiten rutas absolutas ni componentes vacíos, `.` o `..`. Un archivo existente causa un error; no se reemplaza.

La plantilla genera un constructor que recibe `IApplication`, `envelope()` que consulta `mail.from_address.address` y `mail.from_address.name`, y `content()` que devuelve `Content(text="Notification message")`. El asunto inicial es `"Notification subject"`. No agrega destinatarios: debes declararlos o incorporarlos al enviar. Hereda `attachments()`, cuyo resultado inicial es `()`.

```python
from orionis.foundation.contracts.application import IApplication


def notification_path(app: IApplication):
    return app.path("app_notifications")
```
