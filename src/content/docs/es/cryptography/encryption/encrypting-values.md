---
title: "Proteger y recuperar valores de aplicación"
description: "Configura y conserva claves, guarda JSON tipado como texto cifrado, comprueba manipulaciones y planifica cambios sin perder datos."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.

Usa el [servicio de la aplicación](/es/cryptography/encryption#proteger-un-valor-desde-un-servicio-de-la-aplicación) desde tu controlador o servicio existente. Este capítulo explica el payload, su persistencia y el ciclo de vida de las claves. Los comandos con archivo cifrado son comprobaciones opcionales y aisladas con una nota sintética; no constituyen una arquitectura de almacenamiento ni un requisito para cifrar.

## Configurar la clave y el cifrado

El archivo estándar `config/app.py` resuelve estas variables de entorno. Sin ese archivo, la configuración validada del core resuelve las mismas opciones.

| Configuración | Variable de entorno | Valor por defecto y validación |
| --- | --- | --- |
| `app.cipher` | `APP_CIPHER` | `AES-256-GCM`; el cifrado de aplicación solo acepta `AES-128-GCM` y `AES-256-GCM`. |
| `app.key` | `APP_KEY` | Sin secreto fijo por defecto. Si la clave resuelta falta, se genera una y se intenta persistirla. |

Si personalizas una clase `BootstrapApp` existente, conserva sus demás campos y la herencia de `App`. Sus campos de cifrado siguen este patrón; no necesitas `cast()`:

```text
cipher: str | Cipher = field(default_factory=lambda: Env.get("APP_CIPHER", Cipher.AES_256_GCM))
key: str | bytes | None = field(default_factory=lambda: Env.get("APP_KEY", None))
```

`Cipher` y `App` se importan desde `orionis.foundation.config.app`; `Env`, desde `orionis.environment`; `field`, desde `dataclasses`. No necesitas crear un archivo de configuración local para seguir este tutorial.

| Cipher | Clave necesaria después de normalizar |
| --- | --- |
| `AES-128-GCM` | Exactamente 16 bytes. |
| `AES-256-GCM` | Exactamente 32 bytes. |

Utiliza la representación aleatoria `base64:...` generada por Orionis. Foundation también acepta `bytes` inmutables en configuración programática o texto sin prefijo que se codifica como UTF-8. La longitud se aplica a los **bytes decodificados**, no a los caracteres Base64 ni al número de caracteres Unicode. Una contraseña humana con la longitud correcta no sustituye a una clave aleatoria.

La configuración normaliza nombres o valores admitidos del enum, sin distinguir mayúsculas y eliminando espacios alrededor, y entrega al servicio el identificador canónico y la clave como bytes inmutables. Base64 inválido o longitud incorrecta producen `ValueError`; un tipo no admitido o una clave vacía pasados explícitamente a la entidad de configuración producen `TypeError`. El lector de entorno trata una cadena vacía como ausente: `APP_KEY=` no sirve para desactivar el cifrado ni conservar una clave anterior.

Cuando la clave resuelta es `None`, la configuración genera una aleatoria y llama a `Env.set("APP_KEY", ...)`. Comprueba que se haya conservado en el almacén de secretos o archivo dotenv esperado: generar una clave no prueba que haya quedado persistida. Provisiona una clave y un cipher estables y compartidos **antes** de iniciar varios workers. Los arranques independientes sin un secreto retenido y común pueden perder la capacidad de leer sus valores entre sí.

<a id="generar-una-clave-desde-el-cli"></a>

### Generar una clave mediante la CLI

Desde la raíz de la aplicación:

```bash
uv run orionis key:generate
uv run orionis key:generate --help
```

El comando utiliza el cipher configurado, genera una clave aleatoria `base64:` y escribe `APP_KEY` mediante `Env.set()` en dotenv y en el entorno del proceso actual. No muestra el secreto. Si ya existe una clave no vacía, la conserva y devuelve `0`; el bootstrap puede haberla generado antes de ejecutar el comando. Un fallo de guardado detectado devuelve `1`.

`--force` vale false por defecto. **No ejecutes este reemplazo en la aplicación del tutorial después de guardar una nota, ni en una aplicación cuyos datos necesites conservar, sin planificar la migración:**

```bash
uv run orionis key:generate --force
```

La opción sustituye la clave almacenada; no vuelve a cifrar datos, crea un anillo de claves ni actualiza el singleton de cifrado ya resuelto. La configuración debe ser válida antes de ejecutar el comando. Por ejemplo, cambiar `APP_CIPHER` a AES-128 manteniendo una clave de 32 bytes hace fallar el bootstrap antes de que `--force` pueda intervenir. Consulta [conservar y cambiar claves](#conservar-y-cambiar-claves).

Reinicia los consumidores después de desplegar un cambio de configuración. Si utilizas compilación del bootstrap, conserva `.env` y las fuentes de configuración modificadas en sus rutas de invalidación y reconstruye o limpia los metadatos obsoletos siguiendo la [guía de caché del bootstrap](/es/console/command-cache). Protege también los snapshots compilados: pueden contener configuración normalizada con secretos.

## API disponible

| Método | Entrada | Resultado |
| --- | --- | --- |
| `encrypt(plaintext: str) -> str` | Texto no vacío que se pueda codificar como UTF-8. | Token cifrado completo. |
| `decrypt(payload: str) -> str` | Token completo con clave y cipher compatibles. | Texto original autenticado. |

Ambos métodos son **síncronos**, también dentro de métodos `async`. Resuelve o inyecta `IEncrypter` y después llámalos sin `await`. No reciben directamente `bytes`, diccionarios, structs, modelos ni archivos. Serializa explícitamente y valida la representación recuperada.

<a id="usar-inyeccion-de-dependencias-en-controladores"></a>
<a id="usar-inyección-de-dependencias-en-controladores"></a>

## Usar inyección de dependencias

El contenedor puede inyectar `IEncrypter` en constructores y métodos que invoca. El comando introductorio demuestra la inyección en un método. Aquí un servicio concreto de aplicación recibe la dependencia en su constructor y el comando recibe ese servicio en `handle()`; el contenedor puede construir esta clase concreta sin un proveedor personalizado.

Las mismas anotaciones funcionan en constructores y acciones de controladores. Una llamada Python directa no activa la inyección: debe pasar los argumentos explícitamente. Para HTTP, primero autentica a quien llama y autoriza el acceso al registro concreto; no expongas un endpoint general que descifre tokens arbitrarios con la clave global de la aplicación.

## Usar la fachada Crypt

La introducción demuestra `from orionis.support.facades import Crypt`. Después del arranque, `Crypt.encrypt(text)` y `Crypt.decrypt(token)` utilizan el mismo singleton que `IEncrypter` inyectado. `await Crypt.resolve()` lo resuelve explícitamente; las operaciones de cifrar y descifrar no llevan `await`.

El proveedor nativo registra y prepara el servicio. No necesitas otro proveedor, configuración de hashing ni el extra JWT. El texto recuperado por cualquiera de las dos entradas sigue siendo sensible: evita registros, respuestas públicas de depuración y salidas de plantillas que omitan controles de acceso.

```python
from orionis.support.facades import Crypt


async def round_trip(note: str):
    encrypter = await Crypt.resolve()
    payload = encrypter.encrypt(note)
    return encrypter.decrypt(payload)
```

## Cifrar datos estructurados

Este es el mismo `NoteVault` de la introducción; si ya lo integraste, conserva ese archivo y sigue con las decisiones de persistencia. No crees otra copia.

Crea los directorios necesarios y guarda este módulo completo en `app/services/note_vault.py`:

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

`msgspec` viene incluido con Orionis. `encryptNote()` valida los datos de aplicación y serializa el struct como JSON UTF-8 **antes** de cifrarlo. `decryptNote()` autentica primero, después decodifica contra el struct y comprueba la longitud y el contexto de propietario. Construir un struct directamente no valida tipos en tiempo de ejecución; por eso el método de escritura comprueba sus entradas explícitamente.

`owner_id` queda protegido **dentro** del contenido cifrado, no añadido al token externo. El propietario esperado debe provenir por separado de lógica de aplicación confiable; aceptar un número arbitrario del cliente no lo autoriza. En una aplicación real, comprueba la propiedad del registro antes de leerlo y compara el contexto descifrado con ese registro autorizado. El ejercicio fija el propietario ficticio en `42` y no implementa login.

### Guardar y recuperar la nota desde procesos distintos

Guarda este módulo completo en `app/console/commands/crypto_note_command.py`:

```python
"""Store and recover the encrypted demonstration note."""

from typing import ClassVar
from app.services.note_vault import NoteVault
from orionis.console import Argument
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class CryptoNoteCommand(BaseCommand):
    """Store or recover one synthetic note across application starts."""

    signature: str = "crypto:note"
    description: str = "Store or read the encrypted demonstration note."
    timestamps: bool = False
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="--read", action="store_true", default=False),
    ]

    async def handle(self, app: IApplication, vault: NoteVault) -> int:
        """Write a new demonstration file or check its authenticated content.

        Parameters
        ----------
        app : IApplication
            Application providing the configured storage directory.
        vault : NoteVault
            Application service constructed with its encryption dependency.

        Returns
        -------
        int
            Zero on success; one when the file cannot be written or recovered.
        """
        path = app.path("storage") / "crypto-demo" / "note.txt"
        try:
            if self.getArgument("read"):
                token = path.read_text(encoding="ascii")
                note = vault.decryptNote(token, expected_owner=42)
                if note != "Demo only: café":
                    self.writeLine("Unexpected demonstration content.")
                    return 1
                self.writeLine("Stored note recovered: OK")
            else:
                token = vault.encryptNote(owner_id=42, note="Demo only: café")
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("x", encoding="ascii") as target:
                    target.write(token)
                self.writeLine("Encrypted demonstration note saved.")
        except FileExistsError:
            self.writeLine("Demonstration file already exists; use --read.")
            return 1
        except (OSError, ValueError, RuntimeError):
            self.writeLine("The demonstration note could not be processed.")
            return 1
        return 0
```

Desde la raíz de la aplicación ejecuta:

```bash
uv run orionis crypto:note
uv run orionis crypto:note --read
uv run orionis crypto:note --read
```

Mensajes esperados, en ese orden:

```text
Encrypted demonstration note saved.
Stored note recovered: OK
Stored note recovered: OK
```

Cada ejecución inicia un proceso nuevo de aplicación. El archivo situado bajo la ruta de storage configurada, por defecto `storage/crypto-demo/note.txt`, contiene únicamente el token completo, sin salto de línea final. La nota se recupera con el `APP_KEY` conservado; no queda guardada solo en memoria del comando. La escritura utiliza creación exclusiva y rechaza sobrescribir un archivo existente. Repetir la escritura devuelve `1` y pide utilizar `--read`; el token anterior queda intacto.

La lectura devuelve `1` con un mensaje genérico si falta el archivo o su token está truncado, es incompatible o no supera la autenticación. No borra el archivo ni muestra texto plano, tokens, claves o detalles de excepciones. Conserva la clave correspondiente si necesitas recuperarlo después. Es una demostración local, no una estrategia de backup ni una bóveda de producción: aplica permisos y controles de acceso al contenido cifrado real y protege su clave por separado.

Para persistir en base de datos, guarda el token completo en una columna de texto con capacidad suficiente y descífralo después de autorizar el acceso. El cifrado aleatorio no permite buscar texto plano ni comparar igualdad entre tokens recién cifrados. Actualiza el texto cifrado y la versión de clave gestionada por la aplicación en una operación de persistencia coordinada; el servicio de cifrado no gestiona una transacción de base de datos por ti.

### Representar otros valores como texto

JSON maneja valores estructurados compatibles; define y valida la representación de fechas, decimales o tipos propios de la aplicación. Para cifrar datos binarios, conviértelos primero en texto Base64 con `base64.b64encode(value).decode("ascii")`; después de `decrypt()`, revierte esa representación con `base64.b64decode(text, validate=True)`. Esta conversión interna representa bytes; AES-GCM realiza la protección. El servicio procesa valores completos en memoria y no ofrece cifrado de archivos en streaming.

## Qué contiene el token

Orionis codifica un sobre JSON como Base64 estándar. El sobre contiene `iv`, `value`, `tag` y `cipher`; los tres primeros campos también son Base64. En el cifrado GCM actual, el nonce decodificado tiene 12 bytes y el tag 16. El resultado usa Base64 estándar, con caracteres como `+`, `/` y `=`; no es URL-safe. Para transportarlo, prefiere un campo JSON o una columna de almacenamiento. Si necesitas una URL o un contexto HTML, aplica la codificación correspondiente; no concatenes el token sin codificar. El JSON y las dos capas Base64 aumentan el tamaño almacenado. Ambas capas Base64 rechazan espacios y caracteres Base64 inválidos: conserva el token completo exactamente en lugar de eliminar o insertar contenido arbitrariamente.

El formato no contiene clave, identificador de clave, fecha de creación, caducidad, vinculación de tenant, identidad de registro ni marca de consumo. GCM autentica el contenido cifrado bajo su clave y nonce; el servicio no proporciona datos de aplicación autenticados adicionales. Un token válido puede reutilizarse e intercambiar tokens compatibles entre registros no queda automáticamente prohibido. Aplica estas reglas mediante campos protegidos de aplicación y estado confiable del servidor.

No añadas un campo `expiry` al sobre externo esperando que se compruebe. El decodificador actual ignora campos JSON desconocidos; cambiar espacios del JSON tampoco invalida necesariamente el contenido cifrado. Incluye cualquier caducidad o contexto de registro dentro del texto plano, valídalos después de recuperarlo y utiliza estado de consumo del servidor cuando debas impedir reutilización. La envoltura Base64 y sus metadatos no son un mecanismo de autorización ni de caducidad.

### Comprobar la autenticación del contenido cifrado

Solo para esta comprobación aislada, el comando inspecciona el sobre y cambia un byte del texto cifrado manteniendo su tag original. Guárdalo en `app/console/commands/crypto_tamper_command.py`:

```python
"""Verify rejection of modified demonstration ciphertext."""

import base64
import json
from orionis.console.base import BaseCommand
from orionis.encrypter.contracts import IEncrypter


class CryptoTamperCommand(BaseCommand):
    """Check ciphertext authentication without changing stored records."""

    signature: str = "crypto:tamper"
    description: str = "Verify ciphertext modification is rejected."
    timestamps: bool = False

    async def handle(self, crypt: IEncrypter) -> int:
        """Modify one ciphertext byte and require authentication failure.

        Parameters
        ----------
        crypt : IEncrypter
            Application encryption service supplied by the container.

        Returns
        -------
        int
            Zero when decryption rejects the modified ciphertext; one otherwise.
        """
        token = crypt.encrypt("Demo only: café")
        envelope = json.loads(base64.b64decode(token, validate=True))
        value = bytearray(base64.b64decode(envelope["value"], validate=True))
        value[0] ^= 1
        envelope["value"] = base64.b64encode(value).decode("ascii")
        modified = base64.b64encode(json.dumps(envelope).encode()).decode("ascii")
        try:
            crypt.decrypt(modified)
        except RuntimeError:
            self.writeLine("Modified ciphertext rejected: OK")
            return 0
        self.writeLine("Modified ciphertext was accepted: FAILED")
        return 1
```

```bash
uv run orionis crypto:tamper
```

Salida esperada: `Modified ciphertext rejected: OK`, con código `0`. El comando crea un token desechable en memoria y deja `note.txt` intacto. El código de aplicación normalmente debe tratar los tokens como opacos; inspeccionar el sobre aquí prueba el rechazo y no es una forma de construir ni ampliar valores cifrados.

## Errores de entrada y descifrado

| Situación | Excepción pública |
| --- | --- |
| Entrada que no sea `str`. | `TypeError`. |
| Texto o token vacío, o texto plano que no se pueda codificar como UTF-8. | `ValueError`. |
| Base64/JSON malformado, campos necesarios ausentes o de tipo incorrecto, cipher distinto o nonce cuya longitud no sea 12 bytes. | `ValueError`. |
| Fallo durante el cifrado. | `RuntimeError("Encryption failed")`. |
| Tag nulo, vacío o con longitud incorrecta; fallo de autenticación, incluida una clave incorrecta; UTF-8 inválido tras descifrar y autenticar. | `RuntimeError("Decryption failed")`, con su causa conservada. |
| Descifrado válido pero JSON o esquema de aplicación inválido. | `msgspec.DecodeError` en el servicio de este tutorial. |
| JSON de aplicación válido pero propietario distinto o longitud de nota inválida. | `ValueError` del servicio de aplicación. |

La validez criptográfica y la de los datos de aplicación se comprueban por separado. En una entrada accesible al usuario, devuelve un fallo genérico para contenido protegido rechazado, conserva diagnósticos internos sin registrar valores protegidos y distingue fallos operativos de almacenamiento en la monitorización privada correspondiente. Descifrar correctamente no demuestra por sí solo que quien llama pueda leer el resultado.

## Conservar y cambiar claves

Los procesos que lean los mismos tokens necesitan el mismo cipher y secreto. Mantén las claves fuera de Git, logs y artefactos de compilación sin protección. Conserva el secreto anterior mientras algún registro o backup lo necesite: perderlo hace irrecuperables esos valores mediante este servicio.

Orionis no proporciona `key:rotate`, `APP_PREVIOUS_KEYS`, recuperación automática con claves anteriores, identificador de clave en tokens ni rotación atómica de múltiples registros. `key:generate --force` solo sustituye `APP_KEY`. No es una migración.

Una migración debe coordinar lectores, escritores, datos y secretos:

1. Inventaría registros y backups; registra su cipher y la versión de clave gestionada por la aplicación. Retén el secreto original de forma segura y verifica backups recuperables.
2. Provisiona una clave aleatoria de destino para el cipher previsto mediante herramientas seguras de despliegue. Si cambia la longitud, genérala fuera del bootstrap actual con `SecureKeyGenerator.generate("AES-128-GCM")` o el cipher de destino correspondiente; el valor `base64:` devuelto debe ir a un almacén de secretos protegido, no a un log. Despliega `APP_KEY` y `APP_CIPHER` como una pareja compatible.
3. Elige una migración offline controlada con las escrituras detenidas o implementa lectores de aplicación con versiones explícitas que seleccionen la configuración anterior o nueva de cada registro. `Crypt` nativo tiene una sola configuración activa; cambiarla no crea un lector con dos claves.
4. Lee y autentica cada token anterior con su configuración original, valida los datos recuperados y cífralos con la configuración de destino. Solo después de completar ambas operaciones, persiste el token nuevo **junto con** su versión gestionada por la aplicación, con control de concurrencia y límites transaccionales adecuados al almacenamiento.
5. Haz la migración reanudable y comprueba cantidades y recuperación antes de cambiar todos los lectores. Un cierre del proceso o escritor concurrente no debe dejar un token con una versión incorrecta ni reemplazar silenciosamente un registro más reciente.
6. Activa las opciones de destino correspondientes, invalida los snapshots compilados afectados y reinicia los consumidores. Retira la clave anterior solo después de considerar backups antiguos y necesidades de reversión.

Para datos CBC heredados, `Encrypter` actual los rechaza. Recupera registros confiables en un entorno offline controlado con la versión anterior del framework y la clave original, verifica sus datos mediante una fuente independiente cuando sea posible y vuelve a cifrarlos con GCM. Descifrar CBC antiguo correctamente no demuestra integridad del contenido.

En un proceso desechable, guarda solo el nombre del cifrado en una variable de demostración. Conserva la clave en un almacén protegido y evita reemplazar la clave activa.

```python
from orionis.environment.key.key_generator import SecureKeyGenerator
from orionis.environment import Env

key = SecureKeyGenerator.generate("AES-128-GCM")
assert key.startswith("base64:")
Env.set("DEMO_CIPHER", "AES-128-GCM", only_os=True)
```

### Diagnosticar el ejercicio

| Observación | Qué comprobar |
| --- | --- |
| `crypto:demo` o `crypto:note` no está registrado. | Directorio actual, ubicación de archivo/clase, bootstrap de consola y metadatos compilados obsoletos. |
| La configuración falla antes de iniciar un comando. | Cipher admitido, representación `base64:` estricta, longitud compatible y origen de entorno. |
| La comprobación en memoria funciona, pero una lectura posterior falla. | Persistencia de clave, variables sobrescritas en el despliegue, cipher y configuración compilada anterior. |
| La nota falla después de sustituir la clave. | Recuperar la configuración original; generar otra clave no restaura el contenido. |
| El JSON de aplicación se rechaza después de descifrar correctamente. | Esquema/versión de serialización y contexto de propietario confiable. |

---

[Índice de cifrado](/es/cryptography/encryption) · [Hashing de contraseñas](/es/cryptography/hashing) · [Controladores](/es/http/controllers)
