---
title: "Cifrado de datos"
description: "Comprende el cifrado autenticado, configura claves y ejecuta un ejemplo completo con Crypt e IEncrypter."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


El cifrado protege un valor que la aplicación necesita volver a leer. Por ejemplo, un servidor guarda cifrada una credencial de integración y después la recupera para contactar con ese servicio. Orionis proporciona AES-GCM autenticado mediante la fachada `Crypt` y el contrato `IEncrypter`.

Para contraseñas de acceso utiliza [hashing de contraseñas](/es/cryptography/hashing). Una contraseña se comprueba contra su hash; el cifrado de aplicación recupera el texto original. Un JWT es otro formato con otros propósitos: el valor cifrado de este capítulo no es un JWT ni una credencial de inicio de sesión.

## Vocabulario antes de empezar

| Término | Significado en esta guía |
| --- | --- |
| Texto plano | Texto original, antes de protegerlo o después de recuperarlo correctamente. |
| Clave | Bytes secretos necesarios para cifrar y descifrar; consérvalos fuera del código publicado. |
| Cipher o cifrado | Algoritmo seleccionado, como `AES-256-GCM`. |
| Nonce o IV | Valor aleatorio creado para cada operación; se guarda con el texto cifrado y no necesita ser secreto. |
| Texto cifrado | Bytes protegidos que no se leen como el texto original. |
| Etiqueta de autenticación o tag | Evidencia GCM que se verifica antes de devolver texto plano; detecta una clave incorrecta o contenido cifrado modificado. |
| Token o payload | Texto completo devuelto por `encrypt()`, con el contenido cifrado y los datos necesarios para comprobarlo. |

«Cifrado autenticado» describe la integridad del contenido protegido. **No** autentica a quien llama, concede permisos, selecciona un tenant ni impide reutilizar un token. Esas tareas pertenecen a la [autenticación y autorización de la aplicación](/es/authentication).

<a id="crypto-demo"></a>

<a id="preparar-una-aplicación-local"></a>

## Proteger un valor desde un servicio de la aplicación

El caso principal es guardar y recuperar un dato del dominio desde tus servicios actuales. Conserva el `APP_KEY`, cipher y almacén de secretos que ya utiliza la aplicación. Añade `app/services/note_vault.py` si no tienes un servicio equivalente; el contenedor inyecta `IEncrypter` al recibir `NoteVault` en un controlador o servicio existente. No hace falta crear cuentas, tablas ni otro proceso.

```python
"""Protect and validate a small application note."""

import msgspec

from orionis.encrypter.contracts import IEncrypter


MAX_NOTE_LENGTH = 500


class SecretNote(msgspec.Struct, forbid_unknown_fields=True):
    """Describe the application data protected inside one encrypted value.

    Attributes
    ----------
    owner_id : int
        Account identifier expected by the application.
    note : str
        Non-empty note containing at most 500 characters.
    """

    owner_id: int
    note: str


class NoteVault:
    """Protect small notes and verify their expected application context."""

    def __init__(self, crypt: IEncrypter) -> None:
        """Retain the configured encryption dependency.

        Parameters
        ----------
        crypt : IEncrypter
            Application encryption service supplied by the container.

        Returns
        -------
        None
            Store the service for later operations.
        """
        self._crypt = crypt

    def encryptNote(self, owner_id: int, note: str) -> str:
        """Validate a note and encrypt its JSON representation.

        Parameters
        ----------
        owner_id : int
            Positive account identifier supplied by trusted application code.
        note : str
            Synthetic note for this exercise.

        Returns
        -------
        str
            Complete encrypted token for storage.

        Raises
        ------
        ValueError
            If the identifier or note violates the application policy.
        """
        if type(owner_id) is not int or owner_id <= 0:
            message = "Invalid owner identifier."
            raise ValueError(message)
        if not isinstance(note, str) or not 1 <= len(note) <= MAX_NOTE_LENGTH:
            message = "Invalid note length."
            raise ValueError(message)
        payload = SecretNote(owner_id=owner_id, note=note)
        text = msgspec.json.encode(payload).decode("utf-8")
        return self._crypt.encrypt(text)

    def decryptNote(self, token: str, expected_owner: int) -> str:
        """Authenticate a token and validate the recovered note and owner.

        Parameters
        ----------
        token : str
            Complete token retrieved from storage.
        expected_owner : int
            Owner determined independently by trusted application code.

        Returns
        -------
        str
            Validated note belonging to the expected owner.

        Raises
        ------
        ValueError
            If the recovered note or owner violates the application policy.
        msgspec.DecodeError
            If the recovered text does not match the JSON schema.
        RuntimeError
            If the encryption service cannot authenticate the token.
        """
        text = self._crypt.decrypt(token)
        payload = msgspec.json.decode(text, type=SecretNote)
        if type(expected_owner) is not int or expected_owner <= 0:
            message = "Invalid expected owner."
            raise ValueError(message)
        if (
            payload.owner_id != expected_owner
            or not 1 <= len(payload.note) <= MAX_NOTE_LENGTH
        ):
            message = "Invalid note context."
            raise ValueError(message)
        return payload.note
```

