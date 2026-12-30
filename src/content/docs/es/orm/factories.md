---
title: "Factories de modelos"
description: "Define, combina e itera factories, genera datos deterministas y persiste modelos con control de eventos y transacciones."
editUrl: true
lastUpdated: false
---

Una factory construye modelos de ejemplo coherentes mediante su constructor normal. `make()` es síncrono y deja los modelos sin guardar; `await create()` guarda cada uno. No migra tablas, cifra contraseñas, crea relaciones ni se descubre automáticamente. Importa la clase explícitamente: no existe `Model.factory()`. Usa la factory que ya pertenece a la [aplicación actual](/es/orm); la factory sintética completa del final es un fixture opcional de comprobación.

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Orden de composición

La mezcla sigue definición → estados en orden de registro → secuencia → argumentos finales del terminal. Después se aplican `fillable`, mutators y casts mediante el constructor; el comando verifica el cast booleano de active. Las columnas obligatorias requieren atributos explícitos salvo que exista un default SQL utilizable. Un cast personalizado funciona igual que en una asignación normal; la factory no lo omite ni transforma especialmente los valores del proveedor.

Un callback de estado recibe síncronamente una copia independiente de los atributos actuales y devuelve un diccionario. `Sequence(*entries)` alterna diccionarios o callbacks síncronos: el callback recibe el índice absoluto del factory, comenzando en cero, no la posición dentro del ciclo. Cada factory mantiene su índice, que avanza entre llamadas y se reinicia con `sequence(...)`. Los diccionarios y contenedores anidados se copian entre registros. La cantidad, estados, posición de secuencia y estado Faker permanecen en la instancia.

```python
from database.factories.factory_product_factory import FactoryProductFactory

factory = await app.build(FactoryProductFactory, seed=7)
print(factory.make(name="Preview").name)
```

## Faker y reproducibilidad

`self.fake` es la fachada tipada camelCase de Orionis (`word`, `firstName`, `safeEmail`, `randomInt`). El `locale="es_CO"` explícito prevalece; de lo contrario lee `app.locale` sin inicializar otra aplicación. Normaliza nombres y usa `en_US` si el locale no está disponible. Cada factory tiene un generador aleatorio independiente; una misma semilla reproduce valores solamente con las mismas versiones de proveedores, locale y orden de llamadas. No garantiza unicidad en la base de datos. `clearUnique()` reinicia valores recordados sin reiniciar aleatoriedad ni secuencia. Consulta [Faker](/es/faker) para proveedores, valores opcionales, proveedores personalizados y zonas horarias. Los datos falsos no son secretos de producción.

## Persistencia y relaciones

Cantidad uno devuelve un modelo; cualquier otra devuelve `Collection`, vacía para cero. `create` ejecuta eventos normales de guardado y lanza `FactoryPersistenceException` ante un veto; `Model.create` puede devolver una instancia sin guardar. Errores de asignación y consulta conservan su tipo original. **No hay transacción de lote automática** ni inserción masiva; filas anteriores pueden sobrevivir a un fallo posterior. El comando usa una transacción sobre la conexión del modelo; [testing](/es/orm/testing) demuestra rollback ante un error UNIQUE real.

Para datos relacionados crea primero el padre, pasa explícitamente su clave y usa la misma conexión transaccional. No existen helpers automáticos `has`/`for_`. Una consulta asíncrona no pertenece a `definition()` síncrono. Resuelve dependencias del constructor con `await app.build(MyFactory, seed=7)` o argumentos explícitos; la factory no las infiere.

## Iteración y concurrencia

`iterMake` es un generador síncrono; `iterCreate`, uno asíncrono que guarda antes de cada yield. Cierra streams parciales con `closing`/`aclosing` como arriba. El cierre libera la factory pero no revierte filas guardadas. Ninguno es un cursor de lectura SQL. Usa una instancia por tarea: generación simultánea o reconfiguración mientras itera lanza `FactoryConcurrencyException`; crear un iterador sin consumir todavía no inicia la generación.

## API completa de Factory

<a id="factory-model"></a>

### `Factory.model: type[TModel] | None = None`

Define la clase concreta de Model que la factory construye. Es una opción de clase obligatoria en la subclase; el valor None de la base no es utilizable. Se valida y captura en el constructor: modificar model después no cambia una instancia de factory ya creada.


<a id="factory-init"></a>

### `__init__`

```text
__init__(*, locale: str | None=None, seed: int | None=None) -> None
```

Construye una factory con cantidad 1, sin estados ni secuencia. locale=None usa app.locale; un locale no disponible vuelve a en_US. seed=None usa entropía y un RNG independiente.

```python
factory = FactoryProductFactory(seed=7)
print(factory.fake.word())
```

<a id="factory-fake"></a>

### `fake`

```text
factory.fake: Fake
```

Propiedad que devuelve el mismo Fake de esta instancia; no lo recrea en cada registro.

```python
factory = FactoryProductFactory(seed=7)
print(factory.fake.firstName())
```

<a id="factory-definition"></a>

### `definition`

```text
definition() -> dict[str, Any]
```

Override obligatorio y síncrono que devuelve dict[str, Any]. La implementación base lanza FactoryDefinitionException.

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

