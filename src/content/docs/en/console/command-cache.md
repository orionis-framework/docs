---
title: "Command discovery and cache"
description: "How commands are reconstructed, what their cache persists and how to configure and invalidate compiled metadata."
editUrl: true
lastUpdated: false
---

The CLI cache stores **command metadata**, not execution results, container instances or scheduled tasks. It uses a local `FileBasedCache` file; it does not select the Cache facade's driver or the drivers used by Queues or the scheduler.

<a id="compiled-configuration"></a>

## Enable and configure compilation

Inspect the `app.compile(...)` call already present in your `bootstrap/app.py`. Keep its existing path and invalidation list; add your command/service/route directories if they are outside the monitored application paths. Configure it before `app.create()`. The following is an illustration of that existing call, using directories that must already exist:

```python
"""Illustrate the application's existing compile configuration."""

app.compile(
    path="storage/framework/bootstrap",
    invalidation_paths=[
        "app", "bootstrap", "config", "resources", "routes", ".env",
    ],
)
```

Its signature is `compile(path: str | None = None, invalidation_paths: list[str] | None = None) -> None`. Without a custom `path`, the application uses `storage/framework/cache`; the template above explicitly changes it to `storage/framework/bootstrap`. Paths resolve against the application root and are validated. Invalidation files/directories must exist so they can be classified and monitored.

The loader enables persistence only when `app.compiled` is active. Without `compile()`, it discovers commands in memory in every process. This implementation has no `COMMAND_CACHE_DRIVER` variable or Redis driver for CLI metadata.

Merge these settings into the existing bootstrap declarations. Keep the other route files and the single final creation step.

```python
def configure_console(app):
    app.withRouting(console="routes/console.py")
    return app.create()
```

<a id="command-persistence"></a>

## What is stored and where

The filename is **`commands`**, without an extension, inside `app.compiledPath`. With the template above, it is `storage/framework/bootstrap/commands`. It stores each command's module, class, method, signature, description, timestamps and `Argument` definitions.

The `FileBasedCache` wrapper adds a format version and source hash. Values are serialized as JSON through the cache serializer; the `argparse` parser is reconstructed when loading each command rather than persisted as an executable Python object. The serializer writes through a temporary file and replaces the destination.

For `type_` converters, the loader stores `__module__` and `__qualname__`, resolving them through imports. Define converters in importable modules with stable names; a lambda or local function is not a portable definition for this process. Metadata conversion also occurs when persistence is disabled.

Current metadata stores `default_missing` and `const_missing` boolean fields separately from the `"__MISSING__"` marker. A literal `"__MISSING__"` business default or constant therefore remains a string. Older metadata without those fields interprets that marker as the sentinel. Defaults, constants, choices and `extra` values must be compatible with the cache serializer; prefer simple JSON-compatible values.

## Discovery and invalidation

```mermaid
flowchart TD
    accTitle: CLI metadata discovery and cache
    A[First loader access] --> B{Cache enabled and valid?}
    B -->|Yes| C[Read metadata]
    B -->|No| D[Native commands]
    D --> E[Classes in app_console_commands]
    E --> F[Import routes and fluent registrations]
    F --> G[Store metadata when caching is enabled]
    C --> H[Materialize class and parser on demand]
    G --> H
    H --> I[Reuse in-memory registry throughout the process]
```

The cache tracks the application invalidation paths, the built-in command catalog and the framework version metadata. A release that changes built-in options can therefore invalidate cached command metadata. `FileBasedCache` compares a hash; it reuses its calculated hash for half a second to avoid recomputing it on every query of that object.

An absent cache, an unsupported cache version or a different source hash causes reconstruction; a malformed serialized file may raise rather than recover automatically. The source hash uses monitored paths, modification times and sizes, rather than hashing every file's contents. This is not a TTL for results. Once a loader has loaded metadata, it retains its flags and objects in memory: disk changes do not automatically reload that running service.

`Reactor.info()` adds another in-memory cache of the sorted metadata list and returns that same list. Do not mutate it as a registration mechanism. Declare routes and builders before loading commands.

