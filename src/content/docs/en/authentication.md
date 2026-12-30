---
title: "Introduction to authentication"
description: "Authenticate users with sessions, personal tokens or optional JWT and apply Orionis middleware, roles, permissions and policies."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Orionis separates **authentication**, which identifies the user making a request, from **authorization**, which decides whether that user may perform an operation. A signed-in user may still lack permission to publish, manage accounts, or modify somebody else's resource.

The `Auth` facade and container contracts expose both mechanisms to controllers and services. Identity belongs to the request context; shared services consult that context when used.

## Understand the terms before writing code

Think of a library: presenting a membership card identifies a person; borrowing a book depends on their permissions. In an application, a valid credential identifies the user and authorization checks decide which operations that user may perform.

| Term | Meaning in this guide |
| --- | --- |
| **Identity** | The user retrieved by the framework, usually a record from the `User` model. A guest has no authenticated identity. |
| **Credential** | The proof presented by the client, such as a session cookie or Bearer token. Do not send the password on every API request. |
| **Guard** | The component that knows how to check one credential type and find its identity. `session`, `token`, and `jwt` are guard names. |
| **Session** | State stored on the server. After login, the browser retains the cookie needed to recover that session. |
| **PAT** | *Personal Access Token*: a random secret whose digest is stored in SQL. The server looks up that record during authentication and can revoke it. |
| **JWT** | *JSON Web Token*: a signed access token containing verifiable data about a short access grant. Its signature protects integrity; its contents can be read. Renewal uses a different secret called a refresh token. |
| **Bearer** | A way to send a token in `Authorization: Bearer ...`. Anyone holding the secret can use it; both PAT and access JWT use this header format. |
| **Middleware** | A check that runs before the controller, such as requiring login or a permission. |
| **Permission and role** | A permission names an action, such as `reports.read`. A role groups permissions, such as `report_reader`. Writing either name in a route does not create it. |
| **Ability or scope** | An additional credential restriction. Even when a token includes `reports.read`, its owner must also have that permission. |

**Authentication** answers “who is making the request?”. **Authorization** answers “may that identity do this?”. Resolving the user does not protect a route by itself: require an identity and, where needed, authorization.

## Choose an authentication flow

| Need | Native mechanism | First guide |
| --- | --- | --- |
| Sign in through a browser and submit forms | `session` guard, HTTP sessions, and CSRF. | [Session authentication](/en/authentication/session-authentication) |
| Call an API with a stored, revocable credential | `token` guard and personal token sent as Bearer. | [Personal access tokens (PAT)](/en/authentication/personal-access-tokens) |
| Use short-lived access JWTs with rotating renewal | `jwt` guard, optional dependency and persistent refresh state. | [JWT and refresh](/en/authentication/jwt) |
| Recover an account or confirm its email | Password broker and registration/verification routes. | [Account recovery and verification](/en/authentication/account-recovery) |

Remember-me extends session login through an optional persistent credential. Token abilities restrict a credential's scope; roles, permissions, and policies determine its owner's authorization.

In `routes/api.py`, keep the status check public and select the token guard only for the private action. Both handlers belong to your application.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

## Inspect the current identity

Import the facade from `orionis.support.facades`. `Auth.check()`, `guest()`, `user()`, `identifier()`, and `context()` are synchronous operations.

Create `app/http/controllers/auth_status_controller.py`:

```python
from orionis.http import JSONResponse, response
from orionis.support.facades import Auth


class AuthStatusController:
    """Expose the current request's authentication state."""

    async def show(self) -> JSONResponse:
        """
        Report identity metadata without disclosing credentials.

        Returns
        -------
        JSONResponse
            Authentication flags, identifier and selected guard.
        """
        return response.json({
            "authenticated": Auth.check(),
            "guest": Auth.guest(),
            "identifier": Auth.identifier(),
            "guard": Auth.context().guard,
        })
```

In `routes/api.py`, registered in the application's routing configuration:

```python
from app.http.controllers.auth_status_controller import AuthStatusController
from orionis.support.facades import Route

Route.get("/authentication/status", [AuthStatusController, "show"])
```

In separate session controller actions, pass validated login fields and check permissions before returning the account. Call the last action only on a CSRF-protected POST.

