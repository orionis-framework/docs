---
title: "Data encryption"
description: "Learn authenticated encryption, configure application keys and run a complete Crypt and IEncrypter demonstration."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Encryption protects a value that the application must read again. For example, a server stores an integration credential encrypted and later recovers it to contact that integration. Orionis provides authenticated AES-GCM through the `Crypt` facade and `IEncrypter` contract.

For login passwords, use [password hashing](/en/cryptography/hashing). A password is checked against its hash; application encryption recovers the original text. A JWT is another format with different purposes; the encrypted value in this chapter is not a JWT or a login credential.

## Vocabulary before starting

| Term | Meaning in this guide |
| --- | --- |
| Plaintext | Original text, before protection or after successful recovery. |
| Key | Secret bytes required to encrypt and decrypt; keep them outside published source. |
| Cipher | The selected encryption algorithm, such as `AES-256-GCM`. |
| Nonce or IV | Random value created for each encryption; it is stored with the ciphertext, not kept secret. |
| Ciphertext | Encrypted bytes that cannot be read as the original text. |
| Authentication tag | GCM evidence checked before any plaintext is returned; it detects a wrong key or modified encrypted content. |
| Token or payload | Complete text returned by `encrypt()`, carrying the ciphertext and the information needed to check it. |

“Authenticated encryption” describes integrity of the protected content. It does **not** authenticate the caller, grant permissions, select a tenant or prevent replay. Those remain [application authentication and authorization](/en/authentication) responsibilities.

<a id="crypto-demo"></a>

<a id="prepare-a-local-application"></a>

## Protect a value from an application service

The main use case is storing and recovering domain data from your current services. Retain the application’s existing `APP_KEY`, cipher and secret store. Add `app/services/note_vault.py` if no equivalent service exists; the container injects `IEncrypter` when an existing controller or service receives `NoteVault`. No account, table or additional process is needed.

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

Inside the operation that already authorizes access to the record, call `vault.encryptNote(owner_id, note)` and save the complete token in its storage field. When reading that same authorized record, call `vault.decryptNote(record_token, expected_owner)`. Derive `owner_id` and `expected_owner` from the identity or record your application checked, rather than trusting an unauthorized client-supplied identifier. Both methods are synchronous; omit `await`. Do not publish an endpoint that decrypts arbitrary tokens. [Persistence, errors and key retention](/en/cryptography/encryption/encrypting-values) develops these decisions.

## Use the existing application's configuration

**Optional CLI check.** The service above uses the current configuration; the following command only checks encryption and recovery with synthetic text, without replacing that configuration.

Use the configured encryption service in the current application. Preserve `APP_KEY` and `APP_CIPHER`: changing either can make existing values unreadable. No installation, new application, new key or global debug/locale change is required. Work from the application root and keep its bootstrap and configured command paths. This command checks synthetic text with the already resolved `IEncrypter`; it does not update a stored record.

Generate the command file:

```bash
uv run orionis make:console-command crypto_demo --signature crypto:demo --description "Verify application encryption."
```

Replace **all** of `app/console/commands/crypto_demo_command.py` with:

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

Run it through the application CLI:

```bash
uv run orionis crypto:demo
```

Expected output:

```text
round trip: OK
facade round trip: OK
fresh nonce: OK
same service: OK
malformed token rejected: OK
```

The command returns exit status `0` when all checks pass. It prints no key, token or plaintext and changes no stored record. `handle()` receives the native service through its type annotation. `Crypt` resolves that same service after startup. Keep injectable annotations available at runtime; no custom provider is required.

## Key, cipher and payload

| Element | Responsibility |
| --- | --- |
| `APP_KEY` / `app.key` | Secret used by every process that must recover the same values. |
| `APP_CIPHER` / `app.cipher` | Supported AES-GCM variant, configured in `config/app.py` or its core default. |
| Result of `encrypt()` | Opaque text stored or transported in full. It does not contain the key. |

`config/hashing.py` controls password hashing and does not configure encryption. Stock application configuration reads both encryption options with `Env.get`; the validated core defaults also work without a local `config/app.py`.

## A value's lifecycle

```mermaid
flowchart TD
    accTitle: Encrypting and recovering application text
    accDescr: A trusted application encrypts text with a fresh nonce, stores the complete token, and authenticates it with the same key before recovering text.
    A["Validated application text"] --> B["Encrypt with configured key and fresh nonce"]
    B --> C["Store complete encrypted token"]
    C --> D["Retrieve token after application access checks"]
    D --> E["Validate envelope, cipher and GCM tag"]
    E --> F["Recover UTF-8 text and validate application data"]
```

Encrypting the same text twice produces different tokens because each operation creates a new random nonce. Do not encrypt a candidate again and compare tokens to check equality. Decrypt a stored value only where the application needs its content and has authorized that use.

## Access the service

| Entry point | How to use it |
| --- | --- |
| `from orionis.encrypter.contracts import IEncrypter` | Annotate an injectable constructor or handler parameter. |
| `from orionis.support.facades import Crypt` | Call `Crypt.encrypt(text)` or `Crypt.decrypt(token)` after application startup. |
| `await app.make(IEncrypter)` / `await Crypt.resolve()` | Explicitly resolve the configured service asynchronously. |

The provider registers one singleton per application. Its asynchronous boot hook prepares the facade. In an ordinary CLI command or HTTP handler, Orionis has completed that work. Use the native command or request runtime rather than booting another application.

Once resolved, `encrypt(plaintext: str) -> str` and `decrypt(payload: str) -> str` are **synchronous**, including inside `async def`. Do not await these methods. They accept non-empty UTF-8 text, buffer the complete value, and do not encrypt files as a stream.

```python
from orionis.encrypter.contracts import IEncrypter


async def protect_note(app, note: str):
    encrypter = await app.make(IEncrypter)
    return encrypter.encrypt(note)
```

## Available variants

| Cipher | Required key bytes | Nonce per encryption | Authentication tag |
| --- | --- | --- | --- |
| `AES-128-GCM` | 16 | 12 bytes, randomly generated | 16 bytes |
| `AES-256-GCM` (default) | 32 | 12 bytes, randomly generated | 16 bytes |

Application configuration and `Encrypter` reject CBC. Legacy CBC enum entries and constants do not mean that current encryption accepts CBC records. The [values and keys guide](/en/cryptography/encryption/encrypting-values) explains key normalization, retention, migration and failures.

The [AES-GCM primitive reference](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM) describes authenticated encryption and nonce requirements; Orionis creates its nonce internally. Use the public service rather than assembling your own cipher or modifying the token format.

Continue with [protecting structured values and retaining keys](/en/cryptography/encryption/encrypting-values) to store a note, recover it in a new process and verify rejection of modified ciphertext.
