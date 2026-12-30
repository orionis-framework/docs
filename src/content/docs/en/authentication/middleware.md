---
title: "Authentication and access middleware"
description: "Resolve identities and require sessions, tokens, permissions, roles, or policies before running controllers."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Authentication middleware resolves or requires an identity. Authorization middleware checks whether that identity may perform an operation. They run before the controller and can end a request with a redirect or error response.

Import classes from `orionis.auth.middleware` and register classes rather than parameterized instances. The general [HTTP middleware guide](/en/http/middleware) covers creation, global registration, and chaining; this page focuses on authentication components.

## Prepare the examples

Apply these middleware to the routes and groups your application already has. Keep its provider, model, login and origin; check authenticated access with a valid session or credential belonging to an owned account. Guest checks need no sign-in. Ada and the permission seeder at the end are an optional matrix for exact results, not middleware prerequisites.

Integrate only the pieces needed into the current files. The table separates application code from optional verification data; it is not a required creation order:

| File | Responsibility |
| --- | --- |
| `app/http/controllers/access_examples_controller.py` | Return a profile, reports, or the guest offer. |
| `routes/web.py` | Register the profile and offer within the browser flow. |
| `database/seeders/s20261215000001_middleware_access.py` | Optional: assign permissions and roles to the synthetic Ada account when choosing its verification matrix. |
| `app/http/middleware/can_read_reports.py` | Declare the permission required by a report route. |
| `routes/api.py` | Register the PAT group and, when JWT is enabled, its separate endpoint. |
| `app/http/middleware/editors_only.py` | Restrict a browser area to the `docs_middleware_editor` role. |

Keep the WEB and API files already registered by the existing bootstrap’s `app.withRouting(...)`; add a registration only when the needed file is missing. Integrate routes into their current files. As an optional check, `uv run orionis route:list` shows URLs and methods; try them on the server and origin already in use, without starting another instance. A directory name does not add `/api` to URLs.

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

## Resolve identity and require authentication

For ordinary WEB routes, the kernel runs `StartSessionMiddleware`, `CSRFTokenMiddleware`, and `ResolveSessionIdentityMiddleware`. Ordinary API routes select `ResolveTokenIdentityMiddleware` or `ResolveJwtIdentityMiddleware` through `.authGuard("token" | "jwt")` or `auth.api_guard` (`AUTH_API_GUARD`, default `token`). The selector is configured when registering the route; it is not a client argument. Resolving identity lets a guest continue: a route does not become private merely by belonging to `routes/web.py` or `routes/api.py`.

| Middleware | Behavior |
| --- | --- |
| `ResolveIdentityMiddleware` | Uses the selected or default guard and continues with an identity or guest. |
| `ResolveSessionIdentityMiddleware` | Resolves session and remember-me credentials; allows guests. The kernel adds it to WEB. |
| `ResolveTokenIdentityMiddleware` | Resolves the Bearer token; allows guests. The kernel adds it to API when the selected guard is `token`. |
| `ResolveJwtIdentityMiddleware` | Allows guests without Bearer; validates a presented access JWT and rejects an invalid one with `401`. The kernel adds it to API when the selected guard is `jwt`. |
| `AuthenticateMiddleware` | Requires identity using the context's guard or the default. |
| `AuthenticateSessionMiddleware` | Requires an identity from the `session` guard. |
| `AuthenticateTokenMiddleware` | Requires an identity from the `token` guard. |
| `AuthenticateJwtMiddleware` | Requires an identity from the `jwt` guard and an enabled JWT profile. |
| `GuestMiddleware` | Allows session guests and restricts login/registration pages to them. |

There is no need to repeat resolvers already supplied by the kernel. Use `Authenticate*` on private routes and `GuestMiddleware` on pages intended only for guests.

Identity context belongs to the request. Resolving the same guard again reuses its result; an authenticated request cannot replace it with another guard. Define endpoints in the appropriate WEB or API context and choose the matching middleware. A request already assigned to JWT cannot switch guards even as a guest, and another resolved guard cannot switch to JWT. The kernel rejects middleware conflicting with the route's JWT selection during startup.

