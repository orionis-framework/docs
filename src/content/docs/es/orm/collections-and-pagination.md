---
title: "Colecciones y paginación"
description: "Colecciones y paginación en Orionis Framework."
editUrl: true
lastUpdated: false
---

Después de [preparar la aplicación](/es/orm#orm-demo), copia el helper completo `app/services/orm_query_demo.py` de [Consultas con modelos](/es/orm/querying#de-la-consulta-al-modelo). Define `DemoRecord`, sus columnas SQL y cuatro filas iniciales en una conexión SQLite temporal separada. Cada comando crea datos nuevos y desconecta al finalizar. No necesitas ejecutar antes el comando de otro capítulo. El helper también limpia sus registros de eventos/scopes exclusivos de demostración.

<a id="collection-alias"></a>

<a id="paginator-python-protocol"></a>

`get()` devuelve `Collection`, compartida por todo el framework. `from orionis.orm import Collection, ModelCollection` expone dos nombres del **mismo tipo**. Sus operaciones trabajan sobre memoria: `collection.where(...)` no añade WHERE SQL, y `collection.count()` no ejecuta COUNT. Filtra y pagina en el builder antes de cargar una tabla grande.

<a id="ejemplo-desde-un-controlador"></a>

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Leer resultados de base de datos por lotes

Los constructores de consultas exponen `chunks(size: int = 1000) -> AsyncIterator[Collection]`. Consúmelo con `async for`; no apliques `await` al iterador. Funciona en consultas de modelos y en `DB.table(...)`:


El comando completo anterior lee lotes de modelos; un builder como `DB.connection("orm_query_demo").table("orm_query_demo_records").orderBy("id").chunks(500)` produce diccionarios. Cada lote sigue el `get()` de su builder. Solo los lotes de modelos añaden casts de modelo, scopes globales, eventos `retrieved` y carga anticipada; los lotes de tablas no.

- `size` debe ser un entero positivo, excluidos booleanos; un tamaño inválido produce `ValueError`.
- Define un orden explícito y determinista, preferiblemente terminado en una clave única. Sin orden, la iteración produce `InvalidQueryException`.
- Se respetan `limit()` y `offset()` existentes; el iterador clona la consulta y conserva su plan original.
- Utiliza paginación LIMIT/OFFSET, no un cursor del servidor. Las inserciones o eliminaciones simultáneas pueden desplazar filas; usa una transacción con el aislamiento adecuado cuando necesites una vista consistente.
- La consulta libera su cursor antes de entregar el lote. Una transacción del consumidor mantiene su conexión. Cierra el iterador con `contextlib.aclosing()` si terminas antes de agotarlo.

Guardar todos los lotes en una lista elimina la ventaja de memoria. Las relaciones pueden consumir memoria adicional al número de filas. `get()` sigue materializando su resultado, mientras que [`Collection.chunk()`](#collection-chunk) solo divide datos ya cargados en memoria.

```python
from orionis.support.facades import DB

rows = DB.connection("orm_query_demo").table("orm_query_demo_records")
async for batch in rows.orderBy("id").chunks(size=2):
    print([item["id"] for item in batch])
```

Para comparar con una consulta del modelo, lee dos filas directamente de una tabla de productos existente. La colección contiene filas sin convertir en modelos.

```python
from orionis.support.facades import DB

async def latest_rows():
    records = await DB.table("products").latest("id").limit(2).get()
    return records.all()
```

## Paginación de consultas


<a id="modelquerybuilder-paginate"></a>

### `paginate`

```text
async def paginate(self, page: int=1, per_page: int=_DEFAULT_PER_PAGE) -> Paginator
```

Terminal async con `page=1`, `per_page=15` (`_DEFAULT_PER_PAGE` en fuente): exige enteros positivos sin bool, o `InvalidQueryException`. Aplica OFFSET/LIMIT al builder, ejecuta COUNT y recuperación y devuelve `Paginator`. Dentro de transacción ejecuta ambas consultas secuencialmente en la conexión transaccional; fuera las ejecuta con gather usando conexiones del pool. No garantiza snapshot consistente entre ambas fuera de una transacción.


Ordena por una clave determinista, especialmente al cambiar de página. Paginación usa offset, no cursor/keyset. Una página posterior al final devuelve items vacíos y conserva el número solicitado. El COUNT y las filas pueden observar cambios concurrentes; para una vista consistente usa una transacción con el aislamiento adecuado de tu motor.

```python
page = await DemoRecord.orderBy("id").paginate(page=2, per_page=2)
print([row.id for row in page.items])  # [3, 4]
```

## API de Paginator

Los ejemplos de propiedades suponen `page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)`. `len(page)` devuelve cantidad de items actuales, no `total`; repr muestra page/perPage/total. No es un builder ni un objeto Response.


<a id="paginator---init--"></a>

### `__init__`

```text
def __init__(self, items: Collection, total: int, page: int, per_page: int) -> None
```

Envuelve `Collection` sin consultar SQL. `page` y `per_page` deben ser int positivos, excluyendo bool (`ValueError`). `total` se convierte a int y se limita a cero mínimo. No ajusta una página superior a lastPage.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
```

<a id="paginator-items"></a>

### `items`

```text
items: Collection
```

Propiedad de solo lectura: la misma Collection de la página; sus métodos mutadores sí pueden modificarla.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
items = page.items
print(items.all())  # [{"id": 1}]
```

<a id="paginator-total"></a>

### `total`

```text
total: int
```

Propiedad int: filas totales del recuento, no longitud de la página.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.total == 11
```

<a id="paginator-page"></a>

### `page`

```text
page: int
```

Propiedad int: página actual, empezando por 1.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.page == 1
```

<a id="paginator-perpage"></a>

### `perPage`

```text
perPage: int
```

Propiedad int: tamaño configurado, aunque la última página contenga menos filas.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.perPage == 10
```

<a id="paginator-lastpage"></a>

### `lastPage`

```text
lastPage: int
```

Propiedad int: ceil(total/perPage), al menos 1 incluso con total=0.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.lastPage == 2
```

<a id="paginator-hasnext"></a>

### `hasNext`

```text
hasNext: bool
```

Propiedad bool: page*perPage < total. No crea enlaces ni consulta otra página.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.hasNext is True
```

<a id="paginator-hasprevious"></a>

### `hasPrevious`

```text
hasPrevious: bool
```

Propiedad bool: page > 1, incluso si esa página actual está fuera de rango.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.hasPrevious is False
```

<a id="paginator-todict"></a>

### `toDict`

```text
def toDict(self) -> dict[str, Any]
```

Devuelve dict con items serializados y claves total, page, perPage, lastPage, hasNext, hasPrevious. No incluye URL ni cursor.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
assert page.toDict()["items"] == [{"id": 1}]
```

<a id="paginator-tojson"></a>

### `toJson`

```text
def toJson(self, **kwargs: Any) -> str
```

Serializa toDict con json.dumps y default=str salvo override en kwargs. Retorna texto JSON.

```python
from orionis.orm import Collection, Paginator

page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
text = page.toJson(indent=2, ensure_ascii=False)
```

## API completa de Collection utilizada por ORM

Todos los ejemplos son operaciones en memoria. Las expresiones de referencia siguientes usan valores ya cargados; no son archivos adicionales para ejecutar. Usa `DemoRecord` del helper para valores de modelos y `getRelation()` para relaciones cargadas. Los callbacks son síncronos: map/filter/each no esperan corutinas. Cada referencia inline comienza con su propia colección salvo que reutilice explícitamente `page` o `rows`; importa `Collection` y `Paginator` como en el comando completo.

Mutadores como `merge`, `push`, `forget`, `put`, `sort`, `reverse`, `reject`, `transform`, `each` y `random(count)` cambian la misma colección. Un `random(0)` explícito la vacía. Los modelos conservan su identidad; los cambios de colección no persisten SQL. Las colecciones nuevas comparten elementos.


<a id="collection---init--"></a>

### `__init__`

```text
def __init__(self, items: list[Any] | None=None) -> None
```

Construye una colección en memoria; `None` crea una lista vacía. Conserva por referencia las listas o diccionarios recibidos, incluso vacíos; copia los datos para aislarlos. `ModelCollection` es el mismo tipo, no una subclase de persistencia.

```python
from orionis.orm import Collection

values = Collection([1, 2, 3])
```

<a id="collection-take"></a>

### `take`

```text
def take(self, number: int) -> Collection
```

Colección nueva con los primeros `number` elementos; si es negativo toma desde el final y si es cero devuelve vacía. No consulta ni limita SQL.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).take(-2).all() == [2, 3]
```

<a id="collection-first"></a>

### `first`

```text
def first(self, callback: Callable | None=None) -> object
```

Primer elemento o `None`; con callback devuelve la primera coincidencia. Callback no callable produce `ValueError`; excepciones internas se propagan.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).first(lambda n: n > 1) == 2
```

<a id="collection-last"></a>

### `last`

```text
def last(self, callback: Callable | None=None) -> object
```

Último elemento/coincidencia o `None`. Con callback recorre los elementos en orden para recordar el último que cumple.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).last(lambda n: n < 3) == 2
```

<a id="collection-all"></a>

### `all`

```text
def all(self) -> list[Any]
```

Devuelve la lista subyacente, no una copia ni serialización. Si proviene de `pluck(..., key)`/`groupBy`, devuelve el mapping almacenado aunque la anotación indique list.

```python
from orionis.orm import Collection

raw = Collection([1, 2]).all()
assert raw == [1, 2]
```

<a id="collection-avg"></a>

### `avg`

```text
def avg(self, key: str | None=None) -> float
```

Promedio numérico en memoria, con clave opcional de dict/atributo; vacío o TypeError devuelve `0`. No es un agregado SQL y no carga columnas ausentes.

```python
from orionis.orm import Collection

assert Collection([{"score": 2}, {"score": 4}]).avg("score") == 3
```

<a id="collection-max"></a>

### `max`

```text
def max(self, key: str | None=None) -> object
```

Máximo en memoria, opcionalmente por clave; vacío o comparación incompatible devuelve `0`.

```python
from orionis.orm import Collection

assert Collection([2, 4]).max() == 4
```

<a id="collection-min"></a>

### `min`

```text
def min(self, key: str | None=None) -> object
```

Mínimo en memoria, opcionalmente por clave; vacío o comparación incompatible devuelve `0`.

```python
from orionis.orm import Collection

assert Collection([2, 4]).min() == 2
```

<a id="collection-chunk"></a>

### `chunk`

```text
def chunk(self, size: int) -> Collection
```

Nueva colección de subcolecciones de tamaño `size`; tamaño no positivo produce `ValueError`. Divide resultados ya cargados, no consulta por lotes SQL.

```python
from orionis.orm import Collection

chunks = Collection([1, 2, 3]).chunk(2)
assert chunks[0].all() == [1, 2]
```

<a id="collection-collapse"></a>

### `collapse`

```text
def collapse(self) -> Collection
```

Aplana un nivel de listas o colecciones; devuelve colección nueva. Entradas escalares no iterables pueden producir `TypeError`; para anidación profunda de listas/dicts usa `flatten`.

```python
from orionis.orm import Collection

assert Collection([[1, 2], [3]]).collapse().all() == [1, 2, 3]
```

<a id="collection-contains"></a>

### `contains`

```text
def contains(self, key: str | Callable, value: object=None) -> bool
```

Bool de pertenencia con valor directo, callback o clave/valor. `value=None` se interpreta como ausencia del segundo argumento; usa callback para buscar un atributo nulo.

```python
from orionis.orm import Collection

assert Collection([{"id": 2}]).contains("id", 2)
```

<a id="collection-count"></a>

### `count`

```text
def count(self) -> int
```

Número de elementos ya cargados. No ejecuta COUNT SQL.

```python
from orionis.orm import Collection

assert Collection([1, 2]).count() == 2
```

<a id="collection-diff"></a>

### `diff`

```text
def diff(self, items: list[Any] | ICollection) -> Collection
```

Nueva colección de elementos que no están en lista/colección comparada. Usa igualdad; soporta elementos no hashables mediante comparación secuencial.

```python
from orionis.orm import Collection

assert Collection([1, 2]).diff([2]).all() == [1]
```

<a id="collection-each"></a>

### `each`

```text
def each(self, callback: Callable) -> Collection
```

**Modifica** cada posición con el retorno truthy del callback y se detiene en el primer retorno falsy, sin sustituir esa posición. Retorna self. No es un iterador de efectos secundarios con callbacks que devuelven None.

```python
from orionis.orm import Collection

values = Collection([1, 2, 3])
assert values.each(lambda n: n * 2).all() == [2, 4, 6]
```

<a id="collection-every"></a>

### `every`

```text
def every(self, callback: Callable) -> bool
```

Bool indicando si todos cumplen callback; en vacía devuelve `True`. Callback inválido: `ValueError`.

```python
from orionis.orm import Collection

assert Collection([2, 4]).every(lambda n: n % 2 == 0)
```

<a id="collection-filter"></a>

### `filter`

```text
def filter(self, callback: Callable) -> Collection
```

Colección nueva con elementos cuyo callback sea truthy. Callback obligatorio; inválido produce `ValueError`.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).filter(lambda n: n > 1).all() == [2, 3]
```

<a id="collection-flatten"></a>

### `flatten`

```text
def flatten(self) -> Collection
```

Colección nueva: aplana recursivamente listas y valores de diccionarios. Tuplas/Collection internas se conservan como elementos, no se expanden por esta función.

```python
from orionis.orm import Collection

