---
title: "Definir relaciones"
description: "Definir relaciones en Orionis Framework."
editUrl: true
lastUpdated: false
---

Una relación describe cómo se conectan filas existentes. Es un método síncrono de instancia que devuelve un constructor de consultas especializado: `team.players()` compone la consulta; `await team.players()` la ejecuta. **No** crea tablas, claves foráneas ni reglas de cascada. Comienza con la [preparación ejecutable del ORM](/es/orm#orm-demo): todos los archivos siguientes pertenecen a esa aplicación.

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Elige cardinalidad y claves

| Método | Comparación de claves | Resultado natural | Regla necesaria en la base de datos |
| --- | --- | --- | --- |
| `hasOne(Profile, foreign_key="team_id")` | `demo_profiles.team_id = demo_teams.id` | `Profile` o `None` | FK más UNIQUE en `team_id` limita a un perfil. |
| `hasMany(Player, foreign_key="team_id")` | `demo_players.team_id = demo_teams.id` | `Collection[Player]` | FK; varios jugadores pueden pertenecer al mismo equipo. |
| `belongsTo(Team, foreign_key="team_id")` | FK del jugador actual igual a `id` del equipo | `Team` o `None` | FK nullable permite un jugador sin equipo. |
| `belongsToMany(Tag, ...)` | Equipo → tabla intermedia → etiqueta | `Collection[Tag]` | Dos FK y unicidad `(team_id, tag_id)` evitan vínculos inválidos o repetidos. |

El ORM implementa estos cuatro tipos; no dispone de relaciones polimórficas ni through. `get()` siempre devuelve una colección, incluso en `hasOne`; `getResults()` y `await relation` respetan la cardinalidad natural. Una clave del padre/propietario nula produce ausencia, sin asociar filas ajenas que tengan FK nula. `hasOne` elige la primera coincidencia; solo UNIQUE garantiza la relación uno a uno.

Las claves predeterminadas se derivan de los **nombres de clase**, no del nombre personalizado de `table`. `hasOne`/`hasMany` derivan la FK de la clase padre (`Team` → `team_id`); `belongsTo`, de la clase relacionada (`Team` → `team_id`). Las claves local/propietaria usan sus respectivas claves primarias. La tabla intermedia predeterminada combina nombres de clase singulares snake_case en orden alfabético (`tag_team`), con `team_id`/`tag_id` derivados de las clases. El ejemplo especifica `demo_tag_team` porque su tabla física tiene otro nombre. Todos los parámetros de clave son columnas simples; la restricción compuesta del pivot no convierte la identidad de los modelos en compuesta.

Las FK de la base de datos garantizan integridad para cualquier escritor; los métodos de relación ofrecen navegación y restricciones por padre. El modelo declara metadatos; `Schema.createFromModel` crea la tabla física en esta demostración desechable. En producción usa [migraciones](/es/database/migrations) versionadas con las mismas columnas, FK, unicidad y valores predeterminados. Ni el modelo ni la relación migran producción automáticamente.

## Conexión y desvinculación

Si el modelo relacionado no declara conexión, hereda la conexión de lectura del padre cuando existe. Una conexión explícita del relacionado tiene prioridad; la tabla intermedia usa esa misma conexión seleccionada. Mantén todas las tablas en la conexión prevista: esto no implementa transacciones distribuidas.

Asignar `player.team_id` y guardar cambia el propietario; asignar `None` desvincula solamente si la columna acepta nulos. No existen `associate()`/`dissociate()`. `detach()` elimina el vínculo intermedio y conserva ambos modelos. Eliminar el propietario depende de las FK reales o de lógica transaccional de la aplicación, sin cascadas automáticas del ORM. Continúa con [operaciones de relaciones](/es/orm/relationship-operations) y [carga anticipada](/es/orm/eager-loading).

## Firmas de creación de relaciones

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

<a id="modelos-completos-del-ejemplo"></a>
<a id="muchos-a-muchos-etiquetas"></a>
<a id="personalizar-claves"></a>
<a id="relación-inversa-equipo-del-jugador"></a>
<a id="uno-a-muchos-jugadores"></a>
<a id="uno-a-uno-perfil-del-equipo"></a>

## Modelos completos de ejemplo

**Fixture de comprobación opcional.** La API anterior se aplica a tus modelos y factories existentes. Este módulo completo reproduce solo los datos sintéticos de referencia; su creación no es un requisito del ORM.

**Fixture opcional completo.** Define relaciones sobre tus modelos actuales usando las firmas de referencia posteriores. Copia este módulo solo si necesitas reproducir las cuatro relaciones con sus datos aislados; no crees otro `User` o tabla del negocio.

Crea `app/services/orm_relationship_demo.py`. El helper completo declara los cuatro modelos, crea sus tablas físicas en orden de dependencia y crea la tabla intermedia con claves foráneas activas, un valor predeterminado y una clave primaria compuesta. SQLite usa un archivo temporal independiente de la conexión predeterminada; la limpieza desconecta antes de eliminar su propio directorio. Ejecuta las demostraciones secuencialmente: sus modelos comparten deliberadamente un nombre de conexión.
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
El helper recuerda en un conjunto del módulo los managers donde creó su registro reservado. `disconnect()` cierra la conexión cacheada, pero conserva su configuración registrada; por eso un test secuencial posterior puede sustituir únicamente la reserva del propio helper. Rechaza un registro previo en otro manager. El conjunto conserva las referencias de sus managers durante la vida de este módulo de demostración; no modifica el resolver de la aplicación. No utilices estas clases ni su nombre reservado simultáneamente desde código ajeno al ejercicio.

## Ejecuta las cuatro relaciones

**Fixture de comprobación opcional.** La API anterior se aplica a tus modelos y factories existentes. Este módulo completo reproduce solo los datos sintéticos de referencia; su creación no es un requisito del ORM.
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
