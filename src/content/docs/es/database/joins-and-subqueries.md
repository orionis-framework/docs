---
title: "Joins y subconsultas"
description: "Relaciona tablas, configura ON, subconsultas correlacionadas, tablas derivadas y uniones de resultados."
editUrl: true
lastUpdated: false
---

Un join combina filas; una subconsulta aporta otra consulta como filtro, proyección o tabla derivada. Se ejecutan como parte de la sentencia SQL compuesta, no mediante bucles Python separados. Utiliza columnas cualificadas y aliases de salida distintos cuando las tablas compartan nombres de columnas.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

Usa cada fragmento en un método asíncrono del servicio con su acceso a datos inyectado. Para reproducir los resultados, usa el [catálogo de cuatro productos](/es/database/db-facade#query-demo-data) dentro de `async with query_demo_database(manager) as db:`. Prueba cada escritura con datos temporales recién creados.

## Interpretar el resultado

INNER omite el producto 4 porque no tiene categoría coincidente; LEFT lo conserva con datos NULL de categoría. Una categoría sin productos puede aparecer en RIGHT/FULL si el motor los soporta. CROSS multiplica conjuntos: cuatro productos y tres categorías producen doce pares. Asigna aliases explícitos a columnas con el mismo nombre para evitar claves de diccionario ambiguas o sobrescritas.

`selectSub(query, alias)` espera una proyección escalar: asegúrate de que devuelve una columna y un conjunto compatible con un escalar. `whereExists` comprueba si existe una fila correlacionada; usa `whereColumn` para comparar identificadores externos e internos. `joinSub` asigna alias a una consulta derivada y une sus columnas seleccionadas. Las subconsultas deben poder ejecutarse en la conexión de la sentencia; elegir otra conexión en el builder interno no crea un join entre servidores.

`union()` elimina filas proyectadas duplicadas; `unionAll()` las conserva. Las ramas necesitan cantidades/tipos de columnas compatibles y el mismo significado en sus proyecciones. Las subconsultas de modelos aplican scopes y soft deletes sobre una copia preparada; las de tablas raw no tienen esas políticas.

```python
from orionis.support.facades import DB

db = DB.connection("docs_queries")
preview = await db.table("products").orderBy("id").limit(2).get()
print([row["id"] for row in preview])  # [1, 2]
```

<a id="schema-joins"></a>

## Unir tablas entre schemas

Pasa nombres como `"sales.products"` y `"catalog.categories"` y utiliza aliases explícitos. El motor seleccionado debe soportar esos schemas existentes y conceder acceso. Cualificar un schema no elige otra conexión Orionis ni coordina servidores distintos. Las bases adjuntas SQLite son una función particular del motor, no creación portable de schemas.

RIGHT/FULL y los bloqueos de filas varían entre motores. El ejemplo ejecutable utiliza INNER/LEFT y subconsultas sobre SQLite real; no demuestra todas las variantes contra Oracle, SQL Server u otros servicios. Consulta [dialectos](/es/database/dialects-and-production) para generación SQL específica.


## Referencia por operación

<a id="api-selectsub"></a>

### `selectSub()`

```text
selectSub(query: Any, alias: str) -> Self
```

Añade una subconsulta escalar con alias. El motor exige una columna y cardinalidad escalar; el builder no convierte varias filas en una lista.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
highest = db.table("products").selectRaw("MAX(price)")
query = db.table("products").select("id").selectSub(highest.toPlan(), "highest_price")
row = await query.where("id", 2).first()
if row is not None:
    print(row["highest_price"])  # 100
```

<a id="api-whereexists"></a>

### `whereExists()`

```text
whereExists(query: Any) -> Self
```

Añade EXISTS con AND. Úsalo para filtrar por la existencia de filas relacionadas sin hidratar modelos.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
categories = db.table("categories", alias="c").select("c.id")
categories.whereColumn("c.id", "=", "p.category_id")
products = db.table("products", alias="p")
products.whereExists(categories)
ids = await products.orderBy("p.id").pluck("p.id")
print(ids.all())
```

<a id="api-orwhereexists"></a>

### `orWhereExists()`

```text
orWhereExists(query: Any) -> Self
```

Añade EXISTS con OR. Úsalo para filtrar por la existencia de filas relacionadas sin hidratar modelos.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
categories = db.table("categories", alias="c").select("c.id")
categories.whereColumn("c.id", "=", "p.category_id")
products = db.table("products", alias="p")
products.where("p.active", True)
products.orWhereExists(categories)
ids = await products.orderBy("p.id").pluck("p.id")
print(ids.all())
```

<a id="api-wherenotexists"></a>

### `whereNotExists()`

```text
whereNotExists(query: Any) -> Self
```

Añade NOT EXISTS con AND. Úsalo para filtrar por la existencia de filas relacionadas sin hidratar modelos.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
categories = db.table("categories", alias="c").select("c.id")
categories.whereColumn("c.id", "=", "p.category_id")
products = db.table("products", alias="p")
products.whereNotExists(categories)
ids = await products.orderBy("p.id").pluck("p.id")
print(ids.all())
```

<a id="api-orwherenotexists"></a>

### `orWhereNotExists()`

```text
orWhereNotExists(query: Any) -> Self
```

Añade NOT EXISTS con OR. Úsalo para filtrar por la existencia de filas relacionadas sin hidratar modelos.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
categories = db.table("categories", alias="c").select("c.id")
categories.whereColumn("c.id", "=", "p.category_id")
products = db.table("products", alias="p")
products.where("p.active", True)
products.orWhereNotExists(categories)
ids = await products.orderBy("p.id").pluck("p.id")
print(ids.all())
```

<a id="api-join"></a>

### `join()`

```text
join(table: str | TableDefinition, first: Any=None, operator: str | None=None, second: str | None=None, *, alias: str | None=None) -> Self
```

Añade un JOIN INNER. Admite una condición de columnas o un callback JoinClause para combinar condiciones.

| Parámetro | Uso |
| --- | --- |
| `table` | Nombre de tabla lógico o TableDefinition. Separa un esquema con un punto y usa alias explícitos en joins. |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Una condición incompleta produce InvalidQueryException. Cada lado del ON debe ser una columna; el soporte del tipo de JOIN depende del motor.

```python
products = db.table("products", alias="p")
products.join("categories", "p.category_id", "=", "c.id", alias="c")
rows = await products.select("p.id", "c.name").get()
print([row["name"] for row in rows])
```

<a id="api-leftjoin"></a>

### `leftJoin()`

```text
leftJoin(table: str | TableDefinition, first: Any=None, operator: str | None=None, second: str | None=None, *, alias: str | None=None) -> Self
```

Añade un JOIN LEFT OUTER. Admite una condición de columnas o un callback JoinClause para combinar condiciones.

| Parámetro | Uso |
| --- | --- |
| `table` | Nombre de tabla lógico o TableDefinition. Separa un esquema con un punto y usa alias explícitos en joins. |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Una condición incompleta produce InvalidQueryException. Cada lado del ON debe ser una columna; el soporte del tipo de JOIN depende del motor.

```python
products = db.table("products", alias="p")
products.leftJoin("categories", "p.category_id", "=", "c.id", alias="c")
rows = await products.select("p.id", "c.name").get()
print([row["name"] for row in rows])
```

<a id="api-rightjoin"></a>

### `rightJoin()`

```text
rightJoin(table: str | TableDefinition, first: Any=None, operator: str | None=None, second: str | None=None, *, alias: str | None=None) -> Self
```

Añade un JOIN RIGHT OUTER. Admite una condición de columnas o un callback JoinClause para combinar condiciones.

| Parámetro | Uso |
| --- | --- |
| `table` | Nombre de tabla lógico o TableDefinition. Separa un esquema con un punto y usa alias explícitos en joins. |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Una condición incompleta produce InvalidQueryException. Cada lado del ON debe ser una columna; el soporte del tipo de JOIN depende del motor.

```python
products = db.table("products", alias="p")
products.rightJoin("categories", "p.category_id", "=", "c.id", alias="c")
rows = await products.select("p.id", "c.name").get()
print([row["name"] for row in rows])
```

<a id="api-fulljoin"></a>

### `fullJoin()`

```text
fullJoin(table: str | TableDefinition, first: Any=None, operator: str | None=None, second: str | None=None, *, alias: str | None=None) -> Self
```

Añade un JOIN FULL OUTER. Admite una condición de columnas o un callback JoinClause para combinar condiciones.

| Parámetro | Uso |
| --- | --- |
| `table` | Nombre de tabla lógico o TableDefinition. Separa un esquema con un punto y usa alias explícitos en joins. |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Una condición incompleta produce InvalidQueryException. Cada lado del ON debe ser una columna; el soporte del tipo de JOIN depende del motor.

```python
products = db.table("products", alias="p")
products.fullJoin("categories", "p.category_id", "=", "c.id", alias="c")
rows = await products.select("p.id", "c.name").get()
print([row["name"] for row in rows])
```

<a id="api-crossjoin"></a>

### `crossJoin()`

```text
crossJoin(table: str | TableDefinition, *, alias: str | None=None) -> Self
```

Añade un producto cartesiano sin condición ON. El número de combinaciones puede crecer como filas_izquierda * filas_derecha.

| Parámetro | Uso |
| --- | --- |
| `table` | Nombre de tabla lógico o TableDefinition. Separa un esquema con un punto y usa alias explícitos en joins. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
products = db.table("products", alias="p")
products.crossJoin("categories", alias="c")
rows = await products.select("p.id", "c.name").get()
print([row["name"] for row in rows])
```

<a id="api-joinsub"></a>

### `joinSub()`

```text
joinSub(query: Any, alias: str, first: Any=None, operator: str | None=None, second: str | None=None) -> Self
```

Añade una tabla derivada con JOIN INNER; alias es obligatorio y las columnas proyectadas deben ser direccionables.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Acepta un builder, un SelectPlan o un callback síncrono. No existe fullJoinSub en esta API.

```python
products = db.table("products", alias="p")
categories = db.table("categories").select("id", "name")
products.joinSub(categories, "c", "p.category_id", "=", "c.id")
rows = await products.select("p.id", "c.name").orderBy("p.id").get()
print([row["name"] for row in rows])  # ["Books", "Books", "Accessories"]
```

<a id="api-leftjoinsub"></a>

### `leftJoinSub()`

```text
leftJoinSub(query: Any, alias: str, first: Any=None, operator: str | None=None, second: str | None=None) -> Self
```

Añade una tabla derivada con JOIN LEFT OUTER; alias es obligatorio y las columnas proyectadas deben ser direccionables.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Acepta un builder, un SelectPlan o un callback síncrono. No existe fullJoinSub en esta API.

```python
products = db.table("products", alias="p")
categories = db.table("categories").select("id", "name")
products.leftJoinSub(categories, "c", "p.category_id", "=", "c.id")
rows = await products.select("p.id", "c.name").get()
print([row["name"] for row in rows])
```

<a id="api-rightjoinsub"></a>

### `rightJoinSub()`

```text
rightJoinSub(query: Any, alias: str, first: Any=None, operator: str | None=None, second: str | None=None) -> Self
```

Añade una tabla derivada con JOIN RIGHT OUTER; alias es obligatorio y las columnas proyectadas deben ser direccionables.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Acepta un builder, un SelectPlan o un callback síncrono. No existe fullJoinSub en esta API.

```python
products = db.table("products", alias="p")
categories = db.table("categories").select("id", "name")
products.rightJoinSub(categories, "c", "p.category_id", "=", "c.id")
rows = await products.select("p.id", "c.name").get()
print([row["name"] for row in rows])
```

<a id="api-union"></a>

### `union()`

```text
union(query: Any) -> Self
```

Combina resultados mediante UNION eliminando duplicados.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Ambas consultas deben tener proyecciones compatibles en número y tipo; la validación final pertenece al motor.

```python
categories = db.table("categories").select("name")
products = db.table("products").select("name")
names = await products.union(categories).get()
print([row["name"] for row in names])
```

<a id="api-unionall"></a>

### `unionAll()`

```text
unionAll(query: Any) -> Self
```

Combina resultados mediante UNION ALL conservando duplicados.

| Parámetro | Uso |
| --- | --- |
| `query` | Builder, SelectPlan o callback síncrono que configura un builder nuevo. No se espera una coroutine. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Ambas consultas deben tener proyecciones compatibles en número y tipo; la validación final pertenece al motor.

```python
categories = db.table("categories").select("name")
products = db.table("products").select("name")
names = await products.unionAll(categories).get()
print([row["name"] for row in names])
```

<a id="api-join-on"></a>

### `on()`

```text
on(first: str, operator: str, second: str) -> Self
```

Añade una comparación de columnas unida con AND.

| Parámetro | Uso |
| --- | --- |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Los argumentos first/second son referencias de columna. Para un valor enlazado usa un filtro fuera del ON; JoinClause no ofrece where().

```python
from orionis.orm.query.join_clause import JoinClause

clause = JoinClause().on("p.category_id", "=", "c.id")
conditions = clause.conditions()
print(len(conditions))  # 1
```

<a id="api-join-oron"></a>

### `orOn()`

```text
orOn(first: str, operator: str, second: str) -> Self
```

Añade una comparación de columnas unida con OR.

| Parámetro | Uso |
| --- | --- |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Los argumentos first/second son referencias de columna. Para un valor enlazado usa un filtro fuera del ON; JoinClause no ofrece where().

```python
from orionis.orm.query.join_clause import JoinClause

clause = JoinClause().on("p.category_id", "=", "c.id")
clause.orOn("p.category_id", "=", "c.parent_id")
conditions = clause.conditions()
print(len(conditions))  # 2
```

<a id="api-join-conditions"></a>

### `conditions()`

```text
conditions() -> list[JoinCondition]
```

Devuelve la lista viva de condiciones ON en orden. No ejecuta SQL ni la copia.

**Resultado:** `list[JoinCondition]`.

Los argumentos first/second son referencias de columna. Para un valor enlazado usa un filtro fuera del ON; JoinClause no ofrece where().

```python
from orionis.orm.query.join_clause import JoinClause

clause = JoinClause().on("p.category_id", "=", "c.id")
conditions = clause.conditions()
print(len(conditions))  # 1
```

[Fachada DB](/es/database/db-facade) · [Consultas ORM](/es/orm/querying) · [Escenario de pruebas](/es/orm/testing)

<!-- Preserve established links to this chapter. -->
<a id="joins-entre-tablas-de-esquemas"></a>

## Unir los productos y categorías preparados

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Prepara los [productos y categorías temporales](/es/database/db-facade#query-demo-data). Incluyen un producto sin categoría y una categoría sin productos para observar la diferencia entre joins internos y externos. Guarda este módulo completo de comando.
Guarda `app/console/commands/joins_and_subqueries_demo_command.py`:

```python
"""Check db:join-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm.query.join_clause import JoinClause


class DbJoinDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:join-demo"
    description: str = "Run the isolated db:join-demo example."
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
            joined = (
                await db.table("products", alias="p")
                .join("categories", "p.category_id", "=", "c.id", alias="c")
                .select("p.id")
                .selectRaw("c.name", alias="category")
                .orderBy("p.id")
                .get()
            )
            self.writeLine(f"inner={joined.all()}")
            left = (
                await db.table("products", alias="p")
                .leftJoin("categories", "p.category_id", "=", "c.id", alias="c")
                .select("p.id")
                .selectRaw("c.name", alias="category")
                .orderBy("p.id")
                .get()
            )
            self.writeLine(f"left_ids={[row['id'] for row in left]}")
            sub = (
                db.table("categories", alias="c")
                .select("c.id")
                .whereColumn("c.id", "=", "p.category_id")
            )
            existing = (
                await db.table("products", alias="p")
                .whereExists(sub)
                .select("p.id")
                .orderBy("p.id")
                .get()
            )
            self.writeLine(f"exists_ids={[row['id'] for row in existing]}")
            highest = (
                await db.table("products")
                .select("id")
                .selectSub(db.table("products").selectRaw("MAX(price)"), "highest")
                .where("id", 1)
                .first()
            )
            self.writeLine(f"scalar_subquery={highest['highest']}")
            names = (
                await db.table("products")
                .select("name")
                .unionAll(db.table("categories").select("name"))
                .get()
            )
            self.writeLine(f"union_all_count={len(names)}")
            conditions = JoinClause().on("p.category_id", "=", "c.id").conditions()
            self.writeLine(f"join_conditions={len(conditions)}")
        return 0
```

```shell
uv run orionis db:join-demo
```

Salida esperada:

```text
inner=[{'id': 1, 'category': 'Books'}, {'id': 2, 'category': 'Books'}, {'id': 3, 'category': 'Accessories'}]
left_ids=[1, 2, 3, 4]
exists_ids=[1, 2, 3]
scalar_subquery=100
union_all_count=7
join_conditions=1
```