assert Collection([1, [2, {"x": 3}]]).flatten().all() == [1, 2, 3]
```

<a id="collection-forget"></a>

### `forget`

```text
def forget(self, *keys: int | str) -> Collection
```

Borra índices/claves en orden descendente y retorna self. Índices/claves inexistentes propagan `IndexError`/`KeyError`; una lista usa índices enteros.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).forget(0, 2).all() == [2]
```

<a id="collection-forpage"></a>

### `forPage`

```text
def forPage(self, page: int, number: int) -> Collection
```

Nueva colección por slice: normaliza `page` a al menos 1 y exige `number>0` (`ValueError`). No produce metadatos ni consulta filas adicionales.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).forPage(2, 2).all() == [3]
```

<a id="collection-get"></a>

### `get`

```text
def get(self, key: int | str, default: object=None) -> object
```

Lee índice/clave o default; si default es callable lo evalúa sin argumentos solo al faltar. Captura `IndexError`/`KeyError`, no un tipo de índice inválido.

```python
from orionis.orm import Collection

assert Collection([1]).get(7, lambda: "missing") == "missing"
```

<a id="collection-implode"></a>

### `implode`

```text
def implode(self, glue: str=',', key: str | None=None) -> str
```

Une representaciones str con `glue=","`; `key=None` usa elementos completos. Con objetos/dicts y clave extrae esa columna. Vacía devuelve `""`.

```python
from orionis.orm import Collection

