---
title: "Personal access tokens"
description: "Issue Bearer credentials, protect API endpoints and manage their abilities, expiration and revocation."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


A personal access token authenticates an HTTP client without a browser session. The client sends the complete secret in `Authorization: Bearer …`; the `token` guard looks up its record and resolves its owner. Orionis uses **opaque** credentials with revocation and optional expiration. Their value is not a JWT payload and does not need decoding. Use the optional [JWT mechanism](/en/authentication/jwt) for signed access tokens and rotating refresh, with its own configuration and APIs.

The usual workflow is to sign in to the application, issue a token through an authorized operation, deliver it once and use it on protected API routes. [Sessions](/en/authentication/session-authentication), [guards](/en/authentication/configuration-and-guards) and [permissions](/en/authentication/authorization) explain the related components.

## Issue a token from the browser

Integrate these actions into the application’s credential controller. Use an existing authenticated session, that session’s CSRF proof and an identity authorized for `tokens.create`; grant that permission under the project’s actual policy. Creating Ada, another login or another database is unnecessary. If PAT storage or a test account is missing, use the conditional preparation at the end. Retain the existing origin, server and login routes.

This example issues a read-only token for seven days. Create `app/http/controllers/access_token_controller.py`:

```python
from orionis.http import JSONResponse, response
from orionis.support.facades import Auth, DateTime


class AccessTokenController:
    """Issue personal access tokens through an authorized browser operation."""

    async def store(self) -> JSONResponse:
        """
        Issue a seven-day token after authorizing the session identity.

        Returns
        -------
        JSONResponse
            One-time secret and public token metadata.
        """
        await Auth.authorize("tokens.create")

        issued = await Auth.createToken(
            "report-client",
            abilities=("reports.read",),
            expires_at=DateTime.now().add(days=7),
        )

        return response.json(
            {
                "token_type": "Bearer",
                "token": issued.plain_text,
                "metadata": issued.toDict(),
            },
            status_code=201,
            headers={"Cache-Control": "no-store"},
        )
```

Register issuance in `routes/web.py`:

```python
from app.http.controllers.access_token_controller import AccessTokenController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route

Route.post("/account/tokens", [AccessTokenController, "store"]).middleware(
    AuthenticateSessionMiddleware,
)
```

The route requires an authenticated session and retains CSRF protection from the WEB pipeline. The identity needs `tokens.create` to issue credentials and `reports.read` to use the report endpoint below. These are example application permissions: assign them through the [permission registrar](/en/authentication/authorization).

`Auth.createToken()` uses the current identity as owner. Its optional `tokenable=` argument selects another `IAuthorizable` object from code that has already authorized that operation; it does not independently decide whether the caller may manage that owner. A PAT- or JWT-authenticated request cannot issue another PAT through this method, even with an explicit `tokenable=`. Issuance requires an authorized operation; supplying an explicit owner does not replace that check.

| Argument | Purpose | Default |
| --- | --- | --- |
| `name` | Required non-empty label of up to 255 characters. | No default. |
| `tokenable` | Explicit owner implementing `IAuthorizable`. | Current request identity. |
| `abilities` | Collection of names restricting the credential. A string is not accepted as a collection. | `None`, no additional restriction. |
| `expires_at` | Explicit expiration datetime. | `None`, applies `auth.tokens.expiration`. |

The collection accepts at most 256 non-empty names of up to 255 characters each; duplicates are removed. Do not use `"*"` as a wildcard: abilities use exact name comparisons.

### What the client receives and what is stored

`NewAccessToken` has two properties:

- `plain_text`: the secret delivered to the client, available only in the issuance result.
- `access_token`: an immutable `AccessToken` entity containing the identifier, owner, name, abilities and timestamps.

`issued.toDict()` returns `{"access_token": …}` metadata without `plain_text`. Its `repr()` also omits the secret. Access `issued.plain_text` explicitly when delivering it and avoid logging it. Do not pass the issuance object to a generic serializer that inspects its attributes: that could include `plain_text`.

The secret is generated by `secrets.token_urlsafe(secret_bytes)`. Send the entire value: it does **not** use an `id|secret` format. The database stores only its 64-character SHA-256 digest, alongside `tokenable_type`, `tokenable_id`, `abilities`, `expires_at`, `expires_at_us`, `last_used_at`, `revoked_at` and creation/update timestamps. There is no operation to recover the secret later.

