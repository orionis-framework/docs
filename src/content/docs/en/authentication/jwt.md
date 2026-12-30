---
title: "JWT access and refresh"
description: "Configure optional JWT, select the guard, issue short access, and rotate or revoke refresh families in Orionis."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


An access JWT is a signed credential that a client application sends to identify itself to an API. **Its signature proves who issued the credential; it does not automatically permit every operation.** Orionis resolves the current account, and you choose which permissions or policies each route requires.

This guide integrates JWT into your existing application's controllers in Orionis: issue access from an already authorized session, protect an operation, rotate refresh and revoke it. Reuse the project's existing keys and accounts; creating them is shown only when that capability is missing or when you choose to run the optional demonstration matrix.

<a id="what-you-will-build"></a>

## What the example integrates

| Concept | Meaning in this example |
| --- | --- |
| User or identity | The eligible account resolved by the application's current identity provider. |
| Role | `docs_jwt_report_reader`: groups `reports.read` and `reports.export`. Stored in SQL, not in a JWT roles claim. |
| Permission | An account capability. `tokens.create` allows issuance; `reports.read` allows reading. |
| Scope or ability | The limit of one credential. The initial JWT includes only `reports.read`, even when its owner can also export. |
| Access token | Signed JWT, valid for 300 seconds by default. Sent in `Authorization: Bearer ...`. |
| Refresh token | Single-use opaque secret. Sent in the refresh body; it is neither another JWT nor an access token. |
| Family | The chain of renewals originating from one issuance. Each renewal replaces that family's previous secret. |

Permission authorization requires **the user's current permission AND the token's scope**. A role makes permission assignment convenient, but does not remove the second condition. In [part two: JWT permissions, roles, and policies](/en/authentication/jwt-authorization), you will test that intersection with calls that explicitly succeed or fail.

**Revoking refresh prevents further family renewal but does not immediately invalidate issued access JWTs.** They can remain usable until expiration plus clock leeway. An inactive account or authorization checks can reject a call earlier.

<a id="jwt-existing-application"></a>

## Integrate with the current application

The main walkthrough belongs in **your application's controllers and routes**. Reuse its login, identities and permission administration. You do not need three new users or a seeder to integrate the following actions.

| Current component | Required capability |
| --- | --- |
| Identity and WEB session | Your existing provider and model, an eligible account, its login and CSRF. The issuing account needs `tokens.create`. |
| Issuer's JWT profile | The `jwt` extra, an enabled profile, trusted keys and refresh storage. If anything is missing, consult [optional preparation](#jwt-optional-setup) before invoking the actions. |
| Authorization | Reading requires the account's `reports.read` permission and a profile allowing that scope. Use your application's permissions; if you change the sample names, update issuance, middleware and the second guide consistently. |
| Route files | The WEB and API files already registered in your bootstrap. The `routes/web.py` and `routes/api.py` names below are the usual locations. |