assert Collection([{"name": "A"}, {"name": "B"}]).implode(" / ", "name") == "A / B"
```

<a id="collection-isempty"></a>

### `isEmpty`

```text
def isEmpty(self) -> bool
```

Bool basado en longitud; no consulta existencia SQL.

```python
from orionis.orm import Collection

assert Collection().isEmpty()
```

<a id="collection-map"></a>

### `map`

```text
def map(self, callback: Callable) -> Collection
```

Colección nueva con cada retorno del callback, incluyendo None y valores falsos; no modifica la lista original.

```python
from orionis.orm import Collection

assert Collection([1, 2]).map(lambda n: n * 3).all() == [3, 6]
```

<a id="collection-mapinto"></a>

### `mapInto`

```text
def mapInto(self, cls: type, method: str | None=None, **kwargs: object) -> Collection
```

Transforma mediante `cls(item, **kwargs)` o `cls.method`. `cls` debe ser un tipo. Los métodos ausentes o errores por elemento `TypeError`, `AttributeError` o `ValueError` producen `None`. No persiste modelos.

```python
from orionis.orm import Collection

assert Collection(["1", "bad"]).mapInto(int).all() == [1, None]
```

<a id="collection-merge"></a>

### `merge`

```text
def merge(self, items: list[Any] | ICollection) -> Collection
```

Agrega una lista o cualquier implementación de `ICollection` al mismo objeto y lo devuelve. No combina por clave primaria ni elimina duplicados. Los tipos no admitidos lanzan `TypeError`.

```python
from orionis.orm import Collection

