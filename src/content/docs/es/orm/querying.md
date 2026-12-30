---
title: "Consultas con modelos"
description: "Construye consultas, recupera modelos y combina el lenguaje SQL con scopes, relaciones y persistencia."
editUrl: true
lastUpdated: false
---

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## De la consulta al modelo

`DemoRecord.query()` crea un `ModelQueryBuilder[DemoRecord]` nuevo. Las cláusulas síncronas construyen el plan; los terminales con `await` lo ejecutan. `get()` hidrata cada fila como modelo, establece su estado original, despacha `retrieved` y después carga las relaciones solicitadas. `DB.table(...)` devuelve diccionarios sin accessors, serialización del modelo, scopes globales, eventos ni visibilidad de eliminación lógica. Declarar un modelo nunca crea su tabla SQL.

Completa primero la [preparación de la aplicación y SQLite](/es/orm#orm-demo). Estas demostraciones son independientes de la migración del índice: crean una base temporal en la conexión nombrada `orm_query_demo`, conservan la conexión predeterminada y desconectan antes de eliminar el archivo. Cada invocación del CLI comienza con los mismos cuatro registros. Reserva este nombre de conexión para las demostraciones.

Para comparar con una consulta del modelo, lee dos filas directamente de una tabla de productos existente. La colección contiene filas sin convertir en modelos.

```python
from orionis.support.facades import DB

async def latest_rows():
    records = await DB.table("products").latest("id").limit(2).get()
    return records.all()
```

## Consultas directamente desde el modelo

Puedes copiar este comando completo después del helper. Sus filtros, ramas, agregados y actualización final operan en la tabla temporal.

Crea `app/console/commands/orm_query_demo_command.py`. Orionis descubre el comando y resuelve `IConnectionManager` desde el contenedor; no necesitas una ruta HTTP ni `asyncio.run`.

```python
"""Exercise model queries against isolated SQLite records."""

from app.services.orm_query_demo import DemoRecord, record_fixture
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB

ACTIVE_FILTER = True


class OrmQueryDemoCommand(BaseCommand):
    """Run the model query demonstration."""

    signature: str = "orm:query-demo"
    description: str = "Demonstrate isolated model queries"

    async def handle(self, manager: IConnectionManager) -> int:
        """Read models, branch queries and compare raw table results.

        Parameters
        ----------
        manager : IConnectionManager
            Native connection registry injected by the application.

        Returns
        -------
        int
            Return zero after completing the demonstration.
        """
        async with record_fixture(manager):
            base = DemoRecord.where("active", ACTIVE_FILTER)
            high = base.clone().where("score", ">", 2)
            self.writeLine(f"base={await base.count()}:high={await high.count()}")
            model = await DemoRecord.findOrFail(1)
            row = (
                await DB.connection("orm_query_demo")
                .table(
                    "orm_query_demo_records",
                )
                .where("id", 1)
                .first()
            )
            self.writeLine(f"model={type(model).__name__}:row={type(row).__name__}")
            self.writeLine(
                (
                    "cast="
                    f"{type(model.active).__name__}"
                    ":missing="
                    f"{await DemoRecord.find(999)}"
                ),
            )
            left = (
                await DemoRecord.where("tenant_id", 1)
                .orWhere(
                    "status",
                    "published",
                )
                .where("score", ">=", 4)
                .orderBy("id")
                .get()
            )
            grouped = (
                await DemoRecord.where("tenant_id", 1)
                .orWhere(
                    lambda group: group.where("status", "published").where(
                        "score",
                        ">=",
                        4,
                    ),
                )
                .orderBy("id")
                .get()
            )
            self.writeLine(f"left={[item.id for item in left]}")
            self.writeLine(f"grouped={[item.id for item in grouped]}")
            self.writeLine(
                f"wildcard={await DemoRecord.whereContains('title', '%').count()}",
            )
            literal = (
                await DemoRecord.whereRaw(
                    "title LIKE :pattern ESCAPE '!'",
                    {"pattern": "%!%%"},
                )
                .orderBy("id")
                .get()
            )
            self.writeLine(f"literal_percent={[item.id for item in literal]}")
            titles = await DemoRecord.orderBy("id").pluck("title")
            self.writeLine(f"titles={titles.all()}")
            self.writeLine(f"score_sum={await DemoRecord.sum('score')}")
            query = DemoRecord.where("id", 1)
            self.writeLine(
                f"preview={bool(query.toSql())}:predicates={len(query.toPlan().wheres)}",
            )
            adopted = DemoRecord.query().adoptPlan(query.toPlan())
            adopted.where("active", ACTIVE_FILTER)
            self.writeLine(f"shared_plan={len(query.toPlan().wheres)}")
            changed = await DemoRecord.where("id", 1).update({"score": 5})
            self.writeLine(f"bulk_changed={changed}")
        return 0
```

```shell
uv run orionis orm:query-demo
```

Resultado esperado (sin las líneas de estado del CLI):

```text
base=2:high=1
model=DemoRecord:row=dict
cast=bool:missing=None
left=[2, 3]
grouped=[1, 2, 3]
wildcard=4
literal_percent=[4]
titles=['Python Guide', 'Orionis Guide', 'Python Notes', '100% Python']
score_sum=13
preview=True:predicates=1
shared_plan=2
bulk_changed=1
```


`DemoRecord.where(...)`, `orderBy(...)`, `find(...)` y los atajos de clase admitidos crean un builder nuevo. `await DemoRecord.find(999)` devuelve `None`; `findOrFail(999)` lanza `ModelNotFoundException`. Comprueba los resultados opcionales antes de acceder a sus atributos. Una acción HTTP puede devolver `JSONResponse(model.toDict())` o `JSONResponse([model.toDict() for model in rows])`; una `Collection` no es una respuesta JSON. Registra la acción en el [router](/es/http/routing).

## Métodos de clase, builder e instancia

| Forma | Significado |
| --- | --- |
| `DemoRecord.query()` | Crea un builder de modelos nuevo. |
| `DemoRecord.where("active", True)` | Atajo de clase a un método admitido de un builder nuevo. |
| `query.where(...)`, `query.select(...)` | Modifica el mismo builder de forma síncrona. |
| `query.toSql()` / `DemoRecord.toSql()` | Inspecciona SELECT sin acceder a la base. |
| `await query.get()` / `await query.update(...)` | Ejecuta una operación sobre las filas coincidentes. |
| `await record.save()` / `await record.update(...)` | Persiste una instancia con reglas de asignación, cambios y eventos. |

Usa `IModelQueryBuilder[DemoRecord]` desde `orionis.orm.contracts` en funciones reutilizables, como hace el helper. Los builders de tablas implementan `IRawQueryBuilder` desde `orionis.orm.contracts.raw_builder`; las cláusulas compartidas implementan `IQueryBuilderBase` desde `orionis.orm.contracts.base_builder`. Consulta la [API del modelo](/es/orm/model-api). No todos los métodos tienen atajo de clase: usa `DemoRecord.query().adoptPlan(plan)`. No existe `DemoRecord.factory()`.

Usa los cuatro registros del ejercicio opcional. Cada ejemplo parte de los datos originales.

```python
record = await DemoRecord.where("tenant_id", 1).orderBy("id").firstOrFail()
print(record.toDict()["title"])  # Python Guide
record.score = 3
print(await record.save())
print(await record.update({"score": 4}))
changed = await DemoRecord.query().where("id", record.id).update({"score": 5})
print(changed)  # 1
```

## Lenguaje de consultas compartido

| Tema | Referencia |
| --- | --- |
| Selección, orden, grupos, agregados y límites | [Query Builder](/es/database/query-builder) |
| WHERE, NULL, rangos, LIKE, regex, columnas, SQL y EXISTS | [Filtros](/es/database/query-filters) |
| JOIN, subconsultas y UNION | [Joins y subconsultas](/es/database/joins-and-subqueries) |
| INSERT, UPDATE, DELETE y bloqueos de lectura | [Escrituras](/es/database/query-writes) |
| Planes, clonación y selección de conexión | [Planes](/es/database/query-plans) |

Las condiciones se combinan **de izquierda a derecha**. La primera cadena del comando significa `(tenant_id = 1 OR status = 'published') AND score >= 4` y produce `[2, 3]`. El callback síncrono de grupo la cambia a `tenant_id = 1 OR (status = 'published' AND score >= 4)` y produce `[1, 2, 3]`. Agrupa las alternativas de una política explícitamente; no deduzcas la precedencia habitual de SQL a partir del orden de llamadas. El callback modifica su builder y su retorno se ignora.

Los valores se enlazan por separado. Valida los identificadores, operadores y direcciones de orden contra listas permitidas; no los interpoles en SQL. `whereContains`, `whereStartsWith` y `whereEndsWith` **no** escapan `%` ni `_`: la búsqueda de porcentaje del comando coincide con los cuatro títulos. El ejemplo SQLite con `LIKE ... ESCAPE '!'` enlaza un patrón escapado y encuentra solo el ID 4. Escapa también el carácter de escape al construir patrones con entradas arbitrarias. Verifica las expresiones y collations del motor de producción; las expresiones regulares dependen del dialecto.

Califica las columnas en joins. Una proyección parcial solo hidrata los atributos seleccionados: incluye la clave primaria antes de guardar y las claves foráneas/locales necesarias antes de [cargar relaciones](/es/orm/eager-loading). Los casts y accessors actúan sobre atributos cargados; las columnas omitidas no se consultan automáticamente. Usa builders de tablas para informes que no deban persistirse como modelos. Las subconsultas de modelos preparan scopes y visibilidad de borrado sobre un clon y conservan las exclusiones explícitas.

```python
query = DemoRecord.query().select("id", "title").where("tenant_id", 1)
matches = await query.whereStartsWith("title", "Python").orderBy("id").limit(5).get()
print([item.title for item in matches])  # ["Python Guide"]
guides = await DemoRecord.query().whereEndsWith("title", "Guide").count()
statuses = await DemoRecord.query().select("status").distinct().get()
print(guides, len(statuses))  # 2 2
```

<a id="query-to-sql"></a>

## Inspeccionar SQL del modelo

`toSql(*, literal_binds=False) -> str` compila el SELECT actual de forma síncrona con el dialecto y prefijo de la conexión seleccionada. Requiere la aplicación iniciada o `ConnectionResolver` configurado; la tabla puede no existir. Esta inspección no crea un engine ni abre una conexión. El comando demuestra que no añade el predicado automático de borrado al plan original.

Los scopes y el borrado lógico se preparan sobre un clon. La inspección no incluye cambios posteriores de `first()` o agregados, escrituras, consultas eager ni el par count/lectura de la paginación. Por defecto conserva los placeholders. `literal_binds=True` incrusta valores para diagnóstico, puede revelar secretos y lanzar `QueryException` para literales no soportados; no reemplaza la ejecución parametrizada. Consulta la [inspección SQL](/es/database/query-builder#api-tosql).

```python
preview = DemoRecord.query().where("active", True)
print(preview.toSql())
```

## Reutilizar una consulta

Cada cláusula modifica su builder. En el comando, `base.clone().where(...)` conserva dos registros activos en `base` y restringe `high` a uno. El clon copia listas del plan, sin clonar recursivamente todos los objetos anidados; trata las cláusulas y planes existentes como compartidos. `toPlan()` expone el plan vivo y `adoptPlan(plan)` guarda ese mismo objeto: `adopted.where(...)` añade un predicado visible desde `query`. Usa `adoptPlan(source.toPlan().clone())` para aislar las listas al adoptar.

Mantén cada builder dentro de una operación/tarea. Los scopes y la visibilidad de borrado se aplican una vez antes de ejecutar; cambiar exclusiones después no retira filtros incorporados. Crea un builder nuevo para otra política, aunque antes hayas inspeccionado su SQL sin modificarlo.

```python
tenant = DemoRecord.query().where("tenant_id", 1)
drafts = tenant.clone().where("status", "draft")
copy = DemoRecord.query().adoptPlan(tenant.toPlan().clone())
print(await drafts.count(), await copy.count())  # 1 2
```

## Resultados, escalares y paginación

| Terminal con await | Resultado |
| --- | --- |
| `get()` | `Collection` de modelos, posiblemente vacía |
| `first()` / `find(key)` | Modelo o `None` |
| `firstOrFail()` / `findOrFail(key)` | Modelo o `ModelNotFoundException` |
| `value(column)` | Primer atributo o `None` |
| `pluck(column)` | Colección de atributos |
| `count(column="*")`, `exists()`, `doesntExist()` | Entero / booleano / booleano |
| `sum(column)` | Suma SQL o `0` sin filas |
| `min(column)`, `max(column)`, `avg(column)` | Resultado SQL o `None` sin filas |
| `paginate(page=1, per_page=15)` | Paginator con elementos y metadatos |

`value` y `pluck` hidratan los atributos seleccionados y aplican sus conversiones y accesores. `first()` respeta el desplazamiento y devuelve `None` con `limit(0)` sin modificar el builder. Los agregados se calculan en SQL sin eventos por fila. Tanto los agregados como `exists()` ignoran el orden y los límites externos. Una consulta agrupada, con `distinct()` o con una unión calcula agregados sobre las [filas proyectadas](/es/database/query-builder#aggregate-rows). Cada rama añadida a la unión conserva su propio orden y límites.

La paginación de modelos ejecuta count y lectura concurrentemente fuera de una transacción y secuencialmente dentro, usando su conexión. La paginación de tablas es secuencial. El orden y la concurrencia no garantizan una instantánea atómica: usa la conexión correcta y el [aislamiento transaccional](/es/database/transactions) apropiado. El [comando de páginas y lotes](/es/orm/collections-and-pagination) muestra metadatos exactos, entradas inválidas y orden determinista.

```python
active = DemoRecord.where("active", True)
first = await active.clone().orderBy("id").first()
if first is not None:
    print(first.title)  # Python Guide
print(await DemoRecord.find(999))  # None
print((await DemoRecord.findOrFail(2)).title)  # Orionis Guide
print((await active.clone().orderBy("id").firstOrFail()).id)  # 1
print(await active.clone().orderBy("id").value("score"))  # 1
print((await active.clone().orderBy("id").pluck("score")).all())  # [1, 4]
print(await active.clone().count(), await active.clone().exists())  # 2 True
print(await active.clone().doesntExist())  # False
print(await active.clone().sum("score"))  # 5
print(await active.clone().min("score"), await active.clone().max("score"))  # 1 4
print(await active.clone().avg("score"))  # 2.5
page = await DemoRecord.orderBy("id").paginate(page=2, per_page=2)
print([record.id for record in page.items])  # [3, 4]
async for batch in DemoRecord.orderBy("id").chunks(size=2):
    print([row.id for row in batch])  # [1, 2], [3, 4]
```

## Persistencia individual frente a escritura masiva

El `where("id", 1).update(...)` del comando devuelve filas afectadas. Serializa valores según el modelo y puede añadir su timestamp de actualización, pero omite `fillable`/`guarded`, mutators, validadores y eventos de instancia. `await record.update({...})` asigna atributos y ejecuta el ciclo individual; comprueba su booleano ante vetos o filas inexistentes.

`insert(dict_or_list)` devuelve `InsertResult` (`row_count`, `last_insert_id` opcional), no modelos. Aplica conversiones de almacenamiento, pero no genera UUID/timestamps de instancia ni filtra las filas insertadas según WHERE. `insert([])` y `update({})` lanzan `InvalidQueryException`; `insert({})` intenta insertar una fila con valores predeterminados y puede fallar por restricciones SQL. Los JOINs, el orden, limit y offset de lectura **no** restringen update/delete masivos; usa predicados o claves explícitas. Los scopes y el borrado lógico siguen afectando los caminos update/delete del modelo. `destroy(*keys)` es borrado masivo sin eventos individuales. Consulta [escrituras y bloqueos](/es/database/query-writes).

Usa una transacción explícita en `orm_query_demo` para varias escrituras de este modelo; una transacción en otra conexión predeterminada no las cubre. Ejecuta el trabajo en la tarea propietaria. `lockForUpdate()` y `sharedLock()` requieren un motor y una transacción adecuados; SQLite no demuestra el comportamiento de bloqueos de producción.

Usa únicamente los datos temporales. SQLite omite los bloqueos de fila. En motores compatibles la transacción los mantiene hasta finalizar.

```python
from orionis.support.facades import DB

async with DB.transaction("orm_query_demo"):
    row = await DemoRecord.where("id", 1).lockForUpdate().firstOrFail()
    peer = await DemoRecord.where("id", 2).sharedLock().firstOrFail()
    inserted = await DemoRecord.query().insert({
        "title": "Temporary", "status": "draft", "tenant_id": row.tenant_id,
        "score": peer.score, "active": False,
    })
    print(inserted.row_count)  # 1
    print(await DemoRecord.destroy(row.id))  # 1
```

## Carga, errores y siguientes pasos

`withRelations(*names)`/`load(*names)` programan relaciones directas. No son columnas seleccionadas ni se incluyen automáticamente en `toDict()`; accede mediante `getRelation(name)`. Consulta [relaciones](/es/orm/relationships), [eager loading](/es/orm/eager-loading), [scopes](/es/orm/scopes), [eliminación lógica](/es/orm/soft-deletes) y [eventos](/es/orm/events).

Los errores de composición lanzan `InvalidQueryException`; los scopes explícitos inexistentes, `ScopeNotFoundException`; las relaciones ausentes, `RelationNotFoundException`; los fallos SQL se propagan como excepciones de base de datos. Un scope no autoriza accesos y las consultas de tablas lo omiten. [Testing ORM](/es/orm/testing) muestra aserciones aisladas. Para grandes lecturas consume [`chunks()`](/es/orm/collections-and-pagination#query-chunks) con orden determinista y cierra el iterador si sales antes.

Para un modelo con relaciones, usa los equipos guardados en el ejemplo de relaciones.

```python
from app.services.orm_relationship_demo import Team

teams = await Team.withRelations("players").get()
for team in teams:
    print(team.name, [person.name for person in team.getRelation("players")])
profiles = await Team.query().load("profile").get()
print([team.relationLoaded("profile") for team in profiles])
```

## Comprobación opcional con el fixture DemoRecord

Copia este helper únicamente para ejecutar los comandos de referencia con sus cuatro registros exactos. Las consultas anteriores pueden integrarse directamente en tu servicio con su modelo actual.

Crea `app/services/orm_query_demo.py` (crea el directorio `services` si hace falta). Este helper declara el modelo, crea su tabla mediante `Schema.createFromModel`, carga datos y libera recursos incluso si falla el comando. `Schema.createFromModel` es adecuado para esta base desechable; utiliza [migraciones versionadas](/es/database/migrations) para tablas de la aplicación. La operación de esquema usa la conexión explícita del modelo.

```python
"""Prepare isolated records for the ORM query and lifecycle demonstrations."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar

from orionis.database.contracts import IConnectionManager
from orionis.orm import Boolean, DateTime, Integer, Model, String
from orionis.orm.contracts import IModelQueryBuilder
from orionis.support.facades import Schema


class DemoRecord(Model):
    """Map the records used by the independent demonstration commands."""

    table = "orm_query_demo_records"
    connection = "orm_query_demo"
    timestamps = False
    soft_deletes = True
    fillable: ClassVar[list[str]] = ["title", "status", "tenant_id", "score", "active"]

    id = Integer().primary().autoIncrement()
    title = String(120)
    status = String(20)
    tenant_id = Integer()
    score = Integer()
    active = Boolean()
    deleted_at = DateTime().nullable()

    @staticmethod
    def scopePublished(query: IModelQueryBuilder["DemoRecord"]) -> None:
        """Keep published records in the supplied builder.

        Parameters
        ----------
        query : IModelQueryBuilder[DemoRecord]
            Builder to constrain synchronously.

        Returns
        -------
        None
            Modify the existing builder.
        """
        query.where("status", "published")

    @staticmethod
    def scopeForTenant(
        query: IModelQueryBuilder["DemoRecord"],
        tenant_id: int,
    ) -> None:
        """Keep records owned by the supplied tenant.

        Parameters
        ----------
        query : IModelQueryBuilder[DemoRecord]
            Builder to constrain synchronously.
        tenant_id : int
            Tenant already validated by the application.

        Returns
        -------
        None
            Modify the existing builder.
        """
        query.where("tenant_id", tenant_id)


@asynccontextmanager
async def record_fixture(manager: IConnectionManager) -> AsyncIterator[None]:
    """Create and release a dedicated SQLite database for one command.

    Parameters
    ----------
    manager : IConnectionManager
        Connection registry injected by the booted application.

    Yields
    ------
    None
        Keep the temporary database available during the context.

    Raises
    ------
    RuntimeError
        If the demonstration connection name is already registered.
    """
    name = "orm_query_demo"
    if manager.hasConnection(name):
        message = "The orm_query_demo connection name is reserved"
        raise RuntimeError(message)
    with TemporaryDirectory(prefix="orionis-query-demo-") as directory:
        manager.addConnection(
            name,
            {
                "driver": "sqlite",
                "database": str(Path(directory) / "records.sqlite"),
            },
        )
        try:
            await Schema.createFromModel(DemoRecord)
            rows = [
                ("Python Guide", "draft", 1, 1, True),
                ("Orionis Guide", "published", 1, 4, True),
                ("Python Notes", "published", 2, 8, False),
                ("100% Python", "draft", 2, 0, False),
            ]
            for title, status, tenant_id, score, active in rows:
                await DemoRecord.create(
                    {
                        "title": title,
                        "status": status,
                        "tenant_id": tenant_id,
                        "score": score,
                        "active": active,
                    },
                )
            yield
        finally:
            DemoRecord.flushEvents()
            DemoRecord.removeGlobalScope("published_only")
            await manager.disconnect(name)
```


| ID | Título | Estado | Tenant | Puntaje | Activo |
| --- | --- | --- | --- | --- | --- |
| 1 | Python Guide | draft | 1 | 1 | True |
| 2 | Orionis Guide | published | 1 | 4 | True |
| 3 | Python Notes | published | 2 | 8 | False |
| 4 | 100% Python | draft | 2 | 0 | False |
