---
title: "Testing, deployment and troubleshooting"
description: "Check the interface, JSON and real responses in CI. Diagnose missing routes, stale caches, broken references and 503 errors without exposing private details."
editUrl: true
lastUpdated: false
---

A `200` from `/docs` confirms that the server delivered HTML. Checking the integration also requires loading the contract, finding the operation and comparing it with real requests. Use a test environment that mirrors your deployment settings and policies.

## Automate an end-to-end check

Keep the route from [the first guide](/en/openapi) and start your application from its project root.

```bash
uv run orionis serve --host 127.0.0.1 --port 8000
```

Save this test client as `check_openapi.py`. It uses the Python standard library and calls only the local server. Adjust the origin, interface path and names if you customized the example. The status codes and `errors` shape assume the standard API validation policy.

```python
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000"
with urlopen(base + "/docs", timeout=10) as page:
    assert page.headers.get_content_type() == "text/html"
    assert b'id="swagger-ui"' in page.read()

with urlopen(base + "/openapi.json", timeout=15) as response:
    assert response.headers.get_content_type() == "application/json"
    spec = json.load(response)

assert spec["openapi"] in {"3.1.0", "3.2.1"}
op = spec["paths"]["/documents/{document_id}/preview"]["post"]
assert op["operationId"] == "post_documents_preview"
assert op["security"] == []
assert {"200", "422"} <= op["responses"].keys()
assert op["requestBody"]["required"] is True

body = op["requestBody"]["content"]["application/json"]["schema"]
assert body["$ref"] == "#/components/schemas/PreviewInput"
model = spec["components"]["schemas"]["PreviewInput"]
assert {"title", "note"} <= set(model["required"])


def preview(data):
    request = Request(
        base + "/documents/7/preview",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as result:
            return result.status, json.load(result)
    except HTTPError as error:
        with error:
            return error.code, json.load(error)


status, valid = preview({"title": "  Annual report  ", "note": None})
assert status == 200
assert valid == {"document_id": 7, "heading": "Annual report"}

status, invalid = preview({"title": "Annual report"})
assert status == 422
assert invalid["errors"]["note"][0]["rule"] == "missing"
print("OpenAPI OK", spec["openapi"], spec["info"]["version"])
```

In a second terminal, run the client from the same directory with assertions enabled.

```bash
uv run python check_openapi.py
```

Expect `OpenAPI OK` followed by the specification version and your service version. If an assertion fails, compare that field with the JSON and the server response. The HTML check verifies the mount point. To test JavaScript, open the browser, check that the **Network** tab receives `/openapi.json` and execute the operation in Swagger UI.

## Decide which changes should block a release

- **Contract.** In CI, require the specific version you publish and validate the document against the corresponding official schema for [OpenAPI 3.1](https://spec.openapis.org/oas/3.1/schema-base/2026-11-05) or [OpenAPI 3.2](https://spec.openapis.org/oas/3.2/schema-base/2026-11-12). Use a tool that understands that revision and its references. Pin the schema revision for reproducible checks. The script above only checks the fields used by the example.
- **Compatibility.** Compare the last approved version with the new public contract. Review removed operations, changed `operationId` values, newly required fields, lost nullability, status codes, media types and security requirements. A valid change can still require a client migration.
- **Privacy.** Keep a list of internal paths that must be absent. Check the keys in `paths` as well as the models and examples in `components`. A shared model will still appear if a public operation needs it.
- **Behavior.** Test at least one valid and one invalid request per critical operation. For protected routes, test a missing identity, an identity lacking permission and an authorized identity against the actual results defined by your policy. Keep credentials and private payloads out of job logs.

## Test matrix

| Scenario | What to verify |
| --- | --- |
| `docs` omitted in an application without custom routes at those URLs | `/docs` and `/openapi.json` return `404`. Health remains at its configured path. |
| `docs="/reference"` | The interface opens at `/reference` and loads JSON from `/openapi.json`. |
| Development with debugging enabled | Internal API actions are included and hidden ones excluded. |
| Debugging disabled or an environment other than development | Only operations with `visibility="public"` appear. |
| Two operations with the same explicit identifier in one audience | JSON returns `503` until the conflict is fixed. Use a test application for this case. |
| Same code on two starts, with cold and restored caches | Compare `paths`, `components`, `info` and `openapi`, including nested references. |
| Client that depends on the `QUERY` method | Check `query` in 3.2.1 and `x-query` in 3.1.0. Confirm which operations the client actually displays. |

## Troubleshoot by symptom

### The page returns 404 or shows other content

Check the effective `withRouting()` registration, installed version and application GET routes. Look for a conflict at the interface URL **or** at `/openapi.json`. Review [reserved paths](/en/openapi/configuration) and the proxy prefix. A custom page can return `200` at a location you expected Orionis to handle.

### HTML loads but the screen stays blank

Use the browser tools to check the status and content type of `/openapi.json`, `/_orionis/assets/openapi.js` and the assets under `/_orionis/assets/swagger-ui/`. A login redirect can return HTML where the UI expects JSON. Review the proxy's content policies and serve the assets from the same origin.

### The document has empty paths or routes are missing

Check the effective `app.env` and `app.debug`. A `200` with `"paths": {}` is valid when no operations qualify. Check `visibility`, API or web context, registered files and [exclusions](/en/openapi/operations). Use `uv run orionis route:list` to find the effective URL. An active route can still be excluded from the contract.

### JSON returns 503

Orionis withholds the entire contract when its checks fail. The generic response `{"message":"API documentation is unavailable."}` keeps application details private. The interface can remain available even when the contract fails.

1. Reproduce the failing audience in tests. If development works, first check for ambiguous security requirements and missing success descriptions on public operations.
2. Look for duplicate `operationId` values and equivalent routes such as `/files/{id}` and `/files/{name}`. Use consistent parameter names for the same template across methods.
3. Confirm that models and handlers are importable. Define them at module level. Check whether the declared body is compatible with every reader and their required fields.
4. Review response content. An empty response needs `content={}`. Check custom policy errors and references to models too.
5. Compare the active guard and middleware with `security`. Look for disabled JWT, contradictory mechanisms or sensitive examples and metadata.
6. In a test copy, reduce operations to the last valid set and reintroduce changes in groups to isolate the faulty declaration. Keep access policies in place. After correcting it, restart the workers and repeat the public check.

Invalid configuration, such as providing both `license.identifier` and `license.url`, can prevent startup before any request reaches the endpoint. In that case inspect the worker's configuration error.

## Deploy and manage caching

Each worker builds the JSON on the first request and reuses the result for the same audience and metadata. Concurrent initial requests to the same worker are coordinated. The browser receives `private, no-store`. Refreshing a tab alone cannot update compiled routes.

When changing routes, models, middleware, configuration or `.env`, refresh bootstrap and route caches according to your deployment strategy. If you use `app.compile(...)`, include the relevant sources in the invalidation paths. Restart all workers so that they capture the same guards and session cookie name. Check the result from the authorized external origin and from an unauthorized session, including the JSON URL.

During a rolling deployment, workers running different releases may respond differently. Compare `info.version` and a representative operation in each version before retiring the old workers.

In bootstrap/app.py keep the route files and the docs URL in one registration. Preserve other configured files.

```python
app.compile(invalidation_paths=["routes", "app", "config"])
app.withRouting(web="routes/web.py", api="routes/api.py", docs="/docs")
app.create()
```
