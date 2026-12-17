---
title: "Alteraciones y límites del esquema"
description: "Evolución de tablas existentes mediante migraciones y SQL explícito verificado."
editUrl: true
lastUpdated: false
---

Ejecuta los módulos siguientes como comandos de la aplicación actual: guárdalos en su directorio de comandos configurado (normalmente `app/console/commands/`) y utiliza la firma indicada con `uv run orionis`. Los directorios temporales contienen solo recursos del ejercicio; no son otra aplicación y no sustituyen bootstrap, conexiones o discos actuales.

Trabaja desde la raíz de tu aplicación existente y conserva su entorno, conexión y esquema actuales. La [introducción](/es/database) muestra cómo consultar desde un servicio. Los módulos completos de comprobación usan datos sintéticos propios y son opcionales; no se requiere preparar la conexión SQLite del ejemplo para leer esta referencia. Las declaraciones de esquema no ejecutan SQL hasta llamar a una operación de migración o Schema.

`Schema` expone creación y eliminación. No hay un constructor general de ALTER TABLE: no existen `Schema.table`/alter/rename, `Column.change`, dropColumn, renameColumn, dropIndex ni onDelete/cascade fluidos. Declarar otra `TableDefinition` no altera una tabla existente: la creación condicional la conserva. Esta guía muestra cómo realizar cambios existentes con operaciones reales y explicitar su portabilidad.


Los cambios DDL y datos iniciales pertenecen al proceso de evolución controlada de tu aplicación, no a cada petición HTTP. Conserva sus archivos e historial aplicados. Los ejemplos `demo_*` son opcionales y se ejecutan solo sobre su conexión de comprobación; crea una migración o seeder nuevo únicamente cuando tu dominio realmente lo requiera. Antes de cualquier comando que aplique pendientes, inspecciona su alcance: no ejecuta solo el archivo visible en esta página.

## Añadir y eliminar columnas

El ejemplo se comprobó con SQLite. Debe existir users antes de ejecutarlo. ADD COLUMN admite una columna nullable; no se asume que el framework traduzca este SQL para otros motores. La reversión DROP COLUMN requiere una versión del SQLite instalado que soporte esa sintaxis y una columna que no participe en índices/restricciones incompatibles.

```python
from orionis.database import Migration
from orionis.support.facades import DB


class AddNicknameToUsers(Migration):
    """Add and remove a nullable nickname column on an existing table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await DB.statement("ALTER TABLE users ADD COLUMN nickname VARCHAR(80)")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await DB.statement("ALTER TABLE users DROP COLUMN nickname")
```

`DB.statement` recibe SQL y parámetros de valores, devuelve bool y propaga `QueryException` ante errores del motor. Dentro de up/down usa la conexión contextual del migrador. Los parámetros enlazados representan **valores**, nunca nombres de tablas, columnas ni fragmentos de DDL. Usa identificadores de aplicación controlados. El SQL manual debe incluir el nombre físico si la conexión tiene prefix: no se le antepone automáticamente.

## Cambiar restricciones o tipos en SQLite

