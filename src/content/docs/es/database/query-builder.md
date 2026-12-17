---
title: "Query Builder: selección y resultados"
description: "Construye consultas sin modelos, proyecta columnas, ordena, pagina y obtiene agregados con la API compartida del ORM."
editUrl: true
lastUpdated: false
---

Un builder compone una consulta antes de ejecutarla. `db.table(...)` devuelve un builder mutable nuevo; métodos como `where`, `select` y `orderBy` son síncronos. Los terminales como `get`, `first` y `count` llevan `await`. Una consulta de tabla devuelve diccionarios; una consulta de modelo devuelve instancias.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

## Mutación, resultados y paginación

Cada cláusula modifica el mismo builder y devuelve `Self`. Clona antes de crear ramas; no compartas builders entre tareas concurrentes. `toPlan()` expone su plan vivo, no una instantánea separada; `clone()` lo copia y `adoptPlan(plan)` adopta el objeto recibido: clónalo primero cuando necesites aislarlo. `toSql(literal_binds=False)` es una vista previa síncrona; `literal_binds=True` puede exponer datos y solo corresponde a diagnósticos controlados.

`get()` devuelve `Collection[dict]`, `first()` un diccionario o `None`, `value(column)` un escalar o `None` y `pluck(column)` una `Collection` de valores. `count()` devuelve un entero; `sum()` sin filas devuelve `0`, mientras `min`, `max` y `avg` devuelven `None`. Una colección ya está materializada: recorrerla no ejecuta otra consulta. No añade comportamiento de modelo.

`paginate(page=1, per_page=15)` requiere página y tamaño enteros positivos y devuelve `Paginator` con `items`, `total`, `page`, `perPage`, `lastPage`, `hasNext` y `hasPrevious`. Contar y leer son operaciones SQL distintas, sin una instantánea garantizada fuera de una transacción explícita. El paginador raw aplica límite/offset al builder mutable. `chunks(size=1000)` es un iterador asíncrono de lotes por offset: usa un orden determinista y considera las escrituras concurrentes o evita modificar las filas recorridas.

`DB.table()` acepta un nombre o `TableDefinition`. Una tabla nombrada refleja los tipos temporales al ejecutar; una definición explícita aporta tipos. La proyección ejecutada puede diferir de `toSql()` después de la reflexión del catálogo. Consulta [columnas tipadas y reflexión](/es/database/db-facade).

## Tablas con schema y diferencias con modelos

