---
title: "Reglas de aplicación y validación con I/O"
description: "Implementa reglas asíncronas reutilizables, consulta hermanos y comprueba unicidad SQL con un comando SQLite completo."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Una regla de aplicación comprueba una condición sobre un valor con un tipo declarado compatible. Una constraint estructural nativa, como `GreaterThanOrEqual(1)`, describe un límite compilado en la conversión. Combina ambas mediante `Field[T, ...]`; una regla no reemplaza el tipo del campo.

Usa la [aplicación actual](/es/validation#validation-demo). Los ejercicios emplean cantidades y emails ficticios. No registran usuarios ni conceden acceso.

<a id="empty-and-no-empty"></a>

Integra estas reglas en los campos de tu schema actual y úsalo desde el controlador o servicio que recibe los datos. Las pruebas CLI y tablas SQLite aisladas comprueban contratos de forma opcional; no sustituyen el modelo ni requieren migrar tu base de datos de negocio.

## Valores vacíos y no vacíos

`Empty()` y `NoEmpty()` de `orionis.schemas.rules` son opuestos exactos. Inspeccionan valores sin recortarlos ni cambiar la instancia.

| Valor | Empty acepta | NoEmpty acepta |
| --- | --- | --- |
| `None`, `""`, texto solo con espacios | Sí | No |
| Cero numérico o `False` | Sí | No |
| Contenedores con longitud cero o uploads de cero bytes | Sí | No |
| `"0"`, `"false"`, `[None]`, `{"key": None}` | No | Sí |

La colección está vacía según su propia longitud, no el contenido de sus elementos. Los iteradores sin longitud se consideran presentes sin consumirlos. En uploads se utiliza el tamaño en bytes sin leer contenido. El tipo declarado sigue decidiendo si admite `None` o ese contenedor. Los campos faltantes dependen del requisito de presencia del schema, no de estas reglas.

Después de `Coerce()`, reciben el valor convertido: `"0"` como texto está presente, mientras el cero entero convertido está vacío. Consulta el [ejercicio de coerción y valores vacíos](/es/validation/validation-and-errors#coercion-and-empty-rules).

## Contrato de una regla personalizada

Hereda de `Rule` en `orionis.schemas.rule`; implementar únicamente `IRule` no hace ejecutable un objeto de metadatos. Declara `enforce()` asíncrono incluso si el cálculo es local y no necesita `await` interno.

| Parte | Responsabilidad |
| --- | --- |
| `async enforce(field, value, instance) -> bool` | Devolver true para aceptar o false para añadir un fallo. No devolver un valor transformado. |
| `field` | Ruta actual completa, incluidos padres y selectores de colección. |
| `value` | Valor convertido actual. |
| `instance` | Registro propietario o campos hermanos convertidos disponibles en recuperación de errores. |
| `__code__` | Identificador estable para clientes; si falta, nombre de clase en minúsculas. |
| `__message__` | Mensaje predeterminado. `Rule(message="...")` lo sobrescribe para esa declaración. |

El método heredado `await rule.validate(...)` devuelve `None` o `ValidationFailure`; lo invoca el ejecutor del schema. Normalmente la aplicación llama una vez al validador en lugar de invocar cada regla. Un override síncrono de `enforce` produce `TypeError` al declarar la clase. Devolver false añade un error de campo; una excepción inesperada o cancelación se propaga.

### Generar una regla con la CLI

```shell
uv run orionis make:http-schema-rule even
uv run orionis make:http-schema-rule --help
```

El generador crea `app/http/schemas/rules/even_rule.py` con `EvenRule`, según `app_http_schemas_rules`. Su stub incluye código/mensaje iniciales y un método asíncrono que lanza `NotImplementedError`. Completa su lógica antes de usarlo. Los archivos existentes se conservan. Los ejemplos siguientes utilizan su propio `batch_rules.py` completo, por lo que no dependen de ese stub.

## Ejemplo completo: cantidades pares

Crea los directorios necesarios y guarda este módulo completo como `app/http/schemas/rules/batch_rules.py`:

```python
"""Define reusable local and sibling-field checks."""

from orionis.schemas.rule import Rule


class Even(Rule):
    """Require an even integer without storing invocation state."""

    __slots__ = ()
    __code__ = "even"
    __message__ = "Quantity must be even."

    # Retain the parameter names required by the native hook or accessor contract.
    async def enforce(self, field: str, value: object, instance: object) -> bool:  # noqa: ARG002
        """Check the converted integer's parity.

        Parameters
        ----------
        field : str
            Current field path supplied by the validator.
        value : object
            Converted value for this invocation.
        instance : object
            Available fields on the owning record.

        Returns
        -------
        bool
            Return true only for an even integer.
        """
        return type(value) is int and value % 2 == 0


class AtLeastMinimum(Rule):
    """Compare quantity with an available sibling minimum."""

    __slots__ = ()
    __code__ = "at_least_minimum"
    __message__ = "Quantity must meet the minimum."

    # Retain the parameter names required by the native hook or accessor contract.
    async def enforce(self, field: str, value: object, instance: object) -> bool:  # noqa: ARG002
        """Compare integers while allowing a missing sibling's own error.

        Parameters
        ----------
        field : str
            Current field path supplied by the validator.
        value : object
            Converted quantity for this invocation.
        instance : object
            Available sibling fields, possibly only partially converted.

        Returns
        -------
        bool
            Return true when no comparison is possible or quantity is sufficient.
        """
        minimum = getattr(instance, "minimum", None)
        if type(minimum) is not int:
            return True
        return type(value) is int and value >= minimum
```

`Even` solo utiliza datos locales y no bloquea por I/O. `AtLeastMinimum` lee el hermano `minimum` de forma defensiva. Si falta o su tipo es inválido, deja que el error de ese hermano describa el problema en lugar de inventar un resultado de comparación.

Guarda el ejecutable como `app/console/commands/docs_try_custom_rules_command.py`:

```python
"""Run custom rules using synthetic local inputs."""

from app.http.schemas.rules.batch_rules import AtLeastMinimum, Even
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThanOrEqual
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class Batch(Schema):
    """Apply bounds, parity and a sibling comparison to a quantity."""

    minimum: Field[int, GreaterThanOrEqual(1)]
    quantity: Field[int, GreaterThanOrEqual(1), Even(), AtLeastMinimum()]


async def main() -> None:
    """Check valid data and independent failures on compatible fields.

    Returns
    -------
    None
        Print the accepted quantity and grouped machine-readable codes.
    """
    result = await Validator.validate({"minimum": 2, "quantity": 4}, Batch)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"quantity={result.quantity}")  # noqa: T201
    for payload in ({"minimum": 4, "quantity": 3}, {"minimum": "bad", "quantity": 3}):
        try:
            await Validator.validate(payload, Batch)
        except ValidationException as error:
            # Print only synthetic demonstration results through the CLI output stream.
            print(  # noqa: T201
                {
                    path: [item["rule"] for item in items]
                    for path, items in error.errors.items()
                },
            )
        else:
            message = "Invalid batch was accepted"
            raise AssertionError(message)


class DocsTryCustomRulesCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-custom-rules"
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

Ejecútalo como módulo para que la raíz del proyecto, incluido el paquete `app`, esté en la ruta de importación de Python:

```shell
uv run orionis docs:try-custom-rules
```

```text
quantity=4
{'quantity': ['even', 'at_least_minimum']}
{'minimum': ['type'], 'quantity': ['even']}
```

La primera cantidad rechazada tiene tipo entero correcto, pero incumple dos reglas. En la segunda entrada, el hermano inválido no oculta el fallo de paridad de la cantidad válida. Las reglas no se detienen ante el primer false.

## Inspeccionar otros campos

Después de convertir correctamente el objeto completo, `instance` es el schema propietario de ese campo. En la conversión parcial puede ser un namespace con solo los campos convertidos. Usa `getattr` para los valores que puedan faltar; no exijas una clase concreta ni supongas que todos los defaults están disponibles allí. El contexto de un hijo es ese hijo, no su colección padre.

Las reglas siguen el orden declarado. El recorrido de hijos precede a las reglas de su campo contenedor. Los hermanos y elementos válidos siguen ejecutando reglas cuando falla otro tipo. No dependas de que una regla previa transforme los datos: la evaluación es un predicado.

## Reglas con I/O asíncrono

Declarar `async` no convierte llamadas de red síncronas en operaciones no bloqueantes. Espera una operación asíncrona nativa del servicio. Este ejercicio local completo utiliza el resolver del event loop y no envía peticiones HTTP. Guárdalo como `app/console/commands/docs_try_schema_dns_command.py`:

```python
"""Demonstrate awaited resolver I/O with a local hostname."""

import asyncio
import socket
from orionis.schemas import Schema
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.rule import Rule
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class NameResolves(Rule):
    """Require a hostname that the operating system can resolve."""

    __slots__ = ()
    __code__ = "name_resolves"
    __message__ = "The hostname could not be resolved."

    # Retain the parameter names required by the native hook or accessor contract.
    async def enforce(self, field: str, value: object, instance: object) -> bool:  # noqa: ARG002
        """Await name resolution without fetching an HTTP resource.

        Parameters
        ----------
        field : str
            Current field path supplied by the validator.
        value : object
            Hostname already checked by the schema's string type.
        instance : object
            Owning record or available sibling fields.

        Returns
        -------
        bool
            Return false for an empty name or a resolver lookup failure.
        """
        if not isinstance(value, str) or not value:
            return False
        try:
            await asyncio.get_running_loop().getaddrinfo(value, None)
        except socket.gaierror:
            return False
        return True


class HostInput(Schema):
    """Apply the asynchronous resolver rule to one hostname."""

    hostname: Field[str, NameResolves()]


async def main() -> None:
    """Resolve localhost and reject an empty name without external services.

    Returns
    -------
    None
        Print the two resolver-check outcomes.
    """
    result = await Validator.validate({"hostname": "localhost"}, HostInput)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"resolved={result.hostname}")  # noqa: T201
    try:
        await Validator.validate({"hostname": ""}, HostInput)
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"empty={error.errors['hostname'][0]['rule']}")  # noqa: T201


class DocsTrySchemaDnsCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-dns"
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
uv run orionis docs:try-schema-dns
```

```text
resolved=localhost
empty=name_resolves
```

El sistema operativo debe poder resolver su entrada local. `socket.gaierror` es un fallo de resolución conocido en este ejemplo; otras excepciones operativas y la cancelación permanecen visibles. Resolver no prueba que exista el recurso HTTP de una URL, que sea confiable o que sea seguro descargarlo. La regla nativa `ActiveUrl` también comprueba DNS, no acceso al recurso. Define políticas independientes antes de descargar recursos externos.

<a id="unique-with-sqlite"></a>

### Unique con una tabla SQLite aislada

`Unique` necesita el servicio de base de datos arrancado y una tabla existente. Sus identificadores y conexión deben proceder de código de confianza. Es una comprobación previa, no un bloqueo ni un sustituto de una constraint de unicidad en SQL.

Este comando nativo prepara y elimina **su propia conexión y tabla temporales**, sin tocar tablas de la aplicación. Añade una conexión runtime llamada `validation_demo`; elige otro nombre fijo si tu aplicación ya lo reserva. Guarda el módulo completo en `app/console/commands/unique_demo_command.py`:

```python
"""Exercise uniqueness checks on an isolated SQLite connection."""

from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.console.base import BaseCommand
from orionis.database import QueryException
from orionis.database.contracts import IConnectionManager
from orionis.schemas import Schema
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.rules import Email, Unique
from orionis.schemas.validator import Schema as Validator


