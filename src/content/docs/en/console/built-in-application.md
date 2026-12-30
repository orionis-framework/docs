---
title: "Application and maintenance commands"
description: "Syntax and options for inspection, serving, tests, optimization, maintenance, clearing, keys and packages."
editUrl: true
lastUpdated: false
---

This reference uses the **existing application**, its environment and configured paths. Run examples at its root with `uv run orionis`. Every command supports `-h` / `--help`; argument-free operations accept no extra filters.

Inspect help before maintenance operations. `clear:cache`, log cleanup, `down` and `key:generate --force` change shared resources or application behavior. Each section explains its effects; these commands are not a sequence to run in full.

<a id="command-about"></a>

## about

Show installed framework metadata.

Takes no arguments or command-specific options; automatic help remains available.

Display the name, installed version, description, author, Python requirement and framework links. This reports the running package and does not check remote updates.

```shell
uv run orionis about
```

<a id="command-clear-cache"></a>

## clear:cache

| Argument or option | Type | Value when omitted | Purpose |
| --- | --- | --- | --- |
| `--store` | str | `cache.default` | Select `file`, `memcached`, `memory`, `redis` or `database`. |

Clear a named cache store, or use the configured default.

Use `--store NAME` to select `file`, `memcached`, `memory`, `redis`, or `database`. Omitting it clears the configured default. The command returns `0` when the selected store confirms the clear and `1` for a false result or a recognized backend error. Other exceptions propagate. The memory store belongs to the running process, so clearing it from the CLI leaves other workers’ memory stores intact.

```shell
uv run orionis clear:cache
uv run orionis clear:cache --store=file
```

<a id="command-clear-logs"></a>

## clear:logs

Remove framework log files.

Takes no arguments or command-specific options; automatic help remains available.

Close `ILogger` first, remove `.log` / `.log.gz` below `storage_logs`, and also handle configured channel `path` values outside that directory (including dynamic filename suffixes). A dynamic directory containing `{suffix}` is reported as an error rather than cleared. Report removed counts and return `1` if any path fails.

```shell
uv run orionis clear:logs
```

<a id="command-clear-testing"></a>

## clear:testing

Remove cached test results.

Takes no arguments or command-specific options; automatic help remains available.

Recursively remove `.json` files beneath `storage_framework/cache/testing`. Test source files are retained and the runner is not started. Report the count and return `1` on deletion errors.

```shell
uv run orionis clear:testing
```

<a id="command-clear-views"></a>

## clear:views

Remove compiled view bytecode.

Takes no arguments or command-specific options; automatic help remains available.

Read `view.cache_path` and recursively remove files ending in `.cache` beneath it. Relative paths are resolved against the application root. If the setting is `None`, report disabled caching and return `0`; an invalid path type or deletion errors returns `1`. Source templates are retained.

```shell
uv run orionis clear:views
```

<a id="command-down"></a>

## down

Enable the HTTP maintenance state.

Takes no arguments or command-specific options; automatic help remains available.

Write `down` to `storage_framework/maintenance` using a temporary file and a `FileLock`-protected replacement. HTTP middleware reads this shared marker. The command does not stop HTTP processes or queue/scheduler workers. Return `0` on persistence or `1` on filesystem errors.

```shell
uv run orionis down
```

<a id="command-env"></a>

## env

Show the application environment.

Takes no arguments or command-specific options; automatic help remains available.

Read and print the `app.env` configuration value. It takes no environment name and does not edit `.env`.

```shell
uv run orionis env
```

<a id="command-key-generate"></a>

## key:generate

Generate and persist the application encryption key.

| Argument or option | Type and presence | Effective value when omitted | Purpose |
|---|---|---|---|
| `--force` | Flag, optional | `False` | Replace the existing APP_KEY without asking for confirmation. |

Read `app.cipher` (falling back to `AES_256_GCM`), generate a valid key and save it through `Env.set("APP_KEY", ...)`. An existing `APP_KEY` is preserved with status `0`; enable `--force` (default `False`) to replace it. Persistence failures return `1`. Replacement affects data encrypted with the previous key: consult the encryption guide before using `--force` on an existing application.

```shell
uv run orionis key:generate
```

To check the setter in an isolated process, use a temporary flag and leave the application key untouched.

