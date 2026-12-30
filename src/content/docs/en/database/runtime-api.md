---
title: "Connection and compilation API"
description: "Contracts and complete Connection, InsertResult, SQLCompiler, dialect, adapter and error reference."
editUrl: true
lastUpdated: false
---

Run the following modules as commands in the current application: save them under its configured command directory (normally `app/console/commands/`) and use the indicated `uv run orionis` signature. Temporary directories hold only exercise resources; they are not another application and replace no bootstrap, connection or disk settings.

Start with [the installed environment](/en/database#database-demo). This advanced reference separates a direct `Connection` from the `DB` gateway. Save this complete command as `app/console/commands/database_runtime_demo_command.py`; it creates only an in-memory table and runs in the current application without requiring models or a migration.

```python
"""Execute native plans against a disposable SQLite database."""

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


from orionis.database import SQLCompiler
from orionis.orm import Integer, String
from orionis.orm.query.expressions import (
    AggregateClause,
    AggregateFunction,
    DeletePlan,
    InsertPlan,
    SelectPlan,
    UpdatePlan,
    WhereClause,
)
from orionis.orm.schema.table import TableDefinition


def demo_table() -> TableDefinition:
    """Describe the table used only by this in-memory exercise.

    Returns
    -------
    TableDefinition
        Complete columns required for typed inserts and DDL compilation.
    """
    columns = {"id": Integer().primary().autoIncrement(), "name": String(100)}
    for name, column in columns.items():
        column.name = name
    return TableDefinition(name="runtime_notes", columns=columns)


class DatabaseRuntimeDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "db:runtime-context-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Create, query, update and remove data using public runtime methods.

        Parameters
        ----------
        manager : IConnectionManager
            Existing application registry used only for this owned connection.

        Returns
        -------
        int
            Print deterministic outcomes and release the standalone connection.
        """
        if manager.hasConnection("runtime_docs"):
            message = "The demonstration connection name is already registered"
            raise RuntimeError(
                message,
            )
        manager.addConnection(
            "runtime_docs",
            {"driver": "sqlite", "database": ":memory:"},
        )
        connection = manager.connection("runtime_docs")
        table = demo_table()
        compiler = SQLCompiler(driver="sqlite")
        plan = SelectPlan(
            table=table,
            columns=("name",),
            wheres=[WhereClause("id", value=1)],
        )
        checks = {
            "connection name": connection.getName() == "runtime_docs",
            "unique support": connection.supportsUniqueConstraints(),
            "parameterized preview": "sample-note" not in connection.toSql(plan),
            "compiled select": compiler.compileSelect(plan) is not None,
        }
        try:
            await connection.createTable(table)
            inserted = await connection.insert(
                InsertPlan(table, [{"name": "sample-note"}]),
            )
            checks["insert result"] = (
                inserted.row_count == 1 and inserted.last_insert_id == 1
            )
            checks["select plan"] = await connection.select(plan) == [
                {"name": "sample-note"},
            ]
            count = SelectPlan(
                table=table,
                aggregate=AggregateClause(AggregateFunction.COUNT),
            )
            checks["scalar plan"] = await connection.scalar(count) == 1
            async with connection.transaction():
                checks["transaction active"] = connection.inTransaction()
                changed = await connection.update(
                    UpdatePlan(
                        table,
                        {"name": "updated"},
                        [WhereClause("id", value=1)],
                    ),
                )
                checks["update plan"] = changed == 1
            checks["transaction settled"] = not connection.inTransaction()
            await connection.begin()
            await connection.execute(
                "UPDATE runtime_notes SET name = :name",
                {"name": "rolled-back"},
            )
            await connection.rollback()
            checks["rollback"] = await connection.select(plan) == [{"name": "updated"}]
            await connection.begin()
            await connection.commit()
            checks["manual commit"] = not connection.inTransaction()
            deleted = await connection.delete(
                DeletePlan(table, [WhereClause("id", value=1)]),
            )
            checks["delete plan"] = deleted == 1
            await connection.dropTable(table)
        finally:
            await manager.disconnect("runtime_docs")
        for label, passed in checks.items():
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{label}: {'OK' if passed else 'FAILED'}")  # noqa: T201
        if not all(checks.values()):
            message = "A runtime contract check failed."
            raise AssertionError(message)
        return 0
```

```shell
uv run orionis db:runtime-context-demo
```

All thirteen checks must print `OK`; failures raise an error. The database is destroyed on disconnect. Signatures below are reference declarations, not code to copy as new classes.

Use these operations in the [application service or controller](/en/database#query-from-the-current-service-and-controller), with the connection already configured. In reference fragments, `db` denotes that gateway (`IQueryBuilder` or `DB.connection(existing_name)`), and `connection` denotes a connection resolved by the current `IConnectionManager`; select the level whose contract is described. Adapt tables and columns to the domain and retain its filters and authorization. Complete fixtures and commands are optional checks reproducing exact synthetic data, not preliminary API setup.

## Connection

```text
Connection(name: str, config: dict[str, Any])
```

The following methods belong to the direct connection. Execute SQL strings with named bindings or pass actual plan objects. They return framework-owned data; `select()` buffers a list of dictionaries. The command above demonstrates the lifecycle. Methods that execute SQL need `await`; compilation and inspection do not.

For the next fragments, reuse the imports, `table`, `plan`, `compiler` and `connection` of the command above. Run one fragment at a time after creating the temporary table and inserting its first note.

```python
from orionis.database import Connection

standalone = Connection("scratch", {"driver": "sqlite", "database": ":memory:"})
try:
    print(await standalone.select("SELECT 1 AS ready"))
finally:
    await standalone.disconnect()
```

Only for an isolated test harness that owns the resolver and the facade. Standard provider boot already performs both steps.

```python
from orionis.orm.resolver import ConnectionResolver
from orionis.support.facades import DB

ConnectionResolver.setManager(manager)
await DB.pin()
print(DB.getDefaultName())
```

### getName()

```text
def getName(self) -> str:
```

Returns the registered name as str, without I/O or connectivity checks.

```python
label = connection.getName()
print(label)  # runtime_docs
```

### supportsUniqueConstraints()

```text
def supportsUniqueConstraints(self) -> bool:
```

Returns False for Redshift and True for the other five drivers. It is a backend capability, not inspection of a table's constraints.

```python
can_enforce = connection.supportsUniqueConstraints()
print(can_enforce)  # True
```

<a id="connection-tosql"></a>

### toSql()

```text
def toSql(self, plan: SelectPlan, *, literal_binds: bool = False) -> str:
```

Available on `Connection` and its `IConnection` contract. Compiles a SELECT plan synchronously, without `await`, SQL execution or plan mutation. Uses the configured dialect and table prefix; if an engine already exists it reuses that engine's dialect, otherwise it loads the configured dialect without creating an engine or opening a database connection.


`literal_binds=False` retains native placeholders and renders expanding parameters such as `IN` lists. `literal_binds=True` renders supported values with dialect escaping. The returned string contains neither a separate bindings mapping nor results. Literal output can reveal sensitive data and does not replace parameterized execution.

Compilation or unsupported literal rendering raises `QueryException`; unavailable dialect dependencies raise `MissingDatabaseDependencyException` (including the optional Redshift dialect). No database availability or table existence check occurs. This method compiles the supplied clauses as-is; use [builder `toSql()`](/en/database/query-builder#api-tosql) to prepare model scopes and soft-delete filters. See the [native plan-preview command](/en/database/query-plans#plan-to-sql).

```python
sql = connection.toSql(plan, literal_binds=False)
print(sql)
```

### select()

```text
async def select(self, query: SelectPlan | str, bindings: Mapping[str, Any] | None=None) -> list[dict[str, Any]]:
```

Accepts SelectPlan or SQL str. Optional Mapping bindings apply only to SQL and are ignored for plans. Returns list[dict[str, Any]], empty without rows. Buffers results before release.

```python
rows = await connection.select(plan)
print([row["name"] for row in rows])
```

### insert()

```text
async def insert(self, plan: InsertPlan) -> InsertResult:
```

Requires an InsertPlan with one or more rows; returns InsertResult. A single row may expose its first primary-key value when supported; batches omit keys. PostgreSQL counts batch RETURNING rows; SQL Server adapts OUTPUT when rowcount is negative. Empty plans raise QueryException.

```python
draft = InsertPlan(table, [{"name": "Draft"}])
created = await connection.insert(draft)
print(created.last_insert_id, created.row_count)
```

### tryBatchUpsert()

```text
async tryBatchUpsert(plan: InsertPlan) -> bool
```

Attempts one batch on SQLite or PostgreSQL using the [upsert compiler](#compile-batch-upsert). An empty plan succeeds immediately. The method returns `False` when the driver or server cannot execute the operation, when the caller has an open transaction or after a recoverable row rejection and rollback. The caller can then choose individual writes. Other failures propagate. Avoid automatic retries after an uncertain commit.

The [database cache](/en/cache/api-reference#backend-multiset) uses this method to replace values in batches. For a regular insert that must return the affected row count, use `insert()`.

```python
batch = InsertPlan(table, [{"id": 1, "name": "Guide"}, {"id": 2, "name": "Map"}])
applied = await connection.tryBatchUpsert(batch)
print(applied)
```

### update()

```text
async def update(self, plan: UpdatePlan) -> int:
```

Requires UpdatePlan with nonempty values; returns driver int. Without wheres updates the whole table. Counts can include unchanged matches; there is no full-table-update guard.

```python
change = UpdatePlan(table, {"name": "Guide"}, [WhereClause("id", value=1)])
changed = await connection.update(change)
print(changed)
```

### delete()

```text
async def delete(self, plan: DeletePlan) -> int:
```

Requires DeletePlan; returns driver int. Without wheres deletes the entire table. Dispatches no model events and performs no model soft delete.

```python
removal = DeletePlan(table, [WhereClause("id", value=1)])
removed = await connection.delete(removal)
print(removed)
```

### scalar()

```text
async def scalar(self, plan: SelectPlan) -> Any:
```

Accepts SelectPlan, not raw SQL. Returns the first column of the first row or None; does not automatically count or limit the plan.

```python
count = SelectPlan(table=table, aggregate=AggregateClause(AggregateFunction.COUNT))
print(await connection.scalar(count))
```

### execute()

```text
async def execute(self, sql: str, bindings: Mapping[str, Any] | None=None) -> int:
```

SQL str and optional Mapping bindings; returns rowcount as int (including -1). Does not return INSERT identities.

```python
changed = await connection.execute(
    "UPDATE runtime_notes SET name = :name WHERE id = :id",
    {"id": 1, "name": "Guide"},
)
print(changed)
```

### statement()

```text
async def statement(self, sql: str, bindings: Mapping[str, Any] | None=None) -> bool:
```

SQL str and optional Mapping bindings; discards results and returns True after successful execution and cleanup.

```python
created = await connection.statement("CREATE TABLE scratch_tags (name TEXT)")
print(created)
```

### createTable()

```text
async def createTable(self, table: TableDefinition, *, if_not_exists: bool=True) -> bool:
```

Requires TableDefinition and keyword-only if_not_exists=True. Applies the prefix. Creation checks existence; checkfirst retains an existing table. Returns True. Does not migrate an existing table to the new definition. SQLite uses BEGIN IMMEDIATE only for its own temporary transaction.

```python
created = await connection.createTable(table, if_not_exists=True)
print(created)
```

### dropTable()

```text
async def dropTable(self, name: str, schema: str | None=None, *, if_exists: bool=True) -> bool:
```

Logical str name, optional schema=None and keyword-only if_exists=True. Applies prefix and requests DROP protection; compatible syntax depends on backend support. Returns True on completion. Does not delete migration files.

```python
removed = await connection.dropTable("runtime_notes", if_exists=True)
print(removed)
```

### begin()

```text
async def begin(self) -> None:
```

No arguments. Begins a root transaction or savepoint in the current task. Returns None. Redshift rejects nesting; another task's inherited active state raises TransactionException.

```python
await connection.begin()
try:
    print(connection.inTransaction())  # True
finally:
    await connection.rollback()
```

### commit()

```text
async def commit(self) -> None:
```

No arguments; commits the innermost level and returns None. Releases the connection after the final level. No transaction or control failure raises TransactionException; release failures may raise QueryException.

```python
await connection.begin()
try:
    await connection.execute(
        "UPDATE runtime_notes SET name = :name WHERE id = :id",
        {"id": 1, "name": "Guide"},
    )
except BaseException:
    await connection.rollback()
    raise
else:
    await connection.commit()
```

### rollback()

```text
async def rollback(self) -> None:
```

No arguments; rolls back the innermost level and returns None. No active level raises TransactionException. Cannot undo completed commits.

```python
await connection.begin()
try:
    await connection.execute(
        "UPDATE runtime_notes SET name = :name WHERE id = :id",
        {"id": 1, "name": "Guide"},
    )
finally:
    await connection.rollback()
print(await connection.select(plan))
```

### transaction()

```text
def transaction(self) -> ITransaction:
```

No arguments and no I/O until entry; returns ITransaction for async with. The context commits or rolls back without suppressing exceptions. See Transactions.

```python
async with connection.transaction():
    await connection.execute(
        "UPDATE runtime_notes SET name = :name WHERE id = :id",
        {"id": 1, "name": "Guide"},
    )
    print(await connection.select(plan))
```

### inTransaction()

```text
def inTransaction(self) -> bool:
```

Returns bool for the current task: True only for an owner with active levels. No I/O; not a server isolation check.

```python
async with connection.transaction():
    print(connection.inTransaction())  # True
print(connection.inTransaction())  # False
```

### disconnect()

```text
async def disconnect(self) -> None:
```

No arguments, async. Removes the cached engine and awaits dispose(); no engine is a no-op. Later use can recreate it. Dispose does not replace commit/rollback or safely terminate active concurrent work.

```python
try:
    print(await connection.select(plan))
finally:
    await connection.disconnect()
```

## InsertResult

```text
InsertResult(last_insert_id: Any, row_count: int)
```

Frozen slotted dataclass. `last_insert_id` is the first generated key or `None`; `row_count` is the observed count. Does not contain every key in a batch or retain a cursor. The complete example reads both fields. Redshift does not return an omitted generated identity; supply a client-generated key when models need it immediately.

```python
from orionis.database.entities.result import InsertResult

expected = InsertResult(last_insert_id=1, row_count=1)
print(expected.row_count)  # 1
```

## SQLCompiler

```text
SQLCompiler(prefix: str = "", *, driver: str | None = None) -> None
```

The `compile*()` methods turn definitions and plans into SQLAlchemy objects without executing the statement. The compiler retains instance-local metadata, applies prefixes and selects types, identities and locks by driver. Basic standalone compilation does not query catalogs; the live-checkout reflection methods below can perform that I/O.

These examples receive `table = demo_table()`. Reuse a compiler to share metadata caching; a new compiler starts without cached tables.

```python
compiler = SQLCompiler(driver="sqlite")
print(compiler.compileSelect(plan))
```

### compileSelect()

```text
def compileSelect(self, plan: SelectPlan) -> Select[Any] | CompoundSelect:
```

Returns Select[Any] or CompoundSelect from SelectPlan, including joins, subqueries, groups and unions. COUNT(*) over distinct/groups/unions uses a derived query. Invalid sources, columns, clauses or locks raise QueryException.

```python
statement = compiler.compileSelect(plan)
print(statement)
```

### supportsBatchInsert()

```text
def supportsBatchInsert(plan: InsertPlan) -> bool:
```

Static method. True only for multiple rows with equal keys, compatible shape and no ClauseElement values. False for one row or unsuitable shapes. Checks shape, not connectivity or backend parameter limits.

```python
batch = InsertPlan(table, [{"id": 1, "name": "Guide"}, {"id": 2, "name": "Map"}])
print(compiler.hasMixedInsertColumns(batch))  # False
print(compiler.supportsBatchInsert(batch))  # True
```

### compileInsert()

```text
def compileInsert(self, plan: InsertPlan, *, parameterized: bool=False) -> Insert:
```

Requires a nonempty InsertPlan. parameterized=False attaches values to the statement object; True leaves values for execution bindings. Parameterized PostgreSQL adds RETURNING 1 to count actual batch rows. No execution or generated identity occurs during compilation.

```python
draft = InsertPlan(table, [{"name": "Draft"}])
statement = compiler.compileInsert(draft, parameterized=True)
print(statement)
```

<a id="compile-batch-upsert"></a>

### compileBatchUpsert()

```text
compileBatchUpsert(plan: InsertPlan) -> Insert
```

Builds an `ON CONFLICT` statement without executing it. SQLite and PostgreSQL require a nonempty list of uniform rows, a declared single primary key and at least one other declared column. A conflict updates the supplied non-key fields. Unsupported dialects or invalid row shapes raise `QueryException`.

```python
batch = InsertPlan(table, [{"id": 1, "name": "Guide"}, {"id": 2, "name": "Map"}])
statement = compiler.compileBatchUpsert(batch)
print(statement)
```

### compileUpdate()

```text
def compileUpdate(self, plan: UpdatePlan) -> Update:
```

Requires nonempty values or raises QueryException. Builds UPDATE with filters; absent filters affect the whole table. Returns Update.

```python
change = UpdatePlan(table, {"name": "Guide"}, [WhereClause("id", value=1)])
print(compiler.compileUpdate(change))
```

### compileDelete()

```text
def compileDelete(self, plan: DeletePlan) -> Delete:
```

Builds Delete with filters; without filters deletes the whole table. No soft delete or events. Invalid references raise QueryException.

```python
removal = DeletePlan(table, [WhereClause("id", value=1)])
print(compiler.compileDelete(removal))
```

### compileCreateTable()

```text
def compileCreateTable(self, definition: TableDefinition, *, if_not_exists: bool=True) -> Executable:
```

Requires TableDefinition; if_not_exists=True requests existence protection. Returns Executable with types, PK/unique/FK and index metadata. Unknown types raise QueryException; optional dependencies can raise MissingDatabaseDependencyException. Final compatibility depends on the dialect.

```python
ddl = compiler.compileCreateTable(table, if_not_exists=True)
print(ddl)
```

### compileDropTable()

```text
def compileDropTable(self, name: str, schema: str | None=None, *, if_exists: bool=True) -> Executable:
```

Logical name, schema=None and if_exists=True; returns a DROP Executable with prefix applied. Does not delete persisted metadata or migration records.

```python
ddl = compiler.compileDropTable("runtime_notes", if_exists=True)
print(ddl)
```

## Dialect functions

Located in `orionis.database.dialect`. These serve integrations; normal connections apply them for you. `sync=False` selects the query path and `sync=True` selects its blocking connector equivalent.

### resolve_driver()

```text
def resolve_driver(config: dict[str, Any]) -> str:
```

Reads driver, strips whitespace and lowercases it; returns one of six backend strings or raises UnsupportedDriverException. Does not validate other fields.

Use the imports of the adapter exercise below. For checkout examples, reuse its `threaded` engine before disposal.

```python
settings = {"driver": "sqlite", "database": ":memory:"}
print(resolve_driver(settings))  # sqlite
```

### missing_dependency_error()

```text
def missing_dependency_error(driver: str, cause: ImportError | NoSuchModuleError, *, sync: bool=False) -> MissingDatabaseDependencyException:
```

Returns a MissingDatabaseDependencyException instance (does not raise it) with missing package and uv guidance. cause is ImportError/NoSuchModuleError; sync selects blocking-connector guidance.

```python
cause = ImportError("asyncpg")
hint = missing_dependency_error("pgsql", cause)
print("orionis[pgsql]" in str(hint))  # True
```

### build_engine_url()

```text
def build_engine_url(config: dict[str, Any], *, sync: bool=False) -> URL:
```

Returns sqlalchemy.URL for config. Uses SQLite database and ignores url; applies Oracle DSN/TNS/SID/service precedence and server parameters. Opens no sockets. Invalid drivers raise UnsupportedDriverException. URLs can contain credentials: do not publish them.

```python
settings = {"driver": "sqlite", "database": ":memory:"}
url = build_engine_url(settings)
print(url.drivername)  # sqlite+aiosqlite
```

### engine_options()

```text
def engine_options(config: dict[str, Any], *, sync: bool=False) -> dict[str, Any]:
```

Returns a dict with echo=False, future=True, hide_parameters=True and backend options: exclusive in-memory SQLite pool, PGSQL settings, Oracle DSN or Redshift connector settings. Does not forward arbitrary config keys as pool options.

```python
settings = {"driver": "sqlite", "database": ":memory:"}
options = engine_options(settings)
engine = create_async_engine(build_engine_url(settings), **options)
await engine.dispose()
```

### configure_engine()

```text
def configure_engine(engine: AsyncEngine | ThreadedEngine, config: dict[str, Any]) -> None:
```

Returns None; installs session hooks on an existing engine. SQLite applies PRAGMAs and explicit BEGIN; MySQL configures charset/collation/SQL mode; native Oracle and aioodbc paths protect opening against cancellation. Does not create or return the engine.

```python
settings = {"driver": "sqlite", "database": ":memory:"}
native = create_async_engine(build_engine_url(settings), **engine_options(settings))
try:
    configure_engine(native, settings)
    async with native.begin() as checkout:
        print(await checkout.scalar(text("SELECT 1")))  # 1
finally:
    await native.dispose()
```

## Blocking-connector adapters

These components adapt the blocking connectors used by Redshift and Oracle Thick, without turning them into native async drivers. Each checkout reserves one worker thread; independent connections use separate workers. Opening, transactions, execution, fetching and cleanup are awaited without blocking the event loop. Cancellation drains work and cleanup.

They do not replace the `DB` business API. The exercise at the end of this page uses the adapter with synchronous SQLite to demonstrate the mechanism without an AWS account.

### ThreadedEngine

`ThreadedEngine(engine: sqlalchemy.engine.Engine, name: str = "redshift")` retains `sync_engine` without opening connections. `connect()` opens a checkout with a worker; `begin()` is an async context yielding `ThreadedConnection` with commit/rollback and release; `dispose()` disposes idle connections on a temporary worker. SQLAlchemy failures are sanitized as `QueryException`.

```text
async def connect(self) -> ThreadedConnection:
async def begin(self) -> AsyncIterator[ThreadedConnection]:
async def dispose(self) -> None:
```

Use the imports of the adapter exercise below. For checkout examples, reuse its `threaded` engine before disposal.

```python
sync_engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
threaded = ThreadedEngine(sync_engine, name="scratch")
try:
    checkout = await threaded.connect()
    await checkout.close()
    async with threaded.begin() as checkout:
        result = await checkout.execute(text("SELECT 7"))
        print(result.scalar())  # 7
finally:
    await threaded.dispose()
```

### ThreadedConnection

`ThreadedConnection(connection: sqlalchemy.engine.Connection, worker: ThreadedWorker)` retains an open connection and its worker. Async classmethod `open(cls, engine)` constructs both and collects late-opened resources after cancellation. `begin()` opens a root transaction; `execute(statement, parameters=None)` accepts a SQLAlchemy Executable with Mapping or sequence-of-mapping bindings and returns buffered results. `runSync(callback, *args, **kwargs)` passes the Core connection as callback's first argument. `invalidate()` discards the DBAPI handle; idempotent `close()` releases checkout and worker. `beginNested()` opens a savepoint on capable backends; the normal Connection layer rejects nesting for Redshift.

```text
async def open(cls, engine: Engine) -> Self:
async def begin(self) -> ThreadedTransaction:
async def beginNested(self) -> ThreadedTransaction:
async def execute(self, statement: Executable, parameters: Mapping[str, Any] | Sequence[Mapping[str, Any]] | None=None) -> ThreadedResult:
async def runSync[T](self, callback: Callable[..., T], *args: object, **kwargs: object) -> T:
async def close(self) -> None:
async def invalidate(self) -> None:
```

```python
from orionis.database.threaded.connection import ThreadedConnection

checkout = await ThreadedConnection.open(threaded.sync_engine)
try:
    transaction = await checkout.begin()
    nested = await checkout.beginNested()
    result = await checkout.execute(text("SELECT 7"))
    print(result.scalar(), await checkout.runSync(lambda raw: raw.dialect.name))
    await nested.rollback()
    await transaction.commit()
except BaseException:
    await checkout.invalidate()
    raise
finally:
    await checkout.close()
```

### ThreadedTransaction

`ThreadedTransaction(transaction: sqlalchemy.engine.Transaction, worker: ThreadedWorker)` retains transaction and worker. `await commit()` and `await rollback()` settle blocking control on that same thread and return `None`. No independent transaction or savepoint API.

```text
async def commit(self) -> None:
async def rollback(self) -> None:
```

```python
checkout = await threaded.connect()
try:
    transaction = await checkout.begin()
    try:
        await checkout.execute(text("SELECT 1"))
    except BaseException:
        await transaction.rollback()
        raise
    else:
        await transaction.commit()
finally:
    await checkout.close()
```

### ThreadedResult

`ThreadedResult(result: CursorResult[Any])` buffers and closes the original cursor on the worker. Public attributes are `rowcount` and `inserted_primary_key`; the latter is a tuple for single-row inserts or `None`. `mappings()` exposes buffered rows and `scalar()` a first value or `None`. No new driver calls or live cursor are exposed.

```text
def mappings(self) -> Iterable[Mapping[str, Any]]:
def scalar(self) -> object:
```

```python
async with threaded.begin() as checkout:
    result = await checkout.execute(text("SELECT 7 AS score"))
    print(list(result.mappings()))  # [{"score": 7}]
    scalar_result = await checkout.execute(text("SELECT 7"))
    print(scalar_result.scalar())  # 7
```

### ThreadedWorker

`ThreadedWorker()` prepares a lazy single-thread executor. `run(operation, *, on_cancel=None)` awaits a no-argument callable, returns its value and copies context. Optional cleanup receives a late result on the same worker after caller cancellation. `close()` waits for work/shutdown, returns `None` and is idempotent; `run()` after closure raises `RuntimeError`.

```text
async def run[T](self, operation: Callable[[], T], *, on_cancel: Callable[[T], None] | None=None) -> T:
async def close(self) -> None:
```

```python
worker = ThreadedWorker()
try:
    value = await worker.run(lambda: sum([3, 4]))
    print(value)  # 7
finally:
    await worker.close()
```

## RedshiftDialect

Subclass of the official dialect, loaded when `sqlalchemy-redshift` is installed; the symbol is `None` without that package. Connection URL construction registers it for Redshift.

Own flags are `insert_returning=False`, `update_returning=False`, `delete_returning=False`, `preexecute_autoincrement_sequences=False`, `postfetch_lastrowid=False`, `supports_statement_cache=False` and `use_insertmanyvalues_wo_returning=True`. Generated IDENTITY keys are not promised.

`has_table(self, connection: sqlalchemy.engine.Connection, table_name: str, schema: str | None = None, **_kw: object) -> bool` queries `svv_tables` by current database, explicit/current schema and exact name. Schema/name are bound values and SQLAlchemy reflection caching applies. It does not interpolate identifiers or enumerate the entire catalog.

Use the existing Redshift `ThreadedEngine` as `redshift_engine`.

```python
async with redshift_engine.begin() as checkout:
    present = await checkout.runSync(
        lambda raw: raw.dialect.has_table(raw, "products", schema="sales"),
    )
    print(present)
```

## ConnectionManagerProvider

`register(self) -> None` registers `IConnectionManager → ConnectionManager` as a singleton. `async boot(self) -> None` resolves it and calls `ConnectionResolver.setManager(manager)` so builders/models use the same service. Database settings alone do not pin `DB`: the ORM provider registers `IQueryBuilder` and pins the facade.

Controllers do not call these methods; normal application boot does. Install a resolver deliberately for isolated builder tools, avoiding global replacement inside concurrent requests.

This is a lifecycle check with an isolated test application `app`. In the running application the framework performs these steps.

```python
from orionis.database.provider import ConnectionManagerProvider

provider = ConnectionManagerProvider(app)
provider.register()
await provider.boot()
manager = await app.make(IConnectionManager)
print(manager.getDefaultName())
```

## SchemaProvider

`SchemaProvider` (`orionis.database.schema_provider`) implements `register(self) -> None`, registering `ISchema → Schema` with **transient** lifetime. Each resolution gets a new instance because `Schema` retains explicit connection selection. This lifetime prevents one schema consumer's selection from leaking to another. Registration neither runs migrations nor creates tables.

This is a lifecycle check with an isolated test application `app`. In the running application the framework performs these steps.

```python
from orionis.database.schema_provider import SchemaProvider
from orionis.database.contracts.schema import ISchema

provider = SchemaProvider(app)
provider.register()
schema = await app.make(ISchema)
print(type(schema).__name__)
```

## QueryBuilderProvider

`QueryBuilderProvider` (`orionis.orm.provider`) implements `register(self) -> None`, registering singleton `IQueryBuilder → QueryBuilder`, and `async boot(self) -> None`, awaiting `DB.pin()` to bind the gateway to the facade. Shared gateway selection is safe because `connection()` returns another gateway and `table()` a fresh builder; this does not make mutable builders safe to share between tasks. Normal application boot runs these methods: do not invoke them per request.

This is a lifecycle check with an isolated test application `app`. In the running application the framework performs these steps.

```python
from orionis.orm.provider import QueryBuilderProvider
from orionis.support.facades import DB

provider = QueryBuilderProvider(app)
provider.register()
await provider.boot()
query = DB.table("runtime_notes")
print(query.toSql())
```

## Exceptions

All derive from `DatabaseException(Exception)` and can be imported from `orionis.database`.

| Class | Trigger | Useful action |
|---|---|---|
| `ConnectionNotFoundException` | Unregistered name. | Check selection and provider registration. |
| `UnsupportedDriverException` | Missing/unknown driver. | Use one of the six actual identifiers. |
| `MissingDatabaseDependencyException` | Optional package/dialect missing. | Install the indicated extra in the same environment. |
| `QueryException` | Invalid plan, failed SQL or engine cleanup. | Check query/schema and context; never expose values. |
| `TransactionException` | No level, wrong task, unsupported nesting or control failure. | Correct task/levels; verify outcomes before retrying. |
| `MigrationNotFoundException` | Recorded migration has no matching file. | Restore the file and review migration history. |

Sanitized SQL errors retain the connection name and SQLAlchemy exception class, omitting SQL, bindings and driver messages. Configuration entities can also raise `TypeError` or `ValueError` before database access. Cancellation retains `asyncio.CancelledError` and does not prove server-side commit rollback.

## Run the adapter exercise

The adapter is an integration API; ordinary applications should keep using `DB` or `Connection`. Save this complete, native command as `app/console/commands/database_adapters_demo_command.py`. It demonstrates the adapter with synchronous SQLite, not a real Redshift or Oracle connection.

```python
"""Exercise engine hooks and worker adapters using SQLite only."""

from orionis.console.base import BaseCommand


from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine

from orionis.database.dialect import (
    build_engine_url,
    configure_engine,
    engine_options,
    missing_dependency_error,
    resolve_driver,
)
from orionis.database import SQLCompiler
from orionis.orm.query.expressions import SelectPlan
from orionis.orm.schema.table import TableDefinition
from orionis.database.threaded.engine import ThreadedEngine
from orionis.database.threaded.worker import ThreadedWorker


class DatabaseAdaptersDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "db:adapters-context-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self) -> int:
        """Check native and worker-backed lifecycles without external services.

        Returns
        -------
        int
            Print successful scalar and buffered-row checks, then close resources.
        """
        settings = {
            "driver": "sqlite",
            "database": ":memory:",
            "foreign_key_constraints": True,
        }
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"driver={resolve_driver(settings)}")  # noqa: T201
        hint = missing_dependency_error("pgsql", ImportError("asyncpg"))
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"dependency_hint={'orionis[pgsql]' in str(hint)}")  # noqa: T201
        native = create_async_engine(
            build_engine_url(settings),
            **engine_options(settings),
        )
        configure_engine(native, settings)
        try:
            async with native.begin() as connection:
                result = await connection.execute(text("SELECT 1"))
                # Print only synthetic demonstration results through the CLI output
                # stream.
                print(f"native_scalar={result.scalar_one()}")  # noqa: T201
                await connection.execute(
                    text("CREATE TABLE reflected_notes (id INTEGER PRIMARY KEY)"),
                )
                compiler = SQLCompiler(driver="sqlite")
                sources = compiler.reflectionSources(
                    SelectPlan(TableDefinition(name="reflected_notes")),
                )
                reflected = await connection.run_sync(
                    lambda raw: compiler.forConnection(raw, sources),
                )
                # Print only synthetic demonstration results through the CLI output
                # stream.
                print(f"reflection_sources={sources == (('reflected_notes', None),)}")  # noqa: T201
                # Print only synthetic demonstration results through the CLI output
                # stream.
                print(f"reflection_isolated={reflected is not compiler}")  # noqa: T201
                compiler.invalidateReflection()
        finally:
            await native.dispose()
        threaded = ThreadedEngine(
            create_engine(
                build_engine_url(settings, sync=True),
                **engine_options(settings, sync=True),
            ),
            name="sqlite-adapter-demo",
        )
        try:
            async with threaded.begin() as connection:
                result = await connection.execute(text("SELECT 7 AS value"))
                # Print only synthetic demonstration results through the CLI output
                # stream.
                print(f"threaded_scalar={result.scalar()}")  # noqa: T201
                rows = await connection.execute(text("SELECT 7 AS value"))
                # Print only synthetic demonstration results through the CLI output
                # stream.
                print(  # noqa: T201
                    (
                        "buffered_rows="
                        f"{[dict(row) for row in rows.mappings()] == [{'value': 7}]}"
                    ),
                )
                # Print only synthetic demonstration results through the CLI output
                # stream.
                print(  # noqa: T201
                    (
                        "threaded_dialect="
                        f"{await connection.runSync(lambda raw: raw.dialect.name)}"
                    ),
                )
            connection = await threaded.connect()
            try:
                transaction = await connection.begin()
                await transaction.rollback()
                await connection.invalidate()
            finally:
                await connection.close()
        finally:
            await threaded.dispose()
        worker = ThreadedWorker()
        try:
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"worker_result={await worker.run(lambda: sum(range(10)))}")  # noqa: T201
        finally:
            await worker.close()
        return 0
```

```shell
uv run orionis db:adapters-context-demo
```

```text
driver=sqlite
dependency_hint=True
native_scalar=1
reflection_sources=True
reflection_isolated=True
threaded_scalar=7
buffered_rows=True
threaded_dialect=sqlite
worker_result=45
```

## Compiler reflection and batch helpers

These public helpers are used by connection integrations. The normal `Connection` execution path selects the physical checkout and performs reflection through it when a name-only table needs physical type adapters. Do not replace this with a different connection: temporary tables and visible schemas can differ.

| Signature | Contract |
| --- | --- |
| `invalidateReflection() -> None` | Discard cached checkout catalogs after DDL or namespace changes; subsequent execution can reflect again. |
| `reflectionSources(plan) -> tuple[tuple[str, str \| None], ...]` | Collect unique logical name-only sources from SELECT/INSERT/UPDATE/DELETE, joins and nested plans; no SQL is executed by this inspection. |
| `forConnection(connection, sources) -> SQLCompiler` | Accept a live synchronous SQLAlchemy checkout, reflect physical columns and return a compiler isolated for that checkout. Async integrations call it through the checkout's supported synchronous bridge. |
| `hasMixedInsertColumns(plan: InsertPlan) -> bool` | Detect differing row-key sets in a multi-row INSERT. |
| `supportsBatchInsert(plan: InsertPlan) -> bool` | Precheck multiple same-shaped rows without SQLAlchemy expression values; this does not execute them or prove all backend batch features. |

The adapter command above demonstrates the synchronous bridge against a real in-memory SQLite catalog. `Connection.toSql()` and ordinary standalone `compile*()` previews do not perform that live reflection. `ThreadedResult.scalar()` and `mappings()` consume their buffered result: obtain a separate result for each consumption, as the command does.