## Use it on an API route

Create `app/http/controllers/token_report_controller.py`. This example uses method injection: `IAuthManager` exposes the same operations as the `Auth` facade.

```python
from orionis.auth.contracts.manager import IAuthManager
from orionis.http import JSONResponse, response


class TokenReportController:
    """Serve reports and revoke the current personal access token."""

    async def index(self, auth: IAuthManager) -> JSONResponse:
        """
        Return reports after enforcing the effective permission.

        Parameters
        ----------
        auth : IAuthManager
            Authentication manager using the active request context.

        Returns
        -------
        JSONResponse
            Reports associated with the authenticated request.
        """
        await auth.authorize("reports.read")
        return response.json({
            "user_id": auth.identifier(),
            "reports": [{"id": 1, "title": "Monthly summary"}],
        })

    async def export(self, auth: IAuthManager) -> JSONResponse:
        """
        Require the export capability before returning export data.

        Parameters
        ----------
        auth : IAuthManager
            Authentication manager using the active request context.

        Returns
        -------
        JSONResponse
            Export data returned after effective authorization.
        """
        await auth.authorize("reports.export")
        return response.json({"export": "Monthly report data"})

    async def revoke(self, auth: IAuthManager) -> JSONResponse:
        """
        Revoke the personal access token used by the request.

        Parameters
        ----------
        auth : IAuthManager
            Authentication manager using the active request context.

        Returns
        -------
        JSONResponse
            Whether a previously unrevoked token was changed.
        """
        revoked = await auth.revokeCurrentToken()
        return response.json({"revoked": revoked})
```

In `routes/api.py`:

```python
from app.http.controllers.token_report_controller import TokenReportController
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route

Route.group(
    prefix="/api",
    middleware=AuthenticateTokenMiddleware,
    routes=[
        Route.get(
            "/token-reports", [TokenReportController, "index"],
        ).authGuard("token"),
        Route.get(
            "/token-reports/export", [TokenReportController, "export"],
        ).authGuard("token"),
        Route.delete(
            "/current-token", [TokenReportController, "revoke"],
        ).authGuard("token"),
    ],
)
```

This example declares its prefix explicitly. Placing a route in `routes/api.py` selects the API pipeline; it does not automatically prepend `/api`.

### Issue and use the credential step by step

1. Sign in through `/login` using the active local account, then open `/home`. The following call runs in that page's browser developer console, on the same origin as Orionis. It uses the existing session cookie and **the new CSRF value issued after login**, read from the logout form supplied by the session tutorial.
2. Execute the POST below. Check `issuedResponse.status` and the Network panel: success is `201`, and `issued.token` contains the one-time secret. `issued.metadata.access_token.id` is its database identifier, used for account management; it is not the Bearer secret.

```javascript
const csrf = document.querySelector('input[name="_csrf"]').value;
const issuedResponse = await fetch("/account/tokens", {
  method: "POST",
  credentials: "same-origin",
  headers: { Accept: "application/json", "X-CSRF-Token": csrf },
});
const issued = await issuedResponse.json();
```

If the POST returns `401`, obtain a session by signing in again. `403` means that identity lacks `tokens.create`; apply the seeder and make a new request. `419` means the session cookie or current CSRF value is missing or invalid. The server does not accept a PAT as a replacement for the session on this issuance route.

3. Copy `issued.token` into the placeholder below. This API request needs the Bearer credential and no browser session or CSRF field:

```bash
curl --header "Accept: application/json" \
     --header "Authorization: Bearer YOUR_PERSONAL_ACCESS_TOKEN" \
     http://localhost:8000/api/token-reports
```

Replace `YOUR_PERSONAL_ACCESS_TOKEN` with the issued value. The guard reads `request.bearerToken`; an absent, empty or duplicated header supplies no usable credential. The `Bearer` scheme is case-insensitive. An `X-API-Key` header, query parameter or cookie does not activate this guard.

A successful call returns `200` with `user_id` and `reports`. Call `/api/token-reports/export` with the **same** Bearer: it returns `403`. Ada has `reports.export` through `docs_pat_report_reader`, but this issued credential contains only `reports.read`; it cannot exercise export. Omitting the header, changing the secret or presenting a revoked/expired value returns `401` on both protected routes. These checks distinguish authentication from authorization.