```python
from orionis.environment import Env


def set_demo_flag():
    key = "DOCS_KEY_CHECK"
    if Env.get(key) is None:
        try:
            Env.set(key, True, "bool", only_os=True)
            return Env.get(key)
        finally:
            Env.unset(key, only_os=True)
    return None
```

<a id="command-list"></a>

## list

List Reactor's loaded command registry.

Takes no arguments or command-specific options; automatic help remains available.

Display signatures and descriptions for native commands, discovered application commands and route-defined commands. It takes no filters or command names as arguments. To inspect a signature's options, run that signature with `--help`.

```shell
uv run orionis list
```

<a id="command-optimize"></a>

## optimize

Validate project Python syntax.

Takes no arguments or command-specific options; automatic help remains available.

Walk project `.py` files and compile them in memory with `optimize=2`. It does not import modules, run tests, write bytecode or prewarm service caches. Virtual environments, `.git`, common caches, `node_modules`, `build`, `dist` and `*.egg-info` directories are excluded. Return `1` on reading, traversal or compilation errors and `0` when all sources validate.

```shell
uv run orionis optimize
```

<a id="command-optimize-clear"></a>

## optimize:clear

Remove compiled application artifacts.

Takes no arguments or command-specific options; automatic help remains available.

Remove `__pycache__` directories, `.pyc` / `.pyo` files, top-level `build`, `dist` and `*.egg-info`, and the `config`, `commands` and `routes` cache files beneath `app.compiledPath` (or `storage_framework/cache` when unset). Virtual environments and dependencies are excluded from bytecode traversal. To clear an application cache store, use `clear:cache` and optionally select it with `--store`. Cleanup groups are reported; return `1` if any removal fails, otherwise `0`. There is no `--dry-run` flag.

```shell
uv run orionis optimize:clear
```

<a id="command-packages"></a>

## packages

Install optional Orionis extras and dependency groups.

| Argument or option | Type and presence | Effective value when omitted | Purpose |
|---|---|---|---|
| `options` | str, optional | `[]` | Zero or more catalog names/numbers. Count: zero or more. |
| `--list` | Flag, optional | `False` | Display catalog without installing. |
| `--yes` / `-y` | Flag, optional | `False` | Bypass installation confirmation. |

`options` takes zero or more catalog names or numbers. It accepts unambiguous short names, `extra:NAME`, `group:NAME`, displayed indices and selections separated by spaces or commas. Enable `--list` (default `False`) to display the catalog without installing. `--yes` / `-y` (default `False`) bypasses confirmation. With no selection, an interactive terminal asks what to install (`0` cancels); without a terminal it explains that names are needed. A supplied selection in a noninteractive process requires `--yes`.

Manifest lookup tries bundled Orionis first, then the source/editable framework root, then the application. It reads `[project.optional-dependencies]`, `[dependency-groups]` (including group references, with cycle detection) and `[tool.orionis.packages]` descriptions. Requirements are deduplicated while preserving their markers.

Run `uv pip install --python <current interpreter> -- <requirements>` without a shell. `uv` must be on PATH; connectivity is needed when packages are unavailable locally. Only that environment changes: the manifest and lockfile are not rewritten. Return the installer's positive status, `1` when `uv` is missing/an error occurs, or `130` when interrupted. For reproducibility, declare required project dependencies and update the lockfile.

```shell
uv run orionis packages --list
```

<a id="command-route-list"></a>

## route:list

Inspect registered HTTP routes.

Takes no arguments or command-specific options; automatic help remains available.

Load routes through `RouteLoader` and display method, URI, name, action and compiled middleware, ordered by path. It has no `--path`, `--method` or JSON-format flags. An empty registry reports the problem and returns `1`; a populated registry returns `0`.

```shell
uv run orionis route:list
```

<a id="command-serve"></a>

## serve

Start the application's Granian development server. Explicit options override the values in this table.

