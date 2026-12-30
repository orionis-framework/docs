---
title: "Policies y autorización de recursos"
description: "Autoriza acciones sobre usuarios y otros recursos con policies, registro en providers, inyección de dependencias y middleware."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Una policy agrupa decisiones sobre un recurso: consultar un perfil, modificar un registro propio o permitir la creación de una entidad. La autenticación identifica al solicitante; la policy decide si puede realizar una acción sobre ese recurso.

Los [roles y permisos](/es/authentication/authorization) expresan capacidades generales. Una policy puede utilizarlos y añadir condiciones como la propiedad de un registro. Cada habilidad es un método elegido por tu aplicación; no hay una lista automática de acciones CRUD.

Piensa en dos preguntas distintas: «¿puede gestionar usuarios?» es una capacidad general; «¿puede editar **este** usuario?» depende también del registro. Una policy recibe la identidad que hace la petición y el recurso afectado para resolver la segunda pregunta. No carga el registro, no guarda cambios y no sustituye al login.

Usa tu modelo `User`, conexión, sesión y reglas de acceso actuales. Esta policy aplica una decisión sobre ese recurso, no exige crear un modelo, migración o login nuevos. Adapta el import y los nombres de capacidades a tu dominio. La matriz de identidades del final es una comprobación opcional para comparar un propietario con otro usuario; no concede permisos por sí sola al controlador principal.

El recorrido es: guardar la policy, registrarla al arrancar, cargar un `User` en el controlador y exigir su habilidad antes de devolver o modificar información. Los nombres `view`, `update` y `create` son convenciones elegidas para este tutorial, no métodos especiales que aparezcan automáticamente en cada modelo.

## Crear una policy

Crea `app/policies/user_policy.py`:

```python
from app.models.user import User
from orionis.auth import Policy
from orionis.auth.contracts.authenticatable import IAuthenticatable
from orionis.auth.contracts.manager import IAuthManager


class UserPolicy(Policy):
    """Authorize access to user records and class-level creation."""

    def __init__(self, auth: IAuthManager) -> None:
        """
        Store the injected authorization dependencies.

        Parameters
        ----------
        auth : IAuthManager
            Request-aware authentication and authorization manager.

        Returns
        -------
        None
            Complete the authorization operation.
        """
        self.auth = auth

    async def view(
        self,
        identity: IAuthenticatable,
        member: User,
    ) -> bool:
        """
        Allow the owner or an identity with user viewing permission.

        Parameters
        ----------
        identity : IAuthenticatable
            Authenticated identity requesting the operation.
        member : User
            User record targeted by the operation.

        Returns
        -------
        bool
            Whether the identity may perform the operation.
        """
        if identity.getAuthIdentifier() == member.getAuthIdentifier():
            return True
        return await self.auth.can("users.view")

    async def update(
        self,
        identity: IAuthenticatable,
        member: User,
    ) -> bool:
        """
        Allow the owner or an identity with user update permission.

        Parameters
        ----------
        identity : IAuthenticatable
            Authenticated identity requesting the operation.
        member : User
            User record targeted by the operation.

        Returns
        -------
        bool
            Whether the identity may perform the operation.
        """
        if identity.getAuthIdentifier() == member.getAuthIdentifier():
            return True
        return await self.auth.can("users.update")

    async def create(
        self,
        identity: IAuthenticatable,
        resource: type[User],
    ) -> bool:
        """
        Require permission to create user records.

        Parameters
        ----------
        identity : IAuthenticatable
            Authenticated identity requesting the operation.
        resource : type[User]
            User class targeted by the creation ability.

        Returns
        -------
        bool
            Whether the identity may perform the operation.
        """
        return await self.auth.can("users.create")
```

Esta policy protege el modelo `User` del proyecto:

- `view` permite consultar el propio perfil o utilizar el permiso `users.view` para consultar otros.
- `update` permite modificar el propio perfil o utilizar `users.update` para modificar otros.
- `create` recibe la **clase** `User` y exige `users.create`. No necesita un usuario ya creado.

