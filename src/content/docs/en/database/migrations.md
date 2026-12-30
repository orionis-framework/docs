---
title: "Migrations and schema evolution"
description: "Generators, complete commands, batches, reversals, transactions, and Migrator API."
editUrl: true
lastUpdated: false
---

Run these operational examples only on an owned learning connection, here `docs_database`, registered in the current application. Before executing migrations or seeders, inspect every discovered file and any explicit connections inside it: selecting a target does not filter files or constrain an internal `DB.connection(...)`. Reversal/wipe commands are optional references for owned disposable resources, not steps in the introductory journey. Preserve business migrations and data.

Work from the existing application’s root and retain its current environment, connection and schema. The [introduction](/en/database) shows service-level queries. Complete verification modules use their own synthetic data and are optional; reading this reference does not require the example’s SQLite connection. Schema declarations execute no SQL until a migration or Schema operation is called.

Migrations are asynchronous classes describing ordered physical changes. up applies a change and down describes its reversal. Every applied file is recorded in the migrations table on the same connection. [Seeders](/en/database/seeders) have separate history and run after the schema is ready.


<a id="demo-products-migration"></a>

DDL and initial data belong to the application’s controlled evolution process, not every HTTP request. Retain applied files and history. The `demo_*` examples are optional and run only on their verification connection; add a new migration or seeder only when the domain actually requires it. Before any command applying pending work, inspect its scope: it does not run only the file shown on this page.

## First complete migration

Generate the product table used by the introduction:

```shell
uv run orionis make:database-migration create_demo_products
```

The real filename contains the application timestamp, for example `database/migrations/m20261215155227_create_demo_products.py`. Keep the filename generated in your project. Replace its entire content with:

```python
"""Create the product table used by the introductory database example."""

from orionis.database import Migration
from orionis.support.facades import Schema


class CreateDemoProducts(Migration):
    """Create and remove only the demonstration product table."""

    async def up(self) -> None:
        """Create products with a generated key and unique name.

        Returns
        -------
        None
            Create the table on the migration's selected connection.
        """
        async with Schema.create("demo_products") as table:
            table.id()
            table.string("name", 100).unique()
            table.integer("stock").default(0)

    async def down(self) -> None:
        """Remove the demonstration products and their table.

        Returns
        -------
        None
            Drop the table when reversing this migration.
        """
        await Schema.drop("demo_products")
```

```shell
uv run orionis migrate:status --database docs_database
uv run orionis migrate --database docs_database
uv run orionis migrate:status --database docs_database
uv run orionis db:table demo_products --database docs_database
uv run orionis migrate --database docs_database
```

Before applying, status shows this stem as Pending. After applying, it is Ran with a batch; inspection shows `id`, `name` and `stock`. A repeat `migrate` reports nothing pending and preserves records. The `name` constraint prevents duplicate names; an omitted stock receives zero. Migration generation itself creates no SQL table. Do not generate another copy if you already followed the introduction. The remaining `flags` example is an independent optional exercise, not a prerequisite for `demo_products`.

To test reversal **only in the owned disposable learning database**, run `uv run orionis migrate:rollback --database docs_database --step 1`, then `uv run orionis migrate --database docs_database`. The reversal calls `down()` and deletes products in that table. `--step` counts batches, so it can reverse other files applied in that batch; inspect status first. It cannot recover rows discarded by `down()`.

<a id="framework-storage-tables"></a>

## Prepare framework storage tables

`auth:migrate`, `cache:migrate`, `schedule:migrate`, and `session:migrate` prepare internal SQL storage alongside the existing `queue:migrate`. They create missing tables from definitions shipped in Orionis, independently of application migrations. They neither discover files under `database/` nor add entries to the `migrations` history.

