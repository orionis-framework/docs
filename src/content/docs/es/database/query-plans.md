---
title: "Planes y expresiones SQL"
description: "Referencia avanzada de planes, cláusulas, enumeraciones y construcción del lenguaje SQL."
editUrl: true
lastUpdated: false
---

Los builders producen planes y la conexión los compila y ejecuta. En la aplicación utiliza normalmente el [query builder](/es/database/query-builder). Estas dataclasses públicas sirven para integraciones y diagnóstico; construirlas no valida datos arbitrarios, abre conexiones ni ejecuta SQL. Importa las clases nativas en lugar de copiar sus definiciones.

Crea `app/console/commands/query_plans_demo_command.py` en [el entorno instalado](/es/database#database-demo):


<a id="plan-to-sql"></a>

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

## Inspeccionar un plan sin ejecutarlo

```python
"""Inspect a real query plan without connecting to a database server."""

from orionis.console.base import BaseCommand
from orionis.database import Connection
from orionis.orm.query.expressions import (
    AggregateClause,
    AggregateFunction,
    JoinCondition,
    JoinExpression,
    JoinType,
    OrderClause,
    RawExpression,
    SelectPlan,
    SubQueryColumn,
    UnionClause,
    WhereClause,
    WhereType,
)
from orionis.orm.schema.table import TableDefinition

BRANCH_FILTER_COUNT = 2


def main() -> None:
    """Check projection, composition and the shallow plan clone.

    Returns
    -------
    None
        Print the observable plan properties without opening a connection.
    """
    table = TableDefinition(name="products")
    plan = SelectPlan(
        table=table,
        columns=("id", "name"),
        wheres=[WhereClause("stock", operator=">", value=7)],
        orders=[OrderClause("id")],
        limit_value=10,
    )
    connection = Connection("preview", {"driver": "sqlite", "prefix": "docs_"})
    sql = connection.toSql(plan)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"prefixed={'docs_products' in sql}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"values_bound={'7' not in sql}")  # noqa: T201
    branch = plan.clone()
    branch.wheres.append(WhereClause("name", value="Notebook"))
    # Print only synthetic demonstration results through the CLI output stream.
    result_clone_lists_independent = (
        len(plan.wheres) == 1 and len(branch.wheres) == BRANCH_FILTER_COUNT
    )
    print(  # noqa: T201
        (f"clone_lists_independent={result_clone_lists_independent}"),
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"clone_clause_shared={branch.wheres[0] is plan.wheres[0]}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"clone_table_shared={branch.table is plan.table}")  # noqa: T201
    total = SelectPlan(table=table, aggregate=AggregateClause(AggregateFunction.COUNT))
    projection = SubQueryColumn(total, "total_products")
    raw = RawExpression("stock + :extra", {"extra": 2}, alias="adjusted_stock")
    joined = JoinExpression(
        JoinType.LEFT,
        TableDefinition(name="categories"),
        "c",
        [JoinCondition("p.category_id", "=", "c.id")],
    )
    union = UnionClause(SelectPlan(table=table, columns=("id",)), all_rows=True)
    nested = WhereClause(
        "",
        WhereType.NESTED,
        value=[WhereClause("stock", operator=">", value=0)],
    )
    # Print only synthetic demonstration results through the CLI output stream.
    result_expression_objects = all(
        (projection.alias, raw.alias, joined.conditions, union.all_rows, nested.value),
    )
    print(  # noqa: T201
        (f"expression_objects={result_expression_objects}"),
    )


class QueryPlansDemoCommand(BaseCommand):
    """Inspect SQL compilation inside the current application runtime."""

    signature: str = "db:plans-demo"
    description: str = "Check SQL compilation without executing database statements."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the synchronous preview checks without opening a connection.

        Returns
        -------
        int
            Zero after the compilation checks complete.
        """
        main()
        return 0
```

```shell
uv run orionis db:plans-demo
```

Las seis líneas muestran `True`. No se necesitan tablas ni servidores. Los placeholders dependen del dialecto; el preview normal no incrusta valores. `literal_binds=True` es una opción de diagnóstico que puede exponer datos y fallar con tipos sin renderizador literal.

## Ejecutar un plan

Para ejecutarlo, sigue [el ejercicio completo del runtime](/es/database/runtime-api). Crea la tabla, declara sus columnas, inserta con `InsertPlan`, consulta con `SelectPlan` y utiliza `UpdatePlan` y `DeletePlan`. La lectura directa devuelve `list[dict]`; la del builder devuelve `Collection`.

`query.toPlan()` expone el plan vivo. `toSql()` del builder prepara un clon, con los scopes del modelo cuando corresponda; compilar directamente el plan no añade esas políticas. `Connection.toSql()` admite planes SELECT. Para otros statements utiliza `SQLCompiler.compile*`, sin confundir compilar con comprobar un servidor.

```python
from app.models.user import User
from orionis.support.facades import DB

plan = User.query().select("id").toPlan().clone()
print(plan.table.name)
database = DB.connection("docs_queries")
query = database.table("products").where("active", True)
connection = manager.connection("docs_queries")
print(await connection.select(query.toPlan()))
```

## Enumeraciones y constantes

<a id="constant-supported_operators"></a>

### `SUPPORTED_OPERATORS`

```text
SUPPORTED_OPERATORS: frozenset[str] = frozenset({'=', '==', '!=', '<>', '<', '<=', '>', '>=', 'like', 'not like', 'ilike', 'not ilike'})
```

<a id="enum-wheretype"></a>

### `WhereType`


`BASIC=basic`, `IN=in`, `NOT_IN=not_in`, `NULL=null`, `NOT_NULL=not_null`, `BETWEEN=between`, `NOT_BETWEEN=not_between`, `LIKE=like`, `NOT_LIKE=not_like`, `ILIKE=ilike`, `NOT_ILIKE=not_ilike`, `STARTS_WITH=starts_with`, `ENDS_WITH=ends_with`, `CONTAINS=contains`, `REGEXP=regexp`, `NESTED=nested`, `COLUMN=column`, `RAW=raw`, `EXISTS=exists`, `NOT_EXISTS=not_exists`.

<a id="constant-columnless_where_types"></a>

### `COLUMNLESS_WHERE_TYPES`

```text
COLUMNLESS_WHERE_TYPES: frozenset[WhereType] = frozenset({WhereType.NESTED, WhereType.RAW, WhereType.EXISTS, WhereType.NOT_EXISTS})
```

<a id="enum-lockmode"></a>

### `LockMode`


`UPDATE=update`, `SHARE=share`.

<a id="enum-sortdirection"></a>

### `SortDirection`


`ASC=asc`, `DESC=desc`.

<a id="enum-aggregatefunction"></a>

### `AggregateFunction`


`COUNT=count`, `MAX=max`, `MIN=min`, `AVG=avg`, `SUM=sum`.

<a id="enum-jointype"></a>

### `JoinType`


`INNER=inner`, `LEFT=left`, `RIGHT=right`, `FULL=full`, `CROSS=cross`.

Las condiciones WHERE, HAVING y ON se combinan **de izquierda a derecha**: A OR B AND C se construye como `(A OR B) AND C`. Utiliza grupos explícitos para expresar otra asociación. Los enum no garantizan soporte de cada motor: RIGHT/FULL, regex y bloqueos dependen del dialecto.

## Estructuras públicas

<a id="plan-rawexpression"></a>

### `RawExpression`

Fragmento SQL de confianza con valores enlazados. Es inmutable en sus atributos, pero su diccionario de bindings sigue siendo mutable.

```text
RawExpression(sql: 'str', bindings: 'dict[str, Any]' = <factory>, alias: 'str | None' = None) -> None
```

| Campo | Significado |
| --- | --- |
| `sql` | Texto SQL con placeholders :nombre. |
| `bindings` | Diccionario de nombres y valores; se crea uno independiente por instancia. |
| `alias` | Alias de la fuente o proyección; None conserva el nombre lógico donde se permite. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
expression = RawExpression("price * :factor", {"factor": 2}, alias="double_price")
```

<a id="plan-subquerycolumn"></a>

### `SubQueryColumn`

Proyección escalar de una subconsulta: debe producir una columna y, para cada evaluación, como máximo una fila. El motor determina el error si devuelve varias.

```text
SubQueryColumn(plan: 'SelectPlan', alias: 'str') -> None
```

| Campo | Significado |
| --- | --- |
| `plan` | SelectPlan incorporado a la consulta exterior, sin ejecutar otra conexión. |
| `alias` | Alias obligatorio de la columna escalar en la consulta exterior. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
column = SubQueryColumn(SelectPlan(table=table, aggregate=AggregateClause(AggregateFunction.MAX, "price")), "maximum_price")
```

<a id="plan-whereclause"></a>

### `WhereClause`

Condición de WHERE o HAVING. El tipo determina la interpretación de value; boolean enlaza con la condición anterior.

```text
WhereClause(column: 'str', where_type: 'WhereType' = <WhereType.BASIC: 'basic'>, operator: 'str' = '=', value: 'Any' = None, boolean: 'str' = 'and') -> None
```

| Campo | Significado |
| --- | --- |
| `column` | Nombre de columna, eventualmente calificado; vacío en tipos sin columna. En agregados COUNT puede ser *. |
| `where_type` | Clase de condición de WhereType; BASIC de forma predeterminada. |
| `operator` | Operador de comparación; = por defecto. Usa los operadores admitidos. |
| `value` | Valor básico; iterable para IN/BETWEEN; lista WhereClause para NESTED; RawExpression para RAW; SelectPlan para EXISTS o IN con subconsulta. |
| `boolean` | and u or, combinado de izquierda a derecha con las condiciones previas. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
condition = WhereClause("price", operator=">=", value=10)
```

<a id="plan-orderclause"></a>

### `OrderClause`

Una columna de ordenación y su dirección.

```text
OrderClause(column: 'str', direction: 'SortDirection' = <SortDirection.ASC: 'asc'>) -> None
```

| Campo | Significado |
| --- | --- |
| `column` | Nombre de columna, eventualmente calificado; vacío en tipos sin columna. En agregados COUNT puede ser *. |
| `direction` | SortDirection.ASC o DESC. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
order = OrderClause("id", SortDirection.DESC)
```

<a id="plan-aggregateclause"></a>

### `AggregateClause`

Agregado que reemplaza la proyección del SELECT. COUNT admite *, los demás requieren una columna.

```text
AggregateClause(function: 'AggregateFunction', column: 'str' = '*') -> None
```

| Campo | Significado |
| --- | --- |
| `function` | AggregateFunction: COUNT, MAX, MIN, AVG o SUM. |
| `column` | Nombre de columna, eventualmente calificado; vacío en tipos sin columna. En agregados COUNT puede ser *. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
aggregate = AggregateClause(AggregateFunction.SUM, "price")
```

<a id="plan-joincondition"></a>

### `JoinCondition`

Comparación entre dos referencias de columna en ON; second no representa un valor enlazado.

```text
JoinCondition(first: 'str', operator: 'str' = '=', second: 'str' = '', boolean: 'str' = 'and') -> None
```

| Campo | Significado |
| --- | --- |
| `first` | Referencia de columna izquierda, admite tabla.columna. |
| `operator` | Operador de comparación; = por defecto. Usa los operadores admitidos. |
| `second` | Referencia de columna derecha; no una cadena literal a comparar. |
| `boolean` | and u or, combinado de izquierda a derecha con las condiciones previas. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
condition = JoinCondition("p.category_id", "=", "c.id")
```

### `KeyValues`

Importa `KeyValues` de `orionis.orm.query.expressions`. Por ejemplo, `KeyValues(("red", "blue"))` representa una fuente de una columna con cadenas enlazadas. Con el alias de unión `requested`, usa `requested.requested_key` en la condición. Así la base de datos compara las claves según su propia intercalación.

<a id="plan-joinexpression"></a>

### `JoinExpression`

Fuente de JOIN, alias y condiciones ON. Una subconsulta como fuente necesita alias. CROSS JOIN no requiere ON.

```text
JoinExpression(join_type: 'JoinType', table: 'TableDefinition | SelectPlan | KeyValues', alias: 'str | None' = None, conditions: 'list[JoinCondition]' = <factory>) -> None
```

| Campo | Significado |
| --- | --- |
| `join_type` | JoinType según la capacidad real del motor. |
| `table` | `TableDefinition` para una tabla, `SelectPlan` para una subconsulta o `KeyValues` para claves enlazadas. Indica un alias en los dos últimos casos. |
| `alias` | Alias de la fuente o proyección; None conserva el nombre lógico donde se permite. |
| `conditions` | Lista de JoinCondition para ON. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
join = JoinExpression(JoinType.LEFT, TableDefinition(name="categories"), alias="c", conditions=[JoinCondition("p.category_id", "=", "c.id")])
```

<a id="plan-unionclause"></a>

### `UnionClause`

SELECT adicional, con eliminación de duplicados o conservándolos mediante UNION ALL.

```text
UnionClause(plan: 'SelectPlan', all_rows: 'bool' = False) -> None
```

| Campo | Significado |
| --- | --- |
| `plan` | SelectPlan incorporado a la consulta exterior, sin ejecutar otra conexión. |
| `all_rows` | False genera UNION; True genera UNION ALL. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
union = UnionClause(SelectPlan(table=table, columns=("id",)), all_rows=True)
```

<a id="plan-selectplan"></a>

### `SelectPlan`

Representación completa de una lectura. Sus atributos se pueden inspeccionar y modificar; no abre una conexión ni ejecuta SQL al construirlo.

```text
SelectPlan(table: 'TableDefinition', alias: 'str | None' = None, joins: 'list[JoinExpression]' = <factory>, columns: 'tuple[str | SubQueryColumn | RawExpression, ...]' = (), wheres: 'list[WhereClause]' = <factory>, orders: 'list[OrderClause]' = <factory>, groups: 'list[str]' = <factory>, havings: 'list[WhereClause]' = <factory>, limit_value: 'int | None' = None, offset_value: 'int | None' = None, aggregate: 'AggregateClause | None' = None, distinct: 'bool' = False, lock: 'LockMode | None' = None, unions: 'list[UnionClause]' = <factory>) -> None
```

| Campo | Significado |
| --- | --- |
| `table` | `TableDefinition` de la tabla de destino. |
| `alias` | Alias de la fuente o proyección; None conserva el nombre lógico donde se permite. |
| `joins` | Lista de fuentes JoinExpression. |
| `columns` | Tupla de str, SubQueryColumn o RawExpression; vacía selecciona todas las columnas. |
| `wheres` | Lista de WhereClause que delimita las filas. Vacía no agrega WHERE. |
| `orders` | Lista de OrderClause aplicada a la lectura. |
| `groups` | Lista de nombres de columnas GROUP BY. |
| `havings` | Lista de condiciones WhereClause posteriores a la agrupación. |
| `limit_value` | Máximo de filas; None no agrega límite. |
| `offset_value` | Filas a omitir; None no agrega offset. |
| `aggregate` | AggregateClause o None para conservar la proyección de columns. |
| `distinct` | False por defecto; True solicita SELECT DISTINCT. |
| `lock` | LockMode o None. SQLite omite el row lock; Redshift lo rechaza. |
| `unions` | Lista de UnionClause anexadas al SELECT. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
plan = SelectPlan(table=table, columns=("id", "name"), wheres=[WhereClause("price", operator=">=", value=10)], orders=[OrderClause("id")], limit_value=10)
```

<a id="plan-insertplan"></a>

### `InsertPlan`

Tabla y lista de filas a insertar. No aplica configuración ni eventos de un modelo.

```text
InsertPlan(table: 'TableDefinition', values: 'list[dict[str, Any]]' = <factory>) -> None
```

| Campo | Significado |
| --- | --- |
| `table` | `TableDefinition` de la tabla de destino. |
| `values` | En InsertPlan es list[dict]; en UpdatePlan es dict de columnas a valores. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
plan = InsertPlan(table=table, values=[{"name": "Book", "price": 10}])
```

<a id="plan-updateplan"></a>

### `UpdatePlan`

Tabla, valores nuevos y filtros de actualización. No tiene campos de JOIN, ordenación, límite u offset.

```text
UpdatePlan(table: 'TableDefinition', values: 'dict[str, Any]' = <factory>, wheres: 'list[WhereClause]' = <factory>) -> None
```

| Campo | Significado |
| --- | --- |
| `table` | `TableDefinition` de la tabla de destino. |
| `values` | En InsertPlan es list[dict]; en UpdatePlan es dict de columnas a valores. |
| `wheres` | Lista de WhereClause que delimita las filas. Vacía no agrega WHERE. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
plan = UpdatePlan(table=table, values={"price": 12}, wheres=[WhereClause("id", value=1)])
```

<a id="plan-deleteplan"></a>

### `DeletePlan`

Tabla y filtros de eliminación. Una lista vacía de condiciones significa todas las filas.

```text
DeletePlan(table: 'TableDefinition', wheres: 'list[WhereClause]' = <factory>) -> None
```

| Campo | Significado |
| --- | --- |
| `table` | `TableDefinition` de la tabla de destino. |
| `wheres` | Lista de WhereClause que delimita las filas. Vacía no agrega WHERE. |

Cada `field(default_factory=list/dict)` crea un contenedor propio. Los demás valores predeterminados y los tipos están indicados en la declaración anterior.

```python
from orionis.orm.query.expressions import (
    AggregateClause, AggregateFunction, DeletePlan, InsertPlan, JoinCondition,
    JoinExpression, JoinType, OrderClause, RawExpression, SelectPlan, SortDirection,
    SubQueryColumn, UnionClause, UpdatePlan, WhereClause,
)
from orionis.orm.schema.table import TableDefinition

table = TableDefinition(name="products")
plan = DeletePlan(table=table, wheres=[WhereClause("id", value=1)])
```

<a id="plan-selectplan-clone"></a>

## `SelectPlan.clone() -> SelectPlan`

Copia las listas de joins, wheres, orders, groups, havings y unions; conserva las referencias a los elementos y a table, columns y aggregate. Agregar una cláusula al clon no cambia la lista original, pero modificar una cláusula ya compartida sí afecta a ambos. No es una copia profunda. `QueryBuilderBase.clone()` utiliza esta misma operación.

```python
from orionis.orm.query.expressions import SelectPlan, WhereClause
from orionis.orm.schema.table import TableDefinition

original = SelectPlan(
    table=TableDefinition(name="products"),
    wheres=[WhereClause("price", operator=">=", value=10)],
)
branch = original.clone()
branch.wheres.append(WhereClause("active", value=True))
assert len(original.wheres) == 1
assert len(branch.wheres) == 2
assert branch.wheres[0] is original.wheres[0]
assert branch.table is original.table
```

<a id="builder-constructors"></a>

## Constructores de builders

```text
QueryBuilderBase(table: TableDefinition | None = None) -> None
JoinClause() -> None
```

`QueryBuilderBase` crea un SelectPlan vacío si no recibe tabla y guarda el nombre de conexión en None. Es la base compartida; no proporciona por sí sola la resolución de conexiones ni la representación de filas. Utiliza `DB.table()` o `Model.query()` para consultas ejecutables. `JoinClause()` crea una lista ON vacía; sus [métodos](/es/database/joins-and-subqueries#api-join-on) solo acumulan condiciones.

```python
from orionis.orm.query.base_builder import QueryBuilderBase
from orionis.orm.query.join_clause import JoinClause
from orionis.orm.schema.table import TableDefinition

builder = QueryBuilderBase(TableDefinition(name="products"))
assert builder.toPlan().table.name == "products"
join = JoinClause().on("products.category_id", "=", "categories.id")
assert len(join.conditions()) == 1
```
