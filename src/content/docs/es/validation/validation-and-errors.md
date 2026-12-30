---
title: "Validación, errores e integración"
description: "Ejecuta ejemplos de errores anidados, comprende códigos y rutas y distingue entrada rechazada de fallos operativos."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


`await Validator.validate(payload, TargetSchema)` devuelve una instancia tipada solo después de superar conversión, constraints y reglas. Los datos rechazados producen `ValidationException`; no devuelve una respuesta HTTP ni un booleano. El llamador o transporte decide cómo presentar el fallo.

Usa la [aplicación actual](/es/validation#validation-demo) y utiliza su directorio de comandos. Los comandos de aplicación no necesitan base de datos, usuarios ni servidor HTTP. Informan campos ficticios en lugar de registrar payloads completos.

<a id="coercion-and-empty-rules"></a>

En tus servicios, espera `Validator.validate()` y maneja `ValidationException` en el límite de aplicación apropiado; en HTTP puedes delegar el body al [schema del controlador](/es/validation#validar-el-body-en-un-controlador-existente). Los siguientes comandos son verificaciones opcionales de los resultados y códigos, no un paso necesario para usar el validador.

## Combinar coerción y reglas de valores vacíos

Guarda este módulo completo como `app/console/commands/docs_try_schema_empty_command.py`:

```python
"""Check coercion before empty-value rules and revalidate existing records."""

from copy import deepcopy
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThan
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce
from orionis.schemas.rules import Empty, NoEmpty
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class Item(Schema):
    """Validate a non-empty name, converted quantity and reserved blank field."""

    name: Field[str, NoEmpty(message="Name is required.")]
    quantity: Field[int, Coerce(), GreaterThan(0, message="Quantity must be positive.")]
    reserved: Field[str | None, Empty()] = None


class Order(Schema):
    """Require at least one item and validate all child records."""

    items: Field[list[Item], NoEmpty()]


async def main() -> None:
    """Verify preservation, empty-value codes and existing-instance checks.

    Returns
    -------
    None
        Print accepted state and codes for individual invalid changes.
    """
    source = {"items": [{"name": "Book", "quantity": "2", "reserved": "   "}]}
    snapshot = deepcopy(source)
    order = await Validator.validate(source, Order)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"quantity={order.items[0].quantity}; unchanged={source == snapshot}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"blank_preserved={order.items[0].reserved == '   '}")  # noqa: T201
    for field, value in (
        ("name", "   "),
        ("quantity", "0"),
        ("quantity", "abc"),
        ("reserved", "text"),
    ):
        modified = deepcopy(source)
        modified["items"][0][field] = value
        try:
            await Validator.validate(modified, Order)
        except ValidationException as error:
            path = f"items[0].{field}"
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{path}={error.errors[path][0]['rule']}")  # noqa: T201
        else:
            message = "Invalid item was accepted"
            raise AssertionError(message)
    order.items[0].name = "   "
    try:
        await Validator.validate(order, Order)
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"mutated_instance={error.errors['items[0].name'][0]['rule']}")  # noqa: T201


class DocsTrySchemaEmptyCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-empty"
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
uv run orionis docs:try-schema-empty
```

```text
quantity=2; unchanged=True
blank_preserved=True
items[0].name=no_empty
items[0].quantity=gt
items[0].quantity=type
items[0].reserved=empty
mutated_instance=no_empty
```

La cantidad textual pasa a entero antes de evaluar su constraint positiva. El texto numérico incorrecto conserva un error de tipo. `Empty()` acepta el campo reservado formado por espacios sin recortarlo. Un campo requerido ausente sigue fallando por presencia. `NoEmpty()` comprueba la longitud de la propia colección: rechaza `items` vacío en esa ruta, independientemente de los hijos.

La última comprobación modifica un hijo previamente válido y revalida la raíz existente. Los schemas y valores `msgspec.Struct` existentes se expanden y revalidan, incluidos defaults y reglas hijas. Ni una validación anterior ni un constructor hacen permanentemente válidos los datos mutables. El validador no modifica los contenedores originales al preparar coerción o recuperar fallos.

## Ejemplo: varios errores en una operación

Guarda este módulo completo como `app/console/commands/docs_try_schema_errors_command.py`:

```python
"""Inspect nested failures, compatible siblings and exception details."""

from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThanOrEqual, MinLength, Pattern
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Message
from orionis.schemas.rules import Email, Lowercase
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class Contact(Schema):
    """Collect type, format and nickname errors for each child."""

    email: Field[
        str,
        Message("Email must be a string."),
        Email(message="Enter a valid email address."),
    ]
    nickname: Field[str, MinLength(3, message="Use at least 3 characters.")] = "guest"


class Order(Schema):
    """Combine parent constraints and child rules in one validation call."""

    quantity: Field[
        int,
        Message("Quantity must be an integer."),
        GreaterThanOrEqual(1, message="Quantity must be positive."),
    ]
    reference: Field[
        str,
        MinLength(6, message="Use at least 6 characters."),
        Pattern(r"^ord-", message="Start with ord-."),
        Lowercase(message="Use lowercase characters."),
    ]
    contacts: list[Contact]
    by_name: dict[str, Contact]


async def main() -> None:
    """Report every compatible failure without parsing summary messages.

    Returns
    -------
    None
        Print deterministic paths, codes and exception boundary checks.
    """
    submitted = {
        "quantity": 0,
        "reference": "ABC",
        "contacts": [
            {"email": 42},
            {"email": "invalid"},
            {"email": "ada@example.com", "nickname": "x"},
        ],
        "by_name": {"primary": {"email": "invalid"}},
    }
    try:
        await Validator.validate(submitted, Order)
    except ValidationException as error:
        for path, details in error.errors.items():
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{path}: {','.join(item['rule'] for item in details)}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"failure_count={len(error.failures)}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"first={error.failure.toDict()['field'] if error.failure else None}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"same_errors={error.error()['errors'] == error.errors}")  # noqa: T201
    else:
        message = "Invalid order was accepted"
        raise AssertionError(message)
    try:
        await Validator.validate([], Order)
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"root_path={error.failures[0].field!r}")  # noqa: T201
    empty = ValidationException([])
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"empty_summary={empty.message}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"explicit_summary={ValidationException([], message='').message!r}")  # noqa: T201


class DocsTrySchemaErrorsCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-errors"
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
uv run orionis docs:try-schema-errors
```

Salida esperada:

```text
quantity: ge
reference: pattern,min_length,lowercase
contacts[0].email: type
contacts[1].email: email
contacts[2].nickname: min_length
by_name['primary'].email: email
failure_count=8
first=quantity
same_errors=True
root_path=''
empty_summary=The given data was invalid.
explicit_summary=''
```

La referencia tiene tipo cadena correcto, pero incumple dos constraints y una regla. El primer contacto tiene un tipo de email incompatible: ese campo no ejecuta su regla de formato. Los otros contactos y el hijo de diccionario aportan sus propios errores. Trata códigos y rutas como interfaz para máquinas; la presentación no debe reconstruir datos estructurados a partir del resumen en inglés.

## Inspeccionar una excepción

| Miembro público | Contenido |
| --- | --- |
| `error.failures` | Tupla inmutable de entidades `ValidationFailure` recogidas. |
| `error.failure` | Primera entidad o `None` para una secuencia explícitamente vacía. |
| `failure.field`, `failure.rule`, `failure.message` | Ruta, código y mensaje de un fallo. |
| `failure.toDict()` | Diccionario con `field`, `rule` y `message`. |
| `error.errors` | Cada ruta tiene una lista de diccionarios `{"rule": ..., "message": ...}`. |
| `error.message` / `str(error)` | Resumen del primer fallo y cantidad de fallos restantes. |
| `error.error()` | `{"message": error.message, "errors": error.errors}`. |

La firma es `ValidationException(failures, message=None)` y acepta una entidad o secuencia. Un resumen explícito, incluido `""`, se conserva. Con secuencia vacía, `failures == ()`, `failure is None`, `errors == {}` y el resumen por defecto es `"The given data was invalid."`.

El sufijo es `(and 1 more error)` o `(and N more errors)`: cuenta fallos, no campos. Dos fallos del mismo campo siguen contando como dos. Los clientes deben consumir la lista de cada campo e identificar condiciones por `rule`.

```python
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.validator import Schema as Validator

try:
    await Validator.validate({}, Order)
except ValidationException as error:
    print(error.message)
    for failure in error.failures:
        print(failure.field, failure.toDict()["rule"])
    print(list(error.errors))
```

## Cómo se recopilan los fallos

1. Los marcadores explícitos `Coerce()` preparan valores declarados sin modificar el payload recibido.
2. La conversión nativa comprueba estructura, tipos, campos requeridos y constraints compiladas.
3. Los valores convertidos compatibles ejecutan reglas de campo y el recorrido de schemas hijos. Las comprobaciones se esperan en orden, no se lanzan todas concurrentemente.
4. Si falla la conversión inicial, la inspección detallada conserva fallos de conversión y comprueba campos e hijos compatibles. Varias constraints y reglas del mismo campo compatible pueden fallar.
5. Los fallos recogidos forman una `ValidationException`.

Los campos faltantes o incompatibles no ejecutan condiciones que necesiten su valor convertido. Sus hermanos compatibles pueden seguir ejecutándolas. Devolver false en una regla no cancela las posteriores. Una excepción inesperada interrumpe la validación; no se añade silenciosamente como otro fallo de entrada del cliente.

`validate(payload, schema)` no tiene flags `bail`, `max_errors` ni política de primer error. No invoques recolectores, planes o parsers internos para añadirlos.

### Varias constraints en un mismo campo

La referencia del script combina `Pattern`, `MinLength` y `Lowercase`. Una cadena suficientemente larga, que comienza por `ord-` y está en minúsculas, satisface las tres. El entero `42` produce `type`: no se aplican condiciones de cadena a ese entero. El código semántico declarado se conserva incluso cuando la conversión nativa usa otro equivalente interno, como un límite entero `gt` compilado en `ge`.

## Schemas en colecciones

Las rutas combinan atributos y selectores reales:

| Forma | Ruta de ejemplo |
| --- | --- |
| Hijo directo | `contact.email` |
| Hijo en lista o tupla | `contacts[0].email` |
| Hijo en diccionario | `by_name['primary'].email` |
| Colecciones anidadas | `contacts[0]['main'][1].email` |
| Fallo de la entrada raíz | `""` |

Las claves de diccionario usan `repr` de Python, que puede incluir signos de puntuación y cualquiera de las comillas. Las posiciones en set/frozenset reflejan el orden de recorrido, no un índice estable. No separes claves arbitrarias por cada punto o corchete. Pueden coexistir una constraint de la colección y fallos de sus hijos. Las uniones etiquetadas compatibles seleccionan el miembro correspondiente al tag, incluidos sus mensajes.

En la conversión parcial de un hijo, una regla entre campos recibe los campos disponibles de ese hijo, que pueden ser solo un subconjunto. Usa lecturas defensivas como en [reglas personalizadas](/es/validation/application-rules#inspeccionar-otros-campos).

## Personalizar mensajes

| Declaración | Qué personaliza |
| --- | --- |
| `Message("Quantity must be an integer.")` | Incompatibilidad de tipo de ese campo, no presencia ni todos los errores de reglas. |
| `GreaterThanOrEqual(1, message="Quantity must be positive.")` | Su fallo `ge`. |
| `Email(message="Enter a valid email address.")` | Su fallo `email`. |
| `__code__`, `__message__` en regla propia | Identificador estable de regla y mensaje predeterminado. |

La aplicación puede localizar el mensaje; el código es lo que deben interpretar los clientes. Conserva el mensaje personalizado sin analizar texto de excepciones del backend.

## Usar resultados y manejar errores de aplicación

Captura `ValidationException` donde esperes datos rechazados. Los errores de declaración, servicios faltantes, caídas SQL/red y fallos de programación necesitan su propio tratamiento; convertir toda excepción en validación oculta problemas operativos. Cancelar una regla esperada se propaga como cancelación, también durante la recopilación de errores anidados.

`msgspec.convert` directo puede lanzar `msgspec.ValidationError` y no espera reglas Python. Construir schemas y codificarlos no activa la validación de Orionis. Revalidar instancias conserva nombres de transporte, tags, formas array-like y campos con defaults; `toDict()` usa atributos Python y no necesariamente representa el mismo payload de un schema renombrado.

## Validación explícita como alternativa

Los scripts importan explícitamente `Schema as Validator` de `orionis.schemas.validator` y esperan su llamada. Controlan su presentación, por ejemplo códigos ficticios en consola. En una acción HTTP con `payload: MySchema`, la inyección valida **antes de entrar al método**: su `try/except` interno no puede capturar ese fallo. Usa el handler HTTP del framework o lee y valida explícitamente los datos si la acción debe controlar ese límite.

## Integración HTTP

La entrada API/JSON rechazada normalmente produce HTTP `422`; los formularios WEB pueden redirigir con errores flash e input anterior permitido. Un schema devuelto directamente que falla al validar la salida es un fallo del servidor, normalmente `500`. Envolver en `JSONResponse`, devolver un diccionario con anotación de retorno de schema o serializar manualmente no activa esa validación automática de salida. La [guía HTTP](/es/validation/controllers-and-http) incluye rutas, payloads y formularios completos. Otros transportes tienen [su propia semántica de respuestas](/es/validation/integrations).

No registres secretos, contraseñas ni payloads externos completos al informar errores. Devuelve solo campos y mensajes apropiados para quien solicita.

<a id="validation-plan-cache"></a>

## Planes de validación acotados

Los planes de reglas usan un LRU local al proceso con capacidad de **1.024 tipos de schema**. El plan de un tipo expulsado puede reconstruirse; la validación no se omite por llenar la caché. Se protegen preparación recursiva y compilación concurrente. Declara clases reutilizables en lugar de crear tipos por petición y no conserves datos de petición en reglas compartidas. La ruta rápida mantiene la conversión nativa; la recopilación detallada se reserva para datos rechazados. Esta optimización no elimina coste de CPU, memoria o I/O de las reglas.

<!-- Retain historical section links. -->
<a id="combinar-conversión-previa-y-reglas-de-vacío"></a>
<a id="consultar-una-excepción"></a>
<a id="varias-restricciones-del-mismo-campo"></a>
<a id="personalizar-los-mensajes"></a>
<a id="usar-el-resultado-y-tratar-errores-de-aplicación"></a>
<a id="planes-de-validación-limitados"></a>
