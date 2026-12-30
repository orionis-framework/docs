---
title: "Persistencia y estado del modelo"
description: "Persistencia y estado del modelo en Orionis Framework."
editUrl: true
lastUpdated: false
---

Esta referencia usa `Article` de [modelos y atributos](/es/orm/models-and-attributes), con la tabla ya migrada y la aplicación inicializada. Los fragmentos con `article` suponen una instancia de esa clase; la ejecución de SQL aparece dentro de funciones async que puedes usar en controladores o servicios. La inspección síncrona mediante `toSql()` no requiere que la tabla exista.

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Diferenciar clase, instancia y builder

`Article.query()` y accesos delegados como `Article.where(...)` crean consultas. `Article.create(...)` es de clase; `article.update(...)` y `article.delete()` son de instancia. `Article.query().update(...)` y `.delete()` son escrituras masivas con recuento, sin asignación masiva ni eventos por fila. `Article.update(...)` no es una entrada estática de actualización: usa explícitamente `query()`.

```python
from orionis.http import JSONResponse
from app.models.article import Article


class ArticleController:
    """Expose a controlled title update for an existing article."""

    async def rename(self, article_id: int) -> JSONResponse:
        """Rename an existing article and return the visible result.

        Parameters
        ----------
        article_id : int
            Value used by this operation.

        Returns
        -------
        JSONResponse
            Result of the documented operation.
        """
        article = await Article.findOrFail(article_id)
        original_title = article.getOriginal("title")
        article.title = "Updated title"
        if not await article.save():
            return JSONResponse({"error": "Update rejected"}, status_code=409)
        return JSONResponse({"before": original_title, "article": article.toDict()})
```

El ejemplo cambia el título por un valor conocido. Para datos del cliente usa un [schema de entrada](/es/validation). Los parámetros de ruta son argumentos tipados del controlador.

## Construcción, consulta y persistencia


<a id="model---init--"></a>

### `__init__`

```text
def __init__(self, attributes: dict[str, Any] | None=None) -> None
```

Construye una instancia no persistida. `attributes=None` no asigna valores; un dict aplica `fill` y puede producir `MassAssignmentException` o errores de cast. No consulta SQL ni rellena defaults de columna.

```python
article = Article({"title": "  First article  ", "status": "draft"})
```

<a id="model-query"></a>

### `query`

```text
def query(cls) -> ModelQueryBuilder[Self]
```

Método de clase síncrono: crea un `ModelQueryBuilder` nuevo para la tabla y conexión del modelo, sin consultar todavía. Usa otro builder para otra tarea concurrente.

```python
query = Article.query().where("published", True)
```

<a id="model-tosql"></a>

### `toSql`

```text
toSql(*, literal_binds: bool = False) -> str
```

Método síncrono del builder, también delegado por la clase del modelo. `Article.toSql()` crea una consulta nueva; `query.toSql()` compila el SELECT de la consulta existente sobre un clon, incluidos los scopes globales y la visibilidad de eliminación lógica. Conserva el builder original y no ejecuta SQL. Usa el dialecto y el prefijo de tablas de la conexión del modelo.

```python
default_sql = Article.toSql()
query = Article.where("published", True).limit(10)
sql = query.toSql()
debug_sql = query.toSql(literal_binds=True)
```

