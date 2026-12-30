---
title: "Adjuntos desde Storage"
description: "Declara archivos de Storage como adjuntos, configura nombre y MIME y controla su lectura y ciclo de vida."
editUrl: true
lastUpdated: false
---

Los adjuntos de Mail son declaraciones de archivos de Storage. Se validan al declararse y se leen después, al preparar el mensaje, antes de ejecutar el transporte. La misma declaración puede utilizar un disco local o cloud mediante el contrato de Storage.

<a id="attachment"></a>

Desde la raíz de tu aplicación existente, consulta la [guía de contexto](/es/mail#mail-demo), usando el runtime que ya configuraste. Los componentes siguientes se ejecutan dentro de esa aplicación; las declaraciones `Content`, `Envelope` y `Attachment` también pueden construirse sin arrancarla.

## Attachment: declaración y campos

`Attachment` se exporta desde `orionis.mail`. Es una dataclass inmutable con argumentos solo por nombre:

```text
Attachment(
    *,
    path: str,
    disk: str | None = None,
    name: str | None = None,
    mime_type: str | None = None,
)
```

| Campo | Propósito y valor predeterminado |
|---|---|
| `path` | Obligatorio. Ruta lógica del archivo dentro del disco; se normaliza con las reglas de Storage. |
| `disk` | `None` utiliza el disco predeterminado de Storage. Una cadena selecciona un disco configurado y no puede estar vacía. |
| `name` | `None` utiliza el último segmento de la ruta como nombre visible. Si lo indicas, debe ser un nombre de archivo seguro, sin directorios. |
| `mime_type` | `None` deja la selección al metadata de Storage y a la inferencia. Un valor explícito debe tener formato `tipo/subtipo` sin parámetros y se normaliza a minúsculas. |

```python
from orionis.mail import Attachment


report = Attachment(
    path="reports/monthly.csv",
    disk="local",
    name="monthly-report.csv",
    mime_type="text/csv",
)
```

El nombre visible no renombra ni copia el archivo original. Una declaración válida puede apuntar a un archivo que aún no existe; el acceso del backend se comprueba al preparar el envío.

La normalización de rutas no autoriza el acceso a los documentos de un usuario. Resuelve el disco y la ruta desde datos de confianza, verifica que el destinatario pueda recibir ese archivo y valida los uploads antes de persistirlos. Mail no deduce esas reglas de un `path` recibido del cliente.

<a id="attachment-fromstorage"></a>

## fromStorage(): factoría disponible

```text
Attachment.fromStorage(
    path: str,
    *,
    disk: str | None = None,
    name: str | None = None,
    mime_type: str | None = None,
) -> Attachment
```

Esta factoría de clase devuelve la misma declaración validada que el constructor:

```python
from orionis.mail import Attachment


report = Attachment.fromStorage(
    "reports/monthly.csv",
    disk="local",
    name="monthly-report.csv",
    mime_type="text/csv",
)
```

No lee el archivo, no descarga un objeto cloud ni calcula sus bytes al llamarse. `fromStorage()` es la única factoría nativa de `Attachment`.

## Guardar y adjuntar con las fachadas

Este servicio crea un archivo mediante Storage y utiliza el transporte file para revisar el correo localmente:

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

Se resuelven los managers antes de utilizar sus métodos síncronos de selección. El ejemplo mantiene el informe en Storage; Mail no elimina el archivo fuente. El mensaje `.eml` contiene sus bytes completos y puede inspeccionarse sin contactar un servidor SMTP.

## Bytes, streams y otros orígenes

| Origen que tienes | Integración implementada |
|---|---|
| Ruta lógica de Storage | Constructor `Attachment(...)` o `Attachment.fromStorage(...)`. |
| `bytes` o texto generado | Guárdalo con `disk.put(...)` o `file.write(...)` y declara la ruta resultante. |
| Productor asíncrono de bytes | Persiste mediante `file.writeStream(...)` y adjunta ese archivo de Storage. |
| Upload HTTP | Valídalo y persístelo con la API de [uploads de Storage](/es/storage/streaming-and-uploads) antes de declararlo. |
| Ruta nativa externa, handle abierto o URL | No hay una factoría directa para estos orígenes. Importa el contenido a un disco configurado antes de adjuntarlo. |

`attach()` recibe una instancia de `Attachment`; pasar un `bytes`, un objeto `File`, un `Path` o un stream no lo convierte automáticamente. No existen `fromBytes()`, `fromPath()`, `fromStream()` ni `fromUrl()` en esta API.

```python
from orionis.storage.contracts import IFile


async def save_preview(report: IFile):
    saved = await report.write(b"id,total\n42,80\n", visibility="private")
    return saved.path()
```

### Inyección y archivo de trabajo temporal

Este componente recibe ambos servicios por constructor, genera el CSV por bloques y elimina el archivo de trabajo al finalizar la operación:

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

La limpieza pertenece al componente que creó el archivo. Un error de eliminación puede propagarse; no es una transacción de correo ni revierte una entrega. Si planeas reintentos, conserva el origen o garantiza que puede regenerarse. Consulta los [contextos y temporales de Storage](/es/storage/temporary-files-and-contexts).

## Adjuntos en un Mailable

Declara una secuencia en el método **síncrono** `attachments()`:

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

El envío debe aportar remitente y destinatarios, mediante la configuración o una cadena del manager. Los adjuntos del Mailable se combinan primero con los agregados mediante `.attach(...)`, conservando ese orden. No se deduplican: declarar el mismo archivo dos veces produce dos partes. Consulta la [composición de mensajes](/es/mail/composing-mail).

## Lectura, MIME y recursos

Durante la preparación, el composer selecciona `storage.disk(attachment.disk).file(attachment.path)`. Si no hay MIME explícito, consulta `file.mimeType()`; si el driver indica que esa operación no está soportada, continúa sin ese metadata.

La prioridad de MIME es:

1. `mime_type` explícito de la declaración.
2. Tipo proporcionado por Storage.
3. Tipo inferido desde el nombre visible del adjunto.
4. `application/octet-stream` si no hay ninguno.

El metadata de Storage también debe ser un `tipo/subtipo` válido; un valor inválido falla, no se ignora como si faltara. Esta selección no valida que los bytes correspondan al tipo declarado.

El composer abre el archivo con `open("rb")`, lee todos sus bytes y cierra el stream. Se aceptan archivos de cero bytes. Un error de apertura, lectura, metadata o cierre interrumpe la preparación con `MailAttachmentException`; no se abre un transporte para ese mensaje.

El stream lo crea y lo cierra Mail; no toma posesión de un handle que hayas abierto. Tras leer no elimina ni mueve el origen. Si el consumidor se cancela, Mail espera que el trabajo de lectura que posee termine y libere su stream antes de propagar la cancelación.

Aunque el archivo se genere o almacene por bloques, la composición **materializa todos los adjuntos y el MIME final en memoria**. No es una transmisión SMTP por chunks desde Storage. Establece límites de cantidad y tamaño combinado en la aplicación antes de preparar el envío; considera también la codificación MIME y los límites del servidor. Para documentos grandes, considera un enlace de descarga autorizado con el control de acceso y la vigencia adecuados.

```python
from orionis.storage.contracts import IStorageManager


async def inspect_attachment(storage: IStorageManager):
    report = storage.disk("local").file("reports/42.pdf")
    async with report.open("rb") as stream:
        signature = await stream.read(4)
    return await report.mimeType(), signature
```

### Metadatos seguros

Las rutas se normalizan lógicamente, se rechazan escapes fuera de la raíz y caracteres prohibidos. El nombre visible debe ser un basename no vacío: no acepta separadores `/`, `\`, `:`, los nombres `.`/`..` ni caracteres de control. El MIME no acepta parámetros como `text/plain; charset=utf-8`.

## Límites de imágenes inline y CID

La implementación genera todas las partes con `Content-Disposition: attachment` y nombre de archivo. No expone campos `disposition`/`cid`, no genera `Content-ID` ni ofrece un método `inline()`. Adjuntar una imagen no convierte una referencia HTML `cid:logo` en una imagen incrustada funcional.

Para una imagen remota en HTML utiliza una URL HTTP accesible y publica el recurso por separado, por ejemplo mediante un disco público de Storage. El cliente de correo decide si carga imágenes remotas; Mail no genera esa URL ni concede permisos. Un transporte personalizado recibe MIME ya compuesto, por lo que registrar uno no agrega por sí solo capacidades inline al composer.

<a id="ejecutar-un-adjunto-completo-desde-storage"></a>

## Comprobación opcional: Ejecutar un adjunto completo desde Storage

Desde la raíz de tu aplicación existente, añade este módulo completo como `app/console/commands/mail_attachments_demo_command.py` (o al directorio equivalente que ya descubre tu bootstrap). Ejecútalo con `uv run orionis mail:attachments-demo`. El comando recibe sus servicios del contenedor activo; no inicia ni cierra otra aplicación. Selecciona el mailer `file` ya configurado y conserva sus archivos para inspección. Utiliza el disco `local` que ya configuraste; si tu aplicación usa otro nombre, cambia ese selector y los `disk=` de las declaraciones de forma consistente. Solo se crean y eliminan los archivos fuente con UUID del ejemplo.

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

Ejecuta `uv run orionis mail:attachments-demo`. Debe terminar con código cero y mostrar las comprobaciones descritas en el código. La aplicación conserva los `.eml` publicados según su política; el comando no altera el mailer predeterminado ni la configuración SMTP. Los errores de composición ocurren antes de llamar al transporte.
