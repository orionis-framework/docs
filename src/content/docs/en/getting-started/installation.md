---
title: "Installation and your first project"
description: "Create your first Orionis project with the official installer, run the sample tests and choose among the seven application stacks."
editUrl: true
lastUpdated: false
---

The official installer downloads the selected branch, prepares a project-local Python environment and generates its application key. Installer **1.2.0** can resolve a newer framework from the stack’s dependency range. To follow this manual on **Orionis 1.13.2**, start with the [pinned Blank project](#obtain-a-stack-manually).

## Prerequisites

- Install **[uv](https://docs.astral.sh/uv/getting-started/installation/)** and **[Git](https://git-scm.com/downloads)** and make them available on `PATH`. Git downloads the skeleton even when you skip initializing the new project's repository.
- The installer requires **Python 3.14 or newer**. Generated projects use **stable Python 3.14.x**. uv can obtain that interpreter if it is missing and your download policies allow it. You do not need to activate a virtual environment first.
- Use an interactive terminal for the wizard, or pass `--no-interaction` in scripts and CI.
- Choose a **new destination directory with an existing, writable parent**. An existing destination is rejected even when it is empty.
- Allow access to GitHub, the package index, and Python download servers when an interpreter download is needed.

Windows, macOS, and Linux are supported. On Windows, uv and Git must resolve to native executables. The skeletons do not require Node.js or a frontend build for their initial startup. Use your preferred editor; the installer does not launch one.

## Installation and execution

### Run with uvx

In a writable directory outside an existing uv workspace, run the installer from PyPI:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new blog
```

For your first project, accept **Blank**, **local** storage and **SQLite**. Confirm creation. You can skip Git initialization and database migrations for this example. When the installer finishes, check the project from its new directory:

```bash
cd blog
uv run --locked python -c "from orionis.metadata import VERSION; print(VERSION)"
uv run --locked python -X utf8 -B reactor test
```

The first command inside `blog` prints the installed framework version. The current Blank skeleton has two sample tests and both should pass. Continue to [your first endpoint](/en/getting-started/quick-start) to start the server and open `/up`.

The version in `--from` selects the installer. The skeleton declares the Orionis framework requirement in `pyproject.toml`, and `uv.lock` records the version resolved for this application. Commit both files. Keep `.env` private. If you prefer to manage the environment and dependencies yourself, follow the [manual installation](#obtain-a-stack-manually).

In CI, use `uvx --python 3.14 --from orionis-installer==1.2.0 orionis new blog --stack blank --no-interaction` in a fresh directory. Omit `blog` in interactive mode if you want the wizard to ask for a name.

To check the installer itself or see all creation options, run:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis --version
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new --help
```

The version command reports `orionis-installer 1.2.0`.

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

The framework also provides an executable named `orionis`. Check that `orionis --version` identifies **`orionis-installer`** before creating projects. The explicit `uvx --from orionis-installer` invocation avoids that ambiguity.

## Available stacks

All seven variants come from the [official skeleton repository](https://github.com/orionis-framework/skeleton). The installer downloads the exact branch shown below. **Blank** is the default.

| Stack | `--stack` | Starting point | Branch |
| --- | --- | --- | --- |
| **Full application** | `master` | Web authentication, dashboard and profile. Register your own endpoints in `routes/api.py`, or choose Slim API to start with a working JSON endpoint. | [master](https://github.com/orionis-framework/skeleton/tree/master) |
| **Blank** | `blank` | Foundation for building from scratch, with route files and application directories ready for your own code. No initial application tables or homepage. | [blank_1.x](https://github.com/orionis-framework/skeleton/tree/blank_1.x) |
| **Server-rendered web** | `ssr` | Jinja2 web application with a welcome page, authentication, dashboard, profile, and user model. | [ssr_1.x](https://github.com/orionis-framework/skeleton/tree/ssr_1.x) |
| **Slim API** | `slim_api` | HTTP API with a JSON controller and `/api/example` endpoint. | [slim_api_1.x](https://github.com/orionis-framework/skeleton/tree/slim_api_1.x) |
| **Slim MCP** | `slim_mcp` | HTTP MCP server at `/mcp`, including an `echo` tool, `docs://example/guide` resource, and `greeting` prompt. | [slim_mcp_1.x](https://github.com/orionis-framework/skeleton/tree/slim_mcp_1.x) |
| **Queue worker** | `slim_worker` | Background jobs, console commands, and scheduled tasks. Select a persistent queue to process jobs in a separate worker. | [slim_worker_1.x](https://github.com/orionis-framework/skeleton/tree/slim_worker_1.x) |
| **Realtime** | `slim_realtime` | WebSocket application with `/ws/echo` and the `/realtime/echo` hub. | [slim_realtime_1.x](https://github.com/orionis-framework/skeleton/tree/slim_realtime_1.x) |

Master and Blank register web, API, console, WebSocket, and AI route files. SSR registers web, API and console; Slim API registers API; Slim MCP registers AI; Slim Realtime registers WebSocket; Slim Worker registers console. Use `/up` to check the HTTP variants. Slim Worker is intended for command-line processes; framework routes such as `/up` can still appear in its route inventory.

The installer preserves the selected skeleton's configuration and resources. Installing all database or storage drivers does not change its routes or turn a slim variant into the full application.

## Installation process step by step

The wizard is in English. Use arrows or number keys to select an option, then Enter to accept it. Ctrl+C cancels. Supplied options skip their corresponding questions. The console adapts to narrow terminals and displays stages, states, and elapsed times. `--no-color` or the presence of `NO_COLOR` disables colors.

### 1. Check tools and Python

The installer checks uv and Git and locates stable Python 3.14.x. If necessary, it announces and attempts an interpreter download through uv. This can happen before you confirm project creation.

### 2. Define the application

The **Application** section asks for:

1. **Stack**, with Blank selected by default.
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

The installer downloads the selected branch, removes the skeleton's Git metadata, and prepares the application:

- Updates project metadata and selected Orionis extras while preserving the skeleton's framework requirement and dependency groups. If a dependency already uses the requested name, the installer appends `-app` to the distribution name until it is available. `APP_NAME` keeps the name you entered.
- Writes a private `.env` for the chosen application, database and storage settings. Keeps the complete `.env.reference` for later configuration.
- Configures ignore rules for secrets, the virtual environment, SQLite files, and runtime data; keeps `uv.lock` available for version control.
- Resolves dependencies in staging and places `uv.lock` in the project. In the final directory it runs `uv sync --locked` with the verified Python 3.14 interpreter to create the local `.venv`.
- Verifies Python, the framework, dependencies, lockfile, and effective configuration; generates `APP_KEY` if missing.

Creation does not start the server or worker. The application's environment is separate from the installer's environment.

### 6. Choose final operations

| Action | Default in the wizard | Effect |
| --- | --- | --- |
| Initialize Git | Yes | Runs `git init`; creates no commit or remote. |
| Prepare the database | No | Runs application migrations and framework storage commands required by the stack and services. **Does not run seeders.** |

An incomplete external database connection can be configured interactively before migrations. The installer asks for host, port, database or Oracle service, username, and a masked password. It does not provision a database server. Without interaction, missing connection details cause the requested migration operation to fail.

The final summary reports creation, Git, migrations, runtime versions, warnings, and commands appropriate to your stack. Open the generated folder in your preferred editor.

## Available parameters and options

### Argument and options for new

The following defaults apply with `--no-interaction`. Interactive mode requests omitted application and service settings.

| Argument or option | Purpose and accepted values | Default |
| --- | --- | --- |
| `NAME` | Application name and folder name when `--path` is omitted. | `orionis-app` |
| `--stack` | `master`, `blank`, `ssr`, `slim_api`, `slim_mcp`, `slim_worker`, `slim_realtime`; case-insensitive. | `blank` |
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
| `--verbose` | Show additional plan diagnostics. | Disabled |
| `--help` | Show creation help and exit. | Disabled |

Storage and database values are lowercase. A default driver cannot be `all`; without an aggregate selection, it must match the selected concrete driver.

### Global options

`--help` and `--version` at the command root show general help and installer identity. `--no-color` and `--verbose` work before or after `new`. `new --help` shows creation-specific options.

### Non-interactive examples

Run each example from a writable parent directory. Each command creates a separate project.

Create a JSON API and initialize Git:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new service --stack slim_api --no-interaction --git
```

Create an SSR application and prepare its application and authentication tables:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new portal --stack ssr --no-interaction --migrate
```

Request schema preparation for a worker project. The installer includes queue tables when the template selects `QUEUE_CONNECTION=database`:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new jobs --stack slim_worker --no-interaction --migrate
```

Create an MCP or realtime application:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new tools --stack slim_mcp --no-interaction
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new live --stack slim_realtime --no-interaction
```

Install every driver in the full application while keeping local storage and SQLite active:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new team --stack master --no-interaction --storage all --default-storage local --database all --default-database sqlite
```

Select external services and a custom destination:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new analytics --no-interaction --path "./Project with spaces" --description "Reporting service" --author-name "Jane Doe" --author-email jane@example.com --storage s3 --database redshift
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

The installer creates **`.env`** for the choices you made and keeps the official skeleton's complete **`.env.reference`** unchanged. Orionis reads `.env` at startup. To configure another feature later, find its variables in the reference and add the ones your application needs to `.env`. If an older skeleton supplies only `.env.example` or `env.example`, the installer preserves that example as `.env.reference`.

With local storage and SQLite, every official stack uses the following five settings. The example project is called `blog`.

| Variable | Value in the new project |
| --- | --- |
| `APP_NAME` | `blog`, the name you entered. |
| `APP_KEY` | A fresh key generated by the application for this installation. |
| `DB_CONNECTION` | `sqlite`. |
| `DB_DATABASE` | `database/database.sqlite`, relative to the project. |
| `FILESYSTEM_DISK` | `local`. |

**Blank, Full application (Master) and Slim MCP** also include `CORS_ALLOW_ORIGINS="list:[]"`. Their `config/mcp.py` defines a fallback origin for the MCP Inspector. The explicit empty list keeps the initial list of trusted browser origins for MCP empty. Add the exact origins of trusted clients when you enable browser access. [MCP origin configuration](/en/mcp/stdio-and-configuration#allowed-http-origins).

You can check the file from the project root without displaying the key.

```bash
uv run --locked python -c "from dotenv import dotenv_values; env = dotenv_values('.env'); print(sorted(env)); print(bool(env['APP_KEY']))"
```

For Blank, the output lists six names in alphabetical order, followed by `True`. With SSR, Slim API, Slim Worker or Slim Realtime, it lists the five names in the table. Keep `.env` private. Each installation gets its own `APP_KEY` even when the reference contains a sample key.

**External databases.** Choosing a server database adds `DB_HOST`, `DB_PORT` and `DB_USERNAME` alongside `DB_CONNECTION`. Set `DB_DATABASE` to the database name, or use `DB_SERVICE_NAME` for Oracle. The installer writes `DB_PASSWORD` when you supply a password during interactive migration setup. For a non-interactive installation, configure the connection before running migrations. [Database configuration](/en/database/configuration).

**Cloud storage.** Selecting a cloud disk installs the driver and sets `FILESYSTEM_DISK`. Supply the provider credentials through your deployment environment or add the relevant variables from `.env.reference` to your private `.env`. Installing all drivers still selects a single active disk and database. [Storage configuration](/en/storage/configuration).

**Other settings.** Options you omit use the defaults in the application's configuration. By default, a dispatched job runs in the calling process (`QUEUE_CONNECTION=sync`) and sessions live in the current process (`SESSION_DRIVER=memory`). To keep sessions across restarts, configure a [persistent session driver](/en/sessions/stores-and-concurrency).

Orionis preserves a name such as `123` as text by writing `APP_NAME="str:123"`. Connection values that would trigger dotenv interpolation may use `base64:` to preserve their literal text. Treat these values as secrets wherever they are stored. [Typed environment configuration](/en/environment/typed-configuration).

## First steps after installation

Run all application commands from the generated project's root. `APP_KEY` is already generated by the installer, and environment activation is not required when using `uv run`.

### Migrations and initial data

Accepting database preparation in the wizard or using `--migrate` runs **schema commands only**. It never invokes application seeders.

| Stack or enabled service | Preparation performed by the installer |
| --- | --- |
| Master or SSR | `migrate`, then `auth:migrate` |
| Blank, Slim API, Slim MCP, or Slim Worker | `migrate`; additional tables depend on the services selected below |
| Slim Realtime | Skipped unless application migrations or database-backed services are present |
| `CACHE_STORE=database` | Also `cache:migrate` |
| `QUEUE_CONNECTION=database` | Also `queue:migrate` |
| `TASKS_STORE=database` | Also `schedule:migrate` |
| `SESSION_DRIVER=database` | Also `session:migrate` |

Application migrations belong to your project. Orionis owns the definitions of its internal authentication, cache, queue, scheduler, and session tables. Their commands create those tables while preserving existing records; duplicate application migrations are unnecessary. See [internal storage commands](/en/database/commands#internal-storage-commands).

If you skipped preparation for Master or SSR, run:

```bash
uv run python -B reactor migrate
uv run python -B reactor auth:migrate
```

This creates application tables such as `users`, followed by the framework's roles, permissions, relationships, access-token, and password-recovery tables. It does not create an administrator account. For initial data, first review and adapt the application's seeders and example credentials, then request seeding explicitly:

```bash
uv run python -B reactor seed
```

Redshift does not support the framework's seeder execution; schema migration commands remain separate. Authentication email verification and recovery also require an appropriate [mail configuration](/en/mail).

### Start and check the application

For Master, SSR, Slim API, Slim MCP, or Slim Realtime:

```bash
uv run python -B reactor serve
```

The server defaults to [http://127.0.0.1:8000](http://127.0.0.1:8000). Check `/up`, then use your stack's entry point:

- **Master or SSR:** open `/`; prepare the tables before using authentication.
- **Slim API:** request `/api/example`.
- **Slim MCP:** open [Orionis Inspector](https://inspector.orionis-framework.com/) and connect to `http://127.0.0.1:8000/mcp`. Try the included tool, resource, and prompt. MCP requires protocol requests, not an ordinary browser visit to the endpoint; see [MCP servers and routes](/en/mcp/servers-and-routes).
- **Slim Realtime:** connect a WebSocket client to `ws://127.0.0.1:8000/ws/echo`, or use an Orionis realtime client with `/realtime/echo`. See [Realtime](/en/realtime).

For **Blank**, begin with `uv run python -B reactor list` and add your own routes. You can run `serve` and check `/up`, but no homepage is initially registered at `/`.

To try **Slim Worker** with its local SQLite database, edit the existing setting in the project's `.env`:

```dotenv
QUEUE_CONNECTION=database
```

Create the queue tables and check that a worker can connect and exit when the queue is empty:

```bash
uv run python -B reactor queue:migrate
uv run python -B reactor queue:work --stop-when-empty
```

On a fresh database the worker reports zero attempts. Run `uv run python -B reactor queue:work` to keep listening while another process [dispatches a job](/en/queues).

Run scheduled tasks in a separate terminal with `uv run python -B reactor schedule:work` when needed. These processes do not require starting `serve`.

Stop foreground processes with Ctrl+C. To change the HTTP server's address or port:

```bash
uv run python -B reactor serve --host 127.0.0.1 --port 8001
```

See the [`serve` options](/en/console/built-in-application#command-serve) for other bind addresses, and [Application lifecycle](/en/application/lifecycle) to understand startup.

## Obtain a stack manually

From a writable parent directory, clone the Blank stack into a new folder and select the revision used with this edition. Its bootstrap already registers `routes/web.py` and the health endpoint.

```shell
git clone --single-branch --branch blank_1.x https://github.com/orionis-framework/skeleton.git blog
cd blog
git switch -c blog-app ce85880200c99768451c79b4e4c886ac345cffed
```

Create `.env` next to `reactor` with these two lines. The first names the application. The second keeps the initial list of trusted browser origins for MCP empty. SQLite and local storage use the stack’s defaults. Use `.env.reference` when you need additional settings.

```dotenv
APP_NAME=blog
CORS_ALLOW_ORIGINS="list:[]"
```

Install the release in the project environment, generate the application's key and run the two sample tests:

```bash
uv add --refresh-package orionis --python 3.14 "orionis==1.13.2"
uv run python -B reactor key:generate
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
uv run --locked python -X utf8 -B reactor test
```

Bootstrap can generate `APP_KEY` before `key:generate` runs. A message that the key is already set means you can continue. Expect `1.13.2` and two passing tests. Keep `pyproject.toml` and `uv.lock` in version control. Keep `.env` private. Continue to [your first HTTP endpoint](/en/getting-started/quick-start). The Blank example uses local services and needs no migrations.

For a different stack, select a revision compatible with your target framework from the [stack table](#available-stacks), preserve any driver extras when pinning the package (for example, `orionis[pgsql]==1.13.2`), and [prepare its tables](#migrations-and-initial-data) if needed. A manual clone retains the skeleton's Git history and remote. A branch ZIP from GitHub contains the same files without Git metadata.

## Considerations and recovery

- **Existing destination:** choose a new path or continue in the existing project. The installer does not overwrite directories. It also rejects path redirections, traversal, and inherited uv workspaces.
- **Older installer:** check `--version` and use `uvx --refresh` or `uv tool upgrade orionis-installer` if new stack values are unavailable.
- **Python downloads disabled:** stable Python 3.14.x must already be available when your uv policy prevents downloads. Offline uv mode does not supply the GitHub skeleton.
- **Service credentials:** edit `.env`; installation does not indiscriminately inherit database or cloud settings from the calling process. A custom nonempty `UV_CONFIG_FILE` is rejected; supported uv index, network, and certificate settings are retained.
- **Temporary Windows file locks:** environment writes and project placement retry transient access and sharing violations. Persistent I/O errors still stop the operation; inspect the reported path and permissions before retrying.
- **Creation failure:** before the destination is populated, owned temporary files are cleaned up. After placement, the project is preserved for recovery. Git or migration failures also preserve the application.
- **Migration failure:** inspect the connection and database state before retrying. The installer does not run an automatic rollback or `migrate:fresh`.

To recover a preserved project after resolving its reported problem, run inside its folder:

```bash
uv sync --python 3.14
uv run --locked python -B reactor key:generate
```

Key generation preserves an existing key. Do not force key replacement as a recovery step. Then prepare pending tables and start the appropriate application process. See [configuration](/en/application/configuration) and [bootstrap caching](/en/application/paths-and-caching) for configuration issues.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Requested operations completed or were skipped, or creation confirmation was declined. Configuration warnings may still need attention. |
| `1` | Critical download, file, or dependency installation failure. |
| `2` | Invalid arguments, missing prerequisites, or incompatible configuration. |
| `3` | Project created, but a requested Git or migration operation failed. |
| `130` | Cancellation or end of interactive input. |
