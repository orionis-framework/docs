---
title: "Session authentication"
description: "Identities, credentials, login forms, sessions, persistent login and dependency injection for web applications."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Session authentication is intended for web applications where the browser retains a session cookie. The `session` guard restores the identity from server-side storage and exposes it for the request; the session cookie does not contain the user model or its password.

This guide uses the defaults in the `auth` section, with optional editable configuration in `config/auth.py`. See [configuration and guards](/en/authentication/configuration-and-guards) when changing the model, login field or redirect destinations.

## Integrate authentication into your current controllers

Keep the model, identity provider and login flow your application already uses. Read identity and inject the manager into controllers or services as shown below. If sign-in already works, proceed directly to session and authorization operations; the manual form, account-creation service and Ada are reference implementations and optional checks, not a required login rebuild. Permissions are assigned explicitly by the guides that need them.

## Read the identity and use dependency injection

Always import the facade from `orionis.support.facades`. These reads are synchronous:

| Call | Result |
| --- | --- |
| `Auth.user()` | The request's `IAuthenticatable` or `None`. |
| `Auth.identifier()` | The identity's primary key or `None`. |
| `Auth.check()` | `True` when the request is authenticated. |
| `Auth.guest()` | `True` for a guest request. |
| `Auth.context()` | Current `IAuthenticationContext`, implemented by `AuthenticationContext`. Read `isAuthenticated`, `isGuest`, `identity`, `guard`, `abilities` and `credentialId` as properties. `identifier()` returns the identity’s key or `None`. |

Read or reacquire the context after login, logout or revocation. A retained context stops supplying identity and authorization when it is replaced, its scope closes or another scope uses it. Guard metadata can remain readable.

The API is named `identifier()`; there is no `Auth.id` alias. Any component executing within the request scope can read the identity. Do not retain a request's user in a global variable or shared service.

Injecting `IAuthManager` is an alternative to the facade. Inject `IAuthenticationContext` to inspect the identity resolved for that request. For example, create `app/http/controllers/session_status_controller.py`:

```python
from orionis.auth.contracts import IAuthenticationContext, IAuthManager
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController


class SessionStatusController(BaseController):
    """Expose the current session's authentication state."""

    def __init__(self, auth: IAuthManager) -> None:
        """
        Initialize the controller with its injected collaborator.

        Parameters
        ----------
        auth : IAuthManager
            Authentication manager supplied by the container.

        Returns
        -------
        None
            Store the injected collaborator for subsequent actions.
        """
        self.auth = auth

    async def show(self, context: IAuthenticationContext) -> JSONResponse:
        """
        Report the authentication state resolved for this request.

        Parameters
        ----------
        context : IAuthenticationContext
            Authentication context bound to the current request.

        Returns
        -------
        JSONResponse
            JSON containing the current identity and guard state.
        """
        return response.json({
            "authenticated": self.auth.check(),
            "identifier": self.auth.identifier(),
            "guard": context.guard,
        })
```

Register the action in `routes/web.py`:

```python
from app.http.controllers.session_status_controller import SessionStatusController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route


Route.get("/account/session", [SessionStatusController, "show"]).middleware(
    AuthenticateSessionMiddleware,
)
```

The constructor receives the manager and the action receives the context through their annotations. Both consult the same request; there is no need to construct them or pass `Request` manually. `await auth.attempt(...)`, `await auth.login(identity)` and `await auth.logout()` have the same contract as their `Auth` equivalents.

In a web action, check whether a session exists and read the CSRF value for the current form.

```python
from orionis.support.facades import Auth

context = Auth.context()
signed_in = not Auth.guest()
owner_id = Auth.identifier()
form_token = request.csrfToken()
```

## Prepare the identity and password

**Reference for missing components.** Adapt only what the existing model or account service lacks. The later seeder is optional; skip it when using a test account you already control.

Use your existing identity model, SQL connection and WEB login. Add the concerns, schema columns or routes below only where missing, after reviewing the current implementation. Keep the application's configured database, session storage, cookie and HTTPS policy; the examples do not require switching to SQLite.

