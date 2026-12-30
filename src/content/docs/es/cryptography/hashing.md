---
title: "Hashing de contraseñas"
description: "Comprende hashes, salts, Argon2id, bcrypt y las responsabilidades de hashing y autenticación en Orionis."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


El hashing transforma una contraseña en un valor que puedes guardar y comprobar sin disponer de una operación de descifrado. En **Orionis**, la fachada `Hash` y el servicio `IHashManager` utilizan **Argon2id** de forma predeterminada. También se incluye el driver `bcrypt` para credenciales existentes compatibles.

## Elegir hashing o cifrado

| Necesidad | Servicio | Qué se almacena |
| --- | --- | --- |
| Comprobar una contraseña recibida después | `Hash` | Hash codificado completo: algoritmo, parámetros de coste, salt y resultado. |
| Recuperar un texto de la aplicación después | `Crypt` | Payload cifrado autenticado que requiere la clave de cifrado correspondiente. |
| Representar datos binarios como texto | Base64 | Una codificación que por sí sola no proporciona confidencialidad. |

Consulta [cifrado](/es/cryptography/encryption) para los valores recuperables. Hashing no utiliza `APP_KEY`: cambiar esa clave de cifrado no modifica el salt ni el hash de las contraseñas. No existe una API para descifrarlas.

## Vocabulario antes de escribir código

| Término | Significado en esta guía |
| --- | --- |
| Candidato | Contraseña recibida cuya validez quieres comprobar. |
| Hash almacenado | Cadena completa que devolvió `make()`, recuperada del almacenamiento de credenciales de confianza. |
| Salt | Datos aleatorios que el backend genera para cada hash nuevo e incorpora al resultado codificado. No necesitas otra columna para guardarlos. |
| Coste | Parámetros de CPU, memoria o paralelismo que encarecen el cálculo de cada contraseña. |
| Driver | Implementación configurada: `argon2` o `bcrypt`. `argon2` genera el algoritmo `argon2id`. |
| Rehash | Generar un hash nuevo con la política actual a partir de una contraseña comprobada correctamente. |

Dos llamadas a `make()` con la misma contraseña normalmente devuelven cadenas distintas por sus salts. Comprueba el candidato mediante `check()`, en lugar de generar otro hash y comparar cadenas con `==`. Conserva el resultado codificado completo sin truncarlo; no envíes hashes en respuestas de API ni en logs.

## Qué hace cada operación

| Operación | Resultado | ¿Lleva await? |
| --- | --- | --- |
| `Hash.make(password)` | Cadena codificada que la aplicación debe almacenar. | Sí. |
| `Hash.check(candidate, stored_hash)` | `True` si coincide; `False` si se rechaza el intento. | Sí. |
| `Hash.needsRehash(stored_hash)` | Si el formato o los parámetros difieren de la política actual del driver. | No. |
| `Hash.driver("bcrypt")` | Hasher bcrypt configurado; no cambia el predeterminado. | No. |
| `Hash.getDefaultDriver()` / `Hash.getAlgorithm()` | Nombre configurado / algoritmo generado, por ejemplo `argon2` / `argon2id`. | No. |

Importa `Hash` desde `orionis.support.facades`. El proveedor del core registra `IHashManager` como singleton y prepara la fachada durante el arranque. Puedes inyectar un parámetro tipado como `IHashManager` en un comando, en una acción de controlador o en el constructor de un servicio. Para una comparación aislada de políticas dentro de un comando actual, puedes crear un `Argon2Hasher` o `BcryptHasher` concreto.

`make()` y `check()` ejecutan los cálculos nativos en un ejecutor dedicado y limitado. Permiten que el event loop atienda otras tareas, pero siguen consumiendo CPU, memoria y capacidad de trabajo. No son helpers síncronos que puedas invocar sin `await`.

```python
from orionis.hashing.contracts import IHashManager


def inspect_policy(manager: IHashManager):
    name = manager.getDefaultDriver()
    driver = manager.driver(name)
    return name, driver.getAlgorithm()
```

## Verificar credenciales desde un servicio existente

Integra el hashing en el servicio de cuentas que ya usa tu aplicación. Para crear o cambiar una contraseña, valida tu política y persiste el resultado completo de `await Hash.make(password)` en su repositorio actual. Para comprobar una credencial, el siguiente servicio recibe el hash leído de ese repositorio; no crea otro modelo, login ni base de datos. Guarda `app/services/password_verifier.py` si no tienes un equivalente e inyéctalo en tu servicio o controlador actual.