assert Collection([1]).merge([1, 2]).all() == [1, 1, 2]
```

<a id="collection-pluck"></a>

### `pluck`

```text
def pluck(self, value: str, key: str | None=None) -> Collection
```

Extrae por ruta de dict/atributo; sin `key` devuelve lista omitiendo None. Con `key` devuelve Collection respaldada por dict, sobreescribe claves repetidas y conserva valores nulos. Para leer ese mapping usa `.all()`/`.get()`.

```python
from orionis.orm import Collection

assert Collection([{"id": 1, "name": "A"}]).pluck("name", "id").all() == {1: "A"}
```

<a id="collection-pop"></a>

### `pop`

```text
def pop(self) -> object
```

Extrae y elimina el último elemento; vacía devuelve None.

```python
from orionis.orm import Collection

values = Collection([1, 2])
assert values.pop() == 2
```

<a id="collection-prepend"></a>

### `prepend`

```text
def prepend(self, value: object) -> Collection
```

Inserta al principio del mismo objeto y retorna self.

```python
from orionis.orm import Collection

assert Collection([2]).prepend(1).all() == [1, 2]
```

<a id="collection-pull"></a>

### `pull`

```text
def pull(self, key: int | str) -> object
```

Devuelve y elimina el valor seleccionado. Los índices o claves ausentes devuelven `None`.

```python
from orionis.orm import Collection

