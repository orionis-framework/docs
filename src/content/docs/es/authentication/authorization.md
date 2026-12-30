---
title: "Roles y permisos"
description: "Crea roles y permisos, administra sus asignaciones y verifica capacidades con Auth, inyección de dependencias y middleware."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


La autenticación responde **quién realiza la petición**. La autorización responde **qué puede hacer esa identidad**. Un login o un token válido no conceden automáticamente acceso a todas las operaciones.

Un **permiso** representa una capacidad con un nombre elegido por tu aplicación, como `articles.publish`. Un **rol** agrupa permisos, como `docs_editor`. Un usuario puede tener varios roles y permisos directos; sus permisos son la unión de ambos orígenes. Para decisiones sobre un registro concreto, utiliza [policies](/es/authentication/policies).

En esta guía crearás una cuenta editorial, agruparás dos permisos en un rol, asignarás otro permiso directamente y comprobarás el resultado en una petición. Los nombres son decisiones de la aplicación; escribir `docs_editor` o `admin` no activa comportamientos del framework.

| Pieza | Ejemplo | Dónde se define o se utiliza |
| --- | --- | --- |
| Identidad | `editor@example.com` | Registro persistido del modelo `User`. |
| Permiso | `articles.publish` | Nombre que tu código exige antes de publicar. |
| Rol | `docs_editor` | Grupo de permisos que se asigna a una o varias identidades. |
| Credencial | Sesión, PAT o JWT | Identifica al solicitante; un token limitado añade un techo de capacidades. |
| Comprobación | `Auth.can(...)` o middleware | Decide acceso durante la petición autenticada. |

Un permiso y un rol se almacenan por separado. Crear un permiso no lo asigna a nadie; añadirlo a un rol no asigna ese rol a todos los usuarios. Las tres operaciones se muestran abajo.

## Modelo y tablas necesarias

El modelo predeterminado `app.models.user.User` incorpora `Authenticatable` para autenticarse y `Authorizable` para poseer roles y permisos. Son responsabilidades distintas: una identidad puede autenticarse sin implementar autorización basada en roles.

`Authorizable` aporta `getAuthorizableType()` y `getAuthorizableId()`; las operaciones se realizan mediante `PermissionRegistrar`, no mediante métodos `assignRole()` del modelo.

Usa el modelo de identidad, esquema y conexión SQL ya configurados. Comprueba que implementa los contratos indicados; adapta solo lo que falte. Los ejemplos de consulta y administración se integran en tus controladores actuales y no requieren crear otra tabla `users`, sembrar un editor o reconstruir el login. La matriz del final prepara datos sintéticos únicamente si decides probar sus resultados exactos.

Solo si faltan estos almacenes, el core define estas cinco tablas internas; se preparan con `auth:migrate`:

| Tabla | Contenido |
| --- | --- |
| `permissions` | Nombres únicos de permisos. |
| `roles` | Nombres únicos de roles. |
| `model_has_permissions` | Permisos directos de una identidad. |
| `model_has_roles` | Roles asignados a una identidad. |
| `role_has_permissions` | Permisos compartidos por un rol. |

Configura la conexión SQL predeterminada y ejecuta desde la raíz de la aplicación:

```bash
uv run orionis auth:migrate
```