```python
from orionis.support.facades import Auth

async def sign_in(email: str, password: str):
    return await Auth.attempt({"email": email, "password": password})

async def can_edit(member):
    if Auth.user() is None or not await Auth.can("users.update"):
        return False
    await Auth.authorizeResource("update", member)
    return True

async def sign_out():
    await Auth.logout()
```

### Test the route step by step

1. Save both files above. When `routes/api.py` already exists, append the route to its contents; preserve its other routes.
2. Check that `bootstrap/app.py` registers `api="routes/api.py"` in its existing `app.withRouting(...)` call. Without that registration, the file is not loaded as API.
3. Run `uv run orionis route:list` and find `GET /authentication/status`. The URL does not receive an automatic `/api` prefix.
4. Use the origin of your current running application. Only if that server is stopped, start it through its normal launch command; this local HTTP invocation is an example, not a required second process or port:

```bash
uv run orionis serve
```

5. Send a request without credentials from another terminal. In PowerShell, use `curl.exe` if `curl` resolves to a different command:

```bash
curl --header "Accept: application/json" http://127.0.0.1:8000/authentication/status
```

This first check does not need an account: it should return `200` with the guest JSON shown below. To see an authenticated identity, complete [PAT issuance](/en/authentication/personal-access-tokens) and send its entire secret in the `Authorization` header. Do not put a JWT refresh token in that header.

With the default `token` API guard and no credentials, `GET /authentication/status` returns:

```json
{
  "authenticated": false,
  "guest": true,
  "identifier": null,
  "guard": "token"
}
```

This route permits guests so it can report their state, without marking it `.public()`. On a non-public API route, the kernel resolves the guard selected by `.authGuard(...)` or `auth.api_guard`, which uses PAT by default. An invalid credential can reject the request before the controller runs. `.public()` routes skip automatic resolution. Session cookies belong to the WEB flow. Require identity with the corresponding middleware, as explained in [Middleware](/en/authentication/middleware).

`Auth.user()` returns the authenticated model or `None`. Expose only the data a response needs. To declare the dependency explicitly, inject `IAuthManager` from `orionis.auth.contracts.manager`; the session guide includes constructor and method examples.

Operations that perform asynchronous work must be awaited, such as `await Auth.attempt(credentials)`, `await Auth.logout()`, `await Auth.can("reports.read")`, and `await Auth.authorizeResource("update", resource)`. Each guide identifies the corresponding signature.

## Authentication and authorization on a protected route

```mermaid
flowchart TD
    accTitle: Authentication and authorization of a request
    accDescr: Identity resolution precedes authentication requirements and permission or policy checks before controller execution.
    A["Request to a protected endpoint"] --> B["Resolve credential through the guard"]
    B --> C{"Is there a valid identity"}
    C -->|No| D["401 or WEB login redirect"]
    C -->|Yes| E["Check required permission or policy"]
    E --> F{"Is access authorized"}
    F -->|No| G["403"]
    F -->|Yes| H["Run the controller action"]
    H --> I["Return the response"]
```

A **role** groups permissions, for example `editor`. A **permission** expresses a capability such as `reports.read`. A **policy** evaluates an ability against a class or specific row, for example whether a user owns a document.

Authentication does not automatically grant permissions. A capability declared on a token does not create privileges either: when a credential has restricted abilities, access must satisfy both the user's permissions and the credential's limits.

JWT scopes are explicit and use that same intersection. Revoking refresh prevents further renewal of its family, but an issued access JWT can remain valid until expiration plus clock leeway. The guard reloads the identity; middleware and controller checks evaluate current authorization. There is no access-JWT revocation list.

## Interpret the first results

| Result | Meaning | Check first |
| --- | --- | --- |
| `200` and `guest: true` on the status route | The route works and allows guests; no valid credential was resolved. | If expecting browser login, remember that this example is API and uses PAT by default. |
| `404` | That URL and method were not found. | Registration of `routes/api.py`, `route:list`, prefixes, and the server port. |
| `401` | The operation requires authentication or JWT verification rejected the credential. | Selected guard, complete Bearer header, expiration, and account status. |
| `302` to `/login` | A WEB route required a session from a guest browser. | Sign in and retain its cookie; this is not a permission failure. |
| `403` | An access check denied the operation. | The user's permission, role/policy, and ability or scope restrictions. Repeating the same login does not solve it. |
| `419` on a WEB form | The CSRF proof is missing or does not match that session. | The form token and cookie from the same session; retain both in the request. |

