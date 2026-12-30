---
title: "Correo"
description: "Crear y comprobar mensajes con Orionis: Mailable, cuerpos alternativos, configuración, fachada, inyección y previews locales sin SMTP."
editUrl: true
lastUpdated: false
---

Orionis construye correos **MIME**: encabezados, cuerpo de texto y/o HTML y adjuntos. Después pasa los bytes y los destinatarios al transporte elegido. Puedes publicar un archivo `.eml` para inspección local o utilizar un servidor SMTP para intentar la entrega.

Compón la notificación en un `Mailable` y llama al manager de correo existente desde la acción siguiente. Esta vista previa local selecciona `file` de forma explícita y conserva el transporte habitual de la aplicación. La inspección CLI y las pruebas son opcionales y no envían correo por Internet.

## Conceptos antes del primer envío

| Concepto | Qué representa |
| --- | --- |
| Mailer | Entrada de `config/mail.py`, seleccionada mediante `mailer("file")` o `MAIL_MAILER`. |
| Driver / transporte | Implementación que publica el mensaje; los drivers nativos son `file` y `smtp`. |
| `Envelope` | Asunto, remitente y grupos `To`, `Cc`, `Bcc` y `Reply-To`. |
| `Content` | Texto/HTML literales o nombres de vistas y su contexto. |
| `Mailable` | Clase que declara sobre, contenido y adjuntos de forma síncrona, sin enviar. |
| `PendingMail` | Cadena de opciones de un envío; sus métodos fluidos devuelven otra cadena. |
| `MailResult` | Resultado confirmado por el transporte, que debes interpretar según su estado. |

`STORED` significa que existe un `.eml` completo; `ACCEPTED` significa aceptación SMTP para todos los destinatarios; `PARTIAL`, aceptación de algunos y rechazo de otros. **Ninguno confirma lectura ni llegada al buzón.**

<a id="mail-demo"></a>

<a id="preparar-una-aplicación-reproducible"></a>

## Usar la aplicación existente

Usa el componente dentro de tu aplicación Orionis existente y conserva su entorno, versión de dependencias, claves y servicios registrados. El controlador siguiente consume directamente el manager de la aplicación; integra su acción en una ruta o servicio actual cuando ya sea responsable de esa operación.

Añade los registros HTTP al archivo de rutas que ya carga el bootstrap y conserva sus middlewares y demás rutas. Los ejemplos CLI y módulos `TestCase` posteriores son comprobaciones opcionales; incorpóralos a las rutas de comandos/pruebas del proyecto solo si vas a utilizarlos. El servidor y los dispatchers existentes gestionan el arranque y el cierre.

Para los envíos de práctica, comprueba que `config/mail.py` contiene un mailer llamado `file` con driver `file` y un directorio escribible. Los ejemplos lo seleccionan explícitamente: no es necesario cambiar `MAIL_MAILER` ni el SMTP de la aplicación. Si el correo del ejemplo no declara remitente, utiliza el remitente global que ya configuraste o añade `.fromAddress("notifications@example.com")` a esa cadena.

El directorio del transporte File debe admitir enlaces duros, como NTFS. Sus `.eml` permanecen para inspección hasta que tu política los retire; contienen el mensaje completo. No publiques ese directorio como contenido estático.


Si un archivo, una clase, una firma de comando o una ruta del ejemplo ya existe en tu aplicación, conserva su implementación y elige otro nombre para el ejercicio; actualiza sus imports y registros de forma consistente. Los generadores no requieren sobrescribir archivos actuales. Para las vistas, añade archivos nuevos bajo la ruta configurada y conserva cualquier plantilla existente.

## Declarar un mensaje reutilizable

Guarda la clase siguiente en `app/notifications/welcome_mail.py`, bajo la ruta `app_notifications` actual. Si una notificación ya realiza esa operación, integra allí la declaración; en otro caso utiliza un archivo y una clase con nombres libres:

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


Construir `WelcomeMail("Ana")` no renderiza vistas ni abre conexiones. Los métodos `envelope()` y `content()` son **síncronos** y se evalúan durante el envío. Aquí el remitente procede de `.env` y los destinatarios, de la cadena. El nombre es un dato del cuerpo, no la dirección de correo.

El HTML de `Content(html=...)` es literal: Orionis no escapa ni interpreta esa cadena como plantilla. Este ejemplo usa `html.escape()` explícitamente. Para Jinja y alternativas basadas en plantillas, continúa con [contenido y vistas](/es/mail/content-and-views).

<a id="usar-el-servicio-desde-http"></a>

## Enviar un Mailable desde una acción de la aplicación

Crea `app/http/controllers/mail_preview_controller.py`:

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


Añade este registro a `routes/api.py`, el archivo API registrado por `bootstrap/app.py`; conserva tus otras rutas:

```python
"""Register the synthetic mail preview in the application's API route file."""

from app.http.controllers.mail_preview_controller import MailPreviewController
from orionis.support.facades import Route


Route.post("/api/demo/mail/preview", [MailPreviewController, "preview"])
```


Si deseas comprobar la acción por HTTP, usa el servidor y el origen que ya atienden esta aplicación. La URL local siguiente es ilustrativa: adapta su origen y los requisitos actuales de autenticación/middleware.

```shell
curl -X POST http://127.0.0.1:8000/api/demo/mail/preview
```

La respuesta es HTTP **200** con `status: "stored"` y un `message_id` generado para esa operación. Cada POST guarda un archivo nuevo; no devuelve su ruta interna ni envía a los destinatarios de ejemplo. Si PowerShell resuelve `curl` como un alias, utiliza `curl.exe`.

