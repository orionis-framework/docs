---
title: "Soft deletes"
description: "Soft deletes in Orionis Framework."
editUrl: true
lastUpdated: false
---

After the [application setup](/en/orm#orm-demo), copy the complete `app/services/orm_query_demo.py` helper from [Querying models](/en/orm/querying#from-query-to-model). It defines `DemoRecord`, its SQL columns and four seed rows on a separate temporary SQLite connection. Every command below creates fresh data and disconnects during cleanup. No other chapter's command needs to run first. The helper also clears its demonstration-only event/scope registrations.

Soft deletion preserves a row and writes a deletion date. Enable **both** `soft_deletes = True` and a declared date column, normally `deleted_at`. The `DemoRecord` helper linked above declares the nullable `deleted_at` column and creates its matching temporary table.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Column, identity and SQL

`DELETED_AT = "removed_at"` changes the expected name; declare and migrate that column. Inline columns are normalized to nullable by the metaclass; a shared `table_definition` with a nonnullable stamp raises `OrmConfigurationException`. The flag alone without a column does not enable soft deletion: deletion would be physical.

Create `app/console/commands/orm_delete_demo_command.py`. Orionis discovers the command and resolves `IConnectionManager` from the container; no HTTP route or `asyncio.run` is needed.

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

Expected output (excluding CLI status lines):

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


`delete()` writes the configured `app.timezone` timestamp using the model's `datetime_storage` rules and maintains the update timestamp when declared; the instance keeps its identity and persisted state. Model queries add `deleted_at IS NULL` by default. `DB.connection("orm_query_demo").table("orm_query_demo_records")` does not add that filter.

## Instance API


<a id="softdeletesmixin-trashed"></a>

### `trashed`

```text
def trashed(self) -> bool
```

Checks the in-memory deletion stamp and returns a bool; models without an active deletion column return `False`. Does not query SQL or prove row existence.

```python
record = await DemoRecord.findOrFail(1)
print(record.trashed())  # False
```

<a id="softdeletesmixin-restore"></a>

### `restore`

```text
async def restore(self) -> bool
```

Instance: returns `False` without a deletion column or persistence. Runs `restoring`, sets `None`, performs the dirty UPDATE and emits `restored`; a veto returns `False`. Does not fire `saving/updating/saved`. May return `True` when already restored with no changes.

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

Instance: runs `deleting`, physically removes by original PK and emits `deleted`, including for models without soft deletion. Returns bool; unsaved instances/veto return `False`. There is no separate `forceDeleted` event.

```python
record = await DemoRecord.findOrFail(1)
await record.delete()
print(await record.forceDelete())
```

## Visibility and mass operations


<a id="modelquerybuilder-withtrashed"></a>

### `withTrashed`

```text
def withTrashed(self) -> Self
```

Includes live and deleted rows in this builder; returns the same builder. Does not disable other scopes. Configure before execution.

```python
rows = await DemoRecord.withTrashed().orderBy("id").get()
print([(row.id, row.trashed()) for row in rows])
```

<a id="modelquerybuilder-onlytrashed"></a>

### `onlyTrashed`

```text
def onlyTrashed(self) -> Self
```

Selects only rows with nonnull deletion stamps on execution. Without an active soft deletion column it adds no such filter.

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

Restores default exclusion before execution; does not remove filters already materialized in a used builder.

```python
visible = DemoRecord.withTrashed().withoutTrashed()
print(await visible.count())
```

<a id="modelquerybuilder-restore"></a>

### `restore`

```text
async def restore(self) -> int
```

Builder: returns `0` without a deletion column; otherwise restricts to deleted rows and clears the stamp. Returns a count without per-row `restoring/restored`. Use a new builder for this operation.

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

Builder: includes deleted rows and sends permanent DELETE with filters/scopes; returns a count. No events or ORM child/link deletion are performed.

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

Builder: with soft deletion updates the stamp and update timestamp; otherwise sends DELETE. Returns a count; does not hydrate or dispatch individual listeners.


**Permanent deletion:** on a fresh builder `forceDelete()` changes visibility to include live and deleted rows. `onlyTrashed().forceDelete()` alone does not safely mean deleted-only. Keep an explicit `whereNotNull("deleted_at")` plus the intended keys/business filters, as in the runnable command. Always use a fresh builder for restore/purge after another terminal.

```python
deleted = await DemoRecord.where("id", 2).delete()
print(deleted, await DemoRecord.onlyTrashed().count())
```

## Relationships, events and edge cases

Relationships query related models with their ordinary visibility. Include deleted rows through the related builder (`team.players().withTrashed()` if Player enables soft deletion), or define a direct variant for eager loading. Soft deleting a parent neither deletes children nor triggers SQL deletion cascades because it is UPDATE rather than DELETE.

Instance events are `deleting → deleted` or `restoring → restored`, with after-events on success. A veto or an executed UPDATE/DELETE matching no row returns `False` without its success event. A clean restore with an already-null deletion stamp can return `True` and emit `restored` without SQL; it does not verify that the stored row still exists. These operations do not emit separate soft-deletion events or `saving/updating`; bulk methods do not run instance listeners. Exceptions propagate.

SQL UNIQUE constraints still see deleted rows: archiving does not free a unique email/name. Restoration can conflict with schema constraints. `trashed()` only reflects memory, not another writer's restore/purge. A physical deletion marks that instance unsaved; saving it afterwards may attempt a new INSERT. Filter permanent cleanup deliberately and use transactions when several related changes are involved.