On an ordinary API route, identity resolution lets guests continue. `.public()` selects another profile and skips automatic identity resolution; do not add it to these protected routes. `.authGuard("token")` selects PAT even when `AUTH_API_GUARD=jwt`. There is no automatic fallback that tries both PAT and JWT on the same Bearer credential. `AuthenticateTokenMiddleware` requires a valid token before the controller runs. Unauthenticated requests receive `401`; a valid token without `reports.read` makes `authorize()` raise `403`. See [authentication middleware](/en/authentication/middleware).

In `routes/api.py`, keep the status check public and select the token guard only for the private action. Both handlers belong to your application.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

## Token abilities and owner permissions

Abilities **restrict** existing authorization; they do not grant permissions to the owner. For `Auth.can("reports.read")` to return true, the identity must have that permission and the credential must allow it.

| Issued abilities | Effect on `can()` |
| --- | --- |
| `None` | Retains the owner's permissions without an additional filter. |
| `("reports.read",)` | Allows a successful check only for that permission, provided the owner already has it. |
| `()` | Allows no permission. |

A read-only token cannot delete reports even if its owner has `reports.delete`. It does not gain `reports.read` when its owner lacks that permission either.

Roles still belong to the identity: `hasRole()` may report one even for a restricted token. Require permissions or [policies](/en/authentication/policies) when checking access with restricted credentials; role middleware rejects these credentials to prevent bypassing their limit. Policies have their own ability checks, described in that guide.

Use the guard identity in the API action and keep browser sign-out on the web route.

```python
from orionis.support.facades import Auth

async def may_read_reports():
    return await Auth.hasRole("auditor") and await Auth.can("reports.read")

async def sign_out_browser():
    await Auth.logout()
```

## List and revoke the current owner's tokens

The repository's public API does not have a listing method. To display metadata on an account page, select public columns and always scope by **both owner type and owner identifier**. This controller uses constructor injection for the repository and method injection for the application/query builder.

Create `app/http/controllers/account_token_controller.py`:

```python
from orionis.auth.contracts.token_repository import IAccessTokenRepository
from orionis.foundation.contracts.application import IApplication
from orionis.http import JSONResponse, response
from orionis.orm.contracts.query_builder import IQueryBuilder
from orionis.support.facades import Auth


class AccountTokenController:
    """Administer tokens belonging to the current session identity."""

    def __init__(self, tokens: IAccessTokenRepository) -> None:
        """
        Store the token repository used for authorized mutations.

        Parameters
        ----------
        tokens : IAccessTokenRepository
            Repository supplying personal access token operations.

        Returns
        -------
        None
            Store the injected repository.
        """
        self.tokens = tokens

    async def index(self, app: IApplication, db: IQueryBuilder) -> JSONResponse:
        """
        List public metadata for the current owner's tokens.

        Parameters
        ----------
        app : IApplication
            Application exposing the configured token table.
        db : IQueryBuilder
            Query builder on the token storage connection.

        Returns
        -------
        JSONResponse
            Token metadata scoped to the current owner.
        """
        owner = Auth.user()
        table = app.config("auth.tokens.table")
        rows = await (
            db.table(table)
            .select(
                "id", "name", "abilities", "expires_at", "last_used_at", "revoked_at",
            )
            .where("tokenable_type", owner.getAuthorizableType())
            .where("tokenable_id", str(owner.getAuthorizableId()))
            .orderBy("id", "desc")
            .get()
        )
        return response.json({"tokens": list(rows)})

    async def destroy(
        self,
        token_id: int,
        app: IApplication,
        db: IQueryBuilder,
    ) -> JSONResponse:
        """
        Revoke a token after checking its owner type and identifier.

        Parameters
        ----------
        token_id : int
            Token identifier requested by the account owner.
        app : IApplication
            Application exposing the configured token table.
        db : IQueryBuilder
            Query builder on the token storage connection.

        Returns
        -------
        JSONResponse
            Revocation result, or a missing-token response.
        """
        owner = Auth.user()
        owned = await (
            db.table(app.config("auth.tokens.table"))
            .where("id", token_id)
            .where("tokenable_type", owner.getAuthorizableType())
            .where("tokenable_id", str(owner.getAuthorizableId()))
            .exists()
        )
        if not owned:
            return response.json({"message": "Token not found"}, status_code=404)
        return response.json({"revoked": await self.tokens.revoke(token_id)})

    async def revokeAll(self) -> JSONResponse:
        """
        Revoke every previously unrevoked token owned by the session identity.

        Returns
        -------
        JSONResponse
            Number of token rows marked as revoked.
        """
        count = await self.tokens.revokeAll(Auth.user())
        return response.json({"revoked_count": count})
```

