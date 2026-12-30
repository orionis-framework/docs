---
title: "Constraints, metadatos y referencia"
description: "Referencia completa de restricciones y reglas nativas: parámetros, tipos admitidos, ejemplos y consideraciones verificadas."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


<a id="cómo-leer-los-ejemplos"></a>

Usa las declaraciones del catálogo en los schemas que tus controladores o servicios ya validan. El runner interactivo siguiente es una comprobación opcional para comparar un caso aceptado o rechazado; los tipos, reglas y requisitos de I/O no dependen de crear ese comando.

## Leer los ejemplos

Esta referencia cubre los **49 nombres públicos** exportados por `orionis.schemas.constraints`: **10 restricciones estructurales** y **39 reglas ejecutables**. Los grupos organizan el catálogo; no son módulos distintos de importación. Cada elemento incluye su declaración, valores aceptados y rechazados, opciones del constructor y código de fallo.

Comienza con la [aplicación actual y el entorno instalado](/es/validation#validation-demo). El siguiente runner no necesita modelo de usuario, base de datos ni servidor HTTP. `ActiveUrl` sigue utilizando el resolver del sistema; la IP numérica de loopback del ejemplo evita consultar un hostname remoto. Cuatro reglas de archivos requieren objetos multipart y `Unique` requiere una conexión SQL arrancada; esos ejercicios separados aparecen más adelante.

Usa el directorio de comandos configurado. Forma `app/console/commands/docs_try_constraint_command.py` en este orden:

1. Copia los imports siguientes.
2. Copia **un** bloque de schema del catálogo, comenzando por `GreaterThanSchema`.
3. Añade el runner siguiente, cambiando `TARGET_SCHEMA` por el nombre de la clase elegida.

```python
"""Check one selected schema using synthetic JSON input."""

from orionis.console.base import BaseCommand

import json
import sys

from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.validator import Schema as Validator
```

Añade esto después del schema elegido:

```python
TARGET_SCHEMA: type[Schema] = GreaterThanSchema


async def main(data: object) -> int:
    """Validate decoded JSON without exposing the submitted contents.

    Parameters
    ----------
    data : object
        JSON input read before entering the asynchronous validation loop.

    Returns
    -------
    int
        Return zero for accepted input or one for validation errors.
    """
    try:
        await Validator.validate(data, TARGET_SCHEMA)
    except ValidationException as error:
        sys.stdout.write(json.dumps(error.error(), ensure_ascii=False) + "\n")
        return 1
    sys.stdout.write("VALID\n")
    return 0


class DocsTryConstraintCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-constraint"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        try:
            payload = json.loads(self.ask("JSON> "))
        except json.JSONDecodeError:
            sys.stdout.write("Invalid JSON syntax.\n")
            return 2
        return await main(payload)
```

El runner lee el JSON sintético mediante el prompt nativo `self.ask()`. Sigue siendo un comando interactivo secuencial y no crea otro event loop ni un worker para la entrada.

Ejecútalo desde la raíz de la aplicación y pega un objeto JSON cuando lo solicite. Son ejemplos ficticios: no introduzcas contraseñas ni secretos reales.

```shell
uv run orionis docs:try-constraint
```

Con `GreaterThanSchema`, `{"value": 1}` imprime `VALID` y termina con `0`. Ejecútalo otra vez con `{"value": 0}`: imprime los errores agrupados con la regla `gt` y termina con `1`. Un JSON con sintaxis incorrecta termina con `2`. El runner no muestra los valores aceptados. Un validador no produce estados HTTP; el adaptador HTTP convierte la entrada rechazada en su respuesta correspondiente.

Los ejemplos son alternativas, no un archivo que deba contener todos los controladores o schemas. Conserva los campos hermanos del schema: por ejemplo, `minimum`, `maximum`, `password`, `start` y `end` son necesarios para sus respectivas comparaciones. El [capítulo HTTP](/es/validation/controllers-and-http) muestra inyección de entrada, validación de salida y respuestas API/WEB; [integraciones](/es/validation/integrations) explica los otros puntos de entrada.

Todos los constructores admiten **`message: str | None = None` como argumento por nombre**. Solo cambia el texto de fallo de esa condición. Las tablas omiten este argumento común; `—` significa que no hay otras opciones. Los parámetros sin valor predeterminado son obligatorios; `*` introduce argumentos por nombre. Los prefijos, sufijos, formatos, valores prohibidos y tipos MIME variádicos requieren al menos un valor.

Las anotaciones de tipo siguen siendo necesarias. Las restricciones estructurales se compilan para comprobar la conversión; las reglas ejecutables examinan los valores convertidos y no los transforman. Muchas reglas de texto ignoran valores que no son cadenas: declara `str` en lugar de asumir que `Email()` comprueba el tipo. Un campo nullable no omite automáticamente todas las reglas. Las declaraciones estructurales inválidas o incompatibles fallan al crear la clase; son errores de programación, no payloads rechazados.

### Ejecución asíncrona y schemas anidados

Las **39 reglas ejecutables** implementan `async def enforce(...)`: el validador siempre espera su evaluación, incluidas las comprobaciones locales sin I/O. No hay una variante síncrona de regla ni un método alternativo `enforceAsync`. Un [marcador `Coerce()` explícito](/es/validation/declaring-schemas#field-coercion) convierte los valores antes de comprobar el tipo y las restricciones estructurales; después se recorren las reglas en su orden de declaración, sin lanzar tareas concurrentes por campo. `ActiveUrl` espera la resolución de nombres, `Unique` espera la consulta de la conexión activa y las reglas que leen archivos delegan esa lectura a un hilo auxiliar.

Las reglas de un schema hijo también se aplican cuando el hijo está dentro de listas, valores de diccionarios, tuplas, sets o frozensets compatibles con la conversión, incluidas colecciones anidadas y opcionales. No necesitas validar manualmente cada elemento. Por ejemplo, si `ContactSchema.email` declara `Email()`, un campo `contacts: list[ContactSchema]` comprueba cada correo y conserva rutas de error como `contacts[0].email`. La [guía de errores](/es/validation/validation-and-errors) explica las rutas y la acumulación de fallos, incluso cuando otro elemento no se pudo convertir.

Una prueba unitaria puede llamar directamente al predicado. En un controlador el ejecutor de esquemas aporta el campo y la instancia.

```python
from orionis.schemas.constraints import Lowercase, Uppercase

sample = "Orionis"
print(await Lowercase().enforce("slug", sample.lower(), None))  # True
print(await Uppercase().enforce("code", sample.upper(), None))  # True
```

## Restricciones numéricas

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `GreaterThan` | `gt` | Número `int`/`float` estrictamente mayor que el límite; la igualdad falla. | `value: int \| float` | `value: Field[int, constraints.GreaterThan(0)]` |
| `GreaterThanOrEqual` | `ge` | Número `int`/`float` mayor o igual al límite. | `value: int \| float` | `value: Field[int, constraints.GreaterThanOrEqual(18)]` |
| `LessThan` | `lt` | Número `int`/`float` estrictamente menor que el límite; la igualdad falla. | `value: int \| float` | `value: Field[float, constraints.LessThan(100)]` |
| `LessThanOrEqual` | `le` | Número `int`/`float` menor o igual al límite. | `value: int \| float` | `value: Field[int, constraints.LessThanOrEqual(100)]` |
| `MultipleOf` | `multiple_of` | Número `int`/`float` divisible por `value`, que debe ser positivo. Para un campo `int`, usa un divisor entero. | `value: int \| float` | `value: Field[int, constraints.MultipleOf(5)]` |

Las cinco son restricciones estructurales para `int` y `float`; no son reglas de negocio aplicables a cualquier objeto. `Decimal` no admite estos metadatos numéricos. `MultipleOf` exige un divisor mayor que cero. Evita declarar límites incompatibles: no combines `GreaterThan` con `GreaterThanOrEqual`, ni `LessThan` con `LessThanOrEqual` en el mismo campo.

### GreaterThan

1 es mayor que 0; 0 falla por igualdad.

```python
class GreaterThanSchema(Schema):
    """Validate inputs for ``GreaterThan``."""

    value: Field[int, constraints.GreaterThan(0)]
```

Entrada aceptada:

```json
{"value": 1}
```

Entrada rechazada:

```json
{"value": 0}
```

### GreaterThanOrEqual

18 alcanza el mínimo; 17 queda por debajo.

```python
class GreaterThanOrEqualSchema(Schema):
    """Validate inputs for ``GreaterThanOrEqual``."""

    value: Field[int, constraints.GreaterThanOrEqual(18)]
```

Entrada aceptada:

```json
{"value": 18}
```

Entrada rechazada:

```json
{"value": 17}
```

### LessThan

99.5 está por debajo de 100; 100.0 falla por igualdad.

```python
class LessThanSchema(Schema):
    """Validate inputs for ``LessThan``."""

    value: Field[float, constraints.LessThan(100)]
```

Entrada aceptada:

```json
{"value": 99.5}
```

Entrada rechazada:

```json
{"value": 100.0}
```

### LessThanOrEqual

100 está permitido; 101 supera el máximo.

```python
class LessThanOrEqualSchema(Schema):
    """Validate inputs for ``LessThanOrEqual``."""

    value: Field[int, constraints.LessThanOrEqual(100)]
```

Entrada aceptada:

```json
{"value": 100}
```

Entrada rechazada:

```json
{"value": 101}
```

### MultipleOf

15 es múltiplo de 5; 12 no lo es.

```python
class MultipleOfSchema(Schema):
    """Validate inputs for ``MultipleOf``."""

    value: Field[int, constraints.MultipleOf(5)]
```

Entrada aceptada:

```json
{"value": 15}
```

Entrada rechazada:

```json
{"value": 12}
```


## Longitud y patrones

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `MinLength` | `min_length` | Longitud mínima inclusiva de `str`, `bytes` o colección; menos caracteres, bytes o elementos falla. | `value: int` | `value: Field[str, constraints.MinLength(1)]` |
| `MaxLength` | `max_length` | Longitud máxima inclusiva de `str`, `bytes` o colección; superar el límite falla. | `value: int` | `value: Field[list[str], constraints.MaxLength(10)]` |
| `Pattern` | `pattern` | Busca una coincidencia de la expresión regular en un `str`; no exige abarcar todo el texto. | `regex: str` | `value: Field[str, constraints.Pattern(rr"\A[A-Z]{3}\Z")]` |

Son restricciones estructurales. `MinLength` y `MaxLength` aceptan valores no negativos y se aplican a `str`, `bytes`, listas, tuplas de longitud variable (`tuple[str, ...]`), conjuntos, conjuntos inmutables y diccionarios. No se admiten sobre tuplas de longitud fija como `tuple[str, str]`. En un diccionario cuentan entradas; no validan por sí solas los valores interiores. `Pattern` opera sólo sobre `str`: usa anclas estrictas como `\A...\Z` cuando necesites cubrir todo el texto. El ancla `$` de Python por sí sola también puede coincidir antes de un salto de línea final.

Cada tipo de metadato estructural puede aparecer una sola vez por campo. Un mínimo superior al máximo o un patrón incompatible con el tipo genera un error de definición/configuración, no un fallo normal del valor recibido.

### MinLength

Tres caracteres cumplen el mínimo de dos; uno no.

```python
class MinLengthSchema(Schema):
    """Validate inputs for ``MinLength``."""

    value: Field[str, constraints.MinLength(2)]
```

Entrada aceptada:

```json
{"value": "Ada"}
```

Entrada rechazada:

```json
{"value": "A"}
```

### MaxLength

Dos elementos cumplen el máximo; tres lo superan.

```python
class MaxLengthSchema(Schema):
    """Validate inputs for ``MaxLength``."""

    value: Field[list[str], constraints.MaxLength(2)]
```

Entrada aceptada:

```json
{"value": ["api", "web"]}
```

Entrada rechazada:

```json
{"value": ["api", "web", "console"]}
```

### Pattern

Las anclas exigen tres letras mayúsculas; el dígito de AB1 falla.

```python
class PatternSchema(Schema):
    """Validate inputs for ``Pattern``."""

    value: Field[str, constraints.Pattern(r"\A[A-Z]{3}\Z")]
```

Entrada aceptada:

```json
{"value": "ABC"}
```

Entrada rechazada:

```json
{"value": "AB1"}
```


## Contenido de texto

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `Alpha` | `alpha` | `str` no vacío formado por letras Unicode y marcas combinantes. Con `ascii_only=True`, sólo letras ASCII. | `*, ascii_only: bool = False` | `value: Field[str, constraints.Alpha(ascii_only=True)]` |
| `Ascii` | `ascii` | `str` cuyos caracteres son ASCII de 7 bits; permite la cadena vacía. | — | `value: Field[str, constraints.Ascii()]` |
| `Lowercase` | `lowercase` | `str` igual a `value.lower()`. Permite números, signos y texto vacío; no transforma el valor. | — | `value: Field[str, constraints.Lowercase()]` |
| `Uppercase` | `uppercase` | `str` igual a `value.upper()`. Permite caracteres sin mayúscula/minúscula y texto vacío; no transforma. | — | `value: Field[str, constraints.Uppercase()]` |
| `StartsWith` | `starts_with` | `str` que comienza por al menos uno de los prefijos; la comparación distingue mayúsculas. | `*prefixes: str` | `value: Field[str, constraints.StartsWith("orionis-", "app-")]` |
| `EndsWith` | `ends_with` | `str` que termina en al menos uno de los sufijos; la comparación distingue mayúsculas. | `*suffixes: str` | `value: Field[str, constraints.EndsWith(".json", ".txt")]` |
| `DoesntStartWith` | `doesnt_start_with` | `str` que no comienza por ninguno de los prefijos prohibidos. | `*prefixes: str` | `value: Field[str, constraints.DoesntStartWith("admin-", "root-")]` |
| `DoesntEndWith` | `doesnt_end_with` | `str` que no termina en ninguno de los sufijos prohibidos. | `*suffixes: str` | `value: Field[str, constraints.DoesntEndWith(".exe", ".bat")]` |
| `Encoding` | `encoding` | `str` que puede codificarse con el codec indicado; en archivos, bytes que pueden decodificarse con él. No convierte el contenido. | `encoding: str = "utf-8"` | `value: Field[str, constraints.Encoding("ascii")]` |

Los prefijos y sufijos son literales; no son expresiones regulares. Las variantes negativas también distinguen mayúsculas. Un prefijo o sufijo vacío tiene la semántica de `str.startswith()`/`str.endswith()` de Python.

`Encoding()` usa `utf-8` por defecto y rechaza un nombre de codec desconocido al construir la regla. Para texto comprueba si es representable en ese codec, no cuál fue su codificación original. Para un objeto de archivo intenta decodificar los bytes que devuelve `read()`. Los valores no textuales que no son objetos de archivo no añaden errores. Un objeto de archivo cuyo contenido no se puede leer falla; combínala con `File()` cuando debas exigir un upload no vacío.

### Alpha

Con ascii_only=True, Ada pasa y José falla por é.

```python
class AlphaSchema(Schema):
    """Validate inputs for ``Alpha``."""

    value: Field[str, constraints.Alpha(ascii_only=True)]
```

Entrada aceptada:

```json
{"value": "Ada"}
```

Entrada rechazada:

```json
{"value": "José"}
```

### Ascii

Orionis sólo contiene ASCII; café incluye é.

```python
class AsciiSchema(Schema):
    """Validate inputs for ``Ascii``."""

    value: Field[str, constraints.Ascii()]
```

Entrada aceptada:

```json
{"value": "Orionis"}
```

Entrada rechazada:

```json
{"value": "café"}
```

### Lowercase

La variante en minúsculas pasa; la O mayúscula falla.

```python
class LowercaseSchema(Schema):
    """Validate inputs for ``Lowercase``."""

    value: Field[str, constraints.Lowercase()]
```

Entrada aceptada:

```json
{"value": "orionis-1"}
```

Entrada rechazada:

```json
{"value": "Orionis-1"}
```

### Uppercase

La variante en mayúsculas pasa; las letras minúsculas fallan.

```python
class UppercaseSchema(Schema):
    """Validate inputs for ``Uppercase``."""

    value: Field[str, constraints.Uppercase()]
```

Entrada aceptada:

```json
{"value": "ORIONIS-1"}
```

Entrada rechazada:

```json
{"value": "Orionis-1"}
```

### StartsWith

app-blog comienza con uno de los prefijos; blog-app no.

```python
class StartsWithSchema(Schema):
    """Validate inputs for ``StartsWith``."""

    value: Field[str, constraints.StartsWith("orionis-", "app-")]
```

Entrada aceptada:

```json
{"value": "app-blog"}
```

Entrada rechazada:

```json
{"value": "blog-app"}
```

### EndsWith

La extensión .json pasa; .yaml no está en los sufijos permitidos.

```python
class EndsWithSchema(Schema):
    """Validate inputs for ``EndsWith``."""

    value: Field[str, constraints.EndsWith(".json", ".txt")]
```

Entrada aceptada:

```json
{"value": "settings.json"}
```

Entrada rechazada:

```json
{"value": "settings.yaml"}
```

### DoesntStartWith

user-report pasa; admin-report utiliza un prefijo prohibido.

```python
class DoesntStartWithSchema(Schema):
    """Validate inputs for ``DoesntStartWith``."""

    value: Field[str, constraints.DoesntStartWith("admin-", "root-")]
```

Entrada aceptada:

```json
{"value": "user-report"}
```

Entrada rechazada:

```json
{"value": "admin-report"}
```

### DoesntEndWith

report.pdf pasa; run.exe utiliza un sufijo prohibido.

```python
class DoesntEndWithSchema(Schema):
    """Validate inputs for ``DoesntEndWith``."""

    value: Field[str, constraints.DoesntEndWith(".exe", ".bat")]
```

Entrada aceptada:

```json
{"value": "report.pdf"}
```

Entrada rechazada:

```json
{"value": "run.exe"}
```

### Encoding

cafe se representa en ASCII; café no. La regla no elimina acentos.

```python
class EncodingSchema(Schema):
    """Validate inputs for ``Encoding``."""

    value: Field[str, constraints.Encoding("ascii")]
```

Entrada aceptada:

```json
{"value": "cafe"}
```

Entrada rechazada:

```json
{"value": "café"}
```


## Formatos e identificadores

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `Email` | `email` | `str` con formato local de correo ASCII, dominio con punto, hasta 254 caracteres y parte local de hasta 64. No consulta DNS. | — | `value: Field[str, constraints.Email()]` |
| `ActiveUrl` | `active_url` | `str` del que se pueda extraer un host y resolverlo mediante el resolver del sistema. Falla sin host o si la resolución falla. | — | `value: Field[str, constraints.ActiveUrl()]` |
| `IpAddress` | `ip` | `str` con una dirección de la familia seleccionada. Por defecto exige IPv4; `6` exige IPv6 y `None` permite ambas. | `version: int \| None = 4` | `value: Field[str, constraints.IpAddress(version=None)]` |
| `MacAddress` | `mac_address` | `str` con seis pares hexadecimales separados por `:` o `-`, o tres grupos de cuatro separados por puntos. | — | `value: Field[str, constraints.MacAddress()]` |
| `Json` | `json` | `str` que contiene JSON sintácticamente válido, incluidos escalares. No convierte el texto en un objeto. | — | `value: Field[str, constraints.Json()]` |
| `Uuid` | `uuid` | `str` hexadecimal con guiones en formato `8-4-4-4-12`. Si se especifica versión, comprueba además su dígito y los bits de variante. | `version: int \| None = None` | `value: Field[str, constraints.Uuid(version=4)]` |
| `Ulid` | `ulid` | `str` de 26 caracteres del alfabeto Crockford, sin distinguir mayúsculas, cuyo primer carácter es como máximo `7`. | — | `value: Field[str, constraints.Ulid()]` |

`Email` comprueba una forma concreta de correo: no admite nombres para mostrar, partes locales entre comillas ni un dominio sin punto. No verifica que exista la cuenta ni que el servidor reciba correo.

`ActiveUrl` consulta la resolución del host; no realiza una petición HTTP, no exige un esquema HTTP/HTTPS y no comprueba que la aplicación remota responda. Su resultado depende del resolver y de la conectividad. La validación previa a la inyección utiliza su implementación asíncrona, que espera la resolución mediante el event loop.

`IpAddress` sólo acepta `version=4`, `6` o `None`. `Uuid` sólo permite seleccionar `1`, `3`, `4`, `5`, `6`, `7`, `8` o `None`. Con `Uuid()` sin versión se comprueba el formato hexadecimal con guiones, sin exigir bits concretos de versión o variante. `Json`, `Uuid` y `Ulid` conservan un `str`; usa el tipo Python correspondiente cuando necesites una representación distinta.

`Email`, `MacAddress`, `Uuid` e `Integer` exigen una coincidencia completa y rechazan un salto de línea final. No eliminan espacios ni normalizan el valor aceptado.

### Email

El dominio con punto pasa; el dominio sin punto falla.

```python
class EmailSchema(Schema):
    """Validate inputs for ``Email``."""

    value: Field[str, constraints.Email()]
```

Entrada aceptada:

```json
{"value": "ada@example.com"}
```

Entrada rechazada:

```json
{"value": "ada@localhost"}
```

### ActiveUrl

El resolver acepta la IP numérica de loopback sin que exista un servidor web escuchando. El valor rechazado no tiene host. La regla no hace una petición HTTP, limita los esquemas, comprueba TLS ni protege un cliente de salida contra SSRF.

```python
class ActiveUrlSchema(Schema):
    """Validate inputs for ``ActiveUrl``."""

    value: Field[str, constraints.ActiveUrl()]
```

Entrada aceptada:

```json
{"value": "https://127.0.0.1/"}
```

Entrada rechazada:

```json
{"value": "not-a-url"}
```

### IpAddress

version=None permite IPv6; la segunda dirección no es una IP válida.

```python
class IpAddressSchema(Schema):
    """Validate inputs for ``IpAddress``."""

    value: Field[str, constraints.IpAddress(version=None)]
```

Entrada aceptada:

```json
{"value": "2001:db8::1"}
```

Entrada rechazada:

```json
{"value": "999.1.1.1"}
```

### MacAddress

Los seis pares hexadecimales pasan; ZZ no es hexadecimal.

```python
class MacAddressSchema(Schema):
    """Validate inputs for ``MacAddress``."""

    value: Field[str, constraints.MacAddress()]
```

Entrada aceptada:

```json
{"value": "00:1A:2B:3C:4D:5E"}
```

Entrada rechazada:

```json
{"value": "00:1A:2B:3C:4D:ZZ"}
```

### Json

El primer texto contiene JSON válido; al segundo le falta un valor.

```python
class JsonSchema(Schema):
    """Validate inputs for ``Json``."""

    value: Field[str, constraints.Json()]
```

Entrada aceptada:

```json
{"value": "{\"active\": true}"}
```

Entrada rechazada:

```json
{"value": "{\"active\": }"}
```

### Uuid

El primero declara versión 4; el segundo declara versión 1.

```python
class UuidSchema(Schema):
    """Validate inputs for ``Uuid``."""

    value: Field[str, constraints.Uuid(version=4)]
```

Entrada aceptada:

```json
{"value": "550e8400-e29b-41d4-a716-446655440000"}
```

Entrada rechazada:

```json
{"value": "550e8400-e29b-11d4-a716-446655440000"}
```

### Ulid

El primero cabe en el rango; el segundo comienza con 8 y lo excede.

```python
class UlidSchema(Schema):
    """Validate inputs for ``Ulid``."""

    value: Field[str, constraints.Ulid()]
```

Entrada aceptada:

```json
{"value": "01ARZ3NDEKTSV4RRFFQ69G5FAV"}
```

Entrada rechazada:

```json
{"value": "81ARZ3NDEKTSV4RRFFQ69G5FAV"}
```


## Representaciones numéricas

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `Integer` | `integer` | Acepta `int` salvo `bool`, `float` sin fracción o `str` de dígitos con signo opcional. No convierte el valor. | — | `value: Field[str, constraints.Integer()]` |
| `DecimalPlaces` | `decimal` | `int`, `float`, `str` o `Decimal` finito con entre `minimum` y `maximum` decimales. Rechaza `bool` y texto no numérico. | `minimum: int, maximum: int \| None = None` | `value: Field[str, constraints.DecimalPlaces(2)]` |
| `MaxDigits` | `max_digits` | Magnitud de un `int` o `str` de dígitos decimales con signo opcional y hasta `maximum` dígitos. Rechaza `bool`, `float` y texto no numérico. | `maximum: int` | `value: Field[int, constraints.MaxDigits(6)]` |

`Integer()` es una comprobación de representación, no una conversión a `int`. Si declaras `str`, `"+12"` continúa siendo texto después de validar.

`DecimalPlaces(minimum, maximum=None)` exige exactamente `minimum` decimales cuando se omite `maximum`. Los límites deben ser no negativos y estar ordenados. Cuenta a partir de `Decimal(str(value))`: un texto como `"12.50"` conserva dos decimales; un `float` puede haber perdido ceros finales antes de llegar a la regla. Los valores infinitos y `NaN` fallan. Para usar el tipo `Decimal`, impórtalo desde `decimal`.

`MaxDigits` exige `maximum >= 1`. El texto debe contener dígitos decimales después de un `+` o `-` inicial opcional; fallan el texto no numérico, los signos mal colocados y un signo solo. Los ceros iniciales cuentan para el límite de una cadena. En enteros se utiliza su magnitud sin signo. La declaración siguiente comprueba tanto la representación de dígitos como su longitud:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class ReferenceSchema(Schema):
    """Validate inputs for ``Reference``."""

    reference: Field[str, constraints.MaxDigits(6)]
```

```python
from math import isfinite

value = float("nan")
print(isfinite(value))  # False
```

### Integer

El entero con signo pasa y sigue siendo str; el texto decimal falla.

```python
class IntegerSchema(Schema):
    """Validate inputs for ``Integer``."""

    value: Field[str, constraints.Integer()]
```

Entrada aceptada:

```json
{"value": "+12"}
```

Entrada rechazada:

```json
{"value": "12.5"}
```

### DecimalPlaces

Al omitir maximum, se exigen exactamente dos decimales.

```python
class DecimalPlacesSchema(Schema):
    """Validate inputs for ``DecimalPlaces``."""

    value: Field[str, constraints.DecimalPlaces(2)]
```

Entrada aceptada:

```json
{"value": "12.50"}
```

Entrada rechazada:

```json
{"value": "12.5"}
```

### MaxDigits

El signo no cuenta: -1234 pasa y 12345 tiene cinco dígitos.

```python
class MaxDigitsSchema(Schema):
    """Validate inputs for ``MaxDigits``."""

    value: Field[int, constraints.MaxDigits(4)]
```

Entrada aceptada:

```json
{"value": -1234}
```

Entrada rechazada:

```json
{"value": 12345}
```


## Medidas y comparación entre campos

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `Between` | `between` | Medida dentro de los límites inclusivos; falla por debajo de `minimum` o por encima de `maximum`. | `minimum: float, maximum: float` | `value: Field[list[str], constraints.Between(1, 5)]` |
| `Size` | `size` | Medida exactamente igual a `size`, que debe ser no negativo. | `size: float` | `value: Field[list[str], constraints.Size(3)]` |
| `GreaterThanOrEqualField` | `gte` | Medida mayor o igual que la del campo hermano indicado. Si alguna medida no puede obtenerse, no añade un error. | `other_field: str` | `value: Field[int, constraints.GreaterThanOrEqualField("minimum")]` |
| `LessThanOrEqualField` | `lte` | Medida menor o igual que la del campo hermano indicado. Si alguna medida no puede obtenerse, no añade un error. | `other_field: str` | `value: Field[int, constraints.LessThanOrEqualField("maximum")]` |

Estas cuatro reglas usan la misma medida:

- `int`, `float` y `Decimal`: su valor numérico, sin valor absoluto; `bool` no tiene medida.
- Texto y otros objetos con longitud: `len(value)`.
- Objetos de archivo: `size / 1024`, en KiB, si `size` es entero.

Una medida ausente hace que se omita la comparación. Un **NaN** numérico tiene medida, pero no se puede ordenar. Con `GreaterThanOrEqualField` y `LessThanOrEqualField`, si cualquiera de los operandos es `float("nan")`, `Decimal("NaN")` o `Decimal("sNaN")`, la comparación falla la validación sin propagar una excepción decimal. Prueba estos valores directamente en Python sin enviarlos en JSON.

Un valor sin medida no produce un fallo de estas reglas; la anotación de tipo sigue siendo necesaria. `Between` exige `minimum <= maximum`; ambos extremos son inclusivos. Las referencias de las reglas entre campos son nombres de atributos del schema, no rutas punteadas ni valores límite literales:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class RangeSchema(Schema):
    """Validate inputs for ``Range``."""

    minimum: int
    maximum: int
    value: Field[
        int,
        constraints.GreaterThanOrEqualField("minimum"),
        constraints.LessThanOrEqualField("maximum"),
    ]
```

La comparación usa las medidas de ambos campos; en texto compara longitudes, no orden alfabético. Asegura por separado que los campos referenciados sean obligatorios y tengan tipos adecuados.

### Between

Dos elementos están entre 1 y 3; una lista vacía queda por debajo.

```python
class BetweenSchema(Schema):
    """Validate inputs for ``Between``."""

    value: Field[list[str], constraints.Between(1, 3)]
```

Entrada aceptada:

```json
{"value": ["api", "web"]}
```

Entrada rechazada:

```json
{"value": []}
```

### Size

Se exigen exactamente dos elementos.

```python
class SizeSchema(Schema):
    """Validate inputs for ``Size``."""

    value: Field[list[str], constraints.Size(2)]
```

Entrada aceptada:

```json
{"value": ["api", "web"]}
```

Entrada rechazada:

```json
{"value": ["api"]}
```

### GreaterThanOrEqualField

El campo value se compara con el atributo minimum, cuyo valor es 10.

```python
class GreaterThanOrEqualFieldSchema(Schema):
    """Validate inputs for ``GreaterThanOrEqualField``."""

    minimum: int
    value: Field[int, constraints.GreaterThanOrEqualField("minimum")]
```

Entrada aceptada:

```json
{"minimum": 10, "value": 10}
```

Entrada rechazada:

```json
{"minimum": 10, "value": 9}
```

### LessThanOrEqualField

El campo value se compara con el atributo maximum, cuyo valor es 10.

```python
class LessThanOrEqualFieldSchema(Schema):
    """Validate inputs for ``LessThanOrEqualField``."""

    maximum: int
    value: Field[int, constraints.LessThanOrEqualField("maximum")]
```

Entrada aceptada:

```json
{"maximum": 10, "value": 10}
```

Entrada rechazada:

```json
{"maximum": 10, "value": 11}
```


## Fechas, horas y zonas horarias

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `TimezoneAware` | `tz_aware` | Campo `datetime` o `time` con información de zona horaria. Un valor sin zona falla. | — | `value: Field[datetime, constraints.TimezoneAware()]` |
| `TimezoneNaive` | `tz_naive` | Campo `datetime` o `time` sin información de zona horaria. Un valor con zona falla. | — | `value: Field[datetime, constraints.TimezoneNaive()]` |
| `After` | `after` | Fecha estrictamente posterior a la referencia. La igualdad falla. | `reference: object = None` | `value: Field[date, constraints.After("2025-01-01")]` |
| `AfterOrEqual` | `after_or_equal` | Fecha posterior o igual a la referencia. | `reference: object = None` | `value: Field[date, constraints.AfterOrEqual("start")]` |
| `Before` | `before` | Fecha estrictamente anterior a la referencia. La igualdad falla. | `reference: object = None` | `value: Field[date, constraints.Before("2030-01-01")]` |
| `BeforeOrEqual` | `before_or_equal` | Fecha anterior o igual a la referencia. | `reference: object = None` | `value: Field[date, constraints.BeforeOrEqual("end")]` |
| `DateFormat` | `date_format` | `str` interpretable mediante al menos uno de los formatos de la fachada `DateTime`. Si ninguno sirve, falla. | `*formats: str` | `value: Field[str, constraints.DateFormat("YYYY-MM-DD", "DD/MM/YYYY")]` |

`TimezoneAware` y `TimezoneNaive` son restricciones estructurales para `datetime` y `time`, no para `date`, y son mutuamente excluyentes.

`After`, `AfterOrEqual`, `Before` y `BeforeOrEqual` aceptan valores `date`, `datetime` o texto interpretable por `DateTime`. El parámetro `reference` puede ser uno de esos valores o un nombre de campo hermano. Si el atributo existe y no es `None`, se utiliza antes de intentar interpretar el texto como fecha. `None` compara con el momento actual. También se reconocen los textos `now`, `today`, `tomorrow` y `yesterday`; los tres últimos representan el inicio del día correspondiente.

Estas cuatro reglas rechazan el texto que no se puede interpretar y las referencias que no se pueden resolver. Otros valores que no representan fechas quedan sujetos a la validación de tipos. Una fecha de calendario representa la medianoche en `app.timezone`. Un datetime sin desplazamiento usa la misma zona. La comparación se hace entre instantes UTconstraints. Por ejemplo, `01:30-05:00` ocurre una hora después de `01:30-04:00` en la misma fecha. Por eso conviene declarar `date` o `datetime`, o agregar `DateFormat` si se conserva texto. Los formatos de `DateFormat` usan tokens de `DateTime`, como `YYYY-MM-DD`, **no** directivas de `strptime` como `%Y-%m-%d`.

```python
from datetime import date
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class BookingSchema(Schema):
    """Validate inputs for ``Booking``."""

    start: date
    end: Field[date, constraints.AfterOrEqual("start")]
```

### TimezoneAware

El texto con Z se convierte en datetime con zona; el otro no tiene zona.

```python
from datetime import datetime


class TimezoneAwareSchema(Schema):
    """Validate inputs for ``TimezoneAware``."""

    value: Field[datetime, constraints.TimezoneAware()]
```

Entrada aceptada:

```json
{"value": "2030-06-01T12:00:00Z"}
```

Entrada rechazada:

```json
{"value": "2030-06-01T12:00:00"}
```

### TimezoneNaive

Se acepta la fecha sin zona; el sufijo Z hace fallar esta restricción.

```python
from datetime import datetime


class TimezoneNaiveSchema(Schema):
    """Validate inputs for ``TimezoneNaive``."""

    value: Field[datetime, constraints.TimezoneNaive()]
```

Entrada aceptada:

```json
{"value": "2030-06-01T12:00:00"}
```

Entrada rechazada:

```json
{"value": "2030-06-01T12:00:00Z"}
```

### After

El día posterior pasa; la igualdad falla.

```python
from datetime import date


class AfterSchema(Schema):
    """Validate inputs for ``After``."""

    value: Field[date, constraints.After("2025-01-01")]
```

Entrada aceptada:

```json
{"value": "2025-01-02"}
```

Entrada rechazada:

```json
{"value": "2025-01-01"}
```

### AfterOrEqual

La igualdad con start pasa; un día anterior falla.

```python
from datetime import date


class AfterOrEqualSchema(Schema):
    """Validate inputs for ``AfterOrEqual``."""

    start: date
    value: Field[date, constraints.AfterOrEqual("start")]
```

Entrada aceptada:

```json
{"start": "2025-01-01", "value": "2025-01-01"}
```

Entrada rechazada:

```json
{"start": "2025-01-01", "value": "2024-12-31"}
```

### Before

El día anterior pasa; la igualdad falla.

```python
from datetime import date


class BeforeSchema(Schema):
    """Validate inputs for ``Before``."""

    value: Field[date, constraints.Before("2030-01-01")]
```

Entrada aceptada:

```json
{"value": "2029-12-31"}
```

Entrada rechazada:

```json
{"value": "2030-01-01"}
```

### BeforeOrEqual

La igualdad con end pasa; un día posterior falla.

```python
from datetime import date


class BeforeOrEqualSchema(Schema):
    """Validate inputs for ``BeforeOrEqual``."""

    end: date
    value: Field[date, constraints.BeforeOrEqual("end")]
```

Entrada aceptada:

```json
{"end": "2030-01-01", "value": "2030-01-01"}
```

Entrada rechazada:

```json
{"end": "2030-01-01", "value": "2030-01-02"}
```

### DateFormat

El segundo formato permite día/mes/año; los guiones no coinciden con ninguno.

```python
class DateFormatSchema(Schema):
    """Validate inputs for ``DateFormat``."""

    value: Field[str, constraints.DateFormat("YYYY-MM-DD", "DD/MM/YYYY")]
```

Entrada aceptada:

```json
{"value": "19/10/2026"}
```

Entrada rechazada:

```json
{"value": "19-10-2026"}
```


<a id="empty-and-no-empty"></a>

## Valores vacíos y no vacíos

Estas reglas comparten una definición de vacío y son opuestas exactas. La [guía de valores vacíos](/es/validation/application-rules#empty-and-no-empty) detalla los espacios en blanco, ceros numéricos, colecciones, archivos subidos, campos ausentes y coerción.

| Regla | Condición y tipos | Parámetros adicionales | Campo de ejemplo | Código de error |
| --- | --- | --- | --- | --- |
| `Empty` | `empty` | Acepta `None`, cadenas vacías o sólo con espacios en blanco, ceros numéricos, `False`, valores de longitud cero y archivos subidos de cero bytes. | — | `value: Field[str \| None, constraints.Empty()]` | `empty` |
| `NoEmpty` | `no_empty` | Rechaza exactamente los valores aceptados por `Empty`. | — | `value: Field[str, constraints.NoEmpty()]` | `no_empty` |

Ambas admiten el argumento compartido `message=`. No recortan texto, inspeccionan recursivamente elementos de colecciones, leen contenido de archivos ni consumen iteradores sin longitud. El tipo y la obligatoriedad del campo siguen aplicándose: un campo obligatorio ausente produce `missing` y un tipo incompatible produce `type` antes de que la regla pueda inspeccionarlo.

### Empty

El campo nullable acepta `null` y cadenas compuestas sólo por espacios. Un texto no vacío falla con `empty` y el mensaje personalizado.

```python
class EmptySchema(Schema):
    """Validate inputs for ``Empty``."""

    value: Field[str | None, constraints.Empty(message="Leave this field empty.")]
```

Entrada aceptada (), conservando los espacios:

```json
{"value": "   "}
```

Entrada rechazada:

```json
{"value": "text"}
```

### NoEmpty

La cadena `"0"` se considera presente. Una cadena compuesta sólo por espacios falla con `no_empty` y el mensaje personalizado.

```python
class NoEmptySchema(Schema):
    """Validate inputs for ``NoEmpty``."""

    value: Field[str, constraints.NoEmpty(message="Provide a value.")]
```

Entrada aceptada:

```json
{"value": "0"}
```

Entrada rechazada:

```json
{"value": "   "}
```

## Aceptación, valores y contraseñas

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `Accepted` | `accepted` | Acepta `True`, el entero `1` o los textos `yes`, `on`, `1`, `true` sin distinguir mayúsculas. No elimina espacios. | — | `value: Field[bool, constraints.Accepted()]` |
| `Different` | `different` | El valor debe ser distinto de todos los valores literales indicados, mediante la comparación de Python. | `*values: object` | `value: Field[str, constraints.Different("admin", "root")]` |
| `StrongPassword` | `strong_password` | `str` de al menos 8 caracteres, con una mayúscula ASCII, una minúscula ASCII y un dígito ASCII. No exige símbolos. | — | `value: Field[str, constraints.StrongPassword()]` |
| `ConfirmPassword` | `confirm_password` | Valor igual al del campo hermano `other_field`; se coloca en el campo de confirmación. Si el hermano no existe, no añade error. | `other_field: str = "password"` | `value: Field[str, constraints.ConfirmPassword()]` |

`Accepted` no convierte las representaciones aceptadas a booleanos. El tipo del campo decide qué representaciones pueden llegar a la regla. `Different("password")` prohíbe ese texto literal; no lo interpreta como referencia a un campo.

`ConfirmPassword` usa el atributo hermano indicado; `other_field=""` produce un error de construcción. No añade el campo de contraseña ni cifra su contenido. Decláralo y valida su fortaleza por separado:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class PasswordSchema(Schema):
    """Validate inputs for ``Password``."""

    password: Field[str, constraints.StrongPassword()]
    password_confirmation: Field[str, constraints.ConfirmPassword()]
```

### Accepted

La aceptación explícita pasa; False falla.

```python
class AcceptedSchema(Schema):
    """Validate inputs for ``Accepted``."""

    value: Field[bool, constraints.Accepted()]
```

Entrada aceptada:

```json
{"value": true}
```

Entrada rechazada:

```json
{"value": false}
```

### Different

reader difiere de ambos valores literales; admin está prohibido.

```python
class DifferentSchema(Schema):
    """Validate inputs for ``Different``."""

    value: Field[str, constraints.Different("admin", "root")]
```

Entrada aceptada:

```json
{"value": "reader"}
```

Entrada rechazada:

```json
{"value": "admin"}
```

### StrongPassword

El primero contiene mayúscula, minúsculas y dígitos; el segundo no tiene mayúsculas.

```python
class StrongPasswordSchema(Schema):
    """Validate inputs for ``StrongPassword``."""

    value: Field[str, constraints.StrongPassword()]
```

Entrada aceptada:

```json
{"value": "Orionis123"}
```

Entrada rechazada:

```json
{"value": "orionis123"}
```

### ConfirmPassword

La confirmación debe coincidir exactamente con password.

```python
class ConfirmPasswordSchema(Schema):
    """Validate inputs for ``ConfirmPassword``."""

    password: str
    value: Field[str, constraints.ConfirmPassword()]
```

Entrada aceptada:

```json
{"password": "Orionis123", "value": "Orionis123"}
```

Entrada rechazada:

```json
{"password": "Orionis123", "value": "Other123"}
```


## Archivos e imágenes

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `File` | `file` | Objeto con atributos `read`, `size`, `filename` y `size` entero mayor que cero. Un archivo vacío falla. | — | `value: Field[object, constraints.File()]` |
| `Image` | `image` | Archivo cuyo `read()` entrega bytes con una cabecera reconocible de PNG, JPEG, GIF, BMP o WebP. | — | `value: Field[object, constraints.Image()]` |
| `MimeTypes` | `mimetypes` | Archivo cuyo `content_type` declarado coincide con uno de los tipos o prefijos MIME permitidos. | `*mime_types: str` | `value: Field[object, constraints.MimeTypes("image/png", "image/jpeg")]` |
| `Dimensions` | `dimensions` | Imagen reconocible con ancho y alto distintos de cero que cumple todos los límites y proporciones configurados. | `*; ver firma debajo` | `value: Field[object, constraints.Dimensions(min_width=100, max_width=1600)]` |

### Objetos de archivo y límites de estas comprobaciones

Estas reglas esperan objetos con los atributos `read`, `size` y `filename`; no reciben una ruta local ni descargan una URL. `File` comprueba los atributos y un tamaño positivo; no intenta leer el contenido. `Image`, `Dimensions` y `Encoding` requieren un `read()` síncrono invocable que devuelva `bytes`. Internamente esperan `asyncio.to_thread(read)` para evitar bloquear el event loop durante esa lectura; no esperan un `async def read()`. Un `OSError` o un resultado distinto de `bytes` se trata como contenido no disponible. En ese caso fallan `Image`, `Dimensions` y `Encoding`. El propietario debe mantener abierto el upload prestado hasta que termine la lectura esperada, incluida la limpieza por cancelación. La lectura puede tener efectos sobre la posición del objeto si su implementación no la restaura.

`Image` y `Dimensions` inspeccionan cabeceras, sin decodificar la imagen completa ni depender de Pillow. Sus formatos reconocidos son PNG, JPEG, GIF, BMP y WebP; una extensión de archivo o un MIME correcto no bastan para esta comprobación. `MimeTypes` comprueba exclusivamente el `content_type` declarado: elimina parámetros como `; charset=...`, normaliza mayúsculas y espacios y admite un subtipo comodín como `image/*`. No detecta el MIME a partir del contenido.

```python
from io import BytesIO
import asyncio

with BytesIO(b"sample") as upload:
    data = await asyncio.to_thread(lambda: upload.read())
    print(data.decode("utf-8"))  # sample
```

### Parámetros de `Dimensions`

Todos son opcionales y se pasan por nombre:

```text
Dimensions(
    *,
    min_width: int | None = None,
    max_width: int | None = None,
    min_height: int | None = None,
    max_height: int | None = None,
    width: int | None = None,
    height: int | None = None,
    ratio: float | str | None = None,
    min_ratio: float | str | None = None,
    max_ratio: float | str | None = None,
    message: str | None = None,
)
```

`width` y `height` exigen dimensiones exactas en píxeles. Los límites `min_*` y `max_*` son inclusivos. `ratio`, `min_ratio` y `max_ratio` expresan ancho/alto y aceptan números o textos como `"3/2"`. La proporción exacta tolera una diferencia de `1 / max(width, height)`; los límites de proporción se comparan directamente. Las condiciones configuradas deben cumplirse conjuntamente. Una proporción mal formada o con denominador cero produce `ValueError` al construir la regla.

Combina las comprobaciones que necesitas sobre un objeto ya recibido:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class AvatarSchema(Schema):
    """Validate inputs for ``Avatar``."""

    avatar: Field[
        object,
        constraints.File(),
        constraints.Image(),
        constraints.MimeTypes("image/png", "image/jpeg"),
        constraints.Dimensions(min_width=100, max_width=1600, ratio="1/1"),
        constraints.Between(1, 2048),
    ]
```

`object` conserva el objeto de archivo y deja las comprobaciones a las reglas. `Between(1, 2048)` exige entre 1 y 2048 KiB; no son píxeles ni bytes. Este schema no procesa multipart por sí mismo: recibe los objetos proporcionados por el sistema de [peticiones y archivos](/es/http/requests).

```python
width, height = 640, 480
tolerance = 1 / max(width, height)
print(tolerance)  # 0.0015625
```

### Probar los archivos desde una petición

Los cuatro schemas siguientes describen objetos de archivo recibidos, no nombres de archivo en JSON. Para probarlos por HTTP, crea `app/http/controllers/upload_rule_controller.py` con este primer ejemplo completo:

```python
"""Validate a received upload without serializing its contents."""

from orionis.http import JSONResponse
from orionis.http.base import BaseController
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class FileSchema(Schema):
    """Require a nonempty uploaded file."""

    value: Field[object, constraints.File()]


class UploadRuleController(BaseController):
    """Accept a file only after its schema rules pass."""

    async def __call__(self, payload: FileSchema) -> JSONResponse:
        """Return a public acknowledgement for a validated upload.

        Parameters
        ----------
        payload : FileSchema
            Received file validated before the action executes.

        Returns
        -------
        JSONResponse
            Acknowledge acceptance without returning file contents.
        """
        return JSONResponse({"accepted": True})
```

Regístralo en tu `routes/api.py` existente y conserva su registro en bootstrap:

```python
"""Register the local upload-validation demonstration."""

from app.http.controllers.upload_rule_controller import UploadRuleController
from orionis.support.facades import Route


Route.post("/validation/upload", UploadRuleController)
```

Comprueba opcionalmente las cargas con el servidor y origen actuales de la aplicación. La ruta explícita es **`POST /validation/upload`**; sustituye el origen de muestra `http://127.0.0.1:8000` de los comandos curl por el existente. Para `Image`, `MimeTypes` o `Dimensions`, sustituye únicamente la declaración `FileSchema` por el schema elegido más abajo y cambia la anotación `payload` del método por esa clase. El controlador y la ruta permanecen iguales. Registrar un archivo como `api=` selecciona su categoría de middleware; no añade `/api` a sus rutas. Añade un prefijo explícito si tu aplicación lo necesita.

Prepara los archivos indicados antes de cada petición: cualquier archivo local no vacío como `notes.txt`, una imagen raster real como `avatar.png`, una imagen de 800×800 como `square-800.png` y otra de 800×400 como `wide-800x400.png`. Ejecuta curl desde su directorio (en PowerShell de Windows, utiliza `curl.exe` si `curl` resuelve a otro comando). curl genera el boundary multipart: no establezcas manualmente el `Content-Type` de la petición. El parser crea y es propietario del upload antes de validar; las reglas lo toman prestado y nunca lo cierran ni persisten. Copia/guarda lo necesario durante la petición; consulta [propiedad de los archivos](/es/http/requests).

Las peticiones aceptadas devuelven `200` con `{"accepted": true}`; las rechazadas producen la respuesta API `422` antes de ejecutar la acción. Otros middleware o límites de transporte pueden rechazarlas antes. Estas comprobaciones no analizan malware ni garantizan que una imagen completa se pueda decodificar. Reconocer cabeceras y comprobar el MIME declarado son condiciones distintas.



### File

Un archivo no vacío se acepta; un campo de texto en su lugar falla.

```python
class FileSchema(Schema):
    """Validate inputs for ``File``."""

    value: Field[object, constraints.File()]
```

Petición válida (200):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@document.pdf;type=application/pdf"
```

Petición inválida (422):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=not-a-file"
```


### Image

Usa un PNG real en avatar.png y texto en notes.txt. La cabecera PNG pasa; declarar image/png en el texto no lo convierte en imagen.

```python
class ImageSchema(Schema):
    """Validate inputs for ``Image``."""

    value: Field[object, constraints.Image()]
```

Petición válida (200):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@avatar.png;type=image/png"
```

Petición inválida (422):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@notes.txt;type=image/png"
```


### MimeTypes

El mismo archivo se acepta con MIME declarado image/png y falla si se declara text/plain. Esta regla comprueba el MIME declarado, no los bytes.

```python
class MimeTypesSchema(Schema):
    """Validate inputs for ``MimeTypes``."""

    value: Field[object, constraints.MimeTypes("image/png", "image/jpeg")]
```

Petición válida (200):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@avatar.png;type=image/png"
```

Petición inválida (422):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@avatar.png;type=text/plain"
```


### Dimensions

Usa una imagen real de 800×800 en square-800.png y otra de 800×400 en wide-800x400.png. La primera cumple las dimensiones y proporción; la segunda falla.

```python
class DimensionsSchema(Schema):
    """Validate inputs for ``Dimensions``."""

    value: Field[object, constraints.Dimensions(width=800, height=800, ratio="1/1")]
```

Petición válida (200):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@square-800.png;type=image/png"
```

Petición inválida (422):

```bash
curl -X POST http://127.0.0.1:8000/validation/upload -H "Accept: application/json" -F "value=@wide-800x400.png;type=image/png"
```


## Base de datos

| Regla o restricción | Código de fallo | Condición y tipos | Parámetros adicionales | Campo de ejemplo |
| --- | --- | --- | --- | --- |
| `Unique` | `unique` | El valor no debe existir en la columna indicada, excluyendo la fila `ignore` cuando se configura. `None` no consulta la base de datos. | `table: str, column: str; ver firma debajo` | `value: Field[str, constraints.Unique('contacts', 'email', connection='validation_demo')]` |

### Parámetros y consulta de `Unique`

```text
Unique(
    table: str,
    column: str,
    *,
    ignore: object = None,
    ignore_column: str = "id",
    connection: str | None = None,
    message: str | None = None,
)
```

`table` es la tabla y `column` la columna consultada por igualdad. `ignore` excluye las filas cuyo `ignore_column` coincide con ese valor; omitirlo no excluye ninguna. `connection=None` sigue la conexión contextual o predeterminada; selecciona otra por su nombre configurado. El valor de `ignore` debe proceder del registro autorizado que se actualiza, nunca directamente de una petición no confiable. Los metadatos compartidos no deducen el identificador de la ruta.

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field


class CreateContactSchema(Schema):
    """Validate inputs for ``CreateUser``."""

    email: Field[
        str,
        constraints.Email(),
        constraints.Unique("contacts", "email", connection="validation_demo"),
    ]


class UpdateContactSchema(Schema):
    """Validate inputs for ``UpdateUser``."""

    email: Field[
        str,
        constraints.Email(),
        constraints.Unique(
            "contacts",
            "email",
            connection="validation_demo",
            ignore=42,
            ignore_column="id",
        ),
    ]
```

El identificador `42` representa la fila que se está actualizando; la regla utiliza el valor configurado, no obtiene automáticamente un identificador de la ruta. La tabla, columna, conexión y driver deben existir y estar configurados en la aplicación.

La regla ejecuta una consulta de lectura limitada a una fila mediante el ORM. La validación asíncrona previa a la inyección espera la consulta sobre la conexión actual y conserva su contexto transaccional. Los errores de conexión o consulta se propagan: no se convierten en un simple resultado «no único». Esta comprobación no crea índices ni sustituye una restricción de unicidad de la base de datos.

### Unique

Este schema necesita una base de datos arrancada y no funciona únicamente con el runner JSON independiente. Sigue el [ejercicio completo con SQLite temporal](/es/validation/application-rules#unique-with-sqlite), que prepara su conexión nombrada `validation_demo`, tabla `contacts` y registros. Ese comando es propietario de su base temporal y la elimina al terminar; no prepara una base persistente para comandos posteriores.

El ejercicio prepara el contacto `42` con `ada@example.com`; `grace@example.com` está libre. Las declaraciones siguientes muestran la misma tabla y conexión nombrada. Para reutilizarlas fuera de ese comando, configura antes la conexión y crea esa tabla/registro en tu aplicación. La validación comprueba disponibilidad sin insertar el contacto; conserva una restricción única en la base para las escrituras.

```python
class UniqueSchema(Schema):
    """Validate inputs for ``Unique``."""

    value: Field[
        str, constraints.Unique("contacts", "email", connection="validation_demo")
    ]
```

Entrada aceptada (correo libre):

```json
{"value": "grace@example.com"}
```

Entrada rechazada (correo existente):

```json
{"value": "ada@example.com"}
```


## Metadatos y aliases: no son reglas adicionales

`orionis.schemas.fields` expone aliases de tipado: `Field` (`Annotated`), `Choice` (`Literal`), `Nullable` (`Optional`), `AnyOf` (`Union`), `Constant` (`Final`), `Alias` (`TypeAlias`) y `Static` (`ClassVar`). Su presencia no añade una regla ejecutable. Las anotaciones y valores predeterminados se explican en la [guía de schemas](/es/validation).

Los siguientes objetos se importan de `orionis.schemas.metadata`, no de `constraints`:

| Metadato | Constructor | Propósito |
| --- | --- | --- |
| `Coerce` | `Coerce()` | Convierte al tipo declarado antes de comprobar el tipo, las restricciones y las reglas; consulta [coerción de campos](/es/validation/declaring-schemas#field-coercion). No recibe argumentos. |
| `Title` | `Title(value: str)` | Título descriptivo del campo. |
| `Description` | `Description(value: str)` | Descripción del campo. |
| `Examples` | `Examples(values: list[object])` | Ejemplos serializables para JSON Schema. |
| `ExtraJsonSchema` | `ExtraJsonSchema(data: dict[str, object])` | Añade propiedades descriptivas. El [compilador del contrato](/es/validation/declaring-schemas#schema-consumers) puede rechazar extensiones incompatibles y restricciones que el tipo no aplica. |
| `Extra` | `Extra(data: dict[str, object])` | Datos adicionales asociados al campo. |
| `Message` | `Message(text: str)` | Mensaje personalizado para errores de tipo; no sustituye el mensaje de todas las reglas. |

`DocumentMetadata`, también expuesta por ese módulo, es la base de los metadatos descriptivos, no una condición de validación. `Coerce()` controla la fase de conversión y no es una `Rule` ni una restricción estructural. Para una regla usa su argumento `message`; para errores del tipo declarado usa `Message`:

```python
from orionis.schemas import Schema
from orionis.schemas import constraints
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Description, Message, Title


class QuantitySchema(Schema):
    """Validate inputs for ``Quantity``."""

    quantity: Field[
        int,
        constraints.GreaterThanOrEqual(1, message="Quantity must be positive."),
        Message("Quantity must be an integer."),
        Title("Quantity"),
        Description("Number of items requested."),
    ]
```

Con `Field[int, Coerce(), constraints.GreaterThan(0, message="La cantidad debe ser positiva.")]`, la entrada `"0"` se convierte en `0` e informa `gt` con el mensaje declarado. Una entrada numérica inválida como `"abc"` sigue produciendo `type`; el `message` de una restricción no sustituye ese error de tipo.

Consulta la [creación de reglas personalizadas](/es/validation/application-rules) para extender estas comprobaciones.

Para utilizar estos schemas como argumentos y respuestas de controladores, consulta la [integración HTTP](/es/validation/controllers-and-http). Para MCP, Realtime y otros flujos asíncronos, consulta [los demás puntos de entrada](/es/validation/integrations).