Dentro de la operación que ya autoriza el acceso al registro, llama a `vault.encryptNote(owner_id, note)` y guarda el token completo en el campo correspondiente. Al leer ese mismo registro autorizado, llama a `vault.decryptNote(record_token, expected_owner)`. `owner_id` y `expected_owner` proceden de la identidad o registro comprobados por tu aplicación, nunca de aceptar sin autorización un identificador del cliente. Ambos métodos son síncronos; no llevan `await`. No publiques un endpoint que descifre tokens arbitrarios. [Persistencia, errores y retención de claves](/es/cryptography/encryption/encrypting-values) desarrolla estas decisiones.

## Usar la configuración de la aplicación existente

**Comprobación CLI opcional.** El servicio anterior funciona con la configuración actual; el siguiente comando solo verifica cifrado y recuperación con texto sintético, sin sustituir esa configuración.

Usa el servicio de cifrado configurado en la aplicación actual. Conserva `APP_KEY` y `APP_CIPHER`: cambiar cualquiera puede impedir leer valores existentes. No se necesita instalar el core, crear otra aplicación, generar otra clave ni modificar debug o locale globales. Trabaja desde la raíz y conserva el bootstrap y las rutas de comandos configuradas. Este comando comprueba texto ficticio con el `IEncrypter` ya resuelto; no actualiza registros guardados.

Genera el archivo del comando:

```bash
uv run orionis make:console-command crypto_demo --signature crypto:demo --description "Verify application encryption."
```

Reemplaza **todo** `app/console/commands/crypto_demo_command.py` por:

```python
"""Verify the configured application encryption service."""

from orionis.console.base import BaseCommand
from orionis.encrypter.contracts import IEncrypter
from orionis.support.facades import Crypt


class CryptoDemoCommand(BaseCommand):
    """Check application encryption without displaying protected values."""

    signature: str = "crypto:demo"
    description: str = "Verify application encryption."
    timestamps: bool = False

    async def handle(self, crypt: IEncrypter) -> int:
        """Verify round trips and reject a malformed demonstration token.

        Parameters
        ----------
        crypt : IEncrypter
            Application encryption service supplied by the container.

        Returns
        -------
        int
            Zero when every check succeeds; one otherwise.
        """
        original = "Demo only: café"
        first = crypt.encrypt(original)
        second = Crypt.encrypt(original)
        checks = {
            "round trip": crypt.decrypt(first) == original,
            "facade round trip": Crypt.decrypt(second) == original,
            "fresh nonce": first != second,
            "same service": crypt is await Crypt.resolve(),
        }
        try:
            crypt.decrypt("not a valid token")
        except (ValueError, RuntimeError):
            checks["malformed token rejected"] = True
        else:
            checks["malformed token rejected"] = False

        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

Ejecútalo mediante la CLI de la aplicación:

```bash
uv run orionis crypto:demo
```

Salida esperada:

```text
round trip: OK
facade round trip: OK
fresh nonce: OK
same service: OK
malformed token rejected: OK
```

El comando devuelve código `0` cuando todas las comprobaciones pasan. No imprime clave, token ni texto plano y no modifica registros almacenados. `handle()` recibe el servicio nativo mediante su anotación de tipo. `Crypt` resuelve ese mismo servicio después del arranque. Mantén las anotaciones inyectables disponibles en tiempo de ejecución; no se requiere un proveedor adicional.

## Clave, cipher y payload

| Elemento | Responsabilidad |
| --- | --- |
| `APP_KEY` / `app.key` | Secreto que comparten los procesos que necesitan recuperar los mismos valores. |
| `APP_CIPHER` / `app.cipher` | Variante AES-GCM admitida, configurada en `config/app.py` o por defecto en el core. |
| Resultado de `encrypt()` | Texto opaco que se guarda o transporta completo. No contiene la clave. |

`config/hashing.py` controla el hashing de contraseñas y no configura el cifrado. La configuración de aplicación lee ambas opciones con `Env.get`; los valores validados del core también funcionan sin un `config/app.py` local.

## Recorrido de un valor

```mermaid
flowchart TD
    accTitle: Cifrar y recuperar texto de aplicación
    accDescr: La aplicación cifra texto con un nonce nuevo, guarda el token completo y lo autentica con la misma clave antes de recuperarlo.
    A["Texto de aplicación validado"] --> B["Cifrar con clave configurada y nonce nuevo"]
    B --> C["Guardar el token cifrado completo"]
    C --> D["Recuperar token después de comprobar el acceso"]
    D --> E["Validar estructura, cipher y tag GCM"]
    E --> F["Recuperar texto UTF-8 y validar datos de aplicación"]
