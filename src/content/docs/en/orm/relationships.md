---
title: "Defining relationships"
description: "Defining relationships in Orionis Framework."
editUrl: true
lastUpdated: false
---

A relationship describes how existing rows are connected. It is a synchronous instance method returning a specialized query builder: calling `team.players()` builds a query; `await team.players()` executes it. It does **not** create tables, foreign keys or cascade rules. Start with the [runnable ORM setup](/en/orm#orm-demo): all files below belong to that application.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Choose cardinality and keys

| Method | Key comparison | Natural result | Required database rule |
| --- | --- | --- | --- |
| `hasOne(Profile, foreign_key="team_id")` | `demo_profiles.team_id = demo_teams.id` | `Profile` or `None` | FK plus UNIQUE on `team_id` enforces at most one profile. |
| `hasMany(Player, foreign_key="team_id")` | `demo_players.team_id = demo_teams.id` | `Collection[Player]` | FK; several players may reference one team. |
| `belongsTo(Team, foreign_key="team_id")` | Current player FK equals team `id` | `Team` or `None` | Nullable FK permits a free agent. |
| `belongsToMany(Tag, ...)` | Team → pivot → tag | `Collection[Tag]` | Two FKs and unique `(team_id, tag_id)` prevent invalid or duplicate links. |

The ORM implements these four kinds; it has no polymorphic or through-relation API. `get()` always returns a collection, even on `hasOne`; `getResults()` and `await relation` respect natural cardinality. A null parent/owner key yields absence rather than matching unrelated null foreign keys. `hasOne` chooses a first matching row; only SQL uniqueness enforces one-to-one.

Default keys derive from **class names**, not custom `table` names. `hasOne`/`hasMany` derive the FK from the parent class (`Team` → `team_id`), `belongsTo` from the related class (`Team` → `team_id`). Local/owner keys default to their respective primary keys. The default many-to-many table alphabetically joins singular snake-case class names (`tag_team`), with class-based `team_id`/`tag_id`. This example uses `demo_tag_team` explicitly because its physical table name differs. All key parameters are single column names; a composite pivot constraint does not make model identities composite.

Database foreign keys enforce integrity for every writer; relation methods provide navigation and parent restrictions. A model declaration supplies metadata, while `Schema.createFromModel` creates the actual table in this disposable example. Production applications should use versioned [migrations](/en/database/migrations), with the same columns, FK, uniqueness and defaults. Neither a relation nor a model declaration automatically migrates production.

## Connection and unlink behavior

If the related model has no explicit connection, it inherits the parent's read connection when present. An explicit related-model connection takes precedence; the pivot uses that same selected connection. Keep all participating tables on the intended connection: this is not a distributed transaction.

Assigning `player.team_id` then saving changes the owner; assigning `None` unlinks only when the column is nullable. There is no `associate()`/`dissociate()` API. Removing a pivot with `detach()` leaves both models intact. Deleting an owner is governed by real FK rules or application transaction logic, with no automatic ORM cascade. Continue with [relationship operations](/en/orm/relationship-operations) and [eager loading](/en/orm/eager-loading).

## Relationship factory signatures

<a id="relationsmixin-hasone"></a>

### `hasOne`

```text
def hasOne[TRelated: 'Model'](self, related: type[TRelated], foreign_key: str | None=None, local_key: str | None=None) -> HasOneRelation[TRelated]
```

```python
relation = team.hasOne(Profile, foreign_key="team_id")
profile = await relation.getResults()
if profile is not None:
    print(profile.motto)
```

<a id="relationsmixin-hasmany"></a>

### `hasMany`

```text
def hasMany[TRelated: 'Model'](self, related: type[TRelated], foreign_key: str | None=None, local_key: str | None=None) -> HasManyRelation[TRelated]
```

```python
relation = team.hasMany(Player, foreign_key="team_id")
players = await relation.get()
print([player.name for player in players])
```

<a id="relationsmixin-belongsto"></a>

### `belongsTo`

```text
def belongsTo[TRelated: 'Model'](self, related: type[TRelated], foreign_key: str | None=None, owner_key: str | None=None) -> BelongsToRelation[TRelated]
```

```python
relation = player.belongsTo(Team, foreign_key="team_id", owner_key="id")
owner = await relation.getResults()
if owner is not None:
    print(owner.name)
```

<a id="relationsmixin-belongstomany"></a>

### `belongsToMany`

```text
def belongsToMany[TRelated: 'Model'](self, related: type[TRelated], table: str | None=None, foreign_pivot_key: str | None=None, related_pivot_key: str | None=None, parent_key: str | None=None, related_key: str | None=None) -> BelongsToManyRelation[TRelated]
```

```python
tags = team.belongsToMany(
    Tag, table="demo_tag_team", foreign_pivot_key="team_id", related_pivot_key="tag_id",
)
print([item.name for item in await tags.get()])
removed_links = await team.tags().detach([tag.id])
print(removed_links)
```

<a id="customizing-keys"></a>
<a id="inverse-relationship-a-players-team"></a>
<a id="many-to-many-tags"></a>
<a id="one-to-many-players"></a>
<a id="one-to-one-team-profile"></a>

## Complete example models

**Optional verification fixture.** The preceding API applies to existing models and factories. This complete module only reproduces synthetic reference data; creating it is not an ORM prerequisite.

**Optional complete fixture.** Define relationships on the current models using the reference signatures below. Copy this module only to reproduce all four relationships with isolated data; do not create another `User` or business table.

Create `app/services/orm_relationship_demo.py`. The complete helper declares all four models, creates their physical tables in dependency order and creates the pivot with enforced foreign keys, a default and a composite primary key. Its SQLite database is temporary and distinct from the application default; cleanup disconnects before deleting its own directory. Run these demonstrations sequentially: their model classes deliberately share one connection name.
```python
"""Define an isolated relationship dataset for documentation commands."""

from __future__ import annotations

# Keep the return annotation available for runtime signature inspection.
from collections.abc import AsyncIterator  # noqa: TC003
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar

# Keep the native contract available when Orionis evaluates runtime annotations.
from orionis.database.contracts import IConnectionManager  # noqa: TC001
from orionis.orm import (
    BelongsToManyRelation,
    BelongsToRelation,
    HasManyRelation,
    HasOneRelation,
    Integer,
    Model,
    String,
)
from orionis.support.facades import Schema

CONNECTION = "orm_relationship_demo"
_OWNED_MANAGERS: set[IConnectionManager] = set()
_ACTIVE_MANAGERS: set[IConnectionManager] = set()


class Team(Model):
    """Represent a team that owns a profile and players."""

    table = "demo_teams"
    connection = CONNECTION
    timestamps = False
    fillable: ClassVar[list[str]] = ["name"]
    id = Integer().primary().autoIncrement()
    name = String(120)

    def profile(self) -> HasOneRelation[Profile]:
        """Build the team's optional profile query.

        Returns
        -------
        HasOneRelation[Profile]
            Profile query constrained by the team's identifier.
        """
        return self.hasOne(Profile, foreign_key="team_id")

    def players(self) -> HasManyRelation[Player]:
        """Build the team's player query.

        Returns
        -------
        HasManyRelation[Player]
            Player query constrained by the team's identifier.
        """
        return self.hasMany(Player, foreign_key="team_id")

    def tags(self) -> BelongsToManyRelation[Tag]:
        """Build the team's tag query through the explicit pivot.

        Returns
        -------
        BelongsToManyRelation[Tag]
            Tag query using the team's pivot membership.
        """
        return self.belongsToMany(
            Tag,
            table="demo_tag_team",
            foreign_pivot_key="team_id",
            related_pivot_key="tag_id",
            parent_key="id",
            related_key="id",
        )


class Profile(Model):
    """Represent the unique profile belonging to a team."""

    table = "demo_profiles"
    connection = CONNECTION
    timestamps = False
    fillable: ClassVar[list[str]] = ["team_id", "motto"]
    id = Integer().primary().autoIncrement()
    team_id = Integer().foreign("demo_teams.id").unique()
    motto = String(180)


class Player(Model):
    """Represent a player with an optional team."""

    table = "demo_players"
    connection = CONNECTION
    timestamps = False
    fillable: ClassVar[list[str]] = ["team_id", "name"]
    id = Integer().primary().autoIncrement()
    team_id = Integer().foreign("demo_teams.id").nullable()
    name = String(120)

    def team(self) -> BelongsToRelation[Team]:
        """Build the player's optional owner query.

        Returns
        -------
        BelongsToRelation[Team]
            Team query using the player's foreign key.
        """
        return self.belongsTo(Team, foreign_key="team_id", owner_key="id")


class Tag(Model):
    """Represent a reusable tag shared by several teams."""

    table = "demo_tags"
    connection = CONNECTION
    timestamps = False
    fillable: ClassVar[list[str]] = ["name"]
    id = Integer().primary().autoIncrement()
    name = String(80)


@asynccontextmanager
async def relation_fixture(manager: IConnectionManager) -> AsyncIterator[None]:
    """Create and release the dedicated SQLite relationship tables.

    Parameters
    ----------
    manager : IConnectionManager
        Booted application's database manager.

    Yields
    ------
    None
        Keep the temporary database available within the owning task.
    """
    if manager in _ACTIVE_MANAGERS:
        message = "The relationship demonstration fixture is already active"
        raise RuntimeError(message)
    _ACTIVE_MANAGERS.add(manager)
    try:
        with TemporaryDirectory(prefix="orionis-relations-") as temporary:
            if manager.hasConnection(CONNECTION) and manager not in _OWNED_MANAGERS:
                message = "The demonstration connection name is already registered"
                raise RuntimeError(
                    message,
                )
            await manager.disconnect(CONNECTION)
            manager.addConnection(
                CONNECTION,
                {
                    "driver": "sqlite",
                    "database": str(Path(temporary) / "relations.sqlite"),
                    "foreign_key_constraints": "ON",
                },
            )
            _OWNED_MANAGERS.add(manager)
            try:
                schema = await Schema.connection(CONNECTION)
                for model in (Team, Profile, Player, Tag):
                    await schema.createFromModel(model)
                async with schema.create("demo_tag_team") as table:
                    table.integer("team_id").foreign("demo_teams.id")
                    table.integer("tag_id").foreign("demo_tags.id")
                    table.integer("featured").default(0)
                    table.primaryKey("team_id", "tag_id")
                yield
            finally:
                await manager.disconnect(CONNECTION)
    finally:
        _ACTIVE_MANAGERS.discard(manager)
```
The helper remembers which managers received its reserved registration in a module-owned set. `disconnect()` closes a cached connection but retains its registered settings; a later sequential test may therefore replace only this helper's own reservation. A pre-existing registration on another manager is rejected. The reservation set retains its manager references for this demonstration module's lifetime; it does not change the application-wide resolver. Never use these model classes or their reserved name concurrently with unrelated code.

## Execute all four relationships

**Optional verification fixture.** The preceding API applies to existing models and factories. This complete module only reproduces synthetic reference data; creating it is not an ORM prerequisite.
### `app/console/commands/orm_relations_command.py`

```python
"""Exercise the four implemented relationship kinds."""

from app.services.orm_relationship_demo import Player, Tag, Team, relation_fixture
from orionis.console.base.command import BaseCommand
from orionis.database.contracts import IConnectionManager


class OrmRelationsCommand(BaseCommand):
    """Demonstrate relationship cardinality using real SQLite rows."""

    signature = "docs:orm-relations"
    description = "Verify the four relationship kinds."

    async def handle(self, manager: IConnectionManager) -> int:
        """Create linked models and verify each natural result.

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
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await team.profile() is None  # noqa: S101
            profile = await team.profile().create({"motto": "Build together"})
            player = await team.players().create({"name": "Ada"})
            tag = await Tag.create({"name": "Python"})
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await team.tags().attach(tag) == 1  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert (await team.profile()).id == profile.id  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert [row.name for row in await team.players()] == ["Ada"]  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert (await player.team()).id == team.id  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert [row.name for row in await team.tags()] == ["Python"]  # noqa: S101
            free_agent = await Player.create({"team_id": None, "name": "Lin"})
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await free_agent.team() is None  # noqa: S101
            free_agent.team_id = team.id
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await free_agent.save()  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert (await free_agent.team()).name == "Orion"  # noqa: S101
            free_agent.team_id = None
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await free_agent.save()  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await free_agent.team() is None  # noqa: S101
            # Print only synthetic demonstration results through the CLI output stream.
            print("relationships: 4 kinds, association and unlink verified")  # noqa: T201
        return 0
```

```shell
uv run orionis docs:orm-relations
```

```text
relationships: 4 kinds, association and unlink verified
```

```mermaid
erDiagram
    demo_teams ||--o| demo_profiles : team_id
    demo_teams |o--o{ demo_players : team_id
    demo_teams ||--o{ demo_tag_team : team_id
    demo_tags ||--o{ demo_tag_team : tag_id
    demo_teams { int id PK string name }
    demo_profiles { int id PK int team_id FK,UK string motto }
    demo_players { int id PK int team_id FK string name }
    demo_tags { int id PK string name }
    demo_tag_team { int team_id PK,FK int tag_id PK,FK int featured }
```
