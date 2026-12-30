---
title: "Fachada DB"
description: "Los once métodos públicos del gateway DB: firmas, parámetros, resultados, errores y ejemplos."
editUrl: true
lastUpdated: false
---

La fachada `DB` es la entrada de consultas de la aplicación sin modelo. Resuelve un gateway respaldado por el gestor de conexiones registrado. No representa un modelo ORM ni una conexión física SQL. Utilízala después del arranque, por ejemplo dentro de un comando o controlador invocado por Orionis.

Parte del [proyecto existente](/es/database#database-demo). Este capítulo crea su propio archivo SQLite temporal y una conexión nombrada. No requiere modelo, migración ni tabla existente y no modifica la base predeterminada.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

## Distinguir gateway, builder y conexión

| Entrada | Objeto / resultado |
| --- | --- |
| `await DB.resolve()` o `IQueryBuilder` inyectado | Gateway singleton de la aplicación. |
| `DB.connection(name)` | Gateway nuevo restringido al nombre registrado; no modifica el predeterminado. |
| `DB.table(name, alias=None, connection=None)` | `IRawQueryBuilder` nuevo, todavía sin ejecutar SQL. |
| `manager.connection(name)` | `IConnection` nativa cacheada que gestiona adquisiciones y transacciones. |
| `await db.select(sql, bindings)` | `list[dict]` materializada para SQL escrito a mano. |
| `await db.execute(sql, bindings)` | Conteo del driver; no devuelve un registro nuevo ni un ID portable de inserción. |
| `await db.statement(sql, bindings)` | `bool` de éxito cuando no se necesita el resultado. |

En código de aplicación inyecta `IQueryBuilder` desde `orionis.orm.contracts.query_builder` o utiliza `DB`; no hace falta otro proveedor. Inyecta `IConnectionManager` cuando necesites gestionar el registro o ciclo de vida de las conexiones. Una llamada Python directa no inyecta argumentos automáticamente.

```python
from orionis.support.facades import DB

gateway = await DB.resolve()
print(gateway.getDefaultName())
```

## Precedencia de conexiones

Los métodos raw `select(sql, bindings=None, name=None)`, `execute(...)` y `statement(...)` aceptan un `name` explícito que prevalece sobre el gateway. `table(name, *, alias=None, connection=None)` utiliza `connection`. Si se omite, el builder captura el nombre del gateway, la conexión de migración activa o el predeterminado del gestor **al construirse**. Cambiar después el predeterminado no redirige ese builder existente.

Entrar en una transacción nombrada no cambia la conexión de otras llamadas `DB` sin nombre. Conserva el mismo gateway para cada consulta participante. `setDefaultName(name)` cambia el predeterminado del gestor para otros consumidores; no lo uses para enrutar tenants por petición. `connection(name)` devuelve un gateway restringido.

`DB.getDefaultName() -> str` devuelve el nombre predeterminado actual. `DB.setDefaultName(name: str) -> None` lo cambia globalmente en el gestor. `DB.connection("missing")` puede construir un gateway antes de comprobar su registro; al resolverlo mediante una operación se lanza `ConnectionNotFoundException`. Construir una consulta puede lanzar `InvalidQueryException`; los fallos SQL pueden convertirse en `QueryException` saneada y los fallos de propiedad/control transaccional utilizan `TransactionException`. No expongas SQL, parámetros ni credenciales en respuestas públicas.

Cambia el valor predeterminado compartido únicamente en una inicialización aislada, antes de atender peticiones.

```python
original = DB.getDefaultName()
try:
    DB.setDefaultName("docs_queries")
    print(await DB.table("products").count())
finally:
    DB.setDefaultName(original)
```

## Nombres de tablas y columnas tipadas

`table()` acepta un nombre lógico, incluido `"sales.products"`, o un `TableDefinition` con columnas declaradas. El compilador conserva el schema y aplica los prefijos al componente tabla. SQL escrito a mano utiliza los identificadores físicos indicados. El alias SQL es independiente; cualifica las referencias de forma coherente.

Los builders de tablas nombradas reflejan los tipos temporales físicos sobre la conexión ejecutora. Las declaraciones SQLite `DATE`, `TIME`, `DATETIME` y `TIMESTAMP` pueden devolver fechas, horas o datetimes locales de la aplicación. El texto y expresiones sin tipo conservan su representación nativa. Una fecha/hora aislada conserva su valor civil; un datetime Python sin columna tipada se enlaza como hora local sin offset. SQL escrito a mano sigue las reglas del motor.

Un `TableDefinition` explícito proporciona tipos sin depender de la inferencia del catálogo de una tabla nombrada. Con la aplicación arrancada, este helper completo puede guardarse en `app/services/event_queries.py`; presupone una tabla existente `events(occurred_at)` y no la crea:

```python
"""Query an existing event table with an explicit datetime column type."""

from datetime import datetime

from orionis.orm import DateTime
from orionis.orm.schema import TableDefinition
from orionis.support.facades import DB
from orionis.support.types.collection import Collection

EVENTS = TableDefinition(name="events", columns={"occurred_at": DateTime()})


async def events_from(start: datetime) -> Collection[dict[str, object]]:
    """Return events at or after an application datetime.

    Parameters
    ----------
    start : datetime
        Lower bound for the existing event table.

    Returns
    -------
    Collection[dict[str, object]]
        Matching typed rows for the caller.
    """
    return await DB.table(EVENTS).where("occurred_at", ">=", start).get()
```

Los metadatos se reutilizan en la conexión adquirida hasta que cambios de catálogo/search path los invalidan. Un wildcard sigue las columnas visibles; una columna oculta accesible por el motor puede pedirse explícitamente. El SQL final puede diferir de la vista previa. Un binario leído por nombre no se deserializa implícitamente como pickle; decodifica solo almacenamiento tipado y de confianza.

## Control transaccional

`transaction(name=None)` → `ITransaction`; `await beginTransaction(name=None)`, `await commit(name=None)`, `await rollback(name=None)` → `None`.

Mantén conexión y tarea. Consulta el [ejemplo transaccional completo](/es/database/transactions). No cierres el singleton de la aplicación después de una petición; cierra solo recursos propios.

<!-- Preserve established links to this chapter. -->

```python
async with DB.transaction("docs_queries"):
    count = await DB.connection("docs_queries").table("products").count()
    print(count)

await DB.beginTransaction("docs_queries")
try:
    await DB.connection("docs_queries").table("notes").insert({"body": "Draft"})
except BaseException:
    await DB.rollback("docs_queries")
    raise
else:
    await DB.commit("docs_queries")
```

<a id="selección-de-conexión-y-tabla"></a>
<a id="connection"></a>
<a id="table"></a>
<a id="getdefaultname"></a>
<a id="setdefaultname"></a>
<a id="sql-parametrizado"></a>
<a id="select"></a>
<a id="execute"></a>
<a id="statement"></a>
<a id="control-de-transacciones"></a>
<a id="transaction"></a>
<a id="begintransaction"></a>
<a id="commit"></a>
<a id="rollback"></a>
<a id="inyección-y-construcción"></a>
<a id="db"></a>
<a id="querybuilder"></a>

## Preparar datos reutilizables

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Crea `app/services/query_demo.py` con este módulo completo. Los siguientes capítulos de consultas lo reutilizan. Su nombre de conexión está reservado para el ejercicio y rechaza sustituir un registro existente. Ejecuta cada comando mediante una nueva invocación CLI.

<a id="query-demo-data"></a>

```python
"""Prepare isolated SQLite data for the database query chapters."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.database.contracts import IConnectionManager
from orionis.orm.contracts.query_builder import IQueryBuilder
from orionis.support.facades import DB


@asynccontextmanager
async def query_demo_database(
    manager: IConnectionManager,
) -> AsyncIterator[IQueryBuilder]:
    """Yield a named gateway with synthetic tables and dispose its database.

    Parameters
    ----------
    manager : IConnectionManager
        Application registry supplied by the container.

    Yields
    ------
    IQueryBuilder
        Gateway restricted to the temporary demonstration connection.
    """
    name = "docs_queries"
    if manager.hasConnection(name):
        message = "The demonstration connection name is already registered."
        raise ValueError(message)
    with TemporaryDirectory(prefix="orionis-query-demo-") as directory:
        manager.addConnection(
            name,
            {
                "driver": "sqlite",
                "database": str(Path(directory) / "queries.sqlite"),
                "prefix": "",
            },
        )
        connection = manager.connection(name)
        try:
            await connection.statement(
                (
                    "CREATE TABLE categories (id INTEGER PRIMARY KEY, name TEXT "
                    "NOT NULL, parent_id INTEGER)"
                ),
            )
            await connection.statement(
                (
                    "CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT "
                    "NOT NULL, price INTEGER NOT NULL DEFAULT 0, stock INTEGER "
                    "NOT NULL DEFAULT 0, reserved INTEGER NOT NULL DEFAULT 0, "
                    "active BOOLEAN NOT NULL DEFAULT 1, category_id INTEGER, "
                    "description TEXT DEFAULT 'fallback', created_at DATETIME)"
                ),
            )
            await connection.statement(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)",
            )
            for category in (
                {"id": 1, "name": "Books", "parent_id": None},
                {"id": 2, "name": "Accessories", "parent_id": 1},
                {"id": 3, "name": "Unused", "parent_id": None},
            ):
                await connection.execute(
                    (
                        "INSERT INTO categories (id, name, parent_id) VALUES (:id, "
                        ":name, :parent_id)"
                    ),
                    category,
                )
            records = (
                (1, "Orionis kit", 20, 5, 1, True, 1, None),
                (2, "Python guide", 15, 0, 0, True, 1, "paper"),
                (3, "Orionis pro", 100, 8, 2, False, 2, "digital"),
                (4, "Plain pack", 5, 2, 3, False, None, None),
            )
            for (
                identifier,
                title,
                price,
                stock,
                reserved,
                active,
                category_id,
                description,
            ) in records:
                await connection.execute(
                    (
                        "INSERT INTO products (id, name, price, stock, reserved, "
                        "active, category_id, description, created_at) VALUES (:id, "
                        ":name, :price, :stock, :reserved, :active, :category_id, "
                        ":description, :created_at)"
                    ),
                    {
                        "id": identifier,
                        "name": title,
                        "price": price,
                        "stock": stock,
                        "reserved": reserved,
                        "active": active,
                        "category_id": category_id,
                        "description": description,
                        "created_at": "2026-01-01 12:00:00",
                    },
                )
            yield DB.connection(name)
        finally:
            await manager.disconnect(name)
```

El archivo temporal solo contiene las tablas ficticias del ejemplo. Se elimina después de cerrar su conexión; no se eliminan ni vacían bases de la aplicación. Es un fixture de aprendizaje, no un patrón de gestión de conexiones de producción.

Guarda `app/console/commands/db_facade_demo_command.py`:

```python
"""Check db:facade-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from datetime import datetime
from orionis.support.facades import DB

ACTIVE_FILTER = True


class DbFacadeDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:facade-demo"
    description: str = "Run the isolated db:facade-demo example."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Execute the documented example with an application-managed connection.

        Parameters
        ----------
        manager : IConnectionManager
            Native connection registry supplied by the application container.

        Returns
        -------
        int
            Return zero after completing the demonstration.
        """
        async with query_demo_database(manager) as db:
            before = DB.getDefaultName()
            rows = await db.select(
                "SELECT id FROM products WHERE stock > :minimum ORDER BY id",
                {"minimum": 0},
            )
            self.writeLine(f"raw_ids={[row['id'] for row in rows]}")
            items = (
                await db.table("products")
                .where("active", ACTIVE_FILTER)
                .orderBy("id")
                .get()
            )
            self.writeLine(f"builder_ids={[row['id'] for row in items]}")
            self.writeLine(
                (
                    "gateway_is_not_connection="
                    f"{db is not manager.connection('docs_queries')}"
                ),
            )
            self.writeLine(f"default_unchanged={before == DB.getDefaultName()}")
            typed = await db.table("products").where("id", 1).first()
            self.writeLine(
                f"reflected_datetime={isinstance(typed['created_at'], datetime)}",
            )
        return 0
```

```shell
uv run orionis db:facade-demo
```

Salida esperada:

```text
raw_ids=[1, 3, 4]
builder_ids=[1, 2]
gateway_is_not_connection=True
default_unchanged=True
reflected_datetime=True
```
