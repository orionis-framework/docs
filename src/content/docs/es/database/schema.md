---
title: "Crear esquemas y tablas"
description: "Blueprint, Schema, conexiones y definiciones versionadas compartidas con modelos."
editUrl: true
lastUpdated: false
---

Trabaja desde la raíz de tu aplicación existente y conserva su entorno, conexión y esquema actuales. La [introducción](/es/database) muestra cómo consultar desde un servicio. Los módulos completos de comprobación usan datos sintéticos propios y son opcionales; no se requiere preparar la conexión SQLite del ejemplo para leer esta referencia. Las declaraciones de esquema no ejecutan SQL hasta llamar a una operación de migración o Schema.

Un esquema físico describe tablas, columnas, claves e índices. **Definir un modelo no crea su tabla.** `Schema` convierte un `Blueprint` o `TableDefinition` en operaciones de la conexión; el ORM comparte esos metadatos para generar consultas. Los cambios duraderos se organizan en [migraciones](/es/database/migrations).


Los cambios DDL y datos iniciales pertenecen al proceso de evolución controlada de tu aplicación, no a cada petición HTTP. Conserva sus archivos e historial aplicados. Los ejemplos `demo_*` son opcionales y se ejecutan solo sobre su conexión de comprobación; crea una migración o seeder nuevo únicamente cuando tu dominio realmente lo requiera. Antes de cualquier comando que aplique pendientes, inspecciona su alcance: no ejecuta solo el archivo visible en esta página.

## Crear una tabla

```python
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateProjects(Migration):
    """Create and remove the sample project table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("projects") as table:
            table.id()
            table.string("name", 120)
            table.string("slug", 160)
            table.boolean("active").default(True)
            table.timestamps()
            table.unique("slug", name="uq_projects_slug")
            table.index("active", name="ix_projects_active")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.drop("projects")
```

Guarda la clase en un archivo de migración y ejecuta migrate desde el proyecto. create() es síncrono y devuelve `TableCreation`: se utiliza con async with, sin await delante de `Schema.create`. Las columnas se acumulan en memoria y el SQL se ejecuta al salir sin excepción. El bloque no suprime errores. timestamps() añade created_at y updated_at anulables, sin programar por sí mismo su actualización.

```mermaid
flowchart TD
    accTitle: Aplicar una declaración de base de datos
    accDescr: Sigue la operación de esquema o datos a través de su conexión e historial.
    A[Migration.up] --> B[Schema.create]
    B --> C[Blueprint: columns and constraints]
    C --> D{Successful context exit?}
    D -->|Yes| E[TableDefinition]
    D -->|No| F[Propagate exception without creating table]
    E --> G[Selected connection]
    G --> H[SQLCompiler: types, prefix and dialect]
    H --> I[CREATE TABLE and indexes]
    I --> J[Commit migration and history]
```

<a id="schema-init"></a>

## API de `Schema`

Importa la fachada directamente desde orionis.support.facades. Para inyección utiliza `ISchema`, del módulo orionis.database.contracts.schema. El provider registra una implementación transitoria porque cada instancia conserva su selección de conexión. Las cinco operaciones públicas son:

<a id="schema-connection"></a>

### connection

```text
connection(name: str | None=None) -> Self
```

Selecciona una conexión y devuelve la misma instancia. name=None selecciona explícitamente la conexión predeterminada. Solo se permite una selección por instancia; una segunda llamada lanza `ValueError`, incluso si repite el nombre. La fachada resuelve un servicio nuevo por acceso.

```python
from orionis.support.facades import Schema


async def remove_reporting_table() -> bool:
    """Drop the demonstration table on the reporting connection.

    Returns
    -------
    bool
        Result produced by the documented database operation.
    """
    schema = await Schema.connection("reporting")
    return await schema.drop("old_reports")
```

<a id="schema-create"></a>

### create

```text
create(name: str) -> TableCreation
```

Devuelve `TableCreation` para construir una tabla llamada name o schema.table. Nombres vacíos, schema. o con más de un punto producen `ValueError` cuando se procesa la definición. Un nombre no válido de factoría en `Blueprint` produce `AttributeError`.

```python
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateProjects(Migration):
    """Create and remove the sample project table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("projects") as table:
            table.id()
            table.string("name", 120)
            table.string("slug", 160)
            table.boolean("active").default(True)
            table.timestamps()
            table.unique("slug", name="uq_projects_slug")
            table.index("active", name="ix_projects_active")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.drop("projects")
```

<a id="schema-createfromdefinition"></a>

### createFromDefinition

```text
async createFromDefinition(definition: TableDefinition) -> bool
```

Recibe una `TableDefinition` reutilizable y devuelve bool después de await. Usa la conexión explícita, la contextual de migración o la predeterminada, en ese orden. Errores de tipos/DDL se propagan como `QueryException` o desde el compilador.

```python
from database.schemas.projects_v1_schema import TABLE as PROJECTS_V1
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateProjects(Migration):
    """Create and remove the sample project table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.createFromDefinition(PROJECTS_V1)

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.drop("projects")
```