El soporte ALTER nativo depende de la versión: SQLite 3.53.0 añadió `ALTER COLUMN SET/DROP NOT NULL`. Comprueba la versión desplegada antes de elegir SQL directo o reconstrucción. El framework sigue sin un builder general de alteraciones. [Referencia ALTER TABLE de SQLite](https://www.sqlite.org/lang_altertable.html)

Cuando el motor no permite el ALTER necesario, crea una tabla nueva, copia datos con la transformación deseada y reemplaza la anterior. Este ejemplo modifica flags.name de nullable a NOT NULL; las tablas de ejemplo no tienen claves externas ni índices externos y la conexión no usa prefijo. up transforma NULL en unnamed: down restaura la **estructura**, pero no puede reconstruir cuáles filas originalmente tenían NULL.

```python
from orionis.database import Migration
from orionis.support.facades import DB, Schema


class RequireFlagName(Migration):
    """Rebuild flags with required names and explicit lossy conversion."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("flags_new") as table:
            table.id()
            table.string("name", 80)
        await DB.statement(
            "INSERT INTO flags_new (id, name) "
            "SELECT id, COALESCE(name, 'unnamed') FROM flags",
        )
        await Schema.drop("flags")
        await DB.statement("ALTER TABLE flags_new RENAME TO flags")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("flags_old") as table:
            table.id()
            table.string("name", 80).nullable()
        await DB.statement(
            "INSERT INTO flags_old (id, name) SELECT id, name FROM flags",
        )
        await Schema.drop("flags")
        await DB.statement("ALTER TABLE flags_old RENAME TO flags")
```

Si existen claves externas, vistas SQL, triggers o índices, diseña la reconstrucción específica de ese esquema y restablécelos expresamente. El ejemplo no pretende reconstruir automáticamente dependencias ajenas. Evita reutilizar un mismo nombre de índice mientras todavía exista en la tabla anterior. Prueba up/down sobre una copia representativa de los datos.

## Índices, claves y otras operaciones

En tablas nuevas utiliza [primaryKey, unique, index y foreignKey](/es/database/schema-modifiers), o [`TableDefinition`](/es/orm/schema-and-type-reference) para claves externas compuestas. En tablas existentes CREATE/DROP INDEX, ALTER CONSTRAINT, cambio de tipo y acciones referenciales requieren SQL propio del motor. Orionis no añade una API que compruebe automáticamente su compatibilidad.

El SQL de creación usa tipos del [catálogo](/es/database/column-types); tipos sin builder no funcionan tampoco en una reconstrucción. El enforcement de claves/unique e índices varía entre SQLite, motores tradicionales y Redshift. Una clave compuesta física tampoco amplía las capacidades de `Model.primary_key`.

## Historial y transacciones

Añade una migración nueva por cambio. Una tabla existente no es evidencia de que su estructura coincida con `TableDefinition`, y no hay reflexión pública desde `Schema` para comparar ambas. Cada archivo y su historial se ejecutan en una transacción; la atomicidad real de DDL y los bloqueos dependen del motor. Una excepción posterior a un DDL con commit implícito puede requerir reparación manual aunque el registro de migración no se haya confirmado.

Consulta [migraciones](/es/database/migrations) para lotes, selección de conexión y errores, y [testing](/es/orm/factories) para probar la evolución sin tocar bases de uso real.

## Ejecutar una alteración y reconstrucción aisladas

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Guarda el módulo completo en `app/console/commands/schema_alterations_demo_command.py`. Crea y cierra su propia base en memoria; no presupone tablas de aplicación. El ejemplo ADD/DROP necesita SQLite con `DROP COLUMN` (3.35 o posterior) y la columna sencilla sin restricciones utilizada aquí.

```python
"""Exercise SQLite schema changes in a disposable in-memory database."""

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


from orionis.database.schema import Column
from orionis.orm.schema import TableDefinition


class SchemaAlterationsDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "db:alter-context-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Change a temporary table while making data loss explicit.

        Parameters
        ----------
        manager : IConnectionManager
            Existing application registry used only for this owned connection.

        Returns
        -------
        int
            Print checks and disconnect the private SQLite database.
        """
        if manager.hasConnection("alter_demo"):
            message = "The demonstration connection name is already registered"
            raise RuntimeError(
                message,
            )
        manager.addConnection(
            "alter_demo",
            {"driver": "sqlite", "database": ":memory:"},
        )
        connection = manager.connection("alter_demo")
        try:
            await connection.statement(
                "CREATE TABLE flags (id INTEGER PRIMARY KEY, name VARCHAR(80))",
            )
            await connection.execute(
                "INSERT INTO flags (id, name) VALUES (:id, :name)",
                {"id": 1, "name": None},
            )
            await connection.execute(
                "INSERT INTO flags (id, name) VALUES (:id, :name)",
                {"id": 2, "name": "enabled"},
            )
            await connection.statement("ALTER TABLE flags ADD COLUMN note VARCHAR(80)")
            columns = await connection.select("PRAGMA table_info(flags)")
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"column_added={any(column['name'] == 'note' for column in columns)}")  # noqa: T201
            await connection.statement("ALTER TABLE flags DROP COLUMN note")
            columns = await connection.select("PRAGMA table_info(flags)")
            # Print only synthetic demonstration results through the CLI output stream.
            print(  # noqa: T201
                f"column_removed={all(column['name'] != 'note' for column in columns)}",
            )
            replacement = TableDefinition(
                name="flags_new",
                columns={"id": Column.id(), "name": Column.string("name", 80)},
                primary_key="id",
            )
            async with connection.transaction():
                await connection.createTable(replacement, if_not_exists=False)
                await connection.statement(
                    "INSERT INTO flags_new (id, name) "
                    "SELECT id, COALESCE(name, 'unnamed') FROM flags",
                )
                await connection.dropTable("flags")
                await connection.statement("ALTER TABLE flags_new RENAME TO flags")
            rows = await connection.select("SELECT id, name FROM flags ORDER BY id")
            # Print only synthetic demonstration results through the CLI output stream.
            result_rows_preserved = rows == [
                {"id": 1, "name": "unnamed"},
                {"id": 2, "name": "enabled"},
            ]
            print(  # noqa: T201
                (f"rows_preserved={result_rows_preserved}"),
            )
            columns = await connection.select("PRAGMA table_info(flags)")
            # Print only synthetic demonstration results through the CLI output stream.
            result_name_not_null = (
                next(

                        column["notnull"]
                        for column in columns
                        if column["name"] == "name"

                )
                == 1
            )
            print(  # noqa: T201
                (f"name_not_null={result_name_not_null}"),
            )
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"original_null_recoverable={rows[0]['name'] is None}")  # noqa: T201
        finally:
            await manager.disconnect("alter_demo")
        return 0
```

```shell
uv run orionis db:alter-context-demo
```

```text
column_added=True
column_removed=True
rows_preserved=True
name_not_null=True
original_null_recoverable=False
```

El último false es intencionado: sustituir NULL por `unnamed` pierde información. Una migración inversa puede volver a permitir NULL sin reconstruir sus valores originales. Esta reconstrucción controlada no tiene claves foráneas, vistas, triggers ni índices externos dependientes. Para un esquema real debes inventariarlos y recrearlos. El DDL en texto es específico del motor elegido y no añade automáticamente el prefijo de conexión.
