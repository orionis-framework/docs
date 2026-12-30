---
title: "HTTP validation with schemas"
description: "Validate HTTP bodies through injection or explicit readers and understand output validation and API and WEB errors in Orionis."
editUrl: true
lastUpdated: false
---

Schemas describe the fields, types, and rules accepted by a payload. In Orionis, the container can inject a validated schema into a route function or controller action. The kernel also validates a `Schema` instance returned directly as the response.

This page covers the HTTP flow. The [Validation guide](/en/validation) covers schema declarations, the CLI generator, and rules. [MCP and Realtime integrations](/en/validation/integrations) select their own data sources and protocol responses.

## Receiving validated data

Annotate the parameter with a concrete `Schema` class without a default value. The container obtains `await request.data()` and runs `await Validator.validate(data, ProfileInput)`, where `Validator` aliases `Schema` from `orionis.schemas.validator`. It invokes the action only after validation succeeds.

Place this example in the API routes file registered in `bootstrap/app.py`, usually `routes/api.py`. Keep parameter types available at runtime so the container can resolve them.

```python
from orionis.http.base import BaseController
from orionis.schemas import Schema
from orionis.schemas.constraints import MinLength
from orionis.schemas.fields import Field
from orionis.support.facades import Route


class ProfileInput(Schema, forbid_unknown_fields=True):
    """Declare the accepted profile fields."""

    name: Field[str, MinLength(2, message="Use at least two characters.")]


class ProfileOutput(Schema):
    """Declare the profile fields returned to the client."""

    name: str


class ProfileController(BaseController):
    """Handle profile previews with validated input and output."""

    async def __call__(self, payload: ProfileInput) -> ProfileOutput:
        """Return the validated profile name.

        Parameters
        ----------
        payload : ProfileInput
            Body validated and supplied by the container.

        Returns
        -------
        ProfileOutput
            Profile validated by the HTTP kernel before JSON serialization.
        """
        return ProfileOutput(name=payload.name)


Route.post("/profiles", ProfileController)
```

The existing HTTP process invokes this action after your normal code reload. As an optional check, send the following request to its `/profiles` endpoint, replacing the illustrative local origin with your application's current origin and deployment prefix.

```bash
curl -X POST http://127.0.0.1:8000/profiles -H "Content-Type: application/json" --data-raw '{"name":"Ada"}'
```

The response is JSON `{"name":"Ada"}` with status `200`. Change the name to `"A"` to produce a `422` error whose `errors.name` entry contains `rule="min_length"` and `message="Use at least two characters."`. A missing required field or an incompatible type also prevents action invocation. In PowerShell, use `curl.exe` if `curl` is an alias for another command.

The example uses `forbid_unknown_fields=True` to reject additional fields. Schemas ignore those fields by default. A nullable type permits `None`. To allow omission, also declare a default value.

Injection uses only the **body**. Query strings, route parameters, and headers are read through `Request` and validated separately when needed. A schema annotation without valid body input does not automatically turn a GET query into a payload.

### Formats and coercion

Injection inherits the formats and limits of `request.data()`.

| Body type | Schema input |
| --- | --- |
| `application/json` | JSON object with named fields. |
| `application/msgpack` | MessagePack map. |
| `application/x-www-form-urlencoded` | Strings, with lists for repeated fields. |
| `multipart/form-data` | Strings and `UploadedFile` objects, with lists for repeated names. |

Fields are strict unless they fall within the scope of `Coerce()`. An `int` field rejects a form's `"36"` unless that conversion is enabled. A marker on a parent collection or schema extends coercion to descendant values. See [field coercion](/en/validation/declaring-schemas#field-coercion) and [typed forms](/en/validation/controllers-and-http#form-field-coercion).

`data()` recognizes those exact media types. For a `+json` subtype, an array, or another format, select an appropriate reader and validate explicitly. See [Request and payloads](/en/http/requests) for reader contracts.

## Validating explicitly

Explicit validation lets you choose the reader and input passed to the validator. Add this handler after the previous example's `ProfileInput` and `ProfileOutput` declarations in the same routes file.

