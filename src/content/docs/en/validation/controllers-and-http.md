---
title: "Validation in controllers and responses"
description: "Build and test JSON and browser form validation, distinguish input from output checks, and handle real HTTP errors."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


A concrete `Schema` annotation on an HTTP action parameter means: read `Request.data()`, await the validator, then call the action with the typed instance. An invalid payload prevents that action from running. A directly returned `Schema` is checked separately as output.

## A controller with input and output schemas

Start with the [existing application](/en/validation#validation-demo) and installed environment compatible with this API. Preserve its existing bootstrap and API/WEB route registrations. This exercise previews synthetic data: it needs no user model, table, migration or login. Create the named directories if missing.

Save the complete module below as `app/http/schemas/profile_schema.py`:

<a id="input-schema"></a>

<a id="output-schema"></a>

```python
"""Declare separate JSON, form and output contracts for profile previews."""

from orionis.schemas import Schema
from orionis.schemas.constraints import Email, GreaterThanOrEqual, MaxLength, MinLength
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce


class CreateProfileSchema(Schema, forbid_unknown_fields=True):
    """Accept a strict JSON profile without creating an account."""

    name: Field[str, MinLength(2, message="Name is too short."), MaxLength(80)]
    email: Field[str, Email(message="Use a valid email address.")]
    age: Field[int, GreaterThanOrEqual(18, message="Age must be at least 18.")]


class ProfileFormSchema(Schema):
    """Convert text form values while ignoring transport-only fields."""

    name: Field[str, MinLength(2, message="Name is too short."), MaxLength(80)]
    email: Field[str, Email(message="Use a valid email address.")]
    age: Field[int, Coerce(), GreaterThanOrEqual(18, message="Age must be at least 18.")]


class ProfileOutput(Schema):
    """Publish only the fields selected for this demonstration."""

    name: str
    email: str
    age: Field[int, GreaterThanOrEqual(18)]
```

`CreateProfileSchema` deliberately rejects unknown JSON keys. `ProfileFormSchema` explicitly converts `age`, because form values arrive as strings. It retains the default unknown-field policy so the transport's `_csrf` field is not mistaken for domain data. Only the declared fields reach the action; never use discarded fields as permissions or mass-assign a whole untrusted request.

<a id="controller-action"></a>

Create `app/http/controllers/profile_validation_controller.py`:

```python
"""Preview validated profile data through the HTTP application boundary."""

from app.http.schemas.profile_schema import CreateProfileSchema, ProfileFormSchema, ProfileOutput
from orionis.http import HTMLResponse, Request, Response, response
from orionis.http.base import BaseController
from orionis.schemas.validator import Schema as Validator
from orionis.support.facades import View


class ProfileValidationController(BaseController):
    """Demonstrate injected input, explicit input and browser form validation."""

    async def preview(self, payload: CreateProfileSchema) -> ProfileOutput:
        """Return the validated JSON profile through the output contract.

        Parameters
        ----------
        payload : CreateProfileSchema
            Body validated before this action is called.

        Returns
        -------
        ProfileOutput
            Selected fields checked again as HTTP output.
        """
        return ProfileOutput(name=payload.name, email=payload.email, age=payload.age)

    async def explicit(self, request: Request) -> ProfileOutput:
        """Read and validate the body explicitly before producing output.

        Parameters
        ----------
        request : Request
            Active request supplying the decoded body.

        Returns
        -------
        ProfileOutput
            Selected validated fields.
        """
        payload = await Validator.validate(await request.data(), CreateProfileSchema)
        return ProfileOutput(name=payload.name, email=payload.email, age=payload.age)

    async def form(self) -> HTMLResponse:
        """Render the form with session-backed errors and previous input.

        Returns
        -------
        HTMLResponse
            Form page excluded from shared caches.
        """
        return await View.make(
            "validation.profile", headers={"Cache-Control": "no-store, private"},
        )

    async def submit(self, payload: ProfileFormSchema) -> Response:
        """Redirect after validating text form values without saving an account.

        Parameters
        ----------
        payload : ProfileFormSchema
            Form data converted and validated before invocation.

        Returns
        -------
        Response
            Redirect with a non-sensitive success notice.
        """
        result = response.redirect("/validation/profile", status_code=303)
        result.withFlash("notice", f"Profile accepted for {payload.name}.")
        result.setHeader("Cache-Control", "no-store, private")
        return result
```

Append to the existing `routes/api.py`; keep any existing registrations:

```python
"""Register local API profile validation demonstrations."""

from app.http.controllers.profile_validation_controller import ProfileValidationController
from orionis.support.facades import Route


Route.post("/api/validation/profiles", [ProfileValidationController, "preview"])
Route.post("/api/validation/profiles/explicit", [ProfileValidationController, "explicit"])
```

These route declarations include `/api` explicitly. The public URLs are **`/api/validation/profiles`** and `/api/validation/profiles/explicit`. Placing a route in `routes/api.py` selects API handling; it does not add a URL prefix. If an existing route group already supplies `/api`, avoid adding it twice. Keep injectable annotations imported at runtime.

<a id="how-the-parameter-is-validated"></a>

<a id="where-the-data-comes-from"></a>

## How the request reaches the schema

The pipeline decodes the body before schema conversion. URL parameters, query values, headers and cookies are not merged into that schema. To validate a query mapping, obtain it explicitly through `Request` and call the validator with the intended contract.

| Input | Behavior |
| --- | --- |
| JSON object with `Content-Type: application/json` | Preserves JSON scalar types. `age: 36` passes; `age: "36"` fails the strict JSON schema. |
| URL-encoded form | Values are strings. Mark only intended conversions with `Coerce()`. |
| Multipart form | Text is string data and uploaded parts are `UploadedFile` values. Repeated names become lists, so a repeated `age` cannot satisfy a scalar integer field. |
| JSON array/scalar/null | Not a mapping for `Request.data()`; body reading can fail before schema validation. |
| Unsupported or malformed body | Follow the body reader's errors; not every decoding failure is a field-level `422`. |

`Request.data()` dispatches exact supported MIME types. For a vendor `+json` MIME type or a root array, choose `request.json()` explicitly and validate the resulting data. See [request readers](/en/http/requests).

File rules belong on upload-aware fields; they do not turn a filename string into a file. Use the [file/image reference](/en/validation/constraints-and-reference) for complete declarations and multipart examples. The HTTP request owns temporary uploads; await a durable copy before request cleanup and do not retain the borrowed upload in a persistent job.

For a JSON object sent with a vendor MIME type, validate the decoded payload in the action.

```python
data = await request.json()
profile = await Validator.validate(data, CreateProfileSchema)
print(profile.name)
```

<a id="register-and-try-the-route"></a>

## Run the API from start to finish

**Optional HTTP verification.** Use the current origin, server and credentials. Only if the server is stopped, the next invocation illustrates local startup; do not open another instance or change its port or TLS. Clients use a sample origin that must be replaced with the current one.

In one terminal, from the application root:

```shell
uv run orionis serve --host 127.0.0.1 --port 8000
```

Create `app/console/commands/docs_try_validation_http_command.py` and run it from a second terminal:

```python
"""Check profile input and response validation over real HTTP."""

import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from orionis.console.base import BaseCommand
from asyncio import to_thread


def send(path: str, payload: dict[str, object]) -> tuple[int, object]:
    """Send one JSON object and decode the success or error response.

    Parameters
    ----------
    path : str
        API path on the local demonstration server.
    payload : dict[str, object]
        Synthetic data supplied to the endpoint.

    Returns
    -------
    tuple[int, object]
        HTTP status and decoded response body.
    """
    request = Request(
        "http://127.0.0.1:8000" + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        # Open only requests below the configured fixed HTTP(S) application origin.
        result = urlopen(request, timeout=10)  # noqa: S310
    except HTTPError as error:
        result = error
    with result:
        return result.status, json.loads(result.read())


def main() -> None:
    """Print observable results for valid, invalid and strict JSON input.

    Returns
    -------
    None
        Print statuses and rule codes without depending on summary ordering.
    """
    valid = {"name": "Ada", "email": "ada@example.com", "age": 36}
    for endpoint in ("/api/validation/profiles", "/api/validation/profiles/explicit"):
        status, body = send(endpoint, valid)
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"valid={status}:{body == valid}")  # noqa: T201
    status, body = send(
        "/api/validation/profiles",
        {"name": "x", "email": "bad", "age": 17},
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"invalid={status}")  # noqa: T201
    if not isinstance(body, dict) or not isinstance(body.get("errors"), dict):
        message = "Expected a structured validation error."
        # Treat an invalid server JSON response as the documented value-validation
        # error.
        raise ValueError(message)  # noqa: TRY004
    for field, failures in sorted(body["errors"].items()):
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"{field}={','.join(item['rule'] for item in failures)}")  # noqa: T201
    status, _body = send("/api/validation/profiles", {**valid, "age": "36"})
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"string_age={status}")  # noqa: T201
    status, _body = send("/api/validation/profiles", {**valid, "role": "admin"})
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"unknown_field={status}")  # noqa: T201


class DocsTryValidationHttpCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-validation-http"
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

```shell
uv run orionis docs:try-validation-http
```

```text
valid=200:True
valid=200:True
invalid=422
age=ge
email=email
name=min_length
string_age=422
unknown_field=422
```

The client uses only Python's standard library. It checks rule codes instead of assuming summary-message ordering. The two successful calls demonstrate injection and explicit validation with the same contract. Sending `?age=36` does not fill a missing body field.

<a id="http-validation-errors"></a>

## Default validation error responses

| Context | Default schema-failure result |
| --- | --- |
| API route | `422` JSON containing `message` and grouped `errors`. |
| WEB with `Accept: application/json` or `X-Requested-With: XMLHttpRequest` | The same `422` JSON shape. |
| Ordinary WEB form | `302` redirect with errors and filtered old input flashed into its session. |
| Invalid directly returned output schema | Server error `500`, not an input `422` or form redirect. |

`Content-Type` describes the submitted body; `Accept` requests a response representation. Merely sending `Content-Type: application/json` does not make a WEB request ask for JSON. API context selects its JSON validation response separately.

Default redirects prefer the previous session URL, then an allowed local/same-origin `Referer`, then the current URL. The validator itself raises an exception; the HTTP layer chooses this response. Custom middleware or exception handlers may change that policy.

<a id="convert-a-numeric-form-field"></a>

<a id="form-field-coercion"></a>

## Complete browser form

Append the following to `routes/web.py`. Keep ordinary WEB session and CSRF middleware enabled; do not mark these routes `.public()` to bypass them.

```python
"""Register the session-backed browser profile form."""

from app.http.controllers.profile_validation_controller import ProfileValidationController
from orionis.support.facades import Route


Route.get("/validation/profile", [ProfileValidationController, "form"])
Route.post("/api/validation/profile", [ProfileValidationController, "submit"])
```

Use the current application's session driver and cookie policy for this WEB form. Preserve its key and configured origin; HTTPS remains required when its Secure cookie is enabled.

Create `resources/views/validation/profile.html`:

```jinja
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Profile validation</title></head>
<body>
  <h1>Profile validation</h1>
  {% if flash("notice") %}<p role="status">{{ flash("notice") }}</p>{% endif %}
  {% if errors.any() %}
    <ul role="alert">
    {% for field, messages in errors.all().items() %}
      {% for message in messages %}<li>{{ field }}: {{ message }}</li>{% endfor %}
    {% endfor %}
    </ul>
  {% endif %}
  <form method="post" action="/validation/profile">
    {% csrf %}
    <label for="name">Name</label>
    <input id="name" name="name" maxlength="80" value="{{ old('name', '') }}">
    <label for="email">Email</label>
    <input id="email" name="email" value="{{ old('email', '') }}">
    <label for="age">Age</label>
    <input id="age" name="age" value="{{ old('age', '') }}">
    <button type="submit">Validate</button>
  </form>
</body>
</html>
```

1. Open `http://127.0.0.1:8000/validation/profile`. The GET establishes session/CSRF state and renders the hidden token.
2. Submit `x`, `bad`, and `17`. The response redirects with `302`; the GET displays the three field errors and the submitted values.
3. Reload once more: flash errors/old input have been consumed by the previous session-loading request.
4. Submit `Ada`, `ada@example.com`, and `36`. Text `"36"` is explicitly coerced, submission returns `303`, and the GET displays the success notice. This previews validation; no profile is saved.
5. Sending POST without the CSRF token/cookie pair fails with `419` before schema validation. Requesting JSON with a valid pair changes invalid WEB input to `422` instead of redirecting.

The HTML intentionally leaves browser-level validation minimal so you can observe the server checks. Default old-input filtering removes only a small set of top-level credential/CSRF names; it is not a recursive secret scrubber or an allowlist. Use a purpose-built allowlist when retaining other sensitive fields. An AJAX call on a session-backed WEB route can also consume flash; see [session form handling](/en/sessions/state-and-flash).

The route below explicitly keeps public access disabled. Apply this option when declaring the route, without registering another copy.

```python
Route.get("/profile-form", [ProfileValidationController, "form"]).public(enabled=False)
```

## Returning schemas and validating output

The runtime value determines the check:

| Returned value | Automatic schema validation |
| --- | --- |
| `Schema` instance, even without a return annotation | Yes, including mutated instances, defaults, child schemas and their rules. |
| `dict` with an annotation naming a Schema | No conversion based on that annotation alone. |
| `response.schema(result, status_code=201)` | Yes, when you return the same instance directly. Invalid output produces `500` before custom options apply. |
| `JSONResponse(schema)` or another constructed response | No direct-Schema validation; it is already a response. |
| Arbitrary list/dictionary containing a Schema | No recursive search through an arbitrary HTTP return container. Use a root output Schema when needed. |

To observe this locally, create `app/http/controllers/stock_validation_controller.py`:

```python
"""Compare direct schema output with already constructed responses."""

from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThanOrEqual
from orionis.schemas.fields import Field


class StockOutput(Schema):
    """Require a nonnegative stock quantity at a validation boundary."""

    quantity: Field[int, GreaterThanOrEqual(0)]


class StockValidationController(BaseController):
    """Expose synthetic output cases for this local demonstration."""

    async def valid(self) -> StockOutput:
        """Return a valid directly checked schema.

        Returns
        -------
        StockOutput
            Positive stock quantity.
        """
        return StockOutput(quantity=5)

    async def created(self) -> StockOutput:
        """Show how a creation endpoint can return validated JSON with HTTP 201."""
        return response.schema(
            StockOutput(quantity=5),
            status_code=201,
            headers={"X-Stock-Source": "demo"},
        )

    async def invalid(self) -> StockOutput:
        """Return an invalid schema to demonstrate a server-side failure.

        Returns
        -------
        StockOutput
            Deliberately invalid demonstration value.
        """
        return StockOutput(quantity=-1)

    async def wrapped(self) -> JSONResponse:
        """Serialize without activating the direct-schema output validator.

        Returns
        -------
        JSONResponse
            Response demonstrating the explicit-response boundary.
        """
        return JSONResponse(StockOutput(quantity=-1))
```

Append these local learning routes to `routes/api.py`:

```python
"""Register synthetic output cases only in the local learning application."""

from app.http.controllers.stock_validation_controller import StockValidationController
from orionis.support.facades import Route


Route.get("/api/validation/stock", [StockValidationController, "valid"])
Route.post("/api/validation/stock", [StockValidationController, "created"])
Route.get("/api/validation/stock/invalid", [StockValidationController, "invalid"])
Route.get("/api/validation/stock/wrapped", [StockValidationController, "wrapped"])
```

| GET | Result |
| --- | --- |
| `/api/validation/stock` | `200`, `{"quantity":5}`. |
| `/api/validation/stock/invalid` | `500`: invalid output is an application bug. |
| `/api/validation/stock/wrapped` | `200`, `{"quantity":-1}`: serialization alone is not validation. |

Send a POST to the same route to check the custom response. With the local server on port 8000, run this command.

```shell
curl -i -X POST http://127.0.0.1:8000/api/validation/stock
```

Expect `201`, the `X-Stock-Source: demo` header and `{"quantity":5}`. This demonstration does not store stock. The [`response.schema()` helper](/en/http/responses) runs synchronously within the HTTP request. It preserves the instance for validation. If validation fails, the kernel discards the status, headers and any `background` task. Keep the deliberately invalid endpoints local.

Returning the same input Schema runs its rules for both input and output. A separate output contract can avoid repeated database/network checks and prevents publishing fields such as password hashes. Rules must remain free of write-side effects.

<a id="explicit-validation-with-request"></a>
<a id="services-and-other-input-sources"></a>

<a id="schema-or-request"></a>

## Manual validation as an alternative

The controller's `explicit()` action demonstrates manual reading and validation end to end. Receiving `Request` alone does not validate anything. When only headers/cookies are needed alongside the already validated body, declare both `payload: CreateProfileSchema` and `request: Request`; do not repeat validation unnecessarily.

For imports, jobs or external adapters, obtain data explicitly and await `Validator.validate(data, YourSchema)` in the caller's asynchronous context. Direct Python method calls do not activate the container's HTTP binding. Continue with [MCP, Realtime and other integrations](/en/validation/integrations).