values = Collection([1, 2])
assert values.pull(0) == 1
```

<a id="collection-push"></a>

### `push`

```text
def push(self, value: object) -> Collection
```

Añade al final del mismo objeto y retorna self. No guarda entidades.

```python
from orionis.orm import Collection

assert Collection([1]).push(2).all() == [1, 2]
```

<a id="collection-put"></a>

### `put`

```text
def put(self, key: int | str, value: object) -> Collection
```

Sustituye índice/clave del mismo objeto y retorna self. En lista no amplía un índice fuera de rango: produce IndexError.

```python
from orionis.orm import Collection

assert Collection([1]).put(0, 2).all() == [2]
```

<a id="collection-random"></a>

### `random`

```text
def random(self, count: int | None=None) -> object | Collection | None
```

Las colecciones vacías devuelven `None`. Omitir count o pasar `None` selecciona un elemento sin modificar. Un conteo explícito no negativo sustituye los elementos por una muestra y devuelve la misma colección; `0` la vacía. Conteos negativos o excesivos lanzan `ValueError`.

```python
from orionis.orm import Collection

sample = Collection([1, 2, 3]).random(2)
assert len(sample) == 2
```

<a id="collection-reduce"></a>

### `reduce`

```text
def reduce(self, callback: Callable, initial: object=0) -> object
```

Reduce con callback(acumulado, elemento) e initial=0. Devuelve valor escalar/objeto; errores del callback se propagan.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).reduce(lambda total, n: total + n, 0) == 6
```

<a id="collection-reject"></a>

### `reject`

```text
def reject(self, callback: Callable) -> Collection
```

Elimina del mismo objeto elementos cuyo callback es truthy y retorna self. A diferencia de filter, modifica la colección original.

```python
from orionis.orm import Collection

assert Collection([1, 2, 3]).reject(lambda n: n == 2).all() == [1, 3]
```