| Argument or option | Type | Value when omitted | Purpose |
| --- | --- | --- | --- |
| `--interface` / `-i` | str | `rsgi` | Select `rsgi` or `asgi`. |
| `--host` | str | `APP_HOST`, then `app.host`, then `127.0.0.1` outside production or `0.0.0.0` in production | Bind address. |
| `--port` / `-p` | int | `APP_PORT`, then `app.port`, then `8000` | TCP port. |
| `--hot` | Flag | `False` | Start Vite with the application for hot module replacement (HMR). |
| `--vite-port` | int | `VITE_PORT` or a free port starting at `5173` with `--hot` | Choose a free port from 1 to 65535 for Vite. |
| `--log` | Flag | `False` | Enable Granian logs at level `info`. |
| `--no-reload` | Flag | `False` | Disable automatic worker reload. |
| `--debugger` | Flag | `False` | Run Python and the debugger in the same process. Requires local development with debugging enabled. |
| `--debug-port` | int | `5678` with `--debugger` | Select a free local debugger port from 1 to 65535. |
| `--debug-wait` | Flag | `False` | Wait for the editor to attach before starting HTTP. |
| `--export` | Flag | `False` | Print the resolved invocation without starting the server. |

Reload is enabled outside production unless you pass `--no-reload` or `--debugger`. It watches existing invalidation targets from compiled bootstrap; if unavailable, it watches the project root. Framework storage and log directories are excluded from reload. Paths containing spaces are passed as separate arguments and remain valid.

Windows uses one worker and the `auto` loop. Elsewhere development uses one worker; production uses the available CPU count and the `uvloop` loop. Without `--log`, the launcher disables server logging in development and uses level `error` in production. Static mounting takes the directory and URL from the `public` disk when its directory exists.

```shell
uv run orionis serve --help
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8001 --no-reload --export
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8001 --no-reload
```

The second command lets you inspect the invocation; the third keeps the server running. `--export` produces PowerShell syntax on Windows and POSIX shell syntax elsewhere. On Windows an attached debugger allows serving in-process when reload is disabled; the normal mode uses a separate worker. The launcher waits for shutdown before ending the console lifecycle. Stop the server with Ctrl+C.

To bind all interfaces, select `--host 0.0.0.0` and connect through the server's IP address or domain. The bind address and [HTTP CORS](/en/http/middleware#http-cors) are independent settings. `serve` targets development; see [deployment](/en/deployment) for production operation.

```python
def watch_backend(app):
    return app.compile(invalidation_paths=["app", "routes", "config"])
```

<a id="serve-debugger"></a>

### Pause a request in a controller

