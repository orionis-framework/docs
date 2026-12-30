---
title: "JWT permissions, roles, and policies"
description: "Check JWT permissions, roles, and scopes using complete routes, accounts, policies, and authorization tests in Orionis."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


This guide continues [JWT integration in your existing application](/en/authentication/jwt#jwt-controller). Add the following checks to the controller or service handling your current requests, using the identities, permissions and roles the project already manages. It does not depend on creating accounts with a seeder or running the other guide's console client. Reports use sample data; permissions come from the identity's current authorization, not from copying token claims.

Here you will verify **why a correctly signed credential can still receive 403**, check a role without ignoring scopes, and use a policy to prevent modifying another account.

## Follow an authorization decision

Reading reports requires three conditions:

1. The JWT guard recognizes the credential, validates signature, profile, and time, and resolves an eligible identity.
2. The account holds `reports.read`, directly or through a role.
3. This particular JWT includes `reports.read` in its scope.

Consider an existing account holding `reports.read` and `reports.export` through a role. If its JWT only includes `reports.read`, it **belongs to the role and can read, but cannot export using that token**. A scope does not add a missing permission, and a role does not bypass credential limits. The examples use `docs_jwt_report_reader` as a reference name; update it consistently if you use another current role.

| Check | Question | Usage |
| --- | --- | --- |
| `Auth.check()` | Is this request authenticated? | Synchronous; does not check a permission. |
| `await Auth.hasRole("docs_jwt_report_reader")` | Does the account hold this role in its current authorization? | Returns `bool`; neither blocks the request nor grants scopes. |
| `await Auth.can("reports.export")` | Do both the user's permission and credential scope allow it? | Returns `bool`; useful for reporting or branching. |
| `await Auth.canAny((..., ...))` | Is at least one listed permission allowed? | Returns `bool`; `canAll` requires every permission. |
| `await Auth.authorize("reports.export")` | Should this permission-protected operation continue? | Returns `None` on success or raises; it is not a boolean predicate. |
| `await Auth.authorizeResource("update", member)` | May this identity perform that ability on this resource? | Checks the `update` scope and then the registered policy. |

`can` and `hasRole` **do not stop a controller** when they return `False`. Enforce access with `authorize`, middleware, or a branch that explicitly denies it. Hiding a frontend button does not protect the operation.

Use nonempty lists when requiring permissions: for an authenticated identity, `canAny(())` returns `False` and `canAll(())` returns `True`, even if the JWT allows no capabilities. Guests receive `False` from both. An empty list is not a useful access control.

In the protected action, confirm that the guard resolved an identity before applying the policy.

```python
from orionis.support.facades import Auth

if Auth.check():
    await Auth.authorizeResource("update", member)
```

<a id="1-create-actions-that-inspect-and-enforce-permissions"></a>

<a id="jwt-authorization-controller"></a>

## 1. Integrate checks into the current controller

Add this module as `app/http/controllers/jwt_authorization_controller.py`, or incorporate its actions into your current authorization controller and adjust imports and routes. The `grant_response` helper comes from the first guide's issuance controller: import its actual location if you integrated it into another module. It separates informative inspection from actions requiring permission. The expanded issuance profile is selected by the server, not by a client-supplied scopes field.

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

Read the actions in this order:

- `inspect` can return `can_export_reports=false` with HTTP 200: it reports on **the current request**, rather than exporting anything.
- `export` calls `authorize` **before** building output. Without the permission or scope, the code returning rows never runs.
- `roleAndPermission` first requires `reports.read`, then additional role membership. The rule is **AND**, so the role never replaces capability authorization.
- `issueExpanded` is called through WEB: it requires `reports.export`, while the JWT service also requires a session and `tokens.create`. It issues fixed `reports.read`, `reports.export`, and `update` scopes. It creates a new pair and family; it does not expand an existing token.
- `rename` validates the name, loads the account, authorizes `update` on **that account**, then persists the change. The next step defines ownership.

### Why RequireRoleMiddleware is not used on these JWT routes

`RequireRoleMiddleware` **rejects credentials with restricted abilities**, and every JWT in this profile carries an explicit scope set. It therefore cannot replace `RequirePermissionMiddleware` for JWT, even though `Auth.hasRole()` correctly reports membership.

Normally protect the capability through permissions, as `/jwt/reports` does in the first guide: role-inherited permissions already participate. If a business rule additionally requires a particular role, `roleAndPermission` retains the permission and scope gate first, then adds role membership as another restriction. The [middleware guide](/en/authentication/middleware) shows native role middleware for browser session routes.

Do not add or accept a `roles` claim to bypass these rules. This JWT profile does not issue that claim and rejects claims outside its contract. `hasRole()` uses authorization for the owner Orionis resolves, not a client-declared list.

## 2. Authorize a specific account through a policy

A general permission does not determine which row may be changed. Create `app/policies/jwt_account_policy.py`:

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

`update` receives the identity and the `User` loaded by the controller. It returns `True` only for that identity's account. This policy allows changing your own name without a global `users.update` permission; that is the explicit example rule.

JWT requires **the `update` scope AND a true policy result**. The initial read-only token receives 403 even for its own account; the expanded profile can change its own account and receives 403 for another. Checking only that `user_id` is valid is insufficient; do not write to SQL before authorization.

If your current provider already registers policies, add `Auth.registerPolicy(User, JwtAccountPolicy)` there during `boot()`. The complete `app/providers/jwt_authorization_provider.py` module below is the alternative when a dedicated provider is needed:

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

In `bootstrap/app.py`, add this import and registration **before `app.create()`**. `app` is the instance already in that file; preserve its other providers and configuration.

```python
from app.providers.jwt_authorization_provider import JwtAuthorizationProvider


app.withProviders(JwtAuthorizationProvider)
```

Do not register the policy on every request. If you already have another `User` policy, incorporate the rule into that class: registering another binding for the same type replaces the previous one. See the [general policy guide](/en/authentication/policies) for registration, inheritance, and other abilities.

## 3. Register routes in the correct context

Append expanded issuance to `routes/web.py`; retain earlier routes and read-only issuance. This POST uses session cookies and CSRF, not access Bearer.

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

Append these routes to `routes/api.py`, preserving the previous endpoints:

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

The group shares its prefix and identity-requiring middleware. Each **route** selects `.authGuard("jwt")`; `Route.group()` is not a middleware constructor or an object supporting those chained methods. Additional permission and ownership checks start each protected action.

Reload the same application's processes through the project's usual workflow after integrating the actions and policy registration. These actions reuse its model and authorization storage; they do not require creating tables or running seeders. For the ownership example, `User` represents your current ORM model with an integer ID and `name` field: adapt the import and, for another ID type, change the controller annotation and route converter together.

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

<a id="4-verify-outcomes-without-assuming-identifiers"></a>

<a id="jwt-authorization-checks"></a>

## Optional verification of the sample matrix

You can verify the integration above with your own accounts, capabilities and current HTTP client. This section is **optional**: the following matrix uses the three accounts from the [optional local exercise](/en/authentication/jwt#jwt-optional-data) to reproduce exact outcomes with a token containing only `reports.read`. If you did not choose that exercise, skip its seeders and console client; keep the checks in your actions and verify your identities' actual permissions.

| Account | `hasRole("docs_jwt_report_reader")` | `can("reports.read")` | `can("reports.export")` | Read reports | Role AND permission rule |
| --- | --- | --- | --- | --- | --- |
| `jwt.reader@example.com` | `True` | `True` | `False`: missing scope. | 200 | 200 |
| `jwt.direct@example.com` | `False` | `True` | `False` | 200 | 403: missing role. |
| `jwt.no-reports@example.com` | `False` | `False`: missing permission. | `False` | 403 | 403 |

For the reader, `canAny(("reports.read", "reports.export"))` is `True` and `canAll(...)` is `False` with the initial token. With the expanded pair, both are `True`. Role-inherited permissions combine with the user's direct permissions; neither `admin` roles nor `full_access` permissions have an implicit bypass.

Create `app/console/commands/docs_try_jwt_authorization_command.py` beside the earlier `app/console/commands/docs_try_jwt_command.py`. It reuses the HTTP helpers, prompts for the reader's password and then `jwt.direct@example.com`'s password to obtain its actual ID. Both are the value you chose for `JWT_DEMO_PASSWORD`. It does not assume the reader has ID 1.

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

The first `Read grant` line shows HTTP 200 and an object with the real ID, `guard="jwt"`, `scopes=["reports.read"]`, true role membership, true reading, false exporting, `can_read_or_export=true`, and `can_read_and_export=false`. Subsequent results must be:

```text
Read grant /export: 403
Read grant /role-and-permission: 200
Read grant rename own account: 403
Expanded grant /export: 200
Expanded grant rename own account: 200
Expanded grant rename another account: 403
Direct permission without required role: 403
```

The rename 200 changes the reader's display name to `JWT Reader Updated`; the other account keeps its name. Expanded issuance neither changes the old JWT nor its scopes. Keep each pair separate and never mix access from one issuance with refresh from another.

## Diagnose a rejection

| Result | What to check |
| --- | --- |
| API 401 | Missing/invalid Bearer, expiration, signature, profile, key, or ineligible identity. Adding a role to a token does not fix these. |
| 403 with a valid JWT | Current permission, scope, and any required policy or additional role condition. Use `/jwt/authorization/me` to inspect your own credential. |
| Expanded issuance 403 | Session lacking `reports.export` or `tokens.create`. Signing in grants neither. |
| Issuance 419 | Missing session cookie or pre-login/invalid CSRF. Obtain `/jwt/csrf` again using the same WEB client. |
| Rename 422 | Missing `name`, wrong type, length outside 2–255, or additional fields. The action did not run. |
| Rename 404 | That account does not exist. An existing other account produces a policy 403. |
| Unregistered-policy error | Check the import, provider, and registration before `app.create()`. Do not turn configuration failures into allowed access. |

Decisions share an authorization snapshot within each request. Verify administrative role or permission changes with **another request**. Removing a capability can deny the next protected operation while the JWT signature remains valid; refresh revocation alone retains the expiration limit described in the [main guide](/en/authentication/jwt#rotation-concurrency-and-account-changes).
