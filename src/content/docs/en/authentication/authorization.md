---
title: "Roles and permissions"
description: "Create roles and permissions, manage assignments, and check capabilities with Auth, dependency injection, and middleware."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Authentication answers **who is making the request**. Authorization answers **what that identity may do**. A successful login or a valid token does not automatically grant access to every operation.

A **permission** represents a capability named by your application, such as `articles.publish`. A **role** groups permissions, such as `docs_editor`. A user may hold several roles and direct permissions; their permissions combine both sources. For decisions about a particular record, use [policies](/en/authentication/policies).

This guide creates an editorial account, groups two permissions in a role, grants another permission directly, and inspects the result during a request. These names belong to your application; writing `docs_editor` or `admin` does not activate framework behavior.

| Part | Example | Where it is defined or used |
| --- | --- | --- |
| Identity | `editor@example.com` | Persisted record of the `User` model. |
| Permission | `articles.publish` | Name your code requires before publishing. |
| Role | `docs_editor` | Group of permissions assigned to one or more identities. |
| Credential | Session, PAT or JWT | Identifies the caller; a restricted token adds a capability ceiling. |
| Check | `Auth.can(...)` or middleware | Decides access during the authenticated request. |

A permission and a role are stored separately. Creating a permission grants it to nobody; attaching it to a role does not assign that role to every user. All three operations appear below.

## Required model and tables

The default `app.models.user.User` model includes `Authenticatable` for authentication and `Authorizable` for owning roles and permissions. These are separate responsibilities: an identity may authenticate without supporting role-based authorization.

`Authorizable` provides `getAuthorizableType()` and `getAuthorizableId()`. Operations use `PermissionRegistrar` rather than methods such as `assignRole()` on the model.

Use the identity model, schema and SQL connection already configured. Check the contracts below and adapt only missing components. The query and administration examples integrate into your current controllers and require no replacement `users` table, seeded editor or rebuilt login. The matrix at the end prepares synthetic data only when you choose to check its exact results.

Only if this storage is missing, prepare the following five internal tables with `auth:migrate`:

| Table | Contents |
| --- | --- |
| `permissions` | Unique permission names. |
| `roles` | Unique role names. |
| `model_has_permissions` | Direct permissions assigned to an identity. |
| `model_has_roles` | Roles assigned to an identity. |
| `role_has_permissions` | Permissions shared by a role. |

Configure the default SQL connection and run from the application root:

```bash
uv run orionis auth:migrate
```