Add the [application information controller](/en/application#application-example) and its route. In the project's local `.env`, set `APP_ENV=development` and `APP_DEBUG=True`. Stop the existing server and run these commands from the project root.

```shell
uv add --dev debugpy
uv run orionis serve --host 127.0.0.1 --port 8000 --debugger --debug-wait
```

1. Set a breakpoint on the return statement in `AppInfoController.__call__`.
2. When the terminal displays `Waiting for debugger`, attach your editor's Python debugger to `127.0.0.1:5678` using DAP. Keep this port private. The editor can execute code inside the application.
3. Wait for the HTTP server panel, then open `http://127.0.0.1:8000/api/demo/application-info`. Inspect `self.app` while the browser waits. Resume execution to receive the controller's JSON.

Omit `--debug-wait` to serve immediately and attach later. To change the debugger port, use `--debug-port=5679` and update the editor. It must differ from the HTTP and Vite ports. Both options require `--debugger`, which cannot be combined with `--export`.

The CLI imports `bootstrap/app.py` before the wait. To debug that import, launch the `orionis.console.cli` module from your editor with arguments `serve --debugger` and the project interpreter. Both ASGI and RSGI support breakpoints. Restart after Python edits. With `--hot --debugger`, Vite keeps updating frontend modules.

### Start Vite and Orionis together

Use a trusted [Inertia](/en/inertia/rendering) or [Jinja](/en/views/vite) project with `APP_ENV=development` and `APP_DEBUG=True`. Stop any existing Vite server for the project. To reuse the same ports on each start, save these optional settings in the application’s `.env` and run the command from its root.

```dotenv
APP_HOST=127.0.0.1
APP_PORT=8001
VITE_PORT=5174
```

```shell
uv run orionis serve --hot
```

The **Orionis HTTP Server** panel shows the application URL and the actual Vite URL under **Vite HMR**. Open the application URL. With `--hot`, frontend edits and templates in `view.paths` leave the HTTP worker running. Changes to watched controllers and other backend files restart the worker. Use `app.compile(invalidation_paths=...)` to select the paths to watch. `--no-reload` disables worker restarts while Vite continues to handle HMR.

Open `http://127.0.0.1:8001/`. Vite serves the modules on port 5174. Each project can use its own address and ports with the same command. Restart `serve` after changing them.

- `--host`, `--port` and `--vite-port` override individual settings for one run. For example, `uv run orionis serve --hot --port=8080 --vite-port=5175` keeps `APP_HOST`.
- `serve` reads `VITE_PORT` only with `--hot`. The ports must differ. A busy fixed port prevents startup. Omit both `VITE_PORT` and `--vite-port` to search from 5173.
- `--vite-port` requires `--hot`. Production mode and `--export` are incompatible with `--hot`.
- Use the URL printed by Orionis. The managed Vite server allows `localhost` and `127.0.0.1` as aliases for each other on the selected HTTP port. Other loopback hosts require an exact match. Keep the same host throughout a session because cookies are scoped by host.

Press Ctrl+C to stop both servers. Run `uv run orionis serve` to use compiled assets. If you already manage Vite in another terminal, keep using that command without `--hot`.

<a id="command-test"></a>

## test

`tests` dispatches the native `test` runner when the application has no command registered as `tests`. A custom signature takes precedence; use `uv run orionis test` for this runner in that case. In the framework checkout both spellings run its public suite through an internal temporary application.

Run application tests.

| Argument or option | Type and presence | Effective value when omitted | Purpose |
|---|---|---|---|
| `--verbosity` / `-v` | int, optional | `testing.verbosity` | Result verbosity: 0, 1 or 2. |
| `--fail-fast` / `-f` | int, optional | `testing.fail_fast` | 1 stops at the first failure; 0 continues. |
| `--start-dir` / `-s` | str, optional | `testing.start_dir` | Discovery directory or explicit Python file. |
| `--file-pattern` | str, optional | `testing.file_pattern` | Test filename pattern. |
| `--method-pattern` | str, optional | `testing.method_pattern` | Test method-name pattern. |
| `--panel` | Flag, optional | `True` | Enable/disable result panels. |
| `--no-panel` | Flag, optional | `True` | Enable/disable result panels. |

Omitted selection options are resolved through `config/testing.py`: `verbosity` (`2` in the base configuration), `fail_fast` (`False`), `start_dir` (`tests`), `file_pattern` (`test_*.py`) and `method_pattern` (`test*`). `--verbosity` / `-v` accepts `0`, `1` or `2` and rejects other integers. `--fail-fast` / `-f` takes an integer rather than acting as a flag: use `1` to stop at the first failure or `0` to continue. `--start-dir` / `-s`, `--file-pattern` and `--method-pattern` are strings. `--panel` keeps panels enabled; `--no-panel` disables them without taking a value. Return `1` when no tests produce results or any result fails/errors; return `0` for nonempty results without failures/errors.

```shell
uv run orionis tests --start-dir tests --file-pattern "test_*.py" --method-pattern "test*" --verbosity 2 --fail-fast 0 --no-panel
```

An explicit Python file, such as `--start-dir tests/unit/test_price.py`, bypasses the filename glob. Relative paths resolve from the application root and must exist inside it. The method glob directly selects names, including `check*` when intentionally using that prefix. Discovery errors propagate; an empty suite is not a passing check. See [test discovery and reports](/en/testing/results-and-reference).

<a id="command-up"></a>

## up

Disable the HTTP maintenance state.

Takes no arguments or command-specific options; automatic help remains available.

Write `up` to the same shared maintenance marker; it neither removes the file nor restarts processes. It uses the same protected replacement as `down`, returning `0` / `1` according to the outcome.

```shell
uv run orionis up
```

<a id="command-vite-paths"></a>

## vite:paths

Print the resolved [Vite paths for Jinja](/en/views/vite) as JSON. The default Orionis plugin invokes this command when Vite starts or builds the client. It reports local paths, so keep its output private.

```shell
uv run orionis vite:paths --json
```

Omit `--json` for indented output. Both formats contain `root`, `publicPath`, `publicUrl`, `hotFile`, `buildDirectory` and `manifestFilename`. The command returns `0` after printing these values. It does not start Node.js or build assets.

See [Cache](/en/cache), [Views](/en/views), [Encryption](/en/cryptography/encryption) and [Testing](/en/testing) for related services. [Command caching](/en/console/command-cache) explains when Reactor's registry is rebuilt.