<a id="collection-reverse"></a>

### `reverse`

```text
def reverse(self) -> Collection
```

Invierte en el mismo objeto y retorna self.

```python
from orionis.orm import Collection

assert Collection([1, 2]).reverse().all() == [2, 1]
```

<a id="collection-serialize"></a>

### `serialize`

```text
def serialize(self) -> list[Any]
```

Devuelve lista de salidas de item.serialize(), o to_dict(), o el propio elemento. En modelos respeta hidden y appends; no incluye automáticamente relaciones. Para colecciones respaldadas por dict itera claves: usa all() para obtener el mapping.

```python
from orionis.orm import Collection

assert Collection([{"id": 1}]).serialize() == [{"id": 1}]
```

<a id="collection-shift"></a>

### `shift`

```text
def shift(self) -> object
```

Elimina y devuelve el índice cero mediante `pull()`. Una colección vacía devuelve `None`.

```python
from orionis.orm import Collection

values = Collection([1, 2])
assert values.shift() == 1
```

<a id="collection-sort"></a>

### `sort`

```text
def sort(self, key: str | None=None) -> Collection
```

Ordena ascendentemente el mismo objeto, por clave opcional o elementos completos. Retorna self; valores no comparables propagan TypeError. No hay argumento descending.

```python
from orionis.orm import Collection

assert Collection([3, 1, 2]).sort().all() == [1, 2, 3]
```

<a id="collection-sum"></a>

### `sum`

```text
def sum(self, key: str | None=None) -> float
```

Suma en memoria, opcionalmente por clave directa o callback. Un `TypeError` durante la suma devuelve `0`. Omite claves ausentes; una extracción vacía devuelve `0` sin volver a los elementos originales.

```python
from orionis.orm import Collection

assert Collection([{"points": 2}, {"points": 4}]).sum("points") == 6
```

<a id="collection-tojson"></a>

### `toJson`

```text
def toJson(self, **kwargs: object) -> str
```

json.dumps(serialize(), **kwargs); no añade default=str automáticamente. Pasa default=str para datetime/UUID o provee encoder; errores estándar se propagan.

```python
from orionis.orm import Collection

text = Collection([{"id": 1}]).toJson(ensure_ascii=False, default=str)
```

<a id="collection-groupby"></a>

### `groupBy`

```text
def groupBy(self, key: str) -> Collection
```

Ordena por clave y devuelve Collection respaldada por mapping valor→lista. No es GROUP BY SQL. Valores no comparables durante ordenación o no hashables como clave pueden producir TypeError; usa all() para consumir los grupos.

```python
from orionis.orm import Collection

groups = Collection([{"kind": "a", "id": 1}]).groupBy("kind").all()
assert groups["a"][0]["id"] == 1
```

<a id="collection-transform"></a>

### `transform`

```text
def transform(self, callback: Callable) -> Collection
```

Reemplaza todos los elementos por resultados del callback y retorna self, conservando también None. map crea otra colección; transform modifica esta.

```python
from orionis.orm import Collection

assert Collection([1, 2]).transform(lambda n: n + 1).all() == [2, 3]
```

<a id="collection-unique"></a>

### `unique`

```text
def unique(self, key: str | Callable | None=None) -> Collection
```

