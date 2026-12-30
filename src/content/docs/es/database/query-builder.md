---
title: "Query Builder: selección y resultados"
description: "Construye consultas sin modelos, proyecta columnas, ordena, pagina y obtiene agregados con la API compartida del ORM."
editUrl: true
lastUpdated: false
---

Un builder compone una consulta antes de ejecutarla. `db.table(...)` devuelve un builder mutable nuevo; métodos como `where`, `select` y `orderBy` son síncronos. Los terminales como `get`, `first` y `count` llevan `await`. Una consulta de tabla devuelve diccionarios; una consulta de modelo devuelve instancias.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

Usa cada fragmento en un método asíncrono del servicio con su acceso a datos inyectado. Para reproducir los resultados, usa el [catálogo de cuatro productos](/es/database/db-facade#query-demo-data) dentro de `async with query_demo_database(manager) as db:`. Prueba cada escritura con datos temporales recién creados.

## Mutación, resultados y paginación

Cada cláusula modifica el mismo builder y devuelve `Self`. Clona antes de crear ramas; no compartas builders entre tareas concurrentes. `toPlan()` expone su plan vivo, no una instantánea separada; `clone()` lo copia y `adoptPlan(plan)` adopta el objeto recibido: clónalo primero cuando necesites aislarlo. `toSql(literal_binds=False)` es una vista previa síncrona; `literal_binds=True` puede exponer datos y solo corresponde a diagnósticos controlados.

`get()` devuelve `Collection[dict]`, `first()` un diccionario o `None`, `value(column)` un escalar o `None` y `pluck(column)` una `Collection` de valores. `count()` devuelve un entero; `sum()` sin filas devuelve `0`, mientras `min`, `max` y `avg` devuelven `None`. Una colección ya está materializada: recorrerla no ejecuta otra consulta. No añade comportamiento de modelo.

`paginate(page=1, per_page=15)` requiere página y tamaño enteros positivos y devuelve `Paginator` con `items`, `total`, `page`, `perPage`, `lastPage`, `hasNext` y `hasPrevious`. Contar y leer son operaciones SQL distintas, sin una instantánea garantizada fuera de una transacción explícita. El paginador raw aplica límite/offset al builder mutable. `chunks(size=1000)` es un iterador asíncrono de lotes por offset: usa un orden determinista y considera las escrituras concurrentes o evita modificar las filas recorridas.

`DB.table()` acepta un nombre o `TableDefinition`. Una tabla nombrada refleja los tipos temporales al ejecutar; una definición explícita aporta tipos. La proyección ejecutada puede diferir de `toSql()` después de la reflexión del catálogo. Consulta [columnas tipadas y reflexión](/es/database/db-facade).

Para usar una conexión con nombre en un servicio, empieza con el nombre configurado y construye la misma consulta de lectura.

```python
from orionis.support.facades import DB

async def product_ids(connection_name):
    db = DB.connection(connection_name)
    return await db.table("products").orderBy("id").pluck("id")
```

## Tablas con schema y diferencias con modelos

Usa `"sales.products"` como nombre lógico y un alias separado como `p`; referencia `p.id` coherentemente. El schema debe existir y ser compatible con el motor. SQLite no crea schemas PostgreSQL por recibir un nombre con punto: su modelo de bases adjuntas es distinto. La [guía de joins](/es/database/joins-and-subqueries#schema-joins) explica las referencias entre schemas.

`Model.query()` devuelve modelos con sus reglas de scopes e hidratación; `DB.table()` devuelve diccionarios. Un nombre de tabla o `TableDefinition` no convierte una consulta raw en consulta de modelo. Los binarios leídos por nombre conservan su representación nativa; solo un almacenamiento pickle explícitamente tipado y de confianza debe deserializarse con `PickleType`.

Compara la misma tabla de la aplicación mediante el modelo y el acceso directo.

```python
from app.models.user import User
from orionis.support.facades import DB

models = await User.query().orderBy("id").limit(5).get()
rows = await DB.table("users").orderBy("id").limit(5).get()
print([user.id for user in models], [row["id"] for row in rows])
```

<a id="api-chunks"></a>

### `chunks()`

```text
async chunks(size: int = 1000) -> AsyncIterator[Collection]
```

Recorre lotes acotados por offset mediante `async for`; `size` debe ser un entero positivo. Utiliza un orden determinista.

```python
batches = db.table("products").orderBy("id").chunks(size=2)
async for batch in batches:
    product_ids = [row["id"] for row in batch]
    print(product_ids)  # [1, 2], [3, 4]
```

## Referencia por operación

<a id="api-tosql"></a>

### `toSql()`

```text
toSql(*, literal_binds: bool = False) -> str
```

Compila el SELECT actual como una cadena para depuración. Es síncrono: se llama **sin `await`** sobre un builder de `DB.table()` o de modelos. No ejecuta SQL, no crea un engine ni abre una conexión a la base de datos. Los builders requieren una aplicación inicializada o un `ConnectionResolver` configurado para resolver la configuración de su conexión; la tabla no necesita existir.

Inspecciona la consulta desde un servicio de la aplicación con su instancia `db`.

```python
query = (
    db.table("products")
    .select("id", "name", "price")
    .where("active", True)
    .whereIn("id", [1, 2])
    .orderBy("id")
    .limit(10)
)
sql = query.toSql()
debug_sql = query.toSql(literal_binds=True)
```


| Opción | Salida |
| --- | --- |
| `literal_binds=False` (predeterminado) | SQL con los placeholders del dialecto seleccionado; expande parámetros como las listas de `IN`. |
| `literal_binds=True` | SQL con los valores compatibles representados y escapados por el dialecto para inspección. |

Ambas formas respetan el dialecto y el prefijo de tablas de la conexión seleccionada, incluidos esquemas y alias. Por eso, la forma de los placeholders, el entrecomillado y la sintaxis de paginación pueden variar entre motores. El resultado es un `str`, no un par de SQL y bindings.

La compilación utiliza un clon y conserva el builder original y su plan. Las [consultas de modelos](/es/orm/querying#query-to-sql) también aplican sus scopes globales y la visibilidad de eliminación lógica a ese clon. `DB.table()` no tiene scopes ni políticas de eliminación lógica de modelos que aplicar.

La cadena describe el **SELECT actual**. No anticipa cambios de un terminal posterior, como el límite que añade `first()` o la proyección que utiliza `count()`. Tampoco incluye consultas adicionales de eager loading o paginación ni compila inserciones, actualizaciones o eliminaciones.

La salida literal puede contener valores sensibles. Consérvala en salidas de depuración controladas y sigue ejecutando consultas parametrizadas. Algunos tipos, como JSON o valores personalizados sin representación literal para ese dialecto, no se pueden compilar con `literal_binds=True`.

**Errores:** `InvalidQueryException` si no hay una tabla seleccionada; `QueryException` ante fallos de compilación del SQL o sus valores literales; `MissingDatabaseDependencyException` si falta un dialecto requerido. Resolver la conexión también puede lanzar `OrmConfigurationException` antes de inicializar la aplicación o `ConnectionNotFoundException` para un nombre desconocido.

<a id="api-toplan"></a>

### `toPlan()`

```text
toPlan() -> SelectPlan
```

Devuelve el SelectPlan vivo, sin compilar ni ejecutar SQL. Permite inspeccionar filtros, proyección y límites.

**Resultado:** `SelectPlan`.

Cambiar el objeto devuelto cambia la consulta; no es un snapshot.

```python
query = db.table("products").where("active", True)
plan = query.toPlan()
print(plan.table.name, len(plan.wheres))  # products 1
```

<a id="api-clone"></a>

### `clone()`

```text
clone() -> Self
```

Copia las listas del plan para ramificar una consulta. Las cláusulas existentes, la tabla y los planes anidados conservan referencias compartidas; no es una copia profunda.

**Resultado:** un builder nuevo (`Self`), con listas de plan copiadas; no ejecuta SQL.

```python
active = db.table("products").where("active", True)
available = active.clone().where("stock", ">", 0)
print(await active.count(), await available.count())  # 2 1
```

<a id="api-adoptplan"></a>

### `adoptPlan()`

```text
adoptPlan(plan: SelectPlan) -> Self
```

Sustituye el plan completo del builder y devuelve la misma instancia. No ejecuta ni valida la existencia de tablas.

| Parámetro | Uso |
| --- | --- |
| `plan` | SelectPlan que pasa a ser el plan vivo del builder; clónalo antes si necesitas independencia. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Comparte ese plan: para separarlo usa plan.clone().

```python
in_stock = db.table("products").where("stock", ">", 0)
copy = db.table("products").adoptPlan(in_stock.toPlan().clone())
names = await copy.orderBy("id").pluck("name")
print(names.all())  # ["Orionis kit", "Orionis pro", "Plain pack"]
```

<a id="api-adoptconnection"></a>

### `adoptConnection()`

```text
adoptConnection(name: str | None) -> Self
```

Selecciona la conexión de este builder. None vuelve a la predeterminada; no cambia la configuración global.

| Parámetro | Uso |
| --- | --- |
| `name` | Nombre de una conexión registrada en la aplicación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").adoptConnection("docs_queries")
print(await query.count())  # 4
```

<a id="api-select"></a>

### `select()`

```text
select(*columns: str) -> Self
```

Reemplaza la proyección por las columnas indicadas. select() selecciona todas; las columnas inexistentes fallan al compilar o ejecutar.

| Parámetro | Uso |
| --- | --- |
| `columns` | Nombres de columnas como argumentos separados; pueden estar calificados por tabla o alias. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").select("id", "name")
rows = await query.orderBy("id").get()
print([(row["id"], row["name"]) for row in rows])
```

<a id="api-addselect"></a>

### `addSelect()`

```text
addSelect(*columns: str) -> Self
```

Añade columnas a la proyección actual, conservando las anteriores. No elimina duplicados de nombres.

| Parámetro | Uso |
| --- | --- |
| `columns` | Nombres de columnas como argumentos separados; pueden estar calificados por tabla o alias. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").select("id").addSelect("name")
rows = await query.orderBy("id").get()
print([(row["id"], row["name"]) for row in rows])
```

<a id="api-selectraw"></a>

### `selectRaw()`

```text
selectRaw(sql: str, bindings: dict[str, Any] | None=None, alias: str | None=None) -> Self
```

Añade una expresión SQL confiable y sus bindings. alias permite referenciar el resultado en una tabla derivada.

| Parámetro | Uso |
| --- | --- |
| `sql` | Fragmento SQL escrito por el desarrollador; los valores variables se pasan mediante bindings. |
| `bindings` | Diccionario de parámetros nombrados :nombre. None equivale a no añadir bindings. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").select("id")
query.selectRaw("price * :factor", {"factor": 2}, alias="double_price")
row = await query.where("id", 1).first()
if row is not None:
    print(row["double_price"])  # 40
```

<a id="api-distinct"></a>

### `distinct()`

```text
distinct() -> Self
```

Solicita SELECT DISTINCT sobre la proyección completa. No recibe nombres de columnas ni implementa DISTINCT ON.

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
groups = db.table("products").select("category_id").distinct()
rows = await groups.get()
print(len(rows))  # 3
```

<a id="api-orderby"></a>

### `orderBy()`

```text
orderBy(column: str, direction: str='asc') -> Self
```

Añade ordenación ascendente o descendente. Conserva las reglas anteriores; una dirección inválida produce InvalidQueryException.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |
| `direction` | asc o desc; se recortan espacios y se normaliza a minúsculas. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
ranked = db.table("products").orderBy("price", "desc").orderBy("id")
print((await ranked.pluck("id")).all())  # [3, 1, 2, 4]
```

<a id="api-latest"></a>

### `latest()`

```text
latest(column: str | None=None) -> Self
```

Ordena por más recientes primero. Sin columna usa created_at en tablas crudas y el timestamp de creación configurado en modelos.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

No crea la columna; si no existe, indica una columna apropiada.

```python
query = db.table("products").latest("id")
ids = await query.pluck("id")
print(ids.all())  # [4, 3, 2, 1]
```

<a id="api-oldest"></a>

### `oldest()`

```text
oldest(column: str | None=None) -> Self
```

Ordena por más antiguos primero. Sin columna usa created_at en tablas crudas y el timestamp de creación configurado en modelos.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

No crea la columna; si no existe, indica una columna apropiada.

```python
query = db.table("products").oldest("id")
ids = await query.pluck("id")
print(ids.all())  # [1, 2, 3, 4]
```

<a id="api-groupby"></a>

### `groupBy()`

```text
groupBy(*columns: str) -> Self
```

Añade columnas de agrupación. Las proyecciones y los agregados deben ser compatibles con GROUP BY en el motor utilizado.

| Parámetro | Uso |
| --- | --- |
| `columns` | Nombres de columnas como argumentos separados; pueden estar calificados por tabla o alias. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").select("active")
query.selectRaw("COUNT(*)", alias="total").groupBy("active")
rows = await query.get()
print([row["total"] for row in rows])  # [2, 2]
```

<a id="api-limit"></a>

### `limit()`

```text
limit(value: int) -> Self
```

Establece máximo de filas; admite cero. Reemplaza el valor previo de esa opción.

| Parámetro | Uso |
| --- | --- |
| `value` | Valor de la opción o texto literal del filtro. Los límites/offsets deben ser enteros no negativos y no bool. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Rechaza negativos, bool y tipos distintos de int con InvalidQueryException.

```python
query = db.table("products").orderBy("id").limit(2)
ids = await query.pluck("id")
print(ids.all())  # [1, 2]
```

<a id="api-take"></a>

### `take()`

```text
take(value: int) -> Self
```

Establece máximo de filas (alias de limit); admite cero. Reemplaza el valor previo de esa opción.

| Parámetro | Uso |
| --- | --- |
| `value` | Valor de la opción o texto literal del filtro. Los límites/offsets deben ser enteros no negativos y no bool. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Rechaza negativos, bool y tipos distintos de int con InvalidQueryException.

```python
query = db.table("products").orderBy("id").take(2)
ids = await query.pluck("id")
print(ids.all())  # [1, 2]
```

<a id="api-offset"></a>

### `offset()`

```text
offset(value: int) -> Self
```

Establece filas a omitir; admite cero. Reemplaza el valor previo de esa opción.

| Parámetro | Uso |
| --- | --- |
| `value` | Valor de la opción o texto literal del filtro. Los límites/offsets deben ser enteros no negativos y no bool. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Rechaza negativos, bool y tipos distintos de int con InvalidQueryException.

```python
query = db.table("products").orderBy("id").offset(2).limit(2)
ids = await query.pluck("id")
print(ids.all())  # [3, 4]
```

<a id="api-skip"></a>

### `skip()`

```text
skip(value: int) -> Self
```

Establece filas a omitir (alias de offset); admite cero. Reemplaza el valor previo de esa opción.

| Parámetro | Uso |
| --- | --- |
| `value` | Valor de la opción o texto literal del filtro. Los límites/offsets deben ser enteros no negativos y no bool. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Rechaza negativos, bool y tipos distintos de int con InvalidQueryException.

```python
query = db.table("products").orderBy("id").skip(2).limit(2)
ids = await query.pluck("id")
print(ids.all())  # [3, 4]
```

<a id="api-forpage"></a>

### `forPage()`

```text
forPage(page: int, per_page: int=15) -> Self
```

Configura limit=per_page y offset=(page-1)*per_page sin ejecutar consultas.

| Parámetro | Uso |
| --- | --- |
| `page` | Número de página, entero >=1, sin aceptar bool. |
| `per_page` | Tamaño de página, entero >=1; predeterminado 15. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Página y tamaño deben ser enteros positivos; no devuelve Paginator.

```python
query = db.table("products").orderBy("id").forPage(2, 2)
ids = await query.pluck("id")
print(ids.all())  # [3, 4]
```

<a id="aggregate-rows"></a>

## Agregar filas agrupadas, distintas o combinadas

Un agregado o `exists()` ignora el orden, el límite y el desplazamiento exteriores. Cada rama añadida con `union()` o `unionAll()` conserva su propio orden y límites. Con `distinct()`, `groupBy()`, `having()` o una unión, el agregado opera sobre las filas proyectadas.

- `count()` cuenta esas filas. `count("name")` omite las filas donde `name` es nulo.
- Al agrupar sin una proyección explícita solo están disponibles las columnas de agrupación. Si falta la columna del agregado, se lanza `QueryException`.
- Para calcular un total por grupo, usa `selectRaw("SUM(price)", alias="total")` y ejecuta `await query.get()`. Para promediar esos totales, usa `await query.avg("total")`.
- En una unión, proyecta columnas compatibles en cada rama. Usa el nombre proyectado para el agregado.

El [comando completo](#construir-y-ejecutar-una-consulta) agrupa productos según `active`. Los grupos suman 35 y 105, así que el promedio de los dos totales es 70. El promedio de los cuatro precios individuales sería 35.

```python
grouped = db.table("products").select("category_id").groupBy("category_id")
groups = await grouped.having("category_id", ">", 0).get()
print([row["category_id"] for row in groups])

active = db.table("products").select("name").where("active", True)
stocked = db.table("products").select("name").where("stock", ">", 0)
unique_rows = await active.clone().union(stocked).get()
all_rows = await active.clone().unionAll(stocked).get()
print(len(unique_rows), len(all_rows))  # 4 5
```

<a id="api-count"></a>

### `count()`

```text
async count(column: str='*') -> int
```

Cuenta filas coincidentes; column="*" cuenta todas y una columna cuenta sus valores no NULL.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** `int`.

Consulta [cómo afectan las proyecciones y los límites al resultado](#aggregate-rows).

```python
active_count = await db.table("products").where("active", True).count()
print(active_count)  # 2
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-exists"></a>

### `exists()`

```text
async exists() -> bool
```

Comprueba existencia mediante SELECT limitado a una fila.

**Resultado:** `bool`.

Consulta [cómo afectan las proyecciones y los límites al resultado](#aggregate-rows).

```python
has_active = await db.table("products").where("active", True).exists()
print(has_active)  # True
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-doesntexist"></a>

### `doesntExist()`

```text
async doesntExist() -> bool
```

Invierte el resultado de exists().

**Resultado:** `bool`.

Consulta [cómo afectan las proyecciones y los límites al resultado](#aggregate-rows).

```python
empty = await db.table("products").where("active", True).doesntExist()
print(empty)  # False
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-max"></a>

### `max()`

```text
async max(column: str) -> Any
```

Devuelve el máximo; sin valores devuelve None.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** `Any`.

Consulta [cómo afectan las proyecciones y los límites al resultado](#aggregate-rows).

```python
highest = await db.table("products").where("active", True).max("price")
print(highest)  # 20
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-min"></a>

### `min()`

```text
async min(column: str) -> Any
```

Devuelve el mínimo; sin valores devuelve None.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** `Any`.

Consulta [cómo afectan las proyecciones y los límites al resultado](#aggregate-rows).

```python
lowest = await db.table("products").where("active", True).min("price")
print(lowest)  # 15
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-avg"></a>

### `avg()`

```text
async avg(column: str) -> float | None
```

Devuelve la media convertida a float, o None sin valores.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** `float | None`.

Consulta [cómo afectan las proyecciones y los límites al resultado](#aggregate-rows).

```python
mean = await db.table("products").where("active", True).avg("price")
print(mean)  # 17.5
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-sum"></a>

### `sum()`

```text
async sum(column: str) -> Any
```

Devuelve la suma; sin valores devuelve 0.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** `Any`.

Consulta [cómo afectan las proyecciones y los límites al resultado](#aggregate-rows).

```python
total = await db.table("products").where("active", True).sum("price")
print(total)  # 35
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-raw-connection"></a>

### `connection()`

```text
connection(name: str) -> Self
```

Selecciona una conexión registrada en este builder sin alterar el gateway DB compartido.

| Parámetro | Uso |
| --- | --- |
| `name` | Nombre de una conexión registrada en la aplicación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

```python
catalog = db.table("products").connection("docs_queries")
print(await catalog.count())  # 4
```

<a id="api-raw-table"></a>

### `table()`

```text
table(name: str | TableDefinition, *, alias: str | None=None) -> Self
```

Reemplaza la tabla y el alias conservando las cláusulas existentes.

| Parámetro | Uso |
| --- | --- |
| `name` | Nombre de tabla (`products` o `sales.products`) o una `TableDefinition` con sus tipos de columna. |
| `alias` | Alias SQL de la proyección o tabla derivada; se utiliza para referenciar su resultado. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

```python
query = db.table("products").where("active", True)
rows = await query.table("products", alias="p").select("p.name").get()
print(len(rows))  # 2
```

<a id="api-raw-get"></a>

### `get()`

```text
async get() -> Collection
```

Ejecuta SELECT y devuelve Collection de diccionarios. No hidrata modelos ni aplica sus eventos, scopes o casts.

**Resultado:** `Collection`.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

```python
rows = await db.table("products").orderBy("id").get()
print([row["id"] for row in rows])  # [1, 2, 3, 4]
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-raw-first"></a>

### `first()`

```text
async first() -> dict[str, Any] | None
```

Lee como máximo una fila desde un clon y respeta el desplazamiento. Devuelve `None` si el límite es cero o no hay coincidencias. El builder original conserva sus límites.

**Resultado:** `dict[str, Any] | None`.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

```python
product = await db.table("products").orderBy("id").first()
if product is not None:
    print(product["name"])  # Orionis kit
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-raw-value"></a>

### `value()`

```text
async value(column: str) -> Any
```

Selecciona una columna en una copia y devuelve su primer valor o None. None también puede ser un valor SQL NULL.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** `Any`.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

```python
name = await db.table("products").where("id", 1).value("name")
print(name)  # Orionis kit
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-raw-pluck"></a>

### `pluck()`

```text
async pluck(column: str) -> Collection
```

Selecciona una columna y devuelve una Collection de sus valores, conservando el orden de la consulta.

| Parámetro | Uso |
| --- | --- |
| `column` | Nombre de la columna, opcionalmente calificado por tabla o alias. |

**Resultado:** `Collection`.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

```python
names = await db.table("products").orderBy("id").pluck("name")
print(names.all())  # ["Orionis kit", "Python guide", "Orionis pro", "Plain pack"]
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-raw-paginate"></a>

### `paginate()`

```text
async paginate(page: int=1, per_page: int=15) -> Paginator
```

Configura la página y ejecuta count seguido de get para construir un Paginator de diccionarios.

| Parámetro | Uso |
| --- | --- |
| `page` | Número de página, entero >=1, sin aceptar bool. |
| `per_page` | Tamaño de página, entero >=1; predeterminado 15. |

**Resultado:** `Paginator`.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

```python
page = await db.table("products").orderBy("id").paginate(page=2, per_page=2)
print(page.total, page.lastPage, page.hasNext)  # 4 2 False
print([row["id"] for row in page.items])  # [3, 4]
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

[Fachada DB](/es/database/db-facade) · [Consultas ORM](/es/orm/querying) · [Escenario de pruebas](/es/orm/testing)

<!-- Preserve established links to this chapter. -->
<a id="construir-y-ejecutar-una-consulta"></a>
<a id="consultar-una-tabla-dentro-de-un-esquema"></a>
<a id="resultados-de-tablas-y-modelos"></a>

## Construir y ejecutar una consulta completa

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Prepara `app/services/query_demo.py` del [ejemplo de la fachada DB](/es/database/db-facade#query-demo-data). Sus cuatro productos, categorías y conexión aislada dan contexto a este capítulo. Guarda el siguiente módulo completo de comando.
Guarda `app/console/commands/query_builder_demo_command.py`:

```python
"""Check db:read-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager

ACTIVE_FILTER = True


class DbReadDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:read-demo"
    description: str = "Run the isolated db:read-demo example."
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
            base = db.table("products").where("active", ACTIVE_FILTER)
            stocked = base.clone().where("stock", ">", 0).orderBy("id")
            self.writeLine(f"base_count={await base.count()}")
            self.writeLine(f"stocked_ids={[row['id'] for row in await stocked.get()]}")
            self.writeLine(
                f"name={await db.table('products').where('id', 1).value('name')}",
            )
            self.writeLine(
                f"missing={await db.table('products').where('id', 999).first()}",
            )
            self.writeLine(
                f"names={list(await db.table('products').orderBy('id').pluck('name'))}",
            )
            page = await db.table("products").orderBy("id").paginate(page=2, per_page=2)
            self.writeLine(
                (
                    "page="
                    f"{page.page}"
                    "/"
                    f"{page.lastPage}"
                    ":total="
                    f"{page.total}"
                    ":ids="
                    f"{[row['id'] for row in page.items]}"
                ),
            )
            self.writeLine(f"sum={await db.table('products').sum('price')}")
            totals = db.table("products").groupBy("active").selectRaw(
                "SUM(price)", alias="total",
            )
            self.writeLine(f"mean_group_total={await totals.avg('total')}")
            chunks = [
                [row["id"] for row in group]
                async for group in db.table("products").orderBy("id").chunks(size=3)
            ]
            self.writeLine(f"chunks={chunks}")
        return 0
```

```shell
uv run orionis db:read-demo
```

Salida esperada:

```text
base_count=2
stocked_ids=[1]
name=Orionis kit
missing=None
names=['Orionis kit', 'Python guide', 'Orionis pro', 'Plain pack']
page=2/2:total=4:ids=[3, 4]
sum=140
mean_group_total=70.0
chunks=[[1, 2, 3], [4]]
```