Los permisos se conceden mediante `PermissionRegistrar` como se explica en [Roles y permisos](/es/authentication/authorization). Heredar de `Policy` no crea esos permisos ni los asigna automáticamente.

### Firma y dependencias

Las habilidades reciben exactamente `identity` y `resource`, en ese orden. `identity` es la identidad autenticada; `resource` es la instancia o clase que pasaste al evaluador.

La policy admite inyección **por constructor**; en este ejemplo recibe `IAuthManager`. Orionis construye una instancia nueva por evaluación en el ámbito actual. Las habilidades se invocan directamente: no declares parámetros de dependencias adicionales en ellas.

Una habilidad puede ser `def` o `async def`. Debe devolver el booleano `True` para permitir la acción; un objeto verdadero, `1` o una respuesta HTTP no sustituyen ese resultado. Una policy decide acceso; el controlador realiza la operación y genera la respuesta.

## Registrar la policy

Crea `app/providers/authorization_provider.py`:

```python
from app.models.user import User
from app.policies.user_policy import UserPolicy
from orionis.container.providers.service_provider import ServiceProvider
from orionis.support.facades import Auth


class AuthorizationProvider(ServiceProvider):
    """Register user authorization rules during application startup."""

    async def boot(self) -> None:
        """
        Register the user policy on the shared authorizer.

        Returns
        -------
        None
            Complete the authorization operation.
        """
        Auth.registerPolicy(User, UserPolicy)
```

`Auth.registerPolicy()` es síncrono. La fachada se importa desde `orionis.support.facades`.

Los providers del directorio predeterminado `app/providers` se descubren al iniciar la aplicación. Si utilizas registro explícito, incorpóralo en `bootstrap/app.py` **antes de** `app.create()`:

```python
from app.providers.authorization_provider import AuthorizationProvider


app.withProviders(AuthorizationProvider)
```

Integra estas líneas en el bootstrap existente; `app` es la instancia de `Application` ya configurada. No registres la policy dentro de cada petición.

La implementación predeterminada de `IAuthorizer` expone `registry()`. Su `PolicyRegistry.policyFor(clase_del_recurso)` devuelve la clase de policy seleccionada según el MRO del recurso o `None`. `bindings()` devuelve una copia superficial de los registros explícitos. Los proveedores de la aplicación pueden usar `Auth.registerPolicy()` directamente.

El registro relaciona una clase de recurso con una clase que implemente `IPolicy`; `Policy` ya implementa ese contrato. Al buscar una policy también se recorren las clases base del recurso, por lo que una subclase puede utilizar la policy de su antecesor. Registrar una nueva asociación reemplaza la anterior para ese tipo.

Inspecciona el registro del autorizador predeterminado después de registrar la política del modelo User.

```python
registry = authorizer.registry()
registered = registry.bindings()
user_policy = registry.policyFor(User)
assert user_policy is UserPolicy
```

## Autorizar un recurso en un controlador

Guarda `app/http/controllers/member_controller.py`:

```python
from app.models.user import User
from orionis.auth.contracts.manager import IAuthManager
from orionis.http import JSONResponse


class MemberController:
    """Authorize access before returning member data."""

    def __init__(self, auth: IAuthManager) -> None:
        """
        Store the injected authorization dependencies.

        Parameters
        ----------
        auth : IAuthManager
            Request-aware authentication and authorization manager.

        Returns
        -------
        None
            Complete the authorization operation.
        """
        self.auth = auth

    async def show(self, user_id: int) -> JSONResponse:
        """
        Load and authorize the requested member before exposing data.

        Parameters
        ----------
        user_id : int
            Identifier extracted from the route.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        member = await User.find(user_id)
        if member is None:
            return JSONResponse({"message": "User not found."}, status_code=404)
        await self.auth.authorizeResource("view", member)

        return JSONResponse({
            "id": member.id,
            "name": member.name,
        })

    async def capabilities(
        self,
        user_id: int,
        auth: IAuthManager,
    ) -> JSONResponse:
        """
        Require viewing access before reporting update capabilities.

        Parameters
        ----------
        user_id : int
            Identifier extracted from the route.
        auth : IAuthManager
            Request-aware authentication and authorization manager.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        member = await User.find(user_id)
        if member is None:
            return JSONResponse({"message": "User not found."}, status_code=404)
        await auth.authorizeResource("view", member)

        return JSONResponse({
            "can_update": await auth.allows("update", member),
            "cannot_update": await auth.denies("update", member),
        })
```

