---
title: "Drivers and dependencies"
description: "SQLite, MySQL, PostgreSQL, Oracle, SQL Server and Redshift: actual drivers, installation and configuration."
editUrl: true
lastUpdated: false
---

The following configuration blocks are references for deliberately adapting your application's options. Merge only the required fields into its existing factories; retain other connections, disks, credentials and the current default. Do not replace an entire configuration file or switch a shared backend just to run an exercise.

Orionis recognizes exactly six driver identifiers. Python extras install connectors, not a server or database. SQLite is included in core dependencies. Connector requirements come from the framework manifest. Keep the application’s installed version and dependency lockfile.

| Orionis driver | Query path | Extra packages |
|---|---|---|
| `sqlite` | `sqlite+aiosqlite` | Core `aiosqlite`; `sqlite3` for sync consumers. |
| `mysql` | `mysql+aiomysql` | `aiomysql` and `pymysql`. |
| `pgsql` | `postgresql+asyncpg` | `asyncpg` and `psycopg2-binary`. |
| `oracle` | `oracle+oracledb_async` (Thin), `oracle+oracledb` (Thick) | `oracledb`. |
| `sqlserver` | `mssql+aioodbc` | `aioodbc` and `pyodbc`. |
| `redshift` | `redshift+redshift_connector` | `redshift-connector`, `sqlalchemy-redshift` and `soupsieve>=4.1.6`. Both `redshift` and `database` extras include all three packages. |

Sync drivers serve consumers requiring a blocking engine, such as the persistent scheduler store. Redshift uses the official blocking connector through a reserved worker per checkout; it does not connect through `asyncpg`.

## Install optional connectors

**Conditional installation reference.** Retain current dependencies. Install a connector only when the project needs that engine and its required extra is absent; do not change the framework version or lockfile merely to run these guides’ queries.

```bash
uv run orionis packages
uv run orionis packages
```

The command loads `project.optional-dependencies` extras and `dependency-groups` groups from Orionis' manifest, preferring the bundled package manifest, then framework source and finally the application manifest. It displays the catalog, target interpreter and each option's purpose.

In an interactive terminal select names or numbers, separated by spaces or commas; `0` cancels. Duplicate selections and requirements are removed in order. It then asks for confirmation, defaulting to no.

### packages options

```text
packages [options ...] [--list] [--yes | -y]
```

| Argument or option | Default | Behavior |
|---|---|---|
| `options` | `[]` | Zero or more names, numbers or `extra:NAME`/`group:NAME` keys. Without selection prompts only in an interactive terminal. |
| `--list` | `False` | Lists without installing; exits before resolving selections. |
| `--yes`, `-y` | `False` | Confirms selected options automatically. |
| `-h`, `--help` | — | CLI help. |

Plain names work when unambiguous. If a name matches both an extra and a group, use its namespace. Numbers depend on the displayed catalog; use names in automation.

```bash
uv run orionis packages --list
uv run orionis packages extra:mysql --yes
uv run orionis packages extra:pgsql --yes
uv run orionis packages extra:oracle --yes
uv run orionis packages extra:sqlserver --yes
uv run orionis packages extra:redshift --yes
uv run orionis packages extra:database --yes
uv run orionis packages extra:mysql extra:pgsql -y
```

Each line is an alternative: install only needed backends; `extra:database` groups all optional connectors. Without an interactive terminal, installation requires explicit selection and `--yes`. `--yes` alone does not select everything.

The command runs `uv pip install --python <current interpreter> -- <requirements>`. It requires `uv` on `PATH` and targets the environment running `uv run orionis`. It does not use `uv add` or update project declarations/lockfiles itself. Declare the extra in your project as well when package-manager reproducibility is needed:

For example, retain the existing `orionis` version constraint in `pyproject.toml` and add only `pgsql` to its extras when PostgreSQL requires it. This dependency decision is separate from executing the guide’s queries.

Exit status is `0` for success, voluntary cancellation or empty selection; `130` for interruption; `1` for invalid configuration, missing `uv` or missing noninteractive confirmation. Installer failures retain positive exit codes. The command does not check server access.

## SQLite

Needs neither a separate server nor an extra. File paths are relative to the working directory; run `uv run orionis` from the project root. The parent directory must exist. Enable foreign keys when your application depends on them; the template defaults to `OFF`. In-memory connections use exclusive checkout to retain one database.

```dotenv
DB_CONNECTION=sqlite
DB_DATABASE=database/database.sqlite
DB_FOREIGN_KEYS=ON
DB_BUSY_TIMEOUT=5000
DB_JOURNAL_MODE=WAL
DB_SYNCHRONOUS=NORMAL
```

## MySQL

The same extra is advertised for MySQL and MariaDB; the identifier remains `mysql`. Configure host/port or `DB_SOCKET`. Each connection applies `SET NAMES` with charset/collation and the configured strict SQL mode. `DB_ENGINE` is validated but not applied to table creation in this implementation.

```dotenv
DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=orionis
DB_USERNAME=app_user
DB_PASSWORD=replace-with-secret
DB_CHARSET=utf8mb4
DB_COLLATION=utf8mb4_unicode_ci
DB_STRICT=true
```

## PostgreSQL

