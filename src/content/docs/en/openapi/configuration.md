---
title: "Configuration and metadata"
description: "Distinguish Orionis, API and specification versions. Configure .env, info, licenses, paths and withConfigOpenAPI() in new and existing applications."
editUrl: true
lastUpdated: false
---

An Orionis application can publish version `2.4.0` of its API and serve an OpenAPI `3.1.0` contract. Check these values separately.

| Question | Source | Result |
| --- | --- | --- |
| Which framework release is installed? | `orionis.metadata.VERSION` | Determines which features are available in the project. |
| Which version of my service am I documenting? | `app.version` | Sets `info.version` in JSON and the version consumers see. |
| Which format must my client understand? | `openapi.spec_version` | Sets the root `openapi` field of the contract. |

## Upgrade an existing project

Check the environment the project uses from its root directory.

```bash
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

Preserve local changes in `config/app.py`. Check that the effective configuration reads `APP_NAME` and `APP_VERSION` into `name` and `version`.

If `config/openapi.py` is missing, Orionis supplies defaults and can read environment variables. To obtain an editable copy of the template you can run `uv run orionis bootstrap:config openapi`. The [general configuration command](/en/console/built-in-bootstrap#command-bootstrap-config) restores missing files and preserves existing ones. It requires access to GitHub to check the template catalog. Both the UI and JSON work without generating documentation files.

## Choose the URLs

Edit the existing registration in `bootstrap/app.py`. `docs` is a keyword-only argument of `withRouting()`.

| Registration | Built-in interface | Built-in contract |
| --- | --- | --- |
| Omit `docs` or set `docs=None` | Disabled | Disabled |
| `docs="/docs"` | `GET /docs` | `GET /openapi.json` |
| `docs="/reference"` | `GET /reference` | `GET /openapi.json` |

Use a static path. Startup rejects empty strings, parameters such as `/{tenant}/docs`, queries, fragments and `.` or `..` segments. Reserve the chosen path and `/openapi.json`. An application GET route at either location disables the built-in pair. The health route takes precedence. Also avoid system paths such as `/favicon.ico` and the `/_orionis/assets/` prefix.

To enable documentation only in selected environments, determine the value of `docs` during startup using the project's deployment configuration. `APP_DEBUG` alone cannot enable these URLs. When moving the page, keep the contract accessible at the root of the same origin.

In bootstrap/app.py keep the route files and the docs URL in one registration. Preserve other configured files.

```python
app.withRouting(web="routes/web.py", api="routes/api.py", docs="/docs")
app.create()
```

## Configure the contract with environment variables

The `config/app.py` template sets the title and version. `config/openapi.py` handles the format and optional metadata. In your application's `.env`, update existing keys once and add the ones you need. Replace the contact and license with details you are authorized to publish.

```dotenv
APP_NAME="Document API"
APP_VERSION="2.4.0"
OPENAPI_SPEC_VERSION="3.1.0"
OPENAPI_SUMMARY="Document previews and search"
OPENAPI_DESCRIPTION="Preview a document.\nSearch by title."
OPENAPI_TERMS_OF_SERVICE="https://example.org/terms"
OPENAPI_CONTACT_NAME="API Support"
OPENAPI_CONTACT_URL="https://example.org/support"
OPENAPI_CONTACT_EMAIL="support@example.org"
OPENAPI_LICENSE_NAME="MIT"
OPENAPI_LICENSE_IDENTIFIER="MIT"
```

Restart the workers and inspect `GET /openapi.json`. This excerpt shows the two affected top-level fields. The full contract also contains `paths` and may include `components`.

```json
{
  "openapi": "3.1.0",
  "info": {
    "title": "Document API",
    "version": "2.4.0",
    "summary": "Document previews and search",
    "description": "Preview a document.\nSearch by title.",
    "termsOfService": "https://example.org/terms",
    "contact": {
      "name": "API Support",
      "url": "https://example.org/support",
      "email": "support@example.org"
    },
    "license": {
      "name": "MIT",
      "identifier": "MIT"
    }
  }
}
```

### Fields and defaults

| Variable | Contract field | When omitted |
| --- | --- | --- |
| `APP_NAME` | `info.title` | `Orionis Application` |
| `APP_VERSION` | `info.version` | `1.0.0` |
| `OPENAPI_SPEC_VERSION` | `openapi` | `3.2.1` |
| `OPENAPI_SUMMARY` | `info.summary` | Omitted |
| `OPENAPI_DESCRIPTION` | `info.description` | Omitted |
| `OPENAPI_TERMS_OF_SERVICE` | `info.termsOfService` | Omitted |
| `OPENAPI_CONTACT_NAME` | `info.contact.name` | Omitted |
| `OPENAPI_CONTACT_URL` | `info.contact.url` | Omitted |
| `OPENAPI_CONTACT_EMAIL` | `info.contact.email` | Omitted |
| `OPENAPI_LICENSE_NAME` | `info.license.name` | Omitted |
| `OPENAPI_LICENSE_IDENTIFIER` | `info.license.identifier` | Omitted |
| `OPENAPI_LICENSE_URL` | `info.license.url` | Omitted |

Optional fields default to `None`. Remove or comment out unused variables. Avoid empty strings as placeholders.

- One contact field is enough. Use a single public mailbox. Omitting all three fields removes `contact`.
- Links must be absolute HTTP or HTTPS URLs without credentials. Python's `terms_of_service` becomes `termsOfService` in the contract.
- A license needs a `name`. Add an SPDX expression in `identifier` **or** a link in `url`. For custom terms, remove `OPENAPI_LICENSE_IDENTIFIER`, set `OPENAPI_LICENSE_NAME` and provide `OPENAPI_LICENSE_URL`.
- `info.version` tells clients which API version you document. Changing it leaves URLs, operation names and application compatibility logic intact.

## Choose 3.1.0 or 3.2.1

The default `3.2.1` represents the HTTP `QUERY` method with a path's `query` key. For a tool limited to OpenAPI 3.1 set the exact value `3.1.0`. In that case Orionis preserves the method under the `x-query` extension. Swagger UI cannot execute the operation from that extension and some clients will ignore it. Query parameters on GET still appear under `parameters` with `in: query` in both versions.

Test the contract with your team's client generator or validator. When changing formats, check that the tool recognizes all required methods. Orionis rejects other configuration values, including `3.0.3` and `3.1`.

## Configure in Python

When your project sets values during bootstrap, call `withConfigOpenAPI()` before `app.create()`. Keep the `docs` registration in `withRouting()`. This example sets typed defaults.

```python
from orionis.foundation.config.openapi import Contact, Info, License

app.withConfigOpenAPI(
    spec_version="3.1.0",
    info=Info(
        summary="Document previews and search",
        contact=Contact(name="API Support", url="https://example.org/support"),
        license=License(name="MIT", identifier="MIT"),
    ),
)
```

Alternatively, one call can receive an equivalent dictionary.

```python
app.withConfigOpenAPI(
    spec_version="3.1.0",
    info={
        "summary": "Document previews and search",
        "contact": {"name": "API Support", "url": "https://example.org/support"},
        "license": {"name": "MIT", "identifier": "MIT"},
    },
)
```

### Which value wins

1. Each call to `withConfigOpenAPI()` replaces the pending options for the section. Group the settings in one call.
2. Fields discovered in `config/openapi.py` take precedence. If it defines `info`, it replaces the entire object, including nested fields. The standard template defines both `spec_version` and `info`. In that case edit its environment variables or the template.
3. `info.title` and `info.version` come from application configuration. Leave them out of the `Info` constructor.
4. A valid bootstrap cache restores compiled values. Review [invalidation and deployment](/en/openapi/testing) if you changed the files and still see old metadata.

Continue with [routes and operations](/en/openapi/operations) to choose what appears in `paths`.
