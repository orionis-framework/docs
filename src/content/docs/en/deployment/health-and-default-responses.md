---
title: "Health, errors and default routes"
description: "The router registers favicon, robots.txt, sitemap.xml and the application's configured health path. DefaultResponses renders pages through IViewEngine, serves a closed set of…"
editUrl: true
lastUpdated: false
---

Work inside your **existing application**, with its configured bootstrap, routes and services. The router registers GET handlers for `/favicon.ico`, `/robots.txt`, `/sitemap.xml` and the health path. `DefaultResponses` renders HTML through `IViewEngine`, constructs JSON and serves an allowlist of package assets; it does not publish arbitrary project files.

## Checking availability

Check the process using the route declared in `app.withRouting(health="/up")`, from another terminal:

```shell
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8000 --no-reload
```

```shell
curl -i -H "Accept: application/json" http://127.0.0.1:8000/up
```

Normal state returns `200` and `{"message":"Online Application"}`. Maintenance returns `503` and `{"message":"Application in Maintenance"}`. Both add `Cache-Control: no-cache, no-store, must-revalidate`. Without a JSON preference the service renders the corresponding HTML page. On Windows use `curl.exe`; if you restricted `ALLOWED_HOSTS`, add the expected public `Host`.

The route reports Orionis maintenance state; it **does not automatically check the database, queue, mail or other services**. Add your own readiness endpoint when the load balancer must check dependencies, with timeouts and an access policy. The process must have started HTTP handling to respond, but a `200` does not verify every deferred component.

Change the path in your existing bootstrap registration when needed. `None` or an empty string retain the `/up` fallback; they do not disable it. Do not replace your bootstrap with another example to change this value.

For a maintenance window, from the same root and configuration:

```shell
uv run orionis down
uv run orionis up
```

These are alternative operations: run `down` when the window starts and `up` when it ends, not consecutively as ordinary setup. They write `app.path("storage_framework") / "maintenance"`. Workers sharing that directory check it with a cache of up to 100 ms; no restart is needed to observe it. An unreadable marker enables maintenance and a missing/unrecognized marker falls back to configuration. They do not close connections or cancel existing work. The health route remains accessible and reflects state; other endpoints pass through maintenance policy.

Keep the current route files in the existing bootstrap call. This example assumes the project has an API route file.

```python
def register_health(app):
    app.withRouting(api="routes/api.py", health="/up")
    return app


def maintenance_marker(app):
    return app.path("storage_framework") / "maintenance"
```

## Presenting an error from a service

Add this controller in a new application file:

```python title="app/http/controllers/deployment_pages_controller.py"
"""Present an application-owned service-unavailable response."""

from orionis.http import HTMLResponse, JSONResponse
from orionis.http.default.responses import DefaultResponses


class DeploymentPagesController:
    """Present a public error without exposing internal diagnostics."""

    async def unavailable(self, pages: DefaultResponses) -> HTMLResponse | JSONResponse:
        """
        Return a temporary service-unavailable response.

        Parameters
        ----------
        pages : DefaultResponses
            Concrete response service resolved by the existing application.

        Returns
        -------
        HTMLResponse | JSONResponse
            JSON response with a retry interval and a noncacheable policy.
        """
        return await pages.error(
            503,
            {"message": "Catalog temporarily unavailable"},
            expects_json=True,
            headers={"Retry-After": "30"},
        )
```

Use the concrete `DefaultResponses`, which the container can construct. **`IDefaultResponses` is not automatically registered**; declare an explicit binding in the existing provider if you prefer that contract. Do not assume the instance constructed for your controller is the internal object used by the kernel.

Add this route to the API file already registered in bootstrap, keeping its current imports and routes:

```python title="routes/api.py"
"""Register the temporary public-error demonstration route."""

from orionis.support.facades import Route
from app.http.controllers.deployment_pages_controller import DeploymentPagesController

Route.get(
    "/_deployment/unavailable",
    [DeploymentPagesController, "unavailable"],
).public()
```

```shell
curl -i http://127.0.0.1:8000/_deployment/unavailable
```

It should return `503`, the public message, `Retry-After: 30` and a noncacheable `Cache-Control` policy. `.public()` bypasses the profile's session/CSRF/identity layers but retains global policies and explicit middleware. It demonstrates an error response, not a load-balancer health endpoint. Remove this route after checking.

`error(status_code, content, *, expects_json, headers=None)` accepts an integer/`HTTPStatus` from 100 to 599. A JSON string becomes `{"message": text}`; a dictionary preserves its fields. HTML escapes the description. Explicit `Cache-Control` takes precedence; otherwise the general no-cache policy is added. Keep secrets and tracebacks out of public messages.

