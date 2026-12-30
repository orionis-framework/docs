---
title: "JWT y renovación de acceso"
description: "Configura JWT opcional, selecciona el guard, emite acceso breve y rota o revoca familias de renovación con Orionis."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Un JWT de acceso es una credencial firmada que una aplicación cliente envía para identificarse ante una API. **La firma demuestra quién emitió la credencial; no concede por sí sola permisos para cualquier operación.** Orionis resuelve la cuenta actual y tú decides qué permisos o policies exige cada ruta.

Esta guía integra JWT en los controladores de tu aplicación existente en Orionis: emitir acceso desde una sesión ya autorizada, proteger una operación, renovar y revocar refresh. Reutiliza las claves y cuentas que ya administra el proyecto; su creación solo se muestra cuando falta esa capacidad o cuando eliges ejecutar la matriz opcional de demostración.

<a id="qué-vas-a-construir"></a>

## Qué integra el ejemplo

| Concepto | Significado en este ejemplo |
| --- | --- |
| Usuario o identidad | La cuenta elegible que resuelve el proveedor de identidades actual de la aplicación. |
| Rol | `docs_jwt_report_reader`: agrupa `reports.read` y `reports.export`. Vive en SQL, no en un claim de roles del JWT. |
| Permiso | Una capacidad de la cuenta. `tokens.create` permite emitir; `reports.read` permite leer. |
| Scope o ability | El límite de una credencial concreta. El JWT inicial solo incluye `reports.read`, aunque su dueño también pueda exportar. |
| Access token | JWT firmado, con vigencia predeterminada de 300 segundos. Se envía en `Authorization: Bearer ...`. |
| Refresh token | Secreto opaco de un solo uso. Se envía en el cuerpo de renovación; no es otro JWT ni un access token. |
| Familia | La cadena de renovaciones nacida de una emisión. Cada renovación sustituye el secreto anterior de esa familia. |

La autorización de un permiso exige **permiso actual del usuario Y scope del token**. Un rol facilita asignar permisos, pero no elimina esa segunda condición. En la [segunda parte: permisos, roles y policies con JWT](/es/authentication/jwt-authorization) comprobarás esa intersección con ejemplos que permiten o rechazan llamadas concretas.

**Revocar un refresh impide renovar su familia, pero no invalida inmediatamente los access JWT ya emitidos.** Estos pueden seguir utilizándose hasta su vencimiento más la tolerancia de reloj. La cuenta inactiva o los controles de autorización pueden impedir una llamada antes.

<a id="jwt-existing-application"></a>

## Integración en la aplicación actual

El recorrido principal está en los **controladores y las rutas de tu aplicación**. Reutiliza su login, identidades y administración de permisos. No necesitas crear tres usuarios ni ejecutar un seeder para incorporar las acciones siguientes.

