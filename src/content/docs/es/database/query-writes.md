---
title: "Escrituras y bloqueos"
description: "Inserta y modifica conjuntos de filas, interpreta InsertResult y controla el alcance real de filtros y bloqueos."
editUrl: true
lastUpdated: false
---

Las escrituras persisten cambios al ejecutarse. Un builder no es un modelo individual: `insert`, `update` y `delete` sobre tablas no ejecutan casts de asignación, mutators, protección de asignación masiva, eventos individuales ni soft deletes de modelos. Valida y autoriza la entrada antes de elegir filas y valores.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

Usa cada fragmento en un método asíncrono del servicio con su acceso a datos inyectado. Para reproducir los resultados, usa el [catálogo de cuatro productos](/es/database/db-facade#query-demo-data) dentro de `async with query_demo_database(manager) as db:`. Prueba cada escritura con datos temporales recién creados.

## Comprender el resultado y alcance

`insert(dict_o_lista)` devuelve `InsertResult` con atributos `.row_count` y `.last_insert_id`. Lee esos atributos; el resultado no es una fila ni una tupla. Un ID generado puede no estar disponible y un lote no devuelve un ID por fila. Una lista vacía es inválida.

Las filas de un lote pueden omitir columnas diferentes. Una columna omitida recibe su default; `None` explícito escribe NULL. En tablas transaccionales un lote fallido revierte su trabajo. Redshift utiliza DEFAULT para celdas omitidas en una sola sentencia. Las tablas declaradas rechazan columnas desconocidas, incluida una clave desconocida en una fila posterior. El ejemplo comprueba los defaults en SQLite.

`update(values)` devuelve el conteo del driver y rechaza un mapping vacío. Sin `where` puede actualizar toda la tabla. El plan de escritura conserva WHERE, no JOIN, ORDER, LIMIT ni OFFSET. `delete()` elimina físicamente filas de tablas raw; sin WHERE puede eliminarlas todas. Una página SELECT previa no limita ninguna escritura. Comprueba y autoriza expresamente el predicado de filas.

Los builders de modelos serializan valores de almacenamiento y pueden añadir el timestamp de actualización configurado, pero las escrituras masivas no ejecutan casts de asignación, mutators, fillable ni eventos individuales de save. Las tablas raw no tienen scopes, timestamps automáticos ni soft deletes de modelo. Consulta [persistencia ORM](/es/orm/model-api) para operaciones individuales.

```python
from orionis.support.facades import DB

db = DB.connection("docs_queries")
preview = await db.table("products").orderBy("id").limit(2).get()
print([row["id"] for row in preview])  # [1, 2]
```

## Coordinar carreras y bloqueos

Para reservar stock concurrentemente, utiliza una condición SQL como `where("stock", ">=", amount)` junto con una actualización atómica adecuada y comprueba el conteo. Leer el stock primero no lo reserva. Esta API no ofrece métodos genéricos `upsert`, `increment`, `decrement` ni devolución de filas modificadas; no inventes esos métodos fluent. Utiliza una sentencia raw compatible y parametrizada o el flujo de persistencia documentado cuando corresponda.

`lockForUpdate()` y `sharedLock()` solicitan bloqueos SELECT pero no inician transacciones. SQLite omite el bloqueo de filas y Redshift rechaza esas peticiones. SQL Server las convierte en hints; los demás dialectos tienen sus propias capacidades. Ejecuta bloqueos compatibles dentro de la transacción de la misma tarea y conexión y prueba el motor real. Solicitar un bloqueo no protege una escritura sin límites.

Agrupa escrituras dependientes con [transacciones](/es/database/transactions). Los conteos pueden representar filas coincidentes y un fallo posterior al envío de COMMIT puede dejar datos persistidos; los reintentos necesitan una política de idempotencia de aplicación.


## Referencia por operación

<a id="api-lockforupdate"></a>

### `lockForUpdate()`

```text
lockForUpdate() -> Self
```

Solicita el modo de bloqueo UPDATE para un SELECT. No comienza una transacción.

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Redshift rechaza estos row locks con QueryException. SQLite omite FOR UPDATE y no aporta un bloqueo de fila. En motores compatibles, úsalo dentro de una transacción del mismo task.

```python
async with db.transaction():
    query = db.table("products").where("id", 1).lockForUpdate()
    item = await query.first()
    if item is not None:
        print(item["stock"])  # 5
```

<a id="api-sharedlock"></a>

### `sharedLock()`

```text
sharedLock() -> Self
```

Solicita el modo de bloqueo SHARE para un SELECT. No comienza una transacción.

**Resultado:** el mismo builder mutable (`Self`); no ejecuta SQL.

Redshift rechaza estos row locks con QueryException. SQLite omite FOR UPDATE y no aporta un bloqueo de fila. En motores compatibles, úsalo dentro de una transacción del mismo task.

```python
async with db.transaction():
    query = db.table("products").where("id", 1).sharedLock()
    item = await query.first()
    if item is not None:
        print(item["stock"])  # 5
```

<a id="api-insert"></a>

### `insert()`

```text
async insert(values: dict[str, Any] | list[dict[str, Any]]) -> InsertResult
```

Inserta un dict o una lista de dicts y devuelve InsertResult(last_insert_id, row_count). No aplica el filtro where ni genera modelos.

Las filas de una llamada a `insert()` pueden proporcionar columnas distintas. Cada campo omitido usa su valor por defecto y un `None` explícito enlaza `NULL` de SQL. El lote conserva el orden de entrada e informa del número de filas afectadas. En tablas transaccionales, un fallo revierte el lote. En Redshift el builder envía una sola sentencia con `DEFAULT` en las celdas omitidas.

| Parámetro | Uso |
| --- | --- |
| `values` | Valores que se insertan/actualizan, o iterable/subconsulta en los filtros de pertenencia; consulta el comportamiento de esta operación. |

**Resultado:** `InsertResult`.

Una lista vacía produce InvalidQueryException. La clave generada depende del driver; una inserción múltiple no devuelve una lista de IDs. Model.query().insert() serializa dict/list/UUID según el tipo de columna, sin ejecutar Model.casts, save(), eventos, fillable o mutadores.

```python
result = await db.table("products").insert(
    {"name": "Pocket guide", "price": 20, "stock": 5, "category_id": 1},
)
print(result.row_count)  # 1
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-update"></a>

### `update()`

```text
async update(values: dict[str, Any]) -> int
```

Actualiza el conjunto de filas coincidentes y devuelve su recuento. Un dict vacío produce InvalidQueryException.

| Parámetro | Uso |
| --- | --- |
| `values` | Valores que se insertan/actualizan, o iterable/subconsulta en los filtros de pertenencia; consulta el comportamiento de esta operación. |

**Resultado:** `int`.

Sin where puede actualizar toda la tabla. El plan de escritura conserva los WHERE, no JOIN/ORDER/LIMIT/OFFSET. En modelos aplica scopes, visibilidad de eliminados y serialización de almacenamiento, sin Model.casts, fillable, mutadores ni eventos por instancia. Añade updated_at si corresponde y no está en values; un valor explícito, incluso None, se conserva.

```python
product = db.table("products").where("id", 1).where("price", 20)
changed = await product.update({"price": 25})
print(changed)  # 1
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

<a id="api-delete"></a>

### `delete()`

```text
async delete() -> int
```

Elimina físicamente las filas coincidentes de una tabla cruda y devuelve el recuento.

**Resultado:** `int`.

Sin where puede borrar toda la tabla; limit/offset no limitan el plan DELETE. El builder de modelos con SoftDeletes tiene su implementación específica; consulta eliminación lógica.

```python
draft = db.table("products").where("id", 4).where("active", False)
deleted = await draft.delete()
print(deleted)  # 1
```

**Errores:** `QueryException` si la compilación o ejecución falla; la capa de conexión sanea el mensaje y suprime la causa encadenada del driver.

[Fachada DB](/es/database/db-facade) · [Consultas ORM](/es/orm/querying) · [Escenario de pruebas](/es/orm/testing)

Los planes de inserción con esquema declarado rechazan nombres de columna desconocidos antes de escribir, incluso claves presentes solo en filas posteriores del lote. No descartan silenciosamente valores desconocidos.

## Insertar, actualizar y eliminar filas aisladas

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Prepara el [helper de base temporal](/es/database/db-facade#query-demo-data). Este ejemplo modifica únicamente sus registros ficticios. Guarda el comando completo siguiente; no ejecutes sus eliminaciones sobre tablas de la aplicación.
Guarda `app/console/commands/query_writes_demo_command.py`:

```python
"""Check db:write-demo using isolated synthetic database records."""

from app.services.query_demo import query_demo_database
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


class DbWriteDemoCommand(BaseCommand):
    """Run an isolated database example without altering application tables."""

    signature: str = "db:write-demo"
    description: str = "Run the isolated db:write-demo example."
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
            inserted = await db.table("products").insert(
                [
                    {"id": 10, "name": "Demo A", "description": None},
                    {"id": 11, "name": "Demo B", "stock": 7},
                ],
            )
            self.writeLine(f"inserted_rows={inserted.row_count}")
            rows = (
                await db.table("products")
                .whereIn("id", [10, 11])
                .select("id", "price", "stock", "description")
                .orderBy("id")
                .get()
            )
            self.writeLine(f"defaults_and_null={rows.all()}")
            changed = await db.table("products").where("id", 10).update({"stock": 3})
            missing = await db.table("products").where("id", 999).update({"stock": 3})
            self.writeLine(f"updated={changed}:missing={missing}")
            deleted = await db.table("products").whereIn("id", [10, 11]).delete()
            self.writeLine(
                f"deleted={deleted}:remaining={await db.table('products').count()}",
            )
        return 0
```

```shell
uv run orionis db:write-demo
```

Salida esperada:

```text
inserted_rows=2
defaults_and_null=[{'id': 10, 'price': 0, 'stock': 0, 'description': None}, {'id': 11, 'price': 0, 'stock': 7, 'description': 'fallback'}]
updated=1:missing=0
deleted=2:remaining=4
```