A route allowing guests keeps the ordinary WEB or API profile. `.public()` has a different meaning: it skips automatic session, CSRF and identity setup while retaining global checks and explicitly attached middleware. Do not use it to bypass CSRF on endpoints accepting cookies. `.public(enabled=False)` keeps the ordinary profile inside a public group.

In `routes/api.py`, keep the status check public and select the token guard only for the private action. Both handlers belong to your application.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

### Separate three access questions

For `GET /api/reports`, the flow will be:

1. **Resolve:** the kernel selects PAT and looks up the Bearer's owner. Without a valid credential, PAT leaves the context as a guest.
2. **Authenticate:** `AuthenticateTokenMiddleware` requires an identity; a guest receives `401` and the controller does not run.
3. **Authorize:** `CanReadReports` requires the effective `reports.read` permission; an identity unable to read reports receives `403`.
4. **Respond:** only then does the framework call the controller's `reports` method and return `200`.

A status route allowing guests may need only the first step. A private route needs the second. A restricted operation, such as reading internal reports, also needs the third. Do not attach every resolver to one route: select the mechanism it will use.

## Protect a browser route

Create `app/http/controllers/access_examples_controller.py`. Its actions are reused in the following examples:

```python
from orionis.http import JSONResponse, Response, response
from orionis.support.facades import Auth


class AccessExamplesController:
    """Serve responses for the protected middleware examples."""

    async def profile(self) -> JSONResponse:
        """
        Return the identifier bound to the current request.

        Returns
        -------
        JSONResponse
            Authenticated request identifier.
        """
        return response.json({"user_id": Auth.identifier()})

    async def reports(self) -> JSONResponse:
        """
        Return the reports protected by route middleware.

        Returns
        -------
        JSONResponse
            Reports returned after access checks succeed.
        """
        return response.json({"reports": ["Monthly report"]})

    async def guestOffer(self) -> Response:
        """
        Return the offer restricted to session guests.

        Returns
        -------
        Response
            Text inviting the guest to create an account or sign in.
        """
        return response.text("Create an account or sign in.")
```

In `routes/web.py`:

```python
from app.http.controllers.access_examples_controller import AccessExamplesController
from orionis.auth.middleware import AuthenticateSessionMiddleware, GuestMiddleware
from orionis.support.facades import Route

Route.get(
    "/account/profile",
    [AccessExamplesController, "profile"],
).middleware(AuthenticateSessionMiddleware)

Route.get(
    "/guest-offer",
    [AccessExamplesController, "guestOffer"],
).middleware(GuestMiddleware)
```

With an authenticated session, `GET /account/profile` returns that request's identifier. A guest making a normal browser navigation receives `302` to `auth.session.redirect_to`, configured as `/login` in the project file. A client requesting JSON or making an AJAX request receives `401`. With `redirect_to=None`, the browser also receives `401`.

`GuestMiddleware` allows guests to visit `/guest-offer`. It redirects signed-in browser users to `auth.session.home`; for JSON/AJAX it produces `403`. A subclass can set `redirect_to` to use another destination.

**Compiled [Inertia pages](/en/inertia/forms)** use browser redirects for both the initial document and subsequent Inertia visits. With `auth.session.redirect_to="/login"`, a guest requesting JSON from the ordinary profile route above gets `401`. If the same session expires on a protected Inertia page, its next visit redirects to `/login`, even over XHR. A signed-in visitor to an Inertia page restricted to guests follows the configured home redirect. This behavior applies to the built-in `AuthenticateMiddleware`, `AuthenticateSessionMiddleware` and `GuestMiddleware` on those pages. Custom middleware keeps its own behavior.

`Authenticate*` middleware applies `Cache-Control: no-store, private` to responses it returns. The `cache_control` class attribute can change that header, or use `None` to omit its application.

### Check guest and signed-in browser behavior

Using your existing server origin (`http://127.0.0.1:8000` is only a sample), open `/guest-offer` in a window without a session: it should display the invitation. Open `/account/profile` in that same window: the project's `redirect_to="/login"` sends you to login. To see a JSON authentication error, run:

```bash
curl --header "Accept: application/json" http://127.0.0.1:8000/account/profile
```

