---
title: "Directories and bootstrap caching"
description: "The complete Directory registry, project paths and disk cache scope across workers, servers and Fargate tasks."
editUrl: true
lastUpdated: false
---

The application resolves directories and can persist bootstrap metadata in files. Both belong to a particular installation: they do not turn services, scopes or process data into distributed state.

<a id="directory-construction"></a>
## Access directories

```text
Directory(app: IApplication) -> None
```

`Directory` from `orionis.foundation.directory` implements `IDirectory` and copies a configured application's path map. Inject the concrete `Directory` as below, or construct `Directory(app)` when you already have a configured `IApplication`. An automatic `IDirectory` binding is not guaranteed. Before configuration is committed by creation or a compiled restore, `app.path()` raises `RuntimeError`.

Its synchronous methods return `Path` without creating folders or reading files. Save this complete command in the application's configured command directory, normally `app/console/commands/application_paths_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Compare configured directories through a native application command."""

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.foundation.directory import Directory


class ApplicationPathsCommand(BaseCommand):
    """Check named directories and independent routing copies."""

    signature: str = "docs:application-paths"
    description: str = "Check the current application's configured directories."
    timestamps: bool = False

    async def handle(self, app: IApplication, directory: Directory) -> int:
        """Resolve paths without creating or deleting application files.

        Parameters
        ----------
        app : IApplication
            Existing application injected by Reactor.
        directory : Directory
            Concrete directory service constructed from that application's map.

        Returns
        -------
        int
            Zero after checking paths and routing-copy isolation.
        """
        assert directory.root() == app.basePath == app.path("root")
        assert directory.storageAppPrivate() == app.path("storage_app_private")
        expected = app.routingPaths()
        routes = app.routingPaths()
        routes.clear()
        assert app.routingPaths() == expected
        assert app.path("missing_docs_path") is None
        self.writeLine(f"private_storage={directory.storageAppPrivate()}")
        self.writeLine("paths: configured root and independent route copy verified")
        return 0
```

Save `tests/application_docs/test_application_paths.py`:

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Verify directory snapshots through the native application test runner."""

from orionis.foundation.contracts.application import IApplication
from orionis.foundation.directory import Directory
from orionis.test import TestCase


class TestApplicationPaths(TestCase):
    """Check the configured paths without assuming the working directory."""

    async def testDirectoryMap(self, app: IApplication, directory: Directory) -> None:
        """Compare accessors with the existing read-only path registry.

        Parameters
        ----------
        app : IApplication
            Existing application injected into the selected test method.
        directory : Directory
            Concrete directory service populated from the application.

        Returns
        -------
        None
            Complete the documented assertions.
        """
        self.assertEqual(directory.root(), app.basePath)
        self.assertEqual(directory.config(), app.path("config"))
        self.assertEqual(directory.storageAppPrivate(), app.path("storage_app_private"))
        self.assertIsNone(app.path("missing_docs_path"))
        with self.assertRaises(TypeError):
            app.path()["root"] = directory.storageAppPrivate()

    async def testRoutingCopies(self, app: IApplication) -> None:
        """Keep bootstrap route files unchanged when a returned copy is edited.

        Parameters
        ----------
        app : IApplication
            Existing application retaining its registered routing contexts.

        Returns
        -------
        None
            Complete the documented assertions.
        """
        expected = app.routingPaths()
        copy = app.routingPaths()
        copy.clear()
        self.assertEqual(app.routingPaths(), expected)
        for context in ("api", "web", "console", "ai", "websocket"):
            paths = app.routingPaths(context)
            if paths is not None:
                paths.clear()
                self.assertEqual(app.routingPaths(context), expected[context])
        self.assertIsNone(app.routingPaths("health"))
```

Run from the existing application root:

```shell
uv run --no-sync orionis docs:application-paths
uv run --no-sync orionis tests --start-dir tests/application_docs/test_application_paths.py --no-panel
```

The command prints the configured private-storage path and confirms the checks; both tests pass. It uses the configured map, so an existing bootstrap override is respected. No route registration or application construction is needed. Use [Storage](/en/storage) for business-file operations.

Inside an existing service, pass the injected application and derive a path without creating files.

