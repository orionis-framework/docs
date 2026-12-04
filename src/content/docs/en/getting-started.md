---
title: "Orionis foundations"
description: "Install Orionis Framework 1.13.2, run your first HTTP endpoint and create a custom console command."
editUrl: true
lastUpdated: false
---

The official skeleton supplies your application’s initial files. Choose a stack for your project or follow the Blank tutorial below. The generated `bootstrap/app.py` connects the application, kernel, and service container.

The installation and quick start use **Orionis Framework 1.13.2** with Python 3.14 or newer. This release adds [native SQL defaults in migrations](/en/database/schema-modifiers#columndefinition-defaultraw) and updates the docstrings in [generated HTTP controllers](/en/http/controllers). Check the installed version from the application root.

```bash
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

## Your first development session

1. [Create the Blank project for Orionis 1.13.2](/en/getting-started/installation#obtain-a-stack-manually). Pin both the skeleton revision and the framework, then run the two sample tests.
2. [Start the application and return JSON](/en/getting-started/quick-start). Open `/up` on the local server to check its health, then add `/greeting` and verify that it returns `Hello`.
3. [Configure the application](/en/application/configuration): use `.env` for deployment values and `config/` for typed settings.
4. [Add route parameters or name a route](/en/http/routing). Use [templates](/en/views) to serve HTML alongside your JSON endpoint.
5. [Write and run a test](/en/testing/writing-and-running-tests) before adding persistence, authentication, background jobs, Realtime, or MCP.

Run the application commands below from the generated directory containing `reactor` and `pyproject.toml`. In the installation guide, that directory is `blog`.

## Overview

`Application` extends the dependency-injection `Container` and is the object exported from `orionis`. It is simultaneously the bootstrap coordinator, ASGI/RSGI entry point, CLI dispatcher, configuration repository, path registry, provider loader, and lifecycle owner.

Foundation also defines frozen configuration entities for every major subsystem, immutable core metadata, the `Directory` path service, runtime/lifespan enums, and startup/shutdown presentation. Most applications configure it in `bootstrap/app.py`, call `create()`, and let the HTTP server or Reactor drive runtime startup.

<a id="requirements"></a>

## Project layout

The generated project supplies the application root, bootstrap module and route files. Orionis builds its native configuration defaults and applies the frozen dataclasses it discovers under `config/`. Add your own dataclass there to [define a configuration section](/en/application/configuration#configuration-own).

A route file you register in `bootstrap/app.py` must exist. It may be empty. When you add routes, import the facade through `orionis.support.facades`, as shown in the [first controller example](/en/getting-started/quick-start).

## Module learning path

- [API reference: classes, methods, and signatures](https://api.orionis-framework.com/) follows the current framework release. For the implementation used in these examples, see the [1.13.2 source](https://github.com/orionis-framework/framework/tree/v1.13.2/orionis).
- [Application architecture and lifecycle](/en/getting-started/architecture-and-lifecycle)
- [Application lifecycle and resource ownership](/en/application/lifecycle)
- [Typed configuration and runtime values](/en/application/configuration)
- [Prepare a deployment](/en/deployment)
- [Creating and starting an application](/en/getting-started/quick-start)
- [Directories and bootstrap caching](/en/application/paths-and-caching)

See also [environment variables](/en/environment), [dependency injection](/en/application/container), [HTTP](/en/http) and [console commands](/en/console).
