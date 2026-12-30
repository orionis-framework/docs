---
title: "Configuration and guards"
description: "Configure identities, sessions, personal access tokens, optional JWT, and recovery through config/auth.py."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


A **guard** checks the presented credential and returns an identity. Orionis includes `session`, `token` for personal access tokens, and optional `jwt`. The guard answers who is making the request; permissions and policies decide what that identity may do.

## Start with minimal configuration

Review the existing application’s effective configuration and retain its provider, model, connection and routes. Add or change options only when required by the selected mechanism; a custom guard is unnecessary. The [session reference](/en/authentication/session-authentication) explains missing contracts, and its synthetic accounts are optional checks.

1. Open `.env` at that application's root.
2. Confirm the model and retain session for browsers and PAT for API:

The environment blocks below are configuration references for deliberate component changes, not prerequisites for these exercises. Preserve the application's current effective settings; do not copy a block over its environment or switch its default database, session or authentication policy to match a sample.

```dotenv
AUTH_MODEL=app.models.user.User
AUTH_GUARD=session
AUTH_API_GUARD=token
AUTH_JWT_ENABLED=bool:false
```

3. When `config/auth.py` exists, check that its `Env.get(...)` calls still read those variables. A value supplied directly to a constructor takes precedence over that field's environment default.
4. Inspect existing storage. Prepare only missing tables on the configured connection; retain history and review all pending work before applying migrations or seeders. Inspecting configuration requires no `migrate` or `seed` run.
5. Only after a configuration change, reload existing processes through the project’s normal flow. Inspect the [current identity](/en/authentication#inspect-the-current-identity) on the current origin using the guard actually configured; do not impose `token` when the application has selected another.

These four variables do not create accounts, login routes, or permissions. `AUTH_API_GUARD=token` selects which component interprets Bearer; route middleware decides whether guests are allowed. Enable JWT later using its [complete tutorial](/en/authentication/jwt), which adds keys, permissions, and renewal step by step.

<a id="the-two-native-guards"></a>

## Native guards

| Guard | Credential and resolution | Typical use |
| --- | --- | --- |
| `session` | Restores the identifier and authentication fingerprint from the session. It can also restore access through a remember-me credential. | Browser pages and WEB forms. |
| `token` | Reads `Authorization: Bearer <token>`, validates its hash and lifetime, and resolves its owner. | APIs, client applications, and integrations. |
| `jwt` | Verifies the RSA signature, profile, and lifetime, then resolves the owner again. | APIs requiring short access and rotating refresh credentials. Requires explicit opt-in. |

The session guard also provides operations to verify username and password and start or end access. The `token` and `jwt` guards check an already issued credential; they do not verify a password on every call.

For non-public routes, the kernel installs `ResolveSessionIdentityMiddleware` in WEB after session and CSRF. In API it selects `ResolveTokenIdentityMiddleware` or `ResolveJwtIdentityMiddleware` through `auth.api_guard`, giving priority to a route’s `.authGuard("token")` or `.authGuard("jwt")`. Selection is explicit: it neither interprets a JWT as a PAT nor tries another guard after failure.

Resolvers allow guests without credentials; an invalid presented JWT rejects a request before its controller. Require identity with `AuthenticateSessionMiddleware`, `AuthenticateTokenMiddleware`, or `AuthenticateJwtMiddleware`. `.public()` skips the automatic session, CSRF, and identity profile, while retaining explicitly attached route middleware. `.authGuard()` and the JWT profile are only supported on non-public HTTP API routes; boot rejects incompatible resolvers.

`Auth.guard()` returns the configured default guard. `Auth.guard("session")`, `Auth.guard("token")`, or `Auth.guard("jwt")` selects one explicitly; retrieving that object does not authenticate a request by itself. Without an explicit guard, `AuthenticateMiddleware` reuses the guard already established by the kernel.

### Follow the selection for one request

When a request arrives, use the applicable row for its route file. WEB and API describe how the route was registered in `bootstrap/app.py`, not its URL format or which client calls it.

| Route registration | Credential checked automatically | How to require identity |
| --- | --- | --- |
| `routes/web.py`, without `.public()` | Browser session; a Bearer header does not replace it. | `AuthenticateSessionMiddleware`. |
| `routes/api.py`, without its own selector | The `AUTH_API_GUARD` guard, initially PAT (`token`). | `AuthenticateTokenMiddleware` for PAT or `AuthenticateJwtMiddleware` for JWT. |
| API route with `.authGuard("token")` | PAT, even when the global API value is `jwt`. | `AuthenticateTokenMiddleware`. |
| API route with `.authGuard("jwt")` | Access JWT, when the profile is enabled. | `AuthenticateJwtMiddleware`. |
| Route with `.public()` | No automatic identity; explicit middleware remains. | Deliberately design its access proof, such as the renewal secret in the JWT tutorial. |

For example, changing `AUTH_GUARD` to `jwt` does not make `/login` accept JWT or change the API guard. Do not choose the guard from a client-supplied field. PAT and JWT travel in a similar-looking header, but their verification differs and the framework does not try them successively.

In `routes/api.py`, keep the status check public and select the token guard only for the private action. Both handlers belong to your application.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

## The config/auth.py file

The file is optional: without it, the core entities and their environment variables apply. Generate it with `uv run orionis bootstrap:config auth` when needed. `BootstrapAppAuth` contains the options; edit its existing fields:

```python
from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.auth import (
    Auth,
    Guards,
    Identity,
    Jwt,
    PasswordReset,
    RememberAuth,
    SessionAuth,
    Tokens,
)

@dataclass(frozen=True, kw_only=True)
class BootstrapAppAuth(Auth):
    """Set application defaults for session, personal access token and JWT guards."""

    default: Guards | str = field(
        default_factory=lambda: Env.get("AUTH_GUARD", Guards.SESSION),
    )

    api_guard: Guards | str = field(
        default_factory=lambda: Env.get("AUTH_API_GUARD", Guards.TOKEN),
    )

    identity: Identity | dict = field(
        default_factory=lambda: Identity(
            model=Env.get("AUTH_MODEL", "app.models.user.User"),
            username=Env.get("AUTH_USERNAME", "email"),
        ),
    )

    session: SessionAuth | dict = field(
        default_factory=lambda: SessionAuth(
            key=Env.get("AUTH_SESSION_KEY", "_auth_identifier"),
            redirect_to=Env.get("AUTH_REDIRECT_TO", "/login"),
            home=Env.get("AUTH_HOME", "/home"),
        ),
    )

    tokens: Tokens | dict = field(
        default_factory=lambda: Tokens(
            table=Env.get("AUTH_TOKEN_TABLE", "personal_access_tokens"),
            expiration=Env.get("AUTH_TOKEN_EXPIRATION", None),
            secret_bytes=Env.get("AUTH_TOKEN_SECRET_BYTES", 40),
        ),
    )

    jwt: Jwt | dict = field(
        default_factory=lambda: Jwt(
            enabled=Env.get("AUTH_JWT_ENABLED", False),
            issuer=Env.get("AUTH_JWT_ISSUER", ""),
            audience=Env.get("AUTH_JWT_AUDIENCE", ""),
            client_id=Env.get("AUTH_JWT_CLIENT_ID", ""),
            algorithm=Env.get("AUTH_JWT_ALGORITHM", "PS256"),
            public_keys=Env.get("AUTH_JWT_PUBLIC_KEYS", {}),
            private_key=Env.get("AUTH_JWT_PRIVATE_KEY", None),
            active_kid=Env.get("AUTH_JWT_ACTIVE_KID", None),
            access_ttl=Env.get("AUTH_JWT_ACCESS_TTL", 300),
            leeway=Env.get("AUTH_JWT_LEEWAY", 30),
            refresh_ttl=Env.get("AUTH_JWT_REFRESH_TTL", 2592000),
            refresh_idle_ttl=Env.get("AUTH_JWT_REFRESH_IDLE_TTL", 604800),
            allowed_scopes=Env.get("AUTH_JWT_ALLOWED_SCOPES", ()),
            connection=Env.get("AUTH_JWT_CONNECTION", None),
            families_table=Env.get("AUTH_JWT_FAMILIES_TABLE", "jwt_refresh_families"),
            refresh_table=Env.get("AUTH_JWT_REFRESH_TABLE", "jwt_refresh_tokens"),
        ),
    )

    passwords: PasswordReset | dict = field(
        default_factory=lambda: PasswordReset(
            expiration=Env.get("AUTH_PASSWORD_RESET_EXPIRATION", 60),
            throttle=Env.get("AUTH_PASSWORD_RESET_THROTTLE", 60),
            table=Env.get("AUTH_PASSWORD_RESET_TABLE", "password_reset_tokens"),
        ),
    )

    remember: RememberAuth | dict = field(
        default_factory=lambda: RememberAuth(
            cookie=Env.get("AUTH_REMEMBER_COOKIE", "orionis_remember"),
            lifetime=Env.get("AUTH_REMEMBER_LIFETIME", 43200),
            secure=Env.get("AUTH_REMEMBER_SECURE", True),
        ),
    )
```

The `Auth` imported from `orionis.foundation.config.auth` is the configuration entity; the runtime facade lives in `orionis.support.facades`. Fields are typed, immutable entities. They also accept dictionaries using the option names, which are normalized into those entities. Configuration is prepared during startup; changing a separate instance does not reconfigure services in a running application. Restart workers after changing configuration or keys. When configuring with `Application.withConfigAuth()`, avoid a discovered class for the same section: local `config/` configuration takes precedence.

For an application configured in code, set the guard before creation. Read only the selected setting during boot.

```python
app.withConfigAuth(default="session", api_guard="token")
app.create()
api_guard = app.config("auth.api_guard")
```

### default: default guard

`default` accepts `Guards.SESSION`, `Guards.TOKEN`, `Guards.JWT`, or the names `"session"`, `"token"`, and `"jwt"`; JWT requires `jwt.enabled=True`. Configuration strings are normalized to canonical values. Its environment variable is `AUTH_GUARD`, and the project default is `session`.

This setting does not turn WEB routes into API routes or add sessions to API routes. The kernel selects the pipeline from the route registration context. Also, `Auth.attempt()` is always a session operation, even when the default guard is `token`.

### api_guard: select the API credential

`api_guard` accepts `"token"` or `"jwt"`, reads `AUTH_API_GUARD`, and defaults to `token`. It selects the automatic resolver on non-public API routes without changing `default` or WEB routes. A route can override it with `.authGuard("token")` or `.authGuard("jwt")`; selecting disabled JWT causes a configuration error at boot.

### jwt: optional access and refresh profile

`Jwt` contains all sixteen `AUTH_JWT_*` settings, supported both by core configuration and the application file above. It is disabled by default and does not make PyJWT mandatory. Enable it with the `jwt` extra on the existing Orionis dependency, preserving its version constraint and provision trust identifiers and RSA keys; `APP_KEY` and PAT secrets are not JWT keys. The [JWT guide](/en/authentication/jwt) covers every setting, verifier mode, and issuer tables.

### identity: the user model

| Option | Project value | Purpose |
| --- | --- | --- |
| `model` | `"app.models.user.User"` | Import path of the class representing the user. Reads `AUTH_MODEL`. |
| `username` | `"email"` | Attribute used to find the user from submitted credentials. Reads `AUTH_USERNAME`. |

The native provider requires a concrete ORM class implementing `IAuthenticatable`; the `Authenticatable` concern provides the usual implementation. For permissions and tokens, also use `Authorizable`. See [session authentication](/en/authentication/session-authentication) for complete model, column, and hashing examples.

`username` determines the key the provider looks for in the credentials dictionary. If you configure `"username"`, that attribute must exist in the model and login must supply `{"username": ..., "password": ...}`. Password verification uses the hashing service and the model contract; it does not compare against stored plain text.

### session: WEB authentication state

| Option | Value in config/auth.py | Purpose |
| --- | --- | --- |
| `key` | `"_auth_identifier"` | Session key holding the authenticated identifier. Reads `AUTH_SESSION_KEY`. |
| `redirect_to` | `"/login"` | Destination for browser guests when session authentication is required. Reads `AUTH_REDIRECT_TO`. |
| `home` | `"/home"` | Destination used by native login and `GuestMiddleware` for signed-in users. Reads `AUTH_HOME`. |

`redirect_to=None` produces `401` rather than a redirect. JSON/AJAX clients receive `401` even when a login destination exists. The base `SessionAuth()` entity defaults `redirect_to` to `None`; the project file above explicitly sets it to `"/login"`.

Session driver, cookie, encryption, and lifetime belong in `config/session.py`; see [HTTP sessions](/en/sessions). These authentication options do not replace that configuration.

### tokens: personal API credentials

| Option | Default | Purpose |
| --- | --- | --- |
| `table` | `"personal_access_tokens"` | Issued credential table. Reads `AUTH_TOKEN_TABLE`. |
| `expiration` | `None` | Lifetime in **minutes** when issuing a token without `expires_at`. Reads `AUTH_TOKEN_EXPIRATION`. |
| `secret_bytes` | `40` | Random bytes used to generate the secret. Reads `AUTH_TOKEN_SECRET_BYTES`. |

`expiration` accepts `None` or a positive integer; `None` allows tokens without automatic expiration. `secret_bytes` must be an integer from `32` to `128`. Credentials can be revoked independently of expiration. See [token authentication](/en/authentication/personal-access-tokens) for issuance, storage, and transmission.

Only when required storage is missing, [`auth:migrate`](/en/database/commands#auth-migrate) creates the configured token table from the framework definition. It also prepares the five authorization tables and the configured password recovery table. It uses the default SQL connection and its prefix, preserves existing records, and accepts no `--database`. An enabled JWT issuer adds two refresh tables on `auth.jwt.connection`, or the default connection when it is `None`; a verifier without a private key does not create them. Existing tables are preserved: the command **does not upgrade their schema**. Identity and its migrations remain in the application; the command does not create users or insert roles, permissions, or assignments.

### passwords: password recovery

| Option | Default | Purpose |
| --- | --- | --- |
| `expiration` | `60` | Recovery token lifetime, in **minutes**. Reads `AUTH_PASSWORD_RESET_EXPIRATION`. |
| `throttle` | `60` | Minimum interval before issuing another token for the same account, in **seconds**. Reads `AUTH_PASSWORD_RESET_THROTTLE`. |
| `table` | `"password_reset_tokens"` | Recovery token table. Reads `AUTH_PASSWORD_RESET_TABLE`. |

Both limits must be positive integers. Recovery tokens are separate credentials from API Bearer tokens. [Account recovery and verification](/en/authentication/account-recovery) explains the broker and native routes.

`auth:migrate` creates `auth.passwords.table` from the core schema. Its name and `auth.tokens.table` must differ from each other and from `permissions`, `roles`, `model_has_permissions`, `model_has_roles`, and `role_has_permissions`, ignoring case; a JWT issuer also checks its refresh tables on their connection. A collision is rejected before tables are created. Changing a configured name does not relocate existing records. See the [authentication storage setup](/en/database/migrations#authentication-storage).

### remember: optional persistent access

| Option | Default | Purpose |
| --- | --- | --- |
| `cookie` | `"orionis_remember"` | Persistent cookie name. Reads `AUTH_REMEMBER_COOKIE`. |
| `lifetime` | `43200` | Lifetime in **minutes**, equivalent to 30 days. Reads `AUTH_REMEMBER_LIFETIME`. |
| `secure` | `True` | Requires HTTPS when issuing the credential. Reads `AUTH_REMEMBER_SECURE`. |

This cookie is separate from the session cookie. It is used when login calls `Auth.attempt(credentials, remember=True)`; configuration alone does not activate it. Its name allows ASCII alphanumeric characters, `_`, and `-`; lifetime must be a positive integer and `secure` a real boolean.

For development over local HTTP, `AUTH_REMEMBER_SECURE=bool:false` allows testing that flow. Names starting with `__Host-` or `__Secure-` require `secure=True`. The [session authentication guide](/en/authentication/session-authentication) covers the form, restoration, and logout.

## Configure through .env

With the file above, these values reproduce its defaults:

```dotenv
AUTH_GUARD=session
AUTH_API_GUARD=token
AUTH_JWT_ENABLED=bool:false
AUTH_MODEL=app.models.user.User
AUTH_USERNAME=email
AUTH_SESSION_KEY=_auth_identifier
AUTH_REDIRECT_TO=/login
AUTH_HOME=/home
AUTH_TOKEN_TABLE=personal_access_tokens
AUTH_TOKEN_EXPIRATION=null
AUTH_TOKEN_SECRET_BYTES=int:40
AUTH_PASSWORD_RESET_EXPIRATION=int:60
AUTH_PASSWORD_RESET_THROTTLE=int:60
AUTH_PASSWORD_RESET_TABLE=password_reset_tokens
AUTH_REMEMBER_COOKIE=orionis_remember
AUTH_REMEMBER_LIFETIME=int:43200
AUTH_REMEMBER_SECURE=bool:true
```

To limit new tokens to one hour, change only `AUTH_TOKEN_EXPIRATION=int:60`. To disable the login redirect, use `AUTH_REDIRECT_TO=null`. The `int:` and `bool:` prefixes and the `null` literal provide the required types; do not use `"None"` as a table name or lifetime.

`Auth.guard(name=None)` returns an `IGuard` from `orionis.auth.contracts`. The selected guard exposes a `name` property. `await guard.resolve(request)` returns `None` for a guest or a `GuardResult` with `identity`, `guard`, optional `abilities` and `credential_id`. The manager registers session and `TokenGuard`, adding `JwtGuard` only when JWT is enabled. Adding a string to the configuration does not register another guard.

In an HTTP action, resolve the named guard for this request. Use the separate session action for validated form data.

```python
from orionis.support.facades import Auth

async def resolve_request(request):
    guard = Auth.guard("token")
    return await guard.resolve(request)

async def sign_in(credentials):
    return await Auth.attempt(credentials)
```

### Check which value is being used

`AUTH_TOKEN_EXPIRATION=int:60` means a PAT lifetime of **60 minutes**; `AUTH_JWT_ACCESS_TTL=int:300` means an access JWT lifetime of **300 seconds**. The prefix expresses the type, not the unit. `bool:false` produces a false boolean and `null` produces `None`; a string such as `str:false` remains text and cannot replace a boolean option.

Follow an option through `.env` → `Env.get(...)` → entity (`Tokens`, `Jwt`, etc.) → startup configuration → service. The entity validates types and ranges before use. The application file does not need `cast()`: it does not convert runtime values. Read a setting in code with `app.config("auth.api_guard")` or the particular key you need; avoid printing the entire configuration, which may contain other services' data.

If behavior does not change, check whether the process is still running, whether `config/auth.py` contains a fixed value, and whether your application uses compiled configuration. Update or invalidate it through your project's [startup and compilation flow](/en/getting-started/architecture-and-lifecycle), then restart its workers. Creating a different `Jwt()` inside a controller does not replace the already-started codec.

## Supply a different identity provider

All three guards resolve `IIdentityProvider` from the container. The framework binds `ModelIdentityProvider` by default. To supply another implementation, explicitly replace the `IIdentityProvider` registration in an application service provider before guards are resolved; a binding without `override=True` does not replace the existing registration. Implement these async methods:

| Method | Expected result |
| --- | --- |
| `retrieveById(identifier)` | An `IAuthenticatable` or `None` when the identity cannot be found. |
| `retrieveByCredentials(credentials)` | Look up the identity by its public login fields. Return the identity or `None`. |
| `validateCredentials(identity, credentials)` | Verify the submitted credentials and return `bool`. |
| `updateRememberToken(identity, expected, token)` | For persistent login, replace the stored token conditionally and report whether the update succeeded. A `None` replacement revokes it. The inherited implementation returns `False`. |

For the default provider, an unimportable or incompatible `auth.identity.model` raises `IdentityProviderException`. Asking `Auth.guard(name)` for an unregistered name raises `GuardNotFoundException`. Invalid token names, abilities or timestamps can raise `TokenException`. These exceptions are exported from `orionis.auth`.

In a provider integration test, compare credential lookup with lookup by ID. Clear the remember token conditionally using its previous stored value.

```python
async def check_provider(provider, credentials, previous_token):
    user = await provider.retrieveByCredentials(credentials)
    if user is None or not await provider.validateCredentials(user, credentials):
        return False
    stored = await provider.retrieveById(user.getAuthIdentifier())
    if stored is None:
        return False
    return await provider.updateRememberToken(stored, previous_token, None)
```

## Choose your application's flow

- **Browser:** register WEB routes, configure the model and storage, and use [session login](/en/authentication/session-authentication) with CSRF in forms.
- **Personal token API:** issue a credential from an authorized flow and require a [PAT Bearer token](/en/authentication/personal-access-tokens).
- **JWT API:** enable the profile, provision keys, and use [short access and refresh](/en/authentication/jwt) on routes selecting `jwt`.
- **Feature access:** after resolving identity, check [roles and permissions](/en/authentication/authorization) or a [resource policy](/en/authentication/policies).

Configuration selects collaborators and their parameters; restrictions are enforced with [access middleware](/en/authentication/middleware) and controller checks.