This example assumes the `User` model with `Authorizable` and the same repository/database connection used for tokens. In this direct query, `abilities` is its stored JSON value or `None`, rather than an `AccessToken` entity. Do not select or expose the `token` digest column.

Add these routes to `routes/web.py`:

```python
from app.http.controllers.account_token_controller import AccountTokenController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route

Route.group(
    prefix="/account/tokens",
    middleware=AuthenticateSessionMiddleware,
    routes=[
        Route.get("", [AccountTokenController, "index"]),
        Route.delete("/{token_id:int}", [AccountTokenController, "destroy"]),
        Route.post("/revoke-all", [AccountTokenController, "revokeAll"]),
    ],
)
```

Write operations retain CSRF protection. Accepting a `token_id` and calling `revoke()` is not enough: the repository does not authorize the caller or check ownership for them.

### Test account management with the same browser session

After adding these account routes, stay signed in on `/home`. This GET needs the browser session, and returns `200` with public metadata for **only that owner**, including the token just issued:

```javascript
const listResponse = await fetch("/account/tokens", {
  credentials: "same-origin",
  headers: { Accept: "application/json" },
});
const listing = await listResponse.json();
```

Use `issued.metadata.access_token.id` from the successful issuance response. Continuing in the same console, revoke that one credential with the current CSRF value:

```javascript
const tokenId = issued.metadata.access_token.id;
const revokeResponse = await fetch(`/account/tokens/${tokenId}`, {
  method: "DELETE",
  credentials: "same-origin",
  headers: { Accept: "application/json", "X-CSRF-Token": csrf },
});
const revoked = await revokeResponse.json();
```

The first revocation returns `200` with `{"revoked": true}`; a second returns `false`. A nonexistent identifier, or one owned by someone else, returns `404`. The metadata row remains listed with `revoked_at`. Repeat the earlier API GET with its secret: it now returns `401`, while the browser session stays signed in.

To revoke all of the current owner's PATs, send `POST /account/tokens/revoke-all` using the **same session and CSRF header**; the JSON contains `revoked_count`. The count includes rows newly marked as revoked, not rows already revoked. This operation does not end the browser session, revoke another owner's PATs or revoke JWT refresh families. Issue a new token through the authorized POST when testing further API calls.

### Revoke the credential making the request

`await Auth.revokeCurrentToken()` revokes the current context's PAT. It returns the repository's boolean and replaces the context with a guest even when a concurrent revocation already changed the row. Without a credential it returns `False`. A JWT credential raises `AuthException`: this API revokes PATs only. After revocation, the next request using that secret receives `401` on a protected route.

```bash
curl --request DELETE \
     --header "Accept: application/json" \
     --header "Authorization: Bearer YOUR_PERSONAL_ACCESS_TOKEN" \
     http://localhost:8000/api/current-token
```

`Auth.logout()` belongs to session authentication and does not replace personal token revocation.

## Expiration and maintenance

| Configuration / environment | Default | Meaning |
| --- | --- | --- |
| `tokens.table` / `AUTH_TOKEN_TABLE` | `personal_access_tokens` | Credential table. |
| `tokens.expiration` / `AUTH_TOKEN_EXPIRATION` | `None` | Lifetime in minutes; `None` sets no automatic expiration. |
| `tokens.secret_bytes` / `AUTH_TOKEN_SECRET_BYTES` | `40` | Random bytes before encoding; accepts 32 to 128. |

An explicit `expires_at` overrides the configured lifetime. Passing `None` applies that lifetime. To issue credentials without automatic expiration, configure `expiration=None`. A deadline with an offset identifies an exact instant. A deadline without an offset uses `app.timezone`.

The repository stores `created_at`, `updated_at`, `last_used_at`, `revoked_at`, and `expires_at` in the timezone from `config/app.py`. It also records the exact deadline as Unix microseconds in `expires_at_us` so expiration checks distinguish both occurrences of a repeated local hour, even on databases with offset-less columns. A token with no deadline stores `NULL` in both expiration columns.

`auth:migrate` creates new token tables with a nullable `BIGINT` column named `expires_at_us`. It does not add the column to an existing table. Prepare the upgrade through an application migration and verify the effective schema before deployment.

