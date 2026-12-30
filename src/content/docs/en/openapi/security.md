---
title: "Security and visibility"
description: "Choose which operations appear in the public contract, describe Bearer, JWT or cookies and verify that Swagger UI respects authentication, permissions and CSRF."
editUrl: true
lastUpdated: false
---

An operation can appear in Swagger UI and require a token to execute. A hidden operation can still receive requests. Decide separately who can read the documentation, which operations appear in it and who can invoke them.

## Select the audience

With `docs` enabled, Orionis selects the audience from the worker's effective configuration. The **internal** inventory requires both `app.env == "development"` and `app.debug is True`. Every other combination selects the **public** contract, including development with debugging disabled. The `?audience=internal` query parameter cannot change that selection.

The defaults are `APP_ENV=development` and `APP_DEBUG=True`. In production, explicitly set `APP_ENV=production` and `APP_DEBUG=False` and verify the audience before granting access.

| Declaration on an eligible HTTP action | Internal | Public |
| --- | --- | --- |
| API without `visibility` | Yes | No |
| Web without `visibility` | No | No |
| `visibility="internal"` | Yes | No |
| `visibility="public"` | Yes | Yes |
| `visibility="hidden"` | No | No |

Selection happens before resolving actions. The contract includes only the models and security schemes reachable from selected operations. When a public operation reuses an internal model, its fields may become visible. Design dedicated output models and review nested types as well.

The public contract applies stricter checks. For example, an operation with unclear credential requirements can appear in the internal inventory and prevent public publication. Check both profiles in separate tests in a controlled environment.

In routes/api.py, use a public status action only if it exposes no private data. Declare visibility separately.

```python
Route.get("/status", status).public().document(
    summary="Service availability", visibility="public",
)
```

## Protect a visible operation

Add this example to `routes/api.py`. It returns the path identifier and lets you check access with a personal access token. An operation reading actual documents would also need to authorize access to the requested document.

```python
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route


async def document_status(document_id: int) -> dict[str, int]:
    return {"document_id": document_id}


Route.get("/documents/{document_id:int}/status", document_status).authGuard(
    "token"
).middleware(AuthenticateTokenMiddleware).document(
    visibility="public",
    security=({"token": ()},),
    summary="Check document access",
)
```

| Part | Responsibility |
| --- | --- |
| `.authGuard("token")` | Select the identity resolver for the API route. Identity resolution allows guests. |
| `AuthenticateTokenMiddleware` | Require an identity authenticated with this mechanism. |
| `visibility="public"` | Include the operation in the public contract. |
| `security=({"token": ()},)` | Tell consumers which credential they need. The trailing comma creates a tuple with one alternative. |

With native middleware and the standard error policy, check that a request without credentials is rejected.

```bash
curl -i -H "Accept: application/json" http://127.0.0.1:8000/documents/7/status
```

Expect `401`. The `get` object for `/documents/{document_id}/status` contains this fragment.

```json
{
  "security": [{"token": []}]
}
```

Under `components.securitySchemes.token` look for `type: http` and `scheme: bearer`. The responses include `401`. Orionis can infer the requirement from native authentication middleware. When adding custom layers, declare access explicitly and document actual responses, including custom errors.

### Try a valid identity

1. Obtain a [test personal access token](/en/authentication/personal-access-tokens) from your application and check that it is valid.
2. Open `/docs` and select **Authorize**. Enter only the token value under `token`. The Bearer scheme supplies the prefix.
3. Execute **GET /documents/{document_id}/status** with `7`. For the example handler, a valid identity with access should receive `200` and `{"document_id":7}`.
4. Remove the authorization in the UI and repeat the negative test. If there are additional permission checks, test a valid identity lacking the required permission too.

The interface clears Bearer authorization on reload. Session cookies follow their own lifecycle. Avoid sharing screenshots, generated commands or logs containing authorization headers.

## Describe the active mechanism

| Scheme | Declaration in `.document()` | Usage |
| --- | --- | --- |
| Guests | `security=()` | Publishes `security: []`. Confirm the action accepts anonymous requests. |
| Personal access token | `security=({"token": ()},)` | HTTP Bearer. Use a token the application issued. |
| JWT | `security=({"jwt": ()},)` | HTTP Bearer with `bearerFormat: JWT`. Enable the JWT guard first. |
| Session | `security=({"session": ()},)` | `apiKey` in a cookie named by `session.cookie`. |

To switch the example operation to [JWT](/en/authentication/jwt), enable the guard in the application, use `.authGuard("jwt")`, import and apply `AuthenticateJwtMiddleware` and change the declaration to `jwt`. Update the credential type in your tests too. Verify key configuration and the [JWT authorization policy](/en/authentication/jwt-authorization) outside the contract.

For a [web session](/en/authentication/session-authentication), sign in on the same origin and let the browser manage the cookie. CSRF-protected operations still require the value the application expects. Document the actual headers and redirects. If Swagger UI cannot reproduce the flow, use the application's client in integration tests.

### Alternatives and simultaneous requirements

- `security=({"token": ()}, {"jwt": ()})` means **token or JWT**. Use this only when the application accepts both alternatives for that operation. Selecting a fixed guard does not create an alternative authentication mechanism.
- `security=({"session": (), "token": ()},)` requires **session and token** within one alternative. Use this only if an actual policy checks both credentials.
- `token` and `jwt` cannot be required together in one object. They share the `Authorization` header. Every alternative must include any mandatory native requirement.
- Native schemes use empty scope lists. The server enforces business permissions, roles, policies and JWT scopes. Explain them in the description and test denials. Supported native checks can contribute `401` and `403`.

`.public()` changes automatic server layers, including identity and, for web routes, session and CSRF. **Do not add it to make a route visible**. Keep middleware in place and use `visibility`. A `security=()` declaration contradicting mandatory middleware can invalidate the contract.

## Protect the page and the JSON

- If the documentation is private, enforce access through your application or proxy on **both** URLs. Check `GET /openapi.json` without a session and with an authorized identity. Restricting HTML alone leaves the contract accessible separately.
- The UI loads local assets, limits requests to the same origin and disables remote validation. Browsers can still restrict certain methods, headers and cookies.
- Built-in responses request `Cache-Control: private, no-store` and `X-Robots-Tag: noindex, nofollow`. Preserve those directives at the proxy. Access policy is still required.
- Use fictional data. The generator can block credentials, email addresses and sensitive examples, including those inside referenced models. Reserve `info.contact.email` for a validated public mailbox. Manually review tags, descriptions, permitted values and examples before publication.
- If the environment should have no built-in documentation, omit `docs` and check both URLs. [Testing and troubleshooting](/en/openapi/testing) covers accidental exposure and invalid contracts.
