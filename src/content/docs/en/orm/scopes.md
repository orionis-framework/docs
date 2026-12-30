---
title: "Local and global scopes"
description: "Local and global scopes in Orionis Framework."
editUrl: true
lastUpdated: false
---

After the [application setup](/en/orm#orm-demo), copy the complete `app/services/orm_query_demo.py` helper from [Querying models](/en/orm/querying#from-query-to-model). It defines `DemoRecord`, its SQL columns and four seed rows on a separate temporary SQLite connection. Every command below creates fresh data and disconnects during cleanup. No other chapter's command needs to run first. The helper also clears its demonstration-only event/scope registrations.

Scopes combine reusable filters. Local scopes apply when called; global scopes are incorporated before executing every model query unless explicitly excluded. They are neither an authorization boundary nor an SQL security policy.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Declaring and composing local scopes

Create `app/console/commands/orm_scope_demo_command.py`. Orionis discovers the command and resolves `IConnectionManager` from the container; no HTTP route or `asyncio.run` is needed.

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

Expected output (excluding CLI status lines):

```text
local=[2]
global=2
one_exemption=4
all_exemptions=4
raw=4
missing_scope=ScopeNotFoundException
removed=4
```


The helper declares synchronous `scopePublished` and `scopeForTenant` methods. `DemoRecord.query().scope("forTenant", 1).published()` is the executable, explicitly named form; `DemoRecord.forTenant(1).published()` is also supported at runtime. Optional editor-only declarations may describe dynamic shortcuts, but are not required to execute them.

`scopePublished` becomes `published`; `scopeForTenant` becomes `forTenant`. The suffix must start uppercase. Declare scopes as `@staticmethod` or `@classmethod`; they receive the builder followed by custom arguments, mutate it and do not issue SQL. Their return values are not chained. Async functions are unsuitable because results are not awaited.

Conditions combine with existing clauses according to builder semantics, including OR and nested groups; explicitly group an OR that must remain inside a policy.

## Global registration and exclusions


<a id="model-addglobalscope"></a>

### `addGlobalScope`

```text
def addGlobalScope(cls, name: str, scope: Callable[[ModelQueryBuilder[Any]], None]) -> type[Model]
```

Registers/replaces a synchronous builder-mutating callback under `name`; returns the class. Affects subsequent execution for every consumer. Does not validate the callback upfront. Register once during bootstrap/provider, not per request.

```python
DemoRecord.addGlobalScope("published_only", lambda q: q.where("status", "published"))
print(await DemoRecord.count())  # 2
```

<a id="model-removeglobalscope"></a>

### `removeGlobalScope`

```text
def removeGlobalScope(cls, name: str) -> type[Model]
```

Removes the named registration and returns the class; missing names are ignored. This is a global change, not a query-local exemption. It does not remove conditions already folded into an executed builder.

```python
DemoRecord.removeGlobalScope("published_only")
print(await DemoRecord.count())  # 4
```

<a id="modelquerybuilder-withoutglobalscope"></a>

### `withoutGlobalScope`

```text
def withoutGlobalScope(self, name: str) -> Self
```

Marks one name to omit for this builder. Returns the same builder; unknown names are harmless. Configure before executing because already incorporated filters are not removed.

```python
all_records = DemoRecord.withoutGlobalScope("published_only")
print(await all_records.count())  # 4
```

<a id="modelquerybuilder-withoutglobalscopes"></a>

### `withoutGlobalScopes`

```text
def withoutGlobalScopes(self, *names: str) -> Self
```

With names omits those registrations; without arguments omits scopes registered at that moment. Returns the same builder. Does not automatically remove the separate soft deletion filter.

```python
visible = DemoRecord.withoutGlobalScopes("published_only")
print(await visible.count(), await DemoRecord.withoutGlobalScopes().count())
```

<a id="modelquerybuilder-scope"></a>

### `scope`

```text
def scope(self, name: str, *args: Any, **kwargs: Any) -> Self
```

Runs the named local scope with positional/keyword arguments; returns the same builder and ignores the scope return value. Missing names raise `ScopeNotFoundException`. Scopes must be synchronous; async methods are not awaited. Use this form for names colliding with builder APIs.

```python
query = DemoRecord.query().scope("forTenant", 1).published()
print(len(query.toPlan().wheres))
print((await query.pluck("title")).all())  # ["Orionis Guide"]
```

## Application timing and boundaries

The builder applies global scopes once before execution; `toPlan()` alone does not guarantee those filters have been incorporated yet. Configure exclusions before the first terminal. Use a new builder for another operation or visibility mode: reusing an executed builder does not rebuild applied filters.

Global registrations are copied from ancestors when a subclass is created. Later parent changes do not rebuild the child's copy. A relationship uses the **related model's** scopes rather than automatically inheriting the parent's tenant.

`DB.table` does not apply model scopes. INSERTs and instance PK updates do not turn read scopes into ownership validation either. In multitenant applications, validate authorization and ownership before writing and consider SQL constraints. For request-dependent values, prefer `forTenant(tenant_id)` with validated data; do not replace a global callback with a captured tenant during every concurrent request.

If a global scope raises, the builder discards its query-plan changes and retries scope preparation on a later execution. External effects inside the callback are not rolled back. Model subqueries used by `IN`, `EXISTS`, joins, projections or unions apply global scopes and soft-delete visibility on a clone, preserving explicit exclusions without mutating the source builder.