`show` carga el usuario solicitado, exige acceso antes de exponer sus datos y devuelve únicamente `id` y `name`. `capabilities` exige primero poder consultar el perfil y devuelve si puede modificarse.

El constructor demuestra inyección de `IAuthManager`; `capabilities` demuestra la misma dependencia mediante inyección de método.

En `routes/api.py`:

```python
from app.http.controllers.member_controller import MemberController
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route


Route.get(
    "/members/{user_id:int}",
    [MemberController, "show"],
).authGuard("token").middleware(AuthenticateTokenMiddleware)

Route.get(
    "/members/{user_id:int}/capabilities",
    [MemberController, "capabilities"],
).authGuard("token").middleware(AuthenticateTokenMiddleware)
```

Prueba con un [token personal](/es/authentication/personal-access-tokens) del solicitante:

```bash
curl "http://localhost:8000/members/7" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Accept: application/json"

curl "http://localhost:8000/members/7/capabilities" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Accept: application/json"
```

Usa un `user_id` existente y la URL mostrada por el servidor. La selección explícita `.authGuard("token")` mantiene estas rutas en PAT independientemente de `AUTH_API_GUARD`. En rutas web puedes utilizar el mismo controlador con `AuthenticateSessionMiddleware`.

El parámetro `{user_id:int}` llega al controlador como entero. El controlador busca el modelo con `User.find()` y responde `404` expresamente si devuelve `None`; el router y la policy no lo recuperan automáticamente por el nombre del parámetro. `findOrFail()` lanza una excepción ORM: por sí sola no garantiza una respuesta HTTP `404` en el manejador predeterminado.

### La misma API desde la fachada

También puedes utilizar el servicio mediante `Auth`. Guarda `app/http/controllers/own_profile_controller.py` y registra su acción en una ruta autenticada:

```python
from app.models.user import User
from orionis.http import JSONResponse
from orionis.support.facades import Auth


class OwnProfileController:
    """Authorize and return the authenticated member's profile."""

    async def __call__(self) -> JSONResponse:
        """
        Return the authorized response for the current request.

        Returns
        -------
        JSONResponse
            Response containing the authorized operation's result.
        """
        member = await User.find(Auth.identifier())
        if member is None:
            return JSONResponse({"message": "User not found."}, status_code=404)
        await Auth.authorizeResource("view", member)

        return JSONResponse({
            "id": member.id,
            "can_update": await Auth.allows("update", member),
        })
```

Para probarlo sin emitir un PAT, añade estas rutas a `routes/web.py`, que debe estar registrado como WEB en el bootstrap:

```python
from app.http.controllers.member_controller import MemberController
from app.http.controllers.own_profile_controller import OwnProfileController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route


Route.get("/account/policy-profile", OwnProfileController).middleware(
    AuthenticateSessionMiddleware,
)

Route.get(
    "/directory/members/{user_id:int}", [MemberController, "show"],
).middleware(AuthenticateSessionMiddleware)
```

