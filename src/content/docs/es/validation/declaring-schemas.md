---
title: "Declarar schemas y convertir datos"
description: "Declara campos tipados, controla presencia y coerción y ejecuta ejemplos completos sin servidor."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Un schema describe los datos que acepta tu aplicación. Es una clase Python basada en `msgspec.Struct`, no una tabla de base de datos ni un modelo Pydantic. Declara el tipo de cada campo, añade constraints o reglas cuando corresponda y pasa los valores externos por el validador asíncrono.

Declara o amplía schemas de tu aplicación y recíbelos en el [controlador existente](/es/validation#validar-el-body-en-un-controlador-existente). Los comandos autocontenidos son comprobaciones opcionales con valores sintéticos; no se requiere un modelo, una base de datos ni ejecutar un generador antes de declarar una clase.

## Declarar campos

Este comando de aplicación declara varios schemas y comprueba su comportamiento. Guárdalo como `app/console/commands/docs_try_schema_declarations_command.py`; no utiliza ni sobrescribe el archivo generado.

```python
"""Exercise schema declarations without an HTTP server."""

from datetime import datetime
from decimal import Decimal
import msgspec
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThanOrEqual, MaxLength, MinLength
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import (
    Alias,
    AnyOf,
    Choice,
    Constant,
    Field,
    Nullable,
    Static,
)
from orionis.schemas.metadata import Description, Examples, Message, Title
from orionis.schemas.rules import Email
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


MAX_NAME: Constant[int] = 80
Identifier: Alias = AnyOf[int, str]


class Profile(Schema, forbid_unknown_fields=True):
    """Declare the accepted profile fields and optional defaults."""

    name: Field[
        str,
        MinLength(2),
        MaxLength(MAX_NAME),
        Title("Name"),
        Description("Public name."),
        Examples(["Ada"]),
    ]
    email: Field[str, Email()]
    age: Field[int, Message("Age must be an integer."), GreaterThanOrEqual(18)]
    nickname: Nullable[str] = None
    newsletter: bool = False


class Presence(Schema):
    """Separate required nullable values from omitted fields."""

    required_nullable: Nullable[str]
    optional_nullable: Nullable[str] = None
    optional_name: str = "Guest"


class Aliases(Schema):
    """Combine the supported aliases without adding payload class attributes."""

    identifier: Identifier
    # Choice is the public alias of typing.Literal, so these strings are values.
    priority: Choice["low", "normal", "high"] = "normal"  # noqa: F821
    label: Nullable[str] = None
    version: Static[int] = 1


class ExportRecord(Schema, rename="camel"):
    """Keep Python names and native leaf values distinct from wire encoding."""

    occurred_at: datetime
    amount: Decimal
    tags: tuple[str, ...] = ()


async def main() -> None:
    """Verify accepted values, strict types, defaults and serialization.

    Returns
    -------
    None
        Print deterministic checks without creating an account.
    """
    profile = await Validator.validate(
        {"name": "Ada", "email": "ada@example.com", "age": 36},
        Profile,
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"defaults={profile.nickname is None and profile.newsletter is False}")  # noqa: T201
    for label, payload, target in (
        (
            "strict_integer",
            {"name": "Ada", "email": "ada@example.com", "age": "36"},
            Profile,
        ),
        (
            "unknown_field",
            {"name": "Ada", "email": "ada@example.com", "age": 36, "admin": True},
            Profile,
        ),
        ("required_nullable", {}, Presence),
    ):
        try:
            await Validator.validate(payload, target)
        except ValidationException:
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{label}=rejected")  # noqa: T201
        else:
            message = f"{label} was accepted"
            raise AssertionError(message)
    presence = await Validator.validate({"required_nullable": None}, Presence)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"nullable_default={presence.optional_name == 'Guest'}")  # noqa: T201
    aliases = await Validator.validate({"identifier": 42}, Aliases)
    # Print only synthetic demonstration results through the CLI output stream.
    print(  # noqa: T201
        f"aliases={aliases.priority == 'normal' and 'version' not in aliases.toDict()}",
    )
    unchecked = Profile(name="x", email="invalid", age=0)
    try:
        await Validator.validate(unchecked, Profile)
    except ValidationException:
        # Print only synthetic demonstration results through the CLI output stream.
        print("constructor_is_not_validation=True")  # noqa: T201
    record = await Validator.validate(
        {"occurredAt": "2026-01-01T00:00:00Z", "amount": "12.50"},
        ExportRecord,
    )
    exported = record.toDict()
    # Print only synthetic demonstration results through the CLI output stream.
    result_native_leaves = isinstance(exported["occurred_at"], datetime) and isinstance(
        exported["amount"], Decimal,
    )
    print(  # noqa: T201
        (f"native_leaves={result_native_leaves}"),
    )
    # Print only synthetic demonstration results through the CLI output stream.
    result_wire_names = "occurredAt" in msgspec.json.decode(msgspec.json.encode(record))
    print(  # noqa: T201
        (f"wire_names={result_wire_names}"),
    )


class DocsTrySchemaDeclarationsCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-declarations"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main()
        return 0
```

```shell
uv run orionis docs:try-schema-declarations
```

Salida esperada:

```text
defaults=True
strict_integer=rejected
unknown_field=rejected
required_nullable=rejected
nullable_default=True
aliases=True
constructor_is_not_validation=True
native_leaves=True
wire_names=True
```

`Profile` exige nombre de 2–80 caracteres, email válido y edad entera de al menos 18. Al omitir `nickname` y `newsletter` se aplican sus valores predeterminados. `forbid_unknown_fields=True` rechaza la clave extra `admin`. Normalmente las claves desconocidas se ignoran cuando falta esa opción de clase; ignorar una clave no autoriza una operación ni la convierte en atributo del schema.

El constructor acepta deliberadamente el perfil sin comprobar del script: construir directamente, asignar atributos y llamar a `toDict()` no ejecuta el validador. Usa la instancia devuelta por `await Validator.validate(data, Profile)`. El segundo argumento es la **clase**, no una instancia construida. `Schema` de `orionis.schemas` declara campos; la utilidad independiente importada como `Validator` ejecuta la validación.

### Campos requeridos, anulables y con valor predeterminado

| Declaración | ¿Puede omitirse? | ¿Acepta None? |
| --- | --- | --- |
| `value: str` | No | No |
| `value: str | None` | No | Sí |
| `value: str | None = None` | Sí | Sí |
| `value: str = "Guest"` | Sí | No |

Los campos requeridos preceden a los que tienen valor predeterminado en estas declaraciones. Usa `msgspec.field(default_factory=list)` cuando necesites un valor mutable nuevo y elige defaults compatibles con el contrato. Anulable no significa omitible en la petición y `NoEmpty()` no reemplaza la declaración de un campo requerido.

## Tipos, constraints, reglas y metadatos

### Tipos y alias

`orionis.schemas.fields` expone siete alias de tipos estándar. El script completo anterior demuestra los siete; no son APIs alternativas de validación.

| Alias | Equivalente estándar | Significado |
| --- | --- | --- |
| `Field` | `typing.Annotated` | Añadir metadatos a un tipo. |
| `Choice` | `typing.Literal` | Aceptar uno de los valores literales declarados. |
| `Nullable` | `typing.Optional` | Permitir `None` conservando el requisito de presencia salvo que exista un default. |
| `AnyOf` | `typing.Union` | Permitir tipos alternativos compatibles. |
| `Constant` | `typing.Final` | Expresar la intención de constante de módulo ante herramientas de tipado. |
| `Alias` | `typing.TypeAlias` | Nombrar una expresión de tipo reutilizable. |
| `Static` | `typing.ClassVar` | Declarar un atributo de clase excluido de los campos del payload. |

#### Field

Usa `name: Field[str, MinLength(2)]`; no es `Field(default=...)`. Escribe el valor predeterminado después de la anotación mediante la sintaxis Python habitual.

```python
class ExampleInput(Schema):
    name: Field[str, MinLength(2)]


record = await Validator.validate({"name": "Ada"}, ExampleInput)
print(record.name)
```

#### Choice

`Choice["low", "normal", "high"]` restringe los valores. El default `"normal"` permite, por separado, omitir el campo.

```python
class ExampleInput(Schema):
    priority: Choice["low", "normal", "high"] = "normal"


record = await Validator.validate({}, ExampleInput)
print(record.priority)
```

#### Nullable

`Nullable[str]` y `str | None` expresan los mismos tipos admitidos. Añade `= None` cuando se permita omitirlo.

```python
class ExampleInput(Schema):
    nickname: Nullable[str] = None


record = await Validator.validate({}, ExampleInput)
print(record.nickname)
```

#### AnyOf

`AnyOf[int, str]` conserva cualquiera de los tipos compatibles. La unión debe estar soportada por `msgspec`; combinaciones como `AnyOf[str, bytes]` son ambiguas y no están admitidas.

```python
class ExampleInput(Schema):
    identifier: AnyOf[int, str]


record = await Validator.validate({"identifier": "SN-8"}, ExampleInput)
print(record.identifier)
```

#### Constant

`MAX_NAME: Constant[int] = 80` declara una constante de módulo, no una restricción de valor literal ni una protección de asignación en runtime. Usa `Choice` para restringir los valores de entrada.

```python
MAX_NAME: Constant[int] = 80

class ExampleInput(Schema):
    name: Field[str, MaxLength(MAX_NAME)]


record = await Validator.validate({"name": "Ada"}, ExampleInput)
print(record.name)
```

#### Alias

`Identifier: Alias = AnyOf[int, str]` nombra una anotación reutilizable. No crea otra fase de conversión.

```python
Identifier: Alias = AnyOf[int, str]

class ExampleInput(Schema):
    identifier: Identifier


record = await Validator.validate({"identifier": 23}, ExampleInput)
print(record.identifier)
```

#### Static

`version: Static[int] = 1` es configuración de clase: no aparece en `Aliases.toDict()` ni es un campo aceptado del payload.

```python
class ExampleInput(Schema):
    version: Static[int] = 1
    name: str


record = await Validator.validate({"name": "Ada"}, ExampleInput)
print(record.toDict())
```

### Constraints estructurales

Los límites nativos como `GreaterThan`, `MinLength`, `Pattern` y las restricciones de zona horaria se compilan al declarar la clase. Los metadatos duplicados, contradictorios o incompatibles pueden fallar allí: corrige la declaración en lugar de tratarlo como entrada incorrecta del cliente. `Pattern` busca coincidencias; ancla la expresión si debe coincidir la cadena completa.

Las constraints estructurales pueden anotar elementos de colecciones y ramas anulables compatibles, como `list[Field[int, GreaterThanOrEqual(1)]]` o `Nullable[Field[int, GreaterThanOrEqual(1)]]`. Las reglas ejecutables dentro de un elemento o rama de unión se rechazan. Para comprobar el email de cada elemento, usa un schema hijo con `email: Field[str, Email()]` y una lista de ese hijo, como en el siguiente script.

### Reglas

Las reglas se ejecutan después de obtener tipos compatibles, también en schemas hijos dentro de colecciones. Declara `Field[str | None, Email()]` a nivel de campo si la regla debe recibir un nulo permitido; la regla seleccionada decide qué significa ese nulo. No pongas `Email()` directamente dentro de la anotación de un elemento. Consulta [reglas de aplicación](/es/validation/application-rules).

### Metadatos de documentación y mensajes

`Title`, `Description` y `Examples` describen documentación de schemas; no restringen los valores admitidos. `ExtraJsonSchema` añade propiedades para consumidores del esquema y `Extra` transporta metadatos de aplicación. No hacen ejecutar reglas Python en un cliente JSON Schema. `Message` personaliza una **incompatibilidad de tipo**; usa `message=` en la constraint o regla concreta para su propio error. No sustituye los mensajes de campos faltantes ni todos los errores de ese campo.

<a id="schema-consumers"></a>

**Comprueba el consumidor antes de compartir un tipo.** Al compilar el contrato se comprueba cada propiedad de `ExtraJsonSchema`. Una restricción debe coincidir con la restricción nativa, incluidos el valor y su tipo. Por ejemplo, añadir `{"const": "only"}` a un `str` sin restricciones puede impedir la compilación porque el tipo acepta otros valores. Declara las restricciones en el tipo o con sus restricciones nativas. Se rechazan las referencias `$ref` arbitrarias.

El [transporte MCP](/es/mcp/http-and-clients#mirrored-region) reconoce `x-mcp-header`. La proyección HTTP de esquemas para [OpenAPI](/es/openapi) rechaza esta extensión. Comparte el tipo del valor y reserva los metadatos del transporte para el campo de entrada MCP.

Se admiten las anotaciones diferidas nativas de Python 3.14, `from __future__ import annotations` y las asignaciones explícitas compatibles de anotaciones. Mantén disponibles los tipos y metadatos al resolver la declaración; una importación escondida solo bajo `TYPE_CHECKING` puede faltar en runtime.

Los ejemplos usan anotaciones nativas. Con `from __future__ import annotations`, usa el nombre canónico `typing.ClassVar` para atributos solo de clase en lugar de su alias `Static`: en la implementación actual, `Static[int]` convertido en cadena puede confundirse con un campo del payload y fallar al convertir. Esto no impide compilar constraints y reglas con anotaciones de cadena normales.

<a id="field-coercion"></a>

## Convertir campos marcados con Coerce

La validación es estricta salvo que un campo o su schema/colección contenedora opte por `Coerce()` de `orionis.schemas.metadata`. El marcador sigue formatos de conversión no estricta nativos, no constructores Python arbitrarios. Prepara los valores antes de constraints y reglas, conserva los errores de datos incompatibles y no modifica los contenedores recibidos.

Guarda este script completo como `app/console/commands/docs_try_schema_coercion_command.py`:

```python
"""Exercise explicitly marked input conversion and nested values."""

from copy import deepcopy
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThan, MinLength
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce
from orionis.schemas.rules import Email
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class QuantityInput(Schema):
    """Coerce quantity while leaving the sibling boolean strict."""

    quantity: Field[int, Coerce(), GreaterThan(0)]
    newsletter: bool = False


class Contact(Schema):
    """Run an email rule on each child record."""

    email: Field[str, Email()]
    age: int


class Batch(Schema):
    """Extend marked collection conversion to descendant fields."""

    contacts: Field[list[Contact], Coerce(), MinLength(1)]
    strict_count: int


async def main() -> None:
    """Check conversion scope without mutating submitted containers.

    Returns
    -------
    None
        Print accepted conversion and rejected error codes.
    """
    source = {"quantity": "12"}
    result = await Validator.validate(source, QuantityInput)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"quantity={result.quantity}; original={source['quantity']!r}")  # noqa: T201
    for value in ("0", "abc", "1.5", "0012"):
        try:
            await Validator.validate({"quantity": value}, QuantityInput)
        except ValidationException as error:
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{value!r}={error.errors['quantity'][0]['rule']}")  # noqa: T201
        else:
            message = "Invalid quantity was accepted"
            raise AssertionError(message)
    try:
        await Validator.validate(
            {"quantity": "2", "newsletter": "false"},
            QuantityInput,
        )
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"unmarked_sibling={error.errors['newsletter'][0]['rule']}")  # noqa: T201
    source_batch = {
        "contacts": [{"email": "ada@example.com", "age": "36"}],
        "strict_count": 1,
    }
    snapshot = deepcopy(source_batch)
    batch = await Validator.validate(source_batch, Batch)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"nested={batch.contacts[0].age}; unchanged={source_batch == snapshot}")  # noqa: T201


class DocsTrySchemaCoercionCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-coercion"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main()
        return 0
```

```shell
uv run orionis docs:try-schema-coercion
```

```text
quantity=12; original='12'
'0'=gt
'abc'=type
'1.5'=type
'0012'=type
unmarked_sibling=type
nested=36; unchanged=True
```

`"0"` pasa a cero entero y después incumple el límite positivo. El texto numérico incorrecto no se trunca ni se reemplaza por cero. El hermano `newsletter`, sin marcador, continúa estricto; marcar `quantity` no lo afecta.

### Valores anidados y alcance del marcador

Un marcador en `contacts` se extiende a los campos de los hijos. En `list[Field[int, Coerce()]]` afecta a sus elementos. Las claves de diccionario y los hermanos ajenos, como `strict_count`, siguen siendo estrictos. Los valores anulables conservan `None`; no se inventan campos requeridos faltantes. Las ramas de unión ya compatibles conservan sus tipos.

La coerción necesita el pipeline de validación de Orionis. Los constructores y `msgspec.convert` directos no activan el marcador. La validación HTTP automática de salida también aplica los marcadores del schema: usa otro schema de salida sin marcadores si la salida debe ser estricta.

## Schemas anidados y acceso a los datos

El script `Batch` devuelve instancias reales de `Contact`, disponibles como `batch.contacts[0].email`. Las reglas hijas también se ejecutan en diccionarios, tuplas, sets, frozensets, uniones compatibles y colecciones anidadas. Los índices de error de un set representan el orden de recorrido, no una posición estable. Las reglas entre campos de un hijo reciben los campos disponibles de ese hijo.

`toDict()` expande recursivamente schemas y structs normales en diccionarios, listas y tuplas compatibles. Conserva nombres de atributos Python, claves, contenedores lista/tupla y valores nativos como `datetime` y `Decimal`; no es un serializador JSON. El `ExportRecord` del script acepta el nombre de transporte `occurredAt`, mientras su diccionario usa `occurred_at`. Revalidar una instancia utiliza su representación de transporte e incluye los defaults incluso cuando el encoding los omite. No asumas que su diccionario con nombres Python puede reutilizarse sin cambios en un schema renombrado.

Para codificar el transporte, usa el codec requerido por ese transporte, por ejemplo `msgspec.json.encode(record)`. Valida antes de codificar. Codificar por sí solo no ejecuta las reglas de Orionis.

## Otros puntos de entrada

El paquete no tiene configuración global de schemas ni variables de entorno propias. Cada declaración define campos y opciones de conversión; las reglas que usan base de datos o reloj de aplicación consumen la configuración de esos servicios. Para entradas/salidas automáticas y peticiones completas, continúa con [controladores HTTP](/es/validation/controllers-and-http). Para MCP, Realtime, WebSocket, comandos y validación explícita, consulta [integraciones](/es/validation/integrations). Para errores agrupados y revalidación, consulta [validación y errores](/es/validation/validation-and-errors).

<!-- Retain historical section links. -->
<a id="generar-un-schema-con-el-cli"></a>
<a id="estructura-generada"></a>
<a id="declarar-los-campos"></a>
<a id="recibir-el-schema-en-una-acción"></a>
<a id="campo-obligatorio-nullable-y-predeterminado"></a>
<a id="tipos-restricciones-reglas-y-metadatos"></a>
<a id="tipos-y-aliases"></a>
<a id="probar-los-siete-aliases-sin-un-servidor-http"></a>
<a id="restricciones-estructurales"></a>
<a id="restricciones-en-elementos-y-tipos-nullable"></a>
<a id="metadatos-descriptivos-y-mensajes"></a>
<a id="validación-durante-la-petición"></a>
<a id="ejecución-asíncrona"></a>
<a id="conversiones-compatibles"></a>
<a id="reglas-dentro-de-colecciones"></a>
<a id="organización-y-siguientes-pasos"></a>

## Generar un schema con la CLI

Genera solo un archivo que falte. Si el proyecto ya tiene un schema para ese recurso, conserva su clase, campos y uso desde el controlador.

```shell
uv run orionis make:http-schema profile
uv run orionis make:http-schema --help
```

El primer comando crea `app/http/schemas/profile_schema.py` con `ProfileSchema`. La declaración vacía es un punto de partida: añade tus campos. Los archivos existentes se conservan; no hay flag de sobrescritura. El nombre posicional obligatorio `name` es su único argumento específico.

| Nombre | Archivo predeterminado | Clase |
| --- | --- | --- |
| `profile` | `app/http/schemas/profile_schema.py` | `ProfileSchema` |
| `user_schema` | `app/http/schemas/user_schema.py` | `UserSchema` |
| `UserSchema` | `app/http/schemas/userschema.py` | `UserSchema` |
| `admin/create_user` | `app/http/schemas/admin/create_user_schema.py` | `CreateUserSchema` |

El generador añade `Schema` cuando falta, convierte archivos y directorios a minúsculas y une las palabras separadas por guiones bajos para el nombre de clase. No inserta guiones bajos en CamelCase. Utiliza la ruta configurada `app_http_schemas`. Admite subdirectorios relativos; rechaza rutas absolutas, segmentos vacíos, `.` y `..`. Los schemas creados allí también pueden importarse desde comandos, herramientas MCP y métodos Realtime.