Expect `401`. Then sign in through the [session guide's form](/en/authentication/session-authentication) and return to `/account/profile` in that browser: expect `200` and `{"user_id": ...}`. The cookie retained by the browser is the credential; opening another terminal with `curl` does not automatically share that cookie. Once authenticated, `/guest-offer` redirects to the configured home destination.

## Require a token and permission for a group

### Declare the permission middleware

Create `app/http/middleware/can_read_reports.py`:

```python
from typing import ClassVar

from orionis.auth.middleware import RequirePermissionMiddleware


class CanReadReports(RequirePermissionMiddleware):
    """Require the reports.read permission within the credential's scope."""

    permissions: ClassVar[tuple[str, ...]] = ("reports.read",)
    requires_all: ClassVar[bool] = True
```

Register the group in `routes/api.py`:

```python
from app.http.controllers.access_examples_controller import AccessExamplesController
from app.http.middleware.can_read_reports import CanReadReports
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route

Route.group(
    prefix="/api",
    middleware=[AuthenticateTokenMiddleware, CanReadReports],
    routes=[
        Route.get("/reports", [AccessExamplesController, "reports"]).authGuard("token"),
    ],
)
```

The order expresses two requirements: `AuthenticateTokenMiddleware` requires a valid credential, then `CanReadReports` requires `reports.read`. Only then does `AccessExamplesController.reports` run. The identity must have that permission, and a restricted token must include it in its abilities.

Guests receive `401`. A valid identity without the effective permission receives `403`. Declaring `reports.read` on a token does not grant that permission to its owner. [Roles and permissions](/en/authentication/authorization) explains creation, assignment, and revocation.

The same middleware can be attached to an individual route with `.middleware(AuthenticateTokenMiddleware, CanReadReports)`. Groups avoid repeating the list on each endpoint. See [routing](/en/http/routing) for groups and middleware inheritance.

### Test the PAT group

Check the group with an existing PAT from an owned account whose permissions and abilities include `reports.read`. Only if no suitable credential exists, follow [PAT issuance](/en/authentication/personal-access-tokens) with an authorized session. The optional Ada matrix also requires its explicit assignments. Replace `YOUR_PERSONAL_ACCESS_TOKEN` with the entire secret, never its SQL identifier or digest. In PowerShell use `curl.exe` if `curl` resolves to another command.

```bash
curl --header "Accept: application/json" --header "Authorization: Bearer YOUR_PERSONAL_ACCESS_TOKEN" http://127.0.0.1:8000/api/reports
```

With the seeders applied and that credential, expect `200` and `{"reports":["Monthly report"]}`. Repeat without `Authorization`: expect `401`. Issuing a PAT with `abilities=()` or without `reports.read` makes the same authenticated account receive `403`. The role assignment and token contents are separate conditions.

### Select JWT on an API endpoint

After configuring the [optional JWT profile](/en/authentication/jwt), register both selection and the authentication requirement in `routes/api.py`:

```python
from app.http.controllers.access_examples_controller import AccessExamplesController
from app.http.middleware.can_read_reports import CanReadReports
from orionis.auth.middleware import AuthenticateJwtMiddleware
from orionis.support.facades import Route

Route.get(
    "/jwt/middleware-reports",
    [AccessExamplesController, "reports"],
).authGuard("jwt").middleware(AuthenticateJwtMiddleware, CanReadReports)
```

`.authGuard("jwt")` selects the preceding identity resolution, `AuthenticateJwtMiddleware` requires identity and `CanReadReports` enforces the effective permission. The route must be HTTP API without `.public()`. Adding only the middleware does not change the kernel's selector; an incompatible combination prevents startup. An invalid JWT is not retried as PAT. The user needs `reports.read` and its JWT scopes must allow it.

This example uses `/jwt/middleware-reports` to coexist with `/jwt/reports` from the JWT tutorial. With that tutorial's issued read access token, the new route should also return `200`; without access it returns `401`.

The [JWT authorization walkthrough](/en/authentication/jwt-authorization) lets you test a role-inherited permission, a direct permission, scope restrictions, and resource ownership separately. Follow it after completing issuance: a valid signature resolves identity but does not replace these checks.

## Permissions, roles, and policies

| Middleware | Subclass configuration |
| --- | --- |
| `RequirePermissionMiddleware` | Nonempty `permissions` tuple; `requires_all=True` requires all, while `False` allows any. |
| `RequireRoleMiddleware` | Nonempty `roles` tuple; `requires_all=False` allows any, while `True` requires all. |
| `RequirePolicyMiddleware` | `ability` names the ability; `resource` is the resource class registered with a policy. |

These classes check the current context; they do not replace the guard. Declare requirements in importable classes such as `CanReadReports`. Route files do not use aliases such as `"auth:token"` or middleware objects constructed with parameters.

To restrict a WEB area to an editorial role, create `app/http/middleware/editors_only.py`:

```python
from typing import ClassVar

from orionis.auth.middleware import RequireRoleMiddleware


class EditorsOnly(RequireRoleMiddleware):
    """Require editorial role membership for unrestricted credentials."""

    roles: ClassVar[tuple[str, ...]] = ("docs_middleware_editor",)
    requires_all: ClassVar[bool] = False
```

This page's seeder already assigned `docs_middleware_editor` to Ada. Register this route in `routes/web.py`, using the controller created above:

```python
from app.http.controllers.access_examples_controller import AccessExamplesController
from app.http.middleware.editors_only import EditorsOnly
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route

Route.get(
    "/editor/reports",
    [AccessExamplesController, "reports"],
).middleware(AuthenticateSessionMiddleware, EditorsOnly)
```

Sign in as Ada and open `/editor/reports`: expect `200`. Without a session, `AuthenticateSessionMiddleware` applies first; with another account lacking `docs_middleware_editor`, the role middleware denies access with `403`. The [roles and permissions guide](/en/authentication/authorization) explains managing these assignments.

For tokens with restricted abilities, require a specific capability through permissions or policies: `RequireRoleMiddleware` rejects these credentials even when their owner belongs to the role. Membership must not broaden a restricted credential's scope.

`RequirePolicyMiddleware` evaluates an ability against the resource **class**, suitable for `create` or `viewAny`. For checks on a particular row, load it in the controller and use `await Auth.authorizeResource(...)`. [Policies](/en/authentication/policies) covers registration, both cases, and dependency injection.

After the route middleware, authorize the concrete member before updating it.

```python
from orionis.support.facades import Auth

await Auth.authorizeResource("update", member)
await member.update({"name": "Ada"})
```

## Diagnose a protected route

Investigate the flow in execution order. Do not change every guard or disable checks just to obtain `200`.

1. **Confirm route and method.** Run `uv run orionis route:list`. A `404` commonly points to a URL, prefix, method, or unregistered file, before any authorization decision.
2. **Confirm the mechanism.** WEB uses session. API uses `auth.api_guard` unless the route overrides it. Check for `.public()`: it skips automatic identity resolution. `.authGuard("jwt")` selects JWT; it does not require login by itself.
3. **Investigate `401`.** For session, retain the cookie created during login and check account eligibility. For PAT, send the entire issued secret in one Bearer header and check expiration/revocation. For JWT, use the access token, correct keys/configuration, and a valid lifetime; refresh belongs only in the renewal body. Duplicate JWT Authorization headers return `400`.
4. **Investigate `403`.** Check the persisted permission assignment to the user or role. Then check abilities/scopes: both sides must allow `reports.read`. For policies, also check the particular resource. An administrator role does not automatically enlarge a restricted token.
5. **Investigate browser failures.** A `302` may be the ordinary guest redirect. A `419` on form submission requires the cookie and CSRF token from the same session; do not switch to `.public()` to hide it.

| Tutorial check | Expected result |
| --- | --- |
| `GET /account/profile`, browser without a session | `302` to login when that destination is configured. |
| The same URL with `Accept: application/json`, without a session | `401`. |
| `GET /api/reports`, without PAT | `401`. |
| Ada's valid PAT with `reports.read` after applying the seeder | `200` with reports. |
| Valid PAT with empty abilities, even though Ada has the role | `403`. |
| `GET /editor/reports`, Ada's session after applying the seeder | `200`; a token with restricted abilities cannot pass role middleware. |

Observe state through the [identity diagnostic route](/en/authentication#inspect-the-current-identity), which returns flags and an identifier without serializing the whole user. Keep tokens, cookies, and passwords out of error responses. Restart the server after changing configuration or keys.

## Order in the protected examples

```mermaid
flowchart TD
    accTitle: Orionis access profiles and middleware
    accDescr: WEB routes restore session and CSRF; the API route selects PAT before requiring its permission.
    W["WEB route /account/profile"] --> S["Restore session"]
    S --> C["Check CSRF when applicable"]
    C --> I["ResolveSessionIdentityMiddleware"]
    I --> A["AuthenticateSessionMiddleware"]
    A --> WC["Controller if authenticated"]
    WC --> R["Apply cookies and save session"]
    P["API route /api/reports"] --> T["ResolveTokenIdentityMiddleware"]
    T --> AT["AuthenticateTokenMiddleware"]
    AT --> M["CanReadReports: effective reports.read permission"]
    M --> PC["Controller if authorized"]
```

Checks may stop execution before the controller. See [HTTP exceptions](/en/http/exceptions) for HTTP failures. Response, header, and session guides explain their respective behavior; authentication adds access requirements to that flow.

### Create the permission that the route will check

**Optional assignments for Ada.** If existing accounts already have equivalent capabilities, keep their assignments and adapt the group’s permission name. This seeder deliberately modifies authorization for the session guide’s synthetic account and rejects foreign role names; do not run it against a business account.

The name `reports.read` is an application decision: Orionis does not know this permission beforehand. Create the following seeder in `database/seeders/s20261215000001_middleware_access.py`, using an available sequence after the session guide's account seeder. Do not reuse the name of a seeder your database has already applied.

```python
from app.models.user import User
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.database.seeders.seeder import Seeder
from orionis.support.facades import DB, DateTime


class MiddlewareAccessSeeder(Seeder):
    """Assign the permissions and roles used by the middleware lesson."""

    def __init__(self, registrar: PermissionRegistrar) -> None:
        """
        Store the permission registrar supplied by the container.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing roles, permissions and their assignments.

        Returns
        -------
        None
            Store the injected registrar for the seeder run.
        """
        self.registrar = registrar

    async def run(self) -> None:
        """
        Grant report reading and editorial membership to the demo account.

        Returns
        -------
        None
            Persist the demonstration account's access assignments.

        Raises
        ------
        ValueError
            If the session tutorial's account has not been created.
        """
        user = await User.where("email", "ada@example.com").first()
        if user is None:
            message = "Run the session demo account seeder before this seeder."
            raise ValueError(message)

        roles = ("docs_middleware_report_reader", "docs_middleware_editor")
        if await DB.table("roles").whereIn("name", roles).exists():
            message = "Choose unused middleware demonstration role names."
            raise ValueError(message)
        now = DateTime.now()
        await DB.table("roles").insert(
            [{"name": role, "created_at": now, "updated_at": now} for role in roles],
        )
        await self.registrar.grantToRole(
            "docs_middleware_report_reader",
            "reports.read",
        )
        await self.registrar.assignRole(
            user,
            "docs_middleware_report_reader",
            "docs_middleware_editor",
        )
```

Run this seeder through `uv run orionis seed` on the identity/authorization connection after reviewing pending files. `SeederRunner` supplies its transaction; an error rolls back this seeder's SQL work. The role insert is deliberately strict: its database UNIQUE constraint rejects a collision occurring after the preflight instead of attaching permissions to a role somebody else created. Existing business accounts and role memberships are not adopted.


The seeder finds Ada, creates its reserved role `docs_middleware_report_reader`, adds `reports.read` to that role, and assigns `docs_middleware_report_reader` and `docs_middleware_editor` to the user. The strict insert creates `docs_middleware_editor`; that second role is used in the WEB example below. The seeder does not create passwords, sign in, or change its password; it deliberately changes that account's authorization assignments.

After saving the file, run:

```bash
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

`seed` discovers all pending seeders. If `ada@example.com` is missing, this example stops with a message asking you to run the session seeder first. Repeating assignments does not duplicate roles or permissions. Preserve the project's existing migrations and data.

These grants deliberately modify the account created in the [session tutorial](/en/authentication/session-authentication#local-account). Confirm it is your exercise account before running this seeder; change the address consistently if it is not. This guide owns its distinct role names and rejects a pre-existing reservation, so it does not broaden another guide's role.
