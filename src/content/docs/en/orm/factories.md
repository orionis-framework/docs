---
title: "Model factories"
description: "Define, compose and iterate factories, generate deterministic data and persist models with event and transaction control."
editUrl: true
lastUpdated: false
---

A factory constructs coherent sample models through their normal constructor. `make()` is synchronous and leaves them unsaved; `await create()` saves each model. Factories do not migrate tables, hash passwords, create relations or discover themselves. Import the factory class explicitly: `Model.factory()` is not implemented. Use the factory already belonging to the [current application](/en/orm); the complete synthetic factory below is an optional verification fixture.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Composition order

Merge order is definition → states in registration order → sequence → terminal keyword overrides. Model `fillable`, mutators and casts apply afterwards through construction; the command verifies the active boolean cast. Required columns need explicit attributes unless a usable SQL default exists. A custom cast behaves exactly as on ordinary model assignment; factories do not bypass it or transform provider values specially.

A state callback synchronously receives a detached copy of the current attributes and returns a dictionary. `Sequence(*entries)` cycles mappings or synchronous callbacks: a callback receives the absolute zero-based factory index, not the cycle position. Each factory owns that index, which advances across calls and resets on `sequence(...)`. Dictionaries and nested containers are copied between records. Count, states, sequence position and Faker state persist on the factory instance.

```python
from database.factories.factory_product_factory import FactoryProductFactory

factory = await app.build(FactoryProductFactory, seed=7)
print(factory.make(name="Preview").name)
```

## Faker and reproducibility

`self.fake` is Orionis' typed camelCase facade (`word`, `firstName`, `safeEmail`, `randomInt`). Explicit `locale="es_CO"` wins; otherwise the factory reads `app.locale` without initializing another application. Locale names are normalized and unavailable locales fall back to `en_US`. Each factory has an independent random generator; the same seed reproduces output only for the same provider versions, locale and call order. It does not guarantee database uniqueness. `clearUnique()` resets remembered values without resetting random or sequence state. See [Faker](/en/faker) for providers, optional values, custom providers and temporal timezone rules. Never treat fake values as production secrets.

## Persistence and relationships

Count one returns a model; all other counts return a `Collection`, including an empty collection for zero. `create` runs ordinary save events and raises `FactoryPersistenceException` on a veto, whereas `Model.create` can return an unsaved instance. Assignment and query errors keep their original exception types. There is **no automatic batch transaction** or bulk insert; earlier rows may survive a later failure. The command supplies a transaction on the product model's connection; [testing](/en/orm/testing) demonstrates rollback on an actual UNIQUE failure.

For related data, create the parent first, pass its key explicitly and transact on the same connection. There are no automatic `has`/`for_` factory association helpers. An asynchronous database query does not belong in synchronous `definition()`. Resolve constructor dependencies with `await app.build(MyFactory, seed=7)` or explicit constructor arguments; factories do not infer them.

## Iteration and concurrent use

`iterMake` is a synchronous generator; `iterCreate` is an asynchronous generator saving before each yield. Close partially consumed streams with `closing`/`aclosing`, as above. Closing releases the factory but does not undo saved rows. Neither is a database query cursor. Use one instance per task: overlapping generation or reconfiguration while iteration is active raises `FactoryConcurrencyException`; creating an unconsumed iterator has not started generation yet.

## Complete Factory API

<a id="factory-model"></a>

### `Factory.model: type[TModel] | None = None`

Defines the concrete Model class constructed by the factory. It is a required subclass option; the base None value is unusable. It is validated and captured by the constructor: changing model afterwards does not change an existing factory instance.


<a id="factory-init"></a>

### `__init__`

```text
__init__(*, locale: str | None=None, seed: int | None=None) -> None
```

Builds a factory with count 1, no states or sequence. locale=None uses app.locale; an unsupported locale falls back to en_US. seed=None uses entropy and an independent RNG.

```python
factory = FactoryProductFactory(seed=7)
print(factory.fake.word())
```

<a id="factory-fake"></a>

### `fake`

```text
factory.fake: Fake
```

Property returning this instance’s same Fake; not recreated for every record.