Save this module to verify the contracts without starting another application or loop:

```python title="tests/deployment_docs/test_default_pages.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Check default responses through the existing application container."""

import json
from orionis.foundation.contracts.application import IApplication
from orionis.http.default.responses import DefaultResponses
from orionis.test import TestCase
from app.http.controllers.deployment_pages_controller import DeploymentPagesController


class TestDefaultPages(TestCase):
    """Check public errors without starting another application."""

    async def testUnavailable(self, app: IApplication) -> None:
        """
        Resolve the controller and validate its response contract.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native test runner.

        Returns
        -------
        None
            Complete status, payload and header assertions.
        """
        controller = await app.make(DeploymentPagesController)
        response = await app.call(controller, "unavailable")
        self.assertEqual(response.getStatusCode(), 503)
        self.assertEqual(json.loads(response.getBody()), {
            "message": "Catalog temporarily unavailable",
        })
        self.assertEqual(response.getHeader("retry-after"), ["30"])
        self.assertIn("no-store", ",".join(response.getHeader("cache-control") or []))

    async def testExplicitCachePolicy(self, pages: DefaultResponses) -> None:
        """
        Preserve an explicitly supplied response cache policy.

        Parameters
        ----------
        pages : DefaultResponses
            Concrete service resolved through application dependency injection.

        Returns
        -------
        None
            Complete the header assertion.
        """
        response = await pages.error(
            404,
            "Missing",
            expects_json=True,
            headers={"Cache-Control": "private, max-age=10"},
        )
        self.assertEqual(response.getHeader("cache-control"), ["private, max-age=10"])

    def testAssetAllowlist(self, pages: DefaultResponses) -> None:
        """
        Reject an arbitrary path outside the packaged asset allowlist.

        Parameters
        ----------
        pages : DefaultResponses
            Concrete service resolved through application dependency injection.

        Returns
        -------
        None
            Complete the missing-resource assertion.
        """
        response = pages.asset("../../../.env")
        self.assertEqual(response.getStatusCode(), 404)
```

```shell
uv run orionis tests --start-dir tests/deployment_docs/test_default_pages.py --no-panel --verbosity 1
```

It should register **three passing cases**. The CLI uses the application and resolves the controller/service; this test does not open an HTTP socket. If your project registers its own `tests` command, use `uv run orionis test` with the same arguments. See [Testing](/en/testing).

## Enabling optional authentication pages

Authentication forms are an optional application feature, not a prerequisite for publishing HTTP. If the application uses them, preserve its `Route.auth()` in the registered web route file. Do not add it a second time during deployment.

The web profile provides sessions and CSRF. Login, registration and recovery use guest middleware; logout requires session identity and verification accepts the link from a signed-in browser. Registration resolves the model configured in `auth.identity.model`; it is not hardcoded to `app.models.user.User`. Default controllers also need compatible views, hashing, mail, tables and verification policy. Follow [identity and session](/en/authentication/session-authentication) and [account recovery](/en/authentication/account-recovery) for complete integration rather than an isolated route declaration.

In the existing web route file, keep only one authentication registration.

```python
from orionis.support.facades import Route

Route.auth()
```

## Caches and file changes

| Route | Application candidate | Fallback |
| --- | --- | --- |
| `/favicon.ico` | `favicon.ico`, `favicon.png`, `favicon.svg`, in that order. | Package favicon. |
| `/robots.txt` | `robots.txt`. | Package file. |
| `/sitemap.xml` | `sitemap.xml`. | HTML 404; no business-route map is generated. |

Candidates are searched under `app.path("storage_app_public")`, normally `storage/app/public`, through the directory service. That path does not automatically change with the `public` disk in `config/filesystems.py`: keep both configurations consistent when customizing storage. Declaring application GET handlers for favicon, robots or sitemap replaces their defaults.

The service retains the selected path while it exists. Content edits are observed by subsequent reads; removal triggers selection again. Restart workers after adding a higher-priority candidate so they can select it. Granian's `/static` mount is separate from these handlers and from `/_orionis/assets/`, which accepts only an internal allowlist. A file served by Granian does not pass through route middleware.

Health HTML is cached by state on the instance and invalidated when application name, locale or timezone changes. Error and exception pages render per request. `exception()` can include a traceback, context and an assistance link encoding diagnostics: it is not an authorization boundary. Keep `APP_DEBUG=bool:false` and an appropriate [exception policy](/en/exceptions) in production.

In a local test, pass the configured default response renderer. Keep the rendered diagnostics private.

```python
async def inspect_local_error(responses):
    response = await responses.exception("/reports", "GET", ValueError("Example"))
    return response.getStatusCode()
```