Como comprobación HTTP opcional, usa el servidor, origen y login actuales con una cuenta de pruebas propia. El [formulario de referencia](/es/authentication/session-authentication#crear-un-formulario-y-un-controlador-de-acceso) solo es necesario si falta ese flujo. Abre `/account/policy-profile`: devuelve tu ID y `can_update=true` por propiedad. Usa ese ID en `/directory/members/{id}`. Para consultar un perfil ajeno necesitas `users.view` además de lo exigido por la credencial. Solo si elegiste la matriz opcional, alterna las sesiones del editor y reviewer para reproducir sus permisos concretos; no necesitas crear esas cuentas para usar una policy.

Para los endpoints API anteriores utiliza PAT, no la cookie WEB, y reemplaza `YOUR_TOKEN` y `7` en los comandos por la credencial del solicitante y un ID real. Si el PAT está restringido, debe incluir `view` para consultar y también `users.view` cuando no sea el propietario. Para consultar `/capabilities`, añade `update` y, para otros usuarios, `users.update`, si quieres que `can_update` sea `true`. Una credencial sin cabecera requerida obtiene `401`; una identidad cuyo token o policy no permite la operación obtiene `403`. Un ID que no existe produce `404` al cargar el recurso.

La [emisión PAT](/es/authentication/personal-access-tokens) del otro tutorial no prepara automáticamente estas cuentas ni estas capacidades: su seeder se dirige a Ada y su token solo contiene `reports.read`. Si eliges la variante API, concede `tokens.create` a la cuenta que emitirá desde un nuevo seeder autorizado y adapta el perfil fijo de `Auth.createToken()` en el controlador a `abilities=("view", "update", "create", "users.view", "users.update", "users.create")` para probar todos estos endpoints. Los permisos SQL `users.*` del reviewer siguen siendo necesarios; los scopes no los crean. Selecciona el perfil en código del servidor, no desde un payload arbitrario. Para empezar sin ese ajuste, utiliza las dos rutas WEB anteriores.

| Método | Uso |
| --- | --- |
| `await Auth.allows(ability, resource)` | Consulta si la policy permite la acción. |
| `await Auth.denies(ability, resource)` | Negación de `allows`. |
| `await Auth.authorizeResource(ability, resource)` | Continúa si hay acceso; lanza una excepción si falta. |

`allows` devuelve `False` para invitados. `authorizeResource` distingue la ausencia de identidad de la denegación de acceso. No confundas `authorize("users.update")`, que exige un permiso, con `authorizeResource("update", member)`, que ejecuta la policy de `member`.

Para modificar datos, autoriza antes de escribirlos. Por ejemplo, una acción que llame a `await member.update(...)` debe ejecutar primero `await Auth.authorizeResource("update", member)`.

En el controlador de sesión exige permiso para emitir el token y comprueba por separado el acceso al miembro seleccionado.

```python
from orionis.support.facades import Auth

async def issue_member_reader(user_id: int):
    member = await User.findOrFail(user_id)
    await Auth.authorize("tokens.manage")
    await Auth.authorizeResource("view", member)
    return await Auth.createToken("member-reader", abilities=("view", "users.view"))
```

## Middleware para habilidades de clase

Cuando la decisión no depende de un registro existente, utiliza `RequirePolicyMiddleware`. Crea `app/http/middleware/can_create_members.py`:

```python
from app.models.user import User
from orionis.auth.middleware import RequirePolicyMiddleware


class CanCreateMembers(RequirePolicyMiddleware):
    """Require the class-level user creation ability."""

    ability = "create"
    resource = User
```

En `routes/api.py`, este endpoint proporciona los campos de un formulario solo a quien puede crear usuarios:

```python
from app.http.middleware.can_create_members import CanCreateMembers
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.http import JSONResponse
from orionis.support.facades import Route


async def member_creation_form() -> JSONResponse:
    """
    Return the fields available after class-level authorization.

    Returns
    -------
    JSONResponse
        Response containing the authorized operation's result.
    """
    return JSONResponse({"fields": ["name", "email", "password"]})


Route.get("/members/create", member_creation_form).authGuard("token").middleware(
    AuthenticateTokenMiddleware,
    CanCreateMembers,
)
```

El middleware evalúa `UserPolicy.create(identity, User)`. No crea el usuario ni procesa un formulario: la acción protegida hace su trabajo después de que se conceda acceso.

El middleware nativo recibe siempre la **clase** indicada en `resource`; no ofrece un callback para cargar modelos desde parámetros de ruta. Para `update`, `view` u otras habilidades que necesiten un registro, carga la instancia en el controlador y llama a `authorizeResource` allí.

Las mismas clases pueden aplicarse a grupos de rutas. Mantén el middleware de autenticación antes de la comprobación de policy; consulta [Middleware de autenticación](/es/authentication/middleware).

## Interceptar decisiones con before

La clase base `Policy` define `async before(identity, ability)` y devuelve `None`. Puedes sobrescribirlo para una condición común a todas las habilidades.

Este ejemplo de clase base deniega las operaciones a cuentas inactivas; una policy concreta puede heredar de ella y declarar sus habilidades:

```python
from orionis.auth import Policy
from orionis.auth.contracts.authenticatable import IAuthenticatable


class ActiveAccountPolicy(Policy):
    """Reject abilities for inactive identities."""

    async def before(
        self,
        identity: IAuthenticatable,
        ability: str,
    ) -> bool | None:
        """
        Deny abilities for an inactive account.

        Parameters
        ----------
        identity : IAuthenticatable
            Authenticated identity requesting the operation.
        ability : str
            Public ability requested by the authorizer.

        Returns
        -------
        bool | None
            Whether access is allowed, or None to evaluate the ability.
        """
        if not getattr(identity, "active", False):
            return False
        return None
```

El ejemplo utiliza el atributo `active` del modelo `User` predeterminado y deniega si la identidad no lo expone. `IAuthenticatable` no exige ese atributo; adapta la condición a tu modelo.

| Retorno de `before` | Efecto |
| --- | --- |
| `None` | Ejecuta el método de la habilidad solicitada. |
| `True` | Permite sin ejecutar esa habilidad. |
| `False` | Deniega sin ejecutar esa habilidad. |

`before` debe ser asíncrono; el evaluador siempre lo espera. Recibe la identidad y el nombre de la habilidad, sin el recurso. No conviertas un rol llamado `admin` en una excepción implícita: si tu aplicación necesita ese comportamiento, decláralo expresamente en su lógica de policy.

El límite de una credencial se comprueba **antes** del hook. Un `before` que devuelve `True` no puede ampliar las habilidades de un token restringido.

Estas restricciones también se aplican a los scopes de [JWT](/es/authentication/jwt), publicados como abilities en su contexto de autenticación. Un rol de administrador o un hook permisivo no puede saltarse ese límite.

## Policies y tokens personales

El nombre de habilidad también está limitado por `abilities`. Con un token restringido, `allows("update", member)` solo llega a la policy si el token contiene exactamente `"update"`.

La policy decide después. En `UserPolicy`:

- Para modificar el perfil propio, la condición de propiedad permite el acceso si la credencial permite `update`.
- Para modificar el perfil de otro usuario, se exige además `Auth.can("users.update")`. El usuario debe poseer ese permiso y el token restringido debe incluir también `users.update`.

Por tanto, para ese segundo caso el token necesita `["update", "users.update"]` y el usuario necesita `users.update`. Las habilidades no son comodines ni crean permisos. Un token sin restricciones, con `abilities=None`, deja decidir a la policy utilizando la autorización de su identidad.

Para JWT se aplican los mismos dos niveles. La [guía de autorización JWT](/es/authentication/jwt-authorization) usa el scope `update` para el caso del perfil propio. La ruta que reciba ese JWT debe seleccionar `.authGuard("jwt")` y exigir `AuthenticateJwtMiddleware`; el bloque API de esta página está fijado a PAT. Para permitir la edición ajena, incorpora también `users.update` al catálogo `auth.jwt.allowed_scopes`, emite ambos scopes desde un flujo autorizado y conserva el permiso SQL de la identidad. Cambiar el catálogo no añade scopes a JWT ya emitidos.

No existe una comprobación automática de un permiso llamado `update` además de la policy: ese permiso solo se exige si tu código llama a `can` o `authorize` para él.

## Consultar una policy desde las vistas

Pasa la instancia `member` a la plantilla. El global `auth()` permite consultar la misma policy y Jinja espera automáticamente su resultado:

```jinja
{% if auth().check() %}
  {% if auth().allows("update", member) %}
    <a href="/members/{{ member.id }}/edit">Edit profile</a>
  {% endif %}
{% endif %}
```

`/members/{id}/edit` representa una ruta que debes definir en tu aplicación. Mantén la comprobación en el endpoint que modifica el usuario; la plantilla solo decide qué elementos muestra.

## Flujo de autorización

```mermaid
flowchart TD
    accTitle: Evaluación de una policy de autorización
    accDescr: La identidad y las abilities se comprueban antes del hook y de la habilidad; el resultado debe permitir explícitamente la operación.
    A[Authenticated request] --> B[Load resource or select its class]
    B --> C[authorizeResource or RequirePolicyMiddleware]
    C --> D{Credential permits the ability?}
    D -->|No| X[403 Forbidden]
    D -->|Yes or unrestricted| E[Find registered policy]
    E --> F[Build fresh policy with constructor dependencies]
    F --> G[await before identity and ability]
    G --> H{Hook verdict}
    H -->|False| X
    H -->|True| Y[Continue authorized operation]
    H -->|None| I[Call ability with identity and resource]
    I --> J{Result is True?}
    J -->|No| X
    J -->|Yes| Y
```

El flujo comienza después de resolver la identidad. `authorizeResource` y el middleware nativo rechazan al invitado antes de evaluar la policy.

Las clases de policies se registran y su búsqueda se reutiliza; las instancias se construyen de nuevo para cada evaluación. Así, una dependencia inyectada pertenece al ámbito vigente. No guardes el usuario actual en atributos de servicios globales.

El evaluador comprueba que el contexto conserve la misma instancia de identidad al terminar el hook o la habilidad. Si se invalida la identidad durante un `await`, una respuesta positiva anterior no concede acceso. Después de una transición de autenticación, consulta de nuevo el contexto actual.

## Denegaciones y errores de configuración

- **Sin identidad:** `authorizeResource` o el middleware lanzan `AuthenticationException`. El manejador HTTP predeterminado devuelve `401` para esa excepción. El middleware previo de autenticación de sesión puede redirigir al navegador al login antes de llegar a esta comprobación.
- **Identidad sin acceso:** lanzan `AuthorizationException`, que el manejador predeterminado convierte en `403`.
- **Policy sin registrar:** se lanza `PolicyNotFoundException` cuando la evaluación llega a buscarla.
- **Habilidad ausente:** se lanza `PolicyNotFoundException` si `before` delega y el método no existe. Un hook que concede o deniega no necesita ejecutar ese método.
- **Nombre privado o inválido:** `allows` devuelve `False` para nombres que no son identificadores Python, comienzan con `_` o son `before`.
- **Middleware sin `ability` o `resource`:** se lanza `AuthConfigurationException`.

Las excepciones de tu lógica o de sus dependencias se propagan al [manejador HTTP de excepciones](/es/http/exceptions); un error al evaluar una policy no equivale a un booleano `False`. Consulta [Configuración y guards](/es/authentication/configuration-and-guards) para resolver la identidad y [Roles y permisos](/es/authentication/authorization) para administrar capacidades.

### Preparar identidades para probar la policy

**Comprobación opcional.** Usa cuentas de pruebas propias que ya existan o prepara esta matriz reservada si necesitas exactamente sus dos identidades y permisos. No ejecutes seeders globales ni migres otra vez un esquema ya preparado solo para llamar a una policy.

Para probar ambos caminos, crea `database/seeders/s0000000003_member_authorization.py` con una secuencia libre posterior a tus seeders de cuentas. Este seeder crea una cuenta reservada nueva `reviewer@example.com` y le asigna un rol con los tres permisos utilizados por la policy. Es una inicialización de confianza por consola; no permite que un visitante se asigne permisos.

Configura temporalmente `AUTHZ_REVIEWER_PASSWORD` en el `.env` local con una contraseña propia de al menos 12 caracteres. Sustituye el marcador; el código lo rechaza:

```dotenv
AUTHZ_REVIEWER_PASSWORD=str:YOUR_UNIQUE_LOCAL_PASSWORD
```

```python
from app.models.user import User
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.database.seeders.seeder import Seeder
from orionis.environment import Env
from orionis.support.facades import DB, DateTime, Hash

MIN_DEMO_LENGTH = 12
DEMO_PLACEHOLDER = "YOUR_UNIQUE_LOCAL_PASSWORD"


class MemberAuthorizationSeeder(Seeder):
    """Prepare a second account for cross-user policy decisions."""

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
        Create a reserved reviewer and grant member management permissions.

        Returns
        -------
        None
            Persist the reviewer and its role assignments.

        Raises
        ------
        ValueError
            If the password is invalid or a reserved account or role already exists.
        """
        role = "docs_policy_member_manager"
        if await User.where("email", "reviewer@example.com").exists():
            message = "Choose an unused policy demonstration email address."
            raise ValueError(message)
        if await DB.table("roles").where("name", role).exists():
            message = "Choose an unused policy demonstration role name."
            raise ValueError(message)
        password = Env.get("AUTHZ_REVIEWER_PASSWORD", None)
        if (
            not isinstance(password, str)
            or len(password) < MIN_DEMO_LENGTH
            or password == DEMO_PLACEHOLDER
        ):
            message = "Set AUTHZ_REVIEWER_PASSWORD to at least 12 characters."
            raise ValueError(message)
        now = DateTime.now()
        await DB.table("roles").insert(
            {
                "name": role,
                "created_at": now,
                "updated_at": now,
            },
        )
        reviewer = await User.create(
            {
                "name": "Member reviewer",
                "email": "reviewer@example.com",
                "password": await Hash.make(password),
                "active": True,
            },
        )
        if reviewer.id is None:
            message = "The demonstration account was not persisted."
            raise RuntimeError(message)
        await self.registrar.grantToRole(
            role,
            "users.view",
            "users.update",
            "users.create",
        )
        await self.registrar.assignRole(reviewer, role)
```

Ejecuta `uv run orionis seed` desde la raíz. Elimina la variable de contraseña inicial después de crear la cuenta y conserva `.env` fuera de Git. Rechaza cuentas o roles previos antes de conceder permisos; elige nombres libres de forma coherente. Ejecútalo mediante SeederRunner para que su transacción revierta el SQL fallido. El INSERT estricto del rol también rechaza una reserva concurrente mediante UNIQUE. Los seeders aplicados no se repiten: nuevos cambios de permisos requieren otro seeder o un servicio administrativo autorizado.

Con una sesión sin restricciones adicionales, estos son los resultados esperados sobre el perfil del editor:

| Solicitante | `view(editor)` | `update(editor)` | `create(User)` |
| --- | --- | --- | --- |
| Editor, propietario y sin permisos `users.*` | `True`, por propiedad. | `True`, por propiedad. | `False`. |
| Reviewer con `docs_policy_member_manager` | `True`, por `users.view`. | `True`, por `users.update`. | `True`, por `users.create`. |
| Otra cuenta sin esos permisos | `False`. | `False`. | `False`. |
| Invitado | `False`; exigirlo produce `401`. | `False`. | `False`. |

`docs_policy_member_manager` no es un nombre reservado. El acceso ajeno resulta de sus permisos, no de comparar el nombre del rol dentro de la policy. Si quitas `users.update` del rol, el reviewer deja de poder modificar al editor en las peticiones posteriores; el editor conserva la posibilidad de modificar su propio perfil porque esa es la regla de propiedad elegida.
