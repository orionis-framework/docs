---
title: "Variables y configuración tipada"
description: "Define y convierte los diez tipos de valores de entorno admitidos por Orionis desde archivos de configuración."
editUrl: true
lastUpdated: false
---

Los valores de `.env` son texto, pero `Env.get()` y `env()` pueden devolver valores Python. Resuelve los ajustes de la aplicación en `config/` y consúmelos mediante `app.config()` durante el runtime, como en el [ejemplo de reportes](/es/environment#reports-example). Es una política de configuración de la aplicación: la API de entorno también permite lecturas y cambios operativos durante el runtime. Cambiar un valor del proceso no reconstruye la configuración ni reconfigura servicios que ya capturaron sus ajustes.

Consume los ajustes existentes desde un [servicio o controlador](/es/environment#environment-service). Esta página explica cómo añadir campos tipados nuevos cuando la funcionalidad lo requiera; reutiliza una sección equivalente actual en lugar de duplicarla. Los archivos completos siguientes añaden una sección opcional de configuración, un comando de diagnóstico y pruebas; no requieren otra aplicación ni dependencias nuevas.

## Un ejemplo completo

Estas entradas opcionales en el `.env` de la aplicación existente utilizan los diez prefijos. Pertenecen a la sección independiente `report_types` y no reemplazan los ajustes `reports` de la introducción:

```dotenv
REPORT_TYPES_NAME="str:Weekly report"
REPORT_TYPES_LIMIT=int:100
REPORT_TYPES_TIMEOUT=float:2.5
REPORT_TYPES_ENABLED=bool:on
REPORT_TYPES_RECIPIENTS="list:['team@example.test', 'ops@example.test']"
REPORT_TYPES_OPTIONS="dict:{'retries': 3, 'notify': True}"
REPORT_TYPES_WINDOW="tuple:(8, 18)"
REPORT_TYPES_TAGS="set:{'daily', 'internal'}"
REPORT_TYPES_DIRECTORY=path:storage/reports
REPORT_TYPES_BANNER=base64:SGVsbG8=
```

Guarda este módulo completo como `config/report_types.py` en el directorio de configuración existente. También funciona con sus valores Python predeterminados cuando ninguna de las variables del ejemplo está definida:

```python
# ruff: noqa: FBT003
# Preserve positional values in the documented config and environment APIs.
"""Define the application's optional typed report settings."""

from dataclasses import dataclass, field

from orionis.environment import env


@dataclass(frozen=True, kw_only=True)
class ReportTypes:
    """Collect report settings while application configuration loads."""

    name: str = field(
        default_factory=lambda: env("REPORT_TYPES_NAME", "Weekly report"),
    )
    limit: int = field(
        default_factory=lambda: env("REPORT_TYPES_LIMIT", 100),
    )
    timeout: float = field(
        default_factory=lambda: env("REPORT_TYPES_TIMEOUT", 2.5),
    )
    enabled: bool = field(
        default_factory=lambda: env("REPORT_TYPES_ENABLED", False),
    )
    recipients: list[str] = field(
        default_factory=lambda: env("REPORT_TYPES_RECIPIENTS", []),
    )
    options: dict[str, object] = field(
        default_factory=lambda: env("REPORT_TYPES_OPTIONS", {}),
    )
    window: tuple[int, int] = field(
        default_factory=lambda: env("REPORT_TYPES_WINDOW", (8, 18)),
    )
    tags: set[str] = field(
        default_factory=lambda: env("REPORT_TYPES_TAGS", set()),
    )
    directory: str = field(
        default_factory=lambda: env("REPORT_TYPES_DIRECTORY", "storage/reports"),
    )
    banner: str | bytes = field(
        default_factory=lambda: env("REPORT_TYPES_BANNER", ""),
    )
```

Foundation descubre esta dataclass congelada sin argumentos y utiliza el nombre del archivo como nombre de sección. Cada fábrica lee el entorno actual cuando se construye esa instancia. Las anotaciones describen los valores esperados; esta sección propia de la aplicación no tiene un esquema integrado y la dataclass no valida los tipos de los elementos ni convierte entradas incompatibles. Añade validación explícita cuando un servicio necesite restricciones más estrictas, como en la clase `Reports` de la introducción.

El comando siguiente consume los ajustes resueltos `report_types.limit` y `report_types.enabled`. También comprueba valores aislados del conversor sin seleccionar, leer ni modificar un archivo dotenv.

Guarda este comando completo como `app/console/commands/environment_types_command.py` dentro de la ruta existente de descubrimiento de comandos. La CLI proporciona la aplicación y gestiona su ciclo de vida.

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Inspect selected application settings and pure caster conversions."""

from pathlib import Path

from orionis.console.base import BaseCommand
from orionis.environment.dynamic.caster import EnvironmentCaster
from orionis.environment.enums import EnvironmentValueType
from orionis.foundation.contracts.application import IApplication


def verify_caster_round_trips() -> int:
    """Check one serialization and parse cycle for each supported type.

    Returns
    -------
    int
        Number of checked type names.
    """
    samples: tuple[tuple[str, object, object], ...] = (
        ("str", "Weekly report", "Weekly report"),
        ("int", 100, 100),
        ("float", 2.5, 2.5),
        ("bool", True, True),
        ("list", ["daily", "weekly"], ["daily", "weekly"]),
        ("dict", {"retries": 3}, {"retries": 3}),
        ("tuple", (8, 18), (8, 18)),
        ("set", {"daily", "internal"}, {"daily", "internal"}),
        (
            "path",
            Path("storage") / "reports",
            (Path.cwd() / "storage" / "reports").as_posix(),
        ),
        ("base64", b"\xff\x00", b"\xff\x00"),
    )
    names = frozenset(hint for hint, _, _ in samples)
    assert names == EnvironmentCaster.supportedTypes()
    assert names == EnvironmentCaster.OPTIONS
    for hint, value, expected in samples:
        stored = EnvironmentCaster(value).to(hint)
        assert stored.startswith(f"{hint}:")
        assert EnvironmentCaster.parseTyped(stored) == expected
        assert EnvironmentCaster(stored).get() == expected
    assert EnvironmentCaster("yes").to(EnvironmentValueType.BOOL) == "bool:true"
    return len(samples)


class EnvironmentTypesCommand(BaseCommand):
    """Inspect application configuration and check isolated sample values."""

    signature: str = "docs:environment-types"
    description: str = "Check typed environment conversion examples."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Read selected settings and verify the converter's type catalog.

        Parameters
        ----------
        app : IApplication
            Application supplied by the native command runner.

        Returns
        -------
        int
            Zero after the sample conversions pass.
        """
        limit = app.config("report_types.limit")
        enabled = app.config("report_types.enabled")
        assert type(limit) is int
        assert type(enabled) is bool
        checked = verify_caster_round_trips()
        self.writeLine(f"limit={limit}; enabled={enabled}; caster types={checked}")
        return 0
```

Ejecuta desde la raíz de la aplicación:

```shell
uv run --no-sync orionis docs:environment-types
```

Sin las variables opcionales, los valores seleccionados son `limit=100; enabled=False`; deben pasar los diez ciclos aislados del conversor. Con las entradas dotenv anteriores, `enabled=True`. Si el descubrimiento de comandos o la configuración compilada están desactualizados, sigue el [flujo de compilación](/es/environment/compiled-configuration) de la aplicación existente.

Los resultados descritos en esta página son los de la lectura de entorno. Revisa la [serialización de la configuración compilada](/es/environment/compiled-configuration) antes de depender de la preservación de tipos como tuplas, conjuntos o bytes a través del almacenamiento JSON.

<a id="env-types"></a>
## Prefijos admitidos

Utiliza prefijos en minúsculas por coherencia. Las lecturas normalizan el prefijo anterior al primer signo de dos puntos: eliminan los espacios alrededor y lo convierten a minúsculas. Por tanto, `int:100`, `INT:100` e `int :100` producen `100`. Los nombres públicos deben cumplir `[A-Z][A-Z0-9_]*`.

| Prefijo | Tipo de resultado | Ejemplo del resultado |
|---|---|---|
| `str:` | `str` | `"Weekly report"` |
| `int:` | `int` | `100` |
| `float:` | `float` | `2.5` |
| `bool:` | `bool` | `True` |
| `list:` | `list` | `["team@example.test", "ops@example.test"]` |
| `dict:` | `dict` | `{"retries": 3, "notify": True}` |
| `tuple:` | `tuple` | `(8, 18)` |
| `set:` | `set` | `{"daily", "internal"}` |
| `path:` | `str` | `"storage/reports"` |
| `base64:` | `str` o `bytes` | `"Hello"` |

<a id="env-type-str"></a>
### `str:`: conservar texto

Úsalo para códigos, identificadores o textos que podrían interpretarse como otro tipo:

```dotenv
ACCOUNT_CODE=str:00125
DISPLAY_FLAG=str:false
EMPTY_LABEL=str:
```

Al leerlos desde `config/`, los resultados son `"00125"`, `"false"` y `""`. Las comillas de dotenv solo delimitan el valor: `ACCOUNT_CODE="123"` sigue convirtiéndose al entero `123`. El prefijo `str:` es el mecanismo para impedir esa conversión.

La conversión elimina espacios iniciales del contenido posterior al prefijo. No se debe utilizar para conservar esos espacios iniciales.

<a id="env-type-int"></a>
### `int:`: números enteros

Úsalo para puertos, cantidades o límites:

```dotenv
REPORT_TYPES_LIMIT=int:100
REPORT_TYPES_OFFSET=int:-5
```

Produce `100` y `-5`. Acepta espacios alrededor del número y los formatos que admite `int(texto)` con su base predeterminada. `int:many` y `int:2.5` lanzan `ValueError`; no se reemplazan por el valor predeterminado de la lectura.

<a id="env-type-float"></a>
### `float:`: números decimales

Úsalo para tiempos de espera o factores:

```dotenv
REPORT_TYPES_TIMEOUT=float:2.5
REPORT_TYPES_FACTOR=float:1e-3
```

Produce `2.5` y `0.001` mediante `float(texto)`. El separador decimal es `.`; `float:2,5` lanza `ValueError`.

```python
from orionis.environment import Env

value = Env.all().get("REPORT_RATE", 1.5)
print(float(value))
```

<a id="env-type-bool"></a>
### `bool:`: activadores booleanos

Úsalo para habilitar o deshabilitar opciones:

```dotenv
REPORT_TYPES_ENABLED=bool:on
REPORT_TYPES_NOTIFY=bool:disabled
```

`true`, `1`, `yes`, `on` y `enabled` producen `True`, sin distinguir mayúsculas y después de eliminar espacios. `false`, `0`, `no`, `off` y `disabled` producen `False`.

**Cualquier otra representación lanza `ValueError`.** Por ejemplo, `bool:treu` y un `bool:` vacío fallan en `Env.get()`, `env()`, `EnvironmentCaster.parseTyped()` y `EnvironmentCaster(...).get()`. El valor predeterminado de la consulta no oculta este fallo.

<a id="env-type-list"></a>
### `list:`: listas ordenadas

Úsalo para destinatarios, orígenes o valores que mantienen un orden:

```dotenv
REPORT_TYPES_RECIPIENTS="list:['team@example.test', 'ops@example.test']"
REPORT_TYPES_EMPTY_LIST=list:[]
```

Produce una lista con dos cadenas y una lista vacía. El contenido debe ser un literal Python de lista; `list:team,ops` no separa texto por comas. Tampoco convierte elementos automáticamente: `list:['1', 2]` conserva una cadena y un entero.

<a id="env-type-dict"></a>
### `dict:`: opciones con nombre

Úsalo para agrupar ajustes relacionados:

```dotenv
REPORT_TYPES_OPTIONS="dict:{'retries': 3, 'notify': True}"
```

Produce `{"retries": 3, "notify": True}`. La sintaxis interna es la de un literal Python seguro: utiliza `True`, `False` y `None` para esos valores. No es un analizador JSON; `dict:{"notify": true}` falla porque `true` no es un literal Python.

<a id="env-type-tuple"></a>
### `tuple:`: agrupaciones posicionales

Úsalo cuando los valores representan posiciones concretas, como una ventana horaria:

```dotenv
REPORT_TYPES_WINDOW="tuple:(8, 18)"
REPORT_TYPES_SINGLE_VALUE="tuple:('daily',)"
```

Produce `(8, 18)` y `("daily",)`. La coma es necesaria para una tupla de un elemento. `tuple:[8, 18]` es una lista y se rechaza; el prefijo no convierte una colección de otro tipo.

<a id="env-type-set"></a>
### `set:`: valores únicos

Úsalo para conjuntos donde interesa la pertenencia y no el orden:

```dotenv
REPORT_TYPES_TAGS="set:{'daily', 'internal', 'daily'}"
REPORT_TYPES_EMPTY_SET=set:set()
```

Produce `{"daily", "internal"}` y `set()`. Los duplicados desaparecen y no se garantiza un orden. `set:{}` no crea un conjunto vacío: `{}` es un diccionario y se rechaza. Los elementos deben poder formar parte de un conjunto Python.

<a id="env-type-path"></a>
### `path:`: rutas normalizadas

Úsalo para ajustes que contienen rutas de archivos o carpetas:

```dotenv
REPORT_TYPES_DIRECTORY=path:storage/reports
REPORT_TYPES_WINDOWS_DIRECTORY='path:storage\reports'
```

Ambas lecturas devuelven `"storage/reports"`. El resultado es una cadena con separadores POSIX; no es un objeto `Path`. Leer `path:` no crea la carpeta, no verifica que exista y no convierte una ruta relativa en absoluta.

La serialización explícita `EnvironmentCaster(valor).to("path")` expande `~` y antepone el directorio de trabajo cuando el valor es relativo. Esta diferencia entre lectura y serialización es relevante al preparar valores para `.env`.

<a id="env-type-base64"></a>
### `base64:`: contenido codificado

Úsalo cuando el formato del ajuste requiere contenido codificado en Base64:

```dotenv
REPORT_TYPES_BANNER=base64:SGVsbG8=
REPORT_TYPES_BINARY=base64:/w==
```

La primera lectura devuelve la cadena `"Hello"`; la segunda devuelve `b"\xff"`, porque el contenido decodificado no es texto UTF-8 válido. Un `base64:` vacío devuelve `""`. La decodificación es estricta: un contenido mal formado, incluidos espacios dentro de los datos codificados, lanza `ValueError`.

El componente decodifica el prefijo al leerlo. Base64 no cifra el contenido: no convierte un secreto en un valor protegido.

## Valores sin prefijo

La lectura analiza el texto presente en el proceso en este orden:

1. Una cadena del proceso exactamente vacía devuelve `None`. Una cadena formada solo por espacios sigue siendo texto si llega al proceso sin cambios; dotenv puede eliminar los espacios sin comillas antes de esta conversión.
2. `none`, `null`, `nan` y `nil`, sin distinguir mayúsculas y eliminando espacios, devuelven `None`.
3. `true` y `false`, también sin distinguir mayúsculas, devuelven booleanos.
4. Un prefijo reconocido se convierte según las reglas anteriores. En otro caso, se intenta interpretar un literal Python mediante `ast.literal_eval`: números, cadenas entrecomilladas y colecciones literales.
5. Si no es un literal válido, se conserva la cadena original.

```dotenv
AUTO_LIMIT=100
AUTO_ENABLED=true
AUTO_OPTIONS="{'notify': True, 'retries': 3}"
AUTO_URL=https://example.test/reports
AUTO_WORD=yes
```

Los resultados son `100`, `True`, un diccionario, la URL como cadena y `"yes"`. Sin `bool:`, palabras como `yes` y `off` no son activadores booleanos. Un prefijo desconocido, por ejemplo `json:{}`, no añade un tipo nuevo y normalmente permanece como texto.

Los literales se evalúan de forma segura; no se ejecutan expresiones ni llamadas arbitrarias. El componente no valida los tipos de cada elemento de las colecciones según la anotación de una dataclass. Dotenv elimina las comillas delimitadoras del archivo antes de la inferencia; conservar la sintaxis de una cadena entrecomillada en el valor real del proceso es distinto de simplemente entrecomillar una asignación en `.env`.

## Cuándo se aplica el valor predeterminado

Las firmas de lectura son:

```text
env(key: str, default: object | None = None) -> Any
Env.get(key: str, default: object | None = None) -> Any
```

Con estas entradas:

```dotenv
REPORT_TYPES_EMPTY=
REPORT_TYPES_NULL=null
REPORT_TYPES_EMPTY_TEXT=str:
REPORT_TYPES_ZERO=int:0
REPORT_TYPES_DISABLED=bool:false
```

| Lectura dentro de `config/` | Resultado |
|---|---|
| `env("REPORT_TYPES_MISSING", 100)` | `100`, si la clave no existe en el proceso. |
| `env("REPORT_TYPES_EMPTY", 100)` | `None`. |
| `env("REPORT_TYPES_NULL", 100)` | `None`. |
| `env("REPORT_TYPES_EMPTY_TEXT", "fallback")` | `""`. |
| `env("REPORT_TYPES_ZERO", 100)` | `0`. |
| `env("REPORT_TYPES_DISABLED", True)` | `False`. |
| `env("REPORT_TYPES_MISSING", "int:100")` | `"int:100"`, sin convertir el default. |

Una línea que contiene solo un nombre, sin `=`, figura con `None` en la instantánea de `Env.all()`, pero no publica un valor en el proceso. Si esa variable tampoco estaba en el sistema, `Env.get()` devuelve el default.

El default no actúa como validación ni corrige un prefijo inválido. Proporciona el valor Python que necesita la configuración, por ejemplo `100`, `False` o `[]`, en lugar de una cadena con prefijo.

```python
from orionis.environment import Env, env

print(Env.get("REPORT_LIMIT", 25), env("REPORT_LIMIT", 25))
```

## Conversión explícita en la configuración

`EnvironmentCaster` interpreta o serializa valores sin acceder a dotenv ni al entorno del proceso. Implementa el contrato `IEnvironmentCaster`, ubicado en `orionis.environment.contracts.caster`, que define `get()` y `to()`. Úsalo en la configuración cuando un ajuste necesite conversión explícita, o en comandos operativos y pruebas que preparen o examinen valores propios. Las lecturas habituales con `Env.get()` no requieren importarlo. El comando completo anterior demuestra los diez ciclos de serialización y lectura.

<a id="caster-construction"></a>
### Construcción

```text
EnvironmentCaster(raw: object) -> None
```

Acepta cualquier objeto. Para una cadena elimina los espacios iniciales, reconoce un prefijo admitido sin distinguir mayúsculas ni espacios alrededor y conserva su contenido para `get()`. Sin un prefijo reconocido conserva la cadena sin la inferencia de `Env.get()`: `EnvironmentCaster("100").get()` devuelve `"100"`. Los valores que no son cadenas permanecen sin cambios hasta solicitar una conversión.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

limit = EnvironmentCaster("int:25")
print(limit.get() + 5)  # 30
```

<a id="caster-options"></a>
<a id="caster-supported-types"></a>
### `OPTIONS` y `supportedTypes()`

`OPTIONS` y `supportedTypes() -> frozenset[str]` exponen los mismos diez nombres de tipo de la tabla anterior. `EnvironmentValueType` contiene los miembros `STR`, `INT`, `FLOAT`, `BOOL`, `LIST`, `DICT`, `TUPLE`, `SET`, `PATH` y `BASE64`, cuyos valores son esos nombres en minúsculas. La función `verify_caster_round_trips()` del comando comprueba `OPTIONS`, `supportedTypes()`, el enum y un ciclo de serialización y lectura por tipo.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

print(sorted(EnvironmentCaster.supportedTypes()))
```

<a id="caster-get"></a>
### `get() -> object`

Interpreta el tipo reconocido o devuelve el valor sin tipo. La lectura habitual del entorno ya valida los booleanos; no hace falta una ruta de validación separada. Tanto `EnvironmentCaster("bool:off").get()` como `EnvironmentCaster.parseTyped("bool:off")` devuelven `False`, mientras que `bool:unexpected` lanza `ValueError`.

`get()` conserva los errores de conversión como `ValueError` o `TypeError`, según el caso. La sintaxis inválida de colecciones se expone como `ValueError`. Un literal válido con una forma incompatible lanza `TypeError` para `list:` y `ValueError` para `dict:`, `tuple:` y `set:`. Se admiten contenidos de cadena vacíos: `EnvironmentCaster("str:").get()` devuelve `""`.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

print(EnvironmentCaster("bool:off").get())
```

<a id="caster-parse-typed"></a>
### `parseTyped(value_str: str) -> object`

Interpreta directamente una cadena con formato `tipo:contenido`. Normaliza el prefijo y utiliza una conversión rápida para `str`, `int`, `float` y `bool`; los demás tipos pasan por una instancia del conversor.

`EnvironmentCaster.parseTyped("int:100")` devuelve `100`; `EnvironmentCaster.parseTyped("dict:{'retries': 3}")` devuelve `{"retries": 3}`. Una cadena sin `:` lanza `ValueError`. Proporciona un prefijo admitido: un prefijo desconocido delega en el conversor y permanece como texto, sin añadir inferencia. Las representaciones booleanas se validan con la misma regla que en `Env.get()`.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

print(EnvironmentCaster.parseTyped("int:100"))
```

<a id="caster-to"></a>
### `to(type_hint: str | EnvironmentValueType) -> str`

Serializa el objeto a una cadena `tipo:contenido`. No guarda el resultado en `.env`; esa operación corresponde a [`Env.set()`](/es/environment/operations-and-reference). El comando completo utiliza `to()` y ambas rutas de lectura para cada tipo.

Por ejemplo, `EnvironmentCaster("12").to("int")` produce `"int:12"`, y `EnvironmentCaster("yes").to(EnvironmentValueType.BOOL)` produce `"bool:true"`.

| Tipo solicitado | Valor Python que puedes serializar | Comportamiento |
|---|---|---|
| `str` | Cadena. | Añade el prefijo; no convierte automáticamente otros objetos a texto. |
| `int` | Entero o valor convertible con `int()`. | Puede convertir texto numérico; la conversión de un decimal Python a entero puede perder su parte fraccionaria. |
| `float` | Decimal o valor convertible con `float()`. | Devuelve la representación decimal con prefijo. |
| `bool` | Booleano, palabra booleana admitida u otro objeto. | Valida las palabras; para otros objetos utiliza su valor de verdad Python. |
| `list`, `dict`, `tuple`, `set` | Una colección del tipo correspondiente. | Usa su representación literal; una cadena que contiene una colección no sustituye a la colección real. |
| `path` | Cadena o `Path`. | Normaliza separadores, expande `~` y convierte rutas relativas utilizando el directorio de trabajo. |
| `base64` | Cadena codificable como UTF-8 o `bytes` arbitrarios. | Conserva contenido que ya es Base64 válido; en otro caso lo codifica. |

`to()` acepta nombres exactos en minúsculas o un miembro del enum. `to("INT")`, un nombre desconocido, una colección incompatible u otro fallo de conversión lanza `ValueError`. Esto difiere de los tipos indicados mediante cadenas en `Env.set()`, que no distinguen mayúsculas.

La construcción consume un prefijo reconocido existente antes de serializar. Por tanto, `EnvironmentCaster("int:7").to("str")` produce `"str:7"`. Para conservar el token completo, utiliza un `str:` exterior: `EnvironmentCaster("str:int:7").to("str")` produce `"str:int:7"`.

Para Base64 se conserva una entrada codificada válida, aunque pretendieras usar texto literal. Por ejemplo, `"test"` es Base64 válido: `EnvironmentCaster("test").to("base64")` produce `"base64:test"`; decodificarlo no devuelve la palabra original. Si necesitas codificar texto literal, hazlo explícitamente con `base64.b64encode()`, como en la prueba siguiente. Se admiten bytes binarios arbitrarios como `b"\xff\x00"` sin conversión UTF-8.

```python
from orionis.environment.dynamic.caster import EnvironmentCaster

print(EnvironmentCaster(100).to("int"))
```

## Verifica los límites en la aplicación

Guarda el módulo completo siguiente como `tests/test_environment_types.py`. Importa la función auxiliar del comando anterior y utiliza el ejecutor nativo de `orionis.test.TestCase`. Las comprobaciones del conversor utilizan datos locales de ejemplo. La prueba de lecturas del proceso solo utiliza la clave propia `ORIONIS_DOC_TYPES_VALUE`: las mutaciones públicas llevan `only_os=True`, las asignaciones sin serializar prueban deliberadamente el analizador del proceso sin la normalización de espacios de dotenv, y `finally` restaura la cadena original exacta o su ausencia. No selecciona otro archivo dotenv, no reinicia el singleton compartido, no reescribe el `.env` de la aplicación ni reconstruye la configuración.

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Check environment read boundaries through the application's native runner."""

import base64
import os
from pathlib import Path

from app.console.commands.environment_types_command import verify_caster_round_trips
from orionis.environment import Env, env
from orionis.environment.dynamic.caster import EnvironmentCaster
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestEnvironmentTypes(TestCase):
    """Verify configuration access and conversions with owned sample data."""

    def testApplicationConfiguration(self, app: IApplication) -> None:
        """Read safe scalar settings from the running application's config.

        Parameters
        ----------
        app : IApplication
            Application injected by the native test runner.

        Returns
        -------
        None
            Assert the two selected scalar types.
        """
        self.assertIs(type(app.config("report_types.limit")), int)
        self.assertIs(type(app.config("report_types.enabled")), bool)

    def testCasterCatalog(self) -> None:
        """Round-trip all ten caster types using only local sample values.

        Returns
        -------
        None
            Assert the supported type count and conversion results.
        """
        self.assertEqual(verify_caster_round_trips(), 10)
        self.assertEqual(EnvironmentCaster("100").get(), "100")
        self.assertEqual(EnvironmentCaster("str:").get(), "")
        self.assertEqual(EnvironmentCaster.parseTyped("base64:"), "")
        self.assertEqual(EnvironmentCaster.parseTyped(" INT : 100"), 100)
        self.assertEqual(EnvironmentCaster("json:{}").get(), "json:{}")
        self.assertEqual(EnvironmentCaster("int:7").to("str"), "str:7")
        self.assertEqual(EnvironmentCaster("str:int:7").to("str"), "str:int:7")

    def testBooleanAndCollectionBoundaries(self) -> None:
        """Validate boolean spellings and exact collection shapes.

        Returns
        -------
        None
            Assert valid payloads and the concrete failure classes.
        """
        for expected, words in (
            (True, ("true", "1", "yes", "on", "enabled")),
            (False, ("false", "0", "no", "off", "disabled")),
        ):
            for word in words:
                entry = f"bool: {word.upper()} "
                self.assertIs(EnvironmentCaster.parseTyped(entry), expected)
                self.assertIs(EnvironmentCaster(entry).get(), expected)
        for entry in ("bool:treu", "bool:", "int:many", "float:2,5", "list:[1,"):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                EnvironmentCaster.parseTyped(entry)
        with self.assertRaises(TypeError):
            EnvironmentCaster.parseTyped("list:{'retries': 3}")
        for entry in ("dict:[]", "dict:{'notify': true}", "tuple:[8, 18]", "set:{}"):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                EnvironmentCaster.parseTyped(entry)
        self.assertEqual(EnvironmentCaster.parseTyped("list:['1', 2]"), ["1", 2])
        self.assertEqual(EnvironmentCaster.parseTyped("tuple:('daily',)"), ("daily",))
        self.assertEqual(EnvironmentCaster.parseTyped("set:set()"), set())
        for hint, value in (("INT", 1), ("dict", "{}"), ("str", 1), ("bool", "maybe")):
            with self.subTest(hint=hint), self.assertRaises(ValueError):
                EnvironmentCaster(value).to(hint)
        with self.assertRaises(ValueError):
            EnvironmentCaster.parseTyped("100")

    def testBase64AndPathBoundaries(self) -> None:
        """Check binary decoding, pre-encoded input and relative path behavior.

        Returns
        -------
        None
            Assert conversion results without reading or creating files.
        """
        self.assertEqual(EnvironmentCaster.parseTyped("base64:SGVsbG8="), "Hello")
        self.assertEqual(EnvironmentCaster.parseTyped("base64:/w=="), b"\xff")
        with self.assertRaises(ValueError):
            EnvironmentCaster.parseTyped("base64:not-base64!")
        self.assertEqual(EnvironmentCaster("test").to("base64"), "base64:test")
        encoded = base64.b64encode(b"test").decode("ascii")
        self.assertEqual(EnvironmentCaster.parseTyped(f"base64:{encoded}"), "test")
        self.assertEqual(
            EnvironmentCaster.parseTyped("path:storage/reports"), "storage/reports",
        )
        stored = EnvironmentCaster("~/orionis-doc-types").to("path")
        self.assertEqual(
            EnvironmentCaster.parseTyped(stored),
            (Path.home() / "orionis-doc-types").as_posix(),
        )

    def testProcessReadsAndDefaults(self) -> None:
        """Check inference and errors while restoring the exact owned process entry.

        Returns
        -------
        None
            Assert read behavior and restore the original raw process value.
        """
        key = "ORIONIS_DOC_TYPES_VALUE"
        previous = os.environ.get(key)
        default = object()
        try:
            Env.unset(key, only_os=True)
            self.assertIs(env(key, default), default)
            self.assertEqual(env(key, "int:100"), "int:100")
            Env.set(key, "007", "str", only_os=True)
            self.assertEqual(env(key), "007")
            samples: tuple[tuple[str, object], ...] = (
                ("", None),
                (" NuLl ", None),
                ("nan", None),
                ("nil", None),
                ("none", None),
                (" TRUE ", True),
                ("false", False),
                ("1", 1),
                ("100", 100),
                ("2.5", 2.5),
                ("yes", "yes"),
                ("off", "off"),
                (" ", " "),
                ("'007'", "007"),
                ("{'notify': True}", {"notify": True}),
                ("json:{}", "json:{}"),
                (" INT : 100", 100),
                ("str:", ""),
                ("str:  label ", "label "),
                ("str:int:7", "int:7"),
                ("int:0", 0),
                ("bool:false", False),
            )
            for raw, expected in samples:
                with self.subTest(raw=raw):
                    os.environ[key] = raw
                    self.assertEqual(Env.get(key, default), expected)
                    self.assertEqual(env(key, default), expected)
            for raw in ("bool:treu", "int:many", "base64:!"):
                os.environ[key] = raw
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    Env.get(key, default)
        finally:
            if previous is None:
                Env.unset(key, only_os=True)
            else:
                os.environ[key] = previous
```

```shell
uv run --no-sync orionis tests --start-dir tests/test_environment_types.py --no-panel
```

El ejecutor inicia la aplicación existente e inyecta `IApplication` en el método de prueba seleccionado. No hace falta construir manualmente la aplicación ni añadir un punto de entrada para el bucle de eventos.

## Continúa con la guía

Consulta la [referencia de operaciones](/es/environment/operations-and-reference) para escritura, recarga y validación de nombres. La [guía de compilación y persistencia](/es/environment/compiled-configuration) explica qué ocurre con estos valores cuando la aplicación utiliza configuración almacenada en JSON.
