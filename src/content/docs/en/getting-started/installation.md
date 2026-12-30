---
title: "Installation and your first project"
description: "Choose an Orionis template, configure services with the installer, run migrations and verify your first project."
editUrl: true
lastUpdated: false
---

The official **`orionis-installer`** creates a project with its own Python environment, dependencies, configuration and application key. Start in a parent folder with [uv](https://docs.astral.sh/uv/getting-started/installation/) and [Git](https://git-scm.com/downloads) on your `PATH`. If you already have a project, go to [your first endpoint](/en/getting-started/quick-start).

## Create a JSON API

The following example selects Slim API, local storage and SQLite. Leave `shop` available as a new directory. The last command starts your local server.

```bash
uvx --python 3.14 --from orionis-installer orionis new shop --stack slim_api --no-interaction
cd shop
uv run orionis serve
```

Open `http://127.0.0.1:8000/api/example` or use the address printed by the server. Expect HTTP `200` and this JSON response.

```json
{"message": "Orionis API is working", "status": "healthy"}
```

Try `/up` for health and `/docs` for the Slim API interactive reference. Press Ctrl+C to stop the server. Continue with [a controller, a service and a test](/en/getting-started/quick-start).

## Choose your own template

For a different project, return to the parent folder and launch the interactive wizard. You can choose from ten templates, including [Inertia with Vue, React or Svelte](#inertia-starter).

```bash
uvx --python 3.14 --from orionis-installer orionis new
```

To create a server-rendered application with SQLite tables in one step, use this alternative.

```bash
uvx --python 3.14 --from orionis-installer orionis new portal --stack ssr --no-interaction --migrate
```

Inside the generated folder, `uv run orionis reactor` opens the [command explorer](/en/console/reactor), and `uv run orionis list` prints the command list. The compatibility launcher `uv run python reactor list` invokes the same dispatcher. Keep `uv.lock` in version control. To inspect the resolved framework version, run the following command from the project root.

```bash
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

## Prerequisites

- Install **[uv](https://docs.astral.sh/uv/getting-started/installation/)** and **[Git](https://git-scm.com/downloads)** and make them available on `PATH`. Git downloads the skeleton even when you skip initializing the new project's repository.
- The installer requires **Python 3.14 or newer**. Generated projects use **stable Python 3.14.x**. uv can obtain that interpreter if it is missing and your download policies allow it. You do not need to activate a virtual environment first.
- Use an interactive terminal for the wizard, or pass `--no-interaction` in scripts and CI.
- Choose a **new destination directory with an existing, writable parent**. An existing destination is rejected even when it is empty.
- Allow access to GitHub, the package index, and Python download servers when an interpreter download is needed.

Windows, macOS, and Linux are supported. On Windows, uv and Git must resolve to native executables. For the Inertia client, use Node.js 24 with npm. The templates require Node.js 22.12 or later. Use your preferred editor; the installer does not launch one.

## Installation and execution

### Run with uvx

The explicit invocation identifies the package providing the command.

```bash
uvx --python 3.14 --from orionis-installer orionis new
uvx --python 3.14 --from orionis-installer orionis new blog
```

Without a name, the wizard asks for one and suggests `orionis-app`. With `new blog`, the default destination is `blog` inside the current directory. To choose another location, supply `--path` with the final project path.

Check the command's identity and available options:

```bash
uvx --python 3.14 --from orionis-installer orionis --version
uvx --python 3.14 --from orionis-installer orionis --help
uvx --python 3.14 --from orionis-installer orionis new --help
```

If uv has cached an older installer, refresh it before creating another project:

```bash
uvx --refresh --python 3.14 --from orionis-installer orionis --version
```

Branches may change. Retain the generated project and its lockfile for reproducibility. See [uv’s tool guide](https://docs.astral.sh/uv/guides/tools/).

### Install as a uv tool

To make the installer available as a persistent terminal command:

```bash
uv tool install --python 3.14 orionis-installer
orionis --version
orionis new blog
```

Update an existing tool installation with:

```bash
uv tool upgrade orionis-installer
```

If the shell cannot find the command, run `uv tool update-shell` and reopen the terminal. Check that `orionis --version` identifies **`orionis-installer`** before creating projects. The framework also provides an executable named `orionis`. The explicit `uvx --from orionis-installer` invocation selects the installer, and `uv run orionis ...` selects the CLI in the application's environment.

## Available stacks

The variants come from the [official skeleton repository](https://github.com/orionis-framework/skeleton). The installer downloads the exact branch shown below. **Blank** is the default.

| Stack | Arguments after `--stack` | Starting point | Branch |
| --- | --- | --- | --- |
| **Full application** | `master` | Full reference application with web authentication and extension points for API, console commands, WebSocket and MCP. | [master](https://github.com/orionis-framework/skeleton/tree/master) |
| **Blank** | `blank` | Foundation for building from scratch, with route files and application directories ready for your own code. No initial application tables or homepage. | [blank_1.x](https://github.com/orionis-framework/skeleton/tree/blank_1.x) |
| **Server-rendered web** | `ssr` | Jinja2 web application with a welcome page, authentication, dashboard, profile, and user model. | [ssr_1.x](https://github.com/orionis-framework/skeleton/tree/ssr_1.x) |
| **Slim API** | `slim_api` | HTTP API with a JSON controller and `/api/example` endpoint. | [slim_api_1.x](https://github.com/orionis-framework/skeleton/tree/slim_api_1.x) |
| **Slim MCP** | `slim_mcp` | MCP over HTTP (`/mcp`) and STDIO (`example`), with an `echo` tool, a `docs://example/guide` resource and a `greeting` prompt. | [slim_mcp_1.x](https://github.com/orionis-framework/skeleton/tree/slim_mcp_1.x) |
| **Queue worker** | `slim_worker` | Background jobs, console commands, and scheduled tasks; its queue uses database storage by default. | [slim_worker_1.x](https://github.com/orionis-framework/skeleton/tree/slim_worker_1.x) |
| **Realtime** | `slim_realtime` | WebSocket application with `/ws/echo` and the `/realtime/echo` hub. | [slim_realtime_1.x](https://github.com/orionis-framework/skeleton/tree/slim_realtime_1.x) |
| **Inertia · Vue** | `inertia --frontend vue` | `resources/js/app.ts` | [inertia_1.x](https://github.com/orionis-framework/skeleton/tree/inertia_1.x) |
| **Inertia · React** | `inertia --frontend react` | `resources/js/app.tsx` | [inertia_react_1.x](https://github.com/orionis-framework/skeleton/tree/inertia_react_1.x) |
| **Inertia · Svelte** | `inertia --frontend svelte` | `resources/js/app.ts` | [inertia_svelte_1.x](https://github.com/orionis-framework/skeleton/tree/inertia_svelte_1.x) |

Check `bootstrap/app.py` for the route files your template loads. Master and Blank register web, API, console, WebSocket and AI routes. Inertia adds `inertia="routes/pages.py"` to these contexts. SSR registers web, API and console. Slim API registers API, Slim MCP registers AI and Slim Realtime registers WebSocket. Server templates expose `/up`. Slim Worker registers its scheduler without a route file and runs through the CLI.

The installer preserves the selected skeleton's configuration and resources. Installing all database or storage drivers does not change its routes or turn a slim variant into the full application.

<a id="inertia-starter"></a>
<a id="start-an-inertia-project"></a>

### Use Inertia with Vue, React or Svelte

Choose one command from your projects folder. The installer selects the appropriate branch, configures SQLite and prepares the application and authentication tables. Without `--frontend`, the wizard asks for an adapter and unattended mode picks Vue.

```bash
uvx --python 3.14 --from orionis-installer orionis new vue-app --stack inertia --frontend vue --migrate --no-interaction
uvx --python 3.14 --from orionis-installer orionis new react-app --stack inertia --frontend react --migrate --no-interaction
uvx --python 3.14 --from orionis-installer orionis new svelte-app --stack inertia --frontend svelte --migrate --no-interaction
```

The installer checks the frontend files and npm lockfile without running npm scripts. It combines the template’s framework requirement with `orionis>=1.24.0,<2.0`. Each template already includes pages, a Vite configuration and a TypeScript entry defined in `config/inertia.py`.

In the generated project, install the latest Orionis Vite plugin and the remaining dependencies, check the client, then start both servers. Replace `react-app` with your chosen directory.

```bash
cd react-app
npm install --include=dev --save-dev @orionis-framework/vite-plugin@latest
npm run check
uv run orionis serve --hot
```

Open the **Orionis URL** printed in the terminal and try `/sign-up`. Development verification emails are written under `storage/mail/`. Press Ctrl+C to stop both Orionis and Vite. Keep the updated `package.json` and `package-lock.json` together. For an existing client, see [Inertia rendering](/en/inertia/rendering).

## Installation process step by step

<a id="1-check-tools-and-python"></a>

### 1. Open the wizard

The full-screen wizard uses English. Supplying a value on the command line skips its question. Use `--no-interaction` if standard input or output is not a terminal.

| Key | Action |
| --- | --- |
| ↑ / ↓ or a number | Preview a template, adapter or driver. Press Enter to select it. |
| Enter | Accept the suggestion or edited value. Start typing to replace a suggestion. |
| Esc | Return to a previous answer before creation. |
| Page Up / Page Down | Scroll through a long plan or result. |
| Ctrl+C | Cancel the operation. |

### 2. Define the application

The **Application** section asks for:

1. **Stack**, with Blank selected by default. Inertia also asks for the frontend adapter.
2. **Name**, defaulting to `orionis-app` unless supplied after `new`.
3. **Description**, defaulting to `A modern application built with Orionis Framework.`
4. Optional **author name** and **email**.

Names accept 1–100 ASCII letters, digits, dots, hyphens, and underscores, starting and ending with a letter or digit. Traversal sequences, path separators, and reserved Windows names are rejected. Descriptions and author names support Unicode; email is validated when supplied.

Use `--path` to choose another destination. It specifies the final project folder, not its parent; the wizard does not ask for this path separately.

### 3. Select services

Choose storage first: **local**, **S3**, **Azure Blob Storage**, **Google Cloud Storage**, or **all** drivers. Then choose **SQLite**, **MySQL**, **PostgreSQL**, **Oracle**, **SQL Server**, **Redshift**, or **all** database drivers.

With `all`, the wizard also asks for one active disk or connection. The defaults are `local` and `sqlite`. Installing all drivers does not activate all providers simultaneously. The active services become `FILESYSTEM_DISK` and `DB_CONNECTION` in `.env`.

### 4. Review and confirm

Review the name, destination, metadata, stack, repository, branch, Python target, active services, and extras. Confirmation defaults to **Yes**. Declining exits without downloading the skeleton or creating the project.

### 5. Download, configure, and verify

After confirmation, the installer checks uv and Git and looks for stable Python 3.14.x. If necessary, it attempts to download the interpreter through uv. The console displays **Source**, **Configuration**, **Dependencies**, and **Verification** stages, with their states and elapsed times. During these stages, the installer performs the following operations.

1. Downloads the selected branch into a temporary directory next to the destination, verifies the source and remote revision, rejects submodules and preconfigured runtime files, and removes the copy's `.git` directory.
2. Updates project metadata and selected Orionis extras while preserving the skeleton's framework requirement, application version, and dependency groups. Writes `.python-version` for Python 3.14 and sets `tool.uv.package = false`. If a dependency already owns the selected distribution name, appends `-app` until the identity is available. `APP_NAME` keeps the chosen application name.
3. Creates a minimal `.env` with the application identity and selected services, and keeps `.env.reference` available. Configures ignore rules for secrets and runtime files, keeping `uv.lock` available for version control.
4. Resolves dependencies in staging with `uv lock`, places the project at its final destination, and runs `uv sync --locked` with the verified Python 3.14 interpreter. Creates `.venv` at that final location.
5. Verifies Python, Orionis, dependencies, lockfile, and effective drivers. Generates `APP_KEY` with the framework when missing and preserves an existing key.

Creation leaves server startup to you. The initial screen uses local installer information. The Orionis version is displayed after installation and verification.

### 6. Choose final operations

| Action | Default in the wizard | Effect |
| --- | --- | --- |
| Initialize Git | Yes | Runs `git init`; creates no commit or remote. |
| Prepare the database | No | Runs application migrations and framework storage commands required by the stack and services. **Does not run seeders.** |

An incomplete external database connection can be configured interactively before migrations. The installer asks for host, port, database or Oracle service, username, and a masked password. This additional configuration defaults to **No**. Without interaction, missing connection details cause the requested migration operation to fail.

The final summary reports creation, Git, migrations, runtime versions, warnings, and commands appropriate to your stack. Press Enter on the result screen to return to the shell with the next commands visible. Open the generated folder in your preferred editor.

## Available parameters and options

### Argument and options for new

The following defaults apply with `--no-interaction`. Interactive mode requests omitted application and service settings.

| Argument or option | Purpose and accepted values | Default |
| --- | --- | --- |
| `NAME` | Application name and folder name when `--path` is omitted. | `orionis-app` |
| `--stack` | `master`, `blank`, `ssr`, `slim_api`, `slim_mcp`, `slim_worker`, `slim_realtime`, `inertia`. Case-insensitive. | `blank` |
| `--frontend` | `vue`, `react` or `svelte`. Case-insensitive, only valid with `--stack inertia`. | `vue` for Inertia |
| `--path` | Final destination; parent must exist. Quote paths containing spaces. | Current directory plus `NAME` |
| `--description` | Project description. | `A modern application built with Orionis Framework.` |
| `--author-name` | Optional author name. | Omitted |
| `--author-email` | Optional valid email. | Omitted |
| `--storage` | `local`, `s3`, `azure`, `gcs`, `all`. | `local` |
| `--default-storage` | Active disk with `all`: `local`, `s3`, `azure`, `gcs`. | `local` with `all`; otherwise the selected disk |
| `--database` | `sqlite`, `mysql`, `pgsql`, `oracle`, `sqlserver`, `redshift`, `all`. | `sqlite` |
| `--default-database` | Active connection with `all`: any concrete database value above. | `sqlite` with `all`; otherwise the selected connection |
| `--git` / `--no-git` | Initialize or skip Git. | Skipped without interaction; prompted with Yes otherwise |
| `--migrate` / `--no-migrate` | Prepare required tables or skip preparation. No automatic seeders. | Skipped without interaction; prompted with No otherwise |
| `--no-interaction` | Skip prompts and creation confirmation. | Disabled |
| `--no-color` | Disable colors; also respects `NO_COLOR`, including an empty value. | Disabled |
| `--verbose` | Show additional plan diagnostics using sanitized messages. | Disabled |
| `--help` | Show creation help and exit. | Disabled |

Storage and database values are lowercase. A default driver cannot be `all`; without an aggregate selection, it must match the selected concrete driver.

### Command syntax

```text
orionis [GLOBAL_OPTIONS] new [OPTIONS] [NAME]
```

`new` is the installer’s project creation command. The positional name, application options and service options are optional. Run the command outside your application's virtual environment. For a one-off invocation, replace `orionis` with `uvx --python 3.14 --from orionis-installer orionis`.

### Global options

`--help` and `--version` at the command root show general help and installer identity. `--no-color` and `--verbose` work before or after `new`. `new --help` shows creation-specific options.

### Non-interactive examples

Create a JSON API and initialize Git:

```bash
uvx --python 3.14 --from orionis-installer orionis new service --stack slim_api --no-interaction --git
```

Create a worker with its database queue tables:

```bash
uvx --python 3.14 --from orionis-installer orionis new jobs --stack slim_worker --no-interaction --migrate
```

Create an MCP or realtime application:

```bash
uvx --python 3.14 --from orionis-installer orionis new tools --stack slim_mcp --no-interaction
uvx --python 3.14 --from orionis-installer orionis new live --stack slim_realtime --no-interaction
```

Install every driver in the full application while keeping local storage and SQLite active:

```bash
uvx --python 3.14 --from orionis-installer orionis new team --stack master --no-interaction --storage all --default-storage local --database all --default-database sqlite
```

Select external services and a custom destination:

```bash
uvx --python 3.14 --from orionis-installer orionis new analytics --no-interaction --path "./Project with spaces" --description "Reporting service" --author-name "Jane Doe" --author-email jane@example.com --storage s3 --database redshift
```

The last command installs the drivers; configure the external services before using them. Non-interactive mode never requests credentials. Git and migrations are skipped unless their positive flags are supplied.

### Installed drivers and extras

| Selection | Extra added to the Orionis dependency |
| --- | --- |
| Local storage or SQLite | None |
| `s3`, `azure`, or `gcs` | The extra with the same name |
| Storage `all` | `storage` |
| `mysql`, `pgsql`, `oracle`, `sqlserver`, or `redshift` | The extra with the same name |
| Database `all` | `database` |

Existing extras are preserved and duplicates removed. S3 plus Redshift adds `redshift,s3`; both `all` selections add `database,storage`. Factory support belongs to the framework's core dependencies, so no `factories` extra is added. SQL Server also requires its system ODBC driver.

## Generated environment

The installer creates a minimal **`.env`** containing `APP_NAME`, `APP_KEY`, `DB_CONNECTION`, the database destination, and `FILESYSTEM_DISK`. It groups variables by service, separating blocks with a blank line. External database selections add host, port, and username fields that you must complete before connecting.

Current skeletons ship **`.env.reference`** with the complete set of available settings. The installer preserves it. It also accepts the legacy names `.env.example` and `env.example`, which it removes after generating `.env`.

Generated values for a local application include the following settings.

```dotenv
APP_NAME="blog"

DB_CONNECTION="sqlite"
DB_DATABASE="database/database.sqlite"

FILESYSTEM_DISK="local"
```

The file also contains an `APP_KEY` generated for that project. Blank, Master, Inertia and Slim MCP receive `CORS_ALLOW_ORIGINS="list:[]"`, requiring explicit authorization for browser origins accessing MCP. Other settings use the skeleton and framework defaults until you add them to `.env`.

`APP_NAME` remains readable text. Names that Orionis could interpret as a number, boolean, or null use `str:` to retain their string type, for example `APP_NAME="str:123"`. Quoted values use double quotes by default, or single quotes when they avoid escaping embedded double quotes. Unquoted typed values retain their representation.

Literal connection values may use `base64:` to preserve special characters during dotenv interpolation. This encoding does not encrypt credentials. `.env` contains local secrets and is excluded from Git.

The installer generates `APP_KEY` with the application's Python and preserves an existing key. SQLite uses a persistent local path. The installer prepares its parent directory, and the database file is created when used. For cloud providers and external databases, complete the corresponding settings in `.env` using `.env.reference` and the [storage](/en/storage/configuration) and [database](/en/database/configuration) guides.

Cache, queue, session, and mail defaults come from the chosen skeleton and framework configuration. Slim Worker uses a database queue. Master, SSR and Inertia use a synchronous queue. Master and SSR keep sessions in memory. Inertia stores sessions in files by default (`SESSION_DRIVER=file`). The installer verifies effective drivers, including those inherited from the framework when an application configuration file is absent.

### Obtain a stack manually

You can clone a branch from the [stack table](#available-stacks). For example, to obtain SSR:

```bash
git clone --branch ssr_1.x --single-branch https://github.com/orionis-framework/skeleton.git portal
cd portal
```

For a ZIP download, open the branch and choose **Code → Download ZIP**. A manual clone retains the skeleton's Git history and remote; a ZIP does not include them.

For a fresh manual checkout, copy the environment reference to create `.env`.

```bash
# macOS / Linux
cp .env.reference .env
```

```powershell
# Windows PowerShell
Copy-Item .env.reference .env
```

Review `.env`, project metadata, and any extra drivers needed in `pyproject.toml`, then run:

```bash
uv sync --python 3.14
uv run orionis key:generate
```

For SQLite, ensure the parent directory of the configured database exists before migrating. For the usual `database/database.sqlite` path, run the following command.

```bash
uv run python -c "from pathlib import Path; Path('database').mkdir(exist_ok=True)"
```

Continue with the migrations and startup appropriate to your variant. Manual setup retains the skeleton files, including its environment reference. A clone also retains its remote and history. It requires performing the installer's configuration and verification steps yourself.

## First steps after installation

Run all application commands from the generated project's root, containing `pyproject.toml` and `bootstrap/`. The installer has already generated `APP_KEY`. Check the environment and run the skeleton's tests before starting development.

```bash
uv run --locked python --version
uv run orionis list
uv run orionis tests
```

### Migrations and initial data

The installer prepares tables when you accept this action or supply `--migrate`. It first runs `uv run orionis migrate` for application migrations, followed by the required internal commands.

| Stack or enabled service | Additional command |
| --- | --- |
| Master, SSR or Inertia, for authentication tables | `auth:migrate` |
| `CACHE_STORE=database` | `cache:migrate` |
| `QUEUE_CONNECTION=database`, including Slim Worker's initial setting | `queue:migrate` |
| `TASKS_STORE=database` | `schedule:migrate` |
| `SESSION_DRIVER=database` | `session:migrate` |

Slim Realtime skips preparation when it has neither an application migration directory nor SQL-backed services. Internal commands create tables from the framework's definitions while preserving existing records.

If you skipped preparation for Master, SSR or Inertia, run:

```bash
uv run orionis migrate
uv run orionis auth:migrate
```

For Slim Worker, its initial queue storage requires these commands.

```bash
uv run orionis migrate
uv run orionis queue:migrate
```

**The installer runs schema commands and leaves seeder execution to you.** For initial data, first review and adapt the application's seeders and example credentials, then request seeding explicitly. An administrator account requires the corresponding application data.

```bash
uv run orionis seed
```

An external database requires a complete, accessible connection. Redshift supports compatible schema migrations. Framework authentication tables, tracked seeders, and database-backed cache, sessions, queues, and scheduler storage require enforced constraints that Redshift does not provide. Review [dialect support](/en/database/dialects-and-production) before selecting it for these services. See [Migrations](/en/database/migrations) and [Seeders](/en/database/seeders) for their contracts. Account flows that send messages also require [Mail](/en/mail).

### Start and check the application

For Master, SSR, Slim API, Slim MCP, or Slim Realtime:

```bash
uv run orionis serve
```

The server defaults to [http://127.0.0.1:8000](http://127.0.0.1:8000). Check `/up`, then use your stack's entry point:

| Stack | First use |
| --- | --- |
| Master or SSR | Open `/`. Prepare the tables before using authentication. |
| Slim API | Request `/api/example` to try the JSON endpoint. |
| Slim MCP | Connect an MCP client to `http://127.0.0.1:8000/mcp`. Includes a tool, resource, and prompt. |
| Slim Realtime | Connect a WebSocket client to `ws://127.0.0.1:8000/ws/echo`, or use the `/realtime/echo` hub. |

To use the Inspector with Slim MCP, authorize its origin in `.env` and restart the server.

```dotenv
CORS_ALLOW_ORIGINS="list:['https://inspector.orionis-framework.com']"
```

Connect [Orionis Inspector](https://inspector.orionis-framework.com/) to the MCP endpoint. See [MCP servers](/en/mcp) for clients and protocol options.

For **Blank**, begin by listing commands and adding your own routes.

```bash
uv run orionis list
```

You can also run `uv run orionis serve` in Blank and check `/up`. Register your own page at `/`.

For **Slim Worker**, prepare the queue if you skipped `--migrate`, then run the worker:

```bash
uv run orionis queue:work
```

Run scheduled tasks in a separate terminal when needed.

```bash
uv run orionis schedule:work
```

These processes run independently of `serve`. See [Queues](/en/queues) and [Scheduler](/en/console/task-scheduling) for configuration.

Stop foreground processes with Ctrl+C. To change the HTTP server's address or port:

```bash
uv run orionis serve --host 127.0.0.1 --port 8001
```

Continue with the [`serve` options](/en/console/built-in-application#command-serve), [Create and start an application](/en/getting-started/quick-start), and [Application lifecycle](/en/application/lifecycle).

## Considerations and recovery

- **Existing destination:** choose a new path or continue in the existing project. The installer rejects existing destinations, symbolic links, junctions, paths containing `..`, and inherited uv workspaces. It provides no `--force` option.
- **Older installer:** check `--version` and use `uvx --refresh` or `uv tool upgrade orionis-installer` if new stack values are unavailable.
- **Python downloads disabled:** stable Python 3.14.x must already be available when your uv policy prevents downloads. Offline uv mode does not supply the GitHub skeleton.
- **Service credentials:** edit `.env`; installation does not indiscriminately inherit database or cloud settings from the calling process. A custom nonempty `UV_CONFIG_FILE` is rejected; supported uv index, network, and certificate settings are retained.
- **Temporary Windows file locks:** environment writes and project placement retry transient access and sharing violations up to five times. Persistent I/O errors stop the operation. Inspect the reported path and permissions before retrying.
- **Creation failure:** before the destination is populated, owned temporary files are cleaned up. After placement, the project is preserved for recovery. Git or migration failures also preserve the application.
- **Migration failure:** inspect the connection and database state before retrying. The installer does not run an automatic rollback or `migrate:fresh`.

To recover a preserved project after resolving its reported problem, run inside its folder:

```bash
uv sync --python 3.14
uv run orionis key:generate
```

Key generation preserves an existing key. Do not force key replacement as a recovery step. Then prepare pending tables and start the appropriate application process. See [configuration](/en/application/configuration) and [bootstrap caching](/en/application/paths-and-caching) for configuration issues.

### Windows terminals

If redirected terminal output reports a `charmap` encoding error while starting the application, enable UTF-8 in that PowerShell session and rerun the command.

```powershell
$env:PYTHONUTF8 = "1"
```

### Frequently asked questions

**Why does `orionis new` fail inside a project?** The application and installer share an executable name. Move to the parent directory and use the explicit `uvx --from orionis-installer` command. Use `uv run orionis` inside the app.

**Why is `--frontend` rejected?** Check `orionis new --help` and pass `--stack inertia` with a single adapter. For other templates, omit `--frontend`.

**Can I repeat `new` in the same directory?** The installer reserves the destination during creation and rejects an existing target. Resume a preserved project from its folder, or choose a new path for a second app.

**Why does the Inertia page have no assets?** Check Node.js, install the project packages and run `npm run check`. In development, run `uv run orionis serve --hot` and open Orionis's address. For a production build, see [Inertia](/en/inertia).

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Requested operations completed or were skipped, or creation confirmation was declined. Configuration warnings may still need attention. |
| `1` | Critical download, file, or dependency installation failure. |
| `2` | Invalid arguments, missing prerequisites, or incompatible configuration. |
| `3` | Project created, but a requested Git or migration operation failed. |
| `130` | Cancellation or end of interactive input. |