Con campo o selector callable, conserva el primer representante, incluidos valores seleccionados no hashables iguales. Sin clave, los elementos hashables usan un set sin garantía de orden. Una colección respaldada por dict con clave truthy retorna la misma instancia. Consulta la [semántica de valores únicos](/es/utilities/helpers/collection#collection-unique-performance).

```python
from orionis.orm import Collection

assert sorted(Collection([1, 1, 2]).unique().all()) == [1, 2]
```

<a id="collection-where"></a>

### `where`

```text
def where(self, key: str, *args: object) -> Collection
```

Filtro en memoria: (key,value) o (key,operator,value), operadores <, <=, ==, !=, >, >=. Sin valor produce ValueError; operadores no admitidos se omiten al capturar el error por elemento. No equivale al operador SQL "=". Comparaciones incompatibles intentan texto.

```python
from orionis.orm import Collection

assert Collection([{"id": 1}, {"id": 2}]).where("id", ">", 1).count() == 1
```

<a id="collection-wherein"></a>

### `whereIn`

```text
def whereIn(self, key: str, values: list[Any] | Collection) -> Collection
```

Colección nueva por pertenencia de clave en lista/Collection. Además de igualdad compara representación str, por lo que 1 puede coincidir con "1". No es comparación SQL estricta.

```python
from orionis.orm import Collection

assert Collection([{"id": 1}]).whereIn("id", ["1"]).count() == 1
```

<a id="collection-wherenotin"></a>

### `whereNotIn`

```text
def whereNotIn(self, key: str, values: list[Any] | Collection) -> Collection
```

Complemento de whereIn, incluyendo su comparación textual; devuelve colección nueva.

```python
from orionis.orm import Collection

assert Collection([{"id": 1}, {"id": 2}]).whereNotIn("id", [1]).count() == 1
```

<a id="collection-zip"></a>

### `zip`

```text
def zip(self, items: list[Any] | ICollection) -> Collection
```

Colección nueva de pares hasta la longitud menor. Solo lista/Collection, otro tipo produce TypeError.

```python
from orionis.orm import Collection

assert Collection([1, 2]).zip(["a"]).all() == [[1, "a"]]
```

<a id="collection-setappends"></a>

### `setAppends`

```text
def setAppends(self, appends: list[str]) -> Collection
```

Agrega nombres a la serialización de elementos sin modificar appends de la clase. Retorna self; en modelos usa getAttribute y respeta hidden. No calcula ni consulta relaciones.

```python
from orionis.orm import Collection
from app.services.orm_query_demo import DemoRecord

rows = Collection([DemoRecord({"title": "Guide"})]).setAppends(["title"])
assert rows.serialize()[0]["title"] == "Guide"
```

<a id="collection-addrelation"></a>

### `addRelation`

```text
def addRelation(self, relation_data: dict[str, Any]) -> Collection
```

Por cada elemento que tenga setRelation, guarda todos los pares del dict y retorna self. No ejecuta eager loading ni incorpora esas relaciones a toDict automáticamente.

```python
from orionis.orm import Collection
from app.services.orm_query_demo import DemoRecord

rows = Collection([DemoRecord({"title": "Guide"})])
rows.addRelation({"players": Collection()})
assert rows[0].relationLoaded("players")
```

<a id="collection-python-protocol"></a>

## Protocolo Python

Puedes iterar con `for`, usar `len`, comparar colecciones/listas, leer índices negativos y slices (`rows[:10]` crea Collection nueva), asignar con `rows[0] = value` y borrar con `del rows[0]`. Indexación/asignación/borrado propagan errores de la lista/dict subyacente. Las comparaciones de orden usan orden lexicográfico de elementos, no PK ni orden SQL. `hash(rows)` solo funciona cuando todos los elementos son hashables; no uses una colección mutable como clave que después vas a modificar.

`groupBy` y `pluck` indexado crean colecciones respaldadas por diccionario, incluido `{}` para resultados vacíos indexados. Iterar entrega claves. Lee el mapa mediante `all()` en vez de tratarlo como lista de modelos.

```python
from orionis.orm import Collection

numbers = Collection([1, 2, 3])
print(numbers[-1], numbers[:2].all())  # 3 [1, 2]
print(hash(numbers))
record = DemoRecord({"title": "Guide"})
record.setRelation("players", Collection())
print(record.getRelation("players").isEmpty())  # True
```

## Comando completo

**Comprobación CLI opcional.** El módulo verifica las operaciones descritas con sus propios datos de referencia. No necesitas ejecutarlo para usar tu modelo existente, ni reconstruir el esquema de la aplicación. Conserva el helper y sus reglas de propiedad únicamente si eliges esta comprobación exacta.

Este ejemplo CLI funciona sin rutas HTTP. En un controlador, espera la misma consulta ordenada con `paginate(...)` y devuelve `JSONResponse(page.toDict())`; valida página/tamaño e impón un máximo de aplicación antes de pasar datos de una petición. `Paginator` contiene datos y no es una respuesta HTTP.

Crea `app/console/commands/orm_page_demo_command.py`. Orionis descubre el comando y resuelve `IConnectionManager` desde el contenedor; no necesitas una ruta HTTP ni `asyncio.run`.

```python
"""Exercise collections, pagination and bounded SQLite batches."""

from contextlib import aclosing

from app.services.orm_query_demo import DemoRecord, record_fixture
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm import Collection, ModelCollection, Paginator
from orionis.orm.exceptions import InvalidQueryException

MINIMUM_SCORE = 4


class OrmPageDemoCommand(BaseCommand):
    """Run the collection and pagination demonstration."""

    signature: str = "orm:page-demo"
    description: str = "Demonstrate isolated pagination and batches"

    async def handle(self, manager: IConnectionManager) -> int:
        """Read pages and distinguish SQL work from collection operations.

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
            page = (
                await DemoRecord.select("id", "title")
                .orderBy("id")
                .paginate(
                    page=2,
                    per_page=3,
                )
            )
            self.writeLine(f"metadata={page.toDict()}")
            self.writeLine(f"length={len(page)}:total={page.total}")
            outside = await DemoRecord.orderBy("id").paginate(page=8, per_page=3)
            self.writeLine(
                f"outside={outside.page}:items={len(outside)}:last={outside.lastPage}",
            )
            query = DemoRecord.orderBy("id").offset(1).limit(3)
            batches = [
                [item.id for item in batch] async for batch in query.chunks(size=2)
            ]
            self.writeLine(f"batches={batches}")
            async with aclosing(DemoRecord.orderBy("id").chunks(size=2)) as iterator:
                first = await anext(iterator, None)
                self.writeLine(
                    f"first_batch={[item.id for item in first] if first else []}",
                )
            loaded = await DemoRecord.orderBy("id").get()
            filtered = loaded.filter(lambda item: item.score >= MINIMUM_SCORE)
            self.writeLine(
                f"loaded={len(loaded)}:filtered={filtered.pluck('id').all()}",
            )
            values = Collection([1, 2, 3])
            mapped = values.map(lambda value: value * 2)
            values.push(4)
            self.writeLine(f"original={values.all()}:mapped={mapped.all()}")
            self.writeLine(f"same_type={Collection is ModelCollection}")
            empty = Paginator(Collection(), total=0, page=1, per_page=3)
            self.writeLine(f"empty_last={empty.lastPage}")
            try:
                await DemoRecord.query().paginate(page=True, per_page=3)
            except InvalidQueryException:
                self.writeLine("invalid_page=InvalidQueryException")
            try:
                async for _batch in DemoRecord.orderBy("id").chunks(size=0):
                    pass
            except ValueError:
                self.writeLine("invalid_chunk=ValueError")
            try:
                async for _batch in DemoRecord.query().chunks(size=2):
                    pass
            except InvalidQueryException:
                self.writeLine("unordered_chunk=InvalidQueryException")
        return 0
```

```shell
uv run orionis orm:page-demo
```

Resultado esperado (sin las líneas de estado del CLI):

```text
metadata={'items': [{'id': 4, 'title': '100% Python'}], 'total': 4, 'page': 2, 'perPage': 3, 'lastPage': 2, 'hasNext': False, 'hasPrevious': True}
length=1:total=4
outside=8:items=0:last=2
batches=[[2, 3], [4]]
first_batch=[1, 2]
loaded=4:filtered=[2, 3]
original=[1, 2, 3, 4]:mapped=[2, 4, 6]
same_type=True
empty_last=1
invalid_page=InvalidQueryException
invalid_chunk=ValueError
unordered_chunk=InvalidQueryException
```

<a id="query-chunks"></a>
