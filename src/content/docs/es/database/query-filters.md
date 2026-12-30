---
title: "Filtros y condiciones"
description: "Combina condiciones, grupos lógicos, NULL, rangos, patrones y SQL enlazado sin interpolar valores de usuario."
editUrl: true
lastUpdated: false
---

Los filtros describen un conjunto de filas. `where("stock", 5)` expresa igualdad; `where("stock", ">", 0)` indica un operador. Los valores se enlazan como parámetros. Los identificadores y el SQL raw siguen siendo estructura SQL controlada por la aplicación.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

Usa cada fragmento en un método asíncrono del servicio con su acceso a datos inyectado. Para reproducir los resultados, usa el [catálogo de cuatro productos](/es/database/db-facade#query-demo-data) dentro de `async with query_demo_database(manager) as db:`. Prueba cada escritura con datos temporales recién creados.

## Agrupar alternativas expresamente

El callback del ejemplo produce `active = true AND (stock > 0 OR price < 20)`. Sin agrupar, la precedencia `AND`/`OR` puede admitir productos inactivos. Las condiciones se combinan en el orden declarado: `A OR B AND C` se convierte en `(A OR B) AND C`. El callback debe ser síncrono: configura condiciones y su retorno se ignora. No puede esperar otro servicio.

`whereColumn` compara dos identificadores, no un identificador y un literal. `whereIn` admite un iterable o subconsulta compatible; IN vacío no encuentra filas y NOT IN vacío no excluye filas. `whereBetween` utiliza exactamente dos extremos inclusivos. NULL requiere `whereNull`/`whereNotNull`; la lógica SQL de tres valores hace que negar un predicado no siempre sea su complemento.

Un callback de grupo vacío representa una condición verdadera: `orWhere(lambda group: None)` puede ampliar el resultado a todas las filas. No generes grupos OR vacíos a partir de filtros opcionales; `where({})` vacío no añade condiciones.

```python
from orionis.support.facades import DB

db = DB.connection("docs_queries")
preview = await db.table("products").orderBy("id").limit(2).get()
print([row["id"] for row in preview])  # [1, 2]
```

## Texto, SQL raw y HAVING

`whereLike` recibe un patrón SQL donde `%` y `_` son comodines; `whereStartsWith`, `whereEndsWith` y `whereContains` añaden sus límites de patrón sin escapar `%` o `_` del valor. Esos caracteres conservan la semántica de comodín SQL; utiliza una estrategia de escape explícita compatible con el motor cuando necesites una coincidencia literal. Las mayúsculas dependen del operador, dialecto y collation; `whereILike` solicita comparación sin distinguirlas. La sintaxis y disponibilidad de regex dependen del backend; no hay un motor regex universal.

`whereRaw(sql, bindings)` y `havingRaw(...)` enlazan únicamente valores. El texto SQL y los identificadores siguen siendo código de confianza. `WHERE` selecciona filas antes de agrupar; `HAVING` filtra grupos. Una proyección agrupada debe elegir columnas agrupadas o agregados, como en el ejemplo ejecutable.

Utiliza builders nuevos para alternativas separadas. Antes de actualizar o eliminar, comprueba que la condición identifica las filas previstas; `limit()` de una SELECT no limita esas escrituras. Consulta [escrituras](/es/database/query-writes).


## Referencia por operación

<a id="api-where"></a>

### `where()`

```text
where(column: Any, *args: Any) -> Self
```

Añade condiciones con AND. Admite igualdad, operador explícito, dict de igualdades y callback agrupado.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `args` | Un valor para igualdad o dos argumentos (operador, valor). Las formas dict y callback no necesitan estos argumentos. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Operadores admitidos: =, ==, !=, <>, <, <=, >, >=, like, not like, ilike y not ilike. Un operador no admitido o aridad incorrecta produce InvalidQueryException. Con None, sólo =/== se convierten en IS NULL y !=/<> en IS NOT NULL. Los demás operadores no reciben esa conversión y pueden fallar al compilar.

```python
query = db.table("products").where("active", True).where("stock", ">", 0)
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwhere"></a>

### `orWhere()`

```text
orWhere(column: Any, *args: Any) -> Self
```

Añade condiciones con OR. Admite igualdad, operador explícito, dict de igualdades y callback agrupado.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `args` | Un valor para igualdad o dos argumentos (operador, valor). Las formas dict y callback no necesitan estos argumentos. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Operadores admitidos: =, ==, !=, <>, <, <=, >, >=, like, not like, ilike y not ilike. Un operador no admitido o aridad incorrecta produce InvalidQueryException. Con None, sólo =/== se convierten en IS NULL y !=/<> en IS NOT NULL. Los demás operadores no reciben esa conversión y pueden fallar al compilar.

```python
query = db.table("products").where("active", True).orWhere("stock", ">", 0)
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherein"></a>

### `whereIn()`

```text
whereIn(column: str, values: Any) -> Self
```

Filtra por pertenencia a un iterable o subconsulta, combinado con AND.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `values` | Valores que se insertan/actualizan, o iterable/subconsulta en los filtros de pertenencia; consulta el comportamiento de esta operación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El iterable se materializa al configurar la cláusula; una Collection se desempaqueta. IN([]) no coincide con filas y NOT IN([]) no excluye filas, incluso si la columna es NULL. None no es un iterable vacío: produce TypeError al construir la cláusula.

```python
query = db.table("products").where("active", True).whereIn("id", [1, 2, 3])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherein"></a>

### `orWhereIn()`

```text
orWhereIn(column: str, values: Any) -> Self
```

Filtra por pertenencia a un iterable o subconsulta, combinado con OR.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `values` | Valores que se insertan/actualizan, o iterable/subconsulta en los filtros de pertenencia; consulta el comportamiento de esta operación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El iterable se materializa al configurar la cláusula; una Collection se desempaqueta. IN([]) no coincide con filas y NOT IN([]) no excluye filas, incluso si la columna es NULL. None no es un iterable vacío: produce TypeError al construir la cláusula.

```python
query = db.table("products").where("active", True).orWhereIn("id", [1, 2, 3])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotin"></a>

### `whereNotIn()`

```text
whereNotIn(column: str, values: Any) -> Self
```

Filtra por exclusión a un iterable o subconsulta, combinado con AND.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `values` | Valores que se insertan/actualizan, o iterable/subconsulta en los filtros de pertenencia; consulta el comportamiento de esta operación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El iterable se materializa al configurar la cláusula; una Collection se desempaqueta. IN([]) no coincide con filas y NOT IN([]) no excluye filas, incluso si la columna es NULL. None no es un iterable vacío: produce TypeError al construir la cláusula.

```python
query = db.table("products").where("active", True).whereNotIn("id", [1, 2, 3])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherenotin"></a>

### `orWhereNotIn()`

```text
orWhereNotIn(column: str, values: Any) -> Self
```

Filtra por exclusión a un iterable o subconsulta, combinado con OR.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `values` | Valores que se insertan/actualizan, o iterable/subconsulta en los filtros de pertenencia; consulta el comportamiento de esta operación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El iterable se materializa al configurar la cláusula; una Collection se desempaqueta. IN([]) no coincide con filas y NOT IN([]) no excluye filas, incluso si la columna es NULL. None no es un iterable vacío: produce TypeError al construir la cláusula.

```python
query = db.table("products").where("active", True).orWhereNotIn("id", [1, 2, 3])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenull"></a>

### `whereNull()`

```text
whereNull(column: str) -> Self
```

Añade IS NULL con AND; comprueba ausencia SQL, no una cadena vacía.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").where("active", True).whereNull("description")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherenull"></a>

### `orWhereNull()`

```text
orWhereNull(column: str) -> Self
```

Añade IS NULL con OR; comprueba ausencia SQL, no una cadena vacía.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").where("active", True).orWhereNull("description")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotnull"></a>

### `whereNotNull()`

```text
whereNotNull(column: str) -> Self
```

Añade IS NOT NULL con AND; comprueba ausencia SQL, no una cadena vacía.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").where("active", True).whereNotNull("description")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherenotnull"></a>

### `orWhereNotNull()`

```text
orWhereNotNull(column: str) -> Self
```

Añade IS NOT NULL con OR; comprueba ausencia SQL, no una cadena vacía.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").where("active", True).orWhereNotNull("description")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherebetween"></a>

### `whereBetween()`

```text
whereBetween(column: str, bounds: Iterable[Any]) -> Self
```

Añade BETWEEN con dos límites inclusivos.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `bounds` | Iterable de exactamente dos límites, inferior y superior, incluidos por BETWEEN. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Una cantidad distinta de dos límites produce InvalidQueryException al construir la cláusula.

```python
query = db.table("products").whereBetween("price", [10, 100])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotbetween"></a>

### `whereNotBetween()`

```text
whereNotBetween(column: str, bounds: Iterable[Any]) -> Self
```

Añade NOT BETWEEN con dos límites inclusivos.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `bounds` | Iterable de exactamente dos límites, inferior y superior, incluidos por BETWEEN. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Una cantidad distinta de dos límites produce InvalidQueryException al construir la cláusula.

```python
query = db.table("products").whereNotBetween("price", [10, 100])
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherelike"></a>

### `whereLike()`

```text
whereLike(column: str, pattern: str) -> Self
```

Añade el patrón LIKE. % y _ mantienen su significado de comodines.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `pattern` | Patrón del operador LIKE/ILIKE o de expresión regular del motor; se enlaza como valor. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

La sensibilidad a mayúsculas depende del operador, dialecto y collation. El compilador adapta ILIKE mediante SQLAlchemy; no promete idéntica collation entre motores.

```python
query = db.table("products").whereLike("name", "%orionis%")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotlike"></a>

### `whereNotLike()`

```text
whereNotLike(column: str, pattern: str) -> Self
```

Añade el patrón NOT LIKE. % y _ mantienen su significado de comodines.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `pattern` | Patrón del operador LIKE/ILIKE o de expresión regular del motor; se enlaza como valor. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

La sensibilidad a mayúsculas depende del operador, dialecto y collation. El compilador adapta ILIKE mediante SQLAlchemy; no promete idéntica collation entre motores.

```python
query = db.table("products").whereNotLike("name", "%orionis%")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-whereilike"></a>

### `whereILike()`

```text
whereILike(column: str, pattern: str) -> Self
```

Añade el patrón ILIKE. % y _ mantienen su significado de comodines.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `pattern` | Patrón del operador LIKE/ILIKE o de expresión regular del motor; se enlaza como valor. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

La sensibilidad a mayúsculas depende del operador, dialecto y collation. El compilador adapta ILIKE mediante SQLAlchemy; no promete idéntica collation entre motores.

```python
query = db.table("products").whereILike("name", "%orionis%")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherenotilike"></a>

### `whereNotILike()`

```text
whereNotILike(column: str, pattern: str) -> Self
```

Añade el patrón NOT ILIKE. % y _ mantienen su significado de comodines.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `pattern` | Patrón del operador LIKE/ILIKE o de expresión regular del motor; se enlaza como valor. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

La sensibilidad a mayúsculas depende del operador, dialecto y collation. El compilador adapta ILIKE mediante SQLAlchemy; no promete idéntica collation entre motores.

```python
query = db.table("products").whereNotILike("name", "%orionis%")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherestartswith"></a>

### `whereStartsWith()`

```text
whereStartsWith(column: str, value: str) -> Self
```

Busca texto que empieza por el valor literal; el compilador usa LIKE con el prefijo/sufijo correspondiente.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `value` | Valor de la opción o texto literal del filtro. Los límites/offsets deben ser enteros no negativos y no bool. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

No se activa autoescape: los caracteres % y _ dentro del valor conservan semántica de comodín.

```python
query = db.table("products").whereStartsWith("name", "Orionis")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-whereendswith"></a>

### `whereEndsWith()`

```text
whereEndsWith(column: str, value: str) -> Self
```

Busca texto que termina en el valor literal; el compilador usa LIKE con el prefijo/sufijo correspondiente.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `value` | Valor de la opción o texto literal del filtro. Los límites/offsets deben ser enteros no negativos y no bool. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

No se activa autoescape: los caracteres % y _ dentro del valor conservan semántica de comodín.

```python
query = db.table("products").whereEndsWith("name", "kit")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherecontains"></a>

### `whereContains()`

```text
whereContains(column: str, value: str) -> Self
```

Busca texto que contiene el valor literal; el compilador usa LIKE con el prefijo/sufijo correspondiente.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `value` | Valor de la opción o texto literal del filtro. Los límites/offsets deben ser enteros no negativos y no bool. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

No se activa autoescape: los caracteres % y _ dentro del valor conservan semántica de comodín.

```python
query = db.table("products").whereContains("name", "pro")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-whereregexpmatch"></a>

### `whereRegexpMatch()`

```text
whereRegexpMatch(column: str, pattern: str) -> Self
```

Busca coincidencia de expresión regular usando la operación regexp_match del dialecto.

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `pattern` | Patrón del operador LIKE/ILIKE o de expresión regular del motor; se enlaza como valor. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El lenguaje regex y su disponibilidad dependen del motor. Una expresión compilable no garantiza soporte del servidor.

```python
query = db.table("products").whereRegexpMatch("name", "^Orionis")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-wherecolumn"></a>

### `whereColumn()`

```text
whereColumn(first: str, operator: str, second: str) -> Self
```

Compara dos referencias de columna con AND; el segundo operando no es un valor enlazado.

| Parámetro | Uso |
| --- | --- |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El operador se valida contra SUPPORTED_OPERATORS; los nombres de columnas deben proceder de la aplicación.

```python
query = db.table("products").whereColumn("stock", ">=", "reserved")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwherecolumn"></a>

### `orWhereColumn()`

```text
orWhereColumn(first: str, operator: str, second: str) -> Self
```

Compara dos referencias de columna con OR; el segundo operando no es un valor enlazado.

| Parámetro | Uso |
| --- | --- |
| `first` | Columna izquierda del ON, o callback síncrono que recibe JoinClause. |
| `operator` | Operador de comparación. En condiciones básicas se valida contra SUPPORTED_OPERATORS. |
| `second` | Referencia de columna derecha, no un valor de usuario. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El operador se valida contra SUPPORTED_OPERATORS; los nombres de columnas deben proceder de la aplicación.

```python
query = db.table("products").where("active", True).orWhereColumn("stock", ">=", "reserved")
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-whereraw"></a>

### `whereRaw()`

```text
whereRaw(sql: str, bindings: dict[str, Any] | None=None) -> Self
```

Añade una expresión SQL confiable con AND, manteniendo separados los parámetros nombrados.

| Parámetro | Uso |
| --- | --- |
| `sql` | Fragmento SQL escrito por el desarrollador; los valores variables se pasan mediante bindings. |
| `bindings` | Diccionario de parámetros nombrados :nombre. None equivale a no añadir bindings. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El builder copia el diccionario de bindings. La sintaxis SQL del fragmento sigue siendo responsabilidad del desarrollador.

```python
query = db.table("products").whereRaw("price >= :minimum", {"minimum": 10})
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-orwhereraw"></a>

### `orWhereRaw()`

```text
orWhereRaw(sql: str, bindings: dict[str, Any] | None=None) -> Self
```

Añade una expresión SQL confiable con OR, manteniendo separados los parámetros nombrados.

| Parámetro | Uso |
| --- | --- |
| `sql` | Fragmento SQL escrito por el desarrollador; los valores variables se pasan mediante bindings. |
| `bindings` | Diccionario de parámetros nombrados :nombre. None equivale a no añadir bindings. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

El builder copia el diccionario de bindings. La sintaxis SQL del fragmento sigue siendo responsabilidad del desarrollador.

```python
query = db.table("products").where("active", True).orWhereRaw("price >= :minimum", {"minimum": 10})
ids = await query.orderBy("id").pluck("id")
print(ids.all())
```

<a id="api-having"></a>

### `having()`

```text
having(column: Any, *args: Any) -> Self
```

Añade un filtro posterior al agrupamiento con AND. Comparte las formas de llamada de where().

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `args` | Un valor para igualdad o dos argumentos (operador, valor). Las formas dict y callback no necesitan estos argumentos. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Un callback recoge sus condiciones where en un grupo HAVING; no añade una subconsulta.

```python
query = db.table("products").select("category_id")
query.selectRaw("COUNT(*)", alias="total").groupBy("category_id")
query.having("category_id", ">", 0)
rows = await query.get()
print([(row["category_id"], row["total"]) for row in rows])
```

<a id="api-orhaving"></a>

### `orHaving()`

```text
orHaving(column: Any, *args: Any) -> Self
```

Añade un filtro posterior al agrupamiento con OR. Comparte las formas de llamada de where().

| Parámetro | Uso |
| --- | --- |
| `column` | Columna de la operación; en where/having también admite un dict de igualdades o un callback de agrupación. |
| `args` | Un valor para igualdad o dos argumentos (operador, valor). Las formas dict y callback no necesitan estos argumentos. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Un callback recoge sus condiciones where en un grupo HAVING; no añade una subconsulta.

```python
query = db.table("products").select("category_id")
query.selectRaw("COUNT(*)", alias="total").groupBy("category_id")
query.having("category_id", "=", 1)
query.orHaving("category_id", ">", 0)
rows = await query.get()
print([(row["category_id"], row["total"]) for row in rows])
```

<a id="api-havingraw"></a>

### `havingRaw()`

```text
havingRaw(sql: str, bindings: dict[str, Any] | None=None) -> Self
```

Añade una condición HAVING con SQL confiable y bindings nombrados; se combina mediante AND.

| Parámetro | Uso |
| --- | --- |
| `sql` | Fragmento SQL escrito por el desarrollador; los valores variables se pasan mediante bindings. |
| `bindings` | Diccionario de parámetros nombrados :nombre. None equivale a no añadir bindings. |

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

```python
query = db.table("products").select("category_id")
query.selectRaw("COUNT(*)", alias="total").groupBy("category_id")
query.havingRaw("COUNT(*) > :minimum", {"minimum": 1})
rows = await query.get()
print([(row["category_id"], row["total"]) for row in rows])
```

[Fachada DB](/es/database/db-facade) · [Consultas ORM](/es/orm/querying) · [Escenario de pruebas](/es/orm/testing)

## Ejecutar filtros agrupados y tipados

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Prepara primero los [datos aislados del ejemplo](/es/database/db-facade#query-demo-data). Este comando utiliza únicamente esa base temporal. Guarda el módulo completo siguiente.
Guarda `app/console/commands/query_filters_demo_command.py`:

```python
"""Check db:filter-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager

ACTIVE_FILTER = True


class DbFilterDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:filter-demo"
    description: str = "Run the isolated db:filter-demo example."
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
            query = (
                db.table("products")
                .where("active", ACTIVE_FILTER)
                .where(
                    lambda group: group.where("stock", ">", 0).orWhere(
                        "price",
                        "<",
                        20,
                    ),
                )
            )
            self.writeLine(
                f"grouped={[row['id'] for row in await query.orderBy('id').get()]}",
            )
            queries = {
                "null": db.table("products").whereNull("description"),
                "range": db.table("products").whereBetween("price", [15, 20]),
                "contains": db.table("products").whereContains("name", "pro"),
                "empty_in": db.table("products").whereIn("id", []),
                "column": db.table("products").whereColumn("stock", ">", "reserved"),
                "bound_raw": db.table("products").whereRaw(
                    "price >= :minimum",
                    {"minimum": 20},
                ),
            }
            for label, selected in queries.items():
                self.writeLine(
                    (
                        f"{label}"
                        "="
                        f"{[row['id'] for row in await selected.orderBy('id').get()]}"
                    ),
                )
            grouped = (
                await db.table("products")
                .select("category_id")
                .selectRaw("COUNT(*)", alias="total")
                .groupBy("category_id")
                .havingRaw("COUNT(*) > :minimum", {"minimum": 1})
                .get()
            )
            self.writeLine(f"having={grouped.all()}")
        return 0
```

```shell
uv run orionis db:filter-demo
```

Salida esperada:

```text
grouped=[1, 2]
null=[1, 4]
range=[1, 2]
contains=[3]
empty_in=[]
column=[1, 3]
bound_raw=[1, 3]
having=[{'category_id': 1, 'total': 2}]
```