Cambia la cantidad para llamadas posteriores. Acepta int >=0; bool, negativos y otros tipos producen FactoryConfigurationException. Devuelve la misma factory.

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

Añade un dict copiado o callback síncrono que recibe atributos actuales separados y devuelve otro dict. Los campos devueltos se combinan. Un callable async o entrada inválida produce FactoryConfigurationException; un resultado inválido produce FactoryDefinitionException.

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

Instala una Sequence y reinicia el índice a cero. Una entrada que no sea Sequence produce FactoryConfigurationException. Devuelve la misma factory.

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

Limpia el historial de self.fake.unique, sin volver a sembrar el RNG ni reiniciar la secuencia o los estados. Devuelve la misma factory.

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

Construye un modelo si count=1; en otro caso devuelve Collection. No accede a la base ni dispara eventos de persistencia. Los overrides prevalecen sobre estados y secuencia.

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

Guarda cada modelo mediante await save(). Misma cardinalidad que make; no abre transacción ni combina las inserciones en SQL masivo. Un veto produce FactoryPersistenceException; los errores SQL se propagan.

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

Devuelve Iterator[TModel]. Crea atributos al avanzar y mantiene ocupada la factory hasta agotar o cerrar el iterador.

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

Devuelve AsyncIterator[TModel]. Espera save antes de cada yield; cerrar el stream libera la factory, pero no revierte los registros ya guardados.

```python
factory = FactoryProductFactory(seed=7)
async for product in factory.count(2).iterCreate():
    print(product.id, product.name)
```

## Sequence

`Sequence(*entries)` requiere al menos un dict o callback síncrono. `resolve(index: int) -> dict[str, Any]` exige un índice entero no negativo y devuelve una copia de `entries[index % len(entries)]`; un callback recibe el índice absoluto, no la posición módulo. El objeto no guarda un contador: cada factory conserva el suyo, que avanza entre operaciones y se reinicia al llamar sequence(). Se validan claves string y se rechazan callbacks async.

```python
from orionis.orm.factories import Sequence

states = Sequence({"active": True}, {"active": False})
print(states.resolve(0), states.resolve(1))
```

<a id="factory-types"></a>

### `State` / `SequenceEntry`


`State` equivale a `dict[str, Any] | Callable[[dict[str, Any]], dict[str, Any]]`; `SequenceEntry` a `dict[str, Any] | Callable[[int], dict[str, Any]]`. Describen callbacks síncronos; no añaden conversión automática de awaitables.
<a id="factory-errors"></a>

## Errores y reproducibilidad

`FactoryConfigurationException` cubre modelo/locale/seed/count/estado/secuencia inválidos; `FactoryDefinitionException` cubre una definición o resultado que no sea un diccionario con claves string; `FactoryConcurrencyException` indica solapamiento; `FactoryPersistenceException` indica un veto de save. `FactoryDependencyException` existe como tipo público, pero esta implementación importa Faker directamente: no promete convertir un ImportError de Faker en esa excepción. Todas derivan de `FactoryException`. Una factory no captura y descarta errores de consultas.

La semilla reproduce una secuencia para la misma configuración y orden de llamadas; no congela resultados entre futuras actualizaciones de los proveedores. Los valores simulados no son contraseñas ni credenciales de producción. Si un modelo necesita una contraseña, genera su hash explícitamente fuera de definition() o pásalo como override ya preparado.

[Faker](/es/faker) · [Seeders](/es/database/seeders) · [Testing](/es/orm/testing)

<a id="generar-el-archivo"></a>
<a id="iteración-y-uso-concurrente"></a>

## Genera el archivo

Genera un archivo únicamente si a tu aplicación le falta esa factory. Si ya existe una, conserva su modelo y completa `definition()` con los proveedores de Faker y estados que requiera tu dominio. Los modelos y tablas sintéticos de esta página son fixtures opcionales.
```shell
uv run orionis make:factory FactoryProductFactory --model FactoryProduct
```
El generador crea `database/factories/factory_product_factory.py` en las rutas predeterminadas e importa `app.models.factory_product.FactoryProduct`. Crea directorios pero nunca sobrescribe archivos. `--model`/`-m` es opcional: sin él deriva el modelo del nombre quitando `Factory`. Acepta subdirectorios como `sales/OrderFactory --model sales/Order`; rechaza rutas absolutas/inválidas. Los directorios de modelos/factories usan las rutas resueltas de la aplicación. No crea el modelo ni la tabla, ni ofrece `--force`; reemplaza la definición vacía por los archivos completos siguientes.

## Modelo y factory completos

**Fixture de comprobación opcional.** La API anterior se aplica a tus modelos y factories existentes. Este módulo completo reproduce solo los datos sintéticos de referencia; su creación no es un requisito del ORM.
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


Este fixture de factories reserva su alias para una entrada por proceso de aplicación. `disconnect()` conserva el registro y una segunda entrada con el mismo manager se rechaza; ejecuta la siguiente demostración mediante otra invocación nativa del CLI. El fixture separado de relaciones sí admite métodos de prueba secuenciales de forma explícita.

## Ejecuta construcción y persistencia

**Fixture de comprobación opcional.** La API anterior se aplica a tus modelos y factories existentes. Este módulo completo reproduce solo los datos sintéticos de referencia; su creación no es un requisito del ORM.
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