El comando respeta el prefijo SQL, conserva registros existentes y prepara también tokens personales y recuperación de contraseñas. Cuando [JWT](/es/authentication/jwt) está habilitado con clave privada, crea además sus tablas de renovación en la conexión configurada. No necesita migraciones de aplicación para estas tablas ni escribe en su historial. La identidad y su migración siguen en la aplicación, al igual que los nombres de capacidades, sus asignaciones y las policies: el comando no inserta roles, permisos ni cuentas de administrador. Prepara solo las tablas internas ausentes y revisa por separado los cambios pendientes de la aplicación; para actualizar un proyecto existente, [conserva sus migraciones aplicadas](/es/database/migrations#authentication-storage).

Las relaciones de identidad guardan `model_type` y `model_id`. El identificador debe corresponder a una identidad persistida y admitir un valor `int`, `str` o `UUID`. Por defecto, el tipo es la ruta Python de la clase; puedes fijarlo mediante `AUTHORIZABLE_TYPE` en tu modelo. Conserva ese valor cuando existan asignaciones: cambiarlo modifica la clave con la que se buscan sus relaciones.

En una auditoría de permisos, identifica la clase y la clave del modelo juntas. Verifica la política antes de devolver datos de la cuenta.

```python
from orionis.support.facades import Auth

async def audit_key(member):
    await Auth.authorizeResource("view", member)
    return member.getAuthorizableType(), member.getAuthorizableId()
```

## Consultar la autorización de la petición

Integra este controlador en la aplicación existente y úsalo con su sesión actual. Los nombres de permisos y roles son capacidades del ejemplo; utiliza los que defina tu dominio. Consultarlos no los crea ni concede acceso. El seeder opcional del final solo sirve para reproducir la respuesta concreta de la matriz.

Guarda este controlador en `app/http/controllers/access_controller.py`:

```python
from orionis.auth.contracts.manager import IAuthManager
from orionis.http import JSONResponse
from orionis.support.facades import Auth


class AccessController:
    """Expose the current request's authorization state."""

    async def __call__(self, auth: IAuthManager) -> JSONResponse:
        """
        Return the authorized response for the current request.

        Parameters
        ----------
        auth : IAuthManager
            Request-aware authentication and authorization manager.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        snapshot = await auth.authorization()

        return JSONResponse({
            "is_editor": await Auth.hasRole("docs_editor"),
            "can_publish": await Auth.can("articles.publish"),
            "cannot_export": await Auth.cannot("reports.export"),
            "can_read_or_publish": await Auth.canAny(
                ["articles.view", "articles.publish"],
            ),
            "can_read_and_publish": await Auth.canAll(
                ["articles.view", "articles.publish"],
            ),
            "permissions": sorted(snapshot.permissions),
            "roles": sorted(snapshot.roles),
            "abilities": (
                None if snapshot.abilities is None
                else sorted(snapshot.abilities)
            ),
        })
```

`Auth` y el contrato inyectado `IAuthManager` acceden al mismo servicio. Los métodos que consultan permisos son asíncronos porque pueden necesitar cargar las asignaciones de la base de datos.

En `routes/api.py`:

```python
from app.http.controllers.access_controller import AccessController
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route


Route.get("/access", AccessController).authGuard("token").middleware(
    AuthenticateTokenMiddleware,
)
```

Consulta `/access` con el token descrito en [Tokens personales](/es/authentication/personal-access-tokens). La selección explícita `.authGuard("token")` conserva PAT en estos ejemplos cuando el guard API predeterminado de la aplicación es JWT. Para usar el controlador con una sesión web, registra su ruta en `routes/web.py` y aplica `AuthenticateSessionMiddleware`.

Para empezar sin emitir un token, puedes añadir también esta ruta a `routes/web.py`:

```python
from app.http.controllers.access_controller import AccessController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route


Route.get("/editorial/access", AccessController).middleware(
    AuthenticateSessionMiddleware,
)
```

Como comprobación opcional de la matriz, inicia sesión con la cuenta `editor@example.com` creada por ese seeder mediante el login existente y abre `/editorial/access` en el origen actual. No arranques otro servidor ni cambies su puerto. Si usas otra cuenta de pruebas propia, sus resultados reflejarán sus asignaciones actuales. La cookie se envía automáticamente; no agregues Bearer. Con la cuenta sintética sin otras asignaciones, la respuesta incluye:

```json
{
  "is_editor": true,
  "can_publish": true,
  "cannot_export": false,
  "can_read_or_publish": true,
  "can_read_and_publish": true,
  "permissions": ["articles.publish", "articles.view", "reports.export"],
  "roles": ["docs_editor"],
  "abilities": null
}
```

Para la variante API `/access`, utiliza un PAT de esa cuenta que incluya las capacidades que quieras comprobar, siguiendo [emisión de tokens](/es/authentication/personal-access-tokens). Un PAT limitado a `articles.view` conserva `is_editor=true`, pero devuelve `can_publish=false`: pertenecer al rol no elimina el límite de la credencial. Estos métodos se ejecutan dentro de un controlador o servicio invocado durante una petición; importar `Auth` en un archivo suelto y lanzarlo con Python no inicia sesión ni publica una identidad.

La [guía PAT](/es/authentication/personal-access-tokens) empieza con Ada, exige `tokens.create` en su controlador de emisión y emite únicamente `reports.read`. Para probar los artículos de esta página, concede `tokens.create` a la cuenta editorial desde un seeder de confianza y adapta **en el servidor** la llamada `Auth.createToken()` a `abilities=("articles.view", "articles.publish", "reports.export")`. Para probar administración, incluye además `users.manage-access` solo para una cuenta que ya posea ese permiso SQL. Si ya aplicaste el seeder anterior, crea otro con una secuencia nueva. No envíes una lista arbitraria de scopes desde el cliente ni reutilices sin cambios el PAT de informes: no permite publicar artículos. El recorrido WEB anterior funciona sin emitir ningún PAT.

| Consulta | Resultado |
| --- | --- |
| `await Auth.can(name)` | Si la credencial actual permite usar ese permiso. |
| `await Auth.cannot(name)` | Negación de `can`. |
| `await Auth.canAny(names)` | Si concede al menos uno. |
| `await Auth.canAll(names)` | Si concede todos. |
| `await Auth.hasRole(name)` | Si la identidad pertenece al rol. |
| `await Auth.authorization()` | Un `IAuthorizationSnapshot` (la implementación integrada es `AuthorizationSnapshot`) con los permisos, roles y límites de la credencial. |

Un invitado obtiene `False` al consultar permisos o roles. Un rol no hereda permisos de otro rol; la identidad sí recibe los permisos de sus roles asignados. Tampoco hay coincidencias por prefijo: `articles.*` no concede automáticamente `articles.publish`.

Con una identidad autenticada, `canAny([])` devuelve `False` y `canAll([])` devuelve `True`. Un invitado obtiene `False` en ambos casos. Para exigir una capacidad de acceso, proporciona una colección no vacía: una lista vacía no representa una restricción válida.

### Exigir una capacidad

Una consulta booleana permite adaptar una interfaz. Para detener una operación si falta autorización, utiliza `authorize()` antes de ejecutarla:

```python
from orionis.http import JSONResponse
from orionis.support.facades import Auth


class PublishArticleController:
    """Require permission to publish an article."""

    async def __call__(self) -> JSONResponse:
        """
        Return the authorized response for the current request.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        await Auth.authorize("articles.publish")
        return JSONResponse({"can_publish": True})
```

`authorize` no devuelve una respuesta ni ejecuta la publicación. Continúa cuando existe el permiso; lanza `AuthenticationException` si no hay identidad y `AuthorizationException` si la identidad no tiene acceso. El manejador HTTP predeterminado convierte esas excepciones en `401` y `403`, respectivamente. El middleware previo de autenticación de sesión puede redirigir al navegador al login antes de llegar a esta comprobación.

Para elegir la comprobación adecuada:

| Necesidad | Operación |
| --- | --- |
| Mostrar si pertenece a un grupo | `await Auth.hasRole("docs_editor")`. No autoriza una operación de una credencial limitada. |
| Mostrar u ocultar una acción | `await Auth.can("articles.publish")`. Devuelve un booleano. |
| Impedir que se ejecute una acción sin permiso | `await Auth.authorize("articles.publish")`, antes de escribir o enviar datos. |
| Decidir sobre un registro concreto | `await Auth.authorizeResource("update", member)`, mediante una [policy](/es/authentication/policies). |

Sin identidad, exigir un permiso produce `401`; con identidad pero sin permiso o scope suficiente produce `403`. En la variante WEB, el middleware de sesión puede redirigir al login. Un `404` al cargar un usuario indica que ese registro no existe; no es una denegación de permisos.

## Asignar y revocar acceso desde un controlador

Guarda `app/http/controllers/editorial_access_controller.py`:

```python
from app.models.user import User
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.http import JSONResponse
from orionis.support.facades import Auth


class EditorialAccessController:
    """Manage editorial assignments through authorized actions."""

    def __init__(self, registrar: PermissionRegistrar) -> None:
        """
        Store the injected authorization dependencies.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing persisted role and permission assignments.

        Returns
        -------
        None
            Complete the authorization operation.
        """
        self.registrar = registrar

    async def grant(self, user_id: int) -> JSONResponse:
        """
        Authorize and grant the member's editorial access.

        Parameters
        ----------
        user_id : int
            Identifier extracted from the route.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        await Auth.authorize("users.manage-access")
        member = await User.find(user_id)
        if member is None:
            return JSONResponse({"message": "User not found."}, status_code=404)

        await self.registrar.assignRole(member, "docs_editor")
        await self.registrar.givePermissionTo(member, "reports.export")
        return JSONResponse({"message": "Access granted"})

    async def revoke(self, user_id: int) -> JSONResponse:
        """
        Authorize and remove the member's editorial access.

        Parameters
        ----------
        user_id : int
            Identifier extracted from the route.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        await Auth.authorize("users.manage-access")
        member = await User.find(user_id)
        if member is None:
            return JSONResponse({"message": "User not found."}, status_code=404)

        await self.registrar.revokePermissionFrom(member, "reports.export")
        await self.registrar.removeRole(member, "docs_editor")
        return JSONResponse({"message": "Access revoked"})
```

En `routes/api.py`:

```python
from app.http.controllers.editorial_access_controller import EditorialAccessController
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route


Route.post(
    "/members/{user_id:int}/editorial-access",
    [EditorialAccessController, "grant"],
).authGuard("token").middleware(AuthenticateTokenMiddleware)

Route.delete(
    "/members/{user_id:int}/editorial-access",
    [EditorialAccessController, "revoke"],
).authGuard("token").middleware(AuthenticateTokenMiddleware)
```

La identidad administradora necesita `users.manage-access` y, si usa un token restringido, el token debe incluir esa misma capacidad. El usuario de `user_id` es el destinatario de las asignaciones; no se convierte en la identidad que está ejecutando la petición.

Revocar `reports.export` elimina su asignación **directa**. Si el usuario lo recibe también mediante un rol, seguirá disponiendo de ese permiso. Quitar `docs_editor` elimina la pertenencia a ese rol y sus permisos heredados, conservando los permisos directos y los de otros roles.

### Cambiar los permisos de un rol

Las modificaciones de un rol afectan a todas las identidades que lo tienen. Guarda este servicio en `app/services/editorial_permissions.py`; sustituye la capacidad de publicar por la de revisar. Se recibe por inyección y se llama desde un seeder o controlador previamente autorizado para modificar ese rol; guardar el archivo no ejecuta `update()` ni crea un comando de consola:

```python
from orionis.auth.authorization.registrar import PermissionRegistrar


class EditorialPermissions:
    """Update the permissions granted by the editor role."""

    def __init__(self, registrar: PermissionRegistrar) -> None:
        """
        Store the injected authorization dependencies.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing persisted role and permission assignments.

        Returns
        -------
        None
            Complete the authorization operation.
        """
        self.registrar = registrar

    async def update(self) -> None:
        """
        Replace publication permission with review permission.

        Returns
        -------
        None
            Complete the authorization operation.
        """
        await self.registrar.revokeFromRole("docs_editor", "articles.publish")
        await self.registrar.grantToRole("docs_editor", "articles.review")
```

`revokeFromRole` elimina la relación con el permiso, no borra su registro de `permissions`. Las revocaciones de roles o permisos inexistentes no producen una nueva asignación ni crean los nombres ausentes.

### Sustituir la lista de roles de un usuario

`assignRole` añade roles; no reemplaza los anteriores. Cuando necesitas sustituirlos, puedes combinar las operaciones disponibles en un servicio de aplicación. Guarda `app/services/user_roles.py`:

```python
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.auth.contracts.authorizable import IAuthorizable
from orionis.auth.contracts.permission_repository import IPermissionRepository
from orionis.orm.contracts.query_builder import IQueryBuilder


class UserRoles:
    """Replace one identity's role assignments transactionally."""

    def __init__(
        self,
        registrar: PermissionRegistrar,
        permissions: IPermissionRepository,
        db: IQueryBuilder,
    ) -> None:
        """
        Store the injected authorization dependencies.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing persisted role and permission assignments.
        permissions : IPermissionRepository
            Repository reading the identity's persisted assignments.
        db : IQueryBuilder
            Gateway owning the assignment transaction.

        Returns
        -------
        None
            Complete the authorization operation.
        """
        self.registrar = registrar
        self.permissions = permissions
        self.db = db

    async def replace(
        self,
        user: IAuthorizable,
        roles: tuple[str, ...],
    ) -> None:
        """
        Replace the member's roles in one transaction.

        Parameters
        ----------
        user : IAuthorizable
            Persisted identity whose role assignments are changed.
        roles : tuple[str, ...]
            Desired role names selected and authorized by the application.

        Returns
        -------
        None
            Complete the authorization operation.
        """
        desired = frozenset(roles)

        async with self.db.transaction():
            _, current = await self.permissions.loadFor(user)
            await self.registrar.removeRole(user, *sorted(current - desired))
            await self.registrar.assignRole(user, *sorted(desired - current))
```

`UserRoles.replace()` pertenece a este ejemplo, no es una API nativa del framework. Lee los roles actuales, elimina los que sobran y añade los que faltan dentro de una transacción. Una tupla vacía retira todos los roles; los permisos directos se conservan. Si tu aplicación permite modificaciones concurrentes sobre el mismo usuario, coordina esas operaciones de acuerdo con las garantías de tu base de datos.

Por ejemplo, un controlador puede recibir el servicio mediante inyección de método y asignar únicamente `docs_reviewer`:

```python
from app.models.user import User
from app.services.user_roles import UserRoles
from orionis.http import JSONResponse
from orionis.support.facades import Auth


class ReplaceMemberRolesController:
    """Authorize a change to another member's roles."""

    async def __call__(
        self,
        user_id: int,
        roles: UserRoles,
    ) -> JSONResponse:
        """
        Return the authorized response for the current request.

        Parameters
        ----------
        user_id : int
            Identifier extracted from the route.
        roles : UserRoles
            Application service replacing the member's role assignments.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        await Auth.authorize("users.manage-access")
        member = await User.find(user_id)
        if member is None:
            return JSONResponse({"message": "User not found."}, status_code=404)
        await roles.replace(member, ("docs_reviewer",))
        return JSONResponse({"message": "Roles replaced"})
```

Guárdalo en `app/http/controllers/replace_member_roles_controller.py` y registra su acción detrás del middleware de autenticación correspondiente. El ejemplo utiliza una lista definida por la aplicación: si los roles provienen del payload, valida la lista y autoriza quién puede asignar cada rol antes de llamar al servicio.

### Consultar el acceso de otra identidad

`Auth.can()` consulta siempre la petición actual. Para una pantalla administrativa que muestre las asignaciones de otro usuario, recibe `IPermissionRepository`:

```python
from app.models.user import User
from orionis.auth.contracts.permission_repository import IPermissionRepository
from orionis.http import JSONResponse
from orionis.support.facades import Auth


class MemberAccessController:
    """Inspect another member's persisted assignments."""

    async def __call__(
        self,
        user_id: int,
        repository: IPermissionRepository,
    ) -> JSONResponse:
        """
        Return the authorized response for the current request.

        Parameters
        ----------
        user_id : int
            Identifier extracted from the route.
        repository : IPermissionRepository
            Repository reading the identity's persisted assignments.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        await Auth.authorize("users.manage-access")
        member = await User.find(user_id)
        if member is None:
            return JSONResponse({"message": "User not found."}, status_code=404)
        permissions, roles = await repository.loadFor(member)

        return JSONResponse({
            "user_id": member.id,
            "permissions": sorted(permissions),
            "roles": sorted(roles),
        })
```

Guarda `app/http/controllers/member_access_controller.py` y registra su acción en una ruta autenticada con parámetro `{user_id:int}`. `loadFor()` devuelve permisos directos **más** los heredados y los roles del usuario; no aplica los límites del token del destinatario ni equivale a autenticarlo. Tampoco distingue el origen individual de cada permiso.

Para hacer accesibles los dos últimos controladores, añade a `routes/api.py`:

```python
from app.http.controllers.member_access_controller import MemberAccessController
from app.http.controllers.replace_member_roles_controller import ReplaceMemberRolesController
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route


Route.get("/members/{user_id:int}/access", MemberAccessController).authGuard(
    "token",
).middleware(AuthenticateTokenMiddleware)

Route.post("/members/{user_id:int}/roles", ReplaceMemberRolesController).authGuard(
    "token",
).middleware(AuthenticateTokenMiddleware)
```

El `GET` consulta las asignaciones persistidas y el `POST` ejecuta la sustitución por `docs_reviewer` definida en el ejemplo; no recibe una lista arbitraria del cliente. En ambos casos autentica a la cuenta operadora con su PAT, que debe permitir `users.manage-access`, y utiliza como `user_id` el usuario destinatario. Los métodos `grant` y `revoke` anteriores conceden y retiran tanto el rol como el permiso directo; ninguna ruta concede poderes al visitante por recibir un ID en la URL.

| Cambio deseado | Llamada dentro de un servicio o seeder autorizado |
| --- | --- |
| Asignar un rol | `await registrar.assignRole(member, "docs_editor")` |
| Quitar ese rol | `await registrar.removeRole(member, "docs_editor")` |
| Dar un permiso directo | `await registrar.givePermissionTo(member, "reports.export")` |
| Quitar el permiso directo | `await registrar.revokePermissionFrom(member, "reports.export")` |
| Añadir o quitar un permiso del rol | `grantToRole` / `revokeFromRole`, como en `EditorialPermissions`. |

Tras confirmar un cambio, vuelve a consultar en otra petición: las asignaciones persistidas cambian al confirmar la transacción, pero un snapshot ya cargado no se recalcula dentro de la petición actual.

## Middleware para rutas y grupos

Guarda las clases en `app/http/middleware/article_access.py`:

```python
from orionis.auth.middleware import (
    RequirePermissionMiddleware,
    RequireRoleMiddleware,
)


class CanPublishArticles(RequirePermissionMiddleware):
    """Require both article reading and publication permissions."""

    permissions = ("articles.view", "articles.publish")
    requires_all = True


class CanReadArticles(RequirePermissionMiddleware):
    """Require at least one article permission."""

    permissions = ("articles.view", "articles.publish")
    requires_all = False


class IsEditorialStaff(RequireRoleMiddleware):
    """Require an unrestricted credential and an editorial role."""

    roles = ("docs_editor", "docs_reviewer")
    requires_all = False
```

`RequirePermissionMiddleware` exige todos los permisos por defecto; `requires_all=False` acepta cualquiera. `RequireRoleMiddleware` acepta cualquiera de los roles por defecto; `requires_all=True` exige todos.

La autenticación debe ejecutarse primero. Esta ruta utiliza el controlador `PublishArticleController` mostrado anteriormente, guardado en `app/http/controllers/publish_article_controller.py`:

```python
from app.http.controllers.publish_article_controller import PublishArticleController
from app.http.middleware.article_access import CanPublishArticles
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route


Route.post(
    "/articles/publish",
    PublishArticleController,
).authGuard("token").middleware(
    AuthenticateTokenMiddleware,
    CanPublishArticles,
)
```

Puedes aplicar las mismas clases a un grupo mediante `Route.group(middleware=[...], routes=[...])`. Consulta [Middleware de autenticación](/es/authentication/middleware) para el registro y el orden de cada nivel.

El middleware de permisos evalúa también los límites de la credencial. El de roles rechaza credenciales con `abilities` restringidas, aunque el usuario pertenezca al rol: para APIs con tokens limitados, expresa la condición como permisos o policies.

Agrupa acciones existentes en el archivo de rutas web. Emite el token restringido solo en la acción de sesión autorizada.

```python
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Auth, Route

async def issue_reader():
    await Auth.authorize("tokens.manage")
    return await Auth.createToken("reader", abilities=("users.view",))

Route.group(middleware=AuthenticateSessionMiddleware, routes=[
    Route.post("/account/reader", issue_reader),
])
```

## Usar permisos desde una vista

El global `auth()` expone el servicio de autenticación. Jinja espera automáticamente las consultas asíncronas:

```jinja
{% if auth().check() %}
  {% if auth().can("articles.publish") %}
    <a href="/articles/new">Write an article</a>
  {% endif %}
  {% if auth().hasRole("docs_editor") %}
    <span>Editorial staff</span>
  {% endif %}
{% endif %}
```

El enlace `/articles/new` representa una ruta de tu aplicación. Ocultar un enlace mejora la interfaz; protege también el endpoint con middleware o `Auth.authorize()`.

## Permisos y límites de los tokens

Para permisos, la autorización efectiva es:

```text
(permisos directos ∪ permisos de los roles) ∩ abilities de la credencial
```

Cuando `abilities=None`, la credencial no limita los permisos de la identidad. Una colección vacía no permite ninguno. Añadir un nombre al token no concede un permiso que el usuario no tenga.

Esta intersección se aplica a tokens personales y a los scopes que el guard [JWT](/es/authentication/jwt) publica como abilities. Las asignaciones se consultan para la identidad actual; no se incorporan automáticamente al token firmado. La selección de guard y la exigencia de autenticación siguen siendo controles separados.

Para una credencial limitada, `Auth.can("articles.publish")` se interpreta así:

| ¿Posee el permiso, directo o por rol? | ¿La credencial incluye `articles.publish`? | Resultado |
| --- | --- | --- |
| Sí. | Sí. | `True`. |
| Sí. | No. | `False`. |
| No. | Sí. | `False`: el scope no crea el permiso SQL. |
| No. | No. | `False`. |

JWT siempre utiliza scopes explícitos. Incluso un JWT con todo el catálogo sigue siendo una credencial restringida para `RequireRoleMiddleware`, que lo rechaza. Puedes consultar `Auth.hasRole()` para informar pertenencia, pero protege la operación con un permiso o una policy. El [recorrido de roles, permisos y JWT](/es/authentication/jwt-authorization) muestra este caso con `report_reader` y `reports.read`.

`snapshot.permissions` muestra los permisos que posee la identidad, antes de aplicar la restricción del token. Para decidir acceso usa `snapshot.can(name)` o `Auth.can(name)`. `hasRole()` describe pertenencia y no demuestra que un token pueda ejecutar una operación.

## Momento en que se leen las asignaciones

La primera consulta de autorización carga un snapshot inmutable para el contexto actual; las siguientes lo reutilizan. Una modificación en la base de datos no recalcula un snapshot ya cargado durante la misma petición. Comprueba los cambios con una nueva petición autenticada.

Esto permite varias comprobaciones sin repetir la carga de roles y permisos. No guardes snapshots ni identidades de una petición en servicios globales para reutilizarlos entre usuarios.

Para decisiones sobre propietarios o registros concretos, continúa con [Policies y autorización de recursos](/es/authentication/policies). La configuración de identidad y guards está en [Configuración y guards](/es/authentication/configuration-and-guards).

## Crear roles y conceder permisos

**Matriz opcional de datos.** Omite este seeder si vas a comprobar tus cuentas, roles y permisos actuales. Los controladores anteriores muestran las operaciones del servicio; adapta sus capacidades fijas a tu política de autorización y conserva la cuenta ya autenticada. Ejecuta esta matriz solo con nombres reservados libres, tras revisar todos los seeders pendientes; `seed` no selecciona únicamente este archivo.

`PermissionRegistrar` ya está registrado en el contenedor. Puedes recibirlo por constructor o por parámetro de un método que ejecute el framework.

Un seeder es código de inicialización ejecutado por la consola con acceso a los servicios de la aplicación. No se expone como endpoint ni se ejecuta en cada login. Guarda este archivo como `database/seeders/s0000000002_editor_authorization.py`, con una secuencia libre en tu proyecto. Reserva una cuenta nueva `editor@example.com` y dos roles nuevos; rechaza colisiones antes de asignar privilegios. Si esos nombres ya pertenecen a la aplicación, elige nombres libres y actualiza las referencias de forma coherente.

Antes de ejecutarlo por primera vez, configura `AUTHZ_EDITOR_PASSWORD` en el `.env` local con una contraseña propia de al menos 12 caracteres. El ejemplo rechaza el marcador literal siguiente; reemplázalo, conserva el archivo fuera de Git y retira esta variable después de crear la cuenta:

```dotenv
AUTHZ_EDITOR_PASSWORD=str:YOUR_UNIQUE_LOCAL_PASSWORD
```

```python
from app.models.user import User
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.database.seeders.seeder import Seeder
from orionis.environment import Env
from orionis.support.facades import DB, DateTime, Hash

MIN_DEMO_LENGTH = 12
DEMO_PLACEHOLDER = "YOUR_UNIQUE_LOCAL_PASSWORD"


class EditorAuthorizationSeeder(Seeder):
    """Create an editor account and assign its authorization records."""

    def __init__(self, registrar: PermissionRegistrar) -> None:
        """
        Store the permission registrar supplied by the container.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing persisted authorization assignments.

        Returns
        -------
        None
            Retain the registrar for seeding.
        """
        self.registrar = registrar

    async def run(self) -> None:
        """
        Create a reserved editor and grant its editorial permissions.

        Returns
        -------
        None
            Persist the account, role and permission assignments.

        Raises
        ------
        ValueError
            If the password is invalid or a reserved account or role already exists.
        """
        roles = ("docs_editor", "docs_reviewer")
        if await User.where("email", "editor@example.com").exists():
            message = "Choose an unused editorial demonstration address."
            raise ValueError(message)
        if await DB.table("roles").whereIn("name", roles).exists():
            message = "Choose unused editorial demonstration role names."
            raise ValueError(message)
        password = Env.get("AUTHZ_EDITOR_PASSWORD", None)
        if (
            not isinstance(password, str)
            or len(password) < MIN_DEMO_LENGTH
            or password == DEMO_PLACEHOLDER
        ):
            message = "Set AUTHZ_EDITOR_PASSWORD to at least 12 characters."
            raise ValueError(message)
        now = DateTime.now()
        await DB.table("roles").insert(
            [{"name": role, "created_at": now, "updated_at": now} for role in roles],
        )
        editor = await User.create(
            {
                "name": "Editorial user",
                "email": "editor@example.com",
                "password": await Hash.make(password),
                "active": True,
            },
        )
        if editor.id is None:
            message = "The demonstration account was not persisted."
            raise RuntimeError(message)
        await self.registrar.grantToRole(
            "docs_editor",
            "articles.view",
            "articles.publish",
        )
        await self.registrar.grantToRole("docs_reviewer", "articles.review")
        await self.registrar.assignRole(editor, "docs_editor")
        await self.registrar.givePermissionTo(editor, "reports.export")
```

Ejecuta este seeder mediante `uv run orionis seed` sobre la conexión de identidades/autorización, después de revisar los archivos pendientes. `SeederRunner` aporta su transacción; un error revierte el trabajo SQL de este seeder. El INSERT del rol es deliberadamente estricto: su restricción UNIQUE rechaza una colisión posterior a la comprobación en lugar de añadir permisos a un rol creado por otro proceso. No se adoptan cuentas de negocio ni membresías ajenas.


El ejemplo:

1. Rechaza cuentas o roles ya existentes, valida la contraseña inicial, la hashea con `Hash.make()` e inserta un `User` activo nuevo.
2. Inserta los dos roles reservados con nombres únicos. Puede reutilizar permisos ya existentes sin cambiar sus otras asignaciones.
3. Asocia `articles.view` y `articles.publish` al rol. Los permisos ausentes se crean automáticamente.
4. Prepara `docs_reviewer` con `articles.review` para el ejemplo posterior de sustitución de roles, sin asignarlo todavía al editor.
5. Asigna `docs_editor` al usuario.
6. Concede `reports.export` directamente al usuario, sin añadirlo al rol.

Desde la raíz de la aplicación, ejecuta en este orden:

```bash
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

`migrate` crea la tabla del modelo desde las migraciones de la aplicación; `auth:migrate` prepara las relaciones del framework; `seed` ejecuta los seeders pendientes. Este último descubre todos los archivos del directorio, no solo el ejemplo, y registra los ya aplicados. Editar un seeder aplicado no lo vuelve a ejecutar: para cambiar datos existentes, crea otro seeder con una secuencia nueva o utiliza un servicio administrativo autorizado. No reinicies la base para repetir una asignación.

El seeder concede el rol `docs_editor`, los permisos heredados `articles.view` y `articles.publish`, y el permiso directo `reports.export`. No concede `users.manage-access`: publicar y administrar permisos de otros usuarios son responsabilidades diferentes. Para probar los controladores administrativos de esta guía, concede ese permiso expresamente a la cuenta operadora desde un seeder autorizado; por ejemplo, añade `await self.registrar.givePermissionTo(editor, "users.manage-access")` al `run()` anterior **antes de su primera ejecución** solo si esa cuenta debe administrar acceso.

Los nombres deben ser cadenas no vacías, sin espacios al inicio o al final y con un máximo de 255 caracteres. Las asignaciones repetidas son idempotentes. El nombre `admin` o un permiso llamado `full_access` no tienen privilegios especiales por sí mismos; define expresamente las capacidades que vas a comprobar.

Los métodos del registrar pueden realizar varias escrituras; una llamada con varios nombres no es una transacción de negocio completa por sí sola. Valida y autoriza todos los nombres antes de modificar asignaciones y utiliza una transacción explícita si deben aplicarse juntos. Los errores SQL distintos de una asignación duplicada se propagan.
