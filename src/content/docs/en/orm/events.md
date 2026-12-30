---
title: "Events and observers"
description: "Events and observers in Orionis Framework."
editUrl: true
lastUpdated: false
---

After the [application setup](/en/orm#orm-demo), copy the complete `app/services/orm_query_demo.py` helper from [Querying models](/en/orm/querying#from-query-to-model). It defines `DemoRecord`, its SQL columns and four seed rows on a separate temporary SQLite connection. Every command below creates fresh data and disconnects during cleanup. No other chapter's command needs to run first. The helper also clears its demonstration-only event/scope registrations.

Events normalize attributes, veto operations or react to entity lifecycle stages. They are registered per class with synchronous or asynchronous callbacks. The complete command below uses the isolated `DemoRecord` fixture described above.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Every event and its order

The public `MODEL_EVENTS: tuple[str, ...]` catalog in `orionis.orm.metaclass` contains the eleven names in this table. It defines recognized events; it does not mean every event runs in one operation or replace the creation, update, deletion and restoration flows.

| Event | Timing | Can veto? |
| --- | --- | --- |
| `retrieved` | After hydrating each row, before eager relations load | No |
| `saving` | Before deciding INSERT/UPDATE | Yes |
| `creating` | Before INSERT | Yes |
| `created` | After INSERT and state synchronization | No |
| `updating` | Before evaluating/writing existing instance differences | Yes |
| `updated` | After successful UPDATE or no-change path | No |
| `saved` | After `created`/`updated` | No |
| `deleting` | Before physical or soft deletion | Yes |
| `deleted` | After successful deletion | No |
| `restoring` | Before clearing the deletion stamp | Yes |
| `restored` | After successful restoration | No |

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

A veto requires **exactly `False`**; `None`, `0` and an empty string are not identity-equal vetoes. Before-event vetoes skip SQL and later events. `save`, `delete` and `restore` return `False`; `create` still returns its model even when no INSERT happened.

The observer's async `saving` method trims the title before checking it. Register rule-enforcing callbacks for **instance writes**, then check `save()`'s boolean; `create()` still returns its unsaved instance after veto (`id` is `None` here). The empty bulk title proves that query updates bypass this callback. SQL constraints and input validation must still enforce invariants for every write path.

There is no `saveQuietly()`, `deleteQuietly()` or request-local `withoutEvents()` API in this release. Bulk operations skip instance listeners by design. `flushEvents()` changes class-wide registration and must not be used as temporary suppression during concurrent requests. The fixture clears listeners only because its model/database belong exclusively to this demonstration.

Create `app/console/commands/orm_event_demo_command.py`. Orionis discovers the command and resolves `IConnectionManager` from the container; no HTTP route or `asyncio.run` is needed.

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

Expected output (excluding CLI status lines):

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

## Registration, observers and dispatch

Register the observer once in the service provider in the isolated event exercise.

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

Appends a listener to the event and returns the class; accepts a sync or async function receiving the model. Unknown names raise `OrmException`. Registering the same callable twice creates two registrations; no deduplication occurs.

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

Registers event-named methods from an observer and returns the class. A supplied class is instantiated without arguments; no DI constructs it. Create/resolve an instance yourself when dependencies are required. Missing methods are skipped.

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

Removes listeners for `event`, or all when `None`; returns `None`. Unknown names are ignored. Useful for test isolation; it changes the whole class registry.

```python
DemoRecord.flushEvents("saving")
DemoRecord.flushEvents()
```

<a id="eventsmixin-fireevent"></a>

### `fireEvent`

```text
async def fireEvent(self, event: str) -> bool
```

Dispatches listeners sequentially in registration order, awaiting awaitable results. Returns `False` at the first exact `False` veto for a haltable event; otherwise `True`. Does not issue SQL or validate unknown names: no listeners returns `True`. Exceptions propagate and stop subsequent listeners.


Register listeners once during startup, for example in a provider's `boot()`. Do not re-register them in every HTTP action. Subclasses copy listeners at creation; later parent changes do not rebuild the child registry. Registration identities prevent inherited diamond duplication, but explicitly registering the same callback twice runs it twice.

```python
record = await DemoRecord.findOrFail(1)
allowed = await record.fireEvent("saving")
print(allowed)
```

## Persistence, errors and transactions

Saving an unchanged existing instance emits `saving → updating → updated → saved` without UPDATE. An executed UPDATE matching no row returns `False` and does not emit `updated` or `saved`; a failed DELETE likewise omits `deleted`. A clean `restore()` can succeed and emit `restored` without SQL when the deletion stamp is already null, without verifying row existence. In-memory attributes may still contain the attempted changes: inspect the boolean and retrieve fresh data when needed.

Listeners run within the call, with no automatic queue or `afterCommit` phase. `created` follows INSERT **before commit** of an outer transaction. An after-listener failure outside a transaction can leave the write persisted even while the action raises. Inside a transaction, propagate the error so the context can roll back; the Python object is not reverted.

Decide when to publish email, notifications and external effects after commit and how to retry them. Mass writes (`query().update/delete/restore/forceDelete`, `destroy`) and pivot mutations do not run per-entity events. `hasOne/hasMany.create` does reach model `create`. No separate transactional observer API is implemented here.

Test success, veto, listener exceptions and rollback independently; see [ORM testing](/en/orm/testing).

```python
record = await DemoRecord.query().findOrFail(1)
print(await record.delete())
print(await record.restore())
```
