---
title: "Faker y datos simulados"
description: "Generar datos reproducibles con Faker, configurar locales y semillas, usar vistas unique/optional, extender proveedores y probar una aplicación completa."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Faker genera nombres, textos, direcciones, números y otros datos sintéticos para pruebas, demostraciones y desarrollo. Orionis expone sus proveedores mediante `Fake`, una fachada **camelCase**: `fake.phoneNumber()` en lugar del nombre nativo `phone_number()`. Los argumentos conservan sus nombres originales, como `start_date`, `end_date` o `nb_words`.

Todas las llamadas de proveedores son **síncronas**. Generan valores de Python; no crean archivos, tablas ni registros por sí mismas. Una [factory](/es/orm/factories) utiliza estos valores para construir modelos; guardarlos requiere infraestructura de base de datos y una operación explícita de persistencia.

<a id="faker-demo"></a>

<a id="preparar-un-proyecto-reproducible"></a>

## Revisar Faker en la aplicación existente

Faker se incluye con **Orionis**. El archivo de bloqueo del framework selecciona **Faker 40.83.0**. Comprueba tu proyecto con `uv run python -c "from importlib.metadata import version; print(version('faker'))"`. Conserva el archivo de bloqueo de tu aplicación. Para reproducir una secuencia, mantén la misma versión del backend, locale, orden de llamadas y valores de reloj relevantes.

