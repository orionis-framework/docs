---
title: "DotDict"
description: "Acceso a diccionarios mediante atributos, operaciones heredadas, copias y serialización."
editUrl: true
lastUpdated: false
---

Utiliza este helper dentro de los servicios y handlers de tu **aplicación Orionis existente**. Conserva el entorno, la configuración y el runtime actuales. Las operaciones de referencia siguientes actúan sobre valores que tu aplicación ya posee; los comandos y las pruebas del final son diagnósticos opcionales.

En un servicio de reportes que ya recibe opciones dinámicas validadas, envuelve el mapping de esa operación con `DotDict(options)` y consulta sus registros anidados mediante atributos. Comprueba la pertenencia de la clave cuando debas distinguir ausencia de un `None` explícito, y usa corchetes para claves como `items` que coinciden con métodos. Este registro local no reconfigura el framework. Expórtalo deliberadamente en el límite de la API y consulta el [patrón de integración con el controlador existente](/es/utilities#utilities-controller) para invocar un servicio de dominio desde una acción.

Utiliza `DotDict` para datos dinámicos de diccionario con acceso por atributos; no valida ni convierte tipos escalares.

`DotDict` amplía el `dict` de Python con consulta, asignación y eliminación mediante atributos. Úsalo para registros dinámicos pequeños cuando sigas necesitando las operaciones de diccionario. Conserva los valores recibidos; no valida datos ni convierte tipos escalares.

## Importación y uso directo

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

settings = DotDict({"server": {"port": 8000}})
assert settings.server.port == 8000
settings.server.port = 9000
assert settings["server"]["port"] == 9000
```

## Inyección de dependencias

La clase no depende de servicios del framework. Constrúyela donde la operación reciba sus valores. El diagnóstico opcional pasa esa instancia poblada explícitamente a `app.build()`. Una anotación no selecciona datos de peticiones ni ajustes de configuración.

Utiliza la aplicación inyectada en el handler actual cuando una construcción explícita necesite `app.build()`, o entrega valores ordinarios directamente a la operación del servicio. Una anotación no hidrata entrada externa. El comando opcional del final ilustra una comprobación aislada del contenedor, no una integración obligatoria en producción.

<a id="dotdict-method-init"></a>

## Construcción: constructor heredado de `dict`

`DotDict()`, `DotDict(mapping, /, **kwargs)` y `DotDict(iterable, /, **kwargs)` crean un diccionario mutable. Los argumentos de palabra clave sobrescriben las claves repetidas del origen. La construcción no envuelve anticipadamente los diccionarios anidados ni los que están dentro de listas. Las entradas inválidas siguen a `dict`: por ejemplo, pares de clave/valor mal formados producen `ValueError` y claves no hashables producen `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict([("name", "old")], name="Orionis", config={"debug": True})
assert data["name"] == "Orionis"
assert type(data["config"]) is dict
assert DotDict() == {}
```

<a id="dotdict-method-getattr"></a>

## `__getattr__(self, key: str) -> object | None`

El acceso por atributo utiliza este método cuando la búsqueda normal de Python no encuentra el nombre. Devuelve `None` si falta la clave. Un valor de tipo exacto `dict` se convierte en `DotDict` y el reemplazo se guarda en el padre. Los demás valores, incluidas las subclases de diccionario y los diccionarios dentro de listas, permanecen sin cambios. Los métodos existentes, como `items`, tienen prioridad sobre las claves; accede a esas claves con corchetes. Como los atributos ausentes devuelven `None`, `hasattr(data, "missing")` es `True`; comprueba la pertenencia de la clave.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(config={"debug": True}, items="stored value")
assert data.config.debug is True
assert data["config"] is data.config
assert data.missing is None
assert hasattr(data, "missing") is True
assert "missing" not in data
assert callable(data.items)
assert data["items"] == "stored value"
```

<a id="dotdict-method-setattr"></a>

## `__setattr__(self, key: str, value: object) -> None`

`data.name = value` guarda una entrada del diccionario y el método devuelve `None`. Un `dict` exacto se envuelve una vez; los niveles internos se envuelven cuando se accede a ellos por atributo. La operación reemplaza una entrada existente. No crea un atributo de instancia independiente.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict()
data.config = {"nested": {"enabled": True}}
assert type(data["config"]) is DotDict
assert type(data["config"]["nested"]) is dict
data.name = "Orionis"
data.name = "Updated"
assert data["name"] == "Updated"
```

<a id="dotdict-method-delattr"></a>

## `__delattr__(self, key: str) -> None`

`del data.name` elimina la entrada correspondiente. El método devuelve `None` y produce `AttributeError` si la clave no existe, encadenando el `KeyError` original.

```python
# ruff: noqa: PT017, S101
# Check native exception chaining without adding a pytest dependency.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(name="Orionis")
del data.name
assert "name" not in data
try:
    del data.name
except AttributeError as error:
    assert isinstance(error.__cause__, KeyError)
```

<a id="dotdict-method-get"></a>

## `get(self, key: str, default: object | None = None) -> object | None`

Devuelve el valor almacenado o el predeterminado recibido. Una clave ausente devuelve ese valor sin modificarlo ni insertar nada, incluso si es un diccionario. Los valores existentes de tipo exacto `dict` se envuelven como `DotDict` y se guardan bajo su clave.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(config={"debug": True})
assert data.get("config").debug is True
assert data.get("absent") is None
assert "absent" not in data
fallback = data.get("created", {"port": 8000})
assert type(fallback) is dict
assert "created" not in data
assert fallback["port"] == 8000
```

<a id="dotdict-method-export"></a>

## `export(self) -> dict[str, Any]`

Devuelve un nuevo diccionario estándar y convierte recursivamente los valores que son diccionarios. No modifica el origen. Solo recorre valores de diccionario: listas, tuplas, objetos personalizados y su contenido conservan sus referencias. Las subclases de diccionario se normalizan. No hay caché de ciclos; un ciclo alcanzado a través de valores de diccionario produce `RecursionError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

rows = [DotDict(id=1)]
data = DotDict(config=DotDict(debug=True), rows=rows)
result = data.export()
assert type(result) is dict
assert type(result["config"]) is dict
assert result["rows"] is rows
assert type(result["rows"][0]) is DotDict
result["config"]["debug"] = False
assert data.config.debug is True
```

<a id="dotdict-method-copy"></a>

## `copy(self) -> DotDict`

Devuelve una copia profunda mediante `copy.deepcopy`: los valores mutables anidados, incluidas listas, son independientes del origen. Conserva referencias compartidas y ciclos dentro del grafo copiado. El resultado es `DotDict` y los mapas anidados se copian como valores `DotDict`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(config={"debug": True}, rows=[1])
result = data.copy()
assert type(result) is DotDict
assert type(result["config"]) is DotDict
result.config.debug = False
assert data.config.debug is True
result.rows.append(2)
assert data.rows == [1]
assert result.rows == [1, 2]
```

<a id="dotdict-method-clear"></a>

## Heredado: `clear(self) -> None`

Elimina todas las entradas y devuelve `None`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(a=1)
assert data.clear() is None
assert data == {}
```

<a id="dotdict-method-fromkeys"></a>

## Heredado: `fromkeys(iterable, value=None, /)`

El método de clase heredado devuelve un nuevo `DotDict` y asigna la misma referencia de `value` a todas las claves. Su valor predeterminado es `None`; no envuelve diccionarios. Las claves no hashables producen `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

shared = []
data = DotDict.fromkeys(["first", "second"], shared)
assert type(data) is DotDict
data["first"].append(1)
assert data["second"] == [1]
assert DotDict.fromkeys(["unset"])["unset"] is None
```

<a id="dotdict-method-items"></a>

## Heredado: `items(self)`

Devuelve una vista dinámica de pares `(clave, valor)` sin envolver valores anidados. No modifica el diccionario. Cambiar su tamaño durante la iteración puede producir `RuntimeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(a=1)
view = data.items()
data["b"] = 2
assert list(view) == [("a", 1), ("b", 2)]
```

<a id="dotdict-method-keys"></a>

## Heredado: `keys(self)`

Devuelve una vista dinámica de claves en orden de inserción, sin modificar el diccionario. Iterar mientras cambia su tamaño puede producir `RuntimeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(a=1)
view = data.keys()
data["b"] = 2
assert list(view) == ["a", "b"]
```

<a id="dotdict-method-values"></a>

## Heredado: `values(self)`

Devuelve una vista dinámica de los valores almacenados sin envolver diccionarios ni modificar el origen. Iterar mientras cambia su tamaño puede producir `RuntimeError`.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(config={"debug": True})
view = data.values()
assert type(next(iter(view))) is dict
data["count"] = 2
assert len(view) == 2
```

<a id="dotdict-method-pop"></a>

## Heredado: `pop(self, key, /, [default])`

Elimina y devuelve una entrada sin convertir su valor. Si la clave está ausente, devuelve el valor predeterminado indicado; si no se indicó ninguno, produce `KeyError`. No hay un valor predeterminado implícito de `None`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(config={"debug": True})
assert type(data.pop("config")) is dict
assert data.pop("missing", None) is None
try:
    data.pop("missing")
except KeyError:
    assert data == {}
```

<a id="dotdict-method-popitem"></a>

## Heredado: `popitem(self)`

Elimina y devuelve el par `(clave, valor)` insertado más recientemente. Produce `KeyError` si está vacío y no envuelve el valor devuelto.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(a=1, b=2)
assert data.popitem() == ("b", 2)
assert data == {"a": 1}
```

<a id="dotdict-method-setdefault"></a>

## Heredado: `setdefault(self, key, default=None, /)`

Devuelve un valor existente o inserta y devuelve `default` si la clave no existe. Ninguna ruta envuelve valores de diccionario. El valor predeterminado es `None`. Las claves no hashables producen `TypeError`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict()
fallback = {"debug": True}
assert data.setdefault("config", fallback) is fallback
assert type(data["config"]) is dict
assert data.setdefault("config", {"debug": False}) is fallback
assert data.setdefault("unset") is None
```

<a id="dotdict-method-update"></a>

## Heredado: `update(self, [mapping_or_iterable], /, **kwargs) -> None`

Añade o reemplaza entradas y devuelve `None`. Los argumentos de palabra clave tienen prioridad sobre el origen posicional. No envuelve diccionarios. Las entradas inválidas pueden producir `TypeError` o `ValueError`; las entradas procesadas antes del error pueden quedar guardadas.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(a=1)
assert data.update({"a": 2, "config": {"debug": True}}, a=3) is None
assert data["a"] == 3
assert type(data["config"]) is dict
```

<a id="dotdict-protocol-dictionary"></a>

## Protocolos de diccionario

Estas operaciones se heredan de `dict` y de sus protocolos de objeto, sin conversión específica de valores de DotDict. La tabla muestra sus puntos de entrada de Python. Los cambios de tamaño durante la iteración pueden producir `RuntimeError`; las operaciones por clave exigen claves hashables.

| Protocolo | Comportamiento |
| --- | --- |
| <a id="dotdict-method-getitem"></a>`__getitem__(self, key, /)` | `data[key]` devuelve el valor almacenado sin envolverlo; una clave ausente produce `KeyError`. |
| <a id="dotdict-method-setitem"></a>`__setitem__(self, key, value, /) -> None` | La asignación con corchetes guarda el valor sin envolver diccionarios. |
| <a id="dotdict-method-delitem"></a>`__delitem__(self, key, /) -> None` | La eliminación con corchetes modifica el diccionario; una clave ausente produce `KeyError`. |
| <a id="dotdict-method-iter"></a>`__iter__(self)` | La iteración produce claves en orden de inserción. |
| <a id="dotdict-method-reversed"></a>`__reversed__(self)` | `reversed(data)` produce claves en orden inverso al de inserción. |
| <a id="dotdict-method-len"></a>`__len__(self) -> int` | `len(data)` cuenta las entradas; un diccionario vacío es falso en un contexto booleano mediante este protocolo. |
| <a id="dotdict-method-contains"></a>`__contains__(self, key, /) -> bool` | La pertenencia comprueba claves; las claves no hashables producen `TypeError`. |
| <a id="dotdict-method-eq"></a>`__eq__(self, other, /)` | La igualdad compara el contenido, incluso con diccionarios estándar. |
| <a id="dotdict-method-ne"></a>`__ne__(self, other, /)` | La desigualdad sigue la comparación del contenido del diccionario. |
| <a id="dotdict-method-or"></a>`__or__(self, other, /)` | La unión con otro diccionario devuelve un `dict` estándar; prevalecen los valores de la derecha. |
| <a id="dotdict-method-ror"></a>`__ror__(self, other, /)` | La unión inversa también devuelve un `dict` estándar. |
| <a id="dotdict-method-ior"></a>`__ior__(self, other, /)` | La unión en sitio actualiza y devuelve el mismo `DotDict`, aceptando entradas como las de `update`. |
| <a id="dotdict-method-repr"></a>`__repr__(self) -> str` | `repr(data)` utiliza la representación de un diccionario. |
| <a id="dotdict-method-str"></a>`__str__(self) -> str` | `str(data)` también muestra el contenido del diccionario. |

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in the reference assertions.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import DotDict

data = DotDict(a=1, b=2)
data["config"] = {"debug": True}
assert type(data["config"]) is dict
assert data["a"] == 1
del data["config"]
assert list(data) == ["a", "b"]
assert list(reversed(data)) == ["b", "a"]
assert len(data) == 2
assert bool(data)
assert "a" in data
assert data == {"a": 1, "b": 2}
assert data != {"a": 9}
merged = data | {"b": 3}
assert type(merged) is dict
assert merged["b"] == 3
reverse_merged = {"b": 0} | data
assert type(reverse_merged) is dict
assert reverse_merged["b"] == 2
original = data
data |= [("c", 3)]
assert data is original
assert data.c == 3
assert repr(data) == "{'a': 1, 'b': 2, 'c': 3}"
assert str(data) == repr(data)
try:
    data["missing"]
except KeyError:
    pass
else:
    message = "Expected KeyError"
    raise AssertionError(message)
```

<a id="dotdict-method-hash"></a>

## `__hash__ = None`

`DotDict` es mutable y no es hashable. Llamar a `hash(data)` o usar una instancia como clave de diccionario produce `TypeError`.

```python
from orionis.support.types import DotDict

try:
    hash(DotDict(a=1))
except TypeError:
    pass
else:
    message = "Expected TypeError"
    raise AssertionError(message)
```

<a id="dotdict-protocol-copy-serialization"></a>

## Copia y serialización de Python

`copy.copy()` es superficial y comparte los contenidos anidados. La implementación de `__deepcopy__` copia recursivamente los contenidos compatibles y conserva referencias compartidas y ciclos. Pickle conserva el tipo `DotDict` para valores serializables. JSON admite el mapa, pero decodifica a diccionarios ordinarios, con sus restricciones habituales de valores y ciclos.

```python
# ruff: noqa: S101, S301
# Keep executable assertions in the documented reference checks.
# Deserialize only the value serialized by this same trusted reference check.
import copy
import json
import pickle
from orionis.support.types import DotDict

data = DotDict(rows=[1])
shallow = copy.copy(data)
deep = copy.deepcopy(data)
restored = pickle.loads(pickle.dumps(data))
assert type(shallow) is DotDict
assert shallow["rows"] is data["rows"]
assert type(deep) is DotDict
assert deep["rows"] is not data["rows"]
assert type(restored) is DotDict
assert restored == data
assert json.loads(json.dumps(data)) == {"rows": [1]}
```


## Opcional: comprobar un caso sintético con un comando

Si quieres una comprobación aislada, añade este módulo completo solo cuando su ruta esté libre y el descubrimiento de comandos existente incluya ese directorio. Usa datos sintéticos mediante el despacho normal del CLI; no es necesario instalarlo para utilizar el helper en un servicio.

```python title="app/console/commands/helper_dot_dict_command.py"
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
"""Inspect dynamic report options inside the existing application."""

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.support.types import DotDict


class DynamicReport:
    """Consume the explicitly supplied dynamic settings."""

    def __init__(self, values: DotDict) -> None:
        """Store the dynamic settings used for the report.

        Parameters
        ----------
        values : DotDict
            Settings populated by this operation.

        Returns
        -------
        None
            Keep the supplied mapping.
        """
        self.values = values


class DotDictReportCommand(BaseCommand):
    """Inspect lazy wrapping, missing values and independent copies."""

    signature: str = "docs:helper-dot-dict"
    description: str = "Check dynamic report options."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Build the report with explicit application data.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Return zero after the option checks.
        """
        values = DotDict(report={"name": "Weekly"}, tags=["internal"])
        report = await app.build(DynamicReport, values=values)
        assert report.values.report.name == "Weekly"
        assert report.values.missing is None
        copied = values.copy()
        copied.tags.append("copy-only")
        assert values.tags == ["internal"]
        self.writeLine(report.values.report.name)
        return 0
```

```shell
uv run orionis docs:helper-dot-dict
```

El comando verifica datos de demostración propios y termina con código `0`. Los fragmentos de la referencia son operaciones independientes sobre valores locales: no sustituyen configuración ni cargan datos de una petición o de la base de datos. La prueba completa al final permite comprobar el contrato desde el runner nativo.

## Comprobar el contrato en la aplicación

Si quieres una comprobación de regresión automatizada, añade este módulo opcional a las pruebas existentes de la aplicación. No necesita otro contenedor ni conexiones externas.

```python title="tests/utility_value_docs/test_dot_dict.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify the documented dot-dict rules through the existing application."""

from orionis.support.types import DotDict, MISSING
from orionis.test import TestCase


class TestDotDictHelper(TestCase):
    """Check ownership and boundary behavior of the helper."""

    def testDocumentedBehavior(self) -> None:
        """Check the helper's documented results and error cases.

        Returns
        -------
        None
            Complete the native assertions without external side effects.
        """
        values = DotDict(options={"enabled": True}, tags=["source"])
        self.assertTrue(values.options.enabled)
        self.assertIsNone(values.missing)
        self.assertNotIn("missing", values)
        copied = values.copy()
        copied.tags.append("copy")
        self.assertEqual(values.tags, ["source"])
        exported = values.export()
        self.assertIs(exported["tags"], values.tags)
        self.assertIs(values.get("absent", MISSING), MISSING)
```

```shell
uv run orionis tests --start-dir tests/utility_value_docs/test_dot_dict.py --no-panel --verbosity 1
```