```python
from orionis.http import Request
from orionis.schemas.validator import Schema as Validator


async def preview_profile_json(request: Request) -> ProfileOutput:
    """Validate a JSON profile using the selected body reader.

    Parameters
    ----------
    request : Request
        Current HTTP request.

    Returns
    -------
    ProfileOutput
        Profile populated from the validated body.
    """
    payload = await Validator.validate(await request.json(), ProfileInput)
    return ProfileOutput(name=payload.name)


Route.post("/profiles/json", preview_profile_json)
```

```bash
curl -X POST http://127.0.0.1:8000/profiles/json -H "Content-Type: application/vnd.example+json" --data-raw '{"name":"Ada"}'
```

`json()` accepts that suffix, and the validator checks the decoded object. Always await `Validator.validate(...)`, including rules without I/O. Constructing `ProfileInput(...)` directly trusts the supplied arguments and skips that input-validation flow.

An uncaught `ValidationException` uses the HTTP handling described below. When catching it to construct a custom response, inspect `errors` and `failures` or call `error()`, and preserve a consistent response policy. See [validation errors](/en/validation/validation-and-errors).

If your API handles field errors locally, return the validation details with status 422.

```python
from orionis.http import response
from orionis.schemas.exceptions.validation import ValidationException

async def update_profile(request):
    try:
        profile = await Validator.validate(await request.data(), ProfileInput)
    except ValidationException as exc:
        return response.json(exc.error(), status_code=422)
    return response.schema(profile)
```

## Returning a schema

The kernel validates the types, constraints, and rules of a directly returned `Schema` instance before serializing it as JSON with status `200`. It also revalidates mutated instances and nested schemas. To customize the status while keeping these checks, use [`return response.schema(result, status_code=201)`](/en/http/responses#validated-response).

The check depends on the returned object. A `-> ProfileOutput` annotation alone does not convert a dictionary into that schema. Wrapping the instance in `JSONResponse` or `response.json(...)` uses the already constructed response and skips automatic schema validation. Return a schema instance directly when you need that output contract.

### Input, reading, and output errors

The following outcomes describe built-in handling with the default HTTP policies.

| Situation | Response |
| --- | --- |
| Input `ValidationException` in API | JSON `422`, with `message` and `errors`, grouped by field into lists of `{rule, message}` objects. |
| WEB validation error with JSON `Accept` or `X-Requested-With: XMLHttpRequest` | JSON `422`. |
| Ordinary WEB validation error inside its session pipeline | `302` redirect with errors and filtered previous input in the session. |
| Invalid output schema instance | Server error `500`. |
| Body, buffer, or multipart limit exceeded | `413`. |
| Content type incompatible with the reader | `415`. |

Reading errors differ from field failures. Malformed JSON produces `ValueError` in `json()` or `data()`, and a non-object JSON value produces `TypeError` in `data()`. These exceptions follow general handling and require specific handling when the endpoint must return `400`. See [reading errors](/en/http/requests#reading-and-validation-errors).

In WEB, the redirect destination comes from session history, a local or same-origin referrer, or the current URL. `withInput()` filters the standard sensitive field names. For multipart forms, select serializable text fields when constructing previous input in a custom error response. Uploaded files belong to the request and must be submitted again or recovered from an application-persisted copy. Use the errors and form helpers documented in [controller integration](/en/validation/controllers-and-http).

Endpoint policies and the application's exception handler can customize these outcomes. See [HTTP errors](/en/http/exceptions) and [responses](/en/http/responses).

In a WEB action with a session, preserve only the public display name for the next form.

```python
def edit_again(name):
    return response.redirect("/profile/edit").withInput({"name": name})
```

## Complete Validation guide

- [Architecture and execution](/en/validation) explains schemas, constraints, rules, and asynchronous validation.
- [Declarations and CLI generator](/en/validation/declaring-schemas) covers `make:http-schema`, fields, defaults, and metadata.
- [Integrations and entry points](/en/validation/integrations) presents HTTP, MCP, Realtime, WebSockets, and services.
- [Every native constraint and rule](/en/validation/constraints-and-reference) details signatures and examples.
- [Custom rules](/en/validation/application-rules) defines application checks, including asynchronous I/O.
- [Validation errors](/en/validation/validation-and-errors) documents field failures and messages.
- [Controllers and responses](/en/validation/controllers-and-http) expands on injection, output validation, and API/WEB errors.

For the related HTTP APIs, see [controllers](/en/http/controllers), [Request and payloads](/en/http/requests), and [responses](/en/http/responses).