First integrate [the controller](#jwt-controller) and [its routes](#jwt-route-integration). If you already have an equivalent credentials controller, incorporate the actions there and adjust imports and route references in both guides to its actual location. The application's container injects `IJwtTokenService`; an application service invoked by the controller can receive the same contract. Issuance must still run inside the WEB request with an authorized session.

Synthetic accounts and the console client appear at the end as an [optional verification](#jwt-optional-data), separate from the actual integration.

This issuance walkthrough uses the WEB login the application already provides. An application that only verifies JWT can use [the verification profile](#jwt-verifier-profile) and protected API routes directly, without adding an issuer or another login.

<a id="issue-renew-and-revoke"></a>

<a id="jwt-controller"></a>

## Integrate issuance, refresh and revocation in the controller

<a id="6-create-the-jwt-controller"></a>

### 1. Add the actions to the current application

Add the following module at `app/http/controllers/jwt_controller.py`, or integrate its actions and collaborators into your current controller. The container injects `IJwtTokenService`; do not construct it manually. It also validates `RefreshInput` before actions receiving it run.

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

These actions have different responsibilities:

- `csrf` returns the WEB session token for the test client; it neither issues a JWT nor authenticates an account.
- `issue` requests **only** `reports.read`. The service requires a session, an eligible identity, and `tokens.create`. A password, a previous JWT, or arbitrary claims do not authorize issuance.
- `refresh` receives the opaque proof and delivers two new secrets after commit. The previous secret cannot be reused.
- `revoke` prevents further renewal for the family proven by the secret. Its uniform response does not reveal previous revocation state.

`JwtTokenPair.toDict()` and `repr()` omit both secrets; returning the pair directly as JSON is rejected by the encoder. That is why `grant_response` explicitly selects `access_token` and `refresh_token`. `expires_at` and `refresh_expires_at` are Unix-second timestamps, not durations.

<a id="select-a-guard-and-require-authorization"></a>

<a id="jwt-route-integration"></a>

## Protect the existing application's API routes

<a id="7-protect-reports-and-register-the-routes"></a>

### 2. Enforce permissions and register the endpoints

Create `app/http/controllers/jwt_reports.py`. The class declares the required permission, and the function returns data only after middleware succeeds.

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

Append this block to `routes/web.py`, retaining its login and other routes:

```python
from app.http.controllers.jwt_controller import JwtController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route


Route.get("/jwt/csrf", [JwtController, "csrf"])
Route.post("/jwt/issue", [JwtController, "issue"]).middleware(
    AuthenticateSessionMiddleware,
)
```

`/jwt/csrf` allows guests to begin the exercise, but retains session and CSRF: **it is not `.public()`**. The issuance POST requires a session and CSRF proof. This CSRF-reading endpoint must remain under the application's origin policy; do not expose it to unrelated sites through permissive CORS.

Append the following to `routes/api.py`, preserving unrelated routes:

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

`/jwt/reports` performs three different checks, in order:

1. `.authGuard("jwt")` makes the kernel choose the JWT resolver before interpreting credentials; it does not try PAT after failure.
2. `AuthenticateJwtMiddleware` requires an identity authenticated by that guard.
3. `CanReadReports` requires **both** the account's `reports.read` permission and that scope in this token. A valid signature does not bypass this check.

On refresh and revocation, `.public()` skips the automatic identity profile. The body proof establishes possession of the family; no valid access JWT is required. These endpoints have neither `.authGuard("jwt")` nor `AuthenticateJwtMiddleware`. Omit Authorization on refresh or revocation. `.public()` does not remove explicitly attached middleware.

<a id="install-and-configure"></a>

<a id="jwt-optional-setup"></a>

## Prepare JWT only if the project needs it

These sections add missing capabilities to the application you are already using. If the issuer is configured and operational, preserve its profile and keys and skip this preparation.

<a id="1-create-an-application-for-the-tutorial"></a>

<a id="1-use-the-current-applications-jwt-capability"></a>

### Check the current JWT capability

Use the existing application, identity provider and WEB login. Keep the installed Orionis version and dependency restriction. If JWT is absent, add `jwt` to the extras of that existing `orionis` dependency without replacing its version constraint, then resolve the lockfile using the project's usual dependency workflow. This activates PyJWT; it does not enable JWT configuration automatically. Preserve the current model, SQL connection, `APP_KEY`, routes and session/cookie policy. Native issuance requires an authorized session; reuse your existing login and CSRF flow.

<a id="2-generate-signing-keys-outside-the-project"></a>

### Provision keys only when missing

If your issuer already has trusted keys, retain their paths and skip this section. Otherwise, add the following command to the current application at `app/console/commands/docs_generate_jwt_keys_command.py`. It uses `cryptography`, installed by Orionis, creates a new directory, and does not overwrite existing keys. It prints paths only.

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

The destination check uses the current application's `basePath`, including custom command paths; it rejects every destination inside that root before creating files.

In PowerShell:

```powershell
uv run orionis docs:generate-jwt-keys "$env:USERPROFILE/.orionis-secrets/jwt-demo/key-2026"
```

On Linux or macOS:

```bash
uv run orionis docs:generate-jwt-keys "$HOME/.orionis-secrets/jwt-demo/key-2026"
```

Keep the two printed paths for the next step. The private key signs; the public key verifies. RSA must be at least 3072 bits. Retain `APP_KEY` for its existing services; it is not a JWT key. The private key is an unencrypted PEM: restrict its readers to the issuer user or service. The script applies private POSIX modes; on Windows review the directory's Security tab and NTFS permissions. Keep both keys outside the repository.

<a id="3-complete-the-env-file"></a>

### Review the required JWT options

Add only the missing JWT-specific options to the current environment. Replace **both PEM paths** with the printed paths; use `/` inside Windows JSON paths. Adapt issuer, audience and lifetime to the application's existing trust policy.

Add or change these options only if JWT is not yet enabled or your deployment workflow requires modifying its profile. An operational issuer retains its values. Integrate each required option into the current environment; do not replace the file or switch the default database, session or authentication policy to match a sample.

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

On Linux/macOS, replace the paths with their absolute equivalents, such as `/home/your-user/.orionis-secrets/jwt-demo/key-2026/public.pem`. `issuer`, `audience`, and `client_id` are exact profile identifiers: these example URLs neither make network calls nor create additional servers. `key-2026` identifies a trusted public key; it must match `active_kid` and the corresponding private key.

Keep the current session/cookie and database configuration. Use the existing HTTPS origin when that policy requires it; do not weaken cookies for these endpoints.

`allowed_scopes` is the **server catalog**, not a user permission assignment or a list automatically granted to each token. Issuance chooses an explicit subset. Keep the current API guard; the sample JWT routes select their guard individually.

`config/auth.py` is optional. If present, check that its `jwt` field reads these variables as shown in [Configuration and guards](/en/authentication/configuration-and-guards); an explicit fixed value is not automatically replaced by `.env`. Restart processes after changing configuration or keys.

<a id="prepare-refresh-storage"></a>

### Review issuer storage

<a id="4-create-the-tables"></a>

#### Prepare only missing tables

```bash
uv run orionis auth:migrate
```

Preserve the current identity provider, model and storage. If issuer authentication or refresh tables are missing, review and run `auth:migrate` through the project's deployment workflow: it prepares the five authorization tables, PAT, recovery and, for this enabled private-key issuer, `jwt_refresh_families` and `jwt_refresh_tokens`. Use its configured authentication and JWT connections. An application with that storage already prepared does not need to run the command. It creates missing tables; it neither upgrades existing schemas nor creates accounts. An incompatible schema needs a targeted upgrade migration, not rebuilding the database or indiscriminately applying all business migrations.

There is no access-JWT table. Families retain owner, profile, limits, and state; history retains SHA-256 secret digests and consumption records. Access verification does not query those tables, but still loads identity and, when requested, current authorization.

<a id="jwt-optional-data"></a>

## Optional verification with sample accounts

The integration above works with the identities and permissions your application already manages. This section is **optional**: it prepares three identities to reproduce the exact 200/401/403 responses shown by the verification clients. It is not an installation step or a replacement for your user administration.

Use it only if the current application already targets an appropriate local test database and the names are unused. Preserve its connection and review pending seeders before executing anything; to test with your own accounts, skip the seeder and adapt the client to those accounts and permissions.

<a id="5-create-accounts-a-role-and-permissions"></a>

### Prepare synthetic data for this matrix

Add a password **chosen by you**, at least 12 characters long, to `.env` for the three local accounts. The following value shows what to replace; it is not a published production password:

```dotenv
JWT_DEMO_PASSWORD="str:replace-with-your-own-local-password"
```

`str:` tells `Env` to preserve the value as text and is removed when reading it; it is not part of the password. In the login form or client prompt, enter your password without that prefix or the dotenv quotation marks.

`JWT_DEMO_PASSWORD` is read by our seeder; it is not a core setting. Create `database/seeders/s20261215000010_jwt_demo.py`:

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

Run this seeder through `uv run orionis seed` on the identity/authorization connection after reviewing pending files. `SeederRunner` supplies its transaction; an error rolls back this seeder's SQL work. The role insert is deliberately strict: its database UNIQUE constraint rejects a collision occurring after the preflight instead of attaching permissions to a role somebody else created. Existing business accounts and role memberships are not adopted.


```bash
uv run orionis seed
```

The seeder prepares the following state; all three accounts use your chosen password and are created active solely for this local exercise:

| Account | Role | Report permissions | Additional permission |
| --- | --- | --- | --- |
| `jwt.reader@example.com` | `docs_jwt_report_reader` | `reports.read`, `reports.export`, inherited from the role. | Direct `tokens.create`. |
| `jwt.direct@example.com` | None | Direct `reports.read`. | Direct `tokens.create`. |
| `jwt.no-reports@example.com` | None | None. | Direct `tokens.create`. |

`grantToRole`, `givePermissionTo`, and `assignRole` create missing names and persist their relationships. A role is not assigned because an account is called “reader” or because a JWT mentions it: `assignRole` explicitly assigns it. Hashing with `Hash.make()` is mandatory; saving a password does not hash it automatically.

`seed` runs **all pending seeders**, including the skeleton's, and records applied files. This example rejects existing email addresses and its reserved role before assigning privileges; it never adopts another account or role. Use these fresh accounts in a local database; do not run the demo seeder in production. Editing an applied file does not make `seed` rerun it.

<a id="test-the-complete-flow"></a>

<a id="jwt-optional-client"></a>

### Run the optional verification client

<a id="8-run-a-client-without-additional-dependencies"></a>

#### Reuse the current server and login

Use **the server already running your application** and its current origin. Set the client's `BASE_URL` to your scheme, host and port; `http://127.0.0.1:8000` is only the sample value. The `login()` helper shows the conventional `/login` → `/home` flow: adapt the URL, fields and redirect check to your actual login when they differ. You do not need another login or a second server. The browser session and verification client's session are independent.

To verify every step from another terminal, create `app/console/commands/docs_try_jwt_command.py`. This client uses Python's standard library, prompts for the password without displaying it, and retains cookies and credentials in memory only. The WEB client keeps cookies; the API client does not use those cookies and sends Bearer only to access endpoints.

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

Enter the `JWT_DEMO_PASSWORD` value. The script obtains CSRF, posts login, follows the redirect to `/home`, and **obtains a fresh CSRF value**: the previous one becomes invalid at login. It then issues the pair and makes API calls. Neither secret is printed.

For the reader account, running before access expires, expect:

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

Repeat with `--email jwt.direct@example.com`: it reads reports without the role because it has a direct permission. With `--email jwt.no-reports@example.com`, issuance still succeeds but both valid report calls return **403**: including a scope does not create a missing permission.

Continue with [JWT permissions, roles, and policies](/en/authentication/jwt-authorization) to inspect these decisions, reject an export outside scope, and authorize an owned resource. The example role names have no special framework privileges.

### When a step does not produce the expected result

| Result | Specific check |
| --- | --- |
| Key-related startup failure | Check absolute paths, `public_keys` JSON, matching `active_kid`, and matching RSA keys of at least 3072 bits. |
| Account not created | Review `seed` output, your own password of at least 12 characters, and the configured identity and authorization connection. Editing an applied seeder does not rerun it. |
| Login returns to `/login` | The account, password, or status does not permit access; an authenticated session was not established. |
| Login or issuance 419 | Missing cookie or CSRF not matching the session. A Secure cookie is not resent over local HTTP; retain Secure on production HTTPS and check the origin/proxy. Obtain CSRF again after login. |
| Issuance 403 | Missing `tokens.create` or no authorized WEB session. A valid JWT does not authorize issuing another. |
| Reports 401 | Missing Bearer, invalid JWT for this profile, expiration, or an account that is no longer eligible. |
| Reports 403 | Missing account permission or credential scope. This is intentional for the account without report permissions. |
| Refresh 400 | Unknown, consumed, or expired secret, or a revoked family. Reauthenticate rather than automatically retrying a used secret. |
| Refresh/revocation 422 | Body does not satisfy `RefreshInput`: send only `{"refresh_token":"..."}` as JSON, with a string value. |

Do not share issuance responses or screenshots containing secrets when seeking help. The test client prints statuses and scopes without disclosing credentials.

## Rotation, concurrency and account changes

Call `issue` and `refresh` outside an existing transaction on the JWT connection.
The service must own the commit that publishes a pair or revokes a reused grant.
Refresh rotation uses a transactional compare-and-swap of the family's current
record, conditional consumption and a unique family/generation constraint.
The signature is generated before commit; credentials are returned only after
commit. No process-local or cache lock establishes the consumption invariant.

A recognized consumed refresh revokes the family, and **that revocation commits
before the service raises `JwtRefreshException`**. With two competing renewals,
at most one successor is issued; detected replay revokes further renewal of that
successor too. Access JWTs remain subject to their normal short expiry.

The absolute family deadline never moves. Renewal can shorten scopes to match
the current catalog but cannot add scopes. Consumed digests remain until family
expiry so reuse can still be detected.

A lost response or uncertain commit cannot be retried safely by blindly
reusing the old secret. There is no grace period or plaintext-secret recovery.
Serialize renewals in clients and reauthenticate after an uncertain outcome.

On an enabled issuer, the native password broker revokes the owner's refresh
families for the configured profile in its reset transaction.
Renewal also compares the current password fingerprint and checks identity
eligibility. Applications changing account status directly must revoke grants
through an authorized account service. Revoking current families is not a
global barrier against a concurrently authorized new issuance. It also does
not terminate web sessions, remember-me or PAT.

### Manage families from trusted services

The examples above use three `IJwtTokenService` methods. This is the complete contract; inject it as in `JwtController` and `await` its operations:

| Method | Requirement and result |
| --- | --- |
| `issue(*, abilities)` | Requires an eligible session and `tokens.create`; issues a new family with explicit catalog scopes. |
| `refresh(refresh_token)` | Requires the current opaque secret; consumes it and returns a successor pair. No live access token is required. |
| `revokeFamily(refresh_token)` | Revokes renewal for the family proven by a current or consumed secret. Repeating revocation is idempotent. |
| `revokeAllFor(identity)` | Requires a session; permits revoking the owner's current families and requires `tokens.manage` for another identity. Operates in the configured profile and returns the count revoked. |
| `purgeExpired(*, limit=100)` | Deletes families that reached their absolute deadline and their history; returns the count removed. The limit accepts 1 to 1,000. Use it as maintenance from trusted code. |

Do not expose an endpoint that accepts an arbitrary user and invokes these operations without the appropriate checks. Signing out does not automatically call `revokeAllFor()`, and purging expired data does not invalidate access tokens still within their lifetime.

<a id="jwt-verifier-profile"></a>

A **verification-only** deployment can retain `AUTH_JWT_ENABLED=true`, the same trust identifiers and public keys, and omit `AUTH_JWT_PRIVATE_KEY` and `AUTH_JWT_ACTIVE_KID`. It cannot sign or refresh: those operations require an issuer with a private key. `auth:migrate` does not create JWT tables on the verifier; it still needs its identity provider and the authorization storage used by the application.

Use separate service methods for an authorized account revocation and a scheduled cleanup. The service receives the JWT service from the container.

```python
async def revoke_sessions(jwt_service, owner):
    affected = await jwt_service.revokeAllFor(owner)
    return owner.getAuthIdentifier(), affected

async def clean_expired(jwt_service):
    return await jwt_service.purgeExpired(limit=50)
```

## Verification profile and operational limits

Access requires exactly `iss`, `aud`, `sub`, `ori_type`, `iat`, `nbf`, `exp`,
`jti`, `sid`, `client_id` and `scope`. The provider must resolve the canonical
text of `getAuthIdentifier()` supplied as `sub`. The authorization owner's
identifier may differ. `ori_type` binds the identity's authorizable type and
is never used to import a class. Use a stable authorizable type
when identities may move between Python modules.

Use a stable account identifier for `sub` and never reassign it to another
account, even after deletion. If a provider recycles an email address or
username as `sub`, a still-valid access token could authenticate the new
account of the same authorization type. A permanent, unique account ID
keeps the token bound to its original owner.

The protected header admits only `alg`, `typ` and `kid`; type is `at+jwt` or
`application/at+jwt`. The implementation rejects duplicate JSON members,
noncanonical base64url, incorrect claim types, unknown claims/extensions,
missing expiry, other algorithms and untrusted keys. `nbf == iat`, lifetime
is bounded by `access_ttl`, and expiration is checked against the application
clock including configured leeway. Maximum sizes are 8192 compact bytes,
1024 decoded header bytes and 4096 decoded payload bytes.

The default exception handler maps these public exceptions from `orionis.auth` to HTTP responses. When testing an error, check the status and `WWW-Authenticate` without logging the submitted credentials.

| Exception | Cause | HTTP | `WWW-Authenticate` |
| --- | --- | --- | --- |
| `AuthenticationException` | A required JWT is missing in the JWT guard. | 401 | `Bearer` |
| `JwtAuthenticationException` | Invalid access token. | 401 | `Bearer error="invalid_token"` |
| `JwtRequestException` | Ambiguous bearer request, such as duplicate authorization headers. | 400 | `Bearer error="invalid_request"` |
| `JwtRefreshException` | Invalid, expired, revoked or reused refresh credential. | 400 | None |
| `AuthorizationException` | The authenticated identity lacks permission. | 403 | None |
| `JwtStorageException` | JWT state is temporarily unavailable. | 503 | None |

Missing, mistyped or additional fields in `RefreshInput` produce a schema-validation `422` before the service runs. The default JWT error responses use JSON and `Cache-Control: no-store, private`. Preserve both properties in custom handlers.

Use TLS, trusted proxies, explicit allowed hosts and shared issuance/refresh
rate limits; the global HTTP limiter is disabled by default. Do not log tokens,
cookies or sensitive exception locals. JWT is signed, not encrypted, and
Bearer access can be replayed while valid. No absolute security guarantee or
sender-constrained token protocol is implied.

For key rotation, provision the new public key before switching issuance.
Keep the prior public key through its last access expiry plus skew, then
retire it on all workers. Do not reuse key IDs or signing keys across
algorithms/environments. Compromised keys require coordinated removal of trust,
not merely logout. Remote JWKS discovery and automatic key reload are not
implemented.

JWT continuation/revalidation for WebSockets, Realtime and long-lived streams
is outside this HTTP request profile. Do not retain a request identity forever
or serialize its bearer into a job. Independent resource servers skipping
current identity/authorization checks have different guarantees.

[JWT BCP](https://www.rfc-editor.org/rfc/rfc8725.html) ·
[Access profile](https://www.rfc-editor.org/rfc/rfc9068.html) ·
[Refresh protection](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14)

Continue with [configuration and guards](/en/authentication/configuration-and-guards),
[authorization](/en/authentication/jwt-authorization), and [access middleware](/en/authentication/middleware).

### All JWT settings

| Field under `auth.jwt` | Environment variable | Default | Meaning |
| --- | --- | --- | --- |
| `enabled` | `AUTH_JWT_ENABLED` | `false` | Enable the JWT profile. The API guard is selected separately. |
| `issuer` | `AUTH_JWT_ISSUER` | `""` | Exact issuer accepted in `iss`. |
| `audience` | `AUTH_JWT_AUDIENCE` | `""` | Exact resource audience accepted in `aud`. |
| `client_id` | `AUTH_JWT_CLIENT_ID` | `""` | Exact first-party client identifier. |
| `algorithm` | `AUTH_JWT_ALGORITHM` | `PS256` | Use one algorithm, either `PS256` or `RS256`. |
| `public_keys` | `AUTH_JWT_PUBLIC_KEYS` | `{}` | Map each trusted ASCII key ID to an absolute public PEM path. |
| `private_key` | `AUTH_JWT_PRIVATE_KEY` | `null` | Set an absolute private PEM path on the issuer. |
| `active_kid` | `AUTH_JWT_ACTIVE_KID` | `null` | Choose the public key matching the issuer’s private key. |
| `access_ttl` | `AUTH_JWT_ACCESS_TTL` | `300` | Access lifetime, 1–300 seconds. |
| `leeway` | `AUTH_JWT_LEEWAY` | `30` | Permitted clock skew, 0–30 seconds. |
| `refresh_ttl` | `AUTH_JWT_REFRESH_TTL` | `2592000` | Absolute family lifetime, 1–2592000 seconds. |
| `refresh_idle_ttl` | `AUTH_JWT_REFRESH_IDLE_TTL` | `604800` | Idle lifetime, 1–604800 seconds, capped by the absolute family lifetime. |
| `allowed_scopes` | `AUTH_JWT_ALLOWED_SCOPES` | `[]` | List up to 64 OAuth scope-token names of at most 255 characters each. The selected combination must fit the payload. |
| `connection` | `AUTH_JWT_CONNECTION` | `null` | Use the default SQL connection when omitted. The issuer and native identity provider must share a connection. |
| `families_table` | `AUTH_JWT_FAMILIES_TABLE` | `jwt_refresh_families` | Logical name of the refresh family table. |
| `refresh_table` | `AUTH_JWT_REFRESH_TABLE` | `jwt_refresh_tokens` | Logical name of the refresh history table, distinct from the family table. |

Configuration requires `refresh_idle_ttl <= refresh_ttl`: an inactivity lifetime
above the absolute lifetime is rejected at startup, rather than automatically reduced.

The stock template and a new `Jwt()` read the environment at bootstrap.
Explicit constructor arguments take precedence for their fields. Unknown JWT
configuration fields are rejected. Coordinate configuration changes
with bootstrap-cache invalidation and process restarts. A previously created
codec does not reload settings or keys when `app.config()` changes.

Read the effective guard after bootstrap. `Auth.createToken()` and `Auth.revokeCurrentToken()` work with personal access tokens. `Auth.logout()` ends a web session. Keep these actions separate from JWT refresh.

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
