---
title: "API de conexiones y compilación"
description: "Contratos y referencia completa de Connection, InsertResult, SQLCompiler, dialectos, adaptadores y errores."
editUrl: true
lastUpdated: false
---

Ejecuta los módulos siguientes como comandos de la aplicación actual: guárdalos en su directorio de comandos configurado (normalmente `app/console/commands/`) y utiliza la firma indicada con `uv run orionis`. Los directorios temporales contienen solo recursos del ejercicio; no son otra aplicación y no sustituyen bootstrap, conexiones o discos actuales.

Empieza con [el entorno instalado](/es/database#database-demo). Esta referencia avanzada distingue `Connection` directa del gateway `DB`. Guarda el comando completo como `app/console/commands/database_runtime_demo_command.py`; solo crea una tabla en memoria y se ejecuta dentro de la aplicación actual y no necesita modelos ni migración.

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

Las trece comprobaciones deben mostrar `OK`; un fallo lanza un error. La base se destruye al desconectarse. Las firmas siguientes son referencia, no clases nuevas para copiar.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

## Connection

```text
Connection(name: str, config: dict[str, Any])
```

Los métodos siguientes pertenecen a la conexión directa. Ejecuta SQL con bindings de nombre o utiliza objetos de planes reales. Devuelven datos propios del framework; `select()` materializa una lista de diccionarios. El comando anterior demuestra el ciclo de vida. Las operaciones SQL llevan `await`; compilar e inspeccionar no.

En los fragmentos siguientes reutiliza las importaciones, `table`, `plan`, `compiler` y `connection` del comando anterior. Ejecuta un fragmento cada vez después de crear la tabla temporal e insertar la primera nota.

```python
from orionis.database import Connection

standalone = Connection("scratch", {"driver": "sqlite", "database": ":memory:"})
try:
    print(await standalone.select("SELECT 1 AS ready"))
finally:
    await standalone.disconnect()
```

Solo para una prueba aislada que controla el resolver y la fachada. El arranque normal de proveedores ya realiza ambos pasos.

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

Devuelve el nombre registrado como str, sin E/S ni validación de conectividad.

```python
label = connection.getName()
print(label)  # runtime_docs
```

### supportsUniqueConstraints()

```text
def supportsUniqueConstraints(self) -> bool:
```

Devuelve False para Redshift y True para los otros cinco drivers. Es una capacidad del backend, no una inspección de restricciones de una tabla.

```python
can_enforce = connection.supportsUniqueConstraints()
print(can_enforce)  # True
```

<a id="connection-tosql"></a>

### toSql()

```text
def toSql(self, plan: SelectPlan, *, literal_binds: bool = False) -> str:
```

Disponible en `Connection` y su contrato `IConnection`. Compila un plan SELECT de forma síncrona, sin `await`, ejecución de SQL ni cambios en el plan. Usa el dialecto y el prefijo de tablas configurados; si ya existe un engine reutiliza su dialecto y, en caso contrario, carga el dialecto configurado sin crear un engine ni abrir una conexión a la base de datos.


`literal_binds=False` conserva los placeholders nativos y expande parámetros como las listas de `IN`. `literal_binds=True` representa los valores compatibles con el escape del dialecto. La cadena devuelta no contiene un mapping de bindings separado ni resultados. La salida literal puede revelar datos sensibles y no sustituye la ejecución parametrizada.

Los fallos de compilación o representación literal lanzan `QueryException`; la ausencia de dependencias del dialecto lanza `MissingDatabaseDependencyException`, incluido el dialecto opcional de Redshift. No se comprueba la disponibilidad de la base de datos ni la existencia de la tabla. Compila las cláusulas suministradas tal como están; usa [`toSql()` del builder](/es/database/query-builder#api-tosql) para preparar los scopes de modelos y sus filtros de eliminación lógica. Consulta el [comando nativo de planes](/es/database/query-plans#plan-to-sql).

```python
sql = connection.toSql(plan, literal_binds=False)
print(sql)
```

### select()

```text
async def select(self, query: SelectPlan | str, bindings: Mapping[str, Any] | None=None) -> list[dict[str, Any]]:
```

Acepta SelectPlan o SQL str. bindings es un Mapping opcional sólo para SQL; se ignora con planes. Devuelve list[dict[str, Any]], vacía sin filas. Consume resultados antes de liberar la conexión.

```python
rows = await connection.select(plan)
print([row["name"] for row in rows])
```

### insert()

```text
async def insert(self, plan: InsertPlan) -> InsertResult:
```

Requiere InsertPlan con una o varias filas y devuelve InsertResult. Una fila puede devolver la primera clave primaria si el driver la proporciona; lotes no devuelven clave. PostgreSQL cuenta RETURNING del lote; SQL Server adapta OUTPUT cuando rowcount es negativo. Plan sin filas produce QueryException.

```python
draft = InsertPlan(table, [{"name": "Draft"}])
created = await connection.insert(draft)
print(created.last_insert_id, created.row_count)
```

### tryBatchUpsert()

```text
async tryBatchUpsert(plan: InsertPlan) -> bool
```

Intenta una escritura por lote en SQLite o PostgreSQL mediante el [compilador de upsert](#compile-batch-upsert). Un plan vacío devuelve `True` de inmediato. El método devuelve `False` si el driver o servidor no admite la operación, si hay una transacción abierta por el llamador o tras revertir un rechazo recuperable de filas. El llamador puede optar entonces por escrituras individuales. Los demás fallos se propagan. Evita reintentos automáticos si no sabes si se confirmó la operación.

La [caché de base de datos](/es/cache/api-reference#backend-multiset) utiliza este método para reemplazar valores por lotes. Para una inserción normal que devuelva el número de filas afectadas, usa `insert()`.

```python
batch = InsertPlan(table, [{"id": 1, "name": "Guide"}, {"id": 2, "name": "Map"}])
applied = await connection.tryBatchUpsert(batch)
print(applied)
```

### update()

```text
async def update(self, plan: UpdatePlan) -> int:
```

Requiere UpdatePlan con values no vacío; devuelve int del driver. Sin wheres actualiza toda la tabla. El recuento puede incluir coincidencias sin cambios; no es un guard contra updates masivos.

```python
change = UpdatePlan(table, {"name": "Guide"}, [WhereClause("id", value=1)])
changed = await connection.update(change)
print(changed)
```

### delete()

```text
async def delete(self, plan: DeletePlan) -> int:
```

Requiere DeletePlan y devuelve int del driver. Sin wheres elimina toda la tabla. No dispara eventos ni realiza soft delete de modelos.

```python
removal = DeletePlan(table, [WhereClause("id", value=1)])
removed = await connection.delete(removal)
print(removed)
```

### scalar()

```text
async def scalar(self, plan: SelectPlan) -> Any:
```

Acepta SelectPlan, no SQL crudo. Devuelve primera columna de primera fila o None; no transforma automáticamente en count ni limita el plan.

```python
count = SelectPlan(table=table, aggregate=AggregateClause(AggregateFunction.COUNT))
print(await connection.scalar(count))
```

### execute()

```text
async def execute(self, sql: str, bindings: Mapping[str, Any] | None=None) -> int:
```

SQL str y bindings Mapping opcional; devuelve rowcount como int (incluido -1). No devuelve identidad de INSERT.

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

SQL str y bindings Mapping opcional; descarta resultados y devuelve True después de ejecución y limpieza correctas.

```python
created = await connection.statement("CREATE TABLE scratch_tags (name TEXT)")
print(created)
```

### createTable()

```text
async def createTable(self, table: TableDefinition, *, if_not_exists: bool=True) -> bool:
```

Requiere TableDefinition y acepta if_not_exists=True sólo por palabra clave. Aplica prefijo. Comprueba existencia al crear; si ya existe y checkfirst está activo la conserva. Devuelve True. No convierte una tabla existente a la definición nueva. SQLite usa BEGIN IMMEDIATE sólo en su transacción temporal propia.

```python
created = await connection.createTable(table, if_not_exists=True)
print(created)
```

### dropTable()

```text
async def dropTable(self, name: str, schema: str | None=None, *, if_exists: bool=True) -> bool:
```

Nombre lógico str, schema=None opcional e if_exists=True por palabra clave. Aplica prefijo y genera DROP con protección solicitada; la sintaxis compatible depende del motor. Devuelve True al terminar. No elimina archivos de migración.

```python
removed = await connection.dropTable("runtime_notes", if_exists=True)
print(removed)
```

### begin()

```text
async def begin(self) -> None:
```

Sin argumentos. Abre transacción raíz o savepoint en la tarea actual. Devuelve None. Redshift rechaza anidamiento; estado activo heredado por otra tarea produce TransactionException.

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

Sin argumentos; confirma el nivel interno y devuelve None. Libera la conexión al terminar el último nivel. Sin transacción activa o ante error de control produce TransactionException; fallo al liberar puede producir QueryException.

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

Sin argumentos; revierte nivel interno y devuelve None. Sin nivel activo produce TransactionException. No revierte commits terminados.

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

Sin argumentos, sin E/S hasta entrar; devuelve ITransaction para async with. El contexto confirma o revierte y no suprime excepciones. Se explica en Transacciones.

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

Devuelve bool para la tarea actual: True sólo si es propietaria y quedan niveles activos. No tiene E/S ni es un chequeo de aislamiento del servidor.

```python
async with connection.transaction():
    print(connection.inTransaction())  # True
print(connection.inTransaction())  # False
```

### disconnect()

```text
async def disconnect(self) -> None:
```

Sin argumentos, async. Descarta el engine cacheado y espera dispose(); sin engine es no-op. Un uso posterior puede reconstruirlo. Dispose no sustituye commit/rollback ni cierra de forma segura trabajo concurrente activo.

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

Dataclass congelada con slots. `last_insert_id` es la primera clave generada o `None`; `row_count` es el recuento observado. No contiene todas las claves de un lote ni conserva cursor. El ejemplo completo obtiene ambos campos. Una identidad omitida en Redshift no se devuelve; proporciona una clave desde el cliente si tu modelo necesita conocerla inmediatamente.

```python
from orionis.database.entities.result import InsertResult

expected = InsertResult(last_insert_id=1, row_count=1)
print(expected.row_count)  # 1
```

## SQLCompiler

```text
SQLCompiler(prefix: str = "", *, driver: str | None = None) -> None
```

Los métodos `compile*()` convierten definiciones y planes en objetos SQLAlchemy sin ejecutar la sentencia. El compilador conserva metadatos por instancia, aplica prefijos y selecciona tipos, identidades y locks según el driver. La compilación independiente básica no consulta catálogos; los métodos de reflexión con checkout vivo descritos abajo sí pueden realizar esa E/S.

Estos ejemplos reciben `table = demo_table()`. Utiliza el mismo compilador para que comparta su caché de metadatos; un constructor nuevo empieza sin tablas cacheadas.

```python
compiler = SQLCompiler(driver="sqlite")
print(compiler.compileSelect(plan))
```

### compileSelect()

```text
def compileSelect(self, plan: SelectPlan) -> Select[Any] | CompoundSelect:
```

Devuelve Select[Any] o CompoundSelect a partir de SelectPlan, incluidos joins, subconsultas, agrupaciones y uniones. COUNT(*) sobre distinct/grupos/uniones utiliza una consulta derivada. Fuentes, columnas, cláusulas o locks no válidos producen QueryException.

```python
statement = compiler.compileSelect(plan)
print(statement)
```

### supportsBatchInsert()

```text
def supportsBatchInsert(plan: InsertPlan) -> bool:
```

Método estático. True sólo para varias filas con las mismas claves, formas compatibles y sin valores ClauseElement. False para una sola fila o formas no aptas. Es una comprobación de forma, no de conectividad ni de límites de parámetros del servidor.

```python
batch = InsertPlan(table, [{"id": 1, "name": "Guide"}, {"id": 2, "name": "Map"}])
print(compiler.hasMixedInsertColumns(batch))  # False
print(compiler.supportsBatchInsert(batch))  # True
```

### compileInsert()

```text
def compileInsert(self, plan: InsertPlan, *, parameterized: bool=False) -> Insert:
```

Requiere InsertPlan no vacío. parameterized=False incorpora valores al objeto de sentencia; True deja valores para bindings de ejecución. PostgreSQL parametrizado añade RETURNING 1 para contar filas reales de lotes. No hay ejecución ni identidad hasta ejecutar.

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

Construye una sentencia `ON CONFLICT` sin ejecutarla. SQLite y PostgreSQL requieren una lista no vacía de filas uniformes, una clave primaria simple declarada y al menos otra columna declarada. Un conflicto actualiza los campos enviados que no forman parte de la clave. Los dialectos incompatibles o las filas con estructura inválida producen `QueryException`.

```python
batch = InsertPlan(table, [{"id": 1, "name": "Guide"}, {"id": 2, "name": "Map"}])
statement = compiler.compileBatchUpsert(batch)
print(statement)
```

### compileUpdate()

```text
def compileUpdate(self, plan: UpdatePlan) -> Update:
```

Requiere values no vacío o produce QueryException. Construye UPDATE con condiciones; sin condiciones modifica toda la tabla. Devuelve Update.

```python
change = UpdatePlan(table, {"name": "Guide"}, [WhereClause("id", value=1)])
print(compiler.compileUpdate(change))
```

### compileDelete()

```text
def compileDelete(self, plan: DeletePlan) -> Delete:
```

Construye Delete con condiciones; sin condiciones elimina toda la tabla. No hace soft delete ni eventos. Referencias inválidas producen QueryException.

```python
removal = DeletePlan(table, [WhereClause("id", value=1)])
print(compiler.compileDelete(removal))
```

### compileCreateTable()

```text
def compileCreateTable(self, definition: TableDefinition, *, if_not_exists: bool=True) -> Executable:
```

Requiere TableDefinition; if_not_exists=True solicita protección de existencia. Devuelve Executable con definición de tipos, PK/unique/FK e índices. Los tipos desconocidos producen QueryException y dependencias opcionales pueden producir MissingDatabaseDependencyException. La compatibilidad final depende del dialecto.

```python
ddl = compiler.compileCreateTable(table, if_not_exists=True)
print(ddl)
```

### compileDropTable()

```text
def compileDropTable(self, name: str, schema: str | None=None, *, if_exists: bool=True) -> Executable:
```

Nombre lógico, schema=None e if_exists=True; devuelve Executable para DROP aplicando prefijo. No elimina metadatos persistidos ni registros de migraciones.

```python
ddl = compiler.compileDropTable("runtime_notes", if_exists=True)
print(ddl)
```

## Funciones de dialecto

Se encuentran en `orionis.database.dialect`. Se documentan para integraciones; la conexión las aplica normalmente por ti. `sync=False` selecciona la ruta de consultas y `sync=True` su conector bloqueante correspondiente.

### resolve_driver()

```text
def resolve_driver(config: dict[str, Any]) -> str:
```

Lee driver, recorta espacios y normaliza minúsculas; devuelve str de uno de los seis motores o lanza UnsupportedDriverException. No valida el resto de campos.

Usa las importaciones del ejercicio de adaptadores de esta página. Para los ejemplos de conexión reutiliza su motor `threaded` antes de liberarlo.

```python
settings = {"driver": "sqlite", "database": ":memory:"}
print(resolve_driver(settings))  # sqlite
```

### missing_dependency_error()

```text
def missing_dependency_error(driver: str, cause: ImportError | NoSuchModuleError, *, sync: bool=False) -> MissingDatabaseDependencyException:
```

Devuelve una instancia de MissingDatabaseDependencyException (no la lanza) con paquete faltante e instrucción uv. cause es ImportError/NoSuchModuleError; sync selecciona el hint del conector bloqueante.

```python
cause = ImportError("asyncpg")
hint = missing_dependency_error("pgsql", cause)
print("orionis[pgsql]" in str(hint))  # True
```

### build_engine_url()

```text
def build_engine_url(config: dict[str, Any], *, sync: bool=False) -> URL:
```

Devuelve sqlalchemy.URL para config. Usa database en SQLite e ignora url; aplica prioridades DSN/TNS/SID/servicio de Oracle y parámetros de servidor. No abre sockets. Driver inválido produce UnsupportedDriverException. URL puede contener credenciales: no la publiques.

```python
settings = {"driver": "sqlite", "database": ":memory:"}
url = build_engine_url(settings)
print(url.drivername)  # sqlite+aiosqlite
```

### engine_options()

```text
def engine_options(config: dict[str, Any], *, sync: bool=False) -> dict[str, Any]:
```

Devuelve dict con echo=False, future=True, hide_parameters=True y opciones de backend: pool exclusivo para SQLite en memoria, ajustes PGSQL, DSN Oracle o configuración Redshift. No toma cualquier clave arbitraria del config como opción de pool.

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

Devuelve None; instala hooks de sesión sobre el engine construido. SQLite aplica PRAGMA y BEGIN explícito; MySQL configura charset/collation/modo SQL; las rutas nativas de Oracle y aioodbc protegen apertura frente a cancelación. No construye ni devuelve el engine.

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

## Adaptadores para el conector bloqueante

Estos componentes adaptan los conectores bloqueantes de Redshift y Oracle Thick, sin convertirlos en drivers async nativos. Cada checkout reserva un worker de un thread; conexiones independientes tienen workers distintos. Conexión, transacciones, ejecución, lectura y cierre se esperan sin bloquear el event loop. Una cancelación espera el trabajo y su limpieza.

No sustituyen el API de negocio de `DB`. El ejemplo final usa el mismo adaptador con SQLite síncrono para demostrar el mecanismo sin una cuenta AWS.

### ThreadedEngine

`ThreadedEngine(engine: sqlalchemy.engine.Engine, name: str = "redshift")` conserva `sync_engine` sin abrir conexiones. `connect()` abre un checkout con worker; `begin()` es un contexto async que entrega `ThreadedConnection`, confirma/revierte y libera; `dispose()` cierra conexiones inactivas en worker temporal. Los fallos SQLAlchemy se sanitizan como `QueryException`.

```text
async def connect(self) -> ThreadedConnection:
async def begin(self) -> AsyncIterator[ThreadedConnection]:
async def dispose(self) -> None:
```

Usa las importaciones del ejercicio de adaptadores de esta página. Para los ejemplos de conexión reutiliza su motor `threaded` antes de liberarlo.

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

`ThreadedConnection(connection: sqlalchemy.engine.Connection, worker: ThreadedWorker)` conserva una conexión abierta y su worker. `open(cls, engine)` es async de clase, construye ambos y recoge aperturas que terminan después de cancelar. `begin()` abre transacción raíz; `execute(statement, parameters=None)` acepta Executable SQLAlchemy y Mapping o secuencia de mappings, devolviendo resultados ya materializados. `runSync(callback, *args, **kwargs)` invoca el callback con la conexión Core como primer argumento. `invalidate()` descarta el handle del driver; `close()` libera checkout y worker, y es idempotente. `beginNested()` abre un savepoint en motores compatibles; la capa Connection normal rechaza el anidamiento para Redshift.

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

`ThreadedTransaction(transaction: sqlalchemy.engine.Transaction, worker: ThreadedWorker)` retiene transacción y worker. `await commit()` y `await rollback()` completan el control bloqueante en el mismo thread; devuelven `None`. No implementa transacción independiente ni API de savepoints.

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

`ThreadedResult(result: CursorResult[Any])` materializa y cierra el cursor original en el worker. Sus atributos públicos son `rowcount` e `inserted_primary_key`; este último es una tupla para insert de una fila o `None`. `mappings()` expone filas ya en memoria y `scalar()` primera columna o `None`. No realiza nuevas llamadas al driver ni expone cursor en vivo.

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

`ThreadedWorker()` crea un executor perezoso de un thread. `run(operation, *, on_cancel=None)` espera una función sin argumentos y devuelve su valor; copia contexto. El callback opcional de limpieza recibe el resultado tardío en el mismo worker cuando se canceló al llamador. `close()` espera trabajos y shutdown, devuelve `None` y es idempotente; `run()` después de cerrar produce `RuntimeError`.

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

Subclase del dialecto oficial cargada cuando está instalado `sqlalchemy-redshift`; sin ese paquete el símbolo vale `None`. La conexión la registra al construir la URL Redshift.

Sus flags propios son `insert_returning=False`, `update_returning=False`, `delete_returning=False`, `preexecute_autoincrement_sequences=False`, `postfetch_lastrowid=False`, `supports_statement_cache=False` y `use_insertmanyvalues_wo_returning=True`. No promete recuperar claves de IDENTITY.

`has_table(self, connection: sqlalchemy.engine.Connection, table_name: str, schema: str | None = None, **_kw: object) -> bool` consulta `svv_tables` por base actual, esquema explícito/actual y nombre exacto. Enlaza esquema/nombre como valores y usa la caché de reflexión SQLAlchemy. No escapa identificadores por interpolación ni enumera todo el catálogo.

Usa el `ThreadedEngine` de Redshift ya configurado como `redshift_engine`.

```python
async with redshift_engine.begin() as checkout:
    present = await checkout.runSync(
        lambda raw: raw.dialect.has_table(raw, "products", schema="sales"),
    )
    print(present)
```

## ConnectionManagerProvider

`register(self) -> None` registra `IConnectionManager → ConnectionManager` como singleton. `async boot(self) -> None` resuelve el gestor y llama `ConnectionResolver.setManager(manager)` para que los builders/modelos lleguen al mismo servicio. La configuración por sí sola no pinnea `DB`: el provider ORM registra `IQueryBuilder` y vincula la fachada.

No necesitas invocar estos métodos desde un controlador. El arranque normal los ejecuta. Para herramientas aisladas con builders instala deliberadamente un resolver, evitando reemplazarlo globalmente dentro de peticiones concurrentes.

Es una comprobación del ciclo de vida con una aplicación de prueba aislada `app`. En la aplicación en funcionamiento, el framework realiza estos pasos.

```python
from orionis.database.provider import ConnectionManagerProvider

provider = ConnectionManagerProvider(app)
provider.register()
await provider.boot()
manager = await app.make(IConnectionManager)
print(manager.getDefaultName())
```

## SchemaProvider

`SchemaProvider` (`orionis.database.schema_provider`) implementa `register(self) -> None`: registra `ISchema → Schema` con duración **transient**. Cada resolución obtiene una instancia nueva porque `Schema` conserva la selección de conexión explícita. Esa duración evita que una selección del esquema se filtre a otros consumidores. El provider no ejecuta migraciones ni crea tablas al registrarse.

Es una comprobación del ciclo de vida con una aplicación de prueba aislada `app`. En la aplicación en funcionamiento, el framework realiza estos pasos.

```python
from orionis.database.schema_provider import SchemaProvider
from orionis.database.contracts.schema import ISchema

provider = SchemaProvider(app)
provider.register()
schema = await app.make(ISchema)
print(type(schema).__name__)
```

## QueryBuilderProvider

`QueryBuilderProvider` (`orionis.orm.provider`) implementa `register(self) -> None`, que registra `IQueryBuilder → QueryBuilder` como singleton, y `async boot(self) -> None`, que espera `DB.pin()` para vincular el gateway a la fachada. El gateway compartido es seguro respecto a selección porque `connection()` devuelve otro gateway y `table()` un builder nuevo; no compartas por ello un builder mutable entre tareas. El arranque normal ejecuta estos métodos: no los invoques por petición.

Es una comprobación del ciclo de vida con una aplicación de prueba aislada `app`. En la aplicación en funcionamiento, el framework realiza estos pasos.

```python
from orionis.orm.provider import QueryBuilderProvider
from orionis.support.facades import DB

provider = QueryBuilderProvider(app)
provider.register()
await provider.boot()
query = DB.table("runtime_notes")
print(query.toSql())
```

## Excepciones

Todas derivan de `DatabaseException(Exception)` y son importables desde `orionis.database`.

| Clase | Cuándo aparece | Acción útil |
|---|---|---|
| `ConnectionNotFoundException` | Nombre no registrado. | Revisa selección y registro del provider. |
| `UnsupportedDriverException` | Driver ausente/no reconocido. | Usa uno de los seis identificadores reales. |
| `MissingDatabaseDependencyException` | Paquete o dialecto opcional no instalado. | Instala el extra indicado en el mismo entorno. |
| `QueryException` | Plan inválido, SQL fallido o limpieza del engine. | Revisa consulta/esquema y contexto; no expongas valores. |
| `TransactionException` | Control sin nivel, tarea ajena, anidamiento no soportado o fallo de control. | Corrige tarea/niveles; verifica resultado antes de reintentar. |
| `MigrationNotFoundException` | Migración registrada sin archivo correspondiente. | Restaura archivo y revisa el historial de migraciones. |

El saneamiento de errores SQL conserva nombre de conexión y clase del error SQLAlchemy; elimina SQL, bindings y mensaje del driver. Las entidades de configuración además pueden producir `TypeError` o `ValueError` antes de tocar la base. Cancelación conserva `asyncio.CancelledError` y no significa que el servidor haya revertido el commit.

## Ejecutar el ejercicio del adaptador

El adaptador es una API de integración; en aplicaciones normales utiliza `DB` o `Connection`. Guarda este comando nativo completo como `app/console/commands/database_adapters_demo_command.py`. Demuestra el adaptador con SQLite síncrono, no una conexión real Redshift u Oracle.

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

## Reflexión del compilador y helpers de lotes

Son helpers públicos de integración. La ejecución normal de `Connection` selecciona el checkout físico y refleja con él las tablas declaradas solo por nombre cuando necesita adaptadores de tipos físicos. No lo sustituyas por otra conexión: las tablas temporales y los esquemas visibles pueden diferir.

| Firma | Contrato |
| --- | --- |
| `invalidateReflection() -> None` | Descarta catálogos cacheados por checkout después de cambios de DDL o namespace; la siguiente ejecución puede reflejar de nuevo. |
| `reflectionSources(plan) -> tuple[tuple[str, str \| None], ...]` | Recoge nombres lógicos únicos sin columnas en SELECT/INSERT/UPDATE/DELETE, joins y subplanes; esta inspección no ejecuta SQL. |
| `forConnection(connection, sources) -> SQLCompiler` | Recibe un checkout SQLAlchemy síncrono vivo, refleja sus columnas físicas y devuelve un compilador aislado para ese checkout. La integración async utiliza su puente síncrono soportado. |
| `hasMixedInsertColumns(plan: InsertPlan) -> bool` | Detecta conjuntos de claves diferentes entre las filas de un INSERT múltiple. |
| `supportsBatchInsert(plan: InsertPlan) -> bool` | Precomprueba varias filas de igual forma sin valores de expresiones SQLAlchemy; no las ejecuta ni acredita todas las funciones batch del motor. |

El comando del adaptador demuestra el puente síncrono sobre un catálogo SQLite real en memoria. `Connection.toSql()` y los previews independientes `compile*()` no hacen esa reflexión en vivo. `ThreadedResult.scalar()` y `mappings()` consumen el resultado materializado: obtiene resultados separados, como hace el comando.