class NewContact(Schema):
    """Check email uniqueness against the demonstration connection."""

    email: Field[
        str,
        Email(),
        Unique("contacts", "email", connection="validation_demo"),
    ]


class ExistingContact(Schema):
    """Exclude the trusted current record from its uniqueness check."""

    email: Field[
        str,
        Unique("contacts", "email", ignore=42, connection="validation_demo"),
    ]


class OptionalContact(Schema):
    """Permit a null value without querying uniqueness."""

    email: Field[str | None, Unique("contacts", "email", connection="validation_demo")]


class UniqueDemoCommand(BaseCommand):
    """Separate validation-time prechecks from database uniqueness enforcement."""

    signature: str = "validation:unique-demo"
    description: str = "Verify Unique with temporary SQLite data."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Check synthetic records and demonstrate a persistence conflict.

        Parameters
        ----------
        manager : IConnectionManager
            Native connection registry supplied by the application.

        Returns
        -------
        int
            Zero when every isolated check succeeds; one otherwise.
        """
        checks: dict[str, bool] = {}
        with TemporaryDirectory(prefix="orionis-unique-demo-") as directory:
            manager.addConnection(
                "validation_demo",
                {
                    "driver": "sqlite",
                    "database": str(Path(directory) / "contacts.sqlite"),
                },
            )
            connection = manager.connection("validation_demo")
            try:
                await connection.statement(
                    (
                        "CREATE TABLE contacts (id INTEGER PRIMARY KEY, email TEXT "
                        "NOT NULL UNIQUE)"
                    ),
                )
                await connection.execute(
                    "INSERT INTO contacts (id, email) VALUES (:id, :email)",
                    {"id": 42, "email": "ada@example.com"},
                )
                accepted = await Validator.validate(
                    {"email": "grace@example.com"},
                    NewContact,
                )
                checks["new value"] = accepted.email == "grace@example.com"
                try:
                    await Validator.validate({"email": "ada@example.com"}, NewContact)
                except ValidationException as error:
                    checks["duplicate rejected"] = (
                        error.errors["email"][0]["rule"] == "unique"
                    )
                else:
                    checks["duplicate rejected"] = False
                current = await Validator.validate(
                    {"email": "ada@example.com"},
                    ExistingContact,
                )
                checks["trusted exclusion"] = current.email == "ada@example.com"
                checks["null skipped"] = (
                    await Validator.validate({"email": None}, OptionalContact)
                ).email is None
                first = await Validator.validate(
                    {"email": "race@example.com"},
                    NewContact,
                )
                second = await Validator.validate(
                    {"email": "race@example.com"},
                    NewContact,
                )
                checks["both prechecks pass"] = first.email == second.email
                await connection.execute(
                    "INSERT INTO contacts (email) VALUES (:email)",
                    {"email": first.email},
                )
                try:
                    await connection.execute(
                        "INSERT INTO contacts (email) VALUES (:email)",
                        {"email": second.email},
                    )
                except QueryException:
                    checks["database rejects conflict"] = True
                else:
                    checks["database rejects conflict"] = False
            finally:
                await manager.disconnect("validation_demo")
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis validation:unique-demo
```

```text
new value: OK
duplicate rejected: OK
trusted exclusion: OK
null skipped: OK
both prechecks pass: OK
database rejects conflict: OK
```

El registro actual `ignore=42` es dato de aplicación de confianza; no permitas que quien solicita excluya filas arbitrarias. `ignore_column` vale `id` por defecto. Un valor nulo omite la consulta; el tipo/default del schema sigue definiendo presencia y nulabilidad. La comprobación es una consulta de tabla sin scopes de modelos ORM. Se ejecuta en la conexión seleccionada y conserva el loop y la transacción del llamador.

Las dos comprobaciones de `race@example.com` pasan antes de insertar, reproduciendo el intervalo entre validar y persistir. La segunda inserción falla por SQL `UNIQUE`. Una operación real debe tratar el conflicto de base de datos apropiado en su límite de persistencia. Las caídas SQL y cancelaciones no son fallos de validación por duplicados. Este ejercicio corresponde a SQLite; no valida otros backends SQL.

### Reglas nativas que utilizan servicios externos

| Familia | Comportamiento real y requisitos |
| --- | --- |
| `Unique` | Espera I/O SQL en una tabla configurada; exige también la constraint correspondiente en la base de datos. |
| `ActiveUrl` | Espera resolución de hostname sin descargar ni autorizar el recurso. |
| `File`, `MimeTypes`, `Encoding`, `Image`, `Dimensions` | Utiliza objetos compatibles con uploads, no rutas del filesystem del servidor suministradas por el cliente. |

Las reglas toman prestado el upload y no lo cierran. Los lectores de contenido adaptan las llamadas síncronas `read()` mediante workers; cancelar espera a que termine una lectura activa. El matching MIME usa el content type declarado y las reglas de imagen inspeccionan cabeceras reconocidas sin decodificar la imagen completa. Aplica límites de tamaño antes de leer y conserva propiedad/limpieza en el ciclo de vida del upload HTTP. La [referencia nativa](/es/validation/constraints-and-reference) documenta medidas exactas, formatos de imagen y parámetros.

Lee un archivo pequeño cuyo tamaño ya se limitó durante la petición. La petición conserva la propiedad del archivo.

```python
import asyncio

content = await asyncio.to_thread(lambda: upload.read())
print(len(content))
```

## Reutilizar y organizar reglas

Los objetos de reglas en metadatos y sus planes compilados se reutilizan entre validaciones. Conserva solo configuración estable en una regla; usa variables locales de `enforce` para datos de petición, resultados de servicios y contadores mutables. Los constructores de reglas en declaraciones son llamadas Python normales: no reciben inyección automática del contenedor. Resuelve I/O mediante entradas de servicio soportadas o proporciona colaboradores estables deliberadamente, sin retener servicios de scope de petición en metadatos compartidos.

Los planes se cachean por tipo: declara clases reutilizables en lugar de crear una por petición. El paquete no incluye batching de consultas, una política de timeout ni ejecución paralela de todas las reglas. Cada comprobación esperada tiene coste y debe respetar la política operativa de la aplicación.

## Usar reglas fuera de HTTP

La misma llamada `await Validator.validate(payload, TargetSchema)` funciona en comandos, servicios, importaciones o adaptadores explícitos. En un event loop activo, espérala directamente; utiliza el runtime nativo solo en la entrada síncrona de un script. Una acción HTTP tipada ya valida antes de entrar: no repitas la validación allí. Consulta [integraciones de transporte](/es/validation/integrations) y [manejo de errores](/es/validation/validation-and-errors).

<!-- Retain historical section links. -->
<a id="generar-una-regla-con-el-cli"></a>
<a id="reglas-nativas-con-servicios-externos"></a>
<a id="consultar-otros-campos"></a>