| Componente actual | Qué debe estar disponible |
| --- | --- |
| Identidad y sesión WEB | Tu proveedor y modelo actuales, una cuenta elegible, su login y CSRF. La cuenta que emite necesita `tokens.create`. |
| Perfil JWT del emisor | Extra `jwt`, perfil habilitado, claves de confianza y almacenamiento de refresh. Si falta algo, consulta la [preparación opcional](#jwt-optional-setup) antes de invocar las acciones. |
| Autorización | Para leer, la cuenta necesita `reports.read` y el perfil debe permitir ese scope. Usa los permisos de tu aplicación; si cambias estos nombres de ejemplo, hazlo de forma coherente en emisión, middleware y segunda guía. |
| Archivos de rutas | Los archivos WEB y API ya registrados en tu bootstrap. Los nombres `routes/web.py` y `routes/api.py` que aparecen abajo son las ubicaciones habituales. |

Primero integra [el controlador](#jwt-controller) y [sus rutas](#jwt-route-integration). Si ya tienes un controlador de credenciales equivalente, incorpora las acciones allí y ajusta los imports y las referencias de rutas de ambas guías a su ubicación real. El contenedor de la aplicación inyecta `IJwtTokenService`; también puedes recibir ese contrato en un servicio de aplicación invocado por el controlador. La emisión debe seguir dentro de la petición WEB con sesión autorizada.

Las cuentas sintéticas y el cliente de consola aparecen al final como una [verificación opcional](#jwt-optional-data), separada de la integración real.

Este recorrido de emisión utiliza el login WEB que la aplicación ya ofrece. Una aplicación que solo verifica JWT puede utilizar directamente [el perfil de verificación](#jwt-verifier-profile) y las rutas API protegidas, sin añadir un emisor ni otro login.

<a id="emisión-renovación-y-cierre"></a>

<a id="jwt-controller"></a>

## Integrar emisión, renovación y revocación en el controlador

<a id="6-crear-el-controlador-jwt"></a>

### 1. Añadir las acciones a la aplicación actual

Añade el siguiente módulo en `app/http/controllers/jwt_controller.py` o integra sus acciones y colaboradores en tu controlador actual. El contenedor inyecta `IJwtTokenService`; no lo construyas manualmente. También valida `RefreshInput` antes de ejecutar las acciones que lo reciben.

```python title="app/http/controllers/jwt_controller.py"
from orionis.auth import JwtTokenPair
from orionis.auth.contracts import IJwtTokenService
from orionis.http import JSONResponse, Request, response
from orionis.http.base import BaseController
from orionis.schemas import Schema


class RefreshInput(Schema, forbid_unknown_fields=True):
    """Accept the opaque refresh proof from the request body."""

    refresh_token: str


def grant_response(pair: JwtTokenPair) -> JSONResponse:
    """Deliver committed credentials without allowing response caching.

    Parameters
    ----------
    pair : JwtTokenPair
        Committed credentials returned by the issuer service.

    Returns
    -------
    JSONResponse
        Explicitly selected secrets and public grant metadata.
    """
    return response.json(
        {
            "access_token": pair.access_token,
            "refresh_token": pair.refresh_token,
            **pair.toDict(),
        },
        headers={"Cache-Control": "no-store, private", "Pragma": "no-cache"},
    )


class JwtController(BaseController):
    """Issue access credentials and manage their refresh families."""

    async def csrf(self, request: Request) -> JSONResponse:
        """Return the current browser session's CSRF value.

        Parameters
        ----------
        request : Request
            WEB request prepared by session and CSRF middleware.

        Returns
        -------
        JSONResponse
            CSRF proof for subsequent same-origin WEB requests.
        """
        return response.json(
            {"csrf": request.csrfToken()},
            headers={"Cache-Control": "no-store, private"},
        )

    async def issue(self, tokens: IJwtTokenService) -> JSONResponse:
        """Issue a read grant for an authorized browser session.

        Parameters
        ----------
        tokens : IJwtTokenService
            JWT service supplied by the container.

        Returns
        -------
        JSONResponse
            Committed access and refresh credentials restricted to report reading.
        """
        return grant_response(await tokens.issue(abilities=("reports.read",)))

    async def refresh(
        self,
        payload: RefreshInput,
        tokens: IJwtTokenService,
    ) -> JSONResponse:
        """Rotate the supplied refresh proof exactly once.

        Parameters
        ----------
        payload : RefreshInput
            Validated body containing the refresh proof.
        tokens : IJwtTokenService
            JWT service supplied by the container.

        Returns
        -------
        JSONResponse
            Committed successor credentials.
        """
        return grant_response(await tokens.refresh(payload.refresh_token))

    async def revoke(
        self,
        payload: RefreshInput,
        tokens: IJwtTokenService,
    ) -> JSONResponse:
        """Revoke renewal for the proven refresh family.

        Parameters
        ----------
        payload : RefreshInput
            Body containing a current or consumed refresh proof.
        tokens : IJwtTokenService
            JWT service supplied by the container.

        Returns
        -------
        JSONResponse
            Uniform receipt independent of prior family state.
        """
        await tokens.revokeFamily(payload.refresh_token)
        return response.json(
            {"message": "Refresh grant revoked."},
            headers={"Cache-Control": "no-store, private", "Pragma": "no-cache"},
        )
```

Estas acciones tienen responsabilidades diferentes:

- `csrf` devuelve el token de la sesión WEB para el cliente de prueba; no emite un JWT ni autentica una cuenta.
- `issue` pide **solo** `reports.read`. El servicio exige sesión, identidad elegible y `tokens.create`. No acepta una contraseña, un JWT anterior ni claims arbitrarios como autorización para emitir.
- `refresh` recibe la prueba opaca y entrega dos secretos nuevos cuando la transacción confirma. El anterior ya no puede reutilizarse.
- `revoke` impide nuevas renovaciones de la familia demostrada por el secreto. Su respuesta uniforme no revela si ya estaba revocada.

`JwtTokenPair.toDict()` y `repr()` omiten ambos secretos; devolver el objeto directamente como JSON es rechazado por el serializador. Por eso `grant_response` selecciona expresamente `access_token` y `refresh_token`. Los campos `expires_at` y `refresh_expires_at` son instantes en segundos Unix, no duraciones.

<a id="selección-del-guard-y-autorización"></a>

<a id="jwt-route-integration"></a>

## Proteger las rutas de la API existente

<a id="7-proteger-el-endpoint-de-informes-y-registrar-rutas"></a>

### 2. Comprobar permisos y registrar los endpoints

Crea `app/http/controllers/jwt_reports.py`. La clase declara el permiso requerido y la función devuelve los datos solo después de superar los middleware.

```python title="app/http/controllers/jwt_reports.py"
from typing import ClassVar
from orionis.auth.middleware import RequirePermissionMiddleware
from orionis.http import JSONResponse, response


class CanReadReports(RequirePermissionMiddleware):
    """Require report reading within the identity and credential limits."""

    permissions: ClassVar[tuple[str, ...]] = ("reports.read",)


async def reports() -> JSONResponse:
    """Return reports after the route's authorization checks succeed.

    Returns
    -------
    JSONResponse
        Sample business data allowed by the route's permission gate.
    """
    return response.json({"reports": ["Monthly report"]})
```

Añade este bloque a `routes/web.py`, manteniendo su login y resto de rutas:

```python
from app.http.controllers.jwt_controller import JwtController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route


Route.get("/jwt/csrf", [JwtController, "csrf"])
Route.post("/jwt/issue", [JwtController, "issue"]).middleware(
    AuthenticateSessionMiddleware,
)
```

`/jwt/csrf` admite invitados para iniciar la prueba, pero conserva sesión y CSRF: **no lleva `.public()`**. El POST de emisión exige sesión y la prueba CSRF. Este endpoint de lectura de CSRF debe permanecer bajo la política de origen de la aplicación; no lo expongas mediante un CORS permisivo a sitios ajenos.

Añade lo siguiente a `routes/api.py`, sin sustituir rutas ajenas:

```python
from app.http.controllers.jwt_controller import JwtController
from app.http.controllers.jwt_reports import CanReadReports, reports
from orionis.auth.middleware import AuthenticateJwtMiddleware
from orionis.support.facades import Route


Route.get("/jwt/reports", reports).authGuard("jwt").middleware(
    AuthenticateJwtMiddleware,
    CanReadReports,
)
Route.post("/jwt/refresh", [JwtController, "refresh"]).public()
Route.post("/jwt/revoke", [JwtController, "revoke"]).public()
```

En `/jwt/reports` ocurren tres comprobaciones distintas, en este orden:

1. `.authGuard("jwt")` hace que el kernel seleccione el resolver JWT antes de leer la credencial; no prueba PAT si falla.
2. `AuthenticateJwtMiddleware` exige una identidad autenticada por ese guard.
3. `CanReadReports` exige que la cuenta tenga `reports.read` **y** que el scope de este token lo permita. Una firma válida no evita este control.

En renovación y revocación, `.public()` omite el perfil automático de identidad. La prueba del cuerpo acredita la posesión de la familia; no hace falta un access JWT vigente. Esos endpoints no llevan `.authGuard("jwt")` ni `AuthenticateJwtMiddleware`. No añadas una cabecera Authorization al renovar o revocar. `.public()` no elimina los middleware que hayas añadido explícitamente.

<a id="instalación-y-configuración"></a>

<a id="jwt-optional-setup"></a>

## Preparar JWT solo si falta en el proyecto

Estos apartados completan capacidades ausentes en la aplicación que ya estás usando. Si el emisor está configurado y operativo, conserva su perfil y sus claves y omite esta preparación.

<a id="1-crear-una-aplicación-preparada-para-el-tutorial"></a>

### Comprobar la capacidad JWT actual

Usa la aplicación, el proveedor de identidades y el login WEB existentes. Conserva la versión instalada de Orionis y su restricción de dependencia. Si falta JWT, añade `jwt` a los extras de esa dependencia `orionis` sin sustituir su restricción de versión y resuelve el lockfile con el flujo habitual del proyecto. Esto habilita PyJWT, pero no activa automáticamente la configuración JWT. Conserva el modelo, la conexión SQL, `APP_KEY`, rutas y política de sesión/cookies actuales. La emisión nativa requiere una sesión autorizada; reutiliza el login y CSRF existentes.

<a id="2-generar-claves-de-firma-fuera-del-proyecto"></a>

### Aprovisionar claves únicamente si faltan

Si tu emisor ya dispone de claves confiables, conserva sus rutas y omite este apartado. Si no dispone de ellas, añade el siguiente comando a la aplicación actual en `app/console/commands/docs_generate_jwt_keys_command.py`. El script usa `cryptography`, que instala Orionis, crea una carpeta nueva y no sobrescribe claves existentes. Imprime únicamente las rutas.

```python title="app/console/commands/docs_generate_jwt_keys_command.py"
"""Generate a dedicated RSA key pair outside the application directory."""

import os
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from types import SimpleNamespace
from typing import ClassVar
from orionis.console import Argument
from asyncio import to_thread


def main(options: SimpleNamespace) -> None:
    """Create a new private directory and provision its RSA PEM files.

    Parameters
    ----------
    options : SimpleNamespace
        Values parsed by the native application command.

    Returns
    -------
    None
        Write the key pair and print file paths without exposing key contents.

    Raises
    ------
    ValueError
        If the destination is inside the application directory.
    FileExistsError
        If the destination already exists.
    """
    directory = options.directory.expanduser().resolve()
    application = options.application.resolve()
    if directory.is_relative_to(application):
        message = "Choose a key directory outside the application."
        raise ValueError(message)
    directory.mkdir(parents=True, mode=0o700, exist_ok=False)
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    private_path = directory / "private.pem"
    descriptor = os.open(private_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            ),
        )
    public_path = directory / "public.pem"
    public_path.write_bytes(
        key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ),
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"Public PEM: {public_path.as_posix()}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"Private PEM: {private_path.as_posix()}")  # noqa: T201


class DocsGenerateJwtKeysCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:generate-jwt-keys"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="directory", type_=Path, required=True),
    ]

    async def handle(self, app: IApplication) -> int:
        """Run the example inside the current application runtime.

        Parameters
        ----------
        app : IApplication
            Current application supplying its resolved root directory.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        options = SimpleNamespace(
            directory=self.getArgument("directory"),
            application=app.basePath,
        )
        await to_thread(main, options)
        return 0
```

La comprobación usa `basePath` de la aplicación actual, incluso con rutas de comandos personalizadas; rechaza cualquier destino dentro de esa raíz antes de crear archivos.

En PowerShell:

```powershell
uv run orionis docs:generate-jwt-keys "$env:USERPROFILE/.orionis-secrets/jwt-demo/key-2026"
```

En Linux o macOS:

```bash
uv run orionis docs:generate-jwt-keys "$HOME/.orionis-secrets/jwt-demo/key-2026"
```

Guarda las dos rutas impresas para el siguiente paso. La clave privada firma; la pública verifica. RSA debe tener al menos 3072 bits. `APP_KEY` se conserva para los servicios que ya la utilizan y no sirve como clave JWT. La privada es un PEM sin contraseña: limita su lectura al usuario o servicio emisor. El script aplica modos privados en POSIX; en Windows revisa la pestaña Seguridad de la carpeta y sus permisos NTFS. No copies las claves dentro del repositorio.

<a id="3-completar-el-archivo-env"></a>

### Revisar las opciones JWT necesarias

Añade solo las opciones JWT que falten en el entorno actual, conservando las ya configuradas. Sustituye **ambas rutas PEM** por las impresas por el script; en Windows utiliza barras `/` dentro del JSON. Adapta los identificadores y el catálogo de scopes al perfil de confianza actual.

Estas opciones solo deben añadirse o cambiarse si JWT aún no está habilitado o si tu proceso de despliegue requiere modificar su perfil. Un emisor ya operativo conserva sus valores. Integra cada opción necesaria en el entorno actual; no sustituyas el archivo ni cambies la base predeterminada, las sesiones o la política de autenticación para reproducir una muestra.

```dotenv
AUTH_JWT_ENABLED=true
AUTH_JWT_ISSUER=https://auth.example.invalid
AUTH_JWT_AUDIENCE=https://api.example.invalid
AUTH_JWT_CLIENT_ID=first-party-client
AUTH_JWT_ALGORITHM=PS256
AUTH_JWT_PUBLIC_KEYS='{"key-2026":"C:/Users/your-user/.orionis-secrets/jwt-demo/key-2026/public.pem"}'
AUTH_JWT_PRIVATE_KEY=C:/Users/your-user/.orionis-secrets/jwt-demo/key-2026/private.pem
AUTH_JWT_ACTIVE_KID=key-2026
AUTH_JWT_ALLOWED_SCOPES='["reports.read","reports.export","update"]'
```

En Linux/macOS, reemplaza esas rutas por sus equivalentes absolutas, como `/home/your-user/.orionis-secrets/jwt-demo/key-2026/public.pem`. `issuer`, `audience` y `client_id` son identificadores exactos del perfil: estas URL de ejemplo no provocan llamadas de red ni crean servidores adicionales. `key-2026` identifica una pública de confianza; debe coincidir con `active_kid` y con la privada correspondiente.

Conserva las sesiones, cookies y conexión SQL actuales; utiliza el origen HTTPS existente cuando la política de cookies lo requiera.

`allowed_scopes` es el **catálogo del servidor**, no una asignación de permisos al usuario ni la lista automáticamente concedida a cada token. La emisión seleccionará un subconjunto explícito. Conserva el guard API actual; las rutas JWT del ejemplo seleccionan su guard individualmente.

El archivo `config/auth.py` es opcional. Si existe, revisa que su campo `jwt` utilice estas variables como muestra [Configuración y guards](/es/authentication/configuration-and-guards); un valor explícito fijo no se sustituye mágicamente desde `.env`. Reinicia los procesos tras cambiar configuración o claves.

<a id="almacenamiento-del-emisor"></a>

### Revisar el almacenamiento del emisor

<a id="4-crear-las-tablas"></a>

#### Preparar únicamente las tablas ausentes

```bash
uv run orionis auth:migrate
```

Conserva el proveedor, el modelo y el almacenamiento de identidades actuales. Si faltan tablas de autenticación o refresh del emisor, revisa y ejecuta `auth:migrate` según el proceso de despliegue del proyecto: prepara cinco tablas de autorización, PAT, recuperación y, al estar habilitado este emisor con privada, `jwt_refresh_families` y `jwt_refresh_tokens`. Usa sus conexiones de autenticación y JWT configuradas. Si ese almacenamiento ya está preparado, no necesitas ejecutar el comando. Crea tablas ausentes; no actualiza estructuras previas ni crea cuentas. Una estructura incompatible requiere una migración de actualización específica, no reconstruir la base ni aplicar indiscriminadamente todas las migraciones del negocio.

No hay tabla de access JWT. Las familias guardan propietario, perfil, límites y estado; el historial conserva digests SHA-256 de los secretos y sus consumos. La comprobación de acceso no consulta esas tablas, aunque sí carga la identidad y, cuando lo solicitas, su autorización actual.

<a id="jwt-optional-data"></a>

## Verificación opcional con cuentas de ejemplo

La integración anterior funciona con las identidades y permisos que ya gestiona tu aplicación. Este apartado es **opcional**: prepara tres identidades para reproducir exactamente las respuestas 200/401/403 que muestran los clientes de comprobación. No es un paso de instalación ni sustituye tu administración de usuarios.

Úsalo solo si la aplicación actual ya está conectada a una base local de pruebas apropiada y los nombres están libres. Conserva su conexión y revisa los seeders pendientes antes de ejecutar nada; si vas a probar con cuentas propias, omite el seeder y adapta el cliente a esas cuentas y sus permisos.

<a id="5-crear-cuentas-rol-y-permisos"></a>

### Preparar datos sintéticos para esta matriz

Añade al `.env` una contraseña **elegida por ti**, de al menos 12 caracteres, para las tres cuentas locales. Por ejemplo, el valor siguiente indica lo que debes reemplazar, no una contraseña publicada para producción:

```dotenv
JWT_DEMO_PASSWORD="str:replace-with-your-own-local-password"
```

`str:` indica a `Env` que conserve el valor como texto y se elimina al leerlo; no forma parte de la contraseña. En el login o en el prompt del cliente introduce tu contraseña sin ese prefijo ni las comillas del archivo dotenv.

`JWT_DEMO_PASSWORD` es una variable que leerá nuestro seeder; no es una opción del core. Crea `database/seeders/s20261215000010_jwt_demo.py`:

```python title="database/seeders/s20261215000010_jwt_demo.py"
from app.models.user import User
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.database.seeders.seeder import Seeder
from orionis.environment import Env
from orionis.support.facades import DB, DateTime, Hash

MIN_DEMO_LENGTH = 12
DEMO_PLACEHOLDER = "replace-with-your-own-local-password"


class JwtDemoSeeder(Seeder):
    """Prepare local accounts with distinct authorization grants."""

    def __init__(self, registrar: PermissionRegistrar) -> None:
        """Store the injected permission registrar.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing persisted roles and permissions.

        Returns
        -------
        None
            Store the collaborator used by the seeder.
        """
        self.registrar = registrar

    async def run(self) -> None:
        """Create demo accounts and assign their initial grants.

        Returns
        -------
        None
            Persist local users, a role, and their permission assignments.

        Raises
        ------
        ValueError
            If the password is invalid or a reserved account or role already exists.
        """
        password = Env.get("JWT_DEMO_PASSWORD")
        if (
            not isinstance(password, str)
            or len(password) < MIN_DEMO_LENGTH
            or password == DEMO_PLACEHOLDER
        ):
            message = "Set JWT_DEMO_PASSWORD to at least 12 characters."
            raise ValueError(message)
        accounts = (
            ("JWT Reader", "jwt.reader@example.com"),
            ("JWT Direct", "jwt.direct@example.com"),
            ("JWT Without Reports", "jwt.no-reports@example.com"),
        )
        role = "docs_jwt_report_reader"
        if await DB.table("roles").where("name", role).exists():
            message = "Choose an unused JWT demonstration role name."
            raise ValueError(message)
        for _, email in accounts:
            if await User.where("email", email).exists():
                message = "Choose unused JWT demonstration email addresses."
                raise ValueError(message)
        now = DateTime.now()
        await DB.table("roles").insert(
            {
                "name": role,
                "created_at": now,
                "updated_at": now,
            },
        )
        await self.registrar.grantToRole(role, "reports.read", "reports.export")
        for name, email in accounts:
            user = await User.create(
                {
                    "name": name,
                    "email": email,
                    "password": await Hash.make(password),
                    "active": True,
                },
            )
            if user.id is None:
                message = "The demonstration account was not persisted."
                raise RuntimeError(message)
            await self.registrar.givePermissionTo(user, "tokens.create")
            if email == "jwt.reader@example.com":
                await self.registrar.assignRole(user, role)
            elif email == "jwt.direct@example.com":
                await self.registrar.givePermissionTo(user, "reports.read")
```

Ejecuta este seeder mediante `uv run orionis seed` sobre la conexión de identidades/autorización, después de revisar los archivos pendientes. `SeederRunner` aporta su transacción; un error revierte el trabajo SQL de este seeder. El INSERT del rol es deliberadamente estricto: su restricción UNIQUE rechaza una colisión posterior a la comprobación en lugar de añadir permisos a un rol creado por otro proceso. No se adoptan cuentas de negocio ni membresías ajenas.


```bash
uv run orionis seed
```

El seeder prepara este estado; las tres cuentas usan la contraseña que elegiste y se crean activas únicamente para esta demostración local:

| Cuenta | Rol | Permisos para informes | Permiso adicional |
| --- | --- | --- | --- |
| `jwt.reader@example.com` | `docs_jwt_report_reader` | `reports.read`, `reports.export`, heredados del rol. | `tokens.create`, directo. |
| `jwt.direct@example.com` | Ninguno | `reports.read`, directo. | `tokens.create`, directo. |
| `jwt.no-reports@example.com` | Ninguno | Ninguno. | `tokens.create`, directo. |

`grantToRole`, `givePermissionTo` y `assignRole` crean los nombres que falten y persisten sus relaciones. El rol no se asigna por llamarse “reader” ni por aparecer en un JWT: lo asigna explícitamente `assignRole`. Hashear con `Hash.make()` es obligatorio; guardar una contraseña no la hashea automáticamente.

`seed` ejecuta **todos los seeders pendientes**, incluido el de la plantilla, y registra los aplicados. El ejemplo rechaza correos o el rol reservado ya existentes antes de conceder privilegios; no adopta cuentas ni roles ajenos. Usa estas cuentas nuevas en una base local; no ejecutes el seeder de demostración en producción. Cambiar un archivo ya aplicado no hace que `seed` lo repita.

<a id="probar-el-recorrido-completo"></a>

<a id="jwt-optional-client"></a>

### Ejecutar el cliente de comprobación opcional

<a id="8-ejecutar-un-cliente-sin-dependencias-adicionales"></a>

#### Reutilizar el servidor y el login actuales

Utiliza **el servidor que ya está ejecutando tu aplicación** y su origen actual. Ajusta `BASE_URL` del cliente al esquema, host y puerto que utilizas; `http://127.0.0.1:8000` es solo el valor de ejemplo. El helper `login()` muestra el flujo convencional `/login` → `/home`: adapta la URL, los campos y la comprobación de redirección a tu login real si difieren. No necesitas crear otro login ni levantar un segundo servidor. La sesión del navegador y la del cliente de comprobación son independientes.

Para verificar todos los pasos desde otra terminal, crea `app/console/commands/docs_try_jwt_command.py`. Este cliente usa solo la biblioteca estándar de Python, solicita la contraseña sin mostrarla y conserva cookies y credenciales únicamente en memoria. El cliente WEB conserva cookies; el cliente API no usa esas cookies y envía Bearer solo a los endpoints de acceso.

```python title="app/console/commands/docs_try_jwt_command.py"
"""Exercise the local JWT tutorial without printing or persisting credentials."""

from http import HTTPStatus

from getpass import getpass
from http.cookiejar import CookieJar
import json
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, OpenerDirector, Request, build_opener
from orionis.console.base import BaseCommand
from types import SimpleNamespace
from typing import ClassVar
from orionis.console import Argument
from asyncio import to_thread

INVALID_CREDENTIAL = "not-a-jwt"


BASE_URL = "http://127.0.0.1:8000"


# Keep explicit HTTP fields and the keyword signature reused by the next guide.
def send_json(  # noqa: PLR0913
    client: OpenerDirector,
    path: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    access_token: str | None = None,
    csrf: str | None = None,
) -> tuple[int, dict[str, Any]]:
    """Send one local request and decode its JSON response.

    Parameters
    ----------
    client : OpenerDirector
        HTTP client with or without a browser cookie jar.
    path : str
        Path below the local application URL.
    method : str, optional
        HTTP method to send.
    payload : dict[str, Any] or None, optional
        JSON body, including a refresh proof when required.
    access_token : str or None, optional
        Access credential for an API Authorization header.
    csrf : str or None, optional
        Current session proof for a WEB POST.

    Returns
    -------
    tuple[int, dict[str, Any]]
        HTTP status and decoded response, including expected error responses.
    """
    headers = {"Accept": "application/json"}
    if access_token is not None:
        headers["Authorization"] = "Bearer " + access_token
    if csrf is not None:
        headers["X-CSRF-Token"] = csrf
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    # Open only requests below the configured fixed HTTP(S) application origin.
    request = Request(BASE_URL + path, data=data, headers=headers, method=method)  # noqa: S310
    try:
        result = client.open(request, timeout=15)
    except HTTPError as error:
        result = error
    with result:
        return result.status, json.loads(result.read())


def login(email: str) -> OpenerDirector:
    """Authenticate a local demo account and retain its session cookies.

    Parameters
    ----------
    email : str
        Email of a demo account prepared by JwtDemoSeeder.

    Returns
    -------
    OpenerDirector
        Browser-style client holding the authenticated session.

    Raises
    ------
    RuntimeError
        If the login does not reach the existing HTTP application's home page.
    """
    web = build_opener(HTTPCookieProcessor(CookieJar()))
    _, initial = send_json(web, "/jwt/csrf")
    data = urlencode(
        {
            "email": email,
            "password": getpass("Demo password: "),
            "_csrf": initial["csrf"],
        },
    ).encode("utf-8")
    # Open only requests below the configured fixed HTTP(S) application origin.
    request = Request(  # noqa: S310
        BASE_URL + "/login",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with web.open(request, timeout=15) as result:
        if not result.geturl().endswith("/home"):
            message = "Login failed; check the seeded account and password."
            raise RuntimeError(message)
    return web


def main(options: SimpleNamespace) -> None:
    """Run issuance, report access, renewal and family revocation.

    Parameters
    ----------
    options : SimpleNamespace
        Values parsed by the native application command.

    Returns
    -------
    None
        Print HTTP results while keeping all credentials only in memory.
    """
    web = login(options.email)
    _, fresh = send_json(web, "/jwt/csrf")
    status, pair = send_json(web, "/jwt/issue", method="POST", csrf=fresh["csrf"])
    if status != HTTPStatus.OK:
        message = f"Issuance failed with HTTP {status}."
        raise RuntimeError(message)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Issue:", status, "scope:", pair["scope"])  # noqa: T201
    api = build_opener()
    status, _ = send_json(api, "/jwt/reports", access_token=pair["access_token"])
    # Print only synthetic demonstration results through the CLI output stream.
    print("Read reports:", status)  # noqa: T201
    status, _ = send_json(api, "/jwt/reports")
    # Print only synthetic demonstration results through the CLI output stream.
    print("Without access:", status)  # noqa: T201
    status, _ = send_json(api, "/jwt/reports", access_token=INVALID_CREDENTIAL)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Invalid access:", status)  # noqa: T201
    status, successor = send_json(
        api,
        "/jwt/refresh",
        method="POST",
        payload={"refresh_token": pair["refresh_token"]},
    )
    if status != HTTPStatus.OK:
        message = f"Renewal failed with HTTP {status}."
        raise RuntimeError(message)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Refresh:", status)  # noqa: T201
    status, _ = send_json(
        api,
        "/jwt/revoke",
        method="POST",
        payload={"refresh_token": successor["refresh_token"]},
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print("Revoke refresh:", status)  # noqa: T201
    status, _ = send_json(
        api,
        "/jwt/refresh",
        method="POST",
        payload={"refresh_token": successor["refresh_token"]},
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print("Renew revoked family:", status)  # noqa: T201
    status, _ = send_json(api, "/jwt/reports", access_token=successor["access_token"])
    # Print only synthetic demonstration results through the CLI output stream.
    print("Access after refresh revocation:", status)  # noqa: T201


class DocsTryJwtCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-jwt"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="--email", default="jwt.reader@example.com"),
    ]

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        options = SimpleNamespace(email=self.getArgument("email"))
        await to_thread(main, options)
        return 0
```

```bash
uv run orionis docs:try-jwt
```

Introduce la contraseña de `JWT_DEMO_PASSWORD`. El script obtiene CSRF, hace el POST de login, sigue el redirect a `/home` y **obtiene un CSRF nuevo**: el anterior deja de ser válido al iniciar sesión. Luego emite el par y realiza las llamadas API. No imprime ninguno de los dos secretos.

Con la cuenta lectora, y ejecutándolo antes de que venza el acceso, la salida esperada es:

```text
Issue: 200 scope: reports.read
Read reports: 200
Without access: 401
Invalid access: 401
Refresh: 200
Revoke refresh: 200
Renew revoked family: 400
Access after refresh revocation: 200
```

También puedes repetir con `--email jwt.direct@example.com`: leerá informes aunque no tenga el rol, porque tiene el permiso directo. Con `--email jwt.no-reports@example.com`, la emisión sigue permitida, pero ambas llamadas válidas a informes dan **403**: incluir un scope no crea el permiso que falta.

Continúa con [permisos, roles y policies con JWT](/es/authentication/jwt-authorization) para inspeccionar estas decisiones, bloquear una exportación fuera de scope y autorizar un recurso propio. No uses los nombres de rol del ejemplo como privilegios especiales del framework.

### Si un paso no produce el resultado esperado

| Resultado | Comprobación concreta |
| --- | --- |
| Fallo de arranque por claves | Revisa las rutas absolutas, el JSON de `public_keys`, la correspondencia de `active_kid` y que ambas claves RSA coincidan y tengan al menos 3072 bits. |
| No se crea la cuenta | Revisa la salida de `seed`, la contraseña propia de al menos 12 caracteres y la conexión de identidades y autorización configurada. Un seeder ya aplicado no se repite al editarlo. |
| Login vuelve a `/login` | La cuenta, su contraseña o su estado no permiten acceso; no se obtuvo una sesión autenticada. |
| 419 en login o emisión | Falta la cookie o el CSRF no corresponde a la sesión. En HTTP local una cookie Secure no se reenvía; en HTTPS de producción conserva Secure y revisa el origen/proxy. Obtén el CSRF posterior al login. |
| 403 al emitir | Falta `tokens.create` o no estás usando una sesión WEB autorizada. Un JWT válido no autoriza emitir otro. |
| 401 en informes | Falta Bearer, no es un JWT válido de este perfil, expiró o la cuenta dejó de ser elegible. |
| 403 en informes | Falta el permiso de la cuenta o el scope de la credencial. La cuenta sin informes devuelve este resultado de forma intencionada. |
| 400 al renovar | El secreto es desconocido, consumido, vencido o de una familia revocada. Reautentica; no reintentes automáticamente con un secreto ya usado. |
| 422 en renovación/revocación | El cuerpo no satisface `RefreshInput`: envía solo `{"refresh_token":"..."}` como JSON, con un string. |

No compartas respuestas de emisión ni capturas con secretos al pedir soporte. El cliente de prueba muestra estados y scopes sin imprimir las credenciales.

## Rotación y cambios de cuenta

La emisión y la rotación requieren su propia transacción en la conexión JWT.
Una transacción exterior podría revertir la revocación por reutilización o
deshacer la persistencia de una credencial ya entregada. La llamada rechaza
esa situación antes de consumir el secreto.

La rotación reclama el registro vigente con una actualización condicional.
Firma el nuevo acceso y entrega las credenciales cuando la transacción ha
confirmado. **Detectar un secreto consumido revoca la familia antes de lanzar
`JwtRefreshException`.** Dos renovaciones simultáneas pueden producir un único
sucesor, cuya renovación también se pierde cuando se detecta la reutilización.
El acceso ya emitido sigue sujeto a su vencimiento normal. Serializa las renovaciones en el cliente: no existe período de gracia ni recuperación del secreto en texto plano. Si se pierde la respuesta o el resultado del commit es incierto, no reintentes ciegamente con el secreto anterior; autentica de nuevo al cliente.

La renovación puede reducir los scopes si cambia el catálogo. El plazo absoluto
y el historial consumido se conservan. El broker nativo de restablecimiento
revoca las familias del perfil en la misma transacción que cambia la contraseña.
La renovación comprueba la huella del hash actual y la elegibilidad del usuario.
Los cambios directos de estado de la cuenta deben revocar sus concesiones desde un servicio autorizado. Revocar las familias actuales no impide una emisión nueva autorizada que ocurra concurrentemente y tampoco cierra sesiones, credenciales «recordarme» ni PAT.

`Auth.createToken()` y `Auth.revokeCurrentToken()` corresponden a PAT.
`revokeCurrentToken()` lanza `AuthException` al invocarse con una credencial JWT.
`Auth.logout()` cierra la sesión web.

### Administrar familias desde servicios de confianza

Los ejemplos anteriores usan tres métodos de `IJwtTokenService`. Este es el contrato completo; se inyecta igual que en `JwtController` y sus operaciones se esperan con `await`:

| Método | Requisito y resultado |
| --- | --- |
| `issue(*, abilities)` | Exige sesión elegible y `tokens.create`; emite una familia nueva con scopes explícitos del catálogo. |
| `refresh(refresh_token)` | Exige el secreto opaco vigente; lo consume y devuelve el par sucesor. No requiere un access vigente. |
| `revokeFamily(refresh_token)` | Revoca la renovación de la familia acreditada por un secreto actual o consumido. Repetir el cierre es idempotente. |
| `revokeAllFor(identity)` | Exige sesión; permite revocar las familias actuales propias y exige `tokens.manage` para las de otra identidad. Actúa en el perfil configurado y devuelve la cantidad revocada. |
| `purgeExpired(*, limit=100)` | Elimina familias que alcanzaron su plazo absoluto y su historial; devuelve cuántas retiró. El límite admite de 1 a 1.000. Úsalo como mantenimiento desde código de confianza. |

No publiques un endpoint que acepte un usuario arbitrario y llame a estas operaciones sin las comprobaciones correspondientes. Cerrar la sesión no invoca automáticamente `revokeAllFor()` y purgar datos vencidos no invalida accesos todavía vigentes.

<a id="jwt-verifier-profile"></a>

Un despliegue que **solo verifica accesos** puede conservar `AUTH_JWT_ENABLED=true`, los mismos identificadores de confianza y las claves públicas, y omitir `AUTH_JWT_PRIVATE_KEY` y `AUTH_JWT_ACTIVE_KID`. No firma ni renueva: esas operaciones requieren el emisor con privada. `auth:migrate` no crea las tablas JWT en el verificador; este sigue necesitando su proveedor de identidad y el almacenamiento de autorización que utilice la aplicación.

Usa métodos de servicio distintos para la revocación autorizada de una cuenta y la limpieza programada. El contenedor inyecta el servicio JWT.

```python
async def revoke_sessions(jwt_service, owner):
    affected = await jwt_service.revokeAllFor(owner)
    return owner.getAuthIdentifier(), affected

async def clean_expired(jwt_service):
    return await jwt_service.purgeExpired(limit=50)
```

## Verificación y operación

El perfil exige exactamente `iss`, `aud`, `sub`, `ori_type`, `iat`, `nbf`,
`exp`, `jti`, `sid`, `client_id` y `scope`. El proveedor debe poder resolver
`sub` como la representación textual de `getAuthIdentifier()`. El identificador
del propietario de autorización puede ser diferente. `ori_type` se compara con
el tipo de autorización devuelto por la identidad y nunca sirve para importar una clase. Elige un tipo estable si el
modelo puede cambiar de módulo.

Usa un identificador de cuenta estable como `sub` y nunca lo reasignes a
otra cuenta, incluso después de eliminar la original. Si el proveedor
reutiliza un correo o nombre de usuario como `sub`, un JWT de acceso aún
vigente podría autenticar a la nueva cuenta del mismo tipo de autorización.
Un identificador único y permanente mantiene el vínculo con el titular original.

La cabecera solo admite `alg`, `typ` y `kid`. El tipo debe ser `at+jwt` o
`application/at+jwt`. El códec rechaza miembros JSON duplicados, base64url no
canónico, tipos incorrectos, extensiones desconocidas, vencimiento ausente y
claves no provisionadas. Exige `nbf == iat`, limita la vida con `access_ttl` y
comprueba `exp` con el reloj de Orionis y la tolerancia configurada. Los límites
son 8.192 bytes para el JWT compacto, 1.024 para la cabecera decodificada y
4.096 para el payload decodificado.

El manejador de excepciones predeterminado convierte estas excepciones públicas de `orionis.auth` en respuestas HTTP. Al probar un error, comprueba el estado y `WWW-Authenticate` sin registrar las credenciales recibidas.

| Excepción | Causa | HTTP | `WWW-Authenticate` |
| --- | --- | --- | --- |
| `AuthenticationException` | Falta el JWT requerido por el guard JWT. | 401 | `Bearer` |
| `JwtAuthenticationException` | Token de acceso inválido. | 401 | `Bearer error="invalid_token"` |
| `JwtRequestException` | Petición Bearer ambigua, por ejemplo con cabeceras de autorización duplicadas. | 400 | `Bearer error="invalid_request"` |
| `JwtRefreshException` | Credencial de renovación inválida, vencida, revocada o reutilizada. | 400 | Ninguna |
| `AuthorizationException` | La identidad autenticada carece de permiso. | 403 | Ninguna |
| `JwtStorageException` | El almacenamiento de estado JWT no está disponible temporalmente. | 503 | Ninguna |

Los errores JWT nativos se entregan en JSON y con `Cache-Control: no-store, private`.
Conserva estas propiedades si personalizas el manejador de excepciones.
Los campos ausentes, de tipo incorrecto o adicionales de `RefreshInput` producen 422 de validación antes de llamar al servicio. Configura hosts y proxies confiables, cuotas compartidas y TLS en el despliegue; el limitador HTTP global está deshabilitado por defecto. JWT está firmado, no cifrado, y una credencial Bearer puede reutilizarse mientras siga vigente. No registres secretos ni datos locales sensibles de excepciones.

Para rotar claves, distribuye la nueva pública antes de empezar a firmar con
ella. Conserva la anterior hasta el vencimiento del último JWT asociado más
la tolerancia. Si una clave se compromete, retira la confianza en todos los
procesos. El perfil utiliza claves provisionadas localmente y carece de
descubrimiento JWKS remoto y de recarga automática de claves. Reinicia los workers para aplicar los cambios. No reutilices IDs ni claves de firma entre algoritmos o entornos.

La autenticación cubre una petición HTTP. WebSockets, Realtime y streams de larga
duración necesitan revalidación o un límite de vida propio. Evita transportar
un bearer en jobs. Un servicio que omite la comprobación de la identidad y de
la autorización actuales ofrece garantías distintas.

[Buenas prácticas JWT](https://www.rfc-editor.org/rfc/rfc8725.html) ·
[Perfil de acceso](https://www.rfc-editor.org/rfc/rfc9068.html) ·
[Protección de refresh tokens](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14)

Continúa con [configuración y guards](/es/authentication/configuration-and-guards),
[autorización](/es/authentication/jwt-authorization) y [middleware de acceso](/es/authentication/middleware).

### Todas las opciones JWT

| Campo de `auth.jwt` | Variable de entorno | Valor predeterminado | Significado |
| --- | --- | --- | --- |
| `enabled` | `AUTH_JWT_ENABLED` | `false` | Habilita el perfil JWT. El guard de la API se selecciona por separado. |
| `issuer` | `AUTH_JWT_ISSUER` | `""` | Emisor exacto aceptado en `iss`. |
| `audience` | `AUTH_JWT_AUDIENCE` | `""` | Audiencia exacta aceptada en `aud`. |
| `client_id` | `AUTH_JWT_CLIENT_ID` | `""` | Identificador exacto del cliente propio. |
| `algorithm` | `AUTH_JWT_ALGORITHM` | `PS256` | Fija un algoritmo para el perfil, `PS256` o `RS256`. |
| `public_keys` | `AUTH_JWT_PUBLIC_KEYS` | `{}` | Asocia cada ID de clave ASCII de confianza con la ruta absoluta de su PEM público. |
| `private_key` | `AUTH_JWT_PRIVATE_KEY` | `null` | Indica la ruta absoluta del PEM privado en el emisor. |
| `active_kid` | `AUTH_JWT_ACTIVE_KID` | `null` | Selecciona el ID de la clave pública que corresponde a la privada del emisor. |
| `access_ttl` | `AUTH_JWT_ACCESS_TTL` | `300` | Vigencia del acceso, de 1 a 300 segundos. |
| `leeway` | `AUTH_JWT_LEEWAY` | `30` | Tolerancia del reloj, de 0 a 30 segundos. |
| `refresh_ttl` | `AUTH_JWT_REFRESH_TTL` | `2592000` | Vigencia absoluta de la familia, de 1 a 2592000 segundos. |
| `refresh_idle_ttl` | `AUTH_JWT_REFRESH_IDLE_TTL` | `604800` | Vigencia por inactividad, de 1 a 604800 segundos, hasta el plazo absoluto de la familia. |
| `allowed_scopes` | `AUTH_JWT_ALLOWED_SCOPES` | `[]` | Lista hasta 64 nombres con sintaxis OAuth scope-token, de hasta 255 caracteres cada uno. La combinación emitida debe caber en el payload. |
| `connection` | `AUTH_JWT_CONNECTION` | `null` | Usa la conexión SQL predeterminada al omitirla. El emisor y el proveedor nativo de identidad deben compartir conexión. |
| `families_table` | `AUTH_JWT_FAMILIES_TABLE` | `jwt_refresh_families` | Nombre lógico de la tabla de familias de renovación. |
| `refresh_table` | `AUTH_JWT_REFRESH_TABLE` | `jwt_refresh_tokens` | Nombre lógico de la tabla de historial, distinto del de la tabla de familias. |

La configuración exige `refresh_idle_ttl <= refresh_ttl`: si el plazo por
inactividad supera el absoluto, el arranque lo rechaza; no lo reduce automáticamente.

La plantilla y una entidad `Jwt()` nueva leen el entorno durante el arranque.
Los argumentos explícitos del constructor tienen prioridad para sus campos.
Los campos JWT desconocidos producen un error de configuración. Para desplegar
un cambio de perfil o claves, invalida la caché de bootstrap y reinicia los
procesos. Cada códec utiliza las claves que cargó durante su inicialización.

Lee el guard efectivo con `app.config()` después del arranque. Estas tres acciones independientes pertenecen a rutas de sesión y token personal. Mantenlas separadas de la renovación JWT.

```python
from orionis.support.facades import Auth

guard_name = app.config("auth.api_guard")

async def issue_personal_token():
    await Auth.authorize("tokens.manage")
    return await Auth.createToken("audit", abilities=("reports.read",))

async def revoke_personal_token():
    return await Auth.revokeCurrentToken()

async def end_web_session():
    await Auth.logout()
```