La salida predeterminada conserva los placeholders; `literal_binds=True` representa valores compatibles para depuración. Se llama sin `await`. La aplicación o el `ConnectionResolver` deben estar inicializados, pero la compilación no crea un engine ni abre una conexión a la base de datos. Consulta la [inspección SQL del modelo](/es/orm/querying#query-to-sql) y la [firma compartida, límites y errores](/es/database/query-builder#api-tosql).

<a id="model-getconnection"></a>

### `getConnection`

```text
def getConnection(cls) -> IConnection
```

Resuelve `IConnection` a partir de `connection`. No es un builder. Propaga `OrmConfigurationException` si no hubo bootstrap y `ConnectionNotFoundException` si falta el nombre.

```python
connection = Article.getConnection()
assert connection is not None
```

<a id="model-all"></a>

### `all`

```text
async def all(cls) -> Collection[Self]
```

Método de clase async: devuelve `Collection` de modelos, posiblemente vacía, con scopes y soft deletes. Hidrata todos los resultados; para tablas grandes filtra o pagina.

```python
async def list_articles() -> list[dict[str, object]]:
    """Serialize every article visible to the model query.

    Returns
    -------
    list[dict[str, object]]
        Result of the documented operation.
    """
    return (await Article.all()).serialize()
```

<a id="model-find"></a>

### `find`

```text
async def find(cls, key: Any) -> Self | None
```

Busca una identidad escalar con los filtros predeterminados y devuelve modelo o `None`. No acepta una lista como mecanismo de búsqueda múltiple; utiliza `whereIn` para eso.

```python
async def optional_article(article_id: int) -> dict[str, object] | None:
    """Return visible article data when its identity exists.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    dict[str, object] | None
        Result of the documented operation.
    """
    article = await Article.find(article_id)
    return article.toDict() if article is not None else None
```

<a id="model-findorfail"></a>

### `findOrFail`

```text
async def findOrFail(cls, key: Any) -> Self
```

Igual que `find`, pero la ausencia lanza `ModelNotFoundException`. SQL/configuración/casts pueden fallar de forma independiente.

```python
async def require_article(article_id: int) -> Article:
    """Retrieve an article or propagate the not-found exception.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.findOrFail(article_id)
```

<a id="model-first"></a>

### `first`

```text
async def first(cls) -> Self | None
```

Devuelve el primer modelo o `None`. Sin `orderBy` no garantiza qué fila es la primera; usa `Article.orderBy(...).first()` cuando importe el orden.

```python
async def first_article() -> Article | None:
    """Retrieve any article or return None.

    Returns
    -------
    Article | None
        Result of the documented operation.
    """
    return await Article.first()
```

<a id="model-firstorfail"></a>

### `firstOrFail`

```text
async def firstOrFail(cls) -> Self
```

Variante de clase sin argumentos que lanza `ModelNotFoundException` si no hay fila. Para filtros encadena la variante del builder.

```python
async def require_any_article() -> Article:
    """Retrieve any article or propagate the not-found exception.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.firstOrFail()
```

<a id="model-create"></a>

### `create`

```text
async def create(cls, attributes: dict[str, Any]) -> Self
```

Construye, aplica asignación masiva y ejecuta `save`; devuelve el modelo. Importante: devuelve la instancia incluso si un listener veta `save`. Si debes asegurar escritura, construye y comprueba el booleano de `save`. No recarga defaults SQL.

```python
async def create_article() -> Article:
    """Return the model produced by the create convenience method.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.create({"title": "Guide", "status": "draft", "published": False})
```

<a id="model-destroy"></a>

### `destroy`

```text
async def destroy(cls, *keys: Any) -> int
```

Borrado masivo por identidades; sin claves devuelve `0`. Retorna número de filas, respeta scopes/soft deletes y no hidrata ni ejecuta eventos por instancia.

```python
async def delete_articles(ids: list[int]) -> int:
    """Delete the supplied identities using the bulk lifecycle.

    Parameters
    ----------
    ids : list[int]
        Value used by this operation.

    Returns
    -------
    int
        Result of the documented operation.
    """
    return await Article.destroy(*ids)
```

<a id="model-save"></a>

### `save`

```text
async def save(self) -> bool
```

Inserta si la instancia es nueva; si ya existe, actualiza solo diferencias contra el original. Devuelve `False` por veto previo o UPDATE sin fila coincidente, y `True` al insertar, actualizar o no haber cambios. Mantiene timestamps declarados. Propaga errores SQL y listeners; no abre una transacción para el conjunto.

```python
async def persist_article() -> Article:
    """Insert an article and require a successful save result.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    article = Article({"title": "Guide", "status": "draft", "published": False})
    if not await article.save():
        raise ValueError("The article was not saved")
    return article
```

<a id="model-update"></a>

### `update`

```text
async def update(self, attributes: dict[str, Any]) -> bool
```

Método de instancia: aplica `fill(attributes)` y después `save`. Devuelve booleano, a diferencia de `builder.update`, que devuelve recuento. La asignación puede ser parcial si una clave posterior falla.

```python
async def publish(article: Article) -> bool:
    """Mass assign the publication fields and save the instance.

    Parameters
    ----------
    article : Article
        Value used by this operation.

    Returns
    -------
    bool
        Result of the documented operation.
    """
    return await article.update({"status": "published", "published": True})
```

<a id="model-delete"></a>

### `delete`

```text
async def delete(self) -> bool
```

Devuelve `False` para una instancia nueva o un veto `deleting`. Borra por la identidad original; con soft delete estampa la columna. Tras eliminación física marca la instancia como no persistida, incluso si SQL no encontró fila; no sincroniza automáticamente otras instancias ni relaciones cargadas.

```python
async def remove_article(article_id: int) -> bool:
    """Retrieve and delete the requested article.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    bool
        Result of the documented operation.
    """
    article = await Article.findOrFail(article_id)
    return await article.delete()
```

<a id="model-freshtimestamp"></a>

### `freshTimestamp`

```text
def freshTimestamp(cls) -> datetime
```

Devuelve la fecha y hora actual con la zona de la aplicación mediante `DateTime.now()`. Puedes sobrescribir este método de clase para suministrar el instante de las marcas automáticas. El ORM guarda las marcas en la zona configurada en `config/app.py`. [Almacenamiento de fechas](/es/orm/models-and-attributes#datetime-storage).

```python
timestamp = Article.freshTimestamp()
```

```python
from datetime import datetime, timezone

instant = datetime.now(timezone.utc)
print(instant.isoformat(), Article.freshTimestamp().isoformat())
```

<a id="model-newuniqueid"></a>

### `newUniqueId`

```text
def newUniqueId(cls) -> Any
```

Genera `uuid.uuid4()`; solo se usa automáticamente con `uuids=True` e identidad ausente al insertar. Sobrescribe el classmethod para otra política; no consulta unicidad en la base.

```python
identity = Article.newUniqueId()
```

## Atributos y serialización


<a id="attributesmixin-fill"></a>

### `fill`

```text
def fill(self, attributes: dict[str, Any]) -> Self
```

Asigna cada clave declarada y permitida, en orden, y retorna la misma instancia. `fillable` no vacía prevalece sobre `guarded`; con ambas vacías se permite cualquier columna. Clave desconocida/no permitida: `MassAssignmentException`. Un error no revierte claves anteriores.

```python
article.fill({"title": "Updated title", "status": "draft"})
```

<a id="attributesmixin-setattribute"></a>

### `setAttribute`

```text
def setAttribute(self, key: str, value: Any) -> None
```

Asigna sin comprobar `fillable` ni que la clave sea una columna; ejecuta mutador y cast cuando existan. Retorna `None`. Úsalo con datos confiables: una clave arbitraria puede llegar después a SQL y fallar.

```python
article.setAttribute("title", "  Trimmed title  ")
assert article.title == "Trimmed title"
```

<a id="attributesmixin-getattribute"></a>

### `getAttribute`

```text
def getAttribute(self, key: str, default: Any=None) -> Any
```

Lee el valor o `default=None` y aplica su accessor si existe. Un accessor también recibe el default cuando falta el valor. No consulta la base ni carga relaciones.

```python
title = article.getAttribute("title", "Untitled")
label = article.getAttribute("label")
```

<a id="attributesmixin-hasaccessor"></a>

### `hasAccessor`

```text
def hasAccessor(self, key: str) -> bool
```

Retorna si hay un método `get<Name>Attribute` registrado para la clave; no ejecuta el cálculo.

```python
assert article.hasAccessor("label") is True
```

<a id="attributesmixin-todict"></a>

### `toDict`

```text
def toDict(self) -> dict[str, Any]
```

Devuelve un dict de atributos actualmente cargados con accessors, `hidden` y `appends`. Conserva tipos Python como datetime/UUID. **No incluye relaciones guardadas con `setRelation`**; serialízalas explícitamente.

```python
visible = article.toDict()
assert "internal_token" not in visible
```

<a id="attributesmixin-serialize"></a>

### `serialize`

```text
def serialize(self) -> dict[str, Any]
```

Alias funcional de `toDict`, utilizado por `Collection.serialize` y `Paginator.toDict`. Devuelve dict y respeta ocultación; tampoco incorpora relaciones automáticamente.

```python
data = article.serialize()
assert data == article.toDict()
```

<a id="attributesmixin-tojson"></a>

### `toJson`

```text
def toJson(self, **kwargs: Any) -> str
```

Llama a `json.dumps(toDict(), **kwargs)`, añadiendo `default=str` si no se proporcionó. Devuelve texto JSON; los kwargs pueden causar errores de serialización estándar.

```python
text = article.toJson(ensure_ascii=False, indent=2)
```

```python
import json

article = await Article.query().orderBy("id").firstOrFail()
serialized = json.dumps(article.toDict(), default=str)
print(json.loads(serialized)["id"])
```

<a id="attributesmixin-only"></a>

### `only`

```text
def only(self, *keys: str) -> dict[str, Any]
```

Devuelve únicamente claves existentes del almacén **crudo** de atributos. No ejecuta accessors ni aplica `hidden`/`appends`. Puede exponer secretos: para una respuesta pública selecciona desde `toDict()`.

```python
raw_title = article.only("title", "status")
public_title = {k: v for k, v in article.toDict().items() if k in {"title", "label"}}
```

<a id="attributesmixin-exclude"></a>

### `exclude`

```text
def exclude(self, *keys: str) -> dict[str, Any]
```

Devuelve los atributos crudos excepto las claves indicadas. No equivale a serialización segura: no aplica `hidden` ni accessors ni agrega calculados.

```python
internal_data = article.exclude("internal_token")
```

## Estado original y cambios

`getAttribute()`, `toDict()`, `only()` y `exclude()` no convierten los valores anidados en copias profundas. Si un atributo contiene un dict/list, modificar ese valor puede modificar el estado de la entidad; utiliza una copia explícita si vas a transformar una representación por separado. Los snapshots devueltos por `getOriginal()` y `getChanges()` sí son copias profundas.


<a id="statemixin-getdirty"></a>

### `getDirty`

```text
def getDirty(self) -> dict[str, Any]
```

Devuelve los valores modificados, incluidas las claves nuevas con valor `None`. El estado original es una copia profunda que permite detectar mutaciones en listas y diccionarios. Si ambos valores del atributo son fechas con zona horaria, se comparan sus instantes UTC. Las dos ocurrencias de una hora local repetida cuentan como distintas.

```python
pending = article.getDirty()
```

<a id="statemixin-isdirty"></a>

### `isDirty`

```text
def isDirty(self, *attributes: str) -> bool
```

Sin nombres comprueba cualquier cambio; con `*attributes` devuelve si al menos uno está modificado. Una clave no cargada no se considera modificada.

```python
article.title = "Changed"
assert article.isDirty("title")
```

<a id="statemixin-isclean"></a>

### `isClean`

```text
def isClean(self, *attributes: str) -> bool
```

Negación de `isDirty` sobre los mismos nombres. No significa que la base siga teniendo esos valores frente a escritores concurrentes.

```python
clean = article.isClean("published", "status")
```

<a id="statemixin-waschanged"></a>

### `wasChanged`

```text
def wasChanged(self, *attributes: str) -> bool
```

Consulta las claves escritas por la última persistencia exitosa registrada, no los cambios pendientes. Sin nombres devuelve si hay alguna. Un `save` sin cambios vacía el registro; fallos o vetos no garantizan sustituir un registro anterior.

```python
async def rename(article: Article) -> tuple[bool, bool]:
    """Save the new title and report whether the title changed.

    Parameters
    ----------
    article : Article
        Value used by this operation.

    Returns
    -------
    tuple[bool, bool]
        Result of the documented operation.
    """
    saved = await article.update({"title": "New title"})
    return saved, article.wasChanged("title")
```

<a id="statemixin-getchanges"></a>

### `getChanges`

```text
def getChanges(self) -> dict[str, Any]
```

Devuelve copia profunda del dict de cambios registrados por el último INSERT/UPDATE exitoso. Las claves incluyen identidad y timestamps cuando se escribieron.

```python
changes = article.getChanges()
```

<a id="statemixin-getoriginal"></a>

### `getOriginal`

```text
def getOriginal(self, key: str | None=None, default: Any=None) -> Any
```

Sin `key` devuelve copia profunda del snapshot completo; con clave devuelve copia profunda de su valor o `default=None`. No recupera la versión actual de la base.

```python
before = article.getOriginal("title", "Untitled")
original = article.getOriginal()
```

<a id="statemixin-syncoriginal"></a>

### `syncOriginal`

```text
def syncOriginal(self) -> Self
```

Copia los valores actuales en un nuevo estado original y devuelve la misma instancia, sin persistir ni vaciar `getChanges`. Publica el estado solo después de copiar todos los valores; si falla una copia, conserva el estado anterior. Llamarlo antes de guardar oculta esos cambios al siguiente UPDATE.

```python
snapshot_only = Article({"title": "Baseline"})
snapshot_only.syncOriginal()
assert snapshot_only.isClean()
```

## Terminales del builder de modelo

Estos métodos conservan filtros, scopes y visibilidad de soft deletes. Las consultas SQL pueden fallar con `QueryException`. Consulta el [lenguaje compartido](/es/orm/querying) para filtros y escrituras, y [paginación](/es/orm/collections-and-pagination) para `paginate`.


<a id="modelquerybuilder-get"></a>

### `get`

```text
async def get(self) -> Collection[TModel]
```

Ejecuta el plan, hidrata cada fila con casts, dispara `retrieved` en orden y finalmente carga las relaciones solicitadas. Devuelve `Collection`; propaga `QueryException`, errores de cast/listener y `RelationNotFoundException`.

```python
from orionis.orm import Collection


async def published_articles() -> Collection[Article]:
    """Retrieve published articles in identity order.

    Returns
    -------
    Collection[Article]
        Result of the documented operation.
    """
    return await Article.where("published", True).orderBy("id").get()
```

<a id="modelquerybuilder-first"></a>

### `first`

```text
async def first(self) -> TModel | None
```

Ejecuta una copia del plan con límite 1 y devuelve modelo o `None`; no altera el límite original. Ejecuta retrieved/eager loading si hubo fila.

```python
async def oldest_article() -> Article | None:
    """Retrieve the lowest article identity.

    Returns
    -------
    Article | None
        Result of the documented operation.
    """
    return await Article.orderBy("id").first()
```

<a id="modelquerybuilder-firstorfail"></a>

### `firstOrFail`

```text
async def firstOrFail(self) -> TModel
```

Como `first`, lanzando `ModelNotFoundException` ante ausencia.

```python
async def require_published() -> Article:
    """Retrieve a published article or raise when absent.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.where("published", True).firstOrFail()
```

<a id="modelquerybuilder-find"></a>

### `find`

```text
async def find(self, key: Any) -> TModel | None
```

Añade condición sobre la PK al mismo builder y llama a `first`; conserva los filtros previos y devuelve modelo o `None`. Reutilizarlo con otra identidad acumula condiciones.

```python
async def find_published(article_id: int) -> Article | None:
    """Retrieve the identity only when it is published.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    Article | None
        Result of the documented operation.
    """
    return await Article.where("published", True).find(article_id)
```

<a id="modelquerybuilder-findorfail"></a>

### `findOrFail`

```text
async def findOrFail(self, key: Any) -> TModel
```

Como `find`, pero lanza `ModelNotFoundException` si no hay coincidencia. Acepta una identidad escalar, sin valor predeterminado.

```python
async def require_published_id(article_id: int) -> Article:
    """Require a published article with the supplied identity.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    Article
        Result of the documented operation.
    """
    return await Article.where("published", True).findOrFail(article_id)
```

<a id="modelquerybuilder-value"></a>

### `value`

```text
async def value(self, column: str) -> Any
```

Proyecta una columna en un clon, recupera un modelo y devuelve su atributo (con accessor si existe) o `None`. No permite distinguir fila ausente de valor nulo por el resultado.

```python
async def title_of(article_id: int) -> str | None:
    """Return the requested article value.

    Parameters
    ----------
    article_id : int
        Value used by this operation.

    Returns
    -------
    str | None
        Result of the documented operation.
    """
    return await Article.where("id", article_id).value("title")
```

<a id="modelquerybuilder-pluck"></a>

### `pluck`

```text
async def pluck(self, column: str) -> Collection[Any]
```

Proyecta una columna en un clon y devuelve `Collection` de valores, conservando `None`. Ejecuta hidratación/retrieved. Selecciona claves necesarias si combinas proyección con relaciones; no acepta el segundo argumento `key` de Collection.pluck.

```python
async def all_titles() -> list[str]:
    """Retrieve article titles in identity order.

    Returns
    -------
    list[str]
        Result of the documented operation.
    """
    return (await Article.orderBy("id").pluck("title")).all()
```

<a id="modelquerybuilder-clone"></a>

### `clone`

```text
def clone(self) -> Self
```

Clona el builder con listas de plan copiadas y una lista de eager loading independiente. Los objetos de cláusula y planes anidados existentes se comparten: no es una copia profunda de cada expresión. La clase de modelo y la conexión siguen siendo las mismas; el clon no convierte una consulta ya ejecutada en un snapshot de base.

```python
base = Article.where("published", True)
first_page = base.clone().limit(10)
assert first_page is not base
```

<a id="model-metadata-fields"></a>

<a id="model-python-protocol"></a>

## Metadatos e integración avanzada

`__meta__` es `None` en modelos abstractos. En modelos concretos es `ModelMetadata`, con `table_name`, `table`, `columns`, `primary_key`, `casts`, `cast_lookup`, `fillable`, `guarded`, `hidden`, `timestamps`, `incrementing`, `connection`, `created_column`, `updated_column`, `deleted_column`, `datetime_storage`, `uses_unique_ids`, `accessors`, `mutators`, `appends`, `scopes`, `global_scopes` y `events`. Es información compilada de clase; para opciones ordinarias declara la clase, no modifiques esos registros internamente por petición.



<a id="modelmetadata-isfillable"></a>

### `isFillable`

```text
def isFillable(self, key: str) -> bool
```

Inspecciona la política ya compilada sin asignar valores; con `fillable` no vacía esta tiene prioridad. Un resultado `True` no comprueba por sí solo que exista la columna; `fill` comprueba ambas condiciones.

```python
assert Article.__meta__.isFillable("title")
```

<a id="modelmetadata-applycasts"></a>

### `applyCasts`

```text
def applyCasts(self, attributes: dict[str, Any]) -> dict[str, Any]
```

Aplica casts al dict recibido **en el mismo objeto** y lo devuelve. Operación avanzada usada al hidratar; no aplica mutadores, asignación masiva ni validación. Propaga errores de conversión.

```python
raw = {"published": "yes"}
assert Article.__meta__.applyCasts(raw) is raw
assert raw["published"] is True
```

<a id="connectionresolver-setmanager"></a>

### `setManager`

```text
def setManager(cls, manager: IConnectionManager) -> None
```

Instala un `IConnectionManager` global para los consumidores ORM. Lo hace el provider durante bootstrap; en pruebas aisladas puedes suministrar un gestor dedicado. No cambies este registro global por petición.

```python
from orionis.orm import ConnectionResolver

manager = ConnectionResolver.manager()
ConnectionResolver.setManager(manager)
```

<a id="connectionresolver-manager"></a>

### `manager`

```text
def manager(cls) -> IConnectionManager
```

Devuelve el gestor instalado o lanza `OrmConfigurationException`.

```python
from orionis.orm import ConnectionResolver

manager = ConnectionResolver.manager()
```

<a id="connectionresolver-connection"></a>

### `connection`

```text
def connection(cls, name: str | None=None) -> IConnection
```

Devuelve una conexión por nombre o la predeterminada. Si `name=None` y existe contexto de migración, utiliza la conexión de esa migración; un nombre explícito prevalece. Propaga errores de gestor/configuración.

```python
from orionis.orm import ConnectionResolver

connection = ConnectionResolver.connection()
```

<a id="connectionresolver-clear"></a>

### `clear`

```text
def clear(cls) -> None
```

Elimina el puente para aislamiento de pruebas; no cierra las conexiones del gestor y deja futuras consultas sin configuración hasta reinstalarlo.

```python
from orionis.orm import ConnectionResolver

manager = ConnectionResolver.manager()
try:
    ConnectionResolver.clear()
finally:
    ConnectionResolver.setManager(manager)
```

## Límites de persistencia

No existen aquí métodos de instancia `refresh`/`fresh` ni una propiedad pública `exists`. Para comprobar existencia consulta de nuevo o usa el booleano de escritura y la identidad. Una proyección parcial no rellena el resto de la entidad: no intentes guardar valores que asumiste cargados. Actualizar/borrar una instancia usa su PK original directamente, sin reintroducir scopes globales ni control de versión. No hay bloqueo optimista implícito. Tras errores o rollback, descarta o recupera de nuevo el objeto si necesitas reflejar el estado real.

Un `save()` sin cambios ejecuta `saving`, `updating`, `updated`, `saved`, pero no envía UPDATE. Si SQL afecta cero filas, devuelve `False` y no emite eventos posteriores de éxito. Consulta [eventos](/es/orm/events).

<a id="orm-exceptions"></a>

## Excepciones públicas

`OrmException` es la base. `OrmConfigurationException` indica wiring/configuración; `MassAssignmentException`, entrada no asignable; `ModelNotFoundException`, ausencia en OrFail; `InvalidQueryException`, argumentos de consulta inválidos; `RelationNotFoundException`, eager loading inválido; `ScopeNotFoundException`, scope local ausente. Este último se importa desde `orionis.orm.exceptions`; los demás también están expuestos por `orionis.orm`. Los errores de driver pertenecen a Database (`QueryException`), no se convierten en ModelNotFoundException.

El protocolo de modelo dirige lecturas/escrituras de columnas a sus atributos y repr muestra clase/PK. No implementa comparación por identidad ni reemplaza una recarga SQL.

## Helpers de integración

Son funciones públicas de módulos especializados; la aplicación normalmente usa Model, sus opciones y el builder.

<a id="orm-helper-get-cast-handler"></a>

### `get_cast_handler`

```text
def get_cast_handler(cast: str) -> Callable[[Any], Any]
```

Devuelve el callable de un cast nativo, normalizando espacios/mayúsculas; un nombre no soportado produce OrmException.

```python
from orionis.orm.attributes import get_cast_handler

assert get_cast_handler(" BOOL ")("on") is True
```

<a id="orm-helper-serialize-for-storage"></a>

### `serialize_for_storage`

```text
def serialize_for_storage(meta: ModelMetadata, values: dict[str, Any]) -> dict[str, Any]
```

Devuelve copia de values con dict/list o UUID convertidos cuando la columna no almacena esos tipos nativamente. No aplica casts de entrada, mutadores ni asignación masiva.

```python
from orionis.orm.attributes import serialize_for_storage

values = serialize_for_storage(Article.__meta__, {"title": "Guide"})
```

<a id="orm-helper-snake-case"></a>

### `snake_case`

```text
def snake_case(name: str) -> str
```

Transforma CamelCase separando cada mayúscula y retira guiones bajos iniciales; es una heurística sencilla, no un analizador de acrónimos.

```python
from orionis.orm.metaclass import snake_case

assert snake_case("UserRole") == "user_role"
```

<a id="orm-helper-pluralize"></a>

### `pluralize`

```text
def pluralize(word: str) -> str
```

Aplica la heurística de plural inglés (y consonante→ies; s/x/z/ch/sh→es; resto→s), sin diccionario de irregulares.

```python
from orionis.orm.metaclass import pluralize

assert pluralize("category") == "categories"
```

<a id="modelquerybuilder---init--"></a>

### `ModelQueryBuilder.__init__`

```text
def __init__(self, model: type[TModel]) -> None
```

Construye un builder para una clase de modelo concreta; normalmente usa `Article.query()` que realiza esta operación. La clase debe tener metadatos (no ser abstracta). No ejecuta SQL.

```python
from orionis.orm import ModelQueryBuilder

query = ModelQueryBuilder(Article)
```

## Ejecutar el ejercicio de persistencia

**Comprobación CLI opcional.** El módulo verifica las operaciones descritas con sus propios datos de referencia. No necesitas ejecutarlo para usar tu modelo existente, ni reconstruir el esquema de la aplicación. Conserva el helper y sus reglas de propiedad únicamente si eliges esta comprobación exacta.

Empieza con la [ejemplo ORM de la aplicación actual](/es/orm#orm-demo). Guarda este módulo completo como `app/console/commands/model_demo_command.py`; crea los directorios si faltan. El comando crea una base SQLite privada con nombre, crea la tabla de su propio modelo y elimina la base después de cerrar la conexión. No depende de una tabla `articles` ni del contenido de la conexión predeterminada.

```python
"""Verify model persistence on a command-owned SQLite database."""

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm import Boolean, Integer, Model, String
from orionis.support.facades import DB, Schema


class LifecycleArticle(Model):
    """Map the command's isolated article table."""

    table = "lifecycle_articles"
    connection = "orm_model_demo"
    id = Integer().primary().autoIncrement()
    title = String(120)
    published = Boolean().default(value=False)
    timestamps = False
    fillable: ClassVar[list[str]] = ["title", "published"]


def allow_article(article: LifecycleArticle) -> bool:
    """Reject the synthetic title used to demonstrate a write veto.

    Parameters
    ----------
    article : LifecycleArticle
        Candidate for insertion.

    Returns
    -------
    bool
        Whether insertion may continue.
    """
    return article.title != "Blocked"


class ModelDemoCommand(BaseCommand):
    """Exercise insertion, state, vetoes and deletion in isolation."""

    signature: str = "orm:model-demo"
    description: str = "Check model persistence and original state."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Run model checks and dispose the temporary connection.

        Parameters
        ----------
        manager : IConnectionManager
            Registry used to own the demonstration connection.

        Returns
        -------
        int
            Zero when every check passes; one otherwise.
        """
        checks: dict[str, bool] = {}
        with TemporaryDirectory(prefix="orionis-model-demo-") as directory:
            if manager.hasConnection("orm_model_demo"):
                message = "The demonstration connection name is already registered"
                raise RuntimeError(
                    message,
                )
            manager.addConnection(
                "orm_model_demo",
                {"driver": "sqlite", "database": str(Path(directory) / "demo.sqlite")},
            )
            schema = await Schema.connection("orm_model_demo")
            try:
                await schema.createFromModel(LifecycleArticle)
                article = LifecycleArticle({"title": "Draft"})
                checks["constructor leaves SQL defaults unloaded"] = (
                    article.published is None
                )
                checks["insert and generated identity"] = (
                    await article.save() and article.id == 1
                )
                checks["insert snapshot"] = article.isClean() and article.wasChanged(
                    "id",
                    "title",
                )
                loaded = await LifecycleArticle.findOrFail(article.id)
                checks["hydrated defaults and state"] = (
                    loaded.published is False and loaded.isClean()
                )
                before = loaded.getOriginal("title")
                loaded.title = "Revised"
                checks["dirty before save"] = (
                    before == "Draft" and loaded.getDirty() == {"title": "Revised"}
                )
                saved = await loaded.save()
                checks["changes after save"] = (
                    saved
                    and loaded.getChanges() == {"title": "Revised"}
                    and loaded.isClean()
                )
                checks["clean save clears changes"] = (
                    await loaded.save() and not loaded.wasChanged()
                )
                LifecycleArticle.registerEvent("creating", allow_article)
                blocked = LifecycleArticle({"title": "Blocked"})
                checks["save veto returns false"] = not await blocked.save()
                returned = await LifecycleArticle.create({"title": "Blocked"})
                checks["create can return unsaved model"] = (
                    returned.id is None and await LifecycleArticle.query().count() == 1
                )
                await (
                    DB.connection("orm_model_demo")
                    .table("lifecycle_articles")
                    .where("id", loaded.id)
                    .delete()
                )
                loaded.title = "Missing row"
                checks["missing update returns false"] = (
                    not await loaded.save() and loaded.isDirty("title")
                )
                checks["unsaved delete returns false"] = not await blocked.delete()
                final = LifecycleArticle({"title": "Remove me", "published": False})
                checks["persist then delete"] = (
                    await final.save()
                    and await final.delete()
                    and await LifecycleArticle.find(final.id) is None
                )
            finally:
                LifecycleArticle.flushEvents()
                await manager.disconnect("orm_model_demo")
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis orm:model-demo
```

Todas las líneas deben terminar en `OK` y el código de salida ser `0`. Las comprobaciones distinguen atributos pendientes (`getDirty`), snapshot persistido (`getOriginal`) y última escritura exitosa (`getChanges`). La actualización sin fila se provoca después de un borrado raw: devuelve `False` sin inventar una excepción de ausencia. `create()` devuelve la instancia vetada; comprueba el booleano de `save()` cuando necesites confirmar la persistencia. Este ejercicio ejecutable verifica SQLite; la referencia no promete un comportamiento idéntico de claves generadas en todos los drivers.

Las secciones siguientes son fragmentos de referencia que usan el mapeo `Article` separado. Se integran en un controlador, comando o servicio async existente; no pegues `await` a nivel de módulo ni asumas que crean su propio esquema.
