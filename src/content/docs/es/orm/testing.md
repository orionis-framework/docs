---
title: "Probar Database y ORM"
description: "Módulos ejecutables con TestCase nativo, SQLite aislado y pruebas completas de persistencia."
editUrl: true
lastUpdated: false
---

Usa `orionis.test.TestCase`, subclase de `unittest.IsolatedAsyncioTestCase` integrada con la aplicación. Cada método tiene un loop aislado, pero la aplicación y sus singletons siguen compartidos. **No hay rollback automático**, transacción, actualización de fixtures ni scope DI por método. Estas pruebas poseen explícitamente bases SQLite temporales; no ejecutan migraciones reales de la aplicación ni cambian su conexión predeterminada.

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Crea y ejecuta las pruebas

Esta comprobación opcional se ejecuta dentro de tu aplicación existente con el runner nativo; no necesitas ejecutar las migraciones, seeders ni commands de la introducción. Copia el helper completo `app/services/orm_relationship_demo.py` de [relaciones](/es/orm/relationships#modelos-completos-de-ejemplo), más el modelo, factory y `app/services/orm_factory_demo.py` de [factories](/es/orm/factories#modelo-y-factory-completos). Definen todos los modelos, tablas, FK y defaults usados a continuación. No se presupone un modelo `User`. Crea este módulo:
### `tests/orm/test_orm_reference.py`

```python
"""Verify ORM persistence using native application-aware test cases."""

from app.models.factory_product import CONNECTION as FACTORY_CONNECTION, FactoryProduct
from app.services.orm_factory_demo import factory_fixture
from app.services.orm_relationship_demo import (
    CONNECTION,
    Player,
    Profile,
    Tag,
    Team,
    relation_fixture,
)
from database.factories.factory_product_factory import FactoryProductFactory
from orionis.database import QueryException
from orionis.database.contracts import IConnectionManager
from orionis.orm.factories import FactoryPersistenceException, Sequence
from orionis.support.facades import DB
from orionis.test import TestCase


class TestOrmReference(TestCase):
    """Check owned SQLite fixtures through the actual ORM and database driver."""

    async def testCrudAndRelationships(self, manager: IConnectionManager) -> None:
        """Verify model writes, dirty state and the four relationship kinds.

        Parameters
        ----------
        manager : IConnectionManager
            Manager injected into this selected test method.

        Returns
        -------
        None
            Assert the persisted records and their relationships.
        """
        async with relation_fixture(manager):
            team = await Team.create({"name": "Orion"})
            team.name = "Updated"
            # Use the native Orionis TestCase assertion API.
            self.assertTrue(team.isDirty("name"))  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertTrue(await team.save())  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertFalse(team.isDirty())  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual((await Team.findOrFail(team.id)).name, "Updated")  # noqa: PT009
            await team.profile().create({"motto": "Build together"})
            player = await team.players().create({"name": "Ada"})
            tag = await Tag.create({"name": "Python"})
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await team.tags().attach(tag), 1)  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual((await player.team()).id, team.id)  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual((await team.profile()).motto, "Build together")  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await team.players().count(), 1)  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual([row.id for row in await team.tags()], [tag.id])  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertTrue(await player.delete())  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertIsNone(await Player.find(player.id))  # noqa: PT009

    async def testEagerCacheAndAbsence(self, manager: IConnectionManager) -> None:
        """Verify cached collections and a loaded missing singular result.

        Parameters
        ----------
        manager : IConnectionManager
            Manager injected into this selected test method.

        Returns
        -------
        None
            Assert the loaded results without implicit serialization.
        """
        async with relation_fixture(manager):
            team = await Team.create({"name": "Empty"})
            loaded = await Team.withRelations("players", "profile", "tags").findOrFail(
                team.id,
            )
            # Use the native Orionis TestCase assertion API.
            self.assertTrue(loaded.relationLoaded("profile"))  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertIsNone(loaded.getRelation("profile"))  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(len(loaded.getRelation("players")), 0)  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertNotIn("players", loaded.toDict())  # noqa: PT009

    async def testConstraintsAndScopedPivot(self, manager: IConnectionManager) -> None:
        """Verify real foreign keys, unique profiles and parent-scoped detachment.

        Parameters
        ----------
        manager : IConnectionManager
            Manager injected into this selected test method.

        Returns
        -------
        None
            Assert database failures and unaffected related records.
        """
        async with relation_fixture(manager):
            first = await Team.create({"name": "First"})
            second = await Team.create({"name": "Second"})
            await first.profile().create({"motto": "One"})
            # Use the native Orionis TestCase exception assertion API.
            with self.assertRaises(QueryException):  # noqa: PT027
                await first.profile().create({"motto": "Duplicate"})
            # Use the native Orionis TestCase exception assertion API.
            with self.assertRaises(QueryException):  # noqa: PT027
                await Profile.create({"team_id": 999, "motto": "Missing parent"})
            tag = await Tag.create({"name": "Shared"})
            await first.tags().attach(tag)
            await second.tags().attach(tag)
            # Use the native Orionis TestCase exception assertion API.
            with self.assertRaises(QueryException):  # noqa: PT027
                await first.tags().attach(tag)
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await first.tags().detach(), 1)  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await second.tags().count(), 1)  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await Tag.count(), 1)  # noqa: PT009

    async def testTransactionRollback(self, manager: IConnectionManager) -> None:
        """Roll back a team and child in the transaction's owning task.

        Parameters
        ----------
        manager : IConnectionManager
            Manager injected into this selected test method.

        Returns
        -------
        None
            Assert that neither write survives the propagated error.
        """
        async with relation_fixture(manager):
            # Use the native Orionis TestCase exception assertion API.
            with self.assertRaisesRegex(RuntimeError, "abort batch"):  # noqa: PT027
                async with DB.transaction(CONNECTION):
                    team = await Team.create({"name": "Rollback"})
                    await team.players().create({"name": "Ada"})
                    message = "abort batch"
                    raise RuntimeError(message)
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await Team.count(), 0)  # noqa: PT009
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await Player.count(), 0)  # noqa: PT009

    async def testFactoryRollbackAndVeto(self, manager: IConnectionManager) -> None:
        """Verify an atomic factory failure and an explicit save veto.

        Parameters
        ----------
        manager : IConnectionManager
            Manager injected into this selected test method.

        Returns
        -------
        None
            Assert that the batch and veto leave no products.
        """
        async with factory_fixture(manager):
            preview = FactoryProductFactory(seed=7).make(name="Preview")
            # Use the native Orionis TestCase assertion API.
            self.assertIsNone(preview.id)  # noqa: PT009
            # Use the native Orionis TestCase exception assertion API.
            with self.assertRaises(QueryException):  # noqa: PT027
                async with DB.transaction(FACTORY_CONNECTION):
                    await (
                        FactoryProductFactory()
                        .count(2)
                        .sequence(
                            Sequence({"name": "Duplicate"}),
                        )
                        .create()
                    )
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await FactoryProduct.count(), 0)  # noqa: PT009
            # Retain the model parameter required by the native event callback contract.
            FactoryProduct.registerEvent("saving", lambda model: False)  # noqa: ARG005
            # Use the native Orionis TestCase exception assertion API.
            with self.assertRaises(FactoryPersistenceException):  # noqa: PT027
                await FactoryProductFactory().create(name="Blocked")
            # Use the native Orionis TestCase assertion API.
            self.assertEqual(await FactoryProduct.count(), 0)  # noqa: PT009
```

```shell
uv run orionis tests --start-dir tests/orm --file-pattern test_orm_reference.py --no-panel
```
El módulo seleccionado ejecuta **5 pruebas**; todas las aserciones deben pasar. `make:test orm/orm_reference` puede generar el stub inicial, pero reemplaza el placeholder omitido en lugar de contarlo como prueba de persistencia aprobada. El generador crea directorios y nunca sobrescribe archivos. El descubrimiento funciona sin inicializadores de paquete adicionales.

## Qué verifica cada prueba

| Prueba | Comportamiento comprobado |
| --- | --- |
| `testCrudAndRelationships` | Dirty state, guardar/leer/eliminar y los cuatro tipos de relación. |
| `testEagerCacheAndAbsence` | Colección vacía, `None` cargado y serialización explícita. |
| `testConstraintsAndScopedPivot` | FK real, perfil único, rechazo de pivot duplicado, detach limitado al padre y conservación del relacionado. |
| `testTransactionRollback` | Padre e hijo revierten juntos después de un error. |
| `testFactoryRollbackAndVeto` | make sin guardar, fallo UNIQUE de factory revertido en lote y excepción explícita por veto. |

## Propiedad de fixtures y transacciones

Cada método entra al fixture y la transacción **dentro de la tarea de prueba**. No abras una transacción en `asyncSetUp` para cerrarla en la prueba/teardown: los hooks nativos y el test pueden ejecutarse en tareas distintas. No compartas la transacción del padre con tareas hijas. SQLite usa archivos reales, con FK activas para relaciones. Se desconecta antes de borrar el directorio del fixture incluso si falla una aserción.

Los métodos de prueba pueden recibir servicios tipados mediante DI como en el ejemplo. Los hooks (`setUp`, `asyncSetUp`, `tearDown`, `asyncTearDown`) no reciben argumentos DI: resuelve explícitamente mediante `Application` si necesitan servicios. Espera operaciones normalmente, sin anidar `asyncio.run`. El helper limpia solamente listeners del modelo de producto que posee. Los scopes/listeners de otras clases también requieren limpieza explícita cuando los cambies.

Los nombres de conexión fijos son adecuados para el runner secuencial actual. Con workers paralelos necesitas nombres independientes **y metadatos de modelos definidos con esos nombres**, bases separadas y limpieza explícita. Cambiar la configuración de una conexión no reemplaza una instancia ya cacheada; por eso el helper desconecta antes de registrar. No reasignes `Model.connection` después de crear la clase esperando que cambien sus metadatos.

SQLite comprueba estas API y restricciones, no bloqueos, DDL, tipos estrictos ni zonas horarias de Oracle/SQL Server/PostgreSQL/MySQL. Usa pruebas adicionales sobre el motor de producción para esas propiedades. Rollback no revierte llamadas externas, cambios en memoria ni eventos entregados; los eventos de modelo no son automáticamente after-commit.

## Selección y configuración de pruebas

`--start-dir`/`-s` selecciona directorio o archivo Python explícito. `--file-pattern` filtra archivos y `--method-pattern`, nombres cortos de métodos con glob de shell. `--verbosity`/`-v` acepta 0/1/2; `--fail-fast`/`-f` recibe 0/1, no es una bandera sin valor. `--no-panel` oculta paneles Rich. Combina `--verbosity 0` y `--no-panel` para una salida silenciosa. Una selección vacía o prueba fallida/con error termina con código 1; pruebas omitidas no son aprobadas.

```shell
uv run orionis tests --start-dir tests/orm/test_orm_reference.py --method-pattern "testFactory*" --verbosity 1 --fail-fast 1 --no-panel
```

Los defaults vienen de `config/testing.py`: `TESTING_START_DIR`, `TESTING_FILE_PATTERN`, `TESTING_METHOD_PATTERN`, `TESTING_VERBOSITY`, `TESTING_FAIL_FAST`, `TESTING_CACHE_RESULTS`. Si la aplicación registra su propio comando `tests`, usa `uv run orionis test` para el runner incorporado.

Desde el **checkout del core**, este comando ejecuta en cambio las pruebas públicas ORM dentro de una aplicación temporal, sin necesitar carpetas locales `app/`, `bootstrap/`, `database/`, `routes/`, `resources/` ni `storage/`:

```shell
uv run orionis tests --start-dir=tests/orm
```

El [componente de testing](/es/testing/writing-and-running-tests) explica descubrimiento y ciclo de vida con DI. La referencia siguiente cubre los runners reales de migraciones/seeders y un comando opcional del motor.


```text
TestCase(method_name: str = "runTest")
TestCase.setMethodPattern(pattern: str) -> None
```

El loader construye cada caso con el nombre del método seleccionado. `setMethodPattern` es un método de clase que controla qué métodos se envuelven para invocación de aplicación en casos nuevos; la selección del patrón en el motor también lo configura. Conserva los nombres y firmas nativos de los hooks.

Usa la aplicación `app` ya iniciada con el directorio `tests/orm` y el módulo de pruebas creados antes.

```python
from orionis.test import TestCase
from orionis.test.core.engine import TestingEngine

TestCase.setMethodPattern("test*")
case = TestCase(method_name="runTest")
print(case.countTestCases())  # 1
engine = TestingEngine(app)
engine.setStartDir("tests/orm").setMethodPattern("test*")
suite = engine.discover()
print(suite.countTestCases())
```

<a id="migration-test-fixtures"></a>

## Probar migraciones y seeders reales

Esta segunda prueba usa archivos de fixture concretos, conservando el descubrimiento e importación del runner. Crea estos tres archivos; sus rutas permanecen dentro de tests y no sustituyen database/migrations de tu aplicación.

### tests/database/fixtures/migrations/m010_entries.py

```python
"""Verify isolated migration and testing engine behavior."""

from orionis.database import Migration
from orionis.support.facades import Schema


class CreateReferenceEntries(Migration):
    """Create the versioned migration fixture table."""

    async def up(self) -> None:
        """Create the reference entries table on the migration connection.

        Returns
        -------
        None
            Apply the operation or assert the expected outcome.
        """
        async with Schema.create("reference_entries") as table:
            table.id()
            table.string("label", 80)

    async def down(self) -> None:
        """Drop the reference entries table during rollback.

        Returns
        -------
        None
            Apply the operation or assert the expected outcome.
        """
        await Schema.drop("reference_entries")
```

### tests/database/fixtures/seeders/s010_entries.py

```python
"""Verify isolated migration and testing engine behavior."""

from orionis.database import Seeder
from orionis.support.facades import DB


class ReferenceEntriesSeeder(Seeder):
    """Seed one entry using the runner-selected connection."""

    async def run(self) -> None:
        """Insert the reference entry through the contextual connection.

        Returns
        -------
        None
            Apply the operation or assert the expected outcome.
        """
        await DB.table("reference_entries").insert({"label": "seeded"})
```

### tests/database/test_migration_reference.py

```python
"""Verify isolated migration and testing engine behavior."""

from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from orionis.database import Migrator, SeederRunner
from orionis.database.contracts.connection_manager import IConnectionManager
from orionis.foundation.contracts.application import IApplication
from orionis.support.facades import Application
from orionis.test import TestCase


CONNECTION = "orm_migration_demo"


class FixtureApplication:
    """Adapt application paths without changing global bootstrap settings."""

    def __init__(self, app: IApplication) -> None:
        """Store the booted application and its base path.

        Parameters
        ----------
        app : IApplication
            Booted application supplying fixture paths and dependency injection.

        Returns
        -------
        None
            Apply the operation or assert the expected outcome.
        """
        self._app = app
        self.basePath = app.basePath

    def path(self, key: str) -> Path:
        """Resolve the migration or seeder fixture directory.

        Parameters
        ----------
        key : str
            Resolved application path key for migrations or seeders.

        Returns
        -------
        Path
            Absolute path of the selected fixture directory.
        """
        paths = {
            "database_migrations": self.basePath / "tests/database/fixtures/migrations",
            "database_seeders": self.basePath / "tests/database/fixtures/seeders",
        }
        return paths[key]

    async def build[T](self, target: type[T]) -> T:
        """Build a fixture class through the real application container.

        Parameters
        ----------
        target : type[T]
            Fixture class to construct through the application.

        Returns
        -------
        T
            Constructed fixture instance.
        """
        return await self._app.build(target)


class TestMigrationReference(TestCase):
    """Verify real migration and seeder histories against temporary SQLite."""

    async def asyncSetUp(self) -> None:
        """Register the isolated migration connection and its cleanup.

        Returns
        -------
        None
            Apply the operation or assert the expected outcome.
        """
        self._temporary = TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self._manager = await Application.make(IConnectionManager)
        self._connection = f"{CONNECTION}_{uuid4().hex}"
        self._manager.addConnection(
            self._connection,
            {
                "driver": "sqlite",
                "database": str(Path(self._temporary.name) / "migrations.sqlite"),
            },
        )
        self.addAsyncCleanup(self._manager.disconnect, self._connection)

    async def testMigrationAndSeederHistory(self, app: IApplication) -> None:
        """Verify migration, once-only seeding, rollback and fresh histories.

        Parameters
        ----------
        app : IApplication
            Booted application supplying fixture paths and dependency injection.

        Returns
        -------
        None
            Apply the operation or assert the expected outcome.
        """
        fixture_app = FixtureApplication(app)
        migrator = Migrator(fixture_app, self._manager)
        seeders = SeederRunner(fixture_app, self._manager)
        connection = self._manager.connection(self._connection)
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(  # noqa: PT009
            await migrator.migrate(connection=self._connection),
            ["m010_entries"],
        )
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(  # noqa: PT009
            await seeders.seed(connection=self._connection),
            ["s010_entries"],
        )
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(await seeders.seed(connection=self._connection), [])  # noqa: PT009
        rows = await connection.select("SELECT label FROM reference_entries")
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(rows, [{"label": "seeded"}])  # noqa: PT009
        state = await migrator.status(connection=self._connection)
        # Use the native Orionis TestCase assertion API.
        self.assertTrue(state[0]["ran"])  # noqa: PT009
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(state[0]["batch"], 1)  # noqa: PT009
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(  # noqa: PT009
            await migrator.rollback(connection=self._connection),
            ["m010_entries"],
        )
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(  # noqa: PT009
            await migrator.migrate(connection=self._connection),
            ["m010_entries"],
        )
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(  # noqa: PT009
            await seeders.seed(connection=self._connection),
            ["s010_entries"],
        )
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(  # noqa: PT009
            await migrator.fresh(connection=self._connection),
            ["m010_entries"],
        )
        # Use the native Orionis TestCase assertion API.
        self.assertEqual(  # noqa: PT009
            await seeders.seed(connection=self._connection),
            ["s010_entries"],
        )

    async def testInvalidRollbackArgument(self, app: IApplication) -> None:
        """Reject a nonpositive migration rollback count.

        Parameters
        ----------
        app : IApplication
            Booted application supplying fixture paths and dependency injection.

        Returns
        -------
        None
            Apply the operation or assert the expected outcome.
        """
        migrator = Migrator(FixtureApplication(app), self._manager)
        # Use the native Orionis TestCase exception assertion API.
        with self.assertRaises(ValueError):  # noqa: PT027
            await migrator.rollback(0, connection=self._connection)
```

FixtureApplication es un adaptador de prueba definido en el ejemplo: proporciona al runner basePath/path/build, sin cambiar los paths globales de la aplicación. Las clases se construyen mediante el contenedor real. migrate/seed reciben explícitamente la conexión temporal; sus llamadas `Schema` y `DB` usan el contexto de migración. Las comprobaciones demuestran orden e identidad, seed una sola vez, lote 1, rollback completo que permite volver a sembrar y fresh con historial nuevo.

```shell
uv run orionis tests --start-dir tests/database --file-pattern test_migration_reference.py --no-panel
```

<a id="database-testing-engine"></a>

## Integración en un comando propio

Guarda el comando opcional en `app/console/commands/test_database_command.py` y ejecuta `uv run orionis database:test-reference` después de crear los archivos del fixture de migración. El CLI estándar es suficiente. Si necesitas una selección de pruebas propia, inyecta ITestingEngine en un comando y reutiliza el mismo motor, sin ejecutar un event loop anidado. Los setters devuelven Self y modifican la instancia; discover devuelve unittest.TestSuite sin ejecutar pruebas, y run crea otra suite nueva antes de ejecutar y devolver list[TestResult].

```text
TestingEngine(app: IApplication)
setVerbosity(verbosity: int) -> Self
setFailFast(*, fail_fast: bool) -> Self
setStartDir(start_dir: str) -> Self
setFilePattern(file_pattern: str) -> Self
setMethodPattern(method_pattern: str) -> Self
withoutPanel() -> Self
discover() -> unittest.TestSuite
async run() -> list[TestResult]
```

```python
"""Verify isolated migration and testing engine behavior."""

from orionis.console.base.command import BaseCommand
from orionis.test.contracts.engine import ITestingEngine
from orionis.test.enums.status import TestStatus


class TestDatabase(BaseCommand):
    """Run an explicit isolated database test selection."""

    signature = "database:test-reference"
    description = "Run the isolated database reference tests."

    async def handle(self, engine: ITestingEngine) -> int:
        """Run the selected cases and map their outcomes to an exit code.

        Parameters
        ----------
        engine : ITestingEngine
            Testing engine injected by the application.

        Returns
        -------
        int
            Zero for a nonempty run with no failed or errored tests, otherwise one.
        """
        engine.setStartDir("tests/database").setFilePattern("test_*reference.py")
        engine.setMethodPattern("test*").setVerbosity(1).setFailFast(fail_fast=True)
        engine.withoutPanel()
        if engine.discover().countTestCases() == 0:
            return 1
        results = await engine.run()
        if not results:
            return 1
        failed = {TestStatus.FAILED, TestStatus.ERRORED}
        return 1 if any(result.status in failed for result in results) else 0
```

El constructor del motor toma defaults de config/testing.py; los setters mostrados no realizan toda la validación de tipos/valores del comando CLI. En particular el CLI valida verbosity en 0/1/2. TestResult incluye status, name, class_name, method, module, file_path, execution_time y detalles de error. Las afirmaciones de los tests siguen siendo la fuente del resultado; no basta con que el comando termine sin lanzar una excepción.

Para comprobar el descubrimiento en una prueba que ya tiene una aplicación iniciada, instancia el mismo motor directamente.

```python
from orionis.test.core.engine import TestingEngine

engine = TestingEngine(app)
suite = engine.setStartDir("tests/database").setFilePattern("test_*reference.py").discover()
print(suite.countTestCases())
```

<a id="crear-y-ejecutar-los-tests"></a>
<a id="database-test-fixture"></a>
<a id="módulo-completo-de-database-y-orm"></a>
<a id="qué-comprueba-cada-caso"></a>
<a id="selección-de-pruebas-y-configuración"></a>
