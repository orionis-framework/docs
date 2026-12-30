---
title: "Testing Database and ORM"
description: "Executable modules using native TestCase, isolated SQLite, and complete persistence checks."
editUrl: true
lastUpdated: false
---

Use `orionis.test.TestCase`, the application-aware subclass of `unittest.IsolatedAsyncioTestCase`. Each method has an isolated loop, but the application and singleton services remain shared. There is **no automatic database rollback**, transaction, fixture refresh or per-method DI scope. These tests explicitly own temporary SQLite databases; they do not run real application migrations or change its default connection.

Apply this API to the model already declared by the application, from its [current services and controllers](/en/orm#query-the-existing-model-from-a-service). Retain its connection, table, permissions and tenant filters. `DemoRecord`, `DemoArticle` and relationship model names identify reference fixtures, not models required to use the API. Only to reproduce optional checks exactly, copy their complete helpers and use their reserved aliases; that does not require the introduction’s SQLite provider or migration.

## Creating and running tests

This optional verification runs inside the existing application using its native runner; no overview migration, seeder or command must run first. Copy the complete helper `app/services/orm_relationship_demo.py` from [relationships](/en/orm/relationships#complete-example-models), plus the model, factory and `app/services/orm_factory_demo.py` from [factories](/en/orm/factories#complete-model-and-factory). They define every model, table, FK and default used below. No `User` model is assumed. Create this test module:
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
The selected module runs **5 tests**; all assertions must pass. `make:test orm/orm_reference` can generate its initial stub, but replace the skipped placeholder rather than counting it as a passing persistence test. The generator creates directories and never overwrites an existing file. Discovery also works without extra package initializers.

## What each test checks

| Test | Verified behavior |
| --- | --- |
| `testCrudAndRelationships` | Dirty state, save/read/delete and the four relationship kinds. |
| `testEagerCacheAndAbsence` | Empty collection, loaded `None` and explicit serialization. |
| `testConstraintsAndScopedPivot` | Real FK, profile uniqueness, duplicate pivot rejection, parent-scoped detach and retained related model. |
| `testTransactionRollback` | Parent and child writes roll back together after an error. |
| `testFactoryRollbackAndVeto` | Unsaved make, factory UNIQUE failure rolled back as a batch and explicit veto exception. |

## Fixture and transaction ownership

Each method enters its fixture and transaction **inside the test task**. Do not enter a transaction in `asyncSetUp` and exit it in the test/teardown: native hooks and test execution may run in different tasks. Do not share a parent transaction with child tasks. SQLite uses real files here, with foreign keys enabled for relations. Disconnect happens before deleting the fixture-owned directory, including when an assertion fails.

Test methods can receive typed injected services, as shown. Lifecycle hooks (`setUp`, `asyncSetUp`, `tearDown`, `asyncTearDown`) receive no DI arguments: explicitly resolve a service through `Application` if a hook needs one. Await operations normally; do not nest `asyncio.run`. The helper flushes only its owned product event listeners. Scopes and listeners on other classes also need explicit cleanup when a test changes them.

The fixed connection names make this fixture suitable for the current sequential runner. For parallel workers, use independent names **and model metadata defined with those names**, separate databases and explicit cleanup. Replacing a configured connection does not replace an already cached connection, so the helper disconnects before registration. Do not assign a new `Model.connection` after class creation expecting metadata to change.

SQLite verifies these APIs and constraints, not Oracle/SQL Server/PostgreSQL/MySQL locking, DDL, strict typing or timezone behavior. Run additional tests against the production engine for those properties. A rollback cannot undo external calls, in-memory changes or events already delivered; model events are not automatically after-commit.

## Test selection and configuration

`--start-dir`/`-s` selects a directory or an explicit Python file. `--file-pattern` filters files and `--method-pattern` filters short method names with shell globs. `--verbosity`/`-v` accepts 0/1/2; `--fail-fast`/`-f` takes 0/1, not a valueless flag. `--no-panel` hides Rich panels. Use both `--verbosity 0` and `--no-panel` for quiet runner output. An empty selection or failed/errored test exits 1; skipped tests are not passed tests.

```shell
uv run orionis tests --start-dir tests/orm/test_orm_reference.py --method-pattern "testFactory*" --verbosity 1 --fail-fast 1 --no-panel
```

Defaults come from `config/testing.py`: `TESTING_START_DIR`, `TESTING_FILE_PATTERN`, `TESTING_METHOD_PATTERN`, `TESTING_VERBOSITY`, `TESTING_FAIL_FAST`, `TESTING_CACHE_RESULTS`. In an application registering its own `tests` command, use `uv run orionis test` for the built-in runner.

From the **framework core checkout**, this command instead runs public ORM tests in a temporary application and does not require local `app/`, `bootstrap/`, `database/`, `routes/`, `resources/` or `storage/` folders:

```shell
uv run orionis tests --start-dir=tests/orm
```

The [test component](/en/testing/writing-and-running-tests) explains discovery and injected lifecycle. The reference below covers the actual migration/seeder runners and optional custom engine command.


```text
TestCase(method_name: str = "runTest")
TestCase.setMethodPattern(pattern: str) -> None
```

The loader constructs each case with its selected method name. `setMethodPattern` is a class method controlling which methods are wrapped for application invocation on new cases; engine method-pattern selection also configures it. Keep native hook names and signatures unchanged.

Use the booted application `app` with the `tests/orm` directory and test module created above.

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

## Testing real migrations and seeders

This additional module runs **2 tests** using concrete fixture files, preserving runner discovery and imports. Create these three files; their paths remain under tests and do not replace application database/migrations.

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

FixtureApplication is a test adapter defined by the example: it provides runner basePath/path/build without changing global application paths. Classes are constructed through the real container. migrate/seed explicitly select the temporary connection; their `Schema` and `DB` calls use migration context. Assertions demonstrate identity and ordering, once-only seeding, batch 1, complete rollback allowing reseeding, and fresh rebuilding history.

```shell
uv run orionis tests --start-dir tests/database --file-pattern test_migration_reference.py --no-panel
```

<a id="database-testing-engine"></a>

## Integrating a custom command

Save the optional command as `app/console/commands/test_database_command.py` and run `uv run orionis database:test-reference` after creating the migration fixture files. The standard CLI is sufficient. A custom test selection can inject ITestingEngine into a command and reuse the same engine without nesting an event loop. Setters return Self and modify the instance; discover returns unittest.TestSuite without running tests, while run creates another fresh suite before execution and returns list[TestResult].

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

The engine constructor reads config/testing.py defaults; these setters do not perform all CLI type/value validation. In particular, the CLI validates verbosity as 0/1/2. TestResult includes status, name, class_name, method, module, file_path, execution_time, and failure details. Test assertions remain the source of results; a command finishing without an exception is insufficient.

To preview discovery in a test harness using its booted application, instantiate the same engine directly.

```python
from orionis.test.core.engine import TestingEngine

engine = TestingEngine(app)
suite = engine.setStartDir("tests/database").setFilePattern("test_*reference.py").discover()
print(suite.countTestCases())
```

<a id="complete-database-and-orm-module"></a>
<a id="database-test-fixture"></a>