Use the existing server origin and preserve its Secure-cookie policy; use HTTPS when that policy requires it. Keep “Remember me” unchecked until configuring its separate secure-cookie setting below. Check that `bootstrap/app.py` registers `web="routes/web.py"` through `app.withRouting(...)` before `app.create()`. If it is already registered, retain it; editing a route file that bootstrap does not load has no effect.

The files introduced below have distinct jobs:

| File | Responsibility |
| --- | --- |
| `database/schemas/users_v1.py` and its application migration | Define and create the identity table. |
| `app/models/user.py` | Expose its authentication and authorization identifiers. |
| `app/services/account_creator.py` | Hash passwords before saving accounts. |
| `database/seeders/s20261215000000_session_demo.py` | Prepare a local account through that service. |
| `app/http/schemas/auth/login.py` | Validate submitted form fields. |
| `app/http/controllers/auth/session_controller.py` | Perform login and logout. |
| `routes/web.py` | Connect URLs, actions and access middleware. |
| `resources/views/auth/*.html` | Render the form, private page and CSRF fields. |

The model configured in `auth.identity.model` must implement `IAuthenticatable`. For an ORM model, use the `Authenticatable` mixin: it reads the primary key from model metadata and the password hash from `AUTH_PASSWORD`, which defaults to `"password"`.

The reference application already defines its table in `database/schemas/users_v1.py` and its model in `app/models/user.py`:

```python
from typing import ClassVar

from database.schemas.users_v1 import USERS_V1
from orionis.auth import Authenticatable, Authorizable, MustVerifyEmail
from orionis.orm import Model
from orionis.orm.schema.table import TableDefinition


class User(Model, Authenticatable, Authorizable, MustVerifyEmail):
    """Declare the application's authenticatable and verifiable identity."""

    table_definition: TableDefinition = USERS_V1

    casts: ClassVar[dict[str, str]] = {
        "active": "bool",
        "email_verified_at": "datetime",
    }
    hidden: ClassVar[list[str]] = ["password", "remember_token"]
    fillable: ClassVar[list[str]] = ["name", "email", "password", "active"]
```

Adapt the existing model; a second user model is unnecessary. Its table and migration must exist on the configured database connection. The relevant fields are:

| Field | Purpose |
| --- | --- |
| Primary key, usually `id` | Identifier persisted in the session. Integer, UUID and text keys are supported. |
| `email` | Default lookup field; change it through `auth.identity.username`. |
| `password` | Password hash. Change its attribute name through `User.AUTH_PASSWORD`. The credential key submitted to `attempt()` remains `"password"`. |
| `active` | `attempt()` and persistent-login restoration require the boolean `True`. The cast matters when a driver returns numeric values. |
| `remember_token` | Nullable column used for persistent login; the reference schema allocates 100 characters. |

`Authorizable` supplies the owner type and identifier used by role, permission and token services; `MustVerifyEmail` marks accounts requiring the built-in verification workflow. Neither replaces `Authenticatable`. See [authorization](/en/authentication/authorization) and [registration and recovery](/en/authentication/account-recovery).

The identity provider looks up only the configured username field and verifies the password using the hashing service. Adding `{"active": True}` or other filters to the credentials does not add query conditions.

When creating an account, persist the result of `await Hash.make(...)`. For example, in `app/services/account_creator.py`:

```python
from app.models.user import User
from orionis.support.facades import Hash


class AccountCreator:
    """Create accounts from validated application data."""

    async def create(self, name: str, email: str, password: str) -> User:
        """
        Persist an active account with a hashed password.

        Parameters
        ----------
        name : str
            Validated display name for the account.
        email : str
            Validated email address supplied by the application.
        password : str
            Validated plaintext password to hash before persistence.

        Returns
        -------
        User
            Persisted account containing the encoded password hash.
        """
        user = await User.create(
            {
                "name": name,
                "email": email,
                "password": await Hash.make(password),
                "active": True,
            },
        )
        if user.getAuthIdentifier() is None:
            message = "The account could not be persisted."
            raise RuntimeError(message)
        return user
```

This service assumes already validated input and does not implement a complete registration or email verification workflow. Assigning a password does not hash it automatically. See [password storage](/en/cryptography/hashing/password-storage) for algorithm and cost settings.

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