`IAccessTokenRepository` exposes these asynchronous operations:

| Method | Result |
| --- | --- |
| `create(owner, name, *, abilities=None, expires_at=None)` | `NewAccessToken` containing the secret and metadata. |
| `findByPlainText(secret)` | `AccessToken`, or `None` if unknown, revoked or expired. |
| `touch(token_id)` | `bool`; updates `last_used_at` only while unrevoked and unexpired. |
| `revoke(token_id)` | `bool`; marks `revoked_at` without deleting the row. |
| `revokeAll(owner)` | Count of previously unrevoked rows marked as revoked. |
| `purgeExpired()` | Count of expired or revoked rows deleted. |

The guard uses the repository's combined lookup or `findByPlainText()`, checks the owner's type and identifier, then confirms validity with `touch()` before publishing its identity. Controllers do not need to update `last_used_at`.

You can inject the repository into a maintenance service:

```python
from orionis.auth.contracts.token_repository import IAccessTokenRepository


class TokenMaintenance:
    """Remove expired and revoked personal access tokens."""

    def __init__(self, tokens: IAccessTokenRepository) -> None:
        """
        Store the token repository used for physical cleanup.

        Parameters
        ----------
        tokens : IAccessTokenRepository
            Repository supplying personal access token operations.

        Returns
        -------
        None
            Store the injected repository.
        """
        self.tokens = tokens

    async def purge(self) -> int:
        """
        Delete expired and revoked token rows.

        Returns
        -------
        int
            Number of deleted rows.
        """
        return await self.tokens.purgeExpired()
```

Physical cleanup requires your application to invoke this service from its maintenance task. The guard rejects expired or revoked tokens without waiting for cleanup.

When disabling an account or changing its credentials outside the recovery flow, explicitly decide which tokens to revoke. The token guard rejects a missing owner and any owner whose `active` attribute exists and is not exactly `True`. It applies this check before updating `last_used_at`. If the attribute is absent the owner passes this status check. Disabling an account leaves the token row in place. [Password recovery](/en/authentication/account-recovery) does revoke the owner's tokens during its transaction.

In an isolated repository test, create a token for a fixture account. Use its secret only in memory. Confirm validity before updating the last-used timestamp.

```python
async def issue_reader(tokens, owner):
    return await tokens.create(owner, "reader", abilities=("reports.read",))

async def check_lookup(tokens, identities, plain_text):
    record = await tokens.findByPlainText(plain_text)
    if record is None:
        return False
    owner = await identities.retrieveById(record.tokenable_id)
    return owner is not None and await tokens.touch(record.id)
```

<a id="token-lookup-performance"></a>

## Native token lookup

The native token repository and model identity provider can retrieve the token and owner in one joined SELECT when they share a native connection, use supported integer/string owner keys and retain a simple scoped query. The guard still performs its final conditional `last_used_at` update after identity resolution, rechecking revocation and expiration. The eligible token/owner path uses two statements rather than three; eager relations may issue additional queries.

When extending token lookup, the guard recognizes an optional async `findWithIdentity(plain_text, identities)` hook. Return `(access_token, identity)` for a matched pair, `None` to reject that credential, or `NotImplemented` to use `findByPlainText()` followed by `retrieveById()`. The guard still checks the returned identity and confirms token validity before establishing the request context.

Token metadata is validated before identity events. Global filters, hydration, retrieved events and eager relationships remain in effect; authentication decisions are not cached. Custom providers or repositories, separate connections, UUID keys and complex query shapes use separate token and identity lookups.

With the native repository, resolve the token and owner together in the same test.

```python
pair = await tokens.findWithIdentity(plain_text, identities)
if pair is not None:
    access_token, identity = pair
    assert str(identity.getAuthIdentifier()) == str(access_token.tokenable_id)
```

## Prepare the identity and database

**Conditional prerequisites and optional matrix.** The main controller uses the application’s existing session, authorized account and PAT storage. Prepare only missing components here; the Ada seeder reproduces a specific matrix and is not a general PAT issuance requirement.

The model configured in `auth.identity.model` must implement `IAuthenticatable` and `IAuthorizable`. For an ORM model, use the `Authenticatable` and `Authorizable` mixins exported by `orionis.auth`; the default `User` model already includes them. A token stores both the owner's identifier and its type, derived from `getAuthorizableType()`.

