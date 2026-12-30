---
title: "Eliminación lógica"
description: "Eliminación lógica en Orionis Framework."
editUrl: true
lastUpdated: false
---

Después de [preparar la aplicación](/es/orm#orm-demo), copia el helper completo `app/services/orm_query_demo.py` de [Consultas con modelos](/es/orm/querying#de-la-consulta-al-modelo). Define `DemoRecord`, sus columnas SQL y cuatro filas iniciales en una conexión SQLite temporal separada. Cada comando crea datos nuevos y desconecta al finalizar. No necesitas ejecutar antes el comando de otro capítulo. El helper también limpia sus registros de eventos/scopes exclusivos de demostración.

El borrado lógico conserva la fila y escribe una fecha de eliminación. Actívalo con **ambos** `soft_deletes = True` y una columna de fecha declarada, normalmente `deleted_at`. El helper `DemoRecord` enlazado arriba declara `deleted_at` nullable y crea su tabla temporal correspondiente.

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Columna, identidad y SQL

`DELETED_AT = "removed_at"` cambia el nombre esperado; declara esa columna y migra la tabla. En columnas inline el metaclass normaliza la marca a nullable; una `table_definition` compartida con marca no anulable se rechaza con `OrmConfigurationException`. El flag sin columna no activa borrado lógico: la eliminación sería física.

Crea `app/console/commands/orm_delete_demo_command.py`. Orionis descubre el comando y resuelve `IConnectionManager` desde el contenedor; no necesitas una ruta HTTP ni `asyncio.run`.

```python
"""Exercise soft deletion, restoration and deliberate permanent deletion."""

from app.services.orm_query_demo import DemoRecord, record_fixture
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB


class OrmDeleteDemoCommand(BaseCommand):
    """Run the soft deletion demonstration."""

    signature: str = "orm:delete-demo"
    description: str = "Demonstrate isolated soft deletion and restoration"

    async def handle(self, manager: IConnectionManager) -> int:
        """Archive and restore instances before purging explicit deleted keys.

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
            record = await DemoRecord.findOrFail(1)
            deleted = await record.delete()
            self.writeLine(f"deleted={deleted}:trashed={record.trashed()}")
            self.writeLine(
                (
                    "visible="
                    f"{await DemoRecord.count()}"
                    ":all="
                    f"{await DemoRecord.withTrashed().count()}"
                ),
            )
            result_raw = (
                await DB.connection("orm_query_demo")
                .table("orm_query_demo_records")
                .count()
            )
            self.writeLine(
                (f"raw={result_raw}"),
            )
            archived = await DemoRecord.onlyTrashed().orderBy("id").get()
            self.writeLine(f"archived={[item.id for item in archived]}")
            restored = await record.restore()
            self.writeLine(f"restored={restored}:trashed={record.trashed()}")
            self.writeLine(
                f"bulk_archived={await DemoRecord.whereIn('id', [2, 3]).delete()}",
            )
            self.writeLine(f"bulk_restored={await DemoRecord.where('id', 2).restore()}")
            purged = (
                await DemoRecord.whereNotNull("deleted_at")
                .whereIn(
                    "id",
                    [2, 3],
                )
                .forceDelete()
            )
            self.writeLine(f"purged={purged}")
            remaining = await DemoRecord.withTrashed().orderBy("id").get()
            self.writeLine(f"remaining={[item.id for item in remaining]}")
            self.writeLine(f"instance_purged={await record.forceDelete()}")
            self.writeLine(f"final={await DemoRecord.withTrashed().count()}")
        return 0
```

```shell
uv run orionis orm:delete-demo
```

Resultado esperado (sin las líneas de estado del CLI):

```text
deleted=True:trashed=True
visible=3:all=4
raw=4
archived=[1]
restored=True:trashed=False
bulk_archived=2
bulk_restored=1
purged=1
remaining=[1, 2, 4]
instance_purged=True
final=2
```


`delete()` escribe el timestamp del reloj configurado en `app.timezone`, aplicando las reglas `datetime_storage` y mantiene el timestamp de actualización cuando está declarado; la instancia conserva identidad y estado persistido. Las consultas de modelo añaden `deleted_at IS NULL` por defecto. `DB.connection("orm_query_demo").table("orm_query_demo_records")` no incorpora ese filtro.

## API de instancia


<a id="softdeletesmixin-trashed"></a>

### `trashed`

```text
def trashed(self) -> bool
```

Comprueba la marca de borrado en memoria, devolviendo bool; si el modelo no tiene columna activa devuelve `False`. No consulta SQL ni prueba existencia de la fila.

```python
record = await DemoRecord.findOrFail(1)
print(record.trashed())  # False
```

<a id="softdeletesmixin-restore"></a>

### `restore`

```text
async def restore(self) -> bool
```

Instancia: si no tiene columna de borrado o no está persistida, retorna `False`. Ejecuta `restoring`, asigna `None`, usa el UPDATE de diferencias y emite `restored`; un veto devuelve `False`. No dispara `saving/updating/saved`. Puede retornar `True` si ya estaba restaurada y no hay cambios.

```python
record = await DemoRecord.findOrFail(1)
await record.delete()
print(await record.restore(), record.trashed())  # True False
```

<a id="softdeletesmixin-forcedelete"></a>

### `forceDelete`

```text
async def forceDelete(self) -> bool
```

Instancia: ejecuta `deleting`, elimina físicamente por PK original y emite `deleted`, incluso para modelos sin soft deletes. Retorna bool; instancia nueva/veto devuelve `False`. No existe un evento separado `forceDeleted`.

```python
record = await DemoRecord.findOrFail(1)
await record.delete()
print(await record.forceDelete())
```

## Visibilidad y operaciones masivas


<a id="modelquerybuilder-withtrashed"></a>

### `withTrashed`

```text
def withTrashed(self) -> Self
```

Incluye filas vivas y eliminadas en este builder; retorna el mismo builder. No desactiva otros scopes. Configura antes de ejecutar.

```python
rows = await DemoRecord.withTrashed().orderBy("id").get()
print([(row.id, row.trashed()) for row in rows])
```

<a id="modelquerybuilder-onlytrashed"></a>

### `onlyTrashed`

```text
def onlyTrashed(self) -> Self
```

Añade visibilidad de solo filas con marca no nula al ejecutar. Sin una columna de soft delete activa no introduce ese filtro.

```python
await DemoRecord.where("id", 2).delete()
archived = await DemoRecord.onlyTrashed().pluck("id")
print(archived.all())  # [2]
```

<a id="modelquerybuilder-withouttrashed"></a>

### `withoutTrashed`

```text
def withoutTrashed(self) -> Self
```

Restablece el modo de exclusión (predeterminado) antes de ejecutar; no elimina filtros ya materializados en un builder usado.

```python
visible = DemoRecord.withTrashed().withoutTrashed()
print(await visible.count())
```

<a id="modelquerybuilder-restore"></a>

### `restore`

```text
async def restore(self) -> int
```

Builder: sin columna de borrado retorna `0`; de otro modo restringe a eliminados y actualiza la marca a `None`. Devuelve recuento sin `restoring/restored` por fila. Usa un builder nuevo para esta operación.

```python
await DemoRecord.where("id", 2).delete()
archived = DemoRecord.onlyTrashed().where("id", 2)
changed = await archived.restore()
print(changed)
```

<a id="modelquerybuilder-forcedelete"></a>

### `forceDelete`

```text
async def forceDelete(self) -> int
```

Builder: incluye también eliminados y envía DELETE permanente con sus filtros/scopes; retorna recuento. No dispara eventos ni elimina vínculos o hijos por lógica ORM.

```python
await DemoRecord.where("id", 2).delete()
archived = DemoRecord.onlyTrashed().where("id", 2)
changed = await archived.forceDelete()
print(changed)
```

<a id="modelquerybuilder-delete"></a>

### `delete`

```text
async def delete(self) -> int
```

Builder: con soft delete actualiza la marca y timestamp de actualización; sin él envía DELETE. Retorna recuento; no hidrata ni ejecuta listeners individuales.


**Borrado permanente:** en un builder nuevo `forceDelete()` cambia la visibilidad para incluir filas vivas y eliminadas. `onlyTrashed().forceDelete()` por sí solo no garantiza borrar solo eliminadas. Conserva un `whereNotNull("deleted_at")` explícito más las claves/filtros previstos, como en el comando ejecutable. Usa un builder nuevo para restaurar/purgar después de otro terminal.

```python
deleted = await DemoRecord.where("id", 2).delete()
print(deleted, await DemoRecord.onlyTrashed().count())
```

## Relaciones, eventos y casos límite

Las relaciones consultan el modelo relacionado con su visibilidad habitual. Para incluir eliminados utiliza su builder (`team.players().withTrashed()` si Player tiene soft deletes) o define una variante directa de relación para eager loading. Borrar lógicamente un padre no borra sus hijos ni dispara cascadas SQL porque es UPDATE, no DELETE.

Los eventos de instancia son `deleting → deleted` o `restoring → restored`, con eventos posteriores en caso de éxito. Un veto o un UPDATE/DELETE realmente ejecutado sin coincidencias devuelve `False` sin evento de éxito. Una restauración limpia, con la marca ya nula, puede devolver `True` y emitir `restored` sin SQL; no comprueba que la fila almacenada siga existiendo. No emiten eventos separados de eliminación lógica ni `saving/updating`; los métodos masivos no ejecutan listeners por instancia. Las excepciones se propagan.

Una restricción UNIQUE sigue viendo filas eliminadas: archivar no libera un correo/nombre único en SQL. Restaurar puede colisionar con restricciones según el esquema. `trashed()` solo refleja memoria y no comprueba si otro escritor ya restauró o purgó la fila. Un borrado físico marca esa instancia como no persistida; guardarla después puede intentar un INSERT nuevo. Para tareas de limpieza permanentes filtra deliberadamente y usa transacciones cuando haya varios cambios relacionados.
