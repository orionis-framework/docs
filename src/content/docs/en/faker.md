---
title: "Faker and sample data"
description: "Generate reproducible Faker data, configure locales and seeds, use unique/optional views, extend providers and test a complete application."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Faker generates names, text, addresses, numbers and other synthetic data for tests, demonstrations and development. Orionis exposes its providers through `Fake`, a **camelCase** facade: `fake.phoneNumber()` instead of native `phone_number()`. Arguments retain their original names, such as `start_date`, `end_date` or `nb_words`.

All provider calls are **synchronous**. They generate Python values; they do not create files, tables or database records by themselves. A [factory](/en/orm/factories) uses those values to construct models; saving requires database infrastructure and an explicit persistence operation.

<a id="faker-demo"></a>

<a id="prepare-a-reproducible-project"></a>

## Inspect Faker in the existing application

Faker is included with **Orionis**. The framework lockfile selects **Faker 40.83.0**. Check your project with `uv run python -c "from importlib.metadata import version; print(version('faker'))"`. Keep your existing lockfile. To reproduce a sequence, use the same backend version, locale, call order and relevant clock inputs.

The catalog covers **695 names** across 111 locales. Orionis declares 688 provider methods (707 signatures including overloads) and exposes 7 backend helpers dynamically. The typed providers include Argentine and Venezuelan identifiers and seven Indian vehicle registration formats. For example, select `en_IN` for [`bharatSeriesLicensePlate`](/en/faker/reference/a-d#faker-bharatserieslicenseplate) and [`registrationNumber`](/en/faker/reference/q-t#faker-registrationnumber). Check the availability of each method before changing locales.

Use the service and controller below within the existing application. The later commands are optional checks; the model/factory section is a separate optional ORM integration. Neither is required to call `Fake` or serve a generated preview.

```python
from importlib.metadata import version

print(version("faker"))
```

<a id="generate-data-without-starting-the-application"></a>

## Generate data from the current service and controller

Add this function to your sample-data service, or save `app/services/customer_preview.py`. Each call owns its generator; it changes no application locale and requires no model or table:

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

Call `sample_customer(7)` from the existing controller that presents previews. This complete module shows the action in `app/http/controllers/customer_preview_controller.py`:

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

Append the route to your already registered API file and retain its access controls; avoid duplicating `/api` when supplied by a group:

```python
"""Append the synthetic preview to existing application API routes."""

from app.http.controllers.customer_preview_controller import CustomerPreviewController
from orionis.support.facades import Route


Route.get("/api/preview/customer", [CustomerPreviewController, "preview"])
```

Use your existing server and client to call `GET /api/preview/customer`. It returns `200` with `customer.name`, `email`, `phone` and `reference`; it only generates synthetic values, sending no messages and writing no SQL. The fixed seed repeats the sample within the same backend and locale. For services generating several samples, own the generator and sequence explicitly; do not use Faker for real secrets.

## Generate data in an application command

**Optional CLI verification.** Running it is not required to use the service above.

Save this complete module as `app/console/commands/docs_faker_demo_command.py`:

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

`Fake(backend)` wraps the supplied object: it does not clone it, normalize its locale or automatically detach its random generator. Here, `backend.seed_instance(7)` gives it an independent RNG before wrapping it. `fake.seedInstance(7)` also reseeds that instance. This integration boundary uses native Faker APIs; provider calls through `fake` use camelCase.

## Define the model and factory

**Optional ORM integration.** If a suitable factory already exists, use its `self.fake` and keep its model. The complete files below only reproduce the `SampleCustomerFactory` examples exactly; they are not a Faker prerequisite and create no tables.

Create the following files for the native integration. The model declares attributes but does not create a table. The factory supplies every required field and retains `note=None` when the optional provider omits it.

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


Save this consumer as `app/console/commands/docs_factory_preview_command.py`:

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

`make()` constructs models without saving. Their casts, mutators and `fillable` rules still apply. Switching to `create` would require a migrated table and a booted application; the [factory guide](/en/orm/factories) explains transactions and persistence failures. Subsequent sections import this complete factory.

## Receive a factory in a controller

**Optional ORM integration.** This second action demonstrates the fixture’s factory rather than replacing the service preview above. Use the current server and origin; the following startup command is only a reference when that process is stopped and must retain the project’s host, port and TLS.

Keep the current application's locale, timezone and debug configuration. Factory arguments such as `locale="es_CO"` apply locally without changing other services.

Keep `api="routes/api.py"` in `bootstrap/app.py`. Create `app/http/controllers/sample_data_controller.py`:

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


Add these imports and this route to `routes/api.py`, preserving other routes:

```python
"""Register the synthetic customer preview endpoint."""

from app.http.controllers.sample_data_controller import SampleDataController
from orionis.support.facades import Route


Route.get("/api/demo/faker", [SampleDataController, "show"])
```


The path explicitly declares `/api`; the route-file category does not add it. The container constructs the controller and its factory with default options, so the factory reads `app.locale`. This does not register a shared singleton for data generation.

```shell
uv run orionis serve --host 127.0.0.1 --port 8000
```

From another terminal, run `curl http://127.0.0.1:8000/api/demo/faker` or visit that URL. The response contains `locales: ["es_ES"]` and a `customer` object with `name`, `email`, `phone`, `reference`, `amount` and `note`. `amount` is an integer from 10 to 100 in steps of 5; `note` is text or `null`. Concrete values vary because this endpoint supplies no seed. No identity is generated and no SQL write occurs.

## Select locale and seed

Save as `app/console/commands/docs_locale_demo_command.py` and run `uv run orionis docs:locale-demo`:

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


Output ends with `locale normalization, fallback, validation and selection: OK`. `Factory(locale=None, seed=None)` tries to read `app.locale` from the current application without creating another application. Unusable configuration falls back to `en_US`; an explicitly unsupported string does too. Factories reject empty locales and seeds other than integers or `None`, including `bool`. These checks belong to `Factory`; wrapping a native `Faker` does not add that validation.

A direct Python script does not start bootstrap or read `.env` by itself. Use an explicit locale as these scripts do; the CLI/HTTP runtime starts the application. A factory normalizes `es-CO` to `es_CO`. A locale selects formats and providers; it does not translate arbitrary values or guarantee a national identifier provider exists.

The same seed reproduces a sequence **only with the same version, locale, arguments and call order**. Dates relative to today, custom providers consulting another clock/RNG and processes with different execution order need additional control. `seedInstance()` and `seedLocale()` do not clear unique history or reset a factory `Sequence`.

`fake.locales` returns a detached list. `fake[locale]` and `fake.unique[locale]` select an already configured locale; they do not add languages and can raise `KeyError`. A factory configures one locale. `Fake` can also wrap a multilingual backend, subject to that backend's native management, selection and RNG limitations.

## Choose data by purpose

Save as `app/console/commands/docs_provider_types_demo_command.py` and run `uv run orionis docs:provider-types-demo`:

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


Output confirms explicit conversion. `dateBetween()` returns `date`, `dateTimeBetween()` returns `datetime`, and `pydecimal()` returns `Decimal`; preserve those types for calculations or compatible columns. This JSON preview converts money to decimal text and dates to ISO, avoiding precision loss through `float`. The controller's fields already use simple JSON types.

`safeEmail()` uses example domains; do not send real messages merely because a provider returns a plausible address. `fileName()` and `filePath()` generate strings without creating resources. Synthetic identifiers, cards and accounts may satisfy formats or checksums; this does not establish a real identity, account or transaction. Use [security facilities](/en/authentication) for real passwords or tokens, rather than a reproducible sample-data generator.

### Dates and the application timezone

Create `app/console/commands/faker_clock_command.py`:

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

The locale and zone below illustrate one application's output; your command prints its current configuration. Do not change it to match these sample values.

```text
locales=['es_ES']
zone=America/Bogota
normal_unique_optional=True; explicit_none_utc=True
```

Native temporal providers accepting `tzinfo` receive the application zone when you omit that argument, including on `unique` and `optional`. `tzinfo=None` retains the native naive behavior in these examples; `tzinfo=UTC` makes the zone explicit. Methods without that parameter do not receive it. The adapter recognizes native temporal providers; a replacement custom formatter does not automatically inherit that policy. Catalog examples use explicit UTC to declare their temporal policy explicitly.

## Instance-local uniqueness

Save as `app/console/commands/docs_unique_demo_command.py` and run `uv run orionis docs:unique-demo`:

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


`fake.unique` remembers results by provider and arguments on that instance. Exhausting the population or backend attempt budget propagates `faker.exceptions.UniquenessException`. It does not query other factories or stored database rows; concurrent persistence still needs a SQL UNIQUE constraint.

`clear()` clears that view's pool without reseeding its RNG. `Factory.clearUnique()` returns the factory and clears its root view. A view produced by `excludeTypes()` initially shares history for nonexcluded types; clearing it starts independent history without automatically emptying the original view. The example verifies that distinction.

Unique-call arguments must form a hashable key: use `elements=(...)` in these examples, rather than a list. The backend converts some `list`/`dict`/`set` results for its checks, but that does not make all arguments or nested structures compatible. Do not assume every provider supports `unique`.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

factory = SampleCustomerFactory(locale="es_CO", seed=7)
print(factory.fake.unique.email())
factory.clearUnique()
print(factory.fake.unique.email())
```

## Optional values

Save as `app/console/commands/docs_optional_demo_command.py` and run `uv run orionis docs:optional-demo`:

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


`prob` is the probability of **generating the value**, not omitting it. The view returns the native result or `None`; `prob=1` always generates and `prob=0` is rejected. Faker 40.83.0 quantizes using `int(prob * 100)`: a positive probability below 1% can always produce `None`. It is not an arbitrary-precision continuous probability. A small sample also has no guaranteed exact ratio.

Columns receiving optional values must accept `None` or transform it explicitly. `prob` belongs to this view; other arguments keep the provider's names. If an executed provider fails, its exception propagates. Optional selection also consumes random state and affects later calls.

## Add or replace providers

Create `app/services/product_code_provider.py`:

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


Then save `app/console/commands/docs_custom_provider_demo_command.py`:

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

It must print `custom provider, formatter and existing views: OK`. Inside `BaseProvider`, use native `self.generator.random_int`; through the facade call `fake.productCode()`. A provider's public snake_case names are exposed as camelCase; an exact existing camelCase name wins alias collisions.

`addProvider()` accepts a compatible class or instance. `setFormatter()` installs a callable under an identifier containing no underscores and different from the reserved name `seed`; avoid names colliding with the `Fake` management API. Invalid names raise `ValueError`, and noncallables raise `TypeError`. `getFormatter()` resolves and `format()` executes, preserving the returned type.

Changes refresh subsequent lookups on existing normal, unique and optional views. They do not replace a callable reference you saved earlier or erase uniqueness history. Configure each generator before use; do not change global providers during concurrent requests. A shared generator also shares RNG and history: use owned instances per task for isolation and reproducibility.

## Test behavior without a database

Create `tests/faker/test_sample_data.py` with this complete module:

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

All six tests must pass. They use native `TestCase` and real application boot for configuration, with a new factory in every case. They contact no external services and require no tables. They check contracts and invariants without fixing a literal random name or demanding an exact percentage from a small sample. If your application registers its own `tests` command, use `uv run orionis test` for the built-in runner.

## Read the provider catalog

References [A–D](/en/faker/reference/a-d), [E–H](/en/faker/reference/e-h), [I–L](/en/faker/reference/i-l), [M–P](/en/faker/reference/m-p), [Q–T](/en/faker/reference/q-t) and [U–Z](/en/faker/reference/u-z) preserve typed overloads and distinguish availability, actual signatures and backend extensions. Not every method exists in every locale. A typed signature's `...` means the stub leaves that default unspecified; do not pass it literally.

Each page includes complete setup and explains how to execute its fragments. `dir(fake)` helps discover names for the selected locale; it does not make every editor declaration available at runtime. `image` and `xml` document optional dependencies in their entries; they are unnecessary for this page's walkthrough.

## Management and view API

The following reference fragments use the complete `SampleCustomerFactory` defined above. `unique`, `optional`, `locales` and `random` are properties, not methods. Returned provider values keep their native types.

<a id="fake-init"></a>

### `Fake.__init__`

```text
__init__(backend: object) -> None
```

Wraps a compatible backend without cloning or reseeding it; normally obtained through Factory.fake.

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

Property: returns a stable UniqueFake sharing that instance’s history.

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

Property: returns a stable OptionalFake adding the prob keyword.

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

Property: returns list[str], a copy of configured locales.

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

Property: exposes this instance’s live random.Random. Changing its state affects later generation.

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

Selects an already configured locale. Returns the same facade for its single matching backend, otherwise wraps the selected backend.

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

Registers a backend provider and invalidates cached methods. Returns None.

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

Delegate reseeding to this backend instance; the typed seed is an integer or None. Factory constructor validation is separate. Does not affect other factories’ RNGs.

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

Seeds a configured locale’s RNG without adding a locale. Returns None.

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

Resolves a callable by public camelCase name. Missing, private or snake_case names raise AttributeError.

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

Installs a callable under a valid public name and refreshes existing views. Returns None.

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

Calls the camelCase formatter with args/kwargs and returns its exact result.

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

Clear this view's seen-value pool without reseeding. A derived view starts its own history; the original view is not automatically cleared.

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

Accepts list[type] and returns a UniqueFake over the same pool, allowing repeated results of those types.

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

Selects a locale over the existing uniqueness pool and returns another view of it.

```python
from database.factories.sample_customer_factory import SampleCustomerFactory

fake = SampleCustomerFactory(locale="es_CO", seed=7).fake
view = fake.unique["es_CO"]
value = view.safeEmail()
```


`OptionalFake` adds no management methods: it inherits camelCase dispatch and backend probability selection. `dir(fake)` shows providers available in that locale. The facade rejects snake_case methods and the global seed; it exposes the documented locales and random properties, not arbitrary backend state. Provider exceptions propagate rather than becoming false values.