<a id="invalidate-command-cache"></a>

## Clear and regenerate

After changing signatures, options or routes, clear optimization artifacts from a fresh terminal:

```shell
uv run orionis optimize:clear
```

This clears application optimization rather than a single command entry. To validate application Python sources in memory:

```shell
uv run orionis optimize
```

`optimize` validates sources without writing bytecode or preloading commands; metadata is reconstructed when needed. See [maintenance](/en/console/built-in-application) for exact operations and results. Run the next operation in a new process; deleting files does not clear dictionaries in an already running loader.

`bootstrap:*` commands activate a temporary recovery context that avoids reading and writing these caches while repairing the application. A repair context must not be persisted as ordinary configuration.

<a id="loader-api"></a>

## Public loader API

`orionis.console.core.loader.Loader` uses `IApplication`. Use [Reactor](/en/console/reactor-and-injection) for ordinary work; these operations support registry inspection and integration.

| Method | Result and behavior |
| --- | --- |
| `Loader(app: IApplication)` | Constructs the empty registry and configures the cache file when appropriate. May create its directory. |
| `async get(signature: str) -> Command \| None` | Loads metadata and materializes only the requested command; returns `None` when absent. |
| `async all() -> dict[str, Command]` | Materializes all commands and returns the internal dictionary without copying it. |
| `async load() -> None` | Materializes the complete registry without executing handlers. |
| `addFluentCommand(signature: str, handler: list[type[Any], str \| None]) -> ICommand` | Adds the class/method builder. Does not invalidate an already materialized registry. |

`ILoader` declares these four methods. The handler list must contain at least an importable class reference with `__name__`; omitting the method selects `__call__`. Builder construction validates method existence. Import, definition and persistence errors can propagate from the loader; Reactor handles them within its normal error flow.

```python
"""Inspect command signatures in a booted application."""

from orionis.console.core.loader import Loader


class CommandInspector:
    """Read the loader's command registry."""

    async def inspect(self, loader: Loader) -> list[str]:
        """Return sorted command signatures.

        Parameters
        ----------
        loader : Loader
            Concrete loader resolved by the application container.

        Returns
        -------
        list[str]
            Registered command signatures in sorted order.
        """
        await loader.load()
        commands = await loader.all()
        return sorted(commands)
```

The Reactor provider resolves the concrete `Loader` class; it does not itself register an `ILoader -> Loader` binding. To inject that contract into your component, declare the binding in a provider or receive `Loader` directly. The [reference](/en/console/api-reference) details native services and their contracts.

```python
from orionis.console.core.loader import Loader


async def register_and_check(loader: Loader, handler):
    builder = loader.addFluentCommand("docs:health", [handler])
    builder.description("Inspect inventory health")
    return await loader.get("docs:health")
```

```python
async def inspect_reactor(reactor):
    commands = await reactor.info()
    return len(commands)
```

## Check a changed command

For the [inventory example](/en/console/creating-commands), use a fresh CLI process for each step:

```shell
uv run orionis optimize:clear
uv run orionis docs:inventory-report --help
uv run orionis docs:inventory-report north --format json
```

The clear command affects application optimization artifacts beyond commands. The next lookup rebuilds command metadata and the JSON invocation validates actual execution. A second fresh invocation can reuse the persisted metadata. `optimize` checks Python syntax in memory; it does not eagerly warm the command registry. A new signature, changed option or renamed handler must also be picked up by a restarted worker/scheduler process.

| Symptom | Check |
| --- | --- |
| Class does not appear | Correct `app_console_commands` path, importable module, locally defined `BaseCommand` subclass and valid signature. |
| Fluent route does not appear | The file exists and is registered under `console` in the existing bootstrap; registration runs at module scope. |
| Old help survives a deployment | Monitored paths include the changed files; clear compiled metadata and restart existing processes. |
| Converter fails to import | Keep a stable module-level callable and deploy its module with the command. Do not replace an import failure with untyped parsing. |