```python
from orionis.foundation.directory import Directory


def report_directory(app):
    directory = Directory(app)
    return directory.storageApp() / "reports"
```

<a id="directory-methods"></a>
## Complete Directory reference

Every method below has signature `() -> Path`, with no additional arguments. They access the captured map; a missing key in an incomplete map raises `KeyError`. Defaults are resolved relative to `basePath`.

| Method | app.path key | Default path |
|---|---|---|
| `root()` | `root` | `.` |
| `app()` | `app` | `app` |
| `appConsole()` | `app_console` | `app/console` |
| `appConsoleCommands()` | `app_console_commands` | `app/console/commands` |
| `appConsoleListeners()` | `app_console_listeners` | `app/console/listeners` |
| `appExceptions()` | `app_exceptions` | `app/exceptions` |
| `appHttp()` | `app_http` | `app/http` |
| `appHttpControllers()` | `app_http_controllers` | `app/http/controllers` |
| `appHttpMiddleware()` | `app_http_middleware` | `app/http/middleware` |
| `appHttpSchemas()` | `app_http_schemas` | `app/http/schemas` |
| `appHttpSchemasRules()` | `app_http_schemas_rules` | `app/http/schemas/rules` |
| `appModels()` | `app_models` | `app/models` |
| `appMcp()` | `app_mcp` | `app/mcp` |
| `appMcpServers()` | `app_mcp_servers` | `app/mcp/servers` |
| `appMcpTools()` | `app_mcp_tools` | `app/mcp/tools` |
| `appMcpResources()` | `app_mcp_resources` | `app/mcp/resources` |
| `appMcpPrompts()` | `app_mcp_prompts` | `app/mcp/prompts` |
| `appRealtime()` | `app_realtime` | `app/realtime` |
| `appRealtimeSockets()` | `app_realtime_sockets` | `app/realtime/sockets` |
| `appRealtimeHubs()` | `app_realtime_hubs` | `app/realtime/hubs` |
| `appProviders()` | `app_providers` | `app/providers` |
| `appNotifications()` | `app_notifications` | `app/notifications` |
| `appServices()` | `app_services` | `app/services` |
| `appFacades()` | `app_facades` | `app/facades` |
| `appJobs()` | `app_jobs` | `app/jobs` |
| `appContracts()` | `app_contracts` | `app/contracts` |
| `bootstrap()` | `bootstrap` | `bootstrap` |
| `config()` | `config` | `config` |
| `database()` | `database` | `database` |
| `databaseFactories()` | `database_factories` | `database/factories` |
| `databaseMigrations()` | `database_migrations` | `database/migrations` |
| `databaseSchemas()` | `database_schemas` | `database/schemas` |
| `databaseSeeders()` | `database_seeders` | `database/seeders` |
| `resources()` | `resources` | `resources` |
| `resourcesCss()` | `resources_css` | `resources/css` |
| `resourcesJs()` | `resources_js` | `resources/js` |
| `resourcesLang()` | `resources_lang` | `resources/lang` |
| `resourcesViews()` | `resources_views` | `resources/views` |
| `routes()` | `routes` | `routes` |
| `storage()` | `storage` | `storage` |
| `storageApp()` | `storage_app` | `storage/app` |
| `storageAppPrivate()` | `storage_app_private` | `storage/app/private` |
| `storageAppPublic()` | `storage_app_public` | `storage/app/public` |
| `storageFramework()` | `storage_framework` | `storage/framework` |
| `storageLogs()` | `storage_logs` | `storage/logs` |
| `tests()` | `tests` | `tests` |

`root()` always returns `basePath`. The corresponding `IDirectory` methods express the same contract. `app.path()` exposes the complete frozen registry; `app.path("key")` returns the path, or `None` when absent.

