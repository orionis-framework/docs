---
title: "Carga anticipada y N+1"
description: "Carga anticipada y N+1 en Orionis Framework."
editUrl: true
lastUpdated: false
---

N+1 significa una consulta para obtener los padres seguida de una por padre para cargar la misma relación. Con N equipos, un bucle que espera `team.players()` ejecuta 1 + N SELECT, incluso para equipos sin jugadores. Utiliza eager loading desde el servicio actual con sus modelos y relaciones existentes. Solo para reproducir la comprobación opcional siguiente de conteo de consultas, usa el [fixture completo de relaciones](/es/orm/relationships#modelos-completos-de-ejemplo) y su base temporal propia; no necesitas ejecutar antes migraciones ni comandos de preparación de la introducción.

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
Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Reconoce el patrón

El bucle lazy del comando ejecuta 3 SELECT para 2 equipos. Cargar **solo players** anticipadamente requiere 2 SELECT en este conjunto no vacío: uno de padres y otro de hijos con `team_id IN (...)`. El ejemplo completo carga tres nombres y usa 5 SELECT: equipos + jugadores + perfiles + pivot + etiquetas. Si el pivot no devuelve IDs, omite el SELECT de etiquetas; un lote sin claves utilizables omite su búsqueda relacionada. Las relaciones se cargan secuencialmente en el orden declarado.

## Carga por lotes y reutilización

Usa `getRelation(name)` para leer el resultado cargado sin SQL. Volver a invocar `team.players()` construye otra consulta y no consulta ese almacén. `relationLoaded("profile")` distingue no cargada de cargada sin coincidencia (`None`). Una relación múltiple cargada sin coincidencias contiene una `Collection` vacía. No existe carga automática por propiedades; `toDict` y la serialización de colecciones no incluyen relaciones almacenadas: construye una respuesta explícita como el comando. La caché puede quedar obsoleta después de escribir; consulta otra vez si necesitas datos actuales.

## API

<a id="modelquerybuilder-withrelations"></a>

### `withRelations`

```text
withRelations(*names: str) -> Self
```

Registra nombres directos únicos de métodos de relación en orden y devuelve el mismo builder síncronamente. SQL se ejecuta en terminales como `get`, `first` o `findOrFail`. El cargador construye cada relación sin la restricción individual del padre, agrega todas las claves, consulta y asigna resultados. Métodos inexistentes o que devuelvan otro tipo generan `RelationNotFoundException` cuando hay padres; un resultado de padres vacío no valida nombres.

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

Alias síncrono de `withRelations` en el builder, mostrado mediante `Team.query().load("players")`. Una instancia `team` ya recuperada no tiene API `load()`.

```python
query = Team.query().load("players")
parent = await query.findOrFail(team.id)
print([player.name for player in parent.getRelation("players")])
```

## Proyecciones, filtros y niveles adicionales

- Conserva claves de asociación en las proyecciones SELECT: `id` del equipo, `team_id` de jugadores/perfiles e `id` de etiquetas en este esquema. Omitirlas impide agrupar correctamente.
- Pasa nombres directos por separado: `withRelations("players", "profile")`. Las rutas con puntos, diccionarios y callbacks no son una API de carga anidada. El comando verifica el rechazo de `"players.team"` sobre filas reales.
- Los filtros definidos en el método de relación afectan a todo el lote eager. Un límite en la relación limita la consulta completa del lote, no N hijos por padre.
- Siguen aplicándose scopes, visibilidad de soft deletes y reglas de conexión del relacionado. Many-to-many conserva el orden de la consulta relacionada y no duplica modelos por vínculos repetidos; usa restricciones UNIQUE reales para impedir duplicados.
- Los niveles adicionales requieren consultas explícitas y construcción deliberada de la respuesta; serializar el modelo no los recorre. Pagina listas grandes con [paginación](/es/orm/collections-and-pagination).

Mide consultas con varios padres usando instrumentación de pruebas u observabilidad de la base de datos. Orionis no ofrece aquí un detector automático N+1. Las [pruebas nativas](/es/orm/testing) incluyen aserciones ejecutables de carga y ausencia.

<a id="cargar-por-lote-y-reutilizarlo"></a>
<a id="proyecciones-filtros-y-más-de-un-nivel"></a>
<a id="reconocer-el-patrón"></a>