Usa `"sales.products"` como nombre lógico y un alias separado como `p`; referencia `p.id` coherentemente. El schema debe existir y ser compatible con el motor. SQLite no crea schemas PostgreSQL por recibir un nombre con punto: su modelo de bases adjuntas es distinto. La [guía de joins](/es/database/joins-and-subqueries#schema-joins) explica las referencias entre schemas.

`Model.query()` devuelve modelos con sus reglas de scopes e hidratación; `DB.table()` devuelve diccionarios. Un nombre de tabla o `TableDefinition` no convierte una consulta raw en consulta de modelo. Los binarios leídos por nombre conservan su representación nativa; solo un almacenamiento pickle explícitamente tipado y de confianza debe deserializarse con `PickleType`.

Las expresiones siguientes utilizan `db` dentro del comando demostrado, después de preparar el fixture. Son expresiones de referencia de API, no archivos adicionales de aplicación.

<a id="api-chunks"></a>

### `chunks()`

```text
async chunks(size: int = 1000) -> AsyncIterator[Collection]
```

Recorre lotes acotados por offset mediante `async for`; `size` debe ser un entero positivo. Utiliza un orden determinista. El comando completo anterior muestra la invocación y sus dos lotes.

## Referencia por operación

<a id="api-tosql"></a>

### `toSql()`

```text
toSql(*, literal_binds: bool = False) -> str
```

Compila el SELECT actual como una cadena para depuración. Es síncrono: se llama **sin `await`** sobre un builder de `DB.table()` o de modelos. No ejecuta SQL, no crea un engine ni abre una conexión a la base de datos. Los builders requieren una aplicación inicializada o un `ConnectionResolver` configurado para resolver la configuración de su conexión; la tabla no necesita existir.

Expresión dentro del comando preparado: `( db.table("products") .select("id", "name", "price") .where("active", True) .whereIn("id", [1, 2]) .orderBy("id") .limit(10) ) sql = query.toSql() debug_sql = query.toSql(literal_binds=True)`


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

Expresión dentro del comando preparado: `db.table("products").where("active", True).toPlan()`


<a id="api-clone"></a>

### `clone()`

```text
clone() -> Self
```

Copia las listas del plan para ramificar una consulta. Las cláusulas existentes, la tabla y los planes anidados conservan referencias compartidas; no es una copia profunda.

**Resultado:** un builder nuevo (`Self`), con listas de plan copiadas; no ejecuta SQL.

Expresión dentro del comando preparado: `db.table("products").where("active", True).clone().where("stock", ">", 0)`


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

Expresión dentro del comando preparado: `db.table("products").adoptPlan(db.table("products").where("stock", ">", 0).toPlan())`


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

Expresión dentro del comando preparado: `db.table("products").adoptConnection("docs_queries")`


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

Expresión dentro del comando preparado: `db.table("products").select("id", "name")`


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

Expresión dentro del comando preparado: `db.table("products").select("id").addSelect("name")`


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

Expresión dentro del comando preparado: `db.table("products").select("id").selectRaw("price * :factor", {"factor": 2}, alias="double_price")`


<a id="api-distinct"></a>

### `distinct()`

```text
distinct() -> Self
```

Solicita SELECT DISTINCT sobre la proyección completa. No recibe nombres de columnas ni implementa DISTINCT ON.

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Expresión dentro del comando preparado: `db.table("products").select("category_id").distinct()`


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

Expresión dentro del comando preparado: `db.table("products").orderBy("price", "desc").orderBy("id")`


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

Expresión dentro del comando preparado: `db.table("products").latest("id")`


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

Expresión dentro del comando preparado: `db.table("products").oldest("id")`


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

Expresión dentro del comando preparado: `db.table("products").select("category_id").selectRaw("COUNT(*)", alias="total").groupBy("category_id")`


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

Expresión dentro del comando preparado: `db.table("products").orderBy("id").limit(10)`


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

Expresión dentro del comando preparado: `db.table("products").orderBy("id").take(10)`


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

Expresión dentro del comando preparado: `db.table("products").orderBy("id").offset(10)`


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

Expresión dentro del comando preparado: `db.table("products").orderBy("id").skip(10)`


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

Expresión dentro del comando preparado: `db.table("products").orderBy("id").forPage(2, 20)`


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

Los agregados clonan el plan y quitan orden, limit y offset; conservan filtros, grupos, HAVING y uniones. Con GROUP BY, salvo count("*"), el terminal escalar devuelve el primer valor calculado, no un resultado por grupo. count("*") cuenta las filas del resultado derivado cuando hay grupos, DISTINCT o UNION. Para agregados por grupo usa selectRaw(...).groupBy(...).get(). exists() quita el offset, establece limit=1 y no carga toda la colección.

Expresión dentro del comando preparado: `await db.table("products").where("active", True).count()`


**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-exists"></a>

### `exists()`

```text
async exists() -> bool
```

Comprueba existencia mediante SELECT limitado a una fila.

**Resultado:** `bool`.

Los agregados clonan el plan y quitan orden, limit y offset; conservan filtros, grupos, HAVING y uniones. Con GROUP BY, salvo count("*"), el terminal escalar devuelve el primer valor calculado, no un resultado por grupo. count("*") cuenta las filas del resultado derivado cuando hay grupos, DISTINCT o UNION. Para agregados por grupo usa selectRaw(...).groupBy(...).get(). exists() quita el offset, establece limit=1 y no carga toda la colección.

Expresión dentro del comando preparado: `await db.table("products").where("active", True).exists()`


**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-doesntexist"></a>

### `doesntExist()`

```text
async doesntExist() -> bool
```

Invierte el resultado de exists().

**Resultado:** `bool`.

Los agregados clonan el plan y quitan orden, limit y offset; conservan filtros, grupos, HAVING y uniones. Con GROUP BY, salvo count("*"), el terminal escalar devuelve el primer valor calculado, no un resultado por grupo. count("*") cuenta las filas del resultado derivado cuando hay grupos, DISTINCT o UNION. Para agregados por grupo usa selectRaw(...).groupBy(...).get(). exists() quita el offset, establece limit=1 y no carga toda la colección.

Expresión dentro del comando preparado: `await db.table("products").where("active", True).doesntExist()`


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

Los agregados clonan el plan y quitan orden, limit y offset; conservan filtros, grupos, HAVING y uniones. Con GROUP BY, salvo count("*"), el terminal escalar devuelve el primer valor calculado, no un resultado por grupo. count("*") cuenta las filas del resultado derivado cuando hay grupos, DISTINCT o UNION. Para agregados por grupo usa selectRaw(...).groupBy(...).get(). exists() quita el offset, establece limit=1 y no carga toda la colección.

Expresión dentro del comando preparado: `await db.table("products").where("active", True).max("price")`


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

Los agregados clonan el plan y quitan orden, limit y offset; conservan filtros, grupos, HAVING y uniones. Con GROUP BY, salvo count("*"), el terminal escalar devuelve el primer valor calculado, no un resultado por grupo. count("*") cuenta las filas del resultado derivado cuando hay grupos, DISTINCT o UNION. Para agregados por grupo usa selectRaw(...).groupBy(...).get(). exists() quita el offset, establece limit=1 y no carga toda la colección.

Expresión dentro del comando preparado: `await db.table("products").where("active", True).min("price")`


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

Los agregados clonan el plan y quitan orden, limit y offset; conservan filtros, grupos, HAVING y uniones. Con GROUP BY, salvo count("*"), el terminal escalar devuelve el primer valor calculado, no un resultado por grupo. count("*") cuenta las filas del resultado derivado cuando hay grupos, DISTINCT o UNION. Para agregados por grupo usa selectRaw(...).groupBy(...).get(). exists() quita el offset, establece limit=1 y no carga toda la colección.

Expresión dentro del comando preparado: `await db.table("products").where("active", True).avg("price")`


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

Los agregados clonan el plan y quitan orden, limit y offset; conservan filtros, grupos, HAVING y uniones. Con GROUP BY, salvo count("*"), el terminal escalar devuelve el primer valor calculado, no un resultado por grupo. count("*") cuenta las filas del resultado derivado cuando hay grupos, DISTINCT o UNION. Para agregados por grupo usa selectRaw(...).groupBy(...).get(). exists() quita el offset, establece limit=1 y no carga toda la colección.

Expresión dentro del comando preparado: `await db.table("products").where("active", True).sum("price")`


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

Expresión dentro del comando preparado: `db.table("products").connection("docs_queries")`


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

Expresión dentro del comando preparado: `db.table("products").where("active", True).table("products", alias="p")`


<a id="api-raw-get"></a>

### `get()`

```text
async get() -> Collection
```

Ejecuta SELECT y devuelve Collection de diccionarios. No hidrata modelos ni aplica sus eventos, scopes o casts.

**Resultado:** `Collection`.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

Expresión dentro del comando preparado: `await db.table("products").orderBy("id").get()`


**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-raw-first"></a>

### `first()`

```text
async first() -> dict[str, Any] | None
```

Consulta una copia con limit=1 y devuelve un dict o None, sin cambiar el límite del builder original.

**Resultado:** `dict[str, Any] | None`.

Los terminales requieren una tabla seleccionada y la aplicación iniciada. Los errores de consulta se propagan; paginate necesita enteros positivos y utiliza dos consultas, no una instantánea atómica.

Expresión dentro del comando preparado: `await db.table("products").orderBy("id").first()`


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

Expresión dentro del comando preparado: `await db.table("products").where("id", 1).value("name")`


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

Expresión dentro del comando preparado: `await db.table("products").orderBy("id").pluck("name")`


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

Expresión dentro del comando preparado: `await db.table("products").orderBy("id").paginate(page=1, per_page=15)`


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
chunks=[[1, 2, 3], [4]]
```
