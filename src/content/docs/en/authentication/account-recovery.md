---
title: "Account recovery and verification"
description: "Configure recovery routes, reset passwords with PasswordBroker and verify account email addresses."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Recovery changes a password when the user can no longer sign in. Email verification confirms access to an account's address before activation. These are separate workflows: a recovery link is not a personal API token, and verifying an address does not automatically start a session.

Orionis includes routes, controllers, schemas and templates for these workflows. Use that integration or inject `PasswordBroker` into your own controllers. Persistent cookie-based sign-in is covered in [browser authentication](/en/authentication/session-authentication).

## Use PasswordBroker in your own controller

Integrate the broker into your current recovery controller. Keep the application’s model, recovery store, mailer, forms, origin and session/CSRF context. If equivalent pages already exist, adapt the module’s URLs and view names to them; do not replace the login with `Route.auth()`. The built-in page set is described later as an alternative when that flow is absent. Use only an owned test account to verify a password change.

The container can construct `PasswordBroker` and inject it into a constructor or method. Its three operations are asynchronous:

| Method | Result and purpose |
| --- | --- |
| `issue(email)` | `(identity, plain_token)` when issued; `None` for an unknown identity or while issuance is throttled. It does not send mail itself. |
| `valid(email, token)` | `bool`; checks the link without consuming it. |
| `reset(email, token, password)` | Identity when the change commits; `None` when it cannot consume a valid, current token. The service handles hashing and persistence. |

This controller is a JSON alternative for applications retaining the `Route.auth()` pages and requesting links or completing resets from JavaScript. Create `app/http/controllers/account_recovery_controller.py`:

```python
from urllib.parse import urlencode

from orionis.auth.passwords.broker import PasswordBroker
from orionis.background.task import BackgroundTask
from orionis.http import JSONResponse, Request, response
from orionis.http.default.schemas.forgot_password import ForgotPasswordSchema
from orionis.http.default.schemas.reset_password import ResetPasswordSchema
from orionis.mail.entities.content import Content
from orionis.support.facades import Mail

_MAX_EMAIL_LENGTH = 255
_RESET_TOKEN_LENGTH = 43


class AccountRecoveryController:
    """Handle password recovery through JSON responses."""

    def __init__(self, broker: PasswordBroker) -> None:
        """
        Initialize the controller with its injected collaborator.

        Parameters
        ----------
        broker : PasswordBroker
            Password-reset service supplied by the container.

        Returns
        -------
        None
            Store the injected collaborator for subsequent actions.
        """
        self.broker = broker

    async def requestLink(
        self,
        payload: ForgotPasswordSchema,
        request: Request,
    ) -> JSONResponse:
        """
        Prepare a uniform receipt and defer private link delivery.

        Parameters
        ----------
        payload : ForgotPasswordSchema
            Validated credentials or recovery data supplied by the client.
        request : Request
            Current HTTP request and its query or trusted origin data.

        Returns
        -------
        JSONResponse
            Uniform acceptance response with an attached background task.
        """
        return response.json(
            {"message": "If an account matches, a reset link will be sent."},
            status_code=202,
            headers={"Cache-Control": "no-store"},
            background=BackgroundTask(self.sendLink, payload.email, request.baseUrl),
        )

    async def sendLink(self, email: str, base_url: str) -> None:
        """
        Deliver a newly issued reset link to its account owner.

        Parameters
        ----------
        email : str
            Validated email address supplied by the application.
        base_url : str
            Application origin used to construct the private reset link.

        Returns
        -------
        None
            Send the private link when issuance succeeds.
        """
        issued = await self.broker.issue(email)
        if issued is None:
            return
        user, token = issued
        reset_url = base_url.rstrip("/") + "/reset-password?" + urlencode({
            "email": user.email,
            "token": token,
        })
        await Mail.to(user.email).subject("Reset your password").send(
            Content(
                view="emails.reset-password",
                data={
                    "user_name": getattr(user, "name", ""),
                    "reset_url": reset_url,
                    "expires_minutes": self.broker.settings.expiration,
                },
            ),
        )

    async def check(
        self,
        request: Request,
        broker: PasswordBroker,
    ) -> JSONResponse:
        """
        Report whether a reset proof is currently usable.

        Parameters
        ----------
        request : Request
            Current HTTP request and its query or trusted origin data.
        broker : PasswordBroker
            Password-reset service supplied by the container.

        Returns
        -------
        JSONResponse
            JSON reporting the current validity of the supplied proof.
        """
        email = request.queryParams.get("email", "")
        token = request.queryParams.get("token", "")
        valid = (
            isinstance(email, str)
            and len(email) <= _MAX_EMAIL_LENGTH
            and isinstance(token, str)
            and len(token) == _RESET_TOKEN_LENGTH
            and await broker.valid(email, token)
        )
        return response.json(
            {"valid": valid},
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )

    async def reset(self, payload: ResetPasswordSchema) -> JSONResponse:
        """
        Consume a reset proof and store the validated password.

        Parameters
        ----------
        payload : ResetPasswordSchema
            Validated credentials or recovery data supplied by the client.

        Returns
        -------
        JSONResponse
            Success message or a generic rejection for an unusable proof.
        """
        user = await self.broker.reset(payload.email, payload.token, payload.password)
        if user is None:
            return response.json(
                {"message": "Invalid or expired reset link"},
                status_code=400,
                headers={"Cache-Control": "no-store"},
            )
        return response.json(
            {"message": "Password updated. Sign in with your new password."},
            headers={"Cache-Control": "no-store"},
        )
```