```python
factory = FactoryProductFactory(seed=7)
print(factory.fake.firstName())
```

<a id="factory-definition"></a>

### `definition`

```text
definition() -> dict[str, Any]
```

Required synchronous override returning dict[str, Any]. The base implementation raises FactoryDefinitionException.

```python
factory = FactoryProductFactory(seed=7)
values = factory.definition()
print(values["price"])  # 10
```

<a id="factory-count"></a>

### `count`

```text
count(count: int) -> Self
```

Changes the count for later calls. Accepts int >=0; bool, negative values and other types raise FactoryConfigurationException. Returns the same factory.

```python
factory = FactoryProductFactory(seed=7)
drafts = factory.count(3).make()
print(len(drafts))  # 3
```

<a id="factory-state"></a>

### `state`

```text
state(state: State) -> Self
```

Appends a copied dictionary or synchronous callback receiving detached current attributes and returning a dictionary. Returned fields merge. Async callbacks or invalid inputs raise FactoryConfigurationException; invalid results raise FactoryDefinitionException.

```python
factory = FactoryProductFactory(seed=7)
draft = factory.state({"price": 25}).make()
print(draft.price)  # 25
```

<a id="factory-sequence"></a>

### `sequence`

```text
sequence(sequence: Sequence) -> Self
```

Installs a Sequence and resets the index to zero. Non-Sequence input raises FactoryConfigurationException. Returns the same factory.

```python
factory = FactoryProductFactory(seed=7)
cycle = Sequence({"active": True}, {"active": False})
drafts = factory.count(3).sequence(cycle).make()
print([draft.active for draft in drafts])  # [True, False, True]
```

<a id="factory-clearunique"></a>

### `clearUnique`

```text
clearUnique() -> Self
```

Clears self.fake.unique history without reseeding the RNG or resetting sequence or states. Returns the same factory.

```python
factory = FactoryProductFactory(seed=7)
first = factory.fake.unique.word()
factory.clearUnique()
second = factory.fake.unique.word()
print(first, second)
```

<a id="factory-make"></a>

### `make`

```text
make(**overrides: Any) -> TModel | Collection
```

Constructs one model when count=1; otherwise returns Collection. Does not access the database or fire persistence events. Overrides take precedence over states and sequence.

```python
factory = FactoryProductFactory(seed=7)
draft = factory.make(name="Guide")
print(draft.name, draft.id)  # Guide None
```

<a id="factory-create"></a>

### `create`

```text
async create(**overrides: Any) -> TModel | Collection
```

Saves each model through await save(). Same cardinality as make; opens no transaction and does not combine inserts into bulk SQL. A veto raises FactoryPersistenceException; SQL errors propagate.

```python
factory = FactoryProductFactory(seed=7)
product = await factory.create(name="Guide")
print(product.id)
```

<a id="factory-itermake"></a>

### `iterMake`

```text
iterMake(**overrides: Any) -> Iterator[TModel]
```

Returns Iterator[TModel]. Generates attributes on advancement and keeps the factory busy until the iterator is exhausted or closed.

```python
factory = FactoryProductFactory(seed=7)
for draft in factory.count(2).iterMake():
    print(draft.name)
```

<a id="factory-itercreate"></a>

### `iterCreate`

```text
async iterCreate(**overrides: Any) -> AsyncIterator[TModel]
```

Returns AsyncIterator[TModel]. Awaits save before every yield; closing the stream releases the factory but does not roll back records already saved.

```python
factory = FactoryProductFactory(seed=7)
async for product in factory.count(2).iterCreate():
    print(product.id, product.name)
```

## Sequence

`Sequence(*entries)` requires at least one dictionary or synchronous callback. `resolve(index: int) -> dict[str, Any]` requires a nonnegative integer and returns a copy of `entries[index % len(entries)]`; callbacks receive the absolute index rather than the modulo position. The object owns no counter: every factory owns an index advancing across operations and resetting on sequence(). String keys are required and async callbacks rejected.

```python
from orionis.orm.factories import Sequence

states = Sequence({"active": True}, {"active": False})
print(states.resolve(0), states.resolve(1))
```

