---
title: "Configurar SMTP, file y transportes propios"
description: "Funcionamiento de SMTP y file, configuración efectiva de seguridad y registro de transportes propios."
editUrl: true
lastUpdated: false
---

Desde la raíz de tu aplicación existente, consulta la [guía de contexto](/es/mail#mail-demo) y su configuración para Orionis. Los ejemplos de archivo permiten observar resultados reales sin transmitir correo a un tercero.

## Mailer y driver

Un **mailer** es una entrada de `mail.mailers`; un **driver** identifica su implementación. Puedes tener varios mailers con `driver="file"` o `driver="smtp"` y opciones diferentes. Seleccionar `mailer("archive")` no registra un transporte nuevo.

Los drivers nativos son `smtp` y `file`. El manager infiere esos nombres únicamente para entradas llamadas exactamente `smtp` o `file`; cualquier otro mailer requiere `driver` explícito.

| Driver | Dependencias | Resultado confirmado |
|---|---|---|
| `smtp` | `smtplib`, `ssl` y `email` de Python; servidor SMTP accesible. | Aceptación SMTP completa o parcial; no recepción final en el buzón. |
| `file` | Sistema de archivos escribible con soporte de hard links. | MIME publicado como archivo `.eml`; no se envía a un servidor. |

No hay extras de Orionis para habilitar estos dos transportes. El motor de vistas y Storage forman parte de la integración del framework; los drivers cloud utilizados por un adjunto conservan sus [dependencias propias](/es/storage/disks-and-drivers). Instalar un SDK de correo distinto no lo registra automáticamente como transporte.

<a id="driver-smtp"></a>

## SMTP: conexión y entrega

El transporte utiliza las opciones efectivas de `SmtpSettings`. Cada envío crea su propio cliente y ejecuta el trabajo bloqueante fuera del event loop mediante el executor de Orionis:

1. Construye `SMTP_SSL` para `SSL`, o `SMTP` para `TLS`/`none`.
2. Conecta al host y puerto y exige el saludo SMTP 220.
3. Negocia mediante `ehlo_or_helo_if_needed()`.
4. En modo `TLS`, ejecuta STARTTLS y vuelve a negociar capacidades.
5. Si hay usuario, autentica con el par usuario/contraseña.
6. Comprueba SMTPUTF8 y 8BITMIME si las direcciones del mensaje lo requieren.
7. Ejecuta `sendmail()` con el remitente y la unión de destinatarios del envelope.
8. Cierra el cliente en `finally`, incluso ante errores.

El envelope de transporte incluye Bcc, aunque el MIME no incluya ese encabezado. Un nombre visible Unicode se codifica como encabezado; no exige por sí solo una dirección SMTPUTF8. Las direcciones internacionales que permanecen no ASCII requieren ambas extensiones del servidor.

### Modos de seguridad

| Modo efectivo | Comportamiento |
|---|---|
| `TLS` / `MailEncryption.TLS` | Conexión inicial normal y STARTTLS obligatorio. Si el servidor no lo admite, falla; no continúa en texto plano. |
| `SSL` / `MailEncryption.SSL` | TLS implícito desde la conexión mediante `SMTP_SSL`. |
| `none` o cadena vacía / `MailEncryption.NONE` | Sin TLS solicitado por el transporte. |

Los modos se comparan sin distinguir mayúsculas, pero no se recortan espacios. TLS usa el contexto de confianza del sistema, verifica certificado y hostname y exige al menos TLS 1.2. El transporte no expone una opción para omitir esa verificación.

Usuario y contraseña deben estar ambos presentes o ambos vacíos. No se detecta automáticamente un modo de autenticación o cifrado alternativo al fallar. `timeout` es un entero positivo o `None`; `None` configura espera de socket sin límite explícito. No es un deadline global para completar todas las etapas de un envío.

### Resultados, errores y cancelación

Una transacción sin rechazados devuelve `MailStatus.ACCEPTED`; con aceptados y rechazados, `PARTIAL`. Si todos se rechazan, se lanza `MailTransportException`. La [guía de resultados](/es/mail/sending-and-results) describe los campos de `MailResult`.

Los fallos de conexión, STARTTLS, autenticación y transacción se traducen a `MailTransportException` con la etapa y, cuando existe, el código SMTP. Los diagnósticos públicos no incluyen el texto completo del servidor ni credenciales; los motivos de rechazo se acotan, se convierten a una línea y se redactan con los valores sensibles conocidos.

No hay reintento automático. Una excepción o cancelación no demuestra que el servidor haya rechazado el mensaje: puede haberlo aceptado antes de perderse la confirmación. La cancelación del consumidor tampoco detiene necesariamente el worker ni cancela una transacción SMTP en curso. Define una política de reintentos que tenga en cuenta aceptaciones parciales y posibles duplicados.

<a id="smtp-batches"></a>

## Enviar lotes SMTP preparados

`SmtpTransport.sendMany(messages, *, mailer, driver)` recibe un iterable de hasta **100 objetos `PreparedMail`** y retorna `tuple[MailResult, ...]`. Es una API del transporte: `Mail`, `PendingMail` e `IMailTransport` no incorporan `sendMany()`. Prepara cada sobre y su MIME mediante [`MailComposer.prepare()`](/es/mail/api-reference#composer-prepare) antes de enviar el lote.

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

Proporciona opciones validadas mediante `SmtpSettings.fromConfig()`, con timeout de socket finito, y mensajes ya preparados. El transporte abre una conexión, negocia TLS y autentica una vez, envía los sobres en orden y cierra la conexión. No comparte conexiones entre lotes ni credenciales. Un iterable vacío retorna `()`; superar 100 mensajes produce `ValueError` antes de enviar. La comprobación consume como máximo el límite más un elemento del iterable.

El pool dedicado admite **4 lotes activos y 16 pendientes por proceso**; la saturación produce `WorkQueueFullError`. La aceptación parcial de destinatarios sigue generando su `MailResult` habitual. Si falla una transacción, `MailBatchException.completed` conserva los resultados confirmados anteriores y `failed_index` identifica la primera transacción fallida o incierta; no se intentan mensajes posteriores. Importa la excepción desde `orionis.mail.exceptions`.

No hay reintentos automáticos. Cancelar un lote en ejecución espera el trabajo nativo y su limpieza, y puede permitir que termine el lote aceptado. Ni la cancelación ni una excepción demuestran que no hubo entrega. Revisa los resultados conocidos antes de decidir un reintento que podría duplicar correo. El `send()` habitual conserva su resultado individual y su vía de ejecución.

```python
from orionis.mail.composer import MailComposer
from orionis.mail import Content, Envelope


async def prepare_preview(composer: MailComposer):
    envelope = Envelope(from_address="team@example.com", to="reader@example.com", subject="Report")
    return await composer.prepare(envelope, Content(text="Report ready."), ())
```

<a id="smtp-settings"></a>

## SmtpSettings: opciones efectivas

`SmtpSettings.fromConfig(config: Mapping[str, object]) -> SmtpSettings` combina campos y URL, valida el resultado y devuelve una dataclass inmutable. No se conecta. Utiliza esta factoría para obtener opciones operativas; construir directamente la dataclass no ejecuta esa normalización.

| Campo del resultado | Significado |
|---|---|
| `host` | Host efectivo de la URL o del campo individual. |
| `port` | Puerto efectivo entero entre 1 y 65535. |
| `encryption` | Miembro `MailEncryption.TLS`, `SSL` o `NONE`. |
| `username` | Usuario efectivo; oculto en `repr`. |
| `password` | Contraseña efectiva; oculta en `repr`. |
| `timeout` | Entero positivo de segundos o `None`. |
| `sensitive` | Tupla de variantes de URL y credenciales utilizadas para redactar diagnósticos; oculta en `repr`. |

`smtps://` fuerza `SSL` y puerto 465, salvo puerto explícito. `smtp://` conserva cifrado y puerto configurados cuando la URL no los sustituye. Si la URL contiene credenciales sustituye ambas como par; el timeout permanece independiente. Consulta la [tabla de precedencia completa](/es/mail/configuration#config-smtp).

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

El ocultamiento en `repr` no convierte la configuración en un almacén de secretos: evita registrar mappings, URLs o el campo `sensitive` completos.

<a id="driver-file"></a>

## File: revisar o archivar mensajes

Configura el transporte local antes del arranque:

```dotenv
MAIL_MAILER=file
MAIL_FROM_ADDRESS=notifications@example.com
MAIL_FILE_PATH=storage/mail
```

Este servicio utiliza inyección del manager y selecciona explícitamente file; solo publica un archivo local:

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

El transporte crea el directorio de destino cuando publica. La ruta relativa se ancla a la raíz de la aplicación; una absoluta se conserva. La factory rechaza rutas ancladas pero relativas de Windows. No utiliza un disco de Storage para publicar `.eml`: `MAIL_FILE_PATH` configura directamente su destino.

### Publicación y retención

El worker escribe el MIME completo en un temporal privado dentro del directorio, ejecuta `flush` y `fsync` y publica un nombre aleatorio mediante hard link. No reemplaza un archivo existente; una colisión o un filesystem sin hard links producen `MailTransportException`. El temporal se elimina en `finally` cuando es posible. No hay garantía de limpieza si el sistema de archivos también rechaza la eliminación.

Solo después de publicar devuelve `MailStatus.STORED` con `file_path`. Ese resultado no implica aceptación SMTP ni entrega. El directorio final se crea con modo `0700` cuando es nuevo; los permisos efectivos dependen del sistema operativo y no se reescriben los de directorios existentes.

Los archivos contienen el cuerpo, las direcciones visibles y todos los adjuntos codificados. No hay rotación, retención ni limpieza automática de los `.eml` publicados. Define esas políticas para el destino. La cancelación puede devolver el control al consumidor mientras el worker termina de publicar y limpiar su temporal.

<a id="custom-transports"></a>

## Registrar transportes propios

El contrato real es:

```text
async IMailTransport.send(
    message: PreparedMail,
    *,
    mailer: str,
    driver: str,
) -> MailResult
```

El transporte recibe MIME completo, `message_id`, remitente, destinatarios y la indicación `smtp_utf8` de `PreparedMail`. No recibe vistas, controladores ni rutas de Storage. Usa `message.sender` y `message.recipients` para el envelope; reconstruir destinatarios desde los encabezados perdería Bcc.

`extend(driver, factory)` acepta una fábrica síncrona o asíncrona con argumentos `(app, normalized_config)`. Debe devolver una **instancia de `IMailTransport`**, no simplemente un objeto que tenga un método `send`. La factory se invoca por envío después de componer el MIME. Puede resolver servicios del contenedor; si necesita mantener conexiones compartidas, su implementación debe gestionar ese ciclo de vida.

```python
from orionis.mail.entities.prepared import PreparedMail
from orionis.mail.transports.file import create_file_transport


async def preview_delivery(app, message: PreparedMail):
    archive = create_file_transport(app, {"path": "storage/mail"})
    return await archive.send(message, mailer="file", driver="file")
```

### Reutilizar file con un driver propio

Guarda estos helpers en `app/services/archive_mail.py`, conservando cualquier archivo existente con otro nombre si es necesario. Desde el `boot()` asíncrono de un provider que tu aplicación ya registra, importa y ejecuta una sola vez `await register_archive_driver(self.app)`, junto a sus tareas actuales:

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

No añadas otro provider ni reemplaces `bootstrap/app.py`. En la fábrica de `mailers` de tu `config/mail.py` existente, pasa el mapping actual a este helper y conserva el resto de campos y entradas:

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

El provider existente registra el driver una vez por arranque; el comando o servicio selecciona `mail.mailer("docs_archive")` para ese envío. `MAIL_ARCHIVE_PATH` configura solo el destino añadido. Conserva `MAIL_MAILER`, el remitente global y los demás mailers actuales.

El registro rechaza nombres vacíos, factories no invocables, duplicados y los drivers incorporados `smtp`/`file`; no los sustituye. Registra extensiones una sola vez durante el arranque antes de envíos concurrentes. El manager no añade retry, fallback, colas ni cierre automático a un transporte personalizado: el resultado debe representar una evidencia real de aceptación o almacenamiento.

Consulta [adjuntos desde Storage](/es/mail/attachments) para el trabajo que se completa antes del transporte y la [referencia técnica](/es/mail/api-reference) para sus contratos.

Llama al ayudante de registro desde el proveedor. Para verificar el arranque en una prueba aislada, pasa la instancia del proveedor a la segunda función.

```python
from orionis.mail.contracts import IMailManager
from orionis.mail.transports.file import create_file_transport


def register_preview(mail: IMailManager) -> None:
    mail.extend("preview", create_file_transport)


async def test_boot(provider):
    await provider.boot()
```

<a id="ejecutar-un-transporte-real-con-un-driver-propio"></a>

<a id="inspeccionar-el-transporte-file-configurado"></a>

## Comprobación opcional: Inspeccionar el transporte File configurado

Desde la raíz de tu aplicación existente, añade este módulo completo como `app/console/commands/mail_transport_demo_command.py` (o al directorio equivalente que ya descubre tu bootstrap). Ejecútalo con `uv run orionis mail:transport-demo`. El comando recibe sus servicios del contenedor activo; no inicia ni cierra otra aplicación. Selecciona el mailer `file` ya configurado y conserva sus archivos para inspección.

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

Ejecuta `uv run orionis mail:transport-demo`. Debe terminar con código cero y mostrar las comprobaciones descritas en el código. La aplicación conserva los `.eml` publicados según su política; el comando no altera el mailer predeterminado ni la configuración SMTP. Los errores de composición ocurren antes de llamar al transporte.