El kernel inyecta `IMailManager` en la acción; es el mismo servicio utilizado por la fachada del comando. No hace falta construir un manager ni registrar otra vez los proveedores nativos. Esta ruta es un ejercicio local con direcciones fijas: antes de exponer un envío real, aplica [autorización](/es/authentication/authorization), valida las entradas y controla quién puede iniciar envíos.

## Flujo de un envío

```mermaid
flowchart TD
  accTitle: Ciclo de composición y entrega de correo
  Access["Fachada Mail o inyección de IMailManager"] --> Pending["Cadena PendingMail independiente"]
  Pending --> Declare["Esperar send / raw / html"]
  Declare --> Composer["MailComposer: renderizar y leer adjuntos"]
  Composer --> MIME["PreparedMail: MIME y destinatarios separados"]
  MIME --> Transport["Transporte del mailer seleccionado"]
  Transport --> Result["MailResult: accepted / partial / stored"]
```


1. Los métodos fluidos como `to()` o `subject()` son síncronos: conserva la cadena que devuelven.
2. Espera un terminal: `raw(text)` para texto, `html(html)` para HTML, o `send(...)` para una vista, `Content` o `Mailable`.
3. El manager selecciona y normaliza el mailer; el composer renderiza las vistas y lee los adjuntos antes de construir e invocar su transporte.
4. El transporte devuelve `MailResult` o se propaga una excepción. El módulo no programa trabajos ni reintenta automáticamente.

Para enviar realmente, configura [SMTP](/es/mail/transports-and-extensions) y elige `.mailer("smtp")`. Cambiar solo `MAIL_MAILER` no altera un ejemplo que selecciona explícitamente `file`. Una aceptación o un fallo pueden afectar solo a algunos destinatarios; una cancelación o error de red puede dejar el resultado incierto. No reenvíes indiscriminadamente un mensaje que pudo haber sido aceptado.

Los adjuntos se declaran con `Attachment.fromStorage(...)` y una ruta relativa a un disco configurado. Se leen durante la preparación, no al construir la declaración, y se materializan en memoria junto con el MIME. El origen sigue perteneciendo a tu aplicación: Mail no lo elimina ni proporciona adjuntos inline/CID. La guía de [adjuntos](/es/mail/attachments) incluye archivos, streams y uploads persistidos.

Primero guarda el PDF en el disco local.

```python
from orionis.mail.contracts import IMailManager
from orionis.mail import Attachment


async def preview_report(mail: IMailManager):
    report = Attachment.fromStorage("reports/42.pdf", disk="local")
    preview = mail.mailer("file").to("reader@example.com").attach(report)
    return await preview.html("<p>Report attached.</p>")
```

<a id="preparar-e-inspeccionar-el-primer-mensaje"></a>

## Comprobación opcional: Preparar e inspeccionar el primer mensaje

Crea `app/console/commands/mail_demo_command.py` con este módulo completo. Utiliza el directorio de comandos que tu aplicación ya descubre:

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


Ejecuta:

```shell
uv run orionis mail:demo
```

Debes obtener estas dos primeras líneas y después `file=` con la ruta absoluta del `.eml` nuevo:

```text
status=stored; intended_recipients=2
plain_and_html=True; bcc_header_absent=True
```

Puedes abrir ese archivo con un cliente de correo o un editor. El comando conserva su salida para inspeccionarla; cada ejecución publica otro archivo. El parser comprueba el texto, el HTML y el identificador real del mensaje, no solo que exista un archivo.

**Bcc no aparece en los encabezados MIME**, aunque `result.recipients` conserva ese destinatario para la entrega. El archivo `.eml` no es un registro completo del sobre de transporte. Protege su contenido y no publiques el directorio de correo como archivos estáticos. Los grupos y sus conflictos se explican en [composición](/es/mail/composing-mail).

<a id="probar-el-recorrido-con-el-runner-nativo"></a>

## Comprobación opcional: Probar el recorrido con el runner nativo

Guarda este módulo como `tests/mail/test_mail_intro.py`. Reutiliza el `WelcomeMail` anterior y elimina solamente los archivos que cada prueba genera:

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

Las cuatro pruebas deben pasar. Verifican texto, alternativas, HTML escapado, Bcc, cadenas concurrentes y declaraciones rechazadas. Seleccionan explícitamente `file` y no necesitan un servidor SMTP. El directorio de salida debe ser escribible y admitir enlaces duros. Si la aplicación registra su propio comando `tests`, utiliza `uv run orionis test` para el runner incorporado.

## Recorrido por la documentación

- [Configuración](/es/mail/configuration): todas las propiedades, variables de entorno y validaciones.
- [Transportes y extensiones](/es/mail/transports-and-extensions): SMTP, archivos, lotes y drivers propios.
- [Clases Mailable](/es/mail/composing-mail): declaraciones, destinatarios y precedencia de opciones.
- [Contenido y vistas](/es/mail/content-and-views): texto, HTML, alternativas y contexto de plantillas.
- [Adjuntos desde Storage](/es/mail/attachments): guardar, adjuntar, inspeccionar y limpiar archivos propios.
- [Envío y resultados](/es/mail/sending-and-results): terminales, callbacks, resultados y errores.
- [Fachada e inyección](/es/mail/manager-and-injection): servicios, proveedores y construcción de clases.
- [Referencia técnica](/es/mail/api-reference): contratos, firmas, helpers y excepciones.

Si el trabajo debe sobrevivir al reinicio del proceso, usa un [job persistente](/es/queues) que reconstruya y envíe el mensaje con datos serializables. La transacción de base de datos y el envío de correo son efectos separados; una entrega aceptada no se deshace con un rollback.