<a id="local-account"></a>

### Prepare an account you can sign in with

**Optional data for the Ada matrix.** If an authorized test account exists, use it with the current login and skip this seeder. Later examples using `ada@example.com` refer specifically to this synthetic account; adapt their identifiers when using another owned account. Never adopt somebody else’s account or run global seeders just to follow a guide.

Save the service above before adding `database/seeders/s20261215000000_session_demo.py`. Use an unused seeder sequence after your existing seeders; [seeder discovery](/en/database/seeders#ordering-and-identity) explains how the filename is tracked.

```python
from app.models.user import User
from app.services.account_creator import AccountCreator
from orionis.database import Seeder


class SessionDemoSeeder(Seeder):
    """Prepare one local account without replacing existing credentials."""

    def __init__(self, accounts: AccountCreator) -> None:
        """
        Retain the service that hashes and persists account credentials.

        Parameters
        ----------
        accounts : AccountCreator
            Application account service supplied by the container.

        Returns
        -------
        None
            Store the account creation dependency.
        """
        self.accounts = accounts

    async def run(self) -> None:
        """
        Create the local demonstration account when its address is unused.

        Returns
        -------
        None
            Persist a new account or reject an address already in use.

        Raises
        ------
        ValueError
            If the exercise address already belongs to another account.
        """
        if await User.where("email", "ada@example.com").exists():
            message = "Choose an unused session demonstration email address."
            raise ValueError(message)
        await self.accounts.create(
            "Ada Lovelace",
            "ada@example.com",
            "LocalPassword123!",
        )
```

The identity lookup column must have an enforced UNIQUE constraint. The preflight improves the message, while a strict insert rejects a simultaneous duplicate; it never changes another account's password or status.

The container constructs the seeder and injects `AccountCreator`. Its `run()` receives no extra method parameters. From the project root, run:

```bash
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

`migrate` creates the application's `users` table; `auth:migrate` prepares permission, PAT and recovery storage; `seed` runs all pending application seeders, including this one. An existing table still needs its original migration history. Do not add another users-table migration to an already migrated application.

For this local exercise, sign in as **`ada@example.com` / `LocalPassword123!`**. The seeder sets `active=True` deliberately so email verification is not needed to test sessions. These published demonstration credentials belong only in a disposable local application. If that address already exists, the seeder stops without adopting it. Choose an unused exercise address and update later PAT/middleware references consistently before first execution. Changing a seeder already recorded as applied does not run it again. A regular registration workflow is covered in [account verification](/en/authentication/account-recovery#email-verification).

## Build a login form and controller

**Alternative when a login is missing.** Keep your current controller, routes, views and redirects when they already implement this flow. The complete set below shows how to add it when absent; `/login` and `/home` are this example’s conventions, not paths required by the guard.

The following example defines its own routes. If your `routes/web.py` already calls `Route.auth()`, use the [built-in alternative](#use-the-built-in-routes) or replace those definitions before copying this example, to avoid duplicate `/login` and `/logout` routes.

### Validate credentials

Create `app/http/schemas/auth/login.py`:

```python
from orionis.schemas import Schema
from orionis.schemas.constraints import Email, MinLength
from orionis.schemas.fields import Field, Nullable


class LoginSchema(Schema):
    """Validate the credentials submitted by the login form."""

    email: Field[str, Email()]
    password: Field[str, MinLength(8)]
    remember: Nullable[str] = None
```

The kernel validates the payload and injects `LoginSchema` into the action. A checked HTML checkbox submits `"on"`; an unchecked checkbox omits the field. The example therefore compares that value explicitly instead of converting any string to `bool`. The eight-character minimum is this form's policy; the identity provider also checks its credential limits. See [validation](/en/validation).

### Handle login, the private page and logout

Create `app/http/controllers/auth/session_controller.py`:

```python
from app.http.schemas.auth.login import LoginSchema
from orionis.http import HttpResponse, response
from orionis.http.base import BaseController
from orionis.support.facades import Auth, View


class SessionController(BaseController):
    """Handle browser sign-in, private pages and sign-out."""

    async def loginForm(self) -> HttpResponse:
        """
        Render the browser sign-in form.

        Returns
        -------
        HttpResponse
            HTML sign-in form.
        """
        return await View.make("auth.login")

    async def login(self, payload: LoginSchema) -> HttpResponse:
        """
        Authenticate the submitted credentials and redirect the browser.

        Parameters
        ----------
        payload : LoginSchema
            Validated credentials or recovery data supplied by the client.

        Returns
        -------
        HttpResponse
            Redirect to the private page or back to the form with errors.
        """
        authenticated = await Auth.attempt(
            {"email": payload.email, "password": payload.password},
            remember=payload.remember == "on",
        )
        if not authenticated:
            return (
                response.redirect("/login", 303)
                .withInput({"email": payload.email})
                .withErrors({"email": "These credentials do not match our records."})
            )
        return response.redirect("/home", 303)

    async def home(self) -> HttpResponse:
        """
        Render the authenticated account page.

        Returns
        -------
        HttpResponse
            HTML page for the authenticated identity.
        """
        return await View.make("auth.home", user=Auth.user())

    async def logout(self) -> HttpResponse:
        """
        Invalidate the browser login and redirect to sign-in.

        Returns
        -------
        HttpResponse
            Redirect after clearing authentication state.
        """
        await Auth.logout()
        return response.redirect("/login", 303)
```

`Auth.attempt()` returns a `bool`, not the user. After it returns `True`, `Auth.user()` and `Auth.identifier()` already expose the identity in that same request. The example uses the same error for an unknown username, incorrect password or inactive account. Only the email is retained for filling the form again.

### Register web routes

In `routes/web.py`:

```python
from app.http.controllers.auth.session_controller import SessionController
from orionis.auth.middleware import AuthenticateSessionMiddleware, GuestMiddleware
from orionis.support.facades import Route


Route.group(middleware=GuestMiddleware, routes=[
    Route.get("/login", [SessionController, "loginForm"]).name("login"),
    Route.post("/login", [SessionController, "login"]),
])

Route.group(middleware=AuthenticateSessionMiddleware, routes=[
    Route.get("/home", [SessionController, "home"]).name("home"),
    Route.post("/logout", [SessionController, "logout"]).name("logout"),
])
```

The web pipeline already starts the session, validates CSRF and resolves the identity. `GuestMiddleware` restricts the form to guests. `AuthenticateSessionMiddleware` requires authentication before private actions run; identity resolution alone permits guests. Logout is a POST operation protected by CSRF.

### Create the views

Save the form as `resources/views/auth/login.html`:

```jinja
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>Sign in</title>
</head>
<body>
    <h1>Sign in</h1>
    {% if errors.has("email") %}
        <p role="alert">{{ errors.first("email") }}</p>
    {% endif %}
    <form method="post" action="/login">
        {% csrf %}
        <label>
            Email
            <input type="email" name="email" value="{{ old('email', '') }}"
                   autocomplete="username" required>
        </label>
        <label>
            Password
            <input type="password" name="password" minlength="8"
                   autocomplete="current-password" required>
        </label>
        <label>
            <input type="checkbox" name="remember">
            Remember me
        </label>
        <button type="submit">Sign in</button>
    </form>
</body>
</html>
```

And the private page as `resources/views/auth/home.html`:

```jinja
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>Account</title>
</head>
<body>
    <h1>Hello, {{ user.name }}</h1>
    <p>Account identifier: {{ auth().identifier() }}</p>
    <form method="post" action="/logout">
        {% csrf %}
        <button type="submit">Sign out</button>
    </form>
</body>
</html>
```

Open `/login`, enter an existing account with a hashed password and submit the form. After success, the GET redirect to `/home` uses the new session cookie and renders a new CSRF token. For JavaScript requests to these routes, retain cookies and send that token in `X-CSRF-Token` or an `_csrf` field; the token issued before login is no longer valid.

The `auth()`, `old()` and `errors` helpers and `{% csrf %}` tag are included in the view engine. See [view globals](/en/views/globals) for their variants.

<a id="try-the-session"></a>

### Run the complete browser flow

**Optional check of the reference form.** Use the current server and origin with an owned test account. If you kept another login or private page, use those application paths in this sequence; creating Ada or repeating migrations is unnecessary.

Use the server and origin already running. Only if that process is stopped, the following is a local startup example; retain the project’s normal command, TLS and port:

```bash
uv run orionis serve
```

The links below use `http://localhost:8000` as a sample origin: replace it with your application’s origin and adapt `/login` and `/home` if its paths differ.

1. Open `/home` in a private browser window. As a guest you receive `302` to `/login` with the configured redirect above. A client asking for JSON receives `401` instead.
2. Open `/login`. The `200` HTML response supplies a session cookie and a hidden `_csrf` value from `{% csrf %}`. The browser stores the cookie and submits both automatically.
3. Submit the credentials of your owned test account. Only for the optional Ada fixture, use `ada@example.com` and `LocalPassword123!`, leaving “Remember me” unchecked. This manual controller returns `303` to `/home`. The browser follows it and the page displays Ada's name and identifier. The server sends the rotated session cookie; the private form now contains a new CSRF token.
4. Enter an incorrect password in a fresh guest session. The controller redirects to `/login` and shows the generic credential error. The same behavior covers unknown addresses and inactive accounts. Invalid field data is rejected before the action runs.
5. Click **Sign out** on `/home`. The form sends `POST /logout` with the current CSRF value; `303` returns to `/login`. A later `/home` navigation no longer finds that authenticated session.

For an HTTP client such as curl or Postman, retain the cookie jar across requests, first obtain `_csrf` from the GET form, and send it with `email` and `password` as form data on POST. After successful login, GET `/home` again and replace the saved CSRF value with the new form value before making another write. A stale or missing CSRF token produces `419`; sending only email and password is insufficient. Do not manually fabricate the session cookie.

When using the built-in `Route.auth()` alternative, the same fields and rotation apply, but its stock login response is `302`, and stock logout redirects to `/`. Its home page is provided by your application, not registered by `Route.auth()`.

## What the session guard does

`SessionGuard` implements `ISessionGuard` and uses the session attached to `request.state.session`. It does not create a separate authentication store.

```mermaid
flowchart TD
    accTitle: Browser session sign-in in Orionis
    accDescr: The pipeline validates CSRF and credentials, rotates the session and restores identity on the next request.
    A["GET /login"] --> B["Session + CSRF token"]
    B --> C["Form with csrf"]
    C --> D["POST /login"]
    D --> E["Validate CSRF and LoginSchema"]
    E --> F["Find identity and verify password hash"]
    F --> G{"Valid credentials and active=True"}
    G -- No --> H["Redirect with generic error"]
    G -- Yes --> I["Issue or revoke remembered login"]
    I --> J["Rotate session and CSRF token"]
    J --> K["Store identifier and password fingerprint"]
    K --> L["Publish authenticated context and redirect"]
    L --> M["Next request: restore session"]
    M --> N["Retrieve identity and check fingerprint"]
    N --> O["Access middleware and controller"]
```

Login rotates the session identifier, stores the user's key and a fingerprint of the password hash, and generates a new CSRF token. On the next request, the guard queries the identity again and checks that fingerprint. If the user no longer exists or its hash changed, it removes the authentication data and attempts to restore a valid remembered login, if present.

Password sign-in and remember-cookie restoration require the identity’s `active` attribute to be exactly `True`. On subsequent requests the session guard loads the identity again and checks its password fingerprint. If `active` exists and is anything other than `True`, the guard discards the stored login. An identity without that attribute passes this status check when restoring an existing session.

## Persistent login: remember me

`remember=True` allows authentication to be restored when the session no longer contains an identifier. This credential is separate from the regular session cookie and is issued only after `attempt()` verifies the password.

Configure it through `auth.remember` in `config/auth.py`:

| Option | Default | Effect |
| --- | --- | --- |
| `cookie` | `"orionis_remember"` | Persistent cookie name; it must differ from the session cookie. |
| `lifetime` | `43200` minutes | Remembered login deadline, equivalent to 30 days. |
| `secure` | `True` | Requires HTTPS to issue and restore the credential. |

With the defaults, you can test a regular login over local HTTP **without checking** “Remember me”. Checking the option requires HTTPS. Exclusively for local HTTP testing, set `AUTH_REMEMBER_SECURE=bool:false` in that environment file; see [configuration](/en/authentication/configuration-and-guards). This is distinct from `SESSION_SECURE`, which configures the other cookie.

The actual behavior is:

1. After verifying credentials and `active`, the remember component generates a random secret and stores its digest in `remember_token`, bound to the user, expiration and password hash.
2. The browser receives a host-only, `HttpOnly`, `SameSite=Lax` cookie with path `/` and a `Max-Age` based on the configured lifetime.
3. Without a session identity, the guard validates the cookie and digest, rotates the secret and starts a new authenticated session. Rotation preserves the original deadline: browsing does not extend the 30-day period indefinitely.
4. A new login with `remember=True` replaces the user's previous remembered credential. There is one digest per identity, not a separate registry per device.
5. Successful login with `remember=False` revokes the stored remembered credential and expires its cookie. `logout()` also revokes it and removes the cookie.
6. Changing the password hash invalidates the old remembered credential because its digest is bound to that hash.

The provider must be able to update `remember_token`; a missing column or persistence failure prevents issuance and raises `AuthException`. Do not read or construct the cookie manually.

## Sign in an already verified identity and sign out

`await Auth.login(identity)` starts a session for a persisted identity your application has verified through another trusted workflow. **It does not verify a password or `active` and does not issue a remembered credential**; do not call it with an unverified client-supplied identifier.

Unlike the synchronous low-level `SessionGuard.login(request, identity)` method, the manager's public method is asynchronous: it coordinates the operation and immediately publishes the new context.

`await Auth.logout()` revokes the remembered credential, removes the identifier and fingerprint, invalidates the session and makes the current context a guest. Web middleware applies cookie deletion to the response. Deleting a variable, removing a cookie through JavaScript or redirecting to `/login` does not perform this lifecycle.

Check `request.csrfToken()` in the same request. Signing in rotates the CSRF token. Once `await Auth.logout()` invalidates the session, the method immediately returns `None`, before the browser receives the response. Revoking a personal access token or JWT refresh credential is a separate operation.

The manager's `attempt()`, `login()` and `logout()` always use the session guard, even if `auth.default` is `"token"`. They require an active HTTP request; login additionally requires the web pipeline's session. For API clients, use [personal access tokens](/en/authentication/personal-access-tokens) or optional [JWT](/en/authentication/jwt).

Call this service only after verifying the identity in an existing web session flow. Never accept an arbitrary account ID as proof.

```python
from orionis.support.facades import Auth

async def start_session(verified_identity):
    await Auth.login(verified_identity)
    assert Auth.check()
```

## Use the built-in routes

If you prefer the included screens and controllers, register once in `routes/web.py`:

```python
from orionis.support.facades import Route


Route.auth()
```

This helper adds login/logout, registration, email verification and password recovery. It does not automatically protect your other pages: apply `AuthenticateSessionMiddleware` where appropriate.

Customize the login controller through `Route.auth(login_controller=LoginController)`; it must provide the `index`, `login` and `logout` actions used by the helper. This page's manual example uses `loginForm`, so it cannot be passed directly as that replacement.

See the [built-in routes and screens](/en/authentication/account-recovery) and [authentication middleware](/en/authentication/middleware).

### Identity contract accessors

`Authenticatable` implements the model's identity accessors: `getAuthIdentifierName()` returns its primary-key attribute name, `getAuthIdentifier()` returns its value (or `None` when that attribute is unset), and `getAuthPassword()` returns the stored hash, or `""` when the attribute is absent or is not a string. These methods are synchronous. Set the class constant `AUTH_PASSWORD` when the hash uses a different model attribute; the default is `"password"`. Never include the result of `getAuthPassword()` in an HTTP response.

Test your persisted model without printing the password hash.

```python
key = user.getAuthIdentifierName()
assert getattr(user, key) == user.getAuthIdentifier()
assert user.getAuthPassword()
```