```

Cifrar dos veces el mismo texto produce tokens diferentes porque cada operación genera un nonce aleatorio nuevo. No vuelvas a cifrar un candidato para comparar tokens y comprobar igualdad. Descifra un valor almacenado cuando la aplicación necesite su contenido y haya autorizado ese uso.

## Acceder al servicio

| Entrada | Cómo utilizarla |
| --- | --- |
| `from orionis.encrypter.contracts import IEncrypter` | Anotar un parámetro inyectable del constructor o de un método invocado por el contenedor. |
| `from orionis.support.facades import Crypt` | Llamar a `Crypt.encrypt(text)` o `Crypt.decrypt(token)` después del arranque. |
| `await app.make(IEncrypter)` / `await Crypt.resolve()` | Resolver explícitamente el servicio configurado de forma asíncrona. |

El proveedor registra un singleton por aplicación. Su método de arranque asíncrono prepara la fachada. En un comando CLI o controlador HTTP ordinario, Orionis ya realizó ese trabajo. Utiliza ese runtime nativo sin arrancar otra aplicación ni llamar de nuevo a sus hooks de inicio.

Una vez resueltos, `encrypt(plaintext: str) -> str` y `decrypt(payload: str) -> str` son **síncronos**, también dentro de `async def`. No llevan `await`. Aceptan texto UTF-8 no vacío, procesan el valor completo en memoria y no cifran archivos en streaming.

```python
from orionis.encrypter.contracts import IEncrypter


async def protect_note(app, note: str):
    encrypter = await app.make(IEncrypter)
    return encrypter.encrypt(note)
```

## Variantes disponibles

| Cipher | Bytes de clave necesarios | Nonce por operación | Tag de autenticación |
| --- | --- | --- | --- |
| `AES-128-GCM` | 16 | 12 bytes aleatorios | 16 bytes |
| `AES-256-GCM` (predeterminado) | 32 | 12 bytes aleatorios | 16 bytes |

La configuración de aplicación y `Encrypter` rechazan CBC. Los valores de enum y las constantes CBC heredados no significan que el cifrado actual acepte esos registros. La [guía de valores y claves](/es/cryptography/encryption/encrypting-values) explica normalización, conservación, migración y errores.

La [referencia de la primitiva AES-GCM](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM) describe el cifrado autenticado y los requisitos del nonce; Orionis lo genera internamente. Utiliza el servicio público en lugar de construir tu propio cifrado o modificar el formato del token.

Continúa con [proteger valores estructurados y conservar claves](/es/cryptography/encryption/encrypting-values) para guardar una nota, recuperarla desde un proceso nuevo y comprobar el rechazo de contenido cifrado modificado.
