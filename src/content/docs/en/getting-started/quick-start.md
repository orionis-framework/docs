---
title: "Creating and starting an application"
description: "Install your Orionis project, start its development server, and open the application in your browser."
editUrl: true
lastUpdated: false
---

## 1. Install the project

Use the [Blank project for Orionis 1.13.1](/en/getting-started/installation#obtain-a-stack-manually). It includes the route file and uses local services. After the two sample tests pass, keep your terminal in the directory containing `reactor` and `pyproject.toml`. If you used the installer, check `uv run --locked python -c "from orionis.metadata import VERSION; print(VERSION)"` to see which framework it resolved.

## 2. Start the development server

From the generated project root, start the server in the project environment.

```bash
uv run --locked python -B reactor serve
```

If the project environment is already active, the installed `orionis serve` command starts the same server.

## 3. Open the application

Open the URL shown in the console. The default address is [http://localhost:8000](http://localhost:8000); if the server reports a different address, use that one.

On the Blank stack, open `/up` for the built-in health response. The first route you add below is `/greeting`. A 404 at `/` is expected until you register a homepage.

:::note[Migrations and seeders]
Migrations prepare the database schema; seeders insert initial data. Run migrations when the application's features require database tables, and seeders when you need their initial data. Review [Migrations and initial data](/en/getting-started/installation#migrations-and-initial-data) before running them.
:::

## Return JSON from a controller

In a project with HTTP routes, create `app/http/controllers/greeting_controller.py`. The controller receives the configured application through its action parameter.

```python
from orionis import IApplication
from orionis.http import JSONResponse


class GreetingController:
    async def show(self, app: IApplication) -> JSONResponse:
        return JSONResponse({"message": "Hello", "app": app.config("app.name")})
```

In the web route file registered with `withRouting(web=...)`, usually `routes/web.py`, add this route at module level. After saving both files, press Ctrl+C in the server terminal and run the same `serve` command again.

```python
from app.http.controllers.greeting_controller import GreetingController
from orionis.support.facades import Route

Route.get("/greeting", [GreetingController, "show"])
```

Open `/greeting` on the local server. The JSON object contains `"message": "Hello"` and the application name from `config/app.py`. The container supplies `IApplication` when it invokes the action. Continue with [route parameters and named routes](/en/http/routing) or [validating request data](/en/validation/controllers-and-http).

With the server still running, open a second terminal in the project root and check the response without a browser:

```bash
uv run --locked python -c "import json; from urllib.request import urlopen; print(json.load(urlopen('http://127.0.0.1:8000/greeting'))['message'])"
```

Expect `Hello`. If you selected a different port for `serve`, use it in the URL.

## Test the controller

Stop the server with Ctrl+C. Create `tests/test_greeting.py`. Reactor supplies the same configured application that the HTTP action receives. The test calls the action directly and checks its status and decoded body.

```python
import json

from app.http.controllers.greeting_controller import GreetingController
from orionis import IApplication
from orionis.test import TestCase


class TestGreeting(TestCase):
    async def testGreeting(self, app: IApplication) -> None:
        response = await GreetingController().show(app)
        self.assertEqual(response.getStatusCode(), 200)
        self.assertEqual(
            json.loads(response.getBody()),
            {"message": "Hello", "app": app.config("app.name")},
        )
```

From the project root, run the command below. Python’s `-X utf8` keeps the test report readable when its output is redirected on Windows.

```shell
uv run --locked python -X utf8 -B reactor test --start-dir tests --file-pattern test_greeting.py
```

Expect one passing test. Running `uv run --locked python -X utf8 -B reactor test` also runs the two tests supplied with this Blank revision. Learn how to [organize and select tests](/en/testing/writing-and-running-tests).
