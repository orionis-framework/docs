---
title: "Creating and starting an application"
description: "Start your application with uv run orionis, check each skeleton's routes, and run its first tests."
editUrl: true
lastUpdated: false
---

<a id="1-install-the-project"></a>

## 1. Open your existing application

Work in the root of the Orionis application you already run. Its environment, lockfile, key, routes and services remain the starting point. The following version and command queries are optional diagnostics; they do not install or initialize the project. Project creation is covered only in [Installation](/en/getting-started/installation).

```bash
uv run python --version
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
uv run orionis list
```

The commands run from your current application's root. Python 3.14 or later is required; the existing `uv.lock` records its resolved dependency versions. No second folder or virtual environment is needed.

Use **`uv run orionis ...`** for application commands. uv selects the project's environment, and the CLI loads `app` from its `bootstrap/app.py`. Run commands from that root, which contains `pyproject.toml` and `bootstrap/`.

<a id="2-start-the-development-server"></a>

## 2. Use the running service

Continue through the HTTP, MCP or WebSocket endpoint already published by your application. A process managed by your development environment, IDE or deployment does not need another `serve` process. The command below is an operational reference only if the local instance is stopped and you intend to resume it.

```bash
uv run orionis serve
```

When used, `serve` starts Granian with RSGI by default and uses the project's server settings. The local development fallback is `127.0.0.1:8000`, with automatic reload; this is not the assumed address of your running application. Its owner controls startup and shutdown.

If you maintain that stopped local runtime, its help describes host, port, interface and reload options. The following commands illustrate those options; they are not additional instances to launch beside your existing service.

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

The table describes unchanged stock skeletons as a reference. Your application's actual routes take precedence: do not recreate a welcome page, example endpoint or database setup merely to follow this guide.

| Skeleton | First check |
| --- | --- |
| Master and SSR | The unchanged skeleton has a welcome page at `/`; use your application's actual page and existing identity workflow. |
| Blank | Open `/up` and add your routes to the registered files under `routes/`. Start with [HTTP routing](/en/http/routing). |
| Slim API | Request `GET /api/example` to receive JSON from the example controller. |
| Slim MCP | Check `/up`, run `uv run orionis mcp:list`, and connect an MCP client to the HTTP endpoint `/mcp`. Read [MCP](/en/mcp). |
| Slim Realtime | Check `/up` and connect a WebSocket client to `/realtime/echo` or `/ws/echo`. Read [Realtime](/en/realtime). |
| Slim Worker | Inspect the existing queue/scheduler configuration; optional inventory is shown below. |

Optional clients must target the same existing origin, port and path as the runtime you are inspecting.

:::note[Migrations and seeders]
Existing schema and business data are preserved throughout this guide. Migration or seeder execution is not a prerequisite for inspecting a running application. When a real feature requires a schema/data change, use the application's established migration workflow and review its effects; see [Migrations and initial data](/en/getting-started/installation#migrations-and-initial-data).
:::

<a id="start-slim-worker"></a>

### Inspect an existing worker

For a worker application, keep using its configured queue, existing tables and running consumer. You can optionally inspect scheduled declarations without dispatching jobs or changing storage:

```bash
uv run orionis schedule:list
```

Dispatching a job or starting another consumer is a separate operational action, not a prerequisite here. Use an application-owned harmless job only when you intend to exercise that queue, and follow its existing connection and retry policy.

A running scheduler or queue worker remains owned by its existing process manager. Consult [queues](/en/queues) and [task scheduling](/en/console/task-scheduling) when you need to change or resume those services.

## 4. Inspect routes and run tests

As optional verification, inspect the current route inventory or run selected application tests after checking their fixtures and service requirements.

```bash
uv run orionis route:list
uv run orionis tests
```

The initial tests depend on the skeleton. Add your own cases under `tests/` and check which services or data they need before running them. If your application registers its own `tests` command, use `uv run orionis test` to select the built-in runner.

Continue with [architecture and lifecycle](/en/getting-started/architecture-and-lifecycle), [configuration](/en/application/configuration), and [writing and running tests](/en/testing/writing-and-running-tests).