Prepare token storage with `auth:migrate` after configuring the default SQL connection and `auth.tokens.table` (`AUTH_TOKEN_TABLE`, default `personal_access_tokens`). Run the application's environment CLI from the project root:

```bash
uv run orionis auth:migrate
```

The command also prepares roles, permissions, their three relationships, and password recovery. It creates missing tables from Orionis definitions, respecting the SQL prefix and the names configured in `auth.tokens.table` and `auth.passwords.table`. Both names must differ from each other and from authorization tables, ignoring case.

It requires enforced unique constraints, accepts no `--database`, and preserves existing tokens when repeated. It neither imports application migrations nor records migration history. Changing the configured table does not transfer existing tokens or alter an incompatible schema. Users and their migration, business capabilities, and their seeders remain in the application; prepare only missing storage and review any application migrations or seeders separately. See [internal storage and existing projects](/en/database/migrations#authentication-storage).

### Complete the session and permission prerequisites

Use the installed Orionis dependency; PAT needs no JWT extra. Normal verification uses the current authorized account and session. Only when choosing the Ada matrix, use the [optional local account](/en/authentication/session-authentication#local-account) and its [reference form](/en/authentication/session-authentication#try-the-session). An empty store or registered routes neither creates an identity nor grants `tokens.create`.

The sample below also calls `Auth.authorize("tokens.create")`. Define that permission before trying the endpoint: it is an application capability, not one automatically inserted by the framework. Save `database/seeders/s20261215000002_pat_access.py`, using a free sequence after the account seeder:

```python
from app.models.user import User
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.database import Seeder
from orionis.support.facades import DB, DateTime


class PatAccessSeeder(Seeder):
    """Grant the local account a reporting role and token issuance permission."""

    def __init__(self, registrar: PermissionRegistrar) -> None:
        """
        Retain the registrar used to persist access assignments.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing role and permission relationships.

        Returns
        -------
        None
            Store the access registrar.
        """
        self.registrar = registrar

    async def run(self) -> None:
        """
        Assign reporting capabilities after locating the active local account.

        Returns
        -------
        None
            Persist the role and direct permission assignments.

        Raises
        ------
        ValueError
            If the prerequisite active account has not been prepared.
        """
        member = await User.where("email", "ada@example.com").first()
        if member is None or member.active is not True:
            message = "Prepare the active session demonstration account first."
            raise ValueError(message)
        role = "docs_pat_report_reader"
        if await DB.table("roles").where("name", role).exists():
            message = "Choose an unused PAT demonstration role name."
            raise ValueError(message)
        now = DateTime.now()
        await DB.table("roles").insert(
            {
                "name": role,
                "created_at": now,
                "updated_at": now,
            },
        )
        await self.registrar.grantToRole(
            "docs_pat_report_reader",
            "reports.read",
            "reports.export",
        )
        await self.registrar.assignRole(member, "docs_pat_report_reader")
        await self.registrar.givePermissionTo(member, "tokens.create")
```

Run this seeder through `uv run orionis seed` on the identity/authorization connection after reviewing pending files. `SeederRunner` supplies its transaction; an error rolls back this seeder's SQL work. The role insert is deliberately strict: its database UNIQUE constraint rejects a collision occurring after the preflight instead of attaching permissions to a role somebody else created. Existing business accounts and role memberships are not adopted.


Only when choosing this optional matrix, review all pending seeders and verify its required identity/authorization tables already exist before running `uv run orionis seed`; do not rerun migrations merely for this example. The seeder creates its reserved role `docs_pat_report_reader`, adds `reports.read` and `reports.export` to that role, assigns it to Ada, and grants `tokens.create` directly. It does not replace the account password. This separates the right to issue credentials from the reporting rights those credentials may later use. [Roles and permissions](/en/authentication/authorization#create-roles-and-grant-permissions) explains direct assignments, role inheritance and revocation.

Integrate each action and route into its existing file. If a WEB or API file is missing, register it in the current `app.withRouting(...)` call before `app.create()`, preserving other registrations. Retain the existing login and private page. If bootstrap changed, reload the server through the normal flow; use its current origin without starting another instance or imposing the example’s port.

These grants deliberately modify the account created in the [session tutorial](/en/authentication/session-authentication#local-account). Confirm it is your exercise account before running this seeder; change the address consistently if it is not. This guide owns its distinct role names and rejects a pre-existing reservation, so it does not broaden another guide's role.

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```
