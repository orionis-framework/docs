---
title: "JWT: permisos, roles y policies"
description: "Comprueba permisos, roles y scopes de JWT con rutas, usuarios, policies y pruebas completas de autorización en Orionis."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Esta guía continúa la [integración JWT en tu aplicación existente](/es/authentication/jwt#jwt-controller). Añade las comprobaciones siguientes al controlador o al servicio que atiende tus peticiones actuales, usando las identidades, permisos y roles que ya administra el proyecto. No depende de crear cuentas con un seeder ni de ejecutar el cliente de consola de la otra guía. Los informes usan datos de muestra; los permisos se consultan en la autorización actual de la identidad, no se copian desde los claims del token.

Aquí vas a comprobar **por qué una credencial puede tener una firma válida y aun así recibir 403**, cómo se comprueba un rol sin ignorar los scopes y cómo una policy impide cambiar una cuenta ajena.

## Seguir una decisión de autorización

Para leer informes deben coincidir tres condiciones:

1. El guard JWT reconoce la credencial, valida firma, perfil y tiempo, y resuelve una identidad elegible.
2. La cuenta tiene `reports.read`, directamente o a través de un rol.
3. Este JWT concreto incluye `reports.read` en su scope.

Considera una cuenta existente que tenga `reports.read` y `reports.export` mediante un rol. Si su JWT solo incluye `reports.read`, **pertenece al rol y puede leer, pero no puede exportar con ese token**. Un scope no añade un permiso que falte y un rol no anula los límites de la credencial. El nombre `docs_jwt_report_reader` es la referencia usada por los ejemplos; si empleas otro rol actual, actualiza ese nombre de forma coherente.

| Comprobación | Qué pregunta | Cómo se utiliza |
| --- | --- | --- |
| `Auth.check()` | ¿Hay identidad autenticada en esta petición? | Es síncrona; no comprueba un permiso. |
| `await Auth.hasRole("docs_jwt_report_reader")` | ¿La cuenta tiene ese rol en su autorización actual? | Devuelve `bool`; no bloquea la llamada ni concede scopes. |
| `await Auth.can("reports.export")` | ¿Lo permiten el permiso del usuario y el scope de la credencial? | Devuelve `bool`; útil para informar o ramificar. |
| `await Auth.canAny((..., ...))` | ¿Se permite al menos uno de estos permisos? | Devuelve `bool`; `canAll` exige todos. |
| `await Auth.authorize("reports.export")` | ¿Debe continuar esta operación protegida por ese permiso? | Continúa devolviendo `None` o lanza una excepción; no es un predicado booleano. |
| `await Auth.authorizeResource("update", member)` | ¿Puede esta identidad ejecutar esa habilidad sobre este recurso? | Comprueba el scope `update` y luego la policy registrada. |

Los predicados `can` y `hasRole` **no detienen un controlador** cuando devuelven `False`. Para exigir autorización utiliza `authorize`, un middleware o una rama que deniegue explícitamente. Nunca confíes en que un frontend esconda un botón para proteger una operación.

Proporciona listas no vacías al exigir permisos: con una identidad autenticada, `canAny(())` devuelve `False` y `canAll(())` devuelve `True`, incluso si el JWT no permite capacidades. Un invitado obtiene `False` en ambos casos. Una lista vacía no constituye un control de acceso útil.

En la acción protegida comprueba que el guard resolvió una identidad antes de aplicar la política.

```python
from orionis.support.facades import Auth

if Auth.check():
    await Auth.authorizeResource("update", member)
```

<a id="1-crear-acciones-que-muestren-y-exijan-permisos"></a>

<a id="jwt-authorization-controller"></a>

## 1. Integrar las comprobaciones en el controlador actual

Añade este módulo como `app/http/controllers/jwt_authorization_controller.py` o incorpora sus acciones a tu controlador de autorización actual, ajustando imports y rutas. El helper `grant_response` procede del controlador de emisión de la primera guía: si lo integraste en otro módulo, importa esa ubicación. Separa la inspección informativa de las acciones que exigen permiso. El perfil ampliado de emisión lo decide el servidor, no un campo de scopes enviado por el cliente.

```python title="app/http/controllers/jwt_authorization_controller.py"
from app.http.controllers.jwt_controller import grant_response
from app.models.user import User
from orionis.auth import AuthorizationException
from orionis.auth.contracts import IJwtTokenService
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength
from orionis.schemas.fields import Field
from orionis.support.facades import Auth


class RenameInput(Schema, forbid_unknown_fields=True):
    """Accept only a bounded account name for the update demonstration."""

    name: Field[str, MinLength(2), MaxLength(255)]


class JwtAuthorizationController(BaseController):
    """Demonstrate permission, role and resource checks for JWT requests."""

    async def inspect(self) -> JSONResponse:
        """Report authorization decisions for the current credential.

        Returns
        -------
        JSONResponse
            Identity, guard, scopes, role membership and permission decisions.
        """
        return response.json(
            {
                "user_id": Auth.identifier(),
                "guard": Auth.context().guard,
                "scopes": sorted(Auth.context().abilities or ()),
                "has_docs_jwt_report_reader_role": await Auth.hasRole(
                    "docs_jwt_report_reader",
                ),
                "can_read_reports": await Auth.can("reports.read"),
                "can_export_reports": await Auth.can("reports.export"),
                "can_read_or_export": await Auth.canAny(
                    ("reports.read", "reports.export"),
                ),
                "can_read_and_export": await Auth.canAll(
                    ("reports.read", "reports.export"),
                ),
            },
        )

    async def export(self) -> JSONResponse:
        """Require export permission before building the report output.

        Returns
        -------
        JSONResponse
            Sample export rows after permission and scope checks succeed.
        """
        await Auth.authorize("reports.export")
        return response.json({"rows": [{"period": "2026-12", "total": 42}]})

    async def roleAndPermission(self) -> JSONResponse:
        """Require report reading and an additional business role.

        Returns
        -------
        JSONResponse
            Receipt after both permission and role checks succeed.

        Raises
        ------
        AuthorizationException
            If the account lacks the additional docs_jwt_report_reader role.
        """
        await Auth.authorize("reports.read")
        if not await Auth.hasRole("docs_jwt_report_reader"):
            message = "This operation also requires the docs_jwt_report_reader role."
            raise AuthorizationException(message)
        return response.json({"message": "Permission and role accepted."})

    async def issueExpanded(self, tokens: IJwtTokenService) -> JSONResponse:
        """Issue the server-selected export and account-update profile.

        Parameters
        ----------
        tokens : IJwtTokenService
            JWT service supplied by the application container.

        Returns
        -------
        JSONResponse
            Committed credentials after session issuance authorization succeeds.
        """
        await Auth.authorize("reports.export")
        pair = await tokens.issue(
            abilities=("reports.read", "reports.export", "update"),
        )
        return grant_response(pair)

    async def rename(self, user_id: int, payload: RenameInput) -> JSONResponse:
        """Authorize ownership before changing the requested account name.

        Parameters
        ----------
        user_id : int
            Account identifier read from the route path.
        payload : RenameInput
            Validated body containing the new display name.

        Returns
        -------
        JSONResponse
            Authorized account data, or 404 when the account does not exist.
        """
        member = await User.find(user_id)
        if member is None:
            return response.json({"message": "Account not found."}, status_code=404)
        await Auth.authorizeResource("update", member)
        member.name = payload.name
        await member.save()
        return response.json({"user_id": member.id, "name": member.name})
```

Lee las acciones en este orden:

- `inspect` puede devolver `can_export_reports=false` con HTTP 200: su trabajo es informar sobre **la propia petición**, no realizar una exportación.
- `export` llama a `authorize` **antes** de construir la salida. Si falta permiso o scope, el código que devuelve filas no se ejecuta.
- `roleAndPermission` exige primero `reports.read` y después una pertenencia adicional al rol. La regla es un **Y**, de modo que el rol nunca sustituye el control de capacidad.
- `issueExpanded` se invoca desde WEB: exige `reports.export`, y el servicio JWT exige además sesión y `tokens.create`. Emite los scopes fijos `reports.read`, `reports.export` y `update`. No amplía un token existente: crea un par y una familia nuevos.
- `rename` valida el nombre, carga la cuenta, autoriza la habilidad `update` sobre **esa cuenta** y solo entonces persiste el cambio. El siguiente paso define esa regla de propiedad.

### Por qué no usar RequireRoleMiddleware en estas rutas JWT

`RequireRoleMiddleware` **rechaza credenciales con abilities restringidas**, y todos los JWT de este perfil llevan un conjunto explícito de scopes. Por eso no sirve como sustituto de `RequirePermissionMiddleware` para JWT, aunque `Auth.hasRole()` informe correctamente de la pertenencia.

Normalmente protege la capacidad con permisos, como `/jwt/reports` en la primera guía: los permisos heredados de roles ya participan en esa decisión. Si tu regla de negocio exige además un rol concreto, el ejemplo `roleAndPermission` conserva primero la comprobación de permiso y scope y añade el rol como restricción adicional. Para rutas de navegador con sesión, la [guía de middleware](/es/authentication/middleware) muestra el middleware de roles nativo.

No añadas ni aceptes un claim `roles` para saltarte estas reglas. Este perfil JWT no emite ese claim y rechaza claims ajenos a su contrato. `hasRole()` consulta la autorización del propietario que resuelve Orionis, no una lista declarada por el cliente.

## 2. Autorizar una cuenta concreta con una policy

Un permiso general no determina qué fila puede modificarse. Crea `app/policies/jwt_account_policy.py`:

```python title="app/policies/jwt_account_policy.py"
from app.models.user import User
from orionis.auth import Policy
from orionis.auth.contracts import IAuthenticatable


class JwtAccountPolicy(Policy):
    """Restrict account renaming to the account's authenticated owner."""

    def update(self, identity: IAuthenticatable, member: User) -> bool:
        """Allow an identity to update only its own account.

        Parameters
        ----------
        identity : IAuthenticatable
            Authenticated identity supplied by the authorizer.
        member : User
            Persisted account targeted by the operation.

        Returns
        -------
        bool
            Whether the account belongs to the authenticated identity.
        """
        return identity.getAuthIdentifier() == member.getAuthIdentifier()
```

El método `update` recibe la identidad y el `User` cargado por el controlador. Devuelve `True` únicamente si es su cuenta. Esta policy permite cambiar el nombre propio sin un permiso global llamado `users.update`; esa es la regla explícita elegida para el ejemplo.

Para JWT se exigen **scope `update` Y resultado verdadero de la policy**. El token inicial de solo lectura recibe 403 incluso al apuntar a su propia cuenta; el perfil ampliado puede modificar la propia y recibe 403 al apuntar a una ajena. No compruebes únicamente que el `user_id` sea válido ni escribas en SQL antes de autorizar.

Si tu proveedor actual ya registra las policies, incorpora allí el binding `Auth.registerPolicy(User, JwtAccountPolicy)` durante `boot()`. El módulo completo siguiente, `app/providers/jwt_authorization_provider.py`, es la alternativa si necesitas un proveedor dedicado:

```python title="app/providers/jwt_authorization_provider.py"
from app.models.user import User
from app.policies.jwt_account_policy import JwtAccountPolicy
from orionis.container.providers import ServiceProvider
from orionis.support.facades import Auth


class JwtAuthorizationProvider(ServiceProvider):
    """Register the tutorial's account policy during application boot."""

    async def boot(self) -> None:
        """Associate the user model with its account ownership policy.

        Returns
        -------
        None
            Register the policy before HTTP actions are handled.
        """
        Auth.registerPolicy(User, JwtAccountPolicy)
```

En `bootstrap/app.py`, incorpora este import y registro **antes de `app.create()`**. `app` es la instancia que ya existe en ese archivo; conserva sus otros proveedores y configuración.

```python
from app.providers.jwt_authorization_provider import JwtAuthorizationProvider


app.withProviders(JwtAuthorizationProvider)
```

No registres la policy dentro de cada petición. Si ya tienes otra policy de `User`, incorpora la regla a esa clase: registrar una segunda asociación para el mismo tipo sustituye la anterior. La [guía general de policies](/es/authentication/policies) explica registro, herencia y otras habilidades.

## 3. Registrar las rutas en el contexto correcto

Añade la emisión ampliada a `routes/web.py`; conserva sus rutas previas y la de emisión de solo lectura. Este POST utiliza cookie de sesión y CSRF, no un access Bearer.

```python
from app.http.controllers.jwt_authorization_controller import (
    JwtAuthorizationController,
)
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route


Route.post(
    "/jwt/issue-expanded", [JwtAuthorizationController, "issueExpanded"],
).middleware(AuthenticateSessionMiddleware)
```

Añade estas rutas a `routes/api.py`, sin reemplazar los endpoints anteriores:

```python
from app.http.controllers.jwt_authorization_controller import (
    JwtAuthorizationController,
)
from orionis.auth.middleware import AuthenticateJwtMiddleware
from orionis.support.facades import Route


Route.group(prefix="/jwt/authorization", middleware=AuthenticateJwtMiddleware, routes=[
    Route.get("/me", [JwtAuthorizationController, "inspect"]).authGuard("jwt"),
    Route.get("/export", [JwtAuthorizationController, "export"]).authGuard("jwt"),
    Route.get(
        "/role-and-permission", [JwtAuthorizationController, "roleAndPermission"],
    ).authGuard("jwt"),
    Route.post(
        "/members/{user_id:int}/name", [JwtAuthorizationController, "rename"],
    ).authGuard("jwt"),
])
```

El grupo comparte el prefijo y el middleware que exige identidad. Cada **ruta** selecciona `.authGuard("jwt")`; `Route.group()` no es un constructor de middleware ni un objeto con esos métodos encadenables. Los controles de permiso y propiedad adicionales están al principio de cada acción protegida.

Recarga los procesos de la misma aplicación según el flujo habitual del proyecto tras integrar las acciones y el registro de la policy. Estas acciones reutilizan su modelo y almacenamiento de autorización; no requieren crear tablas ni ejecutar seeders. Para el ejemplo de propiedad, `User` representa tu modelo ORM actual con ID entero y campo `name`: adapta el import y, si usa otro tipo de ID, cambia juntos la anotación del controlador y el convertidor de ruta.

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

<a id="4-comprobar-resultados-sin-asumir-identificadores"></a>

<a id="jwt-authorization-checks"></a>

## Verificación opcional de la matriz de ejemplo

La integración anterior puede verificarse con tus propias cuentas, capacidades y cliente HTTP actual. Esta sección es **opcional**: la matriz siguiente utiliza las tres cuentas del [ejercicio local opcional](/es/authentication/jwt#jwt-optional-data) para reproducir resultados exactos con un token que contiene únicamente `reports.read`. Si no elegiste ese ejercicio, omite sus seeders y su cliente de consola; conserva los controles en tus acciones y comprueba los permisos reales de tus identidades.

| Cuenta | `hasRole("docs_jwt_report_reader")` | `can("reports.read")` | `can("reports.export")` | Lectura de informes | Regla de rol Y permiso |
| --- | --- | --- | --- | --- | --- |
| `jwt.reader@example.com` | `True` | `True` | `False`: falta scope. | 200 | 200 |
| `jwt.direct@example.com` | `False` | `True` | `False` | 200 | 403: falta rol. |
| `jwt.no-reports@example.com` | `False` | `False`: falta permiso. | `False` | 403 | 403 |

Para la cuenta lectora, `canAny(("reports.read", "reports.export"))` es `True` y `canAll(...)` es `False` con el token inicial. Al usar el par ampliado, ambos son `True`. Los permisos que concede un rol se combinan con los permisos directos del usuario; no existen roles `admin` o permisos `full_access` con bypass implícito.

Crea `app/console/commands/docs_try_jwt_authorization_command.py` junto al `app/console/commands/docs_try_jwt_command.py` anterior. Reutiliza sus helpers HTTP; pide la contraseña de la cuenta lectora y luego la de `jwt.direct@example.com` para obtener su ID real. Ambas son las elegidas en `JWT_DEMO_PASSWORD`. No presupone que la cuenta lectora tenga ID 1.

```python title="app/console/commands/docs_try_jwt_authorization_command.py"
"""Verify JWT authorization using the local tutorial's HTTP helpers."""

from http import HTTPStatus

from urllib.request import build_opener
from app.console.commands.docs_try_jwt_command import login, send_json
from orionis.console.base import BaseCommand
from asyncio import to_thread


def main() -> None:
    """Compare scope limits, role membership and account ownership.

    Returns
    -------
    None
        Print authorization outcomes without disclosing credentials.
    """
    # Print only synthetic demonstration results through the CLI output stream.
    print("Sign in as jwt.reader@example.com.")  # noqa: T201
    web = login("jwt.reader@example.com")
    _, csrf = send_json(web, "/jwt/csrf")
    status, read_pair = send_json(
        web,
        "/jwt/issue",
        method="POST",
        csrf=csrf["csrf"],
    )
    if status != HTTPStatus.OK:
        message = f"Read issuance failed with HTTP {status}."
        raise RuntimeError(message)
    api = build_opener()
    access = read_pair["access_token"]
    status, decisions = send_json(api, "/jwt/authorization/me", access_token=access)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Read grant:", status, decisions)  # noqa: T201
    for path in ("export", "role-and-permission"):
        status, _ = send_json(api, "/jwt/authorization/" + path, access_token=access)
        # Print only synthetic demonstration results through the CLI output stream.
        print("Read grant /" + path + ":", status)  # noqa: T201
    own_path = f"/jwt/authorization/members/{decisions['user_id']}/name"
    status, _ = send_json(
        api,
        own_path,
        method="POST",
        payload={"name": "JWT Reader Updated"},
        access_token=access,
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print("Read grant rename own account:", status)  # noqa: T201
    status, expanded = send_json(
        web,
        "/jwt/issue-expanded",
        method="POST",
        csrf=csrf["csrf"],
    )
    if status != HTTPStatus.OK:
        message = f"Expanded issuance failed with HTTP {status}."
        raise RuntimeError(message)
    access = expanded["access_token"]
    status, _ = send_json(api, "/jwt/authorization/export", access_token=access)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Expanded grant /export:", status)  # noqa: T201
    status, _ = send_json(
        api,
        own_path,
        method="POST",
        payload={"name": "JWT Reader Updated"},
        access_token=access,
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print("Expanded grant rename own account:", status)  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Sign in as jwt.direct@example.com to obtain that account's real ID.")  # noqa: T201
    other_web = login("jwt.direct@example.com")
    _, other_csrf = send_json(other_web, "/jwt/csrf")
    _, other_pair = send_json(
        other_web,
        "/jwt/issue",
        method="POST",
        csrf=other_csrf["csrf"],
    )
    _, other = send_json(
        api,
        "/jwt/authorization/me",
        access_token=other_pair["access_token"],
    )
    status, _ = send_json(
        api,
        f"/jwt/authorization/members/{other['user_id']}/name",
        method="POST",
        payload={"name": "Not allowed"},
        access_token=access,
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print("Expanded grant rename another account:", status)  # noqa: T201
    status, _ = send_json(
        api,
        "/jwt/authorization/role-and-permission",
        access_token=other_pair["access_token"],
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print("Direct permission without required role:", status)  # noqa: T201


class DocsTryJwtAuthorizationCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-jwt-authorization"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await to_thread(main)
        return 0
```

```bash
uv run orionis docs:try-jwt-authorization
```

La primera línea `Read grant` mostrará HTTP 200 y un objeto con el ID real, `guard="jwt"`, `scopes=["reports.read"]`, rol verdadero, lectura verdadera, exportación falsa, `can_read_or_export=true` y `can_read_and_export=false`. Después debes obtener:

```text
Read grant /export: 403
Read grant /role-and-permission: 200
Read grant rename own account: 403
Expanded grant /export: 200
Expanded grant rename own account: 200
Expanded grant rename another account: 403
Direct permission without required role: 403
```

El 200 de renombrado cambia el nombre de la cuenta lectora a `JWT Reader Updated`; la cuenta ajena conserva el suyo. La emisión ampliada no cambia el JWT anterior ni sus scopes. Conserva cada par por separado y no mezcles el access de una emisión con el refresh de otra.

## Diagnosticar un rechazo

| Resultado | Qué revisar |
| --- | --- |
| 401 en API | Bearer ausente o inválido, vencimiento, firma, perfil, clave o identidad no elegible. No es un problema que se solucione añadiendo un rol al token. |
| 403 con JWT válido | Permiso actual, scope **y**, cuando corresponde, policy o condición adicional de rol. Usa `/jwt/authorization/me` para inspeccionar la propia credencial. |
| 403 al emitir el perfil ampliado | Sesión sin `reports.export` o sin `tokens.create`. Iniciar sesión no concede esos permisos. |
| 419 al emitir | Cookie de sesión ausente o CSRF anterior al login/inválido. Obtén de nuevo `/jwt/csrf` con el mismo cliente WEB. |
| 422 al renombrar | Falta `name`, tipo incorrecto, longitud fuera de 2–255 o campos adicionales. La acción no se ejecutó. |
| 404 al renombrar | Ese usuario no existe. Un ID ajeno existente produce 403 por la policy. |
| Error de policy no registrada | Revisa el import, el proveedor y su registro antes de `app.create()`. No conviertas un fallo de configuración en acceso permitido. |

Las decisiones usan un snapshot de autorización compartido dentro de cada petición. Un cambio administrativo de roles o permisos debe comprobarse con **otra petición**. Retirar una capacidad puede impedir la siguiente operación protegida aunque la firma JWT siga siendo válida; revocar refresh por sí solo tiene el límite de expiración explicado en la [guía principal](/es/authentication/jwt#rotación-y-cambios-de-cuenta).