The command respects the SQL prefix, preserves existing records, and also prepares personal access tokens and password recovery. When [JWT](/en/authentication/jwt) is enabled with a private key, it also creates its refresh tables on the configured connection. It needs no application migrations for these tables and writes no migration history. Identity and its migration remain in the application, as do capability names, assignments, and policies: the command does not insert roles, permissions, or administrator accounts. Prepare only missing framework tables and review pending application changes separately; when upgrading an existing project, [retain its applied migrations](/en/database/migrations#authentication-storage).

Identity relationships store `model_type` and `model_id`. The identifier must belong to a persisted identity and support an `int`, `str`, or `UUID` value. By default, the type is the Python class path; you may set a stable value with `AUTHORIZABLE_TYPE` on the model. Keep that value once assignments exist: changing it changes the key used to find those relationships.

In a permission audit, identify the model and its key together. Check the policy before returning account details.

```python
from orionis.support.facades import Auth

async def audit_key(member):
    await Auth.authorizeResource("view", member)
    return member.getAuthorizableType(), member.getAuthorizableId()
```

## Inspect the current request's authorization

Integrate this controller into the existing application and use its current session. Permission and role names are example capabilities; use those defined by your domain. Querying them neither creates them nor grants access. The optional seeder at the end only reproduces the matrix’s concrete response.

Save this controller in `app/http/controllers/access_controller.py`:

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

`Auth` and the injected `IAuthManager` contract access the same service. Permission queries are asynchronous because they may need to load assignments from the database.

In `routes/api.py`:

```python
from app.http.controllers.access_controller import AccessController
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route


Route.get("/access", AccessController).authGuard("token").middleware(
    AuthenticateTokenMiddleware,
)
```

Call `/access` using the token described in [Personal access tokens](/en/authentication/personal-access-tokens). Explicit `.authGuard("token")` keeps these examples on PAT when the application's default API guard is JWT. To use the controller with a browser session, register its route in `routes/web.py` and apply `AuthenticateSessionMiddleware`.

To start without issuing a token, also add this route to `routes/web.py`:

```python
from app.http.controllers.access_controller import AccessController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route


Route.get("/editorial/access", AccessController).middleware(
    AuthenticateSessionMiddleware,
)
```

As an optional check of the matrix, sign in as the seeder’s `editor@example.com` through the existing login and open `/editorial/access` on the current origin. Do not start another server or change its port. An alternative owned test account reports its own current assignments. The browser sends its cookie automatically; do not add Bearer. With the synthetic account and no additional assignments, the response includes:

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

For API `/access`, use that account's PAT with the capabilities you want to inspect, following [token issuance](/en/authentication/personal-access-tokens). A PAT restricted to `articles.view` retains `is_editor=true` but returns `can_publish=false`: role membership does not remove credential restrictions. Run these methods inside a controller or service invoked during a request; importing `Auth` in a standalone Python file does not sign in a user or publish an identity.

The [PAT guide](/en/authentication/personal-access-tokens) starts with Ada, requires `tokens.create` in its issuance controller, and issues only `reports.read`. To test this page's articles, grant `tokens.create` to the editorial account through a trusted seeder and adapt `Auth.createToken()` **on the server** to `abilities=("articles.view", "articles.publish", "reports.export")`. To test administration, also include `users.manage-access` only for an account already holding that SQL permission. If the previous seeder was applied, create another with a new sequence. Do not accept an arbitrary client scope list or reuse the unchanged reports PAT: it cannot publish articles. The WEB walkthrough above needs no PAT issuance.

| Query | Result |
| --- | --- |
| `await Auth.can(name)` | Whether the current credential may use that permission. |
| `await Auth.cannot(name)` | The inverse of `can`. |
| `await Auth.canAny(names)` | Whether it grants at least one. |
| `await Auth.canAll(names)` | Whether it grants all of them. |
| `await Auth.hasRole(name)` | Whether the identity belongs to the role. |
| `await Auth.authorization()` | An `IAuthorizationSnapshot` (the built-in implementation is `AuthorizationSnapshot`) with permissions, roles and credential limits. |

Guests receive `False` for permission or role queries. A role does not inherit permissions from another role; an identity does receive permissions from its assigned roles. Permission names do not match by prefix either: `articles.*` does not automatically grant `articles.publish`.

For an authenticated identity, `canAny([])` returns `False` and `canAll([])` returns `True`. Guests receive `False` for both. Supply a nonempty collection when requiring a capability; an empty list is not a valid access restriction.

### Require a capability

A boolean query lets you adapt an interface. To stop an operation when authorization is missing, call `authorize()` before performing it:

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

`authorize` neither returns a response nor publishes anything. It continues when the permission exists, raises `AuthenticationException` for a guest, and raises `AuthorizationException` when an authenticated identity lacks access. The default HTTP handler converts those exceptions into `401` and `403`, respectively. Earlier session authentication middleware may redirect a browser to login before this check is reached.

Choose a check according to the decision you need:

| Need | Operation |
| --- | --- |
| Report membership of a group | `await Auth.hasRole("docs_editor")`. It does not authorize a restricted credential's operation. |
| Show or hide an action | `await Auth.can("articles.publish")`. Returns a boolean. |
| Stop an action without permission | `await Auth.authorize("articles.publish")`, before writing or sending data. |
| Decide access to a specific record | `await Auth.authorizeResource("update", member)` through a [policy](/en/authentication/policies). |

Without identity, requiring a permission produces `401`; with identity but insufficient permission or scope it produces `403`. WEB session middleware can redirect guests to login. A `404` when loading a user means the record does not exist; it is not a permission denial.

## Assign and revoke access from a controller

Save `app/http/controllers/editorial_access_controller.py`:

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

In `routes/api.py`:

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

The administrator needs `users.manage-access` and, when using a restricted token, the token must include that same capability. The user identified by `user_id` receives the assignments; they do not become the identity executing this request.

Revoking `reports.export` removes its **direct** assignment. If the user also receives it through a role, that permission remains available. Removing `docs_editor` removes that membership and its inherited permissions, preserving direct permissions and those provided by other roles.

### Change a role's permissions

Changing a role affects every identity holding it. Save this service in `app/services/editorial_permissions.py`; it replaces publication permission with review permission. Inject and call it from a seeder or controller already authorized to change that role. Saving the file does not execute `update()` or create a console command:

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

`revokeFromRole` removes the relationship, not the record in `permissions`. Revoking an unknown role or permission does not create an assignment or any missing names.

### Replace a user's list of roles

`assignRole` adds roles; it does not replace previous assignments. When replacement is needed, combine the available operations in an application service. Save `app/services/user_roles.py`:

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

`UserRoles.replace()` belongs to this example; it is not a native framework API. It reads the existing roles, removes unwanted ones, and adds missing ones inside a transaction. An empty tuple removes all roles; direct permissions remain. If your application allows concurrent changes to the same user, coordinate them according to your database's guarantees.

For example, a controller may receive this service through method injection and assign only `docs_reviewer`:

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

Save it in `app/http/controllers/replace_member_roles_controller.py` and register its action behind the appropriate authentication middleware. The example uses an application-defined list: when roles come from the payload, validate that list and authorize which roles the caller may assign before invoking the service.

### Inspect another identity's access

`Auth.can()` always checks the current request. To build an administrative screen showing another user's assignments, receive `IPermissionRepository`:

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

Save `app/http/controllers/member_access_controller.py` and register its action in an authenticated route with a `{user_id:int}` parameter. `loadFor()` returns direct **and** inherited permissions, followed by the user's roles. It does not apply any token limits belonging to that user or authenticate them. It also does not separate each permission's individual source.

Expose the previous two controllers by adding to `routes/api.py`:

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

The `GET` inspects persisted assignments and the `POST` performs the example's replacement with `docs_reviewer`; it does not accept an arbitrary client role list. In both cases authenticate the operator using its PAT, which must allow `users.manage-access`, and use the target user's `user_id`. The earlier `grant` and `revoke` methods attach and detach both the role and the direct permission. Receiving an ID in a URL never grants powers to the visitor.

| Desired change | Call inside an authorized service or seeder |
| --- | --- |
| Assign a role | `await registrar.assignRole(member, "docs_editor")` |
| Remove that role | `await registrar.removeRole(member, "docs_editor")` |
| Give a direct permission | `await registrar.givePermissionTo(member, "reports.export")` |
| Remove a direct permission | `await registrar.revokePermissionFrom(member, "reports.export")` |
| Add or remove a role permission | `grantToRole` / `revokeFromRole`, as in `EditorialPermissions`. |

After committing a change, inspect another request: persisted assignments change when the transaction commits, but a snapshot already loaded in the current request is not recomputed.

## Middleware for routes and groups

Save these classes in `app/http/middleware/article_access.py`:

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

`RequirePermissionMiddleware` requires all permissions by default; `requires_all=False` accepts any one of them. `RequireRoleMiddleware` accepts any listed role by default; `requires_all=True` requires all of them.

Authentication must run first. This route uses the `PublishArticleController` shown above, saved in `app/http/controllers/publish_article_controller.py`:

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

Apply the same classes to a group using `Route.group(middleware=[...], routes=[...])`. See [Authentication middleware](/en/authentication/middleware) for registration and ordering across levels.

Permission middleware also evaluates credential limits. Role middleware rejects credentials with restricted `abilities` even when the user belongs to the role: express API conditions as permissions or policies when using limited tokens.

Group existing actions in the web routes file. Issue a restricted token only in the authorized session action.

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

## Use permissions in a view

The `auth()` global exposes the authentication service. Jinja automatically awaits asynchronous queries:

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

The `/articles/new` link represents an application route. Hiding a link improves the interface; also protect the endpoint with middleware or `Auth.authorize()`.

## Permissions and token limits

For permissions, effective authorization is:

```text
(direct permissions ∪ permissions from roles) ∩ credential abilities
```

When `abilities=None`, the credential does not narrow the identity's permissions. An empty collection allows none. Adding a name to a token never grants a permission that its owner lacks.

This intersection applies to personal tokens and the scopes published as abilities by the [JWT guard](/en/authentication/jwt). Assignments are loaded for the current identity; they are not automatically embedded in the signed token. Guard selection and requiring authentication remain separate controls.

For a restricted credential, interpret `Auth.can("articles.publish")` as follows:

| Does the identity hold the permission, directly or through a role? | Does the credential include `articles.publish`? | Result |
| --- | --- | --- |
| Yes. | Yes. | `True`. |
| Yes. | No. | `False`. |
| No. | Yes. | `False`: scope does not create a SQL permission. |
| No. | No. | `False`. |

JWT always uses explicit scopes. Even a JWT containing the whole catalog remains a restricted credential for `RequireRoleMiddleware`, which rejects it. You can inspect membership with `Auth.hasRole()`, but protect the operation with a permission or policy. The [roles, permissions and JWT walkthrough](/en/authentication/jwt-authorization) demonstrates this using `report_reader` and `reports.read`.

`snapshot.permissions` shows the identity's permissions before applying token restrictions. Use `snapshot.can(name)` or `Auth.can(name)` to decide access. `hasRole()` describes membership and does not prove that a token may perform an operation.

## When assignments are read

The first authorization query loads an immutable snapshot for the current context; later queries reuse it. Changing the database does not recalculate a snapshot already loaded in the same request. Verify changes with a new authenticated request.

This allows repeated checks without repeatedly loading roles and permissions. Do not store a request's snapshots or identities in global services for reuse between users.

For ownership or record-specific decisions, continue with [Policies and resource authorization](/en/authentication/policies). Identity and guard settings are documented in [Configuration and guards](/en/authentication/configuration-and-guards).

## Create roles and grant permissions

**Optional data matrix.** Skip this seeder when checking your current accounts, roles and permissions. The preceding controllers show the service operations; adapt their fixed capabilities to your authorization policy and keep the already authenticated account. Run this matrix only with unused reserved names after reviewing all pending seeders; `seed` does not select this file alone.

`PermissionRegistrar` is already registered in the container. Receive it through a constructor or a method parameter that the framework invokes.

A seeder is initialization code run through the console with access to application services. It is not an endpoint and does not run on each login. Save this file as `database/seeders/s0000000002_editor_authorization.py`, choosing an unused sequence in your project. It reserves a new `editor@example.com` account and two new role names, rejecting collisions before assigning privileges. Choose unused names consistently if those belong to your application already.

Before the first run, set `AUTHZ_EDITOR_PASSWORD` in your local `.env` to your own password of at least 12 characters. The example rejects the literal placeholder below; replace it, keep the file outside Git, and remove this variable after creating the account:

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

Run this seeder through `uv run orionis seed` on the identity/authorization connection after reviewing pending files. `SeederRunner` supplies its transaction; an error rolls back this seeder's SQL work. The role insert is deliberately strict: its database UNIQUE constraint rejects a collision occurring after the preflight instead of attaching permissions to a role somebody else created. Existing business accounts and role memberships are not adopted.


The example:

1. Rejects existing account/role names, validates the initial password, hashes it with `Hash.make()`, and inserts a new active `User`.
2. Inserts the two reserved roles with enforced unique names. Existing permission names may be reused without changing their other assignments.
3. Attaches `articles.view` and `articles.publish` to the role. Missing permissions are created automatically.
4. Prepares `docs_reviewer` with `articles.review` for the later role-replacement example, without assigning it to the editor yet.
5. Assigns `docs_editor` to the user.
6. Grants `reports.export` directly to the user, without adding it to the role.

Run these commands from the application root, in order:

```bash
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

`migrate` creates the model table from application migrations; `auth:migrate` prepares framework relationships; `seed` runs pending seeders. The last command discovers every file in the directory, not only this example, and tracks applied seeders. Editing an applied seeder does not run it again: change existing data through a new seeder with a new sequence or an authorized administration service. Do not reset the database merely to repeat an assignment.

This seeder grants the `docs_editor` role, inherited permissions `articles.view` and `articles.publish`, and direct permission `reports.export`. It does not grant `users.manage-access`: publishing and managing somebody else's assignments are separate responsibilities. To test the administration controllers below, explicitly grant that permission to the operator through an authorized seeder. For example, add `await self.registrar.givePermissionTo(editor, "users.manage-access")` to the previous `run()` **before its first execution** only if that account should manage access.

Names must be nonempty strings without leading or trailing whitespace, with at most 255 characters. Repeating an assignment is idempotent. The name `admin` or a permission named `full_access` has no special privileges by itself; explicitly define the capabilities you will check.

Registrar methods may perform several writes. A call accepting several names is not a complete business transaction by itself. Validate and authorize every name before changing assignments, and use an explicit transaction when they must be applied together. SQL failures other than a duplicate assignment propagate.