Add these routes to `routes/web.py` alongside the helper providing HTML pages:

```python
from app.http.controllers.account_recovery_controller import AccountRecoveryController
from orionis.auth.middleware import GuestMiddleware
from orionis.support.facades import Route

Route.group(
    prefix="/account/password",
    middleware=GuestMiddleware,
    routes=[
        Route.post("/requests", [AccountRecoveryController, "requestLink"]),
        Route.get("/valid", [AccountRecoveryController, "check"]),
        Route.post("/reset", [AccountRecoveryController, "reset"]),
    ],
)
```

These are still WEB routes, retaining CSRF protection on POST requests. A JavaScript client must send `Accept: application/json` and the form's CSRF token, for example in `X-CSRF-Token`. Injected `ForgotPasswordSchema` and `ResetPasswordSchema` validate payloads before their actions run; see [validation](/en/validation) and [requests](/en/http/requests).

To complete the change, send this payload:

```json
{
  "email": "ada@example.com",
  "token": "REPLACE_WITH_THE_43_CHARACTER_RESET_TOKEN",
  "password": "NewPassword123!",
  "password_confirmation": "NewPassword123!"
}
```

Replace `token` with the link's secret; the example text is a placeholder rather than a valid token. The schema requires exactly 43 URL-safe characters, an 8-to-1024-character password containing uppercase, lowercase and a digit, and matching confirmation. The broker receives an already validated password: it does not enforce these rules itself.

This alternative returns JSON and uses the same broker; it does not itself send the post-change confirmation email sent by the default controller.

In the reset service, normalize the submitted address and hash the new password only after the broker validates the reset. A later trusted sign-in is a separate action.

```python
from orionis.support.facades import Auth, Hash

async def reset_fields(user, email: str, new_password: str):
    return user.getAuthIdentifier(), email.strip().lower(), await Hash.make(new_password)

async def sign_in_verified_user(user):
    await Auth.login(user)
```

### Call the JSON alternative from a guest page

Keep `Route.auth()` for the HTML pages and add the custom controller/routes above. Open `/forgot-password` as a guest and use its developer console on the application's origin. The form supplies the session and CSRF value needed by these WEB POST endpoints:

```javascript
const recoveryCsrf = document.querySelector('input[name="_csrf"]').value;
const receiptResponse = await fetch("/account/password/requests", {
  method: "POST",
  credentials: "same-origin",
  headers: {
    Accept: "application/json",
    "Content-Type": "application/json",
    "X-CSRF-Token": recoveryCsrf,
  },
  body: JSON.stringify({ email: "ada@example.com" }),
});
const receipt = await receiptResponse.json();
```

Success returns `202` with the uniform message. Inspect the new `.eml` and open its reset URL. In that `/reset-password` page's console, take the email/token from the URL and the CSRF value from its form:

```javascript
const resetParams = new URL(window.location.href).searchParams;
const resetCsrf = document.querySelector('input[name="_csrf"]').value;
const resetResponse = await fetch("/account/password/reset", {
  method: "POST",
  credentials: "same-origin",
  headers: {
    Accept: "application/json",
    "Content-Type": "application/json",
    "X-CSRF-Token": resetCsrf,
  },
  body: JSON.stringify({
    email: resetParams.get("email"),
    token: resetParams.get("token"),
    password: "ChangedLocalPassword123!",
    password_confirmation: "ChangedLocalPassword123!",
  }),
});
const resetResult = await resetResponse.json();
```

| Operation | Result |
| --- | --- |
| `POST /account/password/requests` with valid email and CSRF | `202`, whether or not the account exists; issuance/delivery may be throttled. |
| `GET /account/password/valid?email=…&token=…` | `200` with `{"valid": true}` or `false`; it does not consume the secret. URL-encode both values. |
| Reset with a valid, unused proof and matching strong passwords | `200`; sign in through `/login` separately. |
| Reset with validly shaped but expired, consumed or tampered proof | `400` with the generic invalid-link message. |
| Invalid email/token shape, weak password or mismatched confirmation | `422` before the action runs when JSON is requested. |
| Missing or invalid session/CSRF proof | `419` before the action runs. |

Do not request another reset just to obtain a token to paste into this example: use the link already issued, or wait for the configured throttle interval. JSON reset intentionally sends no post-change notification; add your application's delivery after a successful reset if required.

### How links are protected and consumed

The recovery secret uses `secrets.token_urlsafe(32)`, producing 43 characters. Only its SHA-256 digest is stored. The record also contains the identity identifier and a fingerprint of the stored password: changing that password invalidates an earlier link.

`valid()` does not reserve a token; another request may consume it afterwards. `reset()` checks again, hashes before opening the transaction and uses conditional writes inside it to:

1. Mark the token consumed by setting its stored value to `None`.
2. Update the password only if the identity and previous hash still match.
3. Clear `remember_token` when the model has that column.
4. Revoke personal access tokens if the identity implements `IAuthorizable`.
5. Revoke the owner's refresh families for the JWT profile when it implements `IAuthorizable` and a JWT issuer is enabled and configured.

If updating the identity fails, the transaction does not commit consumption. A consumed, expired, replaced or tampered token, or one associated with another password, cannot change it again.

Previous sessions storing the password fingerprint stop resolving the identity on their next request because the hash changed. The broker does not enumerate or physically delete every session-store record. Resetting does not create a new session: the user signs in again. Revoking refresh families does not immediately invalidate issued access JWTs. They can remain accepted until expiration plus leeway, subject to the remaining identity checks. See [JWT and refresh](/en/authentication/jwt).

## Prepare the application

Review this preparation only when the chosen flow lacks a required store, contract or template. An application that already recovers accounts does not need to migrate again or seed an account to use the broker.

Configure the database connection, the identity model in the `auth` section and [mail delivery](/en/mail). Recovery, registration and verification resolve `auth.identity.model`; its default is `app.models.user.User`. The editable `config/auth.py` file is optional, as explained in [configuration and guards](/en/authentication/configuration-and-guards).

The `users` table and its migration belong to the application. `auth:migrate` prepares the core recovery table using `auth.passwords.table` (`AUTH_PASSWORD_RESET_TABLE`, default `password_reset_tokens`), alongside personal access tokens and authorization. Recovery stores one record per email address, with the token digest, user identifier, password fingerprint, and issuance time.

For a new database, apply application migrations and prepare internal storage from the project root:

```bash
uv run orionis migrate
uv run orionis auth:migrate
```