Configure changes through `withConfigPaths()` before creating the application, using the keys in the table. A relative string uses the project root; a relative `Path` uses the working directory. Each key has an independent default: changing `app` does not automatically relocate `app_models`. Known values of other types raise `TypeError` without replacing the previous map; unknown keys are ignored. Each successful call rebuilds the entire registry; see [Bootstrap options](/en/application/bootstrap#bootstrap-paths).

Check which configured directories are missing without creating them.

```python
from orionis.foundation.directory import Directory


def missing_directories(app):
    paths = Directory(app)
    candidates = (
        paths.root(),
        paths.app(),
        paths.appConsole(),
        paths.appConsoleCommands(),
        paths.appConsoleListeners(),
        paths.appExceptions(),
        paths.appHttp(),
        paths.appHttpControllers(),
        paths.appHttpMiddleware(),
        paths.appHttpSchemas(),
        paths.appHttpSchemasRules(),
        paths.appModels(),
        paths.appMcp(),
        paths.appMcpServers(),
        paths.appMcpTools(),
        paths.appMcpResources(),
        paths.appMcpPrompts(),
        paths.appRealtime(),
        paths.appRealtimeSockets(),
        paths.appRealtimeHubs(),
        paths.appProviders(),
        paths.appNotifications(),
        paths.appServices(),
        paths.appFacades(),
        paths.appJobs(),
        paths.appContracts(),
        paths.bootstrap(),
        paths.config(),
        paths.database(),
        paths.databaseFactories(),
        paths.databaseMigrations(),
        paths.databaseSchemas(),
        paths.databaseSeeders(),
        paths.resources(),
        paths.resourcesCss(),
        paths.resourcesJs(),
        paths.resourcesLang(),
        paths.resourcesViews(),
        paths.routes(),
        paths.storage(),
        paths.storageApp(),
        paths.storageAppPrivate(),
        paths.storageAppPublic(),
        paths.storageFramework(),
        paths.storageLogs(),
        paths.tests(),
    )
    return [path for path in candidates if not path.is_dir()]
```

<a id="bootstrap-disk-cache"></a>
## What the cache stores

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Configure compilation inside the existing bootstrap."""

# Edit the existing compile() call in bootstrap/app.py, before app.create().
app.compile(
    path="storage/framework/bootstrap",
    invalidation_paths=[
        "app",
        "bootstrap",
        "config",
        "database/factories",
        "database/migrations",
        "database/schemas",
        "database/seeders",
        "resources",
        "routes",
        ".env",
    ],
)
```

`compile(path=None, invalidation_paths=None) -> None` enables persistence. Without an explicit path it uses `storage/framework/cache`. The generated bootstrap selects `storage/framework/bootstrap` and also monitors other project directories. Files are created when each component needs to persist its information:

| Extensionless JSON file | Scope |
|---|---|
| `config` | Resolved configuration and metadata for directories, providers, routes, middleware, kernels, scheduler and handler. |
| `commands` | Reactor command registry and arguments. |
| `routes` | Compiled HTTP, WebSocket and Hub route descriptors. |

It does not store live service objects, open connections, event loops, asyncio locks, authenticated users or scoped instances. It is also separate from the business cache managed by the Cache facade.

The `config` snapshot can contain keys and credentials. Keep its directory private, trusted and outside version control; decoding typed references can import modules. The file contains format, generation and source-hash metadata alongside serialized data. Writing uses a sibling temporary file and replaces the destination. That replacement prevents a partially written file, but is not a distributed lock coordinating every process regenerating content. [Environment: JSON persistence](/en/environment/compiled-configuration) details types, credentials, invalidation, corrupt files and why there is no `env.json`.

`app.compiled` indicates that persistence is enabled, even on a miss; `app.compiledPath` identifies the actual directory. A `config` hit during `compile()` restores and freezes bootstrap before subsequent registrations. The `with...` methods reuse that snapshot. Lifespan callbacks are registered per process and are not saved in these files; providers register their services again in every container. Cold creation validates effective native configuration; a valid warm snapshot skips dataclass discovery and that native validation. Runtime `config()` edits are not persisted. Freezing turns lists and tuples into tuples; the runtime thaw turns both into lists, independently of the serializer's ability to preserve tuples.

<a id="cache-deployment-scope"></a>
## Worker, server and Fargate task

| Level | Application memory | Compiled files |
|---|---|---|
| Request or command | Has its own scope; shares its process's application. | There is no cache created per request or command. |
| Several workers on one server | Each process retains its own Application, bindings, singletons and locks. | They can reuse files when resolving the same directory on the same filesystem. |
| Servers or containers with separate disks | They do not share memory. | They generate independent caches even when the path string is identical. |
| Several Fargate tasks with local storage | Each process and task retains its own state. | A task does not automatically use another task's local files. |
| A volume explicitly mounted in common | It does not turn containers into one application. | Only files actually inside the mounted volume are shared. |

In Fargate, ephemeral storage belongs to the task; Linux containers in one task can share it when their volumes and mounts are configured accordingly. It is not a service-wide global disk. See [task ephemeral storage](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-storage.html).

Persistent shared storage such as EFS requires explicit deployment configuration. That infrastructure capability does not make Orionis automatically coordinate its cache across tasks. The difference between ephemeral and persistent storage is described under [ECS storage options](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_data_volumes.html).

The consequence for Orionis follows from its use of local paths: plan for regeneration when replacing a task and do not rely on another installation's file existing. The snapshot contains absolute paths and component references; mixing releases or different configurations in one directory can restore incorrect data. The fingerprint monitors files, not a server identifier or an AWS task.

```mermaid
flowchart TD
    accTitle: Worker memory and disk cache
    A[Installation or task A] --> B[Worker A1: own Application and singletons]
    A --> C[Worker A2: own Application and singletons]
    B --> D[Compiled directory A]
    C --> D
    E[Another task with a separate disk] --> F[Worker B: own memory]
    F --> G[Compiled directory B]
```

<a id="cache-refresh"></a>
## Changes, invalidation and cleanup

The hash uses sorted, deduplicated absolute file paths, nanosecond mtime and size. Each cache instance memoizes it for 0.5 seconds; edits preserving size and mtime can escape detection. The bootstrap always monitors `core_paths.py`, `core_config.py` and `core_providers.py`, checks the cache version and requires native configuration sections and providers. Directories contribute `*.py` files; `.env` must be declared as a file and exist when `compile()` is called. Changes exclusively to system variables do not alter that fingerprint. Configuration in already running processes is not rebuilt.

<a id="compiled-pages"></a>

**Page routes and compiled state.** On a cold start, register `withRouting(inertia=...)` and any `withConfigInertia(...)` options before `create()`. When a later process restores the snapshot, `create()` compares these declarations with the saved page routes and options. Matching declarations reuse the snapshot. A change rebuilds the effective configuration and persists the updated state. Removing the page declaration also removes its saved routes. This check does not watch changes inside a running worker.

To verify the transition, start once with pages enabled and again with the same configuration. Then remove only the `inertia` argument, restart and inspect `uv run orionis route:list`. The previous page routes should be absent. Keep ordinary bootstrap files in `invalidation_paths`.

Missing or structurally invalid decoded artifacts produce a cache miss; malformed JSON, unknown type tags or unavailable imported types can raise decoding/import errors. Remove an unusable artifact from the actual compiled directory before starting a new process. Use only trusted, deployment-owned files.

To clear compiled metadata with the broader native cleanup command in the affected installation, run either alternative:

```shell
uv run --no-sync orionis optimize:clear
uv run --no-sync python -B reactor optimize:clear
```

The command removes compiled artifacts as well as bytecode and project build directories: see [its complete scope](/en/console/built-in-application#command-optimize-clear). A CLI on another filesystem does not clear a remote task's disk. Restart the workers that need to load changes; deleting a file does not remove already constructed singletons or rerun an existing application's configuration.

`optimize` validates Python sources in memory; it does not warm every cache. To understand initial creation and startup with a valid snapshot, see [Lifecycle](/en/application/lifecycle).

`orionis bootstrap:config [file]` restores missing configuration from release templates. Successful recovery invalidates compiled artifacts; the recovery context skips reading and writing the bootstrap snapshot. The optional file name omits `.py`. See [bootstrap commands](/en/console/built-in-application).

Adapt the existing declarations in `bootstrap/app.py` before its final creation step. Keep the routes and options already used by the project.

```python
def configure_pages(app, inertia_options):
    app.withConfigPaths(resources_views="resources/views")
    app.withRouting(inertia="routes/pages.py")
    app.withConfigInertia(**inertia_options)
    return app.create()
```
