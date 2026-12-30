---
title: "Eventos y observers"
description: "Eventos y observers en Orionis Framework."
editUrl: true
lastUpdated: false
---

Después de [preparar la aplicación](/es/orm#orm-demo), copia el helper completo `app/services/orm_query_demo.py` de [Consultas con modelos](/es/orm/querying#de-la-consulta-al-modelo). Define `DemoRecord`, sus columnas SQL y cuatro filas iniciales en una conexión SQLite temporal separada. Cada comando crea datos nuevos y desconecta al finalizar. No necesitas ejecutar antes el comando de otro capítulo. El helper también limpia sus registros de eventos/scopes exclusivos de demostración.

Los eventos permiten normalizar atributos, rechazar operaciones o reaccionar al ciclo de una entidad. Se registran por clase, con callbacks síncronos o asíncronos. El comando completo siguiente utiliza el fixture aislado `DemoRecord` indicado arriba.

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Todos los eventos y su orden

El catálogo público `MODEL_EVENTS: tuple[str, ...]`, definido en `orionis.orm.metaclass`, contiene los once nombres de la tabla. Es el conjunto de eventos reconocidos; no implica que todos se emitan en una sola operación ni sustituye los flujos de creación, actualización, borrado y restauración.

| Evento | Momento | ¿Permite veto? |
| --- | --- | --- |
| `retrieved` | Tras hidratar cada fila, antes de cargar relaciones eager | No |
| `saving` | Antes de distinguir INSERT/UPDATE | Sí |
| `creating` | Antes del INSERT | Sí |
| `created` | Después del INSERT y sincronización del estado | No |
| `updating` | Antes de evaluar/escribir diferencias del modelo existente | Sí |
| `updated` | Después de UPDATE satisfactorio o camino sin cambios | No |
| `saved` | Después de `created`/`updated` | No |
| `deleting` | Antes de borrar físicamente o estampar borrado lógico | Sí |
| `deleted` | Después de borrado satisfactorio | No |
| `restoring` | Antes de limpiar marca de borrado | Sí |
| `restored` | Después de restauración satisfactoria | No |

```mermaid
flowchart TD
    S["save()"] --> A["saving"]
    A --> N{"New instance?"}
    N -->|Yes| C["creating → INSERT → created"]
    N -->|No| U["updating → dirty UPDATE or no SQL → updated"]
    C --> E["saved"]
    U --> E
    A -. "False / exception" .-> X["Stop"]
    C -. "before-event False / exception" .-> X
    U -. "before-event False / exception" .-> X
```

El veto requiere **exactamente `False`**; `None`, `0` y una cadena vacía no son veto por identidad. Un veto previo evita SQL y los eventos posteriores. `save`, `delete` y `restore` devuelven `False`; `create` conserva su retorno de modelo incluso si no se insertó.

El método async `saving` del observer normaliza el título antes de validarlo. Registra callbacks de reglas para **escrituras de instancia** y comprueba el booleano de `save()`; `create()` devuelve su instancia sin persistir tras un veto (`id` es `None` aquí). El título vacío de la escritura masiva demuestra que esta omite el callback. Las restricciones SQL y la validación de entrada deben mantener invariantes en todos los caminos de escritura.

Esta versión no ofrece `saveQuietly()`, `deleteQuietly()` ni `withoutEvents()` local a una petición. Las operaciones masivas omiten listeners de instancia por diseño. `flushEvents()` modifica registros de toda la clase y no debe usarse para silenciarlos temporalmente en peticiones concurrentes. El fixture limpia listeners porque el modelo y la base pertenecen exclusivamente a la demostración.

Crea `app/console/commands/orm_event_demo_command.py`. Orionis descubre el comando y resuelve `IConnectionManager` desde el contenedor; no necesitas una ruta HTTP ni `asyncio.run`.

```python
"""Exercise lifecycle order, observers, vetoes and bulk event boundaries."""

from app.services.orm_query_demo import DemoRecord, record_fixture
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


class RecordObserver:
    """Collect lifecycle names and normalize titles before persistence."""

    def __init__(self, events: list[str]) -> None:
        """Retain the event list for this demonstration.

        Parameters
        ----------
        events : list[str]
            Caller-owned trace of lifecycle notifications.

        Returns
        -------
        None
            Store the trace without copying it.
        """
        self.events = events

    async def saving(self, record: DemoRecord) -> bool:
        """Normalize the title and veto an empty value.

        Parameters
        ----------
        record : DemoRecord
            Instance about to be saved.

        Returns
        -------
        bool
            Allow persistence only for nonempty normalized titles.
        """
        self.events.append("saving")
        record.title = record.title.strip()
        return bool(record.title)

    # Retain the parameter names required by the native hook or accessor contract.
    def created(self, record: DemoRecord) -> None:  # noqa: ARG002
        """Record a successful insert notification.

        Parameters
        ----------
        record : DemoRecord
            Newly persisted instance supplied by event dispatch.

        Returns
        -------
        None
            Append the lifecycle name to the trace.
        """
        self.events.append("created")


class OrmEventDemoCommand(BaseCommand):
    """Run the lifecycle event demonstration."""

    signature: str = "orm:event-demo"
    description: str = "Demonstrate isolated model events and vetoes"

    async def handle(self, manager: IConnectionManager) -> int:
        """Observe writes and verify vetoed creation never inserts a row.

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
            events: list[str] = []
            DemoRecord.observe(RecordObserver(events))
            DemoRecord.registerEvent(
                "creating",
                # Retain the model parameter required by the native event callback
                # contract.
                lambda record: events.append("creating"),  # noqa: ARG005
            )
            # Retain the model parameter required by the native event callback contract.
            DemoRecord.registerEvent("saved", lambda record: events.append("saved"))  # noqa: ARG005
            values = {
                "title": "  New title  ",
                "status": "draft",
                "tenant_id": 1,
                "score": 0,
                "active": True,
            }
            record = DemoRecord(values)
            self.writeLine(f"saved={await record.save()}:title={record.title}")
            self.writeLine(f"insert_events={events}")
            events.clear()
            self.writeLine(f"clean_save={await record.save()}")
            self.writeLine(f"clean_events={events}")
            events.clear()
            rejected = await DemoRecord.create({**values, "title": "  "})
            self.writeLine(f"veto_pk={rejected.id}:rows={await DemoRecord.count()}")
            self.writeLine(f"veto_events={events}")
            events.clear()
            changed = await DemoRecord.where("id", record.id).update({"title": ""})
            self.writeLine(f"bulk_changed={changed}:events={events}")
            stored = await DemoRecord.findOrFail(record.id)
            self.writeLine(f"bulk_title={stored.title!r}")
            DemoRecord.flushEvents("saving")
            self.writeLine(f"manual_dispatch={await stored.fireEvent('saving')}")
        return 0
```

```shell
uv run orionis orm:event-demo
```

Resultado esperado (sin las líneas de estado del CLI):

```text
saved=True:title=New title
insert_events=['saving', 'creating', 'created', 'saved']
clean_save=True
clean_events=['saving', 'saved']
veto_pk=None:rows=5
veto_events=['saving']
bulk_changed=1:events=[]
bulk_title=''
manual_dispatch=True
```

## Registro, observers y despacho

Registra el observador una vez en el proveedor del ejercicio aislado de eventos.

```python
from orionis.container.providers import ServiceProvider


class RecordsProvider(ServiceProvider):
    async def boot(self) -> None:
        DemoRecord.observe(RecordObserver([]))
```

<a id="eventsmixin-registerevent"></a>

### `registerEvent`

```text
def registerEvent(cls, event: str, listener: Callable[..., Any]) -> type
```

Registra listener al final del evento, devuelve la clase y acepta función sync o async que recibe el modelo. Un evento desconocido produce `OrmException`. Registrar dos veces el mismo callable crea dos registros: no deduplica.

```python
titles = []
DemoRecord.registerEvent("saved", lambda record: titles.append(record.title))
record = await DemoRecord.findOrFail(1)
await record.update({"title": "Updated guide"})
print(titles)
```

<a id="eventsmixin-observe"></a>

### `observe`

```text
def observe(cls, observer: Any) -> type
```

Registra los métodos nombrados como eventos del objeto observer y devuelve la clase. Si pasas una clase, la instancia sin argumentos: no usa DI para construirla. Para dependencias, crea/resuelve el objeto tú y pasa la instancia. Métodos ausentes se omiten.

```python
events = []
DemoRecord.observe(RecordObserver(events))
record = await DemoRecord.findOrFail(1)
await record.update({"title": "Updated guide"})
print(events)
```

<a id="eventsmixin-flushevents"></a>

### `flushEvents`

```text
def flushEvents(cls, event: str | None=None) -> None
```

Elimina los listeners de `event` o todos si `None`; retorna `None`. Un nombre ausente no falla. Úsalo al aislar tests; cambia el registro de toda esa clase.

```python
DemoRecord.flushEvents("saving")
DemoRecord.flushEvents()
```

<a id="eventsmixin-fireevent"></a>

### `fireEvent`

```text
async def fireEvent(self, event: str) -> bool
```

Despacha secuencialmente listeners en orden de registro, esperando resultados awaitable. Devuelve `False` al primer veto exacto `False` de un evento cancelable; en los demás casos `True`. No realiza SQL ni convierte un nombre desconocido en error: sin registro retorna `True`. Las excepciones se propagan y detienen el resto.


Registra listeners una vez al arrancar, por ejemplo en el `boot()` de un provider. No vuelvas a registrarlos en cada acción HTTP. Las subclases copian listeners al crearse; los cambios posteriores del padre no reconstruyen el registro del hijo. Las identidades de registro evitan duplicación heredada por diamantes, pero dos registros explícitos del mismo callback se ejecutan dos veces.

```python
record = await DemoRecord.findOrFail(1)
allowed = await record.fireEvent("saving")
print(allowed)
```

## Persistencia, errores y transacciones

Guardar una instancia existente sin cambios emite `saving → updating → updated → saved` sin UPDATE. Un UPDATE ejecutado sin filas coincidentes devuelve `False` y no emite `updated` ni `saved`; un DELETE fallido tampoco emite `deleted`. Un `restore()` limpio puede tener éxito y emitir `restored` sin SQL si la marca ya es nula, sin comprobar la existencia de la fila. Los atributos en memoria pueden conservar los cambios intentados: comprueba el booleano y vuelve a consultar si necesitas datos actuales.

Los listeners se ejecutan dentro de la llamada, sin colas automáticas ni fase `afterCommit`. `created` ocurre tras INSERT, **antes del commit** de una transacción exterior. Si un listener posterior falla fuera de una transacción, la escritura puede haber quedado persistida aunque la acción lance excepción. Dentro de una transacción, propaga la excepción para que el contexto pueda revertir; el objeto en memoria no se revierte.

Para correos, notificaciones u otros efectos externos, decide cuándo publicarlos después del commit y cómo reintentarlos. Las escrituras masivas (`query().update/delete/restore/forceDelete`, `destroy`) y las operaciones pivot no ejecutan eventos por entidad. Los métodos `hasOne/hasMany.create` sí llegan al `create` de modelo. No se implementa aquí una API separada de observers transaccionales.

Prueba por separado éxito, veto, excepción de listener y rollback; consulta [pruebas de ORM](/es/orm/testing).

```python
record = await DemoRecord.query().findOrFail(1)
print(await record.delete())
print(await record.restore())
```
