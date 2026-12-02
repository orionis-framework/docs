---
title: "Creating and starting an application"
description: "Install your Orionis project, start its development server, and open the application in your browser."
editUrl: true
lastUpdated: false
---

## 1. Install the project

This tutorial starts with a Blank application. If you already created `blog`, open a terminal in that directory. To create it now, install uv and Git, then run the official installer.

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new blog --stack blank --no-interaction
cd blog
```

The installer creates `.venv` and a private `.env` with six entries for this Blank project, including its generated key and the browser-origin setting for MCP. Keep the full `.env.reference` for additional options. For prerequisites and the interactive setup, see [Run with uvx](/en/getting-started/installation#run-with-uvx).

## 2. Start the development server

From the generated project root, start the server in the project environment.

```bash
uv run python -B reactor serve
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

In the web route file registered with `withRouting(web=...)`, usually `routes/web.py`, add this route at module level. Restart the development server after saving both files.

```python
from app.http.controllers.greeting_controller import GreetingController
from orionis.support.facades import Route

Route.get("/greeting", [GreetingController, "show"])
```

Open `/greeting` on the local server. The JSON object contains `"message": "Hello"` and the application name from `config/app.py`. The container supplies `IApplication` when it invokes the action. Continue with [route parameters and named routes](/en/http/routing) or [validating request data](/en/validation/controllers-and-http).

With the server still running, open a second terminal in the project root and check the response without a browser:

```bash
uv run python -c "import json; from urllib.request import urlopen; print(json.load(urlopen('http://127.0.0.1:8000/greeting'))['message'])"
```

Expect `Hello`. If you selected a different port for `serve`, use it in the URL.