El catálogo reúne **695 nombres** en 111 locales. Orionis declara 688 métodos de proveedores (707 firmas con sobrecargas) y expone 7 auxiliares del backend de forma dinámica. Los proveedores tipados incluyen identificadores de Argentina y Venezuela y siete formatos de matriculación de vehículos de India. Por ejemplo, elige `en_IN` para [`bharatSeriesLicensePlate`](/es/faker/reference/a-d#faker-bharatserieslicenseplate) y [`registrationNumber`](/es/faker/reference/q-t#faker-registrationnumber). Comprueba la disponibilidad de cada método antes de cambiar de locale.

Genera los datos mediante los comandos nativos siguientes. Construyen valores ficticios y modelos sin guardar dentro de la aplicación actual y no requieren migraciones ni cambiar la base de datos, el locale, la zona horaria o la clave.

```python
from importlib.metadata import version

print(version("faker"))
```

<a id="primera-generación-sin-arrancar-la-aplicación"></a>

## Generar datos desde un servicio y controlador actuales

Añade esta función a tu servicio de datos de prueba, o guarda `app/services/customer_preview.py`. Cada llamada posee su generador; no altera el locale de la aplicación ni requiere un modelo o una tabla:

```python
"""Generate synthetic customer fields with an independently seeded backend."""

from faker import Faker
from orionis.orm.factories import Fake


def sample_customer(seed: int) -> dict[str, str]:
    """Create one customer using an independent seeded generator.

    Parameters
    ----------
    seed : int
        Seed used only by this generator.

    Returns
    -------
    dict of str to str
        Synthetic customer fields generated in the same call order.
    """
    backend = Faker("es_CO")
    backend.seed_instance(seed)
    fake = Fake(backend)
    return {
        "name": fake.name(),
        "email": fake.safeEmail(),
        "phone": fake.phoneNumber(),
        "reference": fake.bothify(text="SKU-####-??"),
    }
```

Desde el controlador existente que presenta previsualizaciones, llama a `sample_customer(7)`. Este módulo completo muestra la acción en `app/http/controllers/customer_preview_controller.py`:

```python
"""Preview synthetic data within the existing application's HTTP runtime."""

from app.services.customer_preview import sample_customer
from orionis.http import JSONResponse
from orionis.http.base import BaseController


PREVIEW_SEED = 7


class CustomerPreviewController(BaseController):
    """Generate customer samples without creating database models."""

    async def preview(self) -> JSONResponse:
        """Return reproducible synthetic fields from an owned generator.

        Returns
        -------
        JSONResponse
            Customer sample without an account, email delivery or SQL write.
        """
        return JSONResponse({"customer": sample_customer(PREVIEW_SEED)})
```

Añade la ruta a tu archivo API ya registrado y conserva sus controles de acceso; evita duplicar `/api` si lo aporta un grupo:

```python
"""Append the synthetic preview to existing application API routes."""

from app.http.controllers.customer_preview_controller import CustomerPreviewController
from orionis.support.facades import Route


Route.get("/api/preview/customer", [CustomerPreviewController, "preview"])
```

Usa el servidor y cliente existentes para consultar `GET /api/preview/customer`. Devuelve `200` con `customer.name`, `email`, `phone` y `reference`; solo genera valores sintéticos y no envía mensajes ni escribe en SQL. La semilla fija permite repetir la muestra dentro del mismo backend y locale. En servicios que generen varias muestras, controla explícitamente el generador y su secuencia; no uses Faker para secretos reales.

## Generar datos en un comando de aplicación

**Comprobación CLI opcional.** No necesitas ejecutarla para usar el servicio anterior.

Guarda este módulo completo como `app/console/commands/docs_faker_demo_command.py`:

```python
"""Generate reproducible customer values within the current application runtime."""

from faker import Faker
from orionis.orm.factories import Fake
from orionis.console.base import BaseCommand


def sample_customer(seed: int) -> dict[str, str]:
    """Create one customer using an independent seeded generator.

    Parameters
    ----------
    seed : int
        Seed used only by this generator.

    Returns
    -------
    dict of str to str
        Synthetic customer fields generated in the same call order.
    """
    backend = Faker("es_CO")
    backend.seed_instance(seed)
    fake = Fake(backend)
    return {
        "name": fake.name(),
        "email": fake.safeEmail(),
        "phone": fake.phoneNumber(),
        "reference": fake.bothify(text="SKU-####-??"),
    }


class DocsFakerDemoCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:faker-demo"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        first = sample_customer(7)
        second = sample_customer(7)
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert first == second  # noqa: S101
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"same_seed={first == second}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"fields={sorted(first)}")  # noqa: T201
        return 0
```


```shell
uv run orionis docs:faker-demo
```

```text
same_seed=True
fields=['email', 'name', 'phone', 'reference']
```

`Fake(backend)` envuelve el objeto recibido: no lo clona, no normaliza su locale y no independiza automáticamente su generador aleatorio. Aquí `backend.seed_instance(7)` separa su RNG antes de envolverlo. `fake.seedInstance(7)` también permite volver a fijar la semilla de esa instancia. Esta frontera de integración utiliza la API nativa de Faker; las llamadas a proveedores a través de `fake` usan camelCase.

## Definir el modelo y la factory

**Integración ORM opcional.** Si ya tienes una factory adecuada, usa su `self.fake` y conserva su modelo. Los siguientes archivos completos solo permiten reproducir exactamente los ejemplos de `SampleCustomerFactory`; no son un requisito de Faker ni crean tablas.

Para usar la integración nativa, crea los siguientes archivos. El modelo declara atributos, pero no crea una tabla. La factory prepara todos los campos que necesita y conserva `note=None` cuando el proveedor opcional lo omite.

### `app/models/sample_customer.py`

```python
"""Declare the unsaved customer used by the Faker preview."""

from typing import ClassVar

from orionis.orm import Integer, Model, String, Text


class SampleCustomer(Model):
    """Describe synthetic customer attributes without creating a table."""

    timestamps: ClassVar[bool] = False
    fillable: ClassVar[list[str]] = [
        "name",
        "email",
        "phone",
        "reference",
        "amount",
        "note",
    ]

    id = Integer().primary().autoIncrement()
    name = String(180)
    email = String(180)
    phone = String(80)
    reference = String(30)
    amount = Integer()
    note = Text().nullable()
```


### `database/factories/sample_customer_factory.py`

```python
"""Generate customer attributes through Orionis' typed Faker facade."""

from app.models.sample_customer import SampleCustomer
from orionis.orm.factories import Factory


class SampleCustomerFactory(Factory[SampleCustomer]):
    """Build coherent customer previews with no persistence by default."""

    model = SampleCustomer

    def definition(self) -> dict[str, object]:
        """Generate all assignable fields for one synthetic customer.

        Returns
        -------
        dict of str to object
            Customer fields, including a nullable note and integer amount.
        """
        return {
            "name": self.fake.name(),
            "email": self.fake.safeEmail(),
            "phone": self.fake.phoneNumber(),
            "reference": self.fake.bothify(text="SKU-####-??"),
            "amount": self.fake.randomInt(min=10, max=100, step=5),
            "note": self.fake.optional.sentence(prob=0.5),
        }
```


Guarda este consumidor como `app/console/commands/docs_factory_preview_command.py`:

```python
"""Build synthetic models without opening a database connection."""

from database.factories.sample_customer_factory import SampleCustomerFactory
from orionis.console.base import BaseCommand


class DocsFactoryPreviewCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:factory-preview"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        first = SampleCustomerFactory(locale="es_CO", seed=7).count(2).make()
        second = SampleCustomerFactory(locale="es_CO", seed=7).count(2).make()
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert [item.toDict() for item in first] == [item.toDict() for item in second]  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert all(item.id is None for item in first)  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert all(item.note is None or isinstance(item.note, str) for item in first)  # noqa: S101
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"models={len(first)}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"unsaved={all(item.id is None for item in first)}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print("reproducible=True")  # noqa: T201
        return 0
```


```shell
uv run orionis docs:factory-preview
```

```text
models=2
unsaved=True
reproducible=True
```

`make()` construye modelos sin guardar. Sus casts, mutadores y reglas `fillable` sí se aplican. No cambies a `create` esperando el mismo ejercicio: necesitarías una tabla migrada y una aplicación iniciada; la [guía de factories](/es/orm/factories) explica transacciones y errores de persistencia. Los ejemplos de las secciones siguientes importan esta factory completa.

## Recibir una factory en un controlador

**Integración ORM opcional.** Esta segunda acción muestra la factory del fixture, no sustituye el preview de servicio anterior. Usa el servidor y origen actuales; el comando de arranque siguiente solo es una referencia si ese proceso está detenido y debe conservar el host, puerto y TLS de tu proyecto.

Conserva el locale, la zona horaria y debug actuales. Usa `locale="es_CO"` en la factory cuando necesites formatos colombianos, sin cambiar la política de otros servicios.

Conserva `api="routes/api.py"` en `bootstrap/app.py`. Crea `app/http/controllers/sample_data_controller.py`:

```python
"""Return a synthetic customer through a development HTTP endpoint."""

from database.factories.sample_customer_factory import SampleCustomerFactory
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class SampleDataController(BaseController):
    """Generate one unsaved customer using an injected factory."""

    def __init__(self, factory: SampleCustomerFactory) -> None:
        """Retain the factory constructed by the application container.

        Parameters
        ----------
        factory : SampleCustomerFactory
            Factory whose locale defaults to the current application setting.

        Returns
        -------
        None
            Store the factory for this controller.
        """
        self._factory = factory

    async def show(self) -> JSONResponse:
        """Generate and serialize one customer without saving it.

        Returns
        -------
        JSONResponse
            Configured locales and synthetic customer attributes.
        """
        customer = self._factory.make()
        return JSONResponse({
            "locales": self._factory.fake.locales,
            "customer": customer.toDict(),
        })
```


Añade estas importaciones y esta ruta a `routes/api.py`, conservando las demás:

```python
"""Register the synthetic customer preview endpoint."""

from app.http.controllers.sample_data_controller import SampleDataController
from orionis.support.facades import Route


Route.get("/api/demo/faker", [SampleDataController, "show"])
```


El prefijo `/api` está declarado explícitamente; la categoría del archivo de rutas no lo añade. El contenedor construye el controlador y su factory con las opciones predeterminadas, por lo que esta lee `app.locale`. No se registra un singleton compartido para generar datos.

```shell
uv run orionis serve --host 127.0.0.1 --port 8000
```

Desde otra terminal ejecuta `curl http://127.0.0.1:8000/api/demo/faker` o abre esa URL. Recibirás `locales: ["es_ES"]` y un objeto `customer` con `name`, `email`, `phone`, `reference`, `amount` y `note`. `amount` es un entero entre 10 y 100 en pasos de 5; `note` es texto o `null`. Los valores concretos varían porque aquí no se fija una semilla. No hay identidad generada ni escritura SQL.

## Seleccionar locale y semilla

Guarda como `app/console/commands/docs_locale_demo_command.py` y ejecuta `uv run orionis docs:locale-demo`:

```python
"""Check factory locale selection within the current application runtime."""

from database.factories.sample_customer_factory import SampleCustomerFactory
from orionis.orm.factories import FactoryConfigurationException
from orionis.console.base import BaseCommand


class DocsLocaleDemoCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:locale-demo"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        first = SampleCustomerFactory(locale="es-CO", seed=7).fake
        second = SampleCustomerFactory(locale="es_CO", seed=7).fake
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert first.locales == ["es_CO"]  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert first.name() == second.name()  # noqa: S101
        first.seedInstance(12)
        first.seedLocale("es_CO", 12)
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert first["es_CO"] is first  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert SampleCustomerFactory(locale="unsupported", seed=7).fake.locales == [  # noqa: S101
            "en_US",
        ]
        for settings in ({"locale": ""}, {"seed": True}):
            try:
                SampleCustomerFactory(**settings)
            except FactoryConfigurationException:
                pass
            else:
                message = "Invalid factory configuration must fail"
                raise AssertionError(message)
        # Print only synthetic demonstration results through the CLI output stream.
        print("locale normalization, fallback, validation and selection: OK")  # noqa: T201
        return 0
```


La salida termina en `locale normalization, fallback, validation and selection: OK`. `Factory(locale=None, seed=None)` intenta leer `app.locale` de la aplicación actual, sin crear otra aplicación. Sin configuración utilizable utiliza `en_US`; una cadena explícita no soportada también cae a `en_US`. Las factories rechazan un locale vacío y una semilla que no sea entero o `None`, incluido `bool`. Estos controles pertenecen a `Factory`; envolver un `Faker` nativo no añade esa validación.

Un script Python directo no inicia bootstrap ni lee por sí mismo el `.env`. Usa un locale explícito como en los scripts; el CLI/HTTP sí arranca la aplicación. `es-CO` se normaliza a `es_CO` en la factory. Un locale selecciona formatos y proveedores, no traduce arbitrariamente cualquier dato ni garantiza que exista un identificador nacional.

La misma semilla reproduce la secuencia **solo con la misma versión, locale, argumentos y orden de llamadas**. Las fechas relativas a hoy, proveedores personalizados que consulten otro reloj/RNG y procesos con diferente orden de ejecución requieren control adicional. `seedInstance()` y `seedLocale()` no limpian el historial de únicos ni reinician una `Sequence` de factory.

`fake.locales` devuelve una lista separada. `fake[locale]` y `fake.unique[locale]` seleccionan un locale ya configurado; no agregan idiomas y pueden lanzar `KeyError`. Una factory configura un solo locale. `Fake` también puede envolver un backend multilingüe, sujeto a las limitaciones nativas de ese backend para gestión, selección y RNG.

## Elegir datos por su propósito

Guarda como `app/console/commands/docs_provider_types_demo_command.py` y ejecuta `uv run orionis docs:provider-types-demo`:

```python
"""Keep provider return types explicit when assembling a JSON preview."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from database.factories.sample_customer_factory import SampleCustomerFactory
from orionis.console.base import BaseCommand


class DocsProviderTypesDemoCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:provider-types-demo"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        fake = SampleCustomerFactory(locale="en_US", seed=7).fake
        price = fake.pydecimal(left_digits=3, right_digits=2, positive=True)
        day = fake.dateBetween(start_date=date(2020, 1, 1), end_date=date(2020, 1, 31))
        instant = fake.dateTimeBetween(
            start_date=datetime(2020, 1, 1, tzinfo=UTC),
            end_date=datetime(2020, 1, 2, tzinfo=UTC),
            tzinfo=UTC,
        )
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert isinstance(price, Decimal)  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert instant.tzinfo is UTC  # noqa: S101
        preview = {
            "price": str(price),
            "day": day.isoformat(),
            "instant": instant.isoformat(),
            "file_name": fake.fileName(extension="pdf"),
            "status": fake.randomElement(elements=("draft", "published")),
        }
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert isinstance(json.dumps(preview), str)  # noqa: S101
        # Print only synthetic demonstration results through the CLI output stream.
        print("Decimal/date/datetime converted explicitly; no file was created")  # noqa: T201
        return 0
```


La salida confirma la conversión explícita. `dateBetween()` devuelve `date`, `dateTimeBetween()` devuelve `datetime` y `pydecimal()` devuelve `Decimal`; conserva esos tipos para cálculos o columnas compatibles. Para este JSON convertimos dinero a texto decimal y fechas a ISO, evitando perder precisión mediante `float`. Los datos del controlador ya son tipos JSON simples.

`safeEmail()` usa dominios de ejemplo; no envíes mensajes reales solo porque un proveedor devuelve una dirección plausible. `fileName()` y `filePath()` generan cadenas, sin crear recursos. Identificadores, tarjetas y cuentas simulados pueden cumplir un formato o checksum; eso no acredita una identidad, una cuenta ni una operación real. Para contraseñas o tokens reales utiliza mecanismos de [seguridad](/es/authentication), no un generador reproducible de datos.

### Fechas y zona horaria de la aplicación

Crea `app/console/commands/faker_clock_command.py`:

```python
"""Check application locale and timezone through the native command runtime."""

from datetime import UTC
from database.factories.sample_customer_factory import SampleCustomerFactory
from orionis.console.base import BaseCommand
from orionis.support.facades import DateTime


class FakerClockCommand(BaseCommand):
    """Compare implicit application timezones with explicit provider arguments."""

    signature: str = "faker:clock"
    description: str = "Verify Faker locale and timezone selection."
    timestamps: bool = False

    async def handle(self) -> int:
        """Generate temporal values after the application has booted.

        Returns
        -------
        int
            Zero after validating the configured zone on all three views.
        """
        fake = SampleCustomerFactory(seed=7).fake
        zone = DateTime.getZoneInfo()
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert fake.dateTime().tzinfo == zone  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert fake.unique.dateTime().tzinfo == zone  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert fake.optional.dateTime(prob=1).tzinfo == zone  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert fake.dateTime(tzinfo=None).tzinfo is None  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert fake.dateTime(tzinfo=UTC).tzinfo is UTC  # noqa: S101
        self.writeLine(f"locales={fake.locales}")
        self.writeLine(f"zone={zone.key}")
        self.writeLine("normal_unique_optional=True; explicit_none_utc=True")
        return 0
```


```shell
uv run orionis faker:clock
```

El locale y la zona siguientes ilustran la salida de una aplicación; tu comando imprime su configuración actual. No la cambies para reproducir estos valores de muestra.

```text
locales=['es_ES']
zone=America/Bogota
normal_unique_optional=True; explicit_none_utc=True
```

Los proveedores temporales nativos que aceptan `tzinfo` reciben la zona de la aplicación cuando omites el argumento; también ocurre en `unique` y `optional`. `tzinfo=None` conserva el comportamiento nativo sin zona en los ejemplos anteriores; `tzinfo=UTC` lo hace explícito. No se añade `tzinfo` a métodos que no lo acepten. La adaptación reconoce proveedores temporales nativos; un formatter personalizado que los sustituya no hereda automáticamente esa política. El catálogo usa UTC explícito para funcionar como script sin depender de bootstrap.

## Unicidad de una instancia

Guarda como `app/console/commands/docs_unique_demo_command.py` y ejecuta `uv run orionis docs:unique-demo`:

```python
"""Verify uniqueness pools and distinguish them from database constraints."""

from database.factories.sample_customer_factory import SampleCustomerFactory
from faker.exceptions import UniquenessException
from orionis.console.base import BaseCommand

ONLY_UNIQUE_VALUE = 7


class DocsUniqueDemoCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:unique-demo"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        fake = SampleCustomerFactory(locale="en_US", seed=7).fake
        unique = fake.unique
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert unique.randomElement(elements=("one",)) == "one"  # noqa: S101
        try:
            unique.randomElement(elements=("one",))
        except UniquenessException:
            # Print only synthetic demonstration results through the CLI output stream.
            print("exhaustion=UniquenessException")  # noqa: T201
        else:
            message = "The one-value population must be exhausted"
            raise AssertionError(message)
        derived = unique.excludeTypes([int])
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert derived.randomElement(elements=(7,)) == ONLY_UNIQUE_VALUE  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert derived.randomElement(elements=(7,)) == ONLY_UNIQUE_VALUE  # noqa: S101
        derived.clear()
        try:
            unique.randomElement(elements=("one",))
        except UniquenessException:
            # Print only synthetic demonstration results through the CLI output stream.
            print("derived_clear_preserves_original=True")  # noqa: T201
        else:
            message = "Clearing the derived pool must not clear the original"
            raise AssertionError(
                message,
            )
        unique.clear()
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert unique.randomElement(elements=("one",)) == "one"  # noqa: S101
        try:
            unique.randomElement(elements=["one"])
        except TypeError:
            # Print only synthetic demonstration results through the CLI output stream.
            print("unhashable_arguments=TypeError")  # noqa: T201
        else:
            message = "Unique call arguments must support hashing"
            raise AssertionError(message)
        return 0
```


`fake.unique` recuerda resultados por proveedor y argumentos en esa instancia. Al agotar la población o el número de intentos del backend, propaga `faker.exceptions.UniquenessException`. No consulta otras factories ni filas de una base de datos; sigue siendo necesaria una restricción SQL UNIQUE para persistencia concurrente.

`clear()` limpia el pool de esa vista, sin reiniciar el RNG. `Factory.clearUnique()` devuelve la factory y limpia su vista raíz. Una vista creada por `excludeTypes()` comparte inicialmente el historial para los tipos no excluidos; al limpiarla comienza un historial independiente y no vacía automáticamente la vista original. El ejemplo comprueba esa diferencia.

Los argumentos de una llamada única deben poder formar una clave hashable: usa `elements=(...)` en estos ejemplos, no una lista. El backend convierte algunos resultados `list`/`dict`/`set` para sus controles, pero eso no convierte automáticamente todos los argumentos o estructuras anidadas en compatibles. No presupongas que cualquier proveedor admite `unique`.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

factory = SampleCustomerFactory(locale="es_CO", seed=7)
print(factory.fake.unique.email())
factory.clearUnique()
print(factory.fake.unique.email())
```

## Valores opcionales

Guarda como `app/console/commands/docs_optional_demo_command.py` y ejecuta `uv run orionis docs:optional-demo`:

```python
"""Check optional values without relying on a random success rate."""

from database.factories.sample_customer_factory import SampleCustomerFactory
from orionis.console.base import BaseCommand


class DocsOptionalDemoCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:optional-demo"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert isinstance(fake.optional.word(prob=1), str)  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert all(fake.optional.word(prob=0.001) is None for _ in range(10))  # noqa: S101
        try:
            fake.optional.word(prob=0)
        except ValueError:
            # Print only synthetic demonstration results through the CLI output stream.
            print("prob_zero=ValueError")  # noqa: T201
        else:
            message = "A zero probability must be rejected"
            raise AssertionError(message)
        # Print only synthetic demonstration results through the CLI output stream.
        print("prob_one=always_present")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print("sub_percent_probability=omitted_by_backend_quantization")  # noqa: T201
        return 0
```


`prob` representa la probabilidad de **generar el valor**, no de omitirlo. La vista devuelve el resultado nativo o `None`; `prob=1` siempre genera y `prob=0` se rechaza. Faker 40.83.0 cuantiza mediante `int(prob * 100)`: una probabilidad positiva menor del 1 % puede producir siempre `None`. No la utilices como una probabilidad continua de precisión arbitraria. Un conjunto pequeño tampoco tiene garantizada una proporción exacta.

Las columnas que reciban valores opcionales deben admitir `None` o transformarlo explícitamente. `prob` pertenece a esta vista; los demás argumentos mantienen los nombres del proveedor. Si el proveedor se ejecuta y falla, su excepción se propaga. La selección opcional también consume estado aleatorio y afecta las llamadas posteriores.

## Añadir o reemplazar proveedores

Crea `app/services/product_code_provider.py`:

```python
"""Define a custom Faker provider and a deterministic replacement formatter."""

from faker.providers import BaseProvider


class ProductCodeProvider(BaseProvider):
    """Generate product codes using the selected backend's random generator."""

    def productCode(self, prefix: str = "P") -> str:
        """Build a product code with a four-digit synthetic suffix.

        Parameters
        ----------
        prefix : str, optional
            Prefix to place before the generated number.

        Returns
        -------
        str
            Prefixed synthetic product code.
        """
        return f"{prefix}-{self.generator.random_int(min=1000, max=9999)}"


def fixed_product_code(prefix: str = "P") -> str:
    """Return a deterministic replacement product code.

    Parameters
    ----------
    prefix : str, optional
        Prefix to place before the fixed suffix.

    Returns
    -------
    str
        Stable code for the formatter replacement exercise.
    """
    return f"{prefix}-FIXED"
```


Después guarda `app/console/commands/docs_custom_provider_demo_command.py`:

```python
"""Verify provider registration and formatter replacement on existing views."""

from app.services.product_code_provider import ProductCodeProvider, fixed_product_code
from database.factories.sample_customer_factory import SampleCustomerFactory
from orionis.console.base import BaseCommand


class DocsCustomProviderDemoCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:custom-provider-demo"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
        unique = fake.unique
        optional = fake.optional
        fake.addProvider(ProductCodeProvider)
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert fake.productCode(prefix="SKU").startswith("SKU-")  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert fake.format("productCode", prefix="SKU").startswith("SKU-")  # noqa: S101
        fake.setFormatter("productCode", fixed_product_code)
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert fake.getFormatter("productCode")(prefix="SKU") == "SKU-FIXED"  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert optional.productCode(prefix="SKU", prob=1) == "SKU-FIXED"  # noqa: S101
        unique.clear()
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert unique.productCode(prefix="SKU") == "SKU-FIXED"  # noqa: S101
        # Print only synthetic demonstration results through the CLI output stream.
        print("custom provider, formatter and existing views: OK")  # noqa: T201
        return 0
```


```shell
uv run orionis docs:custom-provider-demo
```

Debe imprimir `custom provider, formatter and existing views: OK`. Dentro de `BaseProvider` se usa la API nativa `self.generator.random_int`; desde la fachada se llama `fake.productCode()`. Los nombres públicos snake_case de un proveedor se exponen en camelCase; un nombre que ya coincide exactamente tiene prioridad en una colisión de aliases.

`addProvider()` acepta una clase o instancia compatible. `setFormatter()` instala un callable bajo un identificador sin guiones bajos ni el nombre reservado `seed`; no uses nombres que colisionen con la API de gestión de `Fake`. Un nombre inválido produce `ValueError` y un formatter no invocable, `TypeError`. `getFormatter()` resuelve y `format()` ejecuta, conservando el tipo retornado.

Los cambios refrescan búsquedas posteriores en vistas normal, única y opcional ya obtenidas, pero no sustituyen una referencia a un callable que hubieras guardado antes ni borran el historial de únicos. Configura cada generador antes de usarlo; no cambies proveedores globales durante peticiones concurrentes. Un generador compartido también comparte RNG e historial: usa instancias propias por tarea cuando necesites aislamiento y reproducibilidad.

## Probar el comportamiento sin base de datos

Crea `tests/faker/test_sample_data.py` con este módulo completo:

```python
"""Verify Faker previews with native application-aware tests and no database."""

from app.services.product_code_provider import ProductCodeProvider, fixed_product_code
from database.factories.sample_customer_factory import SampleCustomerFactory
from faker.exceptions import UniquenessException
from orionis.orm.factories import FactoryConfigurationException
from orionis.support.facades import DateTime
from orionis.test import TestCase


class TestSampleData(TestCase):
    """Check deterministic values and provider boundaries in isolation."""

    def testIndependentSeeds(self) -> None:
        """Reproduce the same provider sequence using separate generators.

        Returns
        -------
        None
            Assert matching values and independent random generators.
        """
        first = SampleCustomerFactory(locale="es_CO", seed=7).fake
        second = SampleCustomerFactory(locale="es_CO", seed=7).fake
        self.assertIsNot(first.random, second.random)
        self.assertEqual(first.name(), second.name())
        second_state = second.random.getstate()
        first.name()
        self.assertEqual(second.random.getstate(), second_state)

    def testUnsavedFactoryModels(self) -> None:
        """Construct two deterministic customers without persisting them.

        Returns
        -------
        None
            Assert identity absence and matching visible attributes.
        """
        first = SampleCustomerFactory(locale="es_CO", seed=7).count(2).make()
        second = SampleCustomerFactory(locale="es_CO", seed=7).count(2).make()
        self.assertEqual([row.toDict() for row in first], [row.toDict() for row in second])
        self.assertTrue(all(row.id is None for row in first))

    def testUniquePool(self) -> None:
        """Exhaust and reset a single-value uniqueness pool.

        Returns
        -------
        None
            Assert exhaustion and reuse after clearing this pool.
        """
        fake = SampleCustomerFactory(locale="en_US", seed=7).fake
        self.assertEqual(fake.unique.randomElement(elements=("one",)), "one")
        with self.assertRaises(UniquenessException):
            fake.unique.randomElement(elements=("one",))
        fake.unique.clear()
        self.assertEqual(fake.unique.randomElement(elements=("one",)), "one")

    def testOptionalBoundaries(self) -> None:
        """Check deterministic optional boundaries rather than sample ratios.

        Returns
        -------
        None
            Assert the backend's valid and invalid probability boundaries.
        """
        fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
        self.assertIsInstance(fake.optional.word(prob=1), str)
        with self.assertRaises(ValueError):
            fake.optional.word(prob=0)

    def testApplicationTimezone(self) -> None:
        """Use the booted application's timezone when the argument is omitted.

        Returns
        -------
        None
            Assert timezone inheritance and an explicit naive override.
        """
        fake = SampleCustomerFactory(seed=7).fake
        self.assertEqual(fake.dateTime().tzinfo, DateTime.getZoneInfo())
        self.assertIsNone(fake.dateTime(tzinfo=None).tzinfo)

    def testProviderReplacementAndConfiguration(self) -> None:
        """Refresh provider views and reject invalid factory configuration.

        Returns
        -------
        None
            Assert the custom formatter and factory-specific seed validation.
        """
        fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
        optional = fake.optional
        fake.addProvider(ProductCodeProvider)
        fake.setFormatter("productCode", fixed_product_code)
        self.assertEqual(optional.productCode(prefix="SKU", prob=1), "SKU-FIXED")
        with self.assertRaises(FactoryConfigurationException):
            SampleCustomerFactory(seed=True)
```


```shell
uv run orionis tests --start-dir tests/faker --file-pattern test_sample_data.py --no-panel
```

Los seis tests deben pasar. Utilizan el `TestCase` nativo y el arranque real para configuración, con una factory nueva en cada caso. No contactan servicios externos ni requieren tablas. Comprueban contratos e invariantes, sin fijar un nombre aleatorio literal ni exigir un porcentaje exacto a una muestra pequeña. Si tu aplicación registra un comando propio `tests`, utiliza `uv run orionis test` para el runner incorporado.

## Leer el catálogo de proveedores

La referencia [A–D](/es/faker/reference/a-d), [E–H](/es/faker/reference/e-h), [I–L](/es/faker/reference/i-l), [M–P](/es/faker/reference/m-p), [Q–T](/es/faker/reference/q-t) y [U–Z](/es/faker/reference/u-z) conserva los overloads tipados y distingue disponibilidad, firmas reales y extensiones del backend. No todos los métodos existen en todos los locales. Los valores `...` de una firma tipada indican un default no especificado por el stub; no debes pasarlos literalmente.

Cada página contiene un setup completo y explica cómo ejecutar sus fragmentos. `dir(fake)` ayuda a descubrir nombres del locale seleccionado; no transforma todas las declaraciones del editor en métodos disponibles. `image` y `xml` documentan sus dependencias opcionales en sus entradas; no son necesarias para el recorrido de esta página.

## API de gestión y vistas

Los fragmentos de referencia siguientes utilizan la `SampleCustomerFactory` completa definida arriba. `unique`, `optional`, `locales` y `random` son propiedades, no métodos. Los proveedores conservan sus tipos nativos.

<a id="fake-init"></a>

### `Fake.__init__`

```text
__init__(backend: object) -> None
```

Envuelve un backend compatible. No copia ni siembra el backend; normalmente se obtiene de Factory.fake.

```python
from faker import Faker
from orionis.orm.factories import Fake

backend = Faker("en_US")
backend.seed_instance(7)
fake = Fake(backend)
assert isinstance(fake.name(), str)
```

<a id="fake-unique"></a>

### `Fake.unique`

```text
Fake.unique: UniqueFake
```

Propiedad: devuelve una UniqueFake estable que comparte el historial de esa instancia.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
value = fake.unique.safeEmail()
```

<a id="fake-optional"></a>

### `Fake.optional`

```text
Fake.optional: OptionalFake
```

Propiedad: devuelve una OptionalFake estable que añade el keyword prob.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
value = fake.optional.sentence(prob=0.8)
```

<a id="fake-locales"></a>

### `Fake.locales`

```text
Fake.locales: list[str]
```

Propiedad: devuelve list[str] con una copia de los locales configurados.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
locales = fake.locales
assert "es_CO" in locales
```

<a id="fake-random"></a>

### `Fake.random`

```text
Fake.random: Random
```

Propiedad: expone el random.Random vivo de esta instancia. Cambiar su estado modifica las generaciones siguientes.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
value = fake.random.randint(1, 6)
```

<a id="fake-getitem"></a>

### `Fake.__getitem__`

```text
__getitem__(locale: str) -> Fake
```

Selecciona un locale ya configurado. Si coincide con su backend único devuelve la misma fachada; en otro caso envuelve el backend seleccionado.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
selected = fake["es_CO"]
value = selected.city()
```

<a id="fake-addprovider"></a>

### `Fake.addProvider`

```text
addProvider(provider: object) -> None
```

Registra un proveedor en el backend e invalida los métodos cacheados. Devuelve None.

```python
from app.services.product_code_provider import ProductCodeProvider
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
fake.addProvider(ProductCodeProvider)
value = fake.productCode(prefix="SKU")
```

<a id="fake-seedinstance"></a>

### `Fake.seedInstance`

```text
seedInstance(seed: int | None=None) -> None
```

Delega la semilla al backend de esta instancia; el contrato tipado admite entero o None. La validación del constructor de Factory es independiente. No afecta el RNG de otras factories.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
fake.seedInstance(7)
value = fake.name()
```

<a id="fake-seedlocale"></a>

### `Fake.seedLocale`

```text
seedLocale(locale: str, seed: int | None=None) -> None
```

Siembra el RNG de un locale configurado; no incorpora locales nuevos. Devuelve None.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
fake.seedLocale("es_CO", 7)
value = fake.name()
```

<a id="fake-getformatter"></a>

### `Fake.getFormatter`

```text
getFormatter(name: str) -> Callable[..., Any]
```

Resuelve un callable por su nombre público camelCase. Un nombre ausente, privado o snake_case produce AttributeError.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
formatter = fake.getFormatter("safeEmail")
value = formatter()
```

<a id="fake-setformatter"></a>

### `Fake.setFormatter`

```text
setFormatter(name: str, formatter: Callable[..., Any]) -> None
```

Instala un callable con nombre público válido y refresca las vistas existentes. Devuelve None.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
fake.setFormatter("productCode", lambda prefix="P": f"{prefix}-EXAMPLE")
assert fake.productCode(prefix="SKU") == "SKU-EXAMPLE"
```

<a id="fake-format"></a>

### `Fake.format`

```text
format(formatter: str, *args: Any, **kwargs: Any) -> Any
```

Invoca el formatter camelCase con args/kwargs y devuelve exactamente su resultado.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
value = fake.format("randomInt", min=1, max=5)
```

<a id="uniquefake-clear"></a>

### `UniqueFake.clear`

```text
clear() -> None
```

Limpia el pool de esta vista sin cambiar la semilla. Limpiar una vista derivada inicia su propio historial y no vacía automáticamente la vista original.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
fake.unique.clear()
value = fake.unique.randomInt(min=1, max=5)
```

<a id="uniquefake-excludetypes"></a>

### `UniqueFake.excludeTypes`

```text
excludeTypes(types: list[type]) -> UniqueFake
```

Recibe list[type] y devuelve una UniqueFake sobre el mismo pool permitiendo repetir los tipos indicados.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
view = fake.unique.excludeTypes([int])
assert view.randomElement(elements=(7,)) == 7
assert view.randomElement(elements=(7,)) == 7
```

<a id="uniquefake-getitem"></a>

### `UniqueFake.__getitem__`

```text
__getitem__(locale: str) -> UniqueFake
```

Selecciona el locale sobre el pool de unicidad existente y devuelve otra vista de ese pool.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
view = fake.unique["es_CO"]
value = view.safeEmail()
```


`OptionalFake` no añade métodos de gestión propios: hereda el despacho camelCase y la selección probabilística del backend. `dir(fake)` ayuda a consultar qué proveedores tiene ese locale. La fachada rechaza acceso a métodos snake_case y al seed global; expone las propiedades públicas locales y random documentadas, no el estado arbitrario del backend. Las excepciones del proveedor se propagan sin transformarse en valores falsos.
