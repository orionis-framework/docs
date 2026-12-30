---
title: "Creating and starting an application"
description: "Build a JSON endpoint with a route, controller and service, then test it inside your existing Orionis application."
editUrl: true
lastUpdated: false
---

<a id="1-install-the-project"></a>

## 1. Open your existing application

Open your application folder, the one containing `pyproject.toml` and `bootstrap/app.py`. You will add `GET /api/quotes/3`, calculate the price of three items and test the result. The example uses **Slim API** and also works in applications that register `routes/api.py`. If you need a project, follow [Installation](/en/getting-started/installation) first.

```bash
uv run python --version
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
uv run orionis list
```

Use `uv run orionis` from this directory. uv picks the project environment and the framework loads `app` from `bootstrap/app.py`. Check that `app.withRouting(...)` includes `api="routes/api.py"`. Applications dedicated to workers, MCP or WebSockets can skip the HTTP example and use the checks for their stack below.

<a id="2-start-the-development-server"></a>

## 2. Use the running service

If your HTTP service is already running, use its URL. Otherwise, start it from the project root and leave this terminal open. For [Inertia](/en/getting-started/installation#inertia-starter), prepare the frontend and add `--hot`.

```bash
uv run orionis serve
```

In development, `serve` uses Granian with RSGI and automatic reload by default. Visit `http://127.0.0.1:8000/up` or the address printed in your terminal. To change a busy port, stop the server with Ctrl+C and choose another port.

```bash
uv run orionis serve --help
uv run orionis serve --host 127.0.0.1 --port 8080
```

Add `--interface asgi` and `--no-reload` to the same command when needed. `serve` uses the application configuration to determine the runtime environment. Read [deployment](/en/deployment) before preparing a production service.

:::note[reactor compatibility]
The skeletons retain the `reactor` launcher. `uv run python reactor serve` delegates to the same framework CLI. The recommended command for everyday development is `uv run orionis serve`.
:::

## 3. Open the application

Use the application's current origin and configured health path, often `/up`. That health route returns `200` during normal operation and `503` during maintenance. It does not verify the database or other external services; use the application's own service checks for those.

Use the following checks for an unmodified skeleton. In a customized application, look up the actual paths in the files registered by `withRouting()`.

| Skeleton | First check |
| --- | --- |
| Master and SSR | Open `/` and prepare authentication tables before using accounts. |
| Inertia | Open `/` with Vite running, then try `/sign-up` after preparing the tables. |
| Blank | Open `/up` and add your routes to the registered files under `routes/`. Start with [HTTP routing](/en/http/routing). |
| Slim API | Request `GET /api/example` to receive JSON from the example controller. |
| Slim MCP | Check `/up`, run `uv run orionis mcp:list`, and connect an MCP client to the HTTP endpoint `/mcp`. Read [MCP](/en/mcp). |
| Slim Realtime | Check `/up` and connect a WebSocket client to `/realtime/echo` or `/ws/echo`. Read [Realtime](/en/realtime). |
| Slim Worker | Inspect the existing queue/scheduler configuration; optional inventory is shown below. |

:::note[Migrations and seeders]
The example quote endpoint and the health check work without a database. Before testing accounts or other persistent features, follow [Migrations and initial data](/en/getting-started/installation#migrations-and-initial-data).
:::

<a id="start-slim-worker"></a>

### Inspect an existing worker

In a worker project, list the scheduled tasks without dispatching jobs or starting a second consumer.

```bash
uv run orionis schedule:list
```

See [queues](/en/queues) and [task scheduling](/en/console/task-scheduling) to run the background services.

## 4. Build a price quote endpoint

Keep the existing routes and controllers. This example uses a fixed price of 250 cents per item, so it needs no database, migrations or credentials.

### Write the service

Create `app/services/price_service.py`. Create the `services` directory if needed. A service keeps the calculation independent of HTTP.

```python
class PriceService:
    """Calculate the total in integer cents."""

    def total(self, quantity: int) -> int:
        """Charge 250 cents per item."""
        return quantity * 250
```

### Write the controller

Create `app/http/controllers/quote_controller.py`. Orionis takes `quantity` from the URL and resolves the concrete `PriceService` through the type annotation on `prices`.

```python
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController

from app.services.price_service import PriceService


class QuoteController(BaseController):
    """Return a quote without saving an order."""

    async def show(self, quantity: int, prices: PriceService) -> JSONResponse:
        """Calculate the requested quantity at the current unit price."""
        return response.json({
            "quantity": quantity,
            "total_cents": prices.total(quantity),
        })
```

### Register the route

In `routes/api.py`, add any missing imports at the top and the `Route.get` call **outside** existing groups. The path already includes `/api`. The `int` converter gives the action an integer.

```python
from orionis.support.facades import Route

from app.http.controllers.quote_controller import QuoteController

Route.get("/api/quotes/{quantity:int}", [QuoteController, "show"]).name("quotes.show")
```

Keep the current route files in the existing bootstrap call. This example assumes the project has an API route file.

```python
def register_health(app):
    app.withRouting(api="routes/api.py", health="/up")
    return app
```

### Check the result

Wait for the server to reload. Open `http://127.0.0.1:8000/api/quotes/3` in the browser, adapting the origin to your server. Expect HTTP `200` and this JSON body.

```json
{"quantity": 3, "total_cents": 750}
```

Try `/api/quotes/4`. The total should change to `1000`. If you receive `404`, inspect `uv run orionis route:list` in a second terminal, check for a doubled `/api` prefix and restart the local process if automatic reload is disabled.

### Test the calculation

Save this case in `tests/test_price.py`. The test runner injects the same service into the test method. The test can run with the HTTP server stopped.

```python
from orionis.test import TestCase

from app.services.price_service import PriceService


class TestPrice(TestCase):
    """Exercise pricing through the application container."""

    def testThreeItems(self, prices: PriceService) -> None:
        """Verify the total for three items."""
        self.assertEqual(prices.total(3), 750)
```

<a id="4-inspect-routes-and-run-tests"></a>

## 5. Inspect routes and run tests

Run these commands from the project root. Look for `quotes.show` in the route listing and a passing `testThreeItems` in the test output.

```bash
uv run orionis route:list
uv run orionis tests
```

The initial tests depend on the skeleton. Add your own cases under `tests/` and check which services or data they need before running them. If your application registers its own `tests` command, use `uv run orionis test` to select the built-in runner.

Continue with [architecture and lifecycle](/en/getting-started/architecture-and-lifecycle), [configuration](/en/application/configuration), and [writing and running tests](/en/testing/writing-and-running-tests).