`auth:migrate` prepares those tables on the default SQL connection with its prefix, preserves existing records, and does not change migration history. An enabled JWT issuer also prepares its refresh tables on the JWT connection; see [JWT and refresh](/en/authentication/jwt). Configured recovery and personal access token table names must differ from each other and from authorization tables, ignoring case. Run application seeders after preparing the tables. For existing databases, see the [authentication storage setup](/en/database/migrations#authentication-storage). Registering routes does not create an account or configure mail delivery.

<a id="local-mail"></a>

### Configure local mail before trying a link

Check recovery with an existing account you control and an authorized mailbox. Creating Ada is unnecessary; its [optional seeder](/en/authentication/session-authentication#local-account) only supplies a synthetic identity when no suitable one exists. Keep `APP_KEY`: verification links depend on it. An unknown address intentionally receives the same public receipt.

Use the application's current mailer and sender. Do not change its global delivery configuration to try account recovery. Use only an authorized test account and a mailbox you control. If the current mailer is `file`, inspect the `.eml` at its configured path; if it is SMTP, inspect that controlled mailbox. Mail setup is covered in the existing [Mail application guide](/en/mail).

The file transport writes complete `.eml` messages under `storage/mail`; it does not contact SMTP or deliver to the recipient. The directory must be writable and its filesystem must support hard links. Open the generated message in a mail client and follow its actual reset or verification URL. Do not copy an example placeholder into the browser. See [prepare and inspect your first message](/en/mail#prepare-and-inspect-your-first-message) for transport details and [SMTP](/en/mail/transports-and-extensions) when moving to real delivery.

Restart the application after changing `.env`. Keep your key stable between link issuance and validation; do not regenerate it to fix a mail configuration problem. The `resources/views/auth` and `resources/views/emails` files listed next must belong to this application, and `bootstrap/app.py` must load `web="routes/web.py"` before `app.create()`.

## Enable the built-in pages

**Optional alternative for a flow not yet implemented.** Keep current routes when they already handle login, registration and recovery. `Route.auth()` registers a complete set that must not overlap them; injecting `PasswordBroker` does not require that helper.

Keep one `Route.auth()` registration. If you used the session guide's manual `/login` and `/logout` routes, replace those duplicated definitions before enabling this helper; retain your application's `/home` route.

Register this once in `routes/web.py`:

```python
from orionis.support.facades import Route

Route.auth()
```

The helper must run in the WEB routing context, which supplies sessions and CSRF protection. It registers ten routes:

| Method and URL | Action | Route name | Access |
| --- | --- | --- | --- |
| `GET /login` | `LoginController.index` | Unnamed. | Guests. |
| `POST /login` | `LoginController.login` | `login` | Guests. |
| `GET /sign-up` | `RegisterController.index` | Unnamed. | Guests. |
| `POST /sign-up` | `RegisterController.register` | `register` | Guests. |
| `GET /forgot-password` | `ForgotPasswordController.index` | Unnamed. | Guests. |
| `POST /forgot-password` | `ForgotPasswordController.sendResetLinkEmail` | `forgot-password` | Guests. |
| `GET /reset-password` | `ForgotPasswordController.showResetForm` | `password.reset` | Guests. |
| `POST /reset-password` | `ForgotPasswordController.resetPassword` | `password.update` | Guests. |
| `GET /verify-email` | `RegisterController.verifyEmail` | `verify-email` | Any visitor. |
| `POST /logout` | `LoginController.logout` | `logout` | Authenticated session. |

The first eight routes use `GuestMiddleware`; the last uses `AuthenticateSessionMiddleware`. Verification accepts visitors with or without a session so a link opened in an authenticated browser can still work. See [middleware](/en/authentication/middleware) for access behavior.

The project's template structure is:

```text
resources/views/
├── layouts/auth.html
├── auth/
│   ├── login.html
│   ├── register.html
│   ├── forgot-password.html
│   ├── reset-password.html
│   └── verify-email.html
└── emails/
    ├── reset-password.html
    └── verify-email.html
```

Keep or adapt these templates when using the included controllers. `Route.auth()` registers routes; it does not generate template files. POST forms must include `{% csrf %}`.

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py")
app.create()
```

## Password recovery workflow

1. The user opens `/forgot-password` and submits an address. `ForgotPasswordSchema` requires a valid email of at most 255 characters.
2. The controller returns a private redirect to the form with a uniform message: if a matching account exists, it will receive a link. Lookup and delivery run through `BackgroundTask` after the response.
3. `PasswordBroker.issue()` normalizes the address, looks up the identity and checks the issuance interval. When issuance is allowed, it stores a digest and returns the secret to delivery code.
4. The email renders `emails/reset-password.html` with `user_name`, `reset_url` and `expires_minutes`. Its link points to `/reset-password?email=…&token=…`, built from `request.baseUrl` with parameters encoded by `urlencode()`.
5. Opening the link checks the token without consuming it and displays `auth/reset-password.html`. An invalid link returns that view with status `400`, without retaining its email or token in the form.
6. The user submits email, token, password and confirmation. The controller checks the link again, validates `ResetPasswordSchema` and calls `broker.reset()`.
7. A successful change redirects to `/login` and sends a change notification in another background task. The user must sign in with the new password.

```mermaid
flowchart TD
    accTitle: Password recovery in Orionis
    accDescr: The server delivers a private link, validates its proof and consumes the token while updating the password in a transaction.
    A[Recovery form] --> B[Uniform browser response]
    B --> C[Background task: issue and email]
    C --> D[User opens the link]
    D --> E{Valid and current token}
    E -->|No| F[Invalid form: 400]
    E -->|Yes| G[New password form]
    G --> H[Validate password and confirmation]
    H --> I[reset: consume and update in transaction]
    I --> J{Change committed}
    J -->|No| F
    J -->|Yes| K[Redirect to login and email notification]
```

The flow applies `Cache-Control: no-store`, `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex, nofollow` to recovery responses. Password values are not saved as old form input. Password validation errors are shown without losing a link that is still valid.

`BackgroundTask` belongs to the response in the current process; it is not a durable queue. Configure and test the mail transport. Applications requiring persistent delivery retries must integrate that delivery strategy.

### Complete a reset in the browser

**Optional verification of the built-in pages.** Use the current origin and server with your existing test account and mail transport. The steps below describe `Route.auth()` conventions; adapt the destinations and message inspection to your own pages and mailer when retaining another flow. Do not switch to file mail or start another server to perform this check.

1. Open `/forgot-password` in a guest browser session. If you are signed in, use the application's CSRF-protected logout form first or open a private window. `GuestMiddleware` redirects an authenticated browser away from recovery pages.
2. Submit your owned test account’s address; `ada@example.com` belongs only to the session seeder’s optional matrix. The browser includes the hidden `_csrf` field and session cookie. The stock controller answers with `302` back to the form and the uniform receipt. An unknown address gets the same redirect/message but no matching reset message.
3. Wait for background delivery and inspect the account’s authorized mailbox. Only when the current mailer is `file`, open its new `.eml` at the configured path, normally `storage/mail`. Follow the actual `/reset-password?email=…&token=…` link; the GET returns `200` and retains the email and 43-character secret in hidden form fields. Opening it alone does not change the password.
4. Submit `ChangedLocalPassword123!` in both password fields. The form sends the hidden email, token and current CSRF value. On success the stock controller returns `302` to `/login` and prepares the change-notification email. Sign in using the new password; the previous one no longer works.
5. Reopen the consumed link. The reset form returns `400`; the secret cannot be reused. An expired or tampered link has the same rejection. Submitting a new request immediately may produce no second message because of the per-address throttle described below.

Use the actual link from your message rather than manually choosing a token. `419` means the POST lacked the matching session/CSRF proof. If the browser shows validation errors, correct the fields while the link is still valid; a `302` receipt alone does not prove that mail delivery succeeded, so inspect the file transport output or application logs.

### PasswordBroker configuration

| `auth.passwords` option | Environment variable | Default |
| --- | --- | --- |
| `table` | `AUTH_PASSWORD_RESET_TABLE` | `password_reset_tokens` |
| `expiration` | `AUTH_PASSWORD_RESET_EXPIRATION` | `60` minutes. |
| `throttle` | `AUTH_PASSWORD_RESET_THROTTLE` | `60` seconds. |

`throttle` limits issuance per address using a persisted record; it is not a general per-IP HTTP request limit. Replacing a token after that interval invalidates the old one. Consumption does not delete the record or restart its issuance time: the timestamp remains to preserve that interval. Addresses are normalized with `strip().lower()`; store emails using a compatible convention.

If the model uses a specific ORM connection, the broker uses that connection for recovery records and its transaction. Credential tables needed for revocation must be available there. See [guard configuration](/en/authentication/configuration-and-guards) for all options.

## Email verification

The default `User` model includes the `MustVerifyEmail` marker. Registration uses it to require verification:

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

The marker does not add model columns or methods. `users` must contain `active` and `email_verified_at`, as in the project's table definition.

### Try registration and activation locally

With file mail configured, open `/sign-up` as a guest. Submit a new address such as `grace@example.com`, the full name `Grace Hopper`, and the same strong password in both fields. An address already present in `users.email` fails uniqueness validation. The form supplies CSRF automatically.

After the `302` receipt, open the verification `.eml` in `storage/mail` and follow its actual `/verify-email?id=…` URL. The page returns `200` with the verified state; signing in becomes possible because `active` is now true. The controller does not create a browser login for you. Opening the same link again reports `already_verified`; changing its encrypted identifier reports `invalid`, also in the verification view.

The local account seeder in the session guide deliberately sets `active=True` and therefore bypasses this registration exercise. To observe the inactive-before-verification behavior, register a **new** account instead of reseeding Ada. A user with `MustVerifyEmail` but no active account cannot sign in merely because registration returned a redirect.

### From registration to activation

1. `POST /sign-up` validates input and stores the user with a password generated by `Hash.make()`.
2. If the object is `MustVerifyEmail`, it is created with `active=False`; after creation commits, a background task sends the email.
3. The message uses `emails/verify-email.html`, the `user_name` and `verification_url` variables, and a `/verify-email?id=…` link. The value encrypts `str(user.getAuthIdentifier())` using `Crypt` and the application key.
4. `GET /verify-email` decrypts the identifier, finds the user and renders `auth/verify-email.html` with one of these states:

| View state | Result |
| --- | --- |
| `verified` | Sets `active=True` and `email_verified_at` to the current time. |
| `already_verified` | The user already has a verification timestamp; the page reports that. |
| `invalid` | The value is missing, cannot be decrypted or no longer identifies an account. |

Activation enables ordinary session sign-in; the controller does not call `Auth.login()`. Without `MustVerifyEmail`, built-in registration neither sends this email nor forces `active=False` for verification. Creation commits before delivery is prepared. A failure, cancellation or model veto prevents committing the registration; a later delivery failure does not undo an already committed account.

The link identifies an account using an encrypted value; it does not use the recovery table or configure a dedicated expiration. Changing the application key prevents older links from decrypting. If you need a validity period, controlled resending or verification tied to an address change, implement those rules in your controllers.

## Customize the controllers

`Route.auth()` allows independent replacement through `login_controller=`, `register_controller=` and `forgot_password_controller=`. Omitted components retain their defaults.

For example, a recovery controller can inherit the workflow and change its initial template without registering every route again. Create `app/http/controllers/recovery_pages_controller.py`:

```python
from orionis.http import HTMLResponse, response
from orionis.http.default.controllers.forgot_password_controller import (
    ForgotPasswordController,
)


class RecoveryPagesController(ForgotPasswordController):
    """Customize the built-in recovery form."""

    async def index(self) -> HTMLResponse:
        """
        Render the application's customized recovery form.

        Returns
        -------
        HTMLResponse
            Recovery page with private-cache and referrer headers.
        """
        rendered = await response.view("account.recover")
        rendered.setHeader("Cache-Control", "no-store")
        rendered.setHeader("Referrer-Policy", "no-referrer")
        rendered.setHeader("X-Robots-Tag", "noindex, nofollow")
        return rendered
```

Replace the earlier `Route.auth()` call with:

```python
from app.http.controllers.recovery_pages_controller import RecoveryPagesController
from orionis.support.facades import Route

Route.auth(forgot_password_controller=RecoveryPagesController)
```

Create `resources/views/account/recover.html` with the corresponding form:

```jinja
{% extends "layouts/auth.html" %}
{% block title %}Recover your account{% endblock %}
{% block auth_heading %}Recover your account{% endblock %}
{% block auth_form %}
  <form action="{{ route('forgot-password') }}" method="post">
    {% csrf %}
    <label for="email">Email address</label>
    <input id="email" name="email" type="email" maxlength="255" required>
    <button type="submit">Send reset link</button>
  </form>
{% endblock %}
```

When replacing an entire controller, retain the actions expected by its routes: `index/login/logout`, `index/register/verifyEmail` or `index/sendResetLinkEmail/showResetForm/resetPassword`, respectively. Do not register `Route.auth()` alongside a second copy of those same routes.

The default controller resolves the configured model but keeps its data contract: it uses `name`, `email` and `password`, while verification uses `active` and `email_verified_at`. `RegisterSchema` also checks uniqueness in `users.email`. Adapt the schema, controllers and templates when changing that table, its fields or the activation lifecycle. `MustVerifyEmail` marks that workflow; it is not general middleware protecting every API route. API credential issuance and revocation are covered in [token authentication](/en/authentication/personal-access-tokens).
