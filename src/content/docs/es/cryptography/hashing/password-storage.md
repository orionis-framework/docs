---
title: "Almacenar, comprobar y actualizar contraseñas"
description: "Ejecuta ejemplos completos de hashing, configura ambos drivers y comprueba, actualiza y migra credenciales de forma segura."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.

Integra primero el [servicio de verificación](/es/cryptography/hashing#verificar-credenciales-desde-un-servicio-existente) en el flujo de cuentas existente. Esta guía explica comprobación, actualización de política y persistencia; los comandos con contraseñas sintéticas son comprobaciones opcionales y no requieren crear un modelo, migración o endpoint de login.

## Guardar contraseñas en una aplicación

Al registrar una cuenta o cambiar una contraseña, valida el valor original en el límite HTTP, llama a `await hashing.make(password)` y persiste la **cadena devuelta completa**, no la contraseña recibida. Utiliza una columna de texto suficientemente larga para todos los formatos admitidos; una columna de 60 caracteres diseñada solo para bcrypt no admite el registro Argon2id generado. El ORM no ejecuta hashing automáticamente por llamar `password` a un campo.

El comando ejecutable de este capítulo demuestra hashing y almacenamiento sin requisitos HTTP. Para los modelos de usuario, validación de schemas, rutas, migraciones y flujos completos de cuentas, continúa con [registro y recuperación de cuentas](/es/authentication/account-recovery). Para iniciar sesión, utiliza [autenticación con sesiones](/es/authentication/session-authentication); comprobar una contraseña no crea una identidad autenticada. La aplicación sigue siendo responsable del límite de intentos, sesiones, MFA y respuestas públicas de error.

<a id="inyectar-el-servicio-en-el-constructor"></a>

## Verificar una contraseña

Llama a `await hashing.check(candidate, stored_hash)` en ese orden. Recupera `stored_hash` del registro de credenciales de confianza de la cuenta; no lo aceptes del solicitante. La comprobación utiliza los costes almacenados aunque hayan cambiado los configurados para hashes nuevos.

El comando demuestra inyección en el método. Para un servicio reutilizable, crea `app/services/password_verifier.py` e inyecta el mismo contrato en su constructor:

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

El contenedor puede resolver `PasswordVerifier` cuando aparece como dependencia inyectada en un comando o acción de la aplicación. Su método `verify()` es código de aplicación, **no** una API añadida a Orionis. Ejecuta las operaciones en el orden correcto y devuelve una propuesta sin escribir un registro de usuario.

| Retorno | Significado | Responsabilidad del consumidor |
| --- | --- | --- |
| `(False, None)` | El candidato no coincide. | Rechazar el intento sin modificar la credencial. |
| `(True, None)` | Coincide y cumple la política actual. | Continuar el flujo de autenticación de la aplicación. |
| `(True, replacement)` | Coincide, pero la política almacenada difiere. | Persistir el reemplazo de forma segura antes de completar la actualización. |

No utilices `needsRehash()` por sí solo como prueba de que la contraseña recibida es correcta. También devuelve `True` para algunos hashes inutilizables o ajenos. No existe el método `verifyAndRehash()` en `Hash`, `IHashManager` ni `IHasher`.

## Actualizar un hash con rehash

No puedes actualizar una contraseña aplicando hashing a su hash anterior. Genera el reemplazo a partir del **candidato comprobado correctamente**. `needsRehash()` compara el formato y los costes con la política actual: una diferencia puede ser un aumento o una reducción. Elige la política de destino antes de desplegar el cambio.

Para observar cada paso dentro del runtime actual, crea `app/console/commands/docs_try_password_rehash_command.py`:

```python
"""Exercise policy changes with synthetic credentials outside HTTP."""

from orionis.hashing import Argon2Hasher
from orionis.console.base import BaseCommand


async def main() -> None:
    """Check a policy upgrade using reduced costs reserved for this test.

    Returns
    -------
    None
        Print the verification and policy results without revealing hashes.
    """
    previous = Argon2Hasher(memory=32, threads=1, time=1)
    current = Argon2Hasher(memory=64, threads=1, time=2)
    candidate = "synthetic-password"
    stored = await previous.make(candidate)

    # Print only synthetic demonstration results through the CLI output stream.
    print(f"wrong_verifies={await current.check('wrong', stored)}")  # noqa: T201
    valid = await current.check(candidate, stored)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"previous_verifies={valid}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"previous_needs_rehash={current.needsRehash(stored)}")  # noqa: T201
    if valid and current.needsRehash(stored):
        replacement = await current.make(candidate)
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"replacement_verifies={await current.check(candidate, replacement)}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"replacement_needs_rehash={current.needsRehash(replacement)}")  # noqa: T201


class DocsTryPasswordRehashCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-password-rehash"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main()
        return 0
```

```shell
uv run orionis docs:try-password-rehash
```

```text
wrong_verifies=False
previous_verifies=True
previous_needs_rehash=True
replacement_verifies=True
replacement_needs_rehash=False
```

Los costes deliberadamente pequeños del ejercicio son **solo para datos sintéticos de prueba**. En la aplicación utiliza el manager configurado y los costes de producción medidos. Estas clases concretas no leen por sí mismas `.env` ni `config/hashing.py`; los argumentos de sus constructores suministran la política. el runtime nativo corresponde al punto de entrada del script independiente, no al interior de una acción HTTP que ya es asíncrona.

### Persistir sin perder un cambio de contraseña concurrente

`PasswordVerifier.verify()` no modifica la cuenta. Conserva la versión de la credencial que comprobaste. En tu repositorio, actualiza únicamente si la credencial o versión del registro actual sigue coincidiendo con la leída, y comprueba si la actualización condicional tuvo éxito. Si perdió la carrera frente a un restablecimiento de contraseña, vuelve a leer y aplica la política de autenticación; no sobrescribas incondicionalmente la contraseña más reciente.

Una llamada incondicional a `user.update({"password": replacement})` no proporciona esa garantía. Hashing no aporta transacciones ni bloqueos de cuentas. La [guía de escrituras](/es/database/query-writes) explica las actualizaciones condicionales; el [proveedor de identidad nativo](/es/authentication/configuration-and-guards) comprueba contraseñas, pero deja la persistencia automática de rehash al código de aplicación.

Como ejemplo SQL concreto, el siguiente helper requiere una conexión de base de datos iniciada y una tabla `users` existente con columnas `id` único y `password` de cadena completa. Adapta los nombres al repositorio de identidad existente; la [guía de cuentas](/es/authentication/account-recovery) es una referencia de contratos, no un requisito ni una instrucción para crear otra cuenta. `hash:demo` no lo necesita. Crea `app/services/password_upgrade.py`:

```python
"""Persist credential upgrades only while the verified snapshot is current."""

from orionis.support.facades import DB


async def persist_password_upgrade(
    user_id: int,
    checked_hash: str,
    replacement: str,
) -> bool:
    """Replace a password hash with an exact conditional update.

    Parameters
    ----------
    user_id : int
        Unique account identifier from the trusted credential record.
    checked_hash : str
        Snapshot successfully verified before proposing the upgrade.
    replacement : str
        Complete replacement generated from the verified candidate.

    Returns
    -------
    bool
        Return true only when the matching credential row was updated.
    """
    updated = await (
        DB.table("users")
        .where("id", user_id)
        .where("password", checked_hash)
        .update({"password": replacement})
    )
    return updated == 1
```

Llámalo solo cuando `PasswordVerifier.verify()` haya devuelto `(True, replacement)` con un reemplazo distinto de `None`, pasando como `checked_hash` el mismo `stored_hash` comprobado. Ambas condiciones forman parte de una única actualización parametrizada: devuelve `False` si la fila desapareció o la contraseña cambió entretanto. Si pierde esa carrera, no afirma que la versión comprobada siga siendo una credencial válida de acceso. Garantiza una comparación exacta del hash en la base de datos (sensible a mayúsculas), o utiliza una condición de versión del registro; al migrar algoritmos, actualiza también su etiqueta en la misma escritura condicional.

<a id="utilizar-la-fachada"></a>

## Seleccionar un driver

Importa `Hash` desde `orionis.support.facades` en una aplicación iniciada. `await Hash.make(...)`, `await Hash.check(...)` y `Hash.needsRehash(...)` utilizan su driver predeterminado. La fachada resuelve el mismo singleton que el `IHashManager` inyectado, no una política independiente.

| Selección | Comportamiento |
| --- | --- |
| `Hash.driver()` / `Hash.driver(None)` / `Hash.driver("")` | Devuelve el hasher predeterminado configurado. |
| `Hash.driver("argon2")` | Devuelve el hasher Argon2 cacheado, que genera Argon2id. |
| `Hash.driver("bcrypt")` | Devuelve el hasher bcrypt cacheado sin cambiar el predeterminado. |
| `Hash.getDefaultDriver()` | Devuelve el nombre configurado, `argon2` o `bcrypt`. |
| `Hash.getAlgorithm()` | Devuelve el algoritmo generado, `argon2id` o `bcrypt`. |

Las llamadas explícitas a `driver(name)` requieren los nombres canónicos en minúsculas. A diferencia de la normalización de configuración, `driver("ARGON2")` no se admite. El manager conserva el driver después de resolverlo, y cada backend concreto se carga cuando se necesita.

### Migrar registros bcrypt a Argon2id

Configura `HASH_DRIVER=argon2` para credenciales nuevas. Un registro bcrypt existente sigue necesitando comprobación mediante bcrypt. Si el almacén mezcla algoritmos, conserva una etiqueta de algoritmo de confianza junto a cada hash, o identifica el formato de tus propios registros almacenados y validados. No permitas que el cliente elija el algoritmo verificador ni envíe el hash almacenado.

Crea `app/services/stored_password_verifier.py` con este helper, invocado únicamente después del arranque de la aplicación:

```python
"""Verify stored algorithms before generating target-policy replacements."""

from typing import Literal

from orionis.support.facades import Hash


async def verify_stored_password(
    candidate: str,
    stored_hash: str,
    stored_driver: Literal["argon2", "bcrypt"],
) -> tuple[bool, str | None]:
    """Verify a known stored algorithm and propose a target-policy hash.

    Parameters
    ----------
    candidate : str
        Submitted password for the stored account.
    stored_hash : str
        Complete hash loaded from trusted credential storage.
    stored_driver : Literal["argon2", "bcrypt"]
        Algorithm label loaded from that same trusted record.

    Returns
    -------
    tuple[bool, str | None]
        Match result and replacement to persist with the target driver label.
    """
    verifier = Hash.driver(stored_driver)
    if not await verifier.check(candidate, stored_hash):
        return False, None
    if stored_driver == Hash.getDefaultDriver() and not Hash.needsRehash(stored_hash):
        return True, None
    return True, await Hash.make(candidate)
```

Para migrar de bcrypt a Argon2id, proporciona `stored_driver="bcrypt"` del registro anterior mientras `Hash.getDefaultDriver()` sea `argon2`. Después de coincidir, el resultado contiene un hash Argon2id nuevo. Persiste conjuntamente el hash y su nueva etiqueta de driver mediante la escritura condicional descrita antes. Una contraseña incorrecta no produce reemplazo. Un registro correcto del algoritmo de destino y con política actual no provoca una reescritura innecesaria.

`Hash.check()` no prueba automáticamente todos los drivers. Se admiten los prefijos bcrypt legados compatibles `$2a$`, `$2b$`, `$2x$` y `$2y$`; los hashes bcrypt nuevos utilizan `$2b$`. El backend Argon2 instalado puede verificar registros Argon2i/Argon2d compatibles, pero genera Argon2id. Conserva siempre los registros codificados completos y válidos.

## Configuración completa

La configuración nativa existe aunque no haya un archivo `config/hashing.py`. Si necesitas la plantilla de aplicación, ejecuta `uv run orionis bootstrap:config hashing` e inspecciona el archivo generado. No sobrescribas una configuración personalizada existente. Tanto la plantilla como la entidad del core leen las cinco variables de entorno:

| Configuración | Variable de entorno | Predeterminado | Valores aceptados |
| --- | --- | --- | --- |
| `hashing.driver` | `HASH_DRIVER` | `argon2` | `argon2` / `bcrypt`; en Python también acepta miembros `Drivers`. Las cadenas de configuración se normalizan y se quitan sus espacios externos. |
| `hashing.argon2.memory` | `ARGON_MEMORY` | `65536` KiB | Entero `1..2**32 - 1`, con al menos `8 * threads` KiB. |
| `hashing.argon2.threads` | `ARGON_THREADS` | `4` | Entero `1..2**24 - 1`, número de lanes. |
| `hashing.argon2.time` | `ARGON_TIME` | `3` | Entero `1..2**32 - 1`, número de pasadas. |
| `hashing.bcrypt.rounds` | `BCRYPT_ROUNDS` | `12` | Entero `4..31`, factor logarítmico en base dos. |

Los máximos aceptados son límites de representación nativa, no valores viables de recursos. Los 65536 KiB predeterminados equivalen a 64 MiB **totales por operación**, antes del consumo del proceso y del backend; no son 64 MiB multiplicados por el número de lanes. Los requisitos reales también dependen de los costes codificados en los registros existentes y de todos los procesos del servidor.

Esta es la configuración completa de aplicación, conservando las variables de entorno sin `cast()`:

```python
"""Load password hashing policy from the application's environment."""

from dataclasses import dataclass, field

from orionis.environment import Env
from orionis.foundation.config.hashing import Argon2, Bcrypt, Drivers, Hashing


@dataclass(frozen=True, kw_only=True)
class BootstrapHashing(Hashing):
    """Configure password algorithms and their validated costs."""

    driver: Drivers | str = field(
        default_factory=lambda: Env.get("HASH_DRIVER", Drivers.ARGON2),
    )
    argon2: Argon2 | dict = field(
        default_factory=lambda: Argon2(
            memory=Env.get("ARGON_MEMORY", 65536),
            threads=Env.get("ARGON_THREADS", 4),
            time=Env.get("ARGON_TIME", 3),
        ),
    )
    bcrypt: Bcrypt | dict = field(
        default_factory=lambda: Bcrypt(rounds=Env.get("BCRYPT_ROUNDS", 12)),
    )
```

`BootstrapHashing`, `Argon2` y `Bcrypt` son entidades tipadas congeladas. Se admiten diccionarios anidados, convertidos a las entidades correspondientes. Se validan las configuraciones de ambos algoritmos, aunque solo uno sea el predeterminado. Los costes rechazan booleanos, flotantes y cadenas numéricas no convertidas a enteros; los prefijos `int:` de la receta de entorno hacen explícitos los tipos deseados.

El manager captura la configuración al resolverse. Reinicia los procesos de aplicación al cambiar la política y limpia los metadatos de bootstrap compilados si el despliegue los utiliza (`uv run orionis optimize:clear`); regenerar la configuración no reescribe hashes existentes ni modifica instancias del servicio ya resueltas.

## Opciones por operación

Si una operación necesita costes distintos, utiliza las opciones nombradas de `make()`. Este helper, por ejemplo, selecciona Argon2 explícitamente:

```python
"""Apply hashing costs to one operation without changing shared policy."""

from orionis.hashing.contracts import IHashManager


async def encode_password(hashing: IHashManager, password: str) -> str:
    """Generate an Argon2id hash with costs supplied to this call.

    Parameters
    ----------
    hashing : IHashManager
        Configured manager in a booted application.
    password : str
        Validated password to hash.

    Returns
    -------
    str
        Encoded Argon2id hash for the caller to persist.
    """
    return await hashing.driver("argon2").make(
        password,
        rounds=3,
        memory=65536,
        threads=4,
    )
```

| Opción | Argon2 | Bcrypt |
| --- | --- | --- |
| `rounds` | Coste temporal, correspondiente a `argon2.time`. | Factor de coste bcrypt. |
| `memory` | Memoria total en KiB. | Se ignora. |
| `threads` | Lanes paralelos. | Se ignora. |
| Omitido / `None` | Conserva ese coste configurado. | Conserva `rounds` configurado. |

Los ajustes no cambian los valores predeterminados del driver cacheado. Un hash generado con costes distintos puede requerir rehash inmediatamente al compararse con la política configurada.

### Setters y clases concretas

`Hash.setRounds(value)` modifica el hasher predeterminado compartido y devuelve el manager. Cambia el coste temporal en Argon2 y el factor de trabajo en bcrypt. El `Argon2Hasher` concreto también expone `setMemory()` y `setThreads()`; los setters concretos devuelven esa instancia. Las combinaciones inválidas se rechazan sin cambiar la política anterior.

Un driver cacheado se comparte: un setter afecta a sus otros consumidores, y las operaciones en curso pueden terminar con su versión anterior de los costes. Establece la política global durante el arranque. Prefiere ajustes por llamada o un driver concreto independiente para trabajo aislado. El manager y la fachada no exponen `setMemory()`, `setThreads()` ni `extend`; selecciona el driver concreto o implementa y registra el contrato público si necesitas un servicio personalizado.

Usa una instancia independiente para esta prueba de configuración.

```python
from orionis.hashing import Argon2Hasher


async def check_costs(password: str):
    hasher = Argon2Hasher()
    hasher.setMemory(65536)
    hasher.setThreads(2)
    hasher.setRounds(3)
    digest = await hasher.make(password)
    return await hasher.check(password, digest)
```

## Referencia de operaciones

| Operación | Retorno | Consideraciones |
| --- | --- | --- |
| `await make(value, *, rounds=None, memory=None, threads=None)` | `str` | Resultado codificado con salt; no se persiste automáticamente. |
| `await check(value, hashed)` | `bool` | Primero el candidato; después el hash almacenado completo. |
| `needsRehash(hashed)` | `bool` | Inspección síncrona de política, no comprobación de contraseña. |
| `getAlgorithm()` | `str` | `argon2id` o `bcrypt`. |
| `setRounds(rounds)` | Mismo manager / driver | Modifica la política predeterminada compartida seleccionada. |
| `driver(name=None)` | `IHasher`, o el tipo concreto para un nombre literal admitido | Solo manager/fachada; no cambia el predeterminado. |
| `getDefaultDriver()` | `str` | Solo manager/fachada. |
| `await Hash.resolve()` / `await app.make(IHashManager)` | `IHashManager` | Resolución explícita en una aplicación iniciada. |

```python
from orionis.support.facades import Hash


async def current_policy():
    manager = await Hash.resolve()
    return manager.getDefaultDriver()
```

## Errores y comportamiento verificado

| Situación | Comportamiento | Qué debe hacer la aplicación |
| --- | --- | --- |
| Contraseña incorrecta, cadena almacenada vacía/ajena/rechazada | `check()` devuelve `False`; los hashes inutilizables pueden hacer que `needsRehash()` devuelva `True`. | Rechazar sin sustituir la credencial. |
| Contraseña bcrypt supera **72 bytes UTF-8** | `make()` lanza `ValueError`; comprobar un candidato demasiado largo frente a un registro bcrypt válido devuelve `False`. | Validar longitud en bytes para bcrypt; no truncar ni introducir un prehash no documentado. |
| Tipos / costes de configuración inválidos | Las entidades lanzan `TypeError` / `ValueError`. | Corregir la configuración antes de atender peticiones. |
| Constructor, setter o ajuste aplicable de hasher inválido | `HashConfigurationException`. | Corregir la política; no tratarlo como contraseña incorrecta. |
| Driver explícito no soportado | `HashDriverNotSupportedException`. | Utilizar una etiqueta de algoritmo admitida y de confianza. |
| Backend ausente | `MissingHashDependencyException`, con indicación de instalación. | Reparar el entorno; las dependencias normales de Orionis incluyen ambos backends. |
| Cola de trabajo de hashing llena | `WorkQueueFullError`. | Aplicar una política de sobrecarga/admisión; no es una coincidencia ni un rechazo de contraseña. |

Las entradas públicas son cadenas. Los errores de tipo, codificación u otros fallos del backend/ejecutor pueden propagarse; no conviertas cualquier excepción en `False`. En particular, `"é" * 36` ocupa 72 bytes UTF-8 y `"é" * 37` ocupa 74: un validador que cuenta caracteres no impone por sí solo el límite bcrypt. Argon2 es la opción nativa para credenciales nuevas con una política de contraseña más larga.

Mantén credenciales y hashes fuera de logs, detalles de excepciones devueltos a clientes y URLs/argumentos CLI. Un hash válido puede codificar costes elevados: acéptalo solo del almacenamiento de confianza. Utiliza errores públicos genéricos según la política de autenticación sin ocultar fallos operativos de la monitorización interna.

<a id="hashing-worker-budget"></a>

## Limitar el trabajo concurrente de contraseñas

Todas las instancias predeterminadas Argon2 y bcrypt comparten **dos llamadas activas y 14 pendientes por proceso**. El ejecutor dedicado es independiente del pool predeterminado del event loop. La saturación lanza `WorkQueueFullError` inmediatamente; no reduce los costes ni convierte la cola en capacidad de cálculo adicional.

Puedes cancelar el trabajo en cola antes de iniciarse. La cancelación de trabajo nativo en curso espera a que termine, y su plaza sigue ocupada hasta finalizar. Por tanto, un timeout asyncio no garantiza detener inmediatamente el cálculo nativo. Cuenta todos los procesos del servidor y los hilos nativos usados por Argon2 al dimensionar la capacidad.

Si administras un presupuesto de trabajo independiente, proporciona el mismo `executor=` a ambos drivers concretos y ciérralo después. Guarda lo siguiente en `app/console/commands/docs_try_hash_pool_command.py`; sus costes reducidos son solo para este ejercicio sintético:

```python
"""Own a bounded executor for a application password hashing exercise."""

from orionis.hashing import Argon2Hasher, BcryptHasher
from orionis.support.concurrency import BoundedExecutor
from orionis.console.base import BaseCommand


async def main() -> None:
    """Check two drivers sharing a caller-owned worker budget.

    Returns
    -------
    None
        Print verification results and close the executor after use.
    """
    pool = BoundedExecutor(1, max_pending=0, name="password-demo")
    try:
        argon2 = Argon2Hasher(memory=32, threads=1, time=1, executor=pool)
        bcrypt = BcryptHasher(rounds=4, executor=pool)
        candidate = "synthetic-password"
        for hasher in (argon2, bcrypt):
            encoded = await hasher.make(candidate)
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{hasher.getAlgorithm()}={await hasher.check(candidate, encoded)}")  # noqa: T201
    finally:
        await pool.aclose()


class DocsTryHashPoolCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-hash-pool"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main()
        return 0
```

```shell
uv run orionis docs:try-hash-pool
```

```text
argon2id=True
bcrypt=True
```

El ejemplo ejecuta las llamadas secuencialmente mediante un ejecutor compartido; no es una prueba de rendimiento. En un servicio persistente, crea el pool una vez y ciérralo durante el apagado. Su propietario administra ese ciclo de vida; `executor` no es otra variable `.env` de hashing. Consulta [cancelación y cierre del ejecutor](/es/utilities/helpers/concurrency).

## Ejecutar la primera demostración

**Comprobación opcional.** No es un paso previo para usar el servicio anterior.

Usa la aplicación actual y su entorno instalado en [preparar la demostración de criptografía](/es/cryptography/encryption#crypto-demo). Trabaja desde su raíz. No necesitas ejecutar primero `crypto:demo`; este comando de hashing es independiente. Conserva el `APP_KEY` actual que requieren otros servicios de la aplicación, aunque el hash de contraseña no lo utiliza.

Utiliza la política de hashing actual sin cambiar su driver ni costes para la demostración. El comando muestra las propiedades del servicio ya configurado; la salida concreta puede variar respecto a los valores ilustrativos.

Crea los directorios utilizados en esta guía si no existen:

```shell
uv run python -c "from pathlib import Path; [Path(p).mkdir(parents=True, exist_ok=True) for p in ('app/console/commands', 'app/services', 'tools')]"
```

Crea `app/console/commands/hash_demo.py` con este contenido completo. El directorio predeterminado de comandos se descubre automáticamente; conserva las rutas personalizadas si tu bootstrap las modifica.

```python
"""Demonstrate password hashing through the application container."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.console.base import BaseCommand
from orionis.hashing.contracts import IHashManager


class HashDemoCommand(BaseCommand):
    """Check a synthetic password without exposing the credential record."""

    signature: str = "hash:demo"
    description: str = "Check password hashing and temporary persistence."
    timestamps: bool = False

    async def handle(self, hashing: IHashManager) -> int:
        """Persist and check a synthetic credential through the injected manager.

        Parameters
        ----------
        hashing : IHashManager
            Configured application password hashing service.

        Returns
        -------
        int
            Return zero after completing the demonstration.
        """
        candidate = "demo-password-Only-2026"
        encoded = await hashing.make(candidate)
        another = await hashing.make(candidate)

        with TemporaryDirectory(prefix="orionis-hash-demo-") as directory:
            path = Path(directory) / "credential.json"
            path.write_text(json.dumps({"password": encoded}), encoding="utf-8")
            stored = json.loads(path.read_text(encoding="utf-8"))["password"]

            self.writeLine(f"driver={hashing.getDefaultDriver()}")
            self.writeLine(f"algorithm={hashing.getAlgorithm()}")
            self.writeLine(f"stored_verifies={await hashing.check(candidate, stored)}")
            self.writeLine(f"wrong_verifies={await hashing.check('wrong', stored)}")
            self.writeLine(f"different_salts={encoded != another}")
            self.writeLine(f"needs_rehash={hashing.needsRehash(stored)}")

        return 0
```

Ejecuta desde la raíz de la aplicación:

```shell
uv run orionis hash:demo
```

El resultado esperado con los valores anteriores es:

```text
driver=argon2
algorithm=argon2id
stored_verifies=True
wrong_verifies=False
different_salts=True
needs_rehash=False
```

El comando escribe únicamente el hash codificado en un registro JSON temporal, vuelve a leerlo, comprueba los candidatos correcto e incorrecto y elimina su directorio temporal al terminar. La contraseña es sintética, el hash no se imprime y no se crea ninguna cuenta ni sesión de acceso. El archivo ilustra qué se persiste; utiliza el repositorio real de cuentas para credenciales duraderas, no un JSON compartido de propósito general.

El proveedor predeterminado suministra el argumento `hashing` mediante su anotación `IHashManager`. Conserva ese import disponible en tiempo de ejecución. No necesitas registrar un hasher ni crear uno para cada petición. Ambos backends se incluyen mediante la dependencia habitual `pwdlib[argon2,bcrypt]` de Orionis.

<a id="usar-hashing-desde-un-controlador"></a>
<a id="validar-y-guardar-una-contraseña"></a>
