---
title: "Orionis foundations"
description: "Explore Orionis Framework and use the existing application, its bootstrap and uv run orionis for development and testing."
editUrl: true
lastUpdated: false
---

Orionis is a Python framework that integrates web applications, APIs, WebSockets, MCP servers, data access, and console processes. The feature guides assume you already have a configured Orionis application; add their components to that project. Its `bootstrap/app.py` configures `Application`, registers routes, and exports the `app` object used by the server and console.

**First project?** [Create a Slim API with the installer](/en/getting-started/installation), then [add a price quote endpoint](/en/getting-started/quick-start). You will connect an HTTP route, controller and service, and write a test.

The framework requires **Python 3.14 or later**, and the installer prepares applications with stable **Python 3.14.x**. Skeletons declare an Orionis version range, and `uv.lock` records the resolved version. Check your project's version from its root directory.

```bash
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

**Explore the CLI.** Run `uv run orionis reactor` to search and review commands. The [Reactor explorer](/en/console/reactor) opens in English by default. Use `--lang es` for Spanish.

**Build a frontend.** Follow the [Inertia guide](/en/inertia) to serve Vue, React or Svelte pages from Python. For server-rendered Jinja pages, see [Vite assets](/en/views/vite).

## Find documentation for your installed version

The manuals bundled with the package follow the framework installed in your project. Run these commands at its root.

```bash
uv run python -m orionis.guidelines --help
uv run python -m orionis.guidelines --find reactor --module console --lang en
uv run python -m orionis.guidelines console/docs/en/built-in-commands.md --lines 23:66
```

Use `--find` to locate sections. Pass a document path and `--lines` to read up to 80 consecutive lines. The search language defaults to English.

## Explore the framework

**API reference.** Follow [OpenAPI and Swagger UI](/en/openapi) to publish your routes at `/openapi.json` and send requests from `/docs`. Choose which operations clients can see and check validation and authentication against your application.

**Queues.** Use [unique jobs](/en/queues/jobs-and-dispatch#unique-jobs) to prevent duplicate submissions. While a job holds its `unique_id` key, another dispatch with that key returns the same UUID. You can also set `timeout`, `retry_after`, and `backoff` [per dispatch](/en/queues/jobs-and-dispatch#per-job-timing).

## Your first development session

1. Open your existing application root, containing `pyproject.toml` and `bootstrap/app.py`. Keep its `.env`, `APP_KEY`, dependency lock and bootstrap registrations. If you do not have an application yet, follow [Installation](/en/getting-started/installation) once before continuing.
2. Use your running HTTP service or start the local server with `uv run orionis serve`. Check the health path, usually `/up`. See [Starting your application](/en/getting-started/quick-start) for the checks specific to each template.
3. Review the routes registered in `bootstrap/app.py` and configure the services you will use through `.env` and the typed files in `config/`. See [application configuration](/en/application/configuration).
4. Implement a route, command, job, or MCP server according to your application's purpose. Start with [HTTP routing](/en/http/routing), [console](/en/console), [queues](/en/queues), or [MCP](/en/mcp).
5. [Write and run tests](/en/testing/writing-and-running-tests) for your changes using the fixtures and services your application requires.

Use **`uv run orionis ...`** from the application root to run the framework CLI in the project's environment.

```bash
uv run orionis list
uv run orionis tests
```

Project creation belongs to [Installation](/en/getting-started/installation). The remaining guides run inside your existing project. Skeletons also include `reactor` as a compatibility launcher through `uv run python reactor ...`; prefer the native CLI shown above.

## Overview

`from orionis import Application` imports the class that extends the dependency-injection container. The instance configured in `bootstrap/app.py` coordinates configuration, services, routes, and lifecycle. The CLI loads this instance and dispatches the requested command. The HTTP server uses its ASGI or RSGI interfaces.

The skeleton determines which capabilities are enabled through its bootstrap registrations. For example, an SSR application registers web, API, and console routes, while Slim Worker registers the scheduler and relies on CLI commands without a routes file. Optional drivers are installed through extras and require their own configuration and external services where applicable. [Architecture and lifecycle](/en/getting-started/architecture-and-lifecycle) explains how services are prepared and which runtime owns startup and shutdown.

| Application path | Purpose |
| --- | --- |
| `bootstrap/app.py` | Compose the application and export `app`. |
| `app/` | Organize controllers, commands, jobs, providers, and other application code. |
| `routes/` | Declare routes for the contexts registered in bootstrap. |
| `config/` | Customize the framework's typed configuration. |
| `.env` and `.env.reference` | Store private environment values and look up available settings. |
| `tests/` | Maintain application tests. |

Each skeleton includes the directories it needs. CLI generators let you add components to the project.

## Requirements

- An existing Orionis application with its uv environment and dependency lock.
- Python 3.14 or later and uv available for that project.
- Write access to the application files and resources used by the selected guide.
- Configured external services and credentials only when the selected feature requires them.

Keep `.env` private and version `uv.lock` with your application code to retain the resolved dependency versions.

## Module learning path

- [API reference: classes, methods, and signatures](https://api.orionis-framework.com/)
- [Application architecture and lifecycle](/en/getting-started/architecture-and-lifecycle)
- [Application lifecycle and resource ownership](/en/application/lifecycle)
- [Typed configuration and runtime values](/en/application/configuration)
- [Prepare a deployment](/en/deployment)
- [Creating and starting an application](/en/getting-started/quick-start)
- [Directories and bootstrap caching](/en/application/paths-and-caching)