Investigate `401` by starting with the credential; investigate `403` by starting with authorization. The [middleware guide](/en/authentication/middleware#diagnose-a-protected-route) shows how to check each stage. Keep passwords, cookies, and tokens out of diagnostics.

## Documentation roadmap

- [Configuration and guards](/en/authentication/configuration-and-guards): `config/auth.py` options and mechanism selection.
- [Session authentication](/en/authentication/session-authentication): models, account creation, forms, login, logout, and remember-me.
- [Personal access tokens (PAT)](/en/authentication/personal-access-tokens): issue, use, inspect, and revoke personal credentials.
- [JWT and refresh](/en/authentication/jwt): optional activation, keys, scopes, issuance, renewal and revocation limits.
- [Access middleware](/en/authentication/middleware): resolve identity, require authentication, and restrict routes or groups.
- [Roles and permissions](/en/authentication/authorization): create, assign, check, update, and revoke access.
- [Resource policies](/en/authentication/policies): register rules and authorize operations on specific objects.
- [Recovery and verification](/en/authentication/account-recovery): password reset and email verification.

[HTTP sessions](/en/sessions), [password hashing](/en/cryptography/hashing), and [encryption](/en/cryptography/encryption) have their own menu categories. [Responses](/en/http/responses) and [HTTP exceptions](/en/http/exceptions) cover the results and failures produced by these flows.

## Prepare an application

**Conditional preparation.** Use this section only when the selected mechanism requires a contract or store your application does not yet provide. Inspecting identity or protecting an existing route does not require migrating again, seeding accounts or rebuilding its login.

Use your current HTTP application and identity provider. Inspect its existing user model, configured connection, login routes and bootstrap before adding authentication components. Preserve its environment and `APP_KEY`; no new skeleton or core installation is needed. Extend missing concerns, migrations or routes within the current design rather than copying a second model or login flow.

| File or directory | What you will prepare |
| --- | --- |
| `.env` and `config/database.py` | The SQL connection containing users and permissions. |
| `database/schemas/`, `database/migrations/` | Your application's columns and table creation. |
| `app/models/user.py` | The model representing each user. |
| `config/auth.py`, when present | The selected model and guard options. Without this file, core defaults apply. |
| `database/seeders/` | Demonstration accounts and permission assignments you choose to insert. |
| `bootstrap/app.py` | Registration of `routes/web.py` and `routes/api.py` through `app.withRouting(...)`. |
| `app/http/controllers/` and `routes/` | Actions and their URLs; add these guides' examples there. |

Use the SQL connection already configured for the identity provider. Do not redirect the application to another database for this walkthrough. A migration creates or changes tables; a seeder inserts data. These are separate steps.

When a prerequisite is missing, integrate it in this order:

1. Review the model and `auth` section in [Configuration and guards](/en/authentication/configuration-and-guards). The editable `config/auth.py` file is optional.
2. Only for missing identity/business structures, apply [project migrations](/en/database/migrations) for identity and business tables, then run [`auth:migrate`](/en/database/commands#auth-migrate) for internal authentication and authorization tables. Run seeders that need those tables afterward.
3. Use WEB routes for browser login and API routes for Bearer credentials. For JWT, install the extra, provision keys, and prepare storage as described in its guide.
4. Attach [access middleware](/en/authentication/middleware) to private routes.
5. Assign [roles and permissions](/en/authentication/authorization), or register [policies](/en/authentication/policies) for resource decisions.

The usual model is `app.models.user.User` with the `Authenticatable` and `Authorizable` concerns. The session guide includes its complete definition, account creation, and password hashing with the `Hash` facade.

The core provides tables for roles, permissions, their three relationships, personal access tokens, and password recovery. For a new database, run from the application root:

```bash
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

`auth:migrate` prepares seven tables on the default SQL connection and, for an enabled JWT issuer, adds two refresh tables on its configured connection. It respects configured names and prefixes and preserves existing records, but does not upgrade existing table structures. The identity model, its migration and business seeders remain in the application. Preparing tables does not create users or grant privileges. For existing projects, see [authentication storage setup](/en/database/migrations#authentication-storage) and the [JWT guide](/en/authentication/jwt).

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```
