---
title: "Consultar y modificar relaciones"
description: "Consultar y modificar relaciones en Orionis Framework."
editUrl: true
lastUpdated: false
---

Aplica estas operaciones a las relaciones ya declaradas en los modelos de la aplicación. Solo para el comando opcional siguiente, el [helper completo de relaciones](/es/orm/relationships#modelos-completos-de-ejemplo) aporta `Team`, `Profile`, `Player`, `Tag`, sus tablas temporales y pivote. Es un fixture autocontenido: no necesita un `User`, datos existentes, migraciones de la introducción ni preparar otro tutorial.

## `app/console/commands/orm_relation_operations_command.py`

```python
"""Verify relationship reads, child writes and pivot membership."""

from app.services.orm_relationship_demo import (
    CONNECTION,
    Player,
    Tag,
    Team,
    relation_fixture,
)
from orionis.console.base.command import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB

TAG_COUNT_AFTER_SYNC = 2
ALL_TAGS_COUNT = 3


class OrmRelationOperationsCommand(BaseCommand):
    """Exercise relationship writes with explicit transaction ownership."""

    signature = "docs:orm-relation-operations"
    description = "Verify child writes and pivot operations."

    async def handle(self, manager: IConnectionManager) -> int:
        """Verify link changes and scoped related-row updates.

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
            async with DB.transaction(CONNECTION):
                team = await Team.create({"name": "Orion"})
                other = await Team.create({"name": "Other"})
                player = (
                    await team.players()
                    .where("name", "Ignored")
                    .create(
                        {
                            "name": "Ada",
                            "team_id": other.id,
                        },
                    )
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert player.team_id == team.id  # noqa: S101
                assert player.name == "Ada"  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (  # noqa: S101
                    await team.players()
                    .where("id", player.id)
                    .update(
                        {
                            "name": "Ada Lovelace",
                        },
                    )
                    == 1
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (await Player.findOrFail(player.id)).name == "Ada Lovelace"  # noqa: S101
                python = await Tag.create({"name": "Python"})
                async_tag = await Tag.create({"name": "Async"})
                sqlite = await Tag.create({"name": "SQLite"})
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert await team.tags().attach(python, {"featured": 1}) == 1  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert await team.tags().attach({async_tag.id: {"featured": 0}}) == 1  # noqa: S101
                selected = await team.tags().wherePivot("featured", 1).get()
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert [tag.name for tag in selected] == ["Python"]  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (  # noqa: S101
                    await DB.connection(CONNECTION)
                    .table("demo_tag_team")
                    .where(
                        "team_id",
                        team.id,
                    )
                    .where("tag_id", async_tag.id)
                    .update({"featured": 1})
                    == 1
                )
                changes = await team.tags().sync([async_tag.id, sqlite.id])
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert changes == {"attached": [sqlite.id], "detached": [python.id]}  # noqa: S101
                pivot = (
                    await DB.connection(CONNECTION)
                    .table("demo_tag_team")
                    .where(
                        "team_id",
                        team.id,
                    )
                    .where("tag_id", sqlite.id)
                    .first()
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert pivot["featured"] == 0  # noqa: S101
                changes = await team.tags().toggle([async_tag.id, python.id])
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert changes == {"attached": [python.id], "detached": [async_tag.id]}  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (  # noqa: S101
                    await team.tags().wherePivot("featured", 99).detach()
                    == TAG_COUNT_AFTER_SYNC
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert await team.tags().count() == 0  # noqa: S101
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert await Tag.count() == ALL_TAGS_COUNT  # noqa: S101
            # Print only synthetic demonstration results through the CLI output stream.
            print(  # noqa: T201
                (
                    "relationship operations: child writes, pivot changes and "
                    "defaults verified"
                ),
            )
        return 0
```

```shell
uv run orionis docs:orm-relation-operations
```

```text
relationship operations: child writes, pivot changes and defaults verified
```
Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Filtros, payloads y límites transaccionales

La creación del hijo pasa deliberadamente otro `team_id` y un filtro de lectura que no coincide. `hasOne`/`hasMany.create()` sustituyen la FK del payload por la clave del padre; los demás filtros de consulta **no** se incorporan al payload. La FK debe ser fillable. Un veto puede devolver un hijo sin guardar, igual que `Model.create`; verifica la persistencia explícitamente cuando los listeners puedan vetar.

En escrituras relacionadas, la pertenencia al padre y los predicados `where(...)` se combinan con AND: la actualización cambia únicamente a Ada dentro de este equipo. `insert()` inserta directamente en la tabla relacionada: no suministra la FK, no ejecuta asignación/eventos del modelo ni agrega vínculos. `delete()`/`forceDelete()` afectan modelos relacionados; `detach()` afecta únicamente vínculos. En `belongsTo`, `delete()` elimina al propietario; no desvincula el modelo actual.

`wherePivot` filtra lecturas de pertenencia y, por tanto, las filas relacionadas consideradas por `update`/`delete`/`forceDelete`. **No** restringe `attach`, `detach`, `sync` ni `toggle`; la última aserción elimina ambos vínculos pese a `featured = 99`. Actualiza el pivot con **ambas** claves como muestra el ejemplo; omitir la clave del padre puede modificar vínculos de otro equipo. Los scopes del modelo no protegen escrituras directas con `DB.table`.

`attach` acepta ID, modelo, iterable o diccionario de IDs/modelos a atributos por vínculo. Los atributos compartidos solo se aplican en la forma sin diccionario. Las dos claves del vínculo prevalecen sobre extras conflictivos. No valida IDs anticipadamente ni ignora duplicados; los errores reales FK/UNIQUE se propagan. `sync` y `toggle` reciben iterables de IDs/modelos, no actualizaciones de atributos por vínculo. `sync` conserva atributos de vínculos retenidos; los nuevos usan defaults SQL o fallan si faltan columnas obligatorias sin default. `sync([])` elimina todos los vínculos del padre; `detach([])` no elimina ninguno y `detach(None)` elimina todos.

No existen `updateExistingPivot`, `withPivot`, `associate`, `saveMany` ni `createMany`. Lee campos extra del pivot con una consulta `DB` filtrada; `Tag` no recibe automáticamente un objeto `pivot`.

Todas las operaciones de varios pasos se ejecutan dentro de `DB.transaction(CONNECTION)`. La relación y la transacción deben compartir conexión y tarea. `sync`/`toggle` no abren transacciones, bloqueos ni coordinación entre solicitudes: usa restricciones SQL y una estrategia de concurrencia del motor cuando varios escritores cambien los mismos vínculos. No traslades operaciones transaccionales a `asyncio.gather`. Que un método termine correctamente no confirma una transacción exterior.

Cuando indiques la clave foránea de forma explícita, inserta solo en la tabla temporal.

```python
inserted = await team.players().insert({"team_id": team.id, "name": "Ada"})
print(inserted.row_count)  # 1
```

## Contexto de la referencia

Las firmas siguientes describen el protocolo público; son declaraciones de referencia, no archivos adicionales para copiar. El comando ejecutable anterior demuestra el flujo de aplicación.

## Consultas y escrituras sobre relacionados


Las relaciones heredan [la API fluida del builder](/es/orm/querying): filtros, proyecciones, orden, agregados y paginación. `get()` devuelve colección incluso en `hasOne`; usa `getResults()`/`await relation` para su cardinalidad natural. `await team.players()` equivale a `getResults()` y ejecuta una consulta, no lee automáticamente el caché de eager loading.

`where(...).update(...)` y `delete()` afectan filas relacionadas, sin ciclo por instancia. En una inversa `player.team().delete()` borra el equipo: para desvincular cambia `player.team_id` y guarda. No hay `saveMany`, `createMany`, `associate`, `withPivot` ni `updateExistingPivot` en estas relaciones.

El `insert(values)` heredado también apunta a la tabla relacionada y devuelve `InsertResult`, pero **no rellena la FK ni añade filas pivot**. Para crear un hijo vinculado utiliza `hasOne/hasMany.create`; para muchos a muchos crea primero el modelo y después llama a `attach`. Una lectura filtrada no convierte un INSERT en una operación de asociación.

## Crear en hasOne y hasMany


<a id="hasoneormanyrelation-create"></a>

### `create`

```text
async def create(self, attributes: dict[str, Any]) -> TRelated
```

En `hasOne`/`hasMany`, copia atributos, establece la clave foránea del padre, construye y guarda el modelo relacionado en la conexión seleccionada por la relación. La clave foránea debe ser fillable. Devuelve el modelo aunque un evento vete el guardado. Guarda antes el padre; los filtros de lectura adicionales no se copian al payload.

```python
player = await team.players().create({"name": "Ada"})
print(player.team_id == team.id)  # True
```

## Resultados cargados


<a id="relationsmixin-setrelation"></a>

### `setRelation`

```text
def setRelation(self, name: str, value: Any) -> Model
```

Guarda un resultado resuelto bajo `name` y devuelve el mismo modelo. No consulta ni valida el tipo de `value`. Sustituye el valor anterior, incluso por `None`.

```python
players = await team.players().get()
team.setRelation("players", players)
print(team.relationLoaded("players"))  # True
```

<a id="relationsmixin-getrelation"></a>

### `getRelation`

```text
def getRelation(self, name: str, default: Any=None) -> Any
```

Lee el resultado cargado sin SQL; si falta devuelve `default=None`. Un `None` cargado es distinto de no cargado: compruébalo con `relationLoaded`.

```python
awaited = await team.players().get()
team.setRelation("players", awaited)
print([p.name for p in team.getRelation("players")])
```

<a id="relationsmixin-relationloaded"></a>

### `relationLoaded`

```text
def relationLoaded(self, name: str) -> bool
```

Comprueba presencia en el almacén local, aunque el valor sea `None` o una colección vacía. Otra consulta/escritura no invalida automáticamente este caché.


Una relación cargada no forma parte automáticamente de `model.toDict()`. Construye una respuesta explícita con `getRelation`, como demuestra el [comando de carga anticipada](/es/orm/eager-loading).

```python
if not team.relationLoaded("players"):
    team.setRelation("players", await team.players().get())
print(len(team.getRelation("players")))
```

## Operaciones de muchos a muchos

El padre y los relacionados deben existir antes de vincularlos. Los errores SQL, FK y UNIQUE se propagan como errores de consulta. Define unicidad pivot, valida ids y usa una [transacción](/es/database/transactions) de la misma conexión si varios pasos deben ser atómicos. `sync` y `toggle` no proporcionan atomicidad por sí solos ni coordinan escritores concurrentes.


<a id="belongstomanyrelation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> Collection
```

Equivale a `get`: devuelve `Collection` de modelos relacionados. Para un padre sin clave o sin vínculos devuelve colección vacía.

```python
tags = await team.tags().getResults()
print([tag.name for tag in tags])
```

<a id="belongstomanyrelation-clone"></a>

### `clone`

```text
def clone(self) -> Self
```

Devuelve copia independiente del plan y lista de filtros pivot; usa un lock de preparación propio. No clona el padre ni los modelos relacionados.

```python
base = team.tags()
featured = base.clone().wherePivot("featured", 1)
print(len(await base.get()), len(await featured.get()))
```

<a id="belongstomanyrelation-get"></a>

### `get`

```text
async def get(self) -> Collection
```

Resuelve pivot y ejecuta SELECT de modelos; devuelve `Collection`. La primera resolución pivot se reutiliza en ese builder, hasta cambiar filtros pivot o mutar vínculos mediante él. Usa una relación nueva para observar cambios externos.

```python
tags = await team.tags().get()
print([tag.toDict() for tag in tags])
```

<a id="belongstomanyrelation-first"></a>

### `first`

```text
async def first(self) -> TRelated | None
```

Resuelve pivot y devuelve el primer modelo o `None`. Añade orden explícito si necesitas un primer resultado determinista.

```python
tag = await team.tags().where("name", "Python").first()
if tag is not None:
    print(tag.name)
```

<a id="belongstomanyrelation-update"></a>

### `update`

```text
async def update(self, values: dict[str, Any]) -> int
```

Actualiza **registros relacionados**, no atributos pivot; devuelve recuento. Respeta filtros y pertenencia resuelta, sin eventos por instancia. Propaga `QueryException`.

```python
changed = await team.tags().where("name", "Python").update({"name": "Python 3"})
print(changed)
```

<a id="belongstomanyrelation-delete"></a>

### `delete`

```text
async def delete(self) -> int
```

Elimina/borra lógicamente registros relacionados según su modelo, sin desvincular automáticamente pivot. Devuelve recuento. No equivale a `detach`; las FK SQL pueden rechazar la eliminación o ejecutar sus acciones declaradas.

```python
removed = await team.tags().where("name", "Discarded sample").delete()
print(removed)
```

<a id="belongstomanyrelation-forcedelete"></a>

### `forceDelete`

```text
async def forceDelete(self) -> int
```

Elimina físicamente registros relacionados, incluyendo soft-deleted, según pertenencia pivot. Devuelve recuento, sin eventos de instancia. Las restricciones SQL siguen vigentes.

```python
removed = await team.tags().where("name", "Discarded sample").forceDelete()
print(removed)
```

<a id="belongstomanyrelation-exists"></a>

### `exists`

```text
async def exists(self) -> bool
```

Resuelve pivot y comprueba existencia de registros relacionados, devolviendo bool. No basta con que exista una fila pivot si el modelo relacionado no pasa sus scopes/soft deletes.

```python
has_python = await team.tags().where("name", "Python").exists()
print(has_python)
```

<a id="belongstomanyrelation-wherepivot"></a>

### `wherePivot`

```text
def wherePivot(self, column: str, *args: Any) -> BelongsToManyRelation[TRelated]
```

Añade un filtro sobre columnas pivot: `(column, value)` o `(column, operator, value)`. Retorna la misma relación e invalida su resolución anterior. Afecta lecturas/pertenencia, **no limita** `attach`, `detach`, `sync` o `toggle`; esos métodos mutan por padre e ids.

```python
featured = await team.tags().wherePivot("featured", 1).get()
print([tag.name for tag in featured])
```

<a id="belongstomanyrelation-attach"></a>

### `attach`

```text
async def attach(self, ids: Any, attributes: dict[str, Any] | None=None) -> int
```

Inserta enlaces pivote y devuelve el conteo insertado. Acepta una identidad, modelo, iterables o mapa de identidad/modelo a atributos adicionales. `attributes` aporta extras comunes cuando la entrada no es mapa. Los extras no pueden sobrescribir las identidades del padre o relacionado elegidas por `attach()`. No crea modelos ni elimina enlaces duplicados; impón la unicidad en la base de datos.

```python
tag = await Tag.create({"name": "Tutorial"})
linked = await team.tags().attach(tag, {"featured": 1})
print(linked)  # 1
```

<a id="belongstomanyrelation-detach"></a>

### `detach`

```text
async def detach(self, ids: Any=None) -> int
```

Elimina filas pivot para el padre y los ids indicados; `ids=None` elimina todos sus vínculos y lista vacía devuelve `0`. Acepta identidad/modelo/iterable. Devuelve recuento y conserva los modelos relacionados.

```python
removed = await team.tags().detach([python.id])
print(removed)
```

<a id="belongstomanyrelation-sync"></a>

### `sync`

```text
async def sync(self, ids: Iterable[Any]) -> dict[str, list[Any]]
```

Deja exactamente los ids/modelos del iterable: lee vínculos actuales, elimina sobrantes e inserta faltantes. Devuelve `{"attached": [...], "detached": [...]}` con listas ordenadas por representación textual. No actualiza extras pivot ni abre transacción; lista vacía desvincula todo.

```python
changes = await team.tags().sync([python.id, async_tag.id])
print(changes["attached"], changes["detached"])
```

<a id="belongstomanyrelation-toggle"></a>

### `toggle`

```text
async def toggle(self, ids: Iterable[Any]) -> dict[str, list[Any]]
```

Invierte los vínculos de ids/modelos del iterable y devuelve `attached`/`detached`. Las listas conservan el orden de entrada; no deduplica repetidos. No abre transacción; evita ids duplicados y usa restricción única en pivot.

```python
changes = await team.tags().toggle([python.id])
print(changes["attached"], changes["detached"])
```

## Protocolo avanzado de relaciones

La aplicación normalmente usa los métodos anteriores. La siguiente referencia cubre el contrato público para implementar/adaptar relaciones y entender el eager loader; no exige llamadas manuales en controladores. `Relation` es awaitable mediante `__await__`, que delega en `getResults()`; los métodos abstractos de la base lanzan `NotImplementedError`.


<a id="relation---init--"></a>

### `__init__`

```text
def __init__(self, parent: Model, related: type[TRelated]) -> None
```

Constructor de infraestructura; utiliza normalmente `hasOne`/`hasMany`/`belongsTo`/`belongsToMany` para aplicar sus valores predeterminados. `parent` es instancia y `related` clase; las claves sin default en esta firma deben pasarse explícitamente como nombre o `None`. `Relation` base no se instancia: sus operaciones abstractas lanzan `NotImplementedError`.


<a id="relation-addconstraints"></a>

### `addConstraints`

```text
def addConstraints(self) -> None
```

Añade el filtro del padre actual; se llama automáticamente al construir una relación normal. Para claves nulas fuerza resultado vacío; muchos a muchos captura la clave y difiere la consulta pivot. No lo repitas en una relación ya restringida. La clase base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
relation.addConstraints()
print(await relation.getResults())
```

<a id="relation-addeagerconstraints"></a>

### `addEagerConstraints`

```text
def addEagerConstraints(self, models: list[Model]) -> None
```

Prepara pertenencia de todo el lote usando claves distintas no nulas. No ejecuta SQL; establece si el lote tiene claves y añade filtro IN (o captura claves pivot). Se usa en el protocolo de eager loading, no sobre una relación ya limitada a un solo padre. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="relation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> Any
```

Ejecuta la consulta con la cardinalidad de la relación: HasOne/BelongsTo devuelve modelo o `None`; HasMany devuelve `Collection`. Con clave nula devuelve ausencia sin consultar. La implementación base `Relation` es un contrato que lanza `NotImplementedError`; utiliza una clase concreta.

```python
value = await team.players().getResults()
print(value)
```

<a id="relation-geteager"></a>

### `getEager`

```text
async def getEager(self) -> Collection
```

Devuelve `Collection` para el lote preparado, sin SQL cuando no hay claves; en otro caso reutiliza `get`. No asigna por sí solo resultados a los padres.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="relation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Agrupa/asigna resultados mediante `setRelation(name, value)` y retorna `None`. Uno a uno/inversa guardan modelo o `None`; uno a muchos/muchos a muchos guardan `Collection`. HasOne toma la primera coincidencia; BelongsTo usa la clave propietaria; ManyToMany usa el mapa pivot previamente resuelto. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "players")
print(team.getRelation("players"))
```

<a id="relation-noconstraints"></a>

### `noConstraints`

```text
def noConstraints(cls, callback: Callable[[], Relation[Any]]) -> Relation[Any]
```

Método de clase que ejecuta un callback síncrono sin argumentos para construir una relación sin filtro de padre individual. Restaura el ajuste mediante `finally`, aislado con `ContextVar`. Herramienta avanzada del eager loader: puede leer todos los relacionados si se ejecuta sin añadir restricciones después.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
relation.addConstraints()
print(await relation.getResults())
```

<a id="hasoneormanyrelation---init--"></a>

### `__init__`

```text
def __init__(self, parent: Model, related: type[TRelated], foreign_key: str | None, local_key: str | None) -> None
```

Constructor de infraestructura; utiliza normalmente `hasOne`/`hasMany`/`belongsTo`/`belongsToMany` para aplicar sus valores predeterminados. `parent` es instancia y `related` clase; las claves sin default en esta firma deben pasarse explícitamente como nombre o `None`. `Relation` base no se instancia: sus operaciones abstractas lanzan `NotImplementedError`.


<a id="hasoneormanyrelation-addconstraints"></a>

### `addConstraints`

```text
def addConstraints(self) -> None
```

Añade el filtro del padre actual; se llama automáticamente al construir una relación normal. Para claves nulas fuerza resultado vacío; muchos a muchos captura la clave y difiere la consulta pivot. No lo repitas en una relación ya restringida. La clase base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
relation.addConstraints()
print(await relation.getResults())
```

<a id="hasoneormanyrelation-addeagerconstraints"></a>

### `addEagerConstraints`

```text
def addEagerConstraints(self, models: list[Model]) -> None
```

Prepara pertenencia de todo el lote usando claves distintas no nulas. No ejecuta SQL; establece si el lote tiene claves y añade filtro IN (o captura claves pivot). Se usa en el protocolo de eager loading, no sobre una relación ya limitada a un solo padre. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="hasonerelation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> TRelated | None
```

Ejecuta la consulta con la cardinalidad de la relación: HasOne/BelongsTo devuelve modelo o `None`; HasMany devuelve `Collection`. Con clave nula devuelve ausencia sin consultar. La implementación base `Relation` es un contrato que lanza `NotImplementedError`; utiliza una clase concreta.

```python
value = await team.profile().getResults()
print(value)
```

<a id="hasonerelation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Agrupa/asigna resultados mediante `setRelation(name, value)` y retorna `None`. Uno a uno/inversa guardan modelo o `None`; uno a muchos/muchos a muchos guardan `Collection`. HasOne toma la primera coincidencia; BelongsTo usa la clave propietaria; ManyToMany usa el mapa pivot previamente resuelto. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.profile)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "profile")
print(team.getRelation("profile"))
```

<a id="hasmanyrelation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> Collection
```

Ejecuta la consulta con la cardinalidad de la relación: HasOne/BelongsTo devuelve modelo o `None`; HasMany devuelve `Collection`. Con clave nula devuelve ausencia sin consultar. La implementación base `Relation` es un contrato que lanza `NotImplementedError`; utiliza una clase concreta.

```python
value = await team.players().getResults()
print(value)
```

<a id="hasmanyrelation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Agrupa/asigna resultados mediante `setRelation(name, value)` y retorna `None`. Uno a uno/inversa guardan modelo o `None`; uno a muchos/muchos a muchos guardan `Collection`. HasOne toma la primera coincidencia; BelongsTo usa la clave propietaria; ManyToMany usa el mapa pivot previamente resuelto. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.players)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "players")
print(team.getRelation("players"))
```

<a id="belongstorelation---init--"></a>

### `__init__`

```text
def __init__(self, parent: Model, related: type[TRelated], foreign_key: str | None, owner_key: str | None) -> None
```

Constructor de infraestructura; utiliza normalmente `hasOne`/`hasMany`/`belongsTo`/`belongsToMany` para aplicar sus valores predeterminados. `parent` es instancia y `related` clase; las claves sin default en esta firma deben pasarse explícitamente como nombre o `None`. `Relation` base no se instancia: sus operaciones abstractas lanzan `NotImplementedError`.


<a id="belongstorelation-addconstraints"></a>

### `addConstraints`

```text
def addConstraints(self) -> None
```

Añade el filtro del padre actual; se llama automáticamente al construir una relación normal. Para claves nulas fuerza resultado vacío; muchos a muchos captura la clave y difiere la consulta pivot. No lo repitas en una relación ya restringida. La clase base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(player.team)
relation.addConstraints()
print(await relation.getResults())
```

<a id="belongstorelation-addeagerconstraints"></a>

### `addEagerConstraints`

```text
def addEagerConstraints(self, models: list[Model]) -> None
```

Prepara pertenencia de todo el lote usando claves distintas no nulas. No ejecuta SQL; establece si el lote tiene claves y añade filtro IN (o captura claves pivot). Se usa en el protocolo de eager loading, no sobre una relación ya limitada a un solo padre. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(player.team)
parents = [player]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="belongstorelation-getresults"></a>

### `getResults`

```text
async def getResults(self) -> TRelated | None
```

Ejecuta la consulta con la cardinalidad de la relación: HasOne/BelongsTo devuelve modelo o `None`; HasMany devuelve `Collection`. Con clave nula devuelve ausencia sin consultar. La implementación base `Relation` es un contrato que lanza `NotImplementedError`; utiliza una clase concreta.

```python
value = await player.team().getResults()
print(value)
```

<a id="belongstorelation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Agrupa/asigna resultados mediante `setRelation(name, value)` y retorna `None`. Uno a uno/inversa guardan modelo o `None`; uno a muchos/muchos a muchos guardan `Collection`. HasOne toma la primera coincidencia; BelongsTo usa la clave propietaria; ManyToMany usa el mapa pivot previamente resuelto. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(player.team)
parents = [player]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "team")
print(player.getRelation("team"))
```

<a id="belongstomanyrelation---init--"></a>

### `__init__`

```text
def __init__(self, parent: Model, related: type[TRelated], table: str | None, foreign_pivot_key: str | None, related_pivot_key: str | None, parent_key: str | None, related_key: str | None) -> None
```

Constructor de infraestructura; utiliza normalmente `hasOne`/`hasMany`/`belongsTo`/`belongsToMany` para aplicar sus valores predeterminados. `parent` es instancia y `related` clase; las claves sin default en esta firma deben pasarse explícitamente como nombre o `None`. `Relation` base no se instancia: sus operaciones abstractas lanzan `NotImplementedError`.


<a id="belongstomanyrelation-addconstraints"></a>

### `addConstraints`

```text
def addConstraints(self) -> None
```

Añade el filtro del padre actual; se llama automáticamente al construir una relación normal. Para claves nulas fuerza resultado vacío; muchos a muchos captura la clave y difiere la consulta pivot. No lo repitas en una relación ya restringida. La clase base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.tags)
relation.addConstraints()
print(await relation.getResults())
```

<a id="belongstomanyrelation-addeagerconstraints"></a>

### `addEagerConstraints`

```text
def addEagerConstraints(self, models: list[Model]) -> None
```

Prepara pertenencia de todo el lote usando claves distintas no nulas. No ejecuta SQL; establece si el lote tiene claves y añade filtro IN (o captura claves pivot). Se usa en el protocolo de eager loading, no sobre una relación ya limitada a un solo padre. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.tags)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
print(len(results))
```

<a id="belongstomanyrelation-match"></a>

### `match`

```text
def match(self, models: list[Model], results: Collection, name: str) -> None
```

Agrupa/asigna resultados mediante `setRelation(name, value)` y retorna `None`. Uno a uno/inversa guardan modelo o `None`; uno a muchos/muchos a muchos guardan `Collection`. HasOne toma la primera coincidencia; BelongsTo usa la clave propietaria; ManyToMany usa el mapa pivot previamente resuelto. La base lanza `NotImplementedError`.

```python
from orionis.orm.relations import Relation

relation = Relation.noConstraints(team.tags)
parents = [team]
relation.addEagerConstraints(parents)
results = await relation.getEager()
relation.match(parents, results, "tags")
print(team.getRelation("tags"))
```

<a id="relation-python-protocol"></a>