<a id="factory-types"></a>

### `State` / `SequenceEntry`


`State` means `dict[str, Any] | Callable[[dict[str, Any]], dict[str, Any]]`; `SequenceEntry` means `dict[str, Any] | Callable[[int], dict[str, Any]]`. They describe synchronous callbacks, without automatic awaitable conversion.
<a id="factory-errors"></a>

## Errors and reproducibility

`FactoryConfigurationException` covers invalid model/locale/seed/count/state/sequence; `FactoryDefinitionException` covers definitions or results that are not dictionaries with string keys; `FactoryConcurrencyException` indicates overlap; `FactoryPersistenceException` indicates a save veto. `FactoryDependencyException` is a public type, but this implementation imports Faker directly: it does not promise to turn Faker ImportError into that exception. All derive from `FactoryException`. Factories do not swallow query failures.

A seed reproduces a sequence for the same configuration and call order; it does not freeze results across future provider updates. Fake values are not production credentials. When a model needs a password, explicitly hash it outside definition() or pass a prepared hash as an override.

[Faker](/en/faker) · [Seeders](/en/database/seeders) · [Testing](/en/orm/testing)

## Generate the file

Generate a file only when the application lacks that factory. If one already exists, retain its model and complete `definition()` with the Faker providers and states required by the domain. This page’s synthetic models and tables are optional fixtures.
```shell
uv run orionis make:factory FactoryProductFactory --model FactoryProduct
```
The generator creates `database/factories/factory_product_factory.py` under default paths, importing `app.models.factory_product.FactoryProduct`. It creates directories but never overwrites a file. `--model`/`-m` is optional: without it, the model name derives from the factory name with `Factory` removed. Subdirectories such as `sales/OrderFactory --model sales/Order` are supported; absolute/invalid paths are rejected. Model/factory directories use resolved application paths. The generator does not create the model or table and offers no `--force`; replace its empty definition with the complete files below.

## Complete model and factory

**Optional verification fixture.** The preceding API applies to existing models and factories. This complete module only reproduces synthetic reference data; creating it is not an ORM prerequisite.
### `app/models/factory_product.py`

```python
"""Define the product used by the factory guide."""

from typing import ClassVar

from orionis.orm import Boolean, Integer, Model, String

CONNECTION = "orm_factory_demo"


class FactoryProduct(Model):
    """Represent a factory-generated product with normal assignment rules."""

    table = "demo_factory_products"
    connection = CONNECTION
    timestamps = False
    fillable: ClassVar[list[str]] = ["name", "price", "active"]
    casts: ClassVar[dict[str, str]] = {"active": "bool"}
    id = Integer().primary().autoIncrement()
    name = String(120).unique()
    price = Integer()
    active = Boolean()
```

### `database/factories/factory_product_factory.py`

```python
"""Generate mass-assignable product attributes through a typed factory."""

from app.models.factory_product import FactoryProduct
from orionis.orm.factories import Factory


class FactoryProductFactory(Factory[FactoryProduct]):
    """Define default product attributes without querying a database."""

    model = FactoryProduct

    def definition(self) -> dict[str, object]:
        """Generate the product's normal constructor payload.

        Returns
        -------
        dict[str, object]
            Assignable attributes with an explicit price and active flag.
        """
        return {"name": self.fake.word(), "price": 10, "active": True}
```

### `app/services/orm_factory_demo.py`

```python
"""Create an isolated SQLite table for factory demonstrations."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from app.models.factory_product import CONNECTION, FactoryProduct
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import Schema


@asynccontextmanager
async def factory_fixture(manager: IConnectionManager) -> AsyncIterator[None]:
    """Keep an isolated product table alive for one owning task.

    Parameters
    ----------
    manager : IConnectionManager
        Booted application's database manager.

    Yields
    ------
    None
        Make the temporary product table available to the caller.
    """
    with TemporaryDirectory(prefix="orionis-factories-") as temporary:
        if manager.hasConnection(CONNECTION):
            message = "The demonstration connection name is already registered"
            raise RuntimeError(
                message,
            )
        manager.addConnection(
            CONNECTION,
            {
                "driver": "sqlite",
                "database": str(Path(temporary) / "products.sqlite"),
            },
        )
        try:
            schema = await Schema.connection(CONNECTION)
            await schema.createFromModel(FactoryProduct)
            yield
        finally:
            FactoryProduct.flushEvents()
            await manager.disconnect(CONNECTION)
```