The identifier is `pgsql`, not `postgresql`. Async connections pass `charset` and `search_path` as server settings and `sslmode` to the connector; the sync equivalent uses libpq. TLS defaults to `prefer`; choose the required policy deliberately.

```dotenv
DB_CONNECTION=pgsql
DB_HOST=127.0.0.1
DB_PORT=5432
DB_DATABASE=orionis
DB_USERNAME=app_user
DB_PASSWORD=replace-with-secret
DB_CHARSET=UTF8
DB_SEARCH_PATH=public
DB_SSLMODE=verify-full
```

## Oracle

Uses native async `oracledb` in Thin mode by default, or a worker-backed blocking path in Thick mode. Select service or SID; explicit DSN takes priority, followed by TNS. DSN/TNS bypass host/port/service addressing validation. `encoding`/`nencoding` are validated compatibility fields and are not passed to the connector.

```dotenv
DB_CONNECTION=oracle
DB_HOST=127.0.0.1
DB_PORT=1521
DB_USERNAME=app_user
DB_PASSWORD=replace-with-secret
DB_SERVICE_NAME=ORCL
```

## SQL Server

The system ODBC driver must be installed under the configured name in addition to the Python extra. The template uses ODBC Driver 18. `DB_TRUST_SERVER_CERTIFICATE=true` accepts certificates without validating the chain: set `false` with suitable certificates when validation is required. `charset` is validated but not forwarded as an ODBC parameter.

```dotenv
DB_CONNECTION=sqlserver
DB_HOST=127.0.0.1
DB_PORT=1433
DB_DATABASE=orionis
DB_USERNAME=app_user
DB_PASSWORD=replace-with-secret
DB_ENCRYPT=yes
DB_TRUST_SERVER_CERTIFICATE=false
DB_ODBC_DRIVER="ODBC Driver 18 for SQL Server"
```

## Amazon Redshift

Official AWS connector through a Core engine and dedicated checkout worker. Settings include TLS, IAM and Serverless. No savepoints, SELECT row locks, DML RETURNING or traditional indexes. PK/unique/FK declarations are informational. See [dialect limitations](/en/database/dialects-and-production#amazon-redshift).

```dotenv
DB_CONNECTION=redshift
DB_HOST=warehouse.example.test
DB_PORT=5439
DB_DATABASE=dev
DB_USERNAME=app_user
DB_PASSWORD=replace-with-secret
DB_REDSHIFT_SSL=true
DB_REDSHIFT_SSLMODE=verify-full
DB_REDSHIFT_TIMEOUT=30
```

## Checking the environment

### InstallCommand

The implementation is `InstallCommand` in `orionis.console.commands.support.install`. Its metadata is `signature="packages"`, `timestamps=False`, `arguments: ClassVar[list[Argument]]` for the options above and `description="Install optional Orionis features and development tools."`. `__init__(self) -> None` prepares arguments and console; `async handle(self, app: IApplication) -> int` performs selection/installation and returns the documented statuses. Normal use goes through `uv run orionis`; do not construct this command to install dependencies from HTTP requests.

Constructing `Connection` validates the identifier without opening sockets. The first query actually checks server access. Missing optional packages or dialects raise `MissingDatabaseDependencyException` with installation guidance. Unregistered drivers raise `UnsupportedDriverException`.

[Configuration options](/en/database/configuration) lists every type and default; [connection management](/en/database/connections) shows controller-based checks and injection.

Inspect the configured driver from a command in the current application.

```python
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


class DriverInfoCommand(BaseCommand):
    signature = "db:driver-info"
    description = "Print the selected database driver."

    async def handle(self, manager: IConnectionManager) -> int:
        self.writeLine(manager.configFor()["driver"])
        return 0
```

## Start with one backend

Keep the engine already used by the application. An extra installs Python connectors; it creates no server, database, account, schema or certificate. When a genuinely required connector is absent, add its extra to the existing dependency declaration while retaining the framework’s version constraint, and update the lockfile through the project’s dependency workflow. Do not run an installation pinned to another release to follow this guide. `uv run orionis packages --list` only inspects the catalog; installation through `packages` changes the environment without updating declarations.

For Oracle Thin, no Oracle Client libraries are needed. For Thick, set `DB_ORACLE_THICK_MODE=bool:true`, install Oracle Client and make its libraries discoverable **before starting Python**. Orionis initializes the selected mode; do not mix Thin and Thick in one process. See [Oracle initialization](https://python-oracledb.readthedocs.io/en/stable/user_guide/initialization.html). The `oracle+oracledb_async` URL describes Thin; Thick uses `oracle+oracledb` with a reserved checkout worker.

SQL Server needs both the Python extra and the matching system [ODBC Driver for SQL Server](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server). The driver name must match the installed one. With `DB_ENCRYPT=yes`, use `DB_TRUST_SERVER_CERTIFICATE=bool:false` and suitable trust material for certificate verification. Installing the extra does not install this system driver.

These recipes describe configured connector paths. SQLite execution or SQL compilation is not proof of a successful connection, TLS handshake, DDL or transaction on the five external engines. Validate those against the deployment's identified test database before using its capabilities.

<a id="installing-through-reactor"></a>