| Command | Configured tables | SQL connection |
|---|---|---|
| [`auth:migrate`](/en/database/commands#auth-migrate) | `AUTH_TOKEN_TABLE` (`personal_access_tokens`), `AUTH_PASSWORD_RESET_TABLE` (`password_reset_tokens`), and the five authorization tables. | Application default connection. |
| [`cache:migrate`](/en/database/commands#cache-migrate) | `DB_CACHE_TABLE` (`cache`) and `DB_CACHE_LOCK_TABLE` (`cache_locks`) | `DB_CACHE_CONNECTION`. |
| [`queue:migrate`](/en/database/commands#queue-migrate) | Each SQL queue table and its companion table for unique keys (`jobs` and `jobs_unique` with `QUEUE_TABLE=jobs`), plus `QUEUE_FAILED_TABLE` (`failed_jobs`) | Each queue's SQL connection, including `QUEUE_DB_CONNECTION`, and `QUEUE_FAILED_DB_CONNECTION` for failures. |
| [`schedule:migrate`](/en/database/commands#schedule-migrate) | `DB_TASK_TABLE` (`scheduler_tasks`) | `DB_TASK_CONNECTION`. |
| [`session:migrate`](/en/database/commands#session-migrate) | `SESSION_DB_TABLE` (`sessions`) | `SESSION_DB_CONNECTION`. |

Connection values are names declared in `config/database.py`; omitted optional connections use the default. Run the relevant command from the application root, for example:

```shell
uv run orionis auth:migrate
```

These commands accept only `-h`/`--help`, **not `--database`**. Configure their destination before executing them. They can prepare SQL storage even when the corresponding active driver uses memory, files, Redis, or `sync`; cache and scheduler still require their `stores.database` configuration. They do not start workers, execute scheduled tasks, or switch the active driver.

All authentication, cache, queue, and session table names respect their SQL connection's prefix. Scheduler storage uses the native APScheduler schema and indexes, taking `DB_TASK_TABLE` directly without applying that prefix. The connection needs the required DDL permissions and backend guarantees, including enforced unique constraints.

Rerunning a command preserves existing rows and tables. It does not run `DROP` or `ALTER`, repair incompatible schemas, or relocate existing data after a configuration change. Use an explicit application migration for a deliberate schema change. Successful preparation returns `0`; a reported storage or configuration failure returns `1`.


### Authentication storage

`auth:migrate` prepares `permissions`, `roles`, `model_has_permissions`, `model_has_roles`, and `role_has_permissions`, plus the configured personal access token and password recovery tables. The two configurable table names must differ from each other and from the five authorization tables, ignoring case. Configure them before running the command: a collision is rejected before storage is created.

The core provides the technical schema. Identity (`users`, its model, and its migration), the domain, business capability names, their assignments, and policies belong to the application. For a new database, use this sequence so seeders have all their required tables:

```shell
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

This authentication sequence targets the application's existing default identity connection, **not `docs_database`**. Run it only after reviewing pending identity migrations and seeders. `auth:migrate` has no connection selector: do not mix its default destination with migrations or authorization seeders sent to a different connection. It is a separate operational workflow, not a prerequisite for the synthetic product commands.

An enabled JWT issuer also creates two refresh tables on `auth.jwt.connection` (the default when omitted). A verifier without a private key creates neither refresh table. The command validates name collisions within each selected connection before creating tables; it preserves existing schemas rather than upgrading them.

`auth:migrate` does not create users or insert roles, permissions, or administrator accounts. It does not execute seeders either. `migrate --seed` does not prepare internal auth storage by itself; use the sequence above when a seeder depends on it.

Preserve applied application migrations and the schema definitions they import so recorded batches remain reversible. Internal storage commands create missing tables; use an explicit application migration to change an existing table.

## Generating a migration

[Database command reference](/en/database/commands): syntax, arguments and options for application migrations, internal storage, inspection and wiping.

```shell
uv run orionis make:database-migration create_flags
```

Use the invocation shown. The real command is make:database-migration with a required name: str and only -h/--help for help; there is no --create, --table, or --force. The generator uses database_migrations, normally database/migrations. It creates `m<YYYYmmddHHMMSS>_create_flags.py` using the application timezone and a CreateFlags class with empty async up/down methods. The m prefix makes the file importable as a Python module.

Choose snake_case for predictable names. Subdirectories using / or \ are accepted, such as catalog/create_flags. Components are normalized to lowercase and must form Python modules (letters, digits, and underscores, beginning with a letter). One filename extension is stripped; absolute paths, empty components, `.` and `..` are rejected. Required directories are created. Existing files produce an error and are never overwritten; identical names generated within the same second can collide.

Complete the generated contents:

```python
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateFlags(Migration):
    """Create and remove the optional flags table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("flags") as table:
            table.id()
            table.string("name", 80)
            table.unique("name", name="uq_flags_name")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.drop("flags")
```

<a id="migration-contract"></a>

## Discovery and ordering

The runner recursively discovers modules under the configured path and imports local `Migration` subclasses. Package initializers are not required. Reexports and initializer modules are ignored. Each file must define one unambiguous local subclass: multiple classes for the same identity raise `ValueError`. Identity is the filename stem rather than class name or directory: matching stems in different subdirectories also collide. Files run in lexical order; timestamp prefixes preserve creation order.

Discovery is cached on each `Migrator` instance. A new process sees new files. Do not rename, delete, or change an applied migration: history uses its identity and down might no longer resolve. Add another file for future changes and preserve versioned schemas.

<a id="commands"></a>

## Every command and option

Run the application migration commands below from the project root using orionis <command> or uv run orionis <command>. Their shared options are --database NAME or -d NAME (optional str, None selects the default connection) and -h/--help. The name must be declared in config/database.py. The internal storage commands above do not accept --database.

| Command | Specific options | Result |
|---|---|---|
| migrate | --seed, bool False by default | Applies pending migrations; --seed runs pending seeders after success, including when no new migrations were pending. |
| migrate:status | None | Shows discovered migration state and batch; may create an empty tracking table. |
| migrate:rollback | --step N / -s N, optional int, effective default 1 | Reverts the last N batches. |
| migrate:reset | None | Calls down for every applied migration in reverse order. |
| migrate:refresh | --step N / -s N, optional int, None means all | Reverts selected batches and reapplies pending migrations. |
| migrate:fresh | None | Resets, removes migrations/seeders history, and applies again as batch 1. |
| seed / db:seed | None | Runs pending seeders; see the [guide](/en/database/seeders). |

```shell
uv run orionis migrate:status --database docs_database

uv run orionis migrate --seed --database docs_database

uv run orionis migrate --database reporting

uv run orionis migrate:rollback --step 1 --database docs_database

uv run orionis migrate:refresh --step 2 --database docs_database
```

step counts **batches rather than files** and must be a positive integer. One migrate invocation assigns the same batch to its pending files, but every file has its own transaction. rollback reverts the most recently applied records within selected batches. refresh accepts no --seed; run seed afterward to populate again. fresh also accepts no --seed and **does not arbitrarily drop every table**: it relies on down to remove recorded structures and leaves unrelated tables intact.

## Transactions and history

```mermaid
sequenceDiagram
    accTitle: Apply a database declaration
    accDescr: Follow the schema or data operation through its connection and history.
    participant CLI as Orionis CLI
    participant M as Migrator
    participant DB as Selected connection
    participant U as Migration
    CLI->>M: migrate(connection)
    M->>DB: Read migration history
    loop Pending files in lexical order
        M->>DB: Begin transaction
        M->>U: Build through container and await up()
        U->>DB: Schema / DB operations
        M->>DB: Insert migration, batch, migrated_at
        alt Success
            M->>DB: Commit
        else Failure
            M->>DB: Rollback and propagate error
        end
    end
```

The migrations table contains a generated id, unique migration identity, batch, and migrated_at as epoch seconds. Each operation sets a contextual connection: unqualified `DB`, `Schema`, and ORM resolution use it. Explicitly selecting another connection can escape that transaction; keep a migration file on its target connection. `Migration` instances are constructed through app.build, supporting constructor injection; up/down are called without arguments and receive no method injection.

```python
from orionis.database import Migration
from orionis.database.contracts.schema import ISchema


class CreateAuditEntries(Migration):
    """Apply audit schema changes through the injected schema service."""

    def __init__(self, schema: ISchema) -> None:
        """Retain the injected database dependency.

        Parameters
        ----------
        schema : ISchema
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        self._schema = schema

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with self._schema.create("audit_entries") as table:
            table.id()
            table.string("message", 255)

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await self._schema.drop("audit_entries")
```

A failure aborts the current file, rolls back its transaction, and prevents recording success. Earlier files from that batch may already be committed; rerunning applies remaining files. **DDL reversibility depends on the backend**: engines with implicit commits cannot guarantee restoring a table merely through rollback. down is explicit code and must be tested. The runner provides no global deployment lock between migration processes; coordinate one executor per connection.

Partial reversal preserves seeders history. Reverting the last applied migration removes that history with the final step, allowing seed to run again after reconstruction. reset leaves empty migrations history; fresh removes and recreates history as the first batch.

<a id="migrator-init"></a>

## Programmatic `Migrator` API

`Migrator`(app: `IApplication`, conn_manager: `IConnectionManager`) can be injected into custom commands. Every operation is asynchronous; connection=None selects the default and events=None reports no progress. There is no individual file selection or force argument.

<a id="migrator-migrate"></a>

### migrate

```text
async migrate(*, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

Returns list[str] of applied identities in order, or [] when nothing is pending. This API does not run seeders: --seed belongs to the CLI command.

```python
from orionis.database import Migrator


async def migrate_example(migrator: Migrator) -> list[str]:
    """Apply pending migrations on the default connection.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.migrate(connection=None, events=None)
```

<a id="migrator-rollback"></a>

### rollback

```text
async rollback(steps: int=1, *, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

Returns list[str] of reversed identities in reverse order. steps defaults to 1; nonintegers, bool, or values <1 raise `ValueError`. Applied identities with missing files raise `MigrationNotFoundException` before reversions begin.

```python
from orionis.database import Migrator


async def rollback_example(migrator: Migrator) -> list[str]:
    """Reverse the latest applied migration batch.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.rollback(steps=1, connection=None, events=None)
```

<a id="migrator-reset"></a>

### reset

```text
async reset(*, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

Reverts all and returns identities in reverse order; [] if none were applied. Propagates down failures and missing files.

```python
from orionis.database import Migrator


async def reset_example(migrator: Migrator) -> list[str]:
    """Reverse all applied migrations on the default connection.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.reset(connection=None, events=None)
```

<a id="migrator-refresh"></a>

### refresh

```text
async refresh(steps: int | None=None, *, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

steps=None means reset followed by migrate; steps=N means rollback(N) followed by migrate. Returns newly applied rather than reverted identities.

```python
from orionis.database import Migrator


async def refresh_example(migrator: Migrator) -> list[str]:
    """Reverse and reapply migrations on the default connection.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.refresh(steps=None, connection=None, events=None)
```

<a id="migrator-fresh"></a>

### fresh

```text
async fresh(*, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

Resets, removes migrations history and residual seeders history, then migrates. Returns reapplied identities. This neither repairs an incorrect down nor drops untracked tables.

```python
from orionis.database import Migrator


async def fresh_example(migrator: Migrator) -> list[str]:
    """Rebuild migration histories and reapply discovered files.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.fresh(connection=None, events=None)
```

<a id="migrator-status"></a>

### status

```text
async status(*, connection: str | None=None) -> list[dict[str, Any]]
```

Returns list[dict] in discovery order with migration: str, ran: bool, batch: int | None. Enumerates discovered files rather than an independent list of every historical record.

```python
from orionis.database import Migrator


async def status_example(migrator: Migrator) -> list[dict[str, object]]:
    """Retrieve the state of discovered migration files.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[dict[str, object]]
        Result produced by the documented database operation.
    """
    return await migrator.status(connection=None)
```

```python
from orionis.console.base.command import BaseCommand
from orionis.database import Migrator


class InspectMigrations(BaseCommand):
    """Display discovered migration states on the configured connection."""

    signature = "database:inspect-migrations"
    description = "Show migration history for the default connection."

    async def handle(self, migrator: Migrator) -> None:
        """Execute the documented database command.

        Parameters
        ----------
        migrator : Migrator
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        rows = await migrator.status()
        self.table(
            ["Migration", "Ran", "Batch"],
            [[row["migration"], row["ran"], row["batch"]] for row in rows],
        )
```

```python
[
    {"migration": "m20261022090000_create_flags", "ran": True, "batch": 1},
    {"migration": "m20261022090100_create_audit_entries", "ran": False, "batch": None},
]
```

The second block illustrates returned data rather than a migration file. `IMigrator` exposes the same operation signatures.

<a id="migrationevents"></a>

## Progress and errors

```python
from orionis.console.base.command import BaseCommand
from orionis.database import Migrator
from orionis.database.migrations.events import MigrationEvents


class ApplyMigrations(BaseCommand):
    """Apply pending migrations and report synchronous progress events."""

    signature = "database:apply-migrations"
    description = "Apply pending migrations and show progress."

    async def handle(self, migrator: Migrator) -> None:
        """Execute the documented database command.

        Parameters
        ----------
        migrator : Migrator
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        events = MigrationEvents(
            on_start=lambda name: self.info(f"Starting {name}"),
            on_success=lambda name, elapsed: self.info(f"Done {name}: {elapsed:.2f}s"),
            on_error=lambda name, elapsed: self.error(f"Failed {name}: {elapsed:.2f}s"),
        )
        applied = await migrator.migrate(connection=None, events=events)
        self.info(f"Applied: {len(applied)}")
```

`MigrationEvents`(*, on_start: Callable[[str], None] | None = None, on_success: Callable[[str, float], None] | None = None, on_error: Callable[[str, float], None] | None = None) is frozen/slotted and accepts synchronous callbacks. started(name) calls on_start; succeeded(name, elapsed) calls on_success; failed(name, elapsed) calls on_error. All three methods return None; elapsed is measured in seconds. NO_EVENTS is the callback free instance.

Keep callbacks observational: started runs before the transaction and succeeded after commit. Their exceptions can propagate, so a failed success reporter does not prove the migration rolled back. If the error reporter itself fails while an operation is already failing, the runner reports that secondary failure and preserves the original execution error. `SeederEvents` is an alias of the same type.

Unknown connection names raise `ConnectionNotFoundException`. A type lacking a builder or invalid DDL raises `QueryException`. Python errors fail during module import. Ambiguous migrations raise `ValueError`. There are no pretend, file skipping, production confirmation, or automatic cross-backend DDL compatibility options. See [verified alterations](/en/database/schema-alterations) to evolve existing tables.

<a id="migration-connection-context"></a>

### Connection context for integrations

```text
current_migration_connection() -> IConnection | None
migration_connection_scope(connection: IConnection) -> Generator[None]
```

These functions are in orionis.database.migrations.context. The first reads the contextual connection without creating it; the second is a synchronous contextmanager setting and restoring its ContextVar in finally. Migrations and seeders manage this automatically; the context alone opens no transaction and commits or rolls back nothing. A custom runner must retain the same async task and combine this context with a real connection transaction.

```text
MigrationEvents.started(name: str) -> None
MigrationEvents.succeeded(name: str, elapsed: float) -> None
MigrationEvents.failed(name: str, elapsed: float) -> None
```

Migration and seeder connection scopes expire when their owner exits, including inherited copies in child tasks. Discovery skips package initializers, deduplicates aliases of the same class and propagates filesystem traversal errors. Keep work within the owning operation and await it before scope exit.

When JWT is explicitly enabled for issuance, `auth:migrate` additionally prepares its configured refresh-token and refresh-family tables on `auth.jwt.connection`; disabled JWT does not create that storage. JWT tables and credentials remain distinct from application migration history.

Test the callback contract on the existing demonstration connection. The runner normally emits these events.

```python
from orionis.database.migrations.context import (
    current_migration_connection, migration_connection_scope,
)
from orionis.database.migrations.events import MigrationEvents
from time import monotonic

connection = manager.connection("docs_database")
events = MigrationEvents(on_start=print, on_success=print, on_error=print)
started_at = monotonic()
events.started("inspect_products")
try:
    with migration_connection_scope(connection):
        async with connection.transaction():
            active = current_migration_connection()
            print(await active.select("SELECT id FROM demo_products"))
except Exception:
    events.failed("inspect_products", monotonic() - started_at)
    raise
else:
    events.succeeded("inspect_products", monotonic() - started_at)
```