This factory fixture reserves its alias for one entry per application process. `disconnect()` retains the registration, so entering it again on the same manager is rejected; start the next demonstration through a fresh native CLI invocation. The separate relationship fixture supports sequential native test methods explicitly.

## Execute construction and persistence

**Optional verification fixture.** The preceding API applies to existing models and factories. This complete module only reproduces synthetic reference data; creating it is not an ORM prerequisite.
### `app/console/commands/orm_factories_command.py`

```python
"""Verify reproducible model construction and transactional persistence."""

from contextlib import aclosing, closing

from app.models.factory_product import CONNECTION, FactoryProduct
from app.services.orm_factory_demo import factory_fixture
from database.factories.factory_product_factory import FactoryProductFactory
from orionis.console.base.command import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.orm.factories import FactoryPersistenceException, Sequence
from orionis.support.facades import DB

PERSISTED_COUNT = 4
BATCH_SIZE = 3
OVERRIDE_PRICE = 25


class OrmFactoriesCommand(BaseCommand):
    """Verify factory composition, iteration and veto behavior."""

    signature = "docs:orm-factories"
    description = "Verify model factories against isolated SQLite."

    async def handle(self, manager: IConnectionManager) -> int:
        """Check unsaved models and persist an atomic product batch.

        Parameters
        ----------
        manager : IConnectionManager
            Manager injected by the application.

        Returns
        -------
        int
            Zero after every assertion succeeds.
        """
        async with factory_fixture(manager):
            factory = FactoryProductFactory(locale="es_CO", seed=7)
            products = (
                factory.count(3)
                .state({"price": 20})
                .sequence(
                    Sequence({"active": True}, {"active": False}),
                )
                .make(name="Preview", price=25)
            )
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert [product.active for product in products] == [True, False, True]  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert all(  # noqa: S101
                product.price == OVERRIDE_PRICE and product.id is None
                for product in products
            )
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await FactoryProduct.count() == 0  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert len(FactoryProductFactory().count(0).make()) == 0  # noqa: S101
            with closing(FactoryProductFactory(seed=7).count(100).iterMake()) as stream:
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert next(stream).id is None  # noqa: S101
            async with DB.transaction(CONNECTION):
                records = (
                    await FactoryProductFactory(seed=7)
                    .count(3)
                    .sequence(
                        Sequence(lambda index: {"name": f"Product {index}"}),
                    )
                    .create(active="1")
                )
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert len(records) == BATCH_SIZE  # noqa: S101
                assert all(record.active is True for record in records)  # noqa: S101
            async with aclosing(
                FactoryProductFactory().count(100).iterCreate(name="First"),
            ) as stream:
                # Assert verification outcomes; these checks do not enforce runtime
                # authorization.
                assert (await anext(stream)).id is not None  # noqa: S101
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await FactoryProduct.count() == PERSISTED_COUNT  # noqa: S101
            # Retain the model parameter required by the native event callback contract.
            FactoryProduct.registerEvent("saving", lambda model: False)  # noqa: ARG005
            unsaved = await FactoryProduct.create(
                {"name": "Veto", "price": 10, "active": True},
            )
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert unsaved.id is None  # noqa: S101
            try:
                await FactoryProductFactory().create(name="Veto")
            except FactoryPersistenceException:
                pass
            else:
                message = "A factory must report the save veto"
                raise AssertionError(message)
            # Assert verification outcomes; these checks do not enforce runtime
            # authorization.
            assert await FactoryProduct.count() == PERSISTED_COUNT  # noqa: S101
            # Print only synthetic demonstration results through the CLI output stream.
            print("factories: composition, casts, iteration and save veto verified")  # noqa: T201
        return 0
```

```shell
uv run orionis docs:orm-factories
```

```text
factories: composition, casts, iteration and save veto verified
```
