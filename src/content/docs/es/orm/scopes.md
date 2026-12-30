---
title: "Scopes locales y globales"
description: "Scopes locales y globales en Orionis Framework."
editUrl: true
lastUpdated: false
---

Después de [preparar la aplicación](/es/orm#orm-demo), copia el helper completo `app/services/orm_query_demo.py` de [Consultas con modelos](/es/orm/querying#de-la-consulta-al-modelo). Define `DemoRecord`, sus columnas SQL y cuatro filas iniciales en una conexión SQLite temporal separada. Cada comando crea datos nuevos y desconecta al finalizar. No necesitas ejecutar antes el comando de otro capítulo. El helper también limpia sus registros de eventos/scopes exclusivos de demostración.

Los scopes reúnen filtros repetidos. Un scope local se aplica cuando lo invocas; uno global se incorpora antes de ejecutar todas las consultas de ese modelo, salvo exclusión explícita. No son una frontera de autorización ni una política SQL de seguridad.

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Declarar y componer scopes locales

Crea `app/console/commands/orm_scope_demo_command.py`. Orionis descubre el comando y resuelve `IConnectionManager` desde el contenedor; no necesitas una ruta HTTP ni `asyncio.run`.

```python
"""Exercise local and global query scopes against SQLite."""

from app.services.orm_query_demo import DemoRecord, record_fixture
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm.contracts import IModelQueryBuilder
from orionis.orm.exceptions import ScopeNotFoundException
from orionis.support.facades import DB


def published_only(query: IModelQueryBuilder[DemoRecord]) -> None:
    """Restrict a builder to published records.

    Parameters
    ----------
    query : IModelQueryBuilder[DemoRecord]
        Mutable builder to constrain.

    Returns
    -------
    None
        Modify the supplied builder synchronously.
    """
    query.where("status", "published")


class OrmScopeDemoCommand(BaseCommand):
    """Run the query scope demonstration."""

    signature: str = "orm:scope-demo"
    description: str = "Demonstrate isolated local and global scopes"

    async def handle(self, manager: IConnectionManager) -> int:
        """Compare local filters, global policies and explicit exemptions.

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
            local = await DemoRecord.query().scope("forTenant", 1).published().get()
            self.writeLine(f"local={[item.id for item in local]}")
            DemoRecord.addGlobalScope("published_only", published_only)
            self.writeLine(f"global={await DemoRecord.count()}")
            result_one_exemption = await DemoRecord.withoutGlobalScope(
                "published_only",
            ).count()
            self.writeLine(
                (f"one_exemption={result_one_exemption}"),
            )
            self.writeLine(
                f"all_exemptions={await DemoRecord.withoutGlobalScopes().count()}",
            )
            result_raw = (
                await DB.connection("orm_query_demo")
                .table("orm_query_demo_records")
                .count()
            )
            self.writeLine(
                (f"raw={result_raw}"),
            )
            try:
                DemoRecord.query().scope("missing")
            except ScopeNotFoundException:
                self.writeLine("missing_scope=ScopeNotFoundException")
            DemoRecord.removeGlobalScope("published_only")
            self.writeLine(f"removed={await DemoRecord.count()}")
        return 0
```

```shell
uv run orionis orm:scope-demo
```

Resultado esperado (sin las líneas de estado del CLI):

```text
local=[2]
global=2
one_exemption=4
all_exemptions=4
raw=4
missing_scope=ScopeNotFoundException
removed=4
```


El helper declara los métodos síncronos `scopePublished` y `scopeForTenant`. `DemoRecord.query().scope("forTenant", 1).published()` es la forma explícita ejecutada; `DemoRecord.forTenant(1).published()` también funciona en runtime. Las declaraciones opcionales para el editor pueden describir esos atajos dinámicos, pero no son necesarias para ejecutarlos.

`scopePublished` se expone como `published`; `scopeForTenant` como `forTenant`. El sufijo debe empezar por mayúscula. Decláralos con `@staticmethod` o `@classmethod`; reciben el builder seguido de tus argumentos, modifican ese objeto y no ejecutan SQL. Los valores de retorno no se encadenan. Una función async no sirve como scope porque no se espera su resultado.

Las condiciones se combinan con las existentes y la semántica del builder, incluyendo OR y grupos; agrupa expresamente cuando un OR deba permanecer dentro de una política.

## Registro global y exclusiones


<a id="model-addglobalscope"></a>

### `addGlobalScope`

```text
def addGlobalScope(cls, name: str, scope: Callable[[ModelQueryBuilder[Any]], None]) -> type[Model]
```

Registra/reemplaza por `name` un callback síncrono que modifica el builder; retorna la clase. Afecta futuras ejecuciones de todos sus consumidores. No valida el callback por anticipado. Regístralo una vez durante bootstrap/provider, no por petición.

```python
DemoRecord.addGlobalScope("published_only", lambda q: q.where("status", "published"))
print(await DemoRecord.count())  # 2
```

<a id="model-removeglobalscope"></a>

### `removeGlobalScope`

```text
def removeGlobalScope(cls, name: str) -> type[Model]
```

Elimina el registro por nombre y devuelve la clase; nombre ausente no falla. Es una modificación global, no una excepción local a una consulta. No retira condiciones ya aplicadas a un builder ejecutado.

```python
DemoRecord.removeGlobalScope("published_only")
print(await DemoRecord.count())  # 4
```

<a id="modelquerybuilder-withoutglobalscope"></a>

### `withoutGlobalScope`

```text
def withoutGlobalScope(self, name: str) -> Self
```

Marca un nombre para omitirlo en este builder. Devuelve el mismo builder; nombres desconocidos no fallan. Debe configurarse antes de ejecutar porque los filtros ya incorporados no se retiran.

```python
all_records = DemoRecord.withoutGlobalScope("published_only")
print(await all_records.count())  # 4
```

<a id="modelquerybuilder-withoutglobalscopes"></a>

### `withoutGlobalScopes`

```text
def withoutGlobalScopes(self, *names: str) -> Self
```

Con nombres omite esos registros; sin argumentos omite los que estén registrados en ese momento. Retorna el mismo builder. No desactiva automáticamente el filtro de soft deletes, que tiene su API independiente.

```python
visible = DemoRecord.withoutGlobalScopes("published_only")
print(await visible.count(), await DemoRecord.withoutGlobalScopes().count())
```

<a id="modelquerybuilder-scope"></a>

### `scope`

```text
def scope(self, name: str, *args: Any, **kwargs: Any) -> Self
```

Ejecuta el scope local por nombre, pasando argumentos posicionales y keyword; retorna el mismo builder e ignora el retorno del scope. Nombre ausente: `ScopeNotFoundException`. Debe ser síncrono; un método async no se espera. Usa esta forma si el nombre colisiona con una API del builder.

```python
query = DemoRecord.query().scope("forTenant", 1).published()
print(len(query.toPlan().wheres))
print((await query.pluck("title")).all())  # ["Orionis Guide"]
```

## Momento de aplicación y límites

El builder aplica scopes globales una sola vez antes de ejecutar; `toPlan()` por sí solo no garantiza incluir esos filtros aún. Configura exclusiones antes del primer terminal. Usa un builder nuevo para otra operación o modo de visibilidad: reutilizar uno ya ejecutado no recompone filtros aplicados.

Los registros globales se copian de ancestros al crear una subclase. Cambiar el registro de un padre después no reconstruye la copia del hijo. Una relación usa los scopes del modelo **relacionado**, no hereda automáticamente el tenant del padre.

`DB.table` no usa scopes de modelo. Tampoco los INSERT ni las actualizaciones por PK de una instancia convierten un scope de lectura en una validación de pertenencia. En una aplicación multiempresa, valida autorización y ownership antes de escribir y considera restricciones SQL. Para valores por petición, prefiere `forTenant(tenant_id)` con el dato validado; no reemplaces un callback global con un tenant capturado durante cada petición concurrente.

Si un scope global lanza un error, el builder descarta sus cambios al plan y reintenta la preparación en una ejecución posterior. No revierte efectos externos del callback. Las subconsultas de modelos usadas en `IN`, `EXISTS`, joins, proyecciones o uniones aplican scopes globales y visibilidad de eliminación lógica sobre un clon, respetando exclusiones explícitas sin modificar el builder original.