Completa primero el módulo versionado `database/schemas/projects_v1_schema.py` mostrado en [definiciones compartidas](#schema-generator) y después guarda este modelo completo en `app/models/project.py`:

```python
"""Map the versioned project definition without creating its SQL table."""

from database.schemas.projects_v1_schema import TABLE as PROJECTS_V1
from orionis.orm import Model


class Project(Model):
    """Map the columns declared by the stable project definition."""

    table_definition = PROJECTS_V1
    timestamps = False
    fillable = ("name",)
```

<a id="schema-createfrommodel"></a>

### createFromModel

```text
async createFromModel(model: type[Model]) -> bool
```

Recibe una clase concreta `Model`, nunca instancia ni la clase base abstracta; de otro modo `TypeError`. Selección de conexión: explícita > conexión declarada del modelo > conexión contextual de migración > default. Devuelve bool. Utiliza los metadatos actuales: apropiado para bootstrap y testing, no para congelar historia de migraciones.

```python
from app.models.project import Project
from orionis.support.facades import Schema


async def prepare_test_table() -> bool:
    """Create the table described by the current project model.

    Returns
    -------
    bool
        Result produced by the documented database operation.
    """
    return await Schema.createFromModel(Project)
```

<a id="schema-drop"></a>

### drop

```text
async drop(name: str) -> bool
```

Elimina una tabla y devuelve bool. Admite schema.table y separa schema del nombre antes de enviarlo a la conexión. La operación subyacente usa if_exists=True; no permite seleccionar ese flag desde la fachada `Schema`. El contenido de la tabla se elimina.

```python
from orionis.support.facades import Schema


async def remove_projects() -> bool:
    """Drop the sample project table and its stored rows.

    Returns
    -------
    bool
        Result produced by the documented database operation.
    """
    return await Schema.drop("projects")
```

<a id="schema-generator"></a>

## Definiciones versionadas compartidas

Genera el módulo con cualquiera de los siguientes comandos. `name` es obligatorio; se añade el sufijo `Schema` al nombre normalizado del archivo si falta. `catalog/projects_v1` crea `database/schemas/catalog/projects_v1_schema.py`. el stub declara una constante de módulo `TABLE`:

```shell
uv run orionis make:database-schema projects_v1
```

```python
from typing import Final
from orionis.orm.schema import TableDefinition

TABLE: Final[TableDefinition | None] = None
```

Reemplaza `None` con la definición completa antes de utilizarla:

```python
from typing import Final
from orionis.database.schema.column import Column
from orionis.orm.schema import TableDefinition


TABLE: Final[TableDefinition] = TableDefinition(
    name="projects",
    columns={
        "id": Column.id(),
        "name": Column.string("name", 120),
    },
    primary_key="id",
)
```

Guarda el ejemplo en `database/schemas/projects_v1_schema.py`. `TableDefinition` contiene el nombre lógico, columnas y restricciones. Importa `TABLE` con un alias descriptivo, como `PROJECTS_V1`, y pásala a `Schema.createFromDefinition()` desde la migración anterior. Un modelo también puede asignar `table_definition = PROJECTS_V1`. `Final` expresa la intención de no reasignar la constante; no ejecuta DDL ni vuelve inmutable su contenido. Congela V1: para evolucionar el esquema crea V2 y otra migración, en lugar de cambiar el significado de una migración aplicada. Los subdirectorios se crean automáticamente; un archivo existente produce `FileExistsError` y no hay `--force`. Los nombres, rutas relativas, sufijos y rechazos siguen el [generador de migraciones](/es/database/migrations#generar-una-migración).

<a id="blueprint-api"></a>

## `Blueprint` y acceso directo

`Blueprint`() inicia una colección vacía. Las 40 factorías de `Column` aparecen automáticamente como métodos del blueprint y agregan su resultado; llamar `Column.string` por separado no registra esa columna en un blueprint. columns() -> tuple[`ColumnDefinition`, ...] devuelve una instantánea de columnas. definitions() -> tuple[`SchemaDefinition`, ...] devuelve primero columnas y después restricciones, conservando el orden de cada conjunto. `SchemaDefinition` es la unión de `ColumnDefinition`, `Comment`, `ForeignKey`, `Index`, `PrimaryKey` y `Unique`.

```python
from orionis.database.schema.blueprint import Blueprint


table = Blueprint()
table.id()
table.string("name", 120)
table.unique("name")
columns = table.columns()
definitions = table.definitions()
```

La creación mantiene una tabla ya existente mediante checkfirst=True y devuelve True; no compara columnas ni actualiza su estructura. Para necesitar una comprobación estricta, `IConnection.createTable`(definition, if_not_exists=False) es el nivel que expone ese flag. El prefijo de conexión se aplica a tablas y referencias estructuradas; no lo dupliques en name. Una cadena de SQL manual no recibe ese tratamiento.

El código no expone `Schema.table`, alter, rename, hasTable ni dropIfExists. Las [alteraciones](/es/database/schema-alterations) requieren SQL explícito del motor. Consulta [todos los tipos](/es/database/column-types), [modificadores y claves](/es/database/schema-modifiers) y [`TableDefinition`](/es/orm/schema-and-type-reference) para completar la declaración.

Los nombres de columna repetidos lanzan `ValueError` antes de ejecutar DDL. Incluye colisiones con columnas de timestamps generadas. Un `primaryKey()` vacío también lanza `ValueError`. El contexto de creación rechaza entradas superpuestas y consume cada declaración satisfactoria una sola vez.

```python
async with Schema.create("sample_memberships") as table:
    table.integer("team_id")
    table.integer("member_id")
    table.primaryKey("team_id", "member_id")
```

<a id="tablecreation-init"></a>

### Construcción directa del servicio y contexto

```text
Schema(conn_manager: IConnectionManager)
TableCreation(schema: Schema, name: str)
```

El contenedor construye `Schema` con `IConnectionManager`. `TableCreation` es el contexto devuelto por create: __aenter__ entrega `Blueprint` y __aexit__ crea solo al no recibir excepción, devuelve False y propaga fallos. Para seleccionar una conexión desde la fachada primero espera el servicio: schema = await `Schema.connection`("reporting"); después utiliza schema.create o await schema.drop. La selección es síncrona en una instancia `ISchema`, pero el dispatcher de la fachada se resuelve mediante await.

Usa una conexión de pruebas nueva y el gestor inyectado. El cierre del contexto crea una tabla.

```python
from orionis.database.schema.schema import Schema
from orionis.database.schema.table_creation import TableCreation

schema = Schema(manager).connection("docs_database")
async with TableCreation(schema, "sample_labels") as table:
    table.id()
    table.string("name", 80).unique()
```

## Ejecutar el ejercicio completo de creación

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Guarda este módulo completo en `app/console/commands/schema_demo_command.py`. El comando crea su propia conexión SQLite temporal con nombre, independiente de las tablas del ejemplo principal.

```python
"""Exercise schema creation against an owned temporary SQLite database."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.database.schema import Column
from orionis.orm.schema import TableDefinition
from orionis.support.facades import DB, Schema


class SchemaDemoCommand(BaseCommand):
    """Check physical table creation without modifying application tables."""

    signature: str = "db:schema-demo"
    description: str = "Check isolated schema definitions."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Create, inspect and remove tables on a temporary named connection.

        Parameters
        ----------
        manager : IConnectionManager
            Application registry used to own the temporary connection.

        Returns
        -------
        int
            Zero when the checks pass; one otherwise.
        """
        checks: dict[str, bool] = {}
        with TemporaryDirectory(prefix="orionis-schema-demo-") as directory:
            if manager.hasConnection("schema_demo"):
                message = "The demonstration connection name is already registered"
                raise RuntimeError(
                    message,
                )
            manager.addConnection(
                "schema_demo",
                {"driver": "sqlite", "database": str(Path(directory) / "demo.sqlite")},
            )
            connection = manager.connection("schema_demo")
            schema = await Schema.connection("schema_demo")
            try:
                async with schema.create("products") as table:
                    table.id()
                    table.string("name", 100).unique()
                    table.integer("stock").default(0)
                await (
                    DB.connection("schema_demo")
                    .table("products")
                    .insert({"name": "Notebook"})
                )
                row = await DB.connection("schema_demo").table("products").first()
                checks["generated key and default"] = row == {
                    "id": 1,
                    "name": "Notebook",
                    "stock": 0,
                }
                async with schema.create("products") as table:
                    table.id()
                    table.string("different_column")
                columns = await connection.select("PRAGMA table_info(products)")
                checks["creation does not alter"] = [
                    column["name"] for column in columns
                ] == ["id", "name", "stock"]
                try:
                    async with schema.create("discarded") as table:
                        table.id()
                        message = "Discard the incomplete declaration."
                        raise ValueError(message)
                except ValueError:
                    checks[
                        "failed declaration discarded"
                    ] = not await connection.select(
                        (
                            "SELECT name FROM sqlite_master WHERE type='table' AND "
                            "name=:name"
                        ),
                        {"name": "discarded"},
                    )
                definition = TableDefinition(
                    name="versions",
                    columns={"id": Column.id(), "label": Column.string("label", 40)},
                    primary_key="id",
                )
                checks["versioned definition"] = await schema.createFromDefinition(
                    definition,
                )
                checks["drop existing"] = await schema.drop("versions")
                checks["drop absent"] = await schema.drop("versions")
            finally:
                await manager.disconnect("schema_demo")
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis db:schema-demo
```

```text
generated key and default: OK
creation does not alter: OK
failed declaration discarded: OK
versioned definition: OK
drop existing: OK
drop absent: OK
```

El comando cierra la conexión antes de retirar su directorio temporal. Mantiene intacta la conexión predeterminada. Una segunda creación con otras columnas conserva la tabla existente; no realiza un ALTER. Una declaración fallida no crea la tabla. El `True` de creación o borrado indica éxito, no que la estructura haya cambiado. Esta prueba comprueba únicamente SQLite.
