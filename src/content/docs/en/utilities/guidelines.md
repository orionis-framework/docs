---
title: Inspect the installed API
description: Find local Orionis guides and check a route signature before wiring a controller.
editUrl: true
lastUpdated: false
---

Before adding a route, check the exact signature available in **your application's environment**. Run these commands from the project root. They read the packaged documentation and declarations without starting the server or changing dependencies.

## Check a route before registering it

```shell
uv run --no-sync python -I -B -m orionis.guidelines --operation Route.get --lang en
```

The header identifies the imported version and package location. Check the import, the declaration of `get(path, action)` and the return type `FluentRoute`. In the HTTP routes file loaded by your bootstrap, this is how you bind a controller action.

```python title="app/http/controllers/store_status.py"
class StoreStatusController:
    async def show(self) -> dict[str, str]:
        return {"store": "open"}
```

```python title="routes/web.py"
from app.http.controllers.store_status import StoreStatusController
from orionis.support.facades import Route

Route.get("/store/status", [StoreStatusController, "show"])
```

Keep the other routes. Start the [development server](/en/getting-started/quick-start) and request `GET /store/status` at the server address. Expect HTTP 200 and `{"store":"open"}` as JSON. If the project uses a different [route file or prefix](/en/http/routing), use that registration and prefix. A declaration alone cannot confirm the route is active.

## Search and read the manual

```shell
uv run --no-sync python -I -B -m orionis.guidelines --find Route.get --module support --lang en
uv run --no-sync python -I -B -m orionis.guidelines http/docs/en/README.md --lines 1:20
```

| Goal | Arguments |
| --- | --- |
| Open the source index | Run the module without arguments |
| Find an exact public declaration | `--operation Class.method`, optionally with `--lang en` or `--lang es` |
| Find text in up to five manual sections | `--find TERM`, optionally with `--module NAME` to include Python sources and `--lang es` for Spanish |
| Read a specific document | Use its package-relative path and optionally `--lines FIRST:LAST` for up to 80 lines inclusive |

Use one lookup mode per command. If the interpreter cannot import Orionis, confirm the application environment is installed and check [its metadata](/en/utilities/metadata). If a name is ambiguous, use the qualified name from the results.
