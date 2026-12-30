---
title: "Eager loading and N+1"
description: "Eager loading and N+1 in Orionis Framework."
editUrl: true
lastUpdated: false
---

N+1 means one query for the parent list followed by one query per parent to load the same relation. With N teams, a loop awaiting `team.players()` performs 1 + N SELECTs, including teams with no players. Use eager loading from the current application service with its existing models and relations. Only to reproduce the following optional query-count check, use the complete [relationship fixture](/en/orm/relationships#complete-example-models) and its owned temporary database; no overview migration or setup command must run first.

## `app/console/commands/orm_eager_command.py`

```python
"""Build explicit responses from batch-loaded relationship results."""

from app.services.orm_relationship_demo import Tag, Team, relation_fixture
from orionis.console.base.command import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm.exceptions import RelationNotFoundException


class OrmEagerCommand(BaseCommand):
    """Verify direct-name eager loading and explicit serialization."""

    signature = "docs:orm-eager"
    description = "Verify eager loading and its cached results."

    async def handle(self, manager: IConnectionManager) -> int:
        """Compare lazy reads with a complete batch-loaded response.

        Parameters
        ----------
        manager : IConnectionManager
            Manager injected by the application.

        Returns
        -------
        int
            Zero after every assertion succeeds.
        """
        async with relation_fixture(manager):
            team = await Team.create({"name": "Orion"})
            await Team.create({"name": "Empty"})
            await team.profile().create({"motto": "Build together"})
            await team.players().create({"name": "Ada"})
            tag = await Tag.create({"name": "Python"})
            await team.tags().attach(tag)
            lazy = [
                [player.name for player in await parent.players()]
                for parent in await Team.orderBy("id").get()
            ]
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert lazy == [["Ada"], []]  # noqa: S101
            teams = (
                await Team.withRelations("players", "profile", "tags")
                .orderBy("id")
                .get()
            )
            response = []
            for parent in teams:
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert parent.relationLoaded("players")  # noqa: S101
                profile = parent.getRelation("profile")
                response.append(
                    {
                        "name": parent.name,
                        "players": [
                            player.name for player in parent.getRelation("players")
                        ],
                        "profile": profile.motto if profile is not None else None,
                        "tags": [tag.name for tag in parent.getRelation("tags")],
                    },
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert "players" not in parent.toDict()  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert response == [  # noqa: S101
                {
                    "name": "Orion",
                    "players": ["Ada"],
                    "profile": "Build together",
                    "tags": ["Python"],
                },
                {"name": "Empty", "players": [], "profile": None, "tags": []},
            ]
            alias = await Team.query().load("players").findOrFail(team.id)
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert alias.getRelation("players")[0].name == "Ada"  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert (  # noqa: S101
                Team({"name": "Unsaved"}).getRelation("players", "unloaded")
                == "unloaded"
            )
            try:
                await Team.withRelations("players.team").get()
            except RelationNotFoundException:
                pass
            else:
                message = "Dotted relationship paths must be rejected"
                raise AssertionError(message)
            # Print only synthetic demonstration results through the CLI output stream.
            print("eager loading: direct names, cache, absence and response verified")  # noqa: T201
        return 0
```

```shell
uv run orionis docs:orm-eager
```

```text
eager loading: direct names, cache, absence and response verified
```
Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Recognizing the pattern

The lazy loop in the command executes 3 SELECTs for 2 teams. Eager loading **players only** takes 2 SELECTs for this nonempty dataset: one parent SELECT and one `team_id IN (...)` child SELECT. The full example loads three relation names and uses 5 SELECTs: teams + players + profiles + pivot + tags. If no pivot IDs exist, it skips the tag SELECT; a batch with no usable keys skips its related lookup. Relationship loading is sequential in declaration order.

## Batch loading and reuse

Use `getRelation(name)` to read the already loaded result without SQL. Calling `team.players()` again builds a fresh query rather than reading that store. `relationLoaded("profile")` distinguishes not loaded from loaded-but-missing (`None`). A loaded to-many absence is an empty `Collection`. There is no automatic property loading, and `toDict`/collection serialization does not include stored relations: build a response explicitly, as the command does. Cached results can become stale after writes; fetch again when current data matters.

## API

<a id="modelquerybuilder-withrelations"></a>

### `withRelations`

```text
withRelations(*names: str) -> Self
```

Registers unique direct relationship method names in order and returns the same builder synchronously. SQL executes at a terminal such as `get`, `first` or `findOrFail`. The batch loader builds each relation without its individual parent constraint, adds all matching keys, fetches and assigns results. Missing methods or methods returning another type raise `RelationNotFoundException` when parent rows exist; an empty parent result does not validate names.

```python
teams = await Team.withRelations("players", "profile").orderBy("id").get()
for team in teams:
    print(team.name, len(team.getRelation("players")))
```

<a id="modelquerybuilder-load"></a>

### `load`

```text
load(*names: str) -> Self
```

Synchronous builder alias of `withRelations`, demonstrated by `Team.query().load("players")`. An already fetched `team` has no instance `load()` API.

```python
query = Team.query().load("players")
parent = await query.findOrFail(team.id)
print([player.name for player in parent.getRelation("players")])
```

## Projections, filters and deeper levels

- Keep parent and related matching keys in SELECT projections: team `id`, player/profile `team_id`, and tag `id` in this schema. Omitting them prevents correct grouping.
- Supply direct names separately: `withRelations("players", "profile")`. Dotted paths, mapping arguments and callbacks are not a nested-loader API. The command verifies rejection of `"players.team"` on actual rows.
- Filters defined in a relation method apply to the whole eager batch. A relation-level limit limits the entire batch query, not N children per parent.
- Related scopes, soft-delete visibility and connection rules still apply. Many-to-many results preserve related-query order and do not multiply a model because of duplicate pivot links; use actual UNIQUE constraints to prevent duplicates.
- Deeper levels require explicit queries and deliberate response assembly; model serialization will not traverse them. Page large parent lists with [pagination](/en/orm/collections-and-pagination).

Measure query counts across several parents using test instrumentation or your database observability. Orionis exposes no automatic N+1 detector here. See the [native tests](/en/orm/testing) for executable assertions about loading and missing results.