```python
"""Separate password verification from credential persistence."""

from orionis.hashing.contracts import IHashManager


class PasswordVerifier:
    """Verify a credential and propose an upgrade after a successful match."""

    def __init__(self, hashing: IHashManager) -> None:
        """Store the application's configured hashing manager.

        Parameters
        ----------
        hashing : IHashManager
            Service resolved by the application container.

        Returns
        -------
        None
            Store the dependency for subsequent checks.
        """
        self._hashing = hashing

    async def verify(
        self,
        candidate: str,
        stored_hash: str,
    ) -> tuple[bool, str | None]:
        """Verify a password and return any proposed replacement hash.

        Parameters
        ----------
        candidate : str
            Password submitted for the credential being checked.
        stored_hash : str
            Complete encoded hash retrieved from trusted credential storage.

        Returns
        -------
        tuple[bool, str | None]
            Match result and optional replacement for the caller to persist.
        """
        if not await self._hashing.check(candidate, stored_hash):
            return False, None
        if self._hashing.needsRehash(stored_hash):
            return True, await self._hashing.make(candidate)
        return True, None
```

`await verifier.verify(candidate, stored_hash)` devuelve `(False, None)` si no coincide, `(True, None)` si la política sigue vigente o `(True, replacement)` si propone una actualización. El servicio no inicia una sesión ni escribe la cuenta. Antes de guardar un reemplazo, usa una actualización condicional sobre el hash o versión que verificaste para no sobrescribir un cambio de contraseña concurrente. La [guía de persistencia](/es/cryptography/hashing/password-storage#persistir-sin-perder-un-cambio-de-contraseña-concurrente) desarrolla esa escritura y la selección explícita de algoritmo para hashes heredados. Los comandos de esa guía son comprobaciones opcionales con credenciales sintéticas.

## Del registro a la comprobación

1. Valida el valor recibido y la política de contraseñas antes de generar el hash. Conserva la contraseña recibida; no elimines espacios ni la trunques silenciosamente.
2. Genera el hash con `await Hash.make(password)` y guarda el resultado completo en el registro de la cuenta.
3. En un intento posterior, recupera el hash de esa cuenta desde un almacenamiento de confianza.
4. Llama a `await Hash.check(candidate, stored_hash)`, en ese orden.
5. Después de una coincidencia correcta, consulta `needsRehash()`, genera el reemplazo a partir de la contraseña comprobada y persístelo con una condición que compruebe que la credencial sigue coincidiendo con la versión leída.
6. Completa la autenticación mediante el guard correspondiente, con la política de admisión y de intentos fallidos de la aplicación.

```mermaid
flowchart TD
    accTitle: Comprobar y actualizar una contraseña almacenada
    accDescr: Rechaza los intentos incorrectos; genera y persiste reemplazos únicamente después de comprobar la credencial guardada.
    A["Candidato y hash almacenado de confianza"] --> B["Seleccionar el algoritmo almacenado"]
    B --> C["await check"]
    C --> D{"¿Coincide?"}
    D -- No --> E["Rechazar sin modificar credenciales"]
    D -- Sí --> F{"¿Difiere de la política actual?"}
    F -- No --> G["Continuar la autenticación"]
    F -- Sí --> H["await make con la contraseña comprobada"]
    H --> I["Persistir el reemplazo condicionalmente"]
    I --> G
```

Hashing no crea cuentas, escribe filas en la base de datos, inicia sesiones, concede roles ni limita intentos de acceso. `needsRehash()` no autentica al usuario ni recupera la contraseña original. El proveedor de identidad integrado comprueba contraseñas, pero no persiste automáticamente hashes actualizados. Consulta [autenticación](/es/authentication) para los flujos completos de acceso.

## Drivers y configuración

| Driver | Algoritmo generado | Costes predeterminados |
| --- | --- | --- |
| `argon2` | `argon2id` | 65536 KiB de memoria total por operación, 4 lanes y 3 pasadas. |
| `bcrypt` | `bcrypt` | `rounds=12`, factor logarítmico en base dos; entrada limitada a 72 bytes UTF-8. |

La plantilla `config/hashing.py` y la configuración del core leen `HASH_DRIVER`, `ARGON_MEMORY`, `ARGON_THREADS`, `ARGON_TIME` y `BCRYPT_ROUNDS`. Puedes omitir ese archivo si bastan los valores nativos. Cambiar el predeterminado afecta las operaciones nuevas; no convierte registros almacenados ni hace que el manager elija bcrypt automáticamente para un hash existente.

La [guía práctica](/es/cryptography/hashing/password-storage) incluye el comando completo `uv run orionis hash:demo`, las formas de acceso al servicio, un ejercicio ejecutable de rehash, la migración explícita entre algoritmos y todas las opciones, operaciones y errores. Su primera demostración no requiere modelo de usuario, migraciones ni endpoint de login.

Utiliza Argon2id para contraseñas nuevas y bcrypt por compatibilidad; mide los costes según la memoria y latencia disponibles. Los rangos numéricos aceptados son límites técnicos, no recomendaciones de ajuste para producción. [Guía de almacenamiento de contraseñas de OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
