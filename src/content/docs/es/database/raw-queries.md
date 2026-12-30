---
title: "SQL parametrizado y resultados"
description: "Bindings, resultados materializados, filas afectadas, identidades y manejo de errores SQL."
editUrl: true
lastUpdated: false
---

Ejecuta los módulos siguientes como comandos de la aplicación actual: guárdalos en su directorio de comandos configurado (normalmente `app/console/commands/`) y utiliza la firma indicada con `uv run orionis`. Los directorios temporales contienen solo recursos del ejercicio; no son otra aplicación y no sustituyen bootstrap, conexiones o discos actuales.

SQL directo permite ejecutar una sentencia específica de un motor o escribir expresamente la consulta. Orionis sigue gestionando la adquisición de conexión, participación en transacciones y resultados. No traduce SQL escrito a mano entre dialectos.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

## El mismo SQL mediante DB

Después del arranque, `await DB.select(sql, bindings, name=...)`, `execute` y `statement` exponen esas tres formas de resultado mediante el gestor de la aplicación. Un gateway restringido puede omitir `name` porque conserva el suyo. Una `Connection` directa utiliza `begin()` en lugar de `beginTransaction()` del gateway para control manual. Consulta [transacciones](/es/database/transactions).

```python
from orionis.support.facades import DB

connection = manager.connection("docs_queries")
await connection.begin()
try:
    print(await connection.select("SELECT 1 AS ready"))
finally:
    await connection.rollback()

await DB.beginTransaction("docs_queries")
try:
    print(await DB.select("SELECT 1 AS ready", name="docs_queries"))
finally:
    await DB.rollback("docs_queries")
```

## Enlazar valores y controlar la estructura SQL

El texto que contiene `DROP TABLE` se conserva como valor literal porque se proporciona por separado en `bindings`. No interpoles datos mediante f-strings, concatenación o formato `%`. Los ejemplos nativos usan placeholders `:name`; no añadas comillas alrededor de ellos. Proporciona `None` para SQL NULL.

Los parámetros no sustituyen nombres de tablas, columnas, palabras clave ni dirección de orden. Traduce las opciones del usuario a una lista permitida de identificadores y valores `asc`/`desc`. Los fragmentos de `selectRaw`, `whereRaw` o sentencias directas siguen siendo SQL de confianza aunque algunos valores se enlacen. Mantén SQL y parámetros fuera de respuestas públicas de error y diagnósticos.

## Portabilidad y errores

Usa `select()` para filas, `execute()` para conteos útiles y `statement()` para un indicador de éxito. El conteo puede no estar disponible o representar filas coincidentes en lugar de modificadas. Una inserción raw no garantiza un ID nuevo. Elige `InsertResult` del builder cuando corresponda a esa operación.

No hay aquí una API para comandos arbitrarios de múltiples sentencias: ejecuta cada una expresamente y usa una transacción cuando deban formar una unidad. Los identificadores son físicos en SQL escrito a mano: no se aplican automáticamente prefijos, scopes, casts, soft deletes ni la reflexión temporal propia de planes del builder.

El SQL SQLite del ejemplo se comprobó en SQLite. Adaptar placeholders no convierte su DDL en SQL portable a Oracle o SQL Server. SQL no soportado y errores del driver pueden convertirse en `QueryException` saneadas; errores de declaración, compilación y transacción son distintos. No traduzcas todo fallo en un resultado vacío ni repitas ciegamente una escritura que pudiera haberse confirmado.

<!-- Preserve established links to this chapter. -->
<a id="valores-enlazados"></a>
<a id="elegir-el-resultado-correcto"></a>
<a id="ddl-y-consultas-de-mantenimiento"></a>
<a id="manejar-errores"></a>

## Ejecutar un ejemplo aislado completo

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Utiliza el [entorno del proyecto](/es/database#database-demo), guarda este módulo completo en `app/console/commands/database_raw_demo_command.py`. Utiliza una base SQLite en memoria y cierra la conexión que posee. El CLI existente inicia la aplicación e inyecta su registro; no se necesita un servidor SQL externo ni una migración.

```python
"""Execute parameterized SQL against a disposable SQLite database."""

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager


class DatabaseRawDemoCommand(BaseCommand):
    """Run the isolated resource exercise inside the current application."""

    signature: str = "db:raw-context-demo"
    description: str = "Verify owned demonstration resources."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Insert, read, update and delete one synthetic row with bound data.

        Parameters
        ----------
        manager : IConnectionManager
            Existing application registry used only for this owned connection.

        Returns
        -------
        int
            Print the results and close the owned connection.
        """
        if manager.hasConnection("raw_example"):
            message = "The demonstration connection name is already registered"
            raise RuntimeError(
                message,
            )
        manager.addConnection(
            "raw_example",
            {"driver": "sqlite", "database": ":memory:"},
        )
        connection = manager.connection("raw_example")
        try:
            created = await connection.statement(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)",
            )
            text = "Reader's note; DROP TABLE notes; --"
            inserted = await connection.execute(
                "INSERT INTO notes (id, body) VALUES (:id, :body)",
                {"id": 1, "body": text},
            )
            rows = await connection.select(
                "SELECT body FROM notes WHERE id = :id",
                {"id": 1},
            )
            # Print only synthetic demonstration results through the CLI output stream.
            print(  # noqa: T201
                (
                    "created="
                    f"{created}"
                    ":inserted="
                    f"{inserted}"
                    ":literal_preserved="
                    f"{rows[0]['body'] == text}"
                ),
            )
            updated = await connection.execute(
                "UPDATE notes SET body = :body WHERE id = :id",
                {"body": "Updated preview", "id": 1},
            )
            deleted = await connection.execute(
                "DELETE FROM notes WHERE id = :id",
                {"id": 1},
            )
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"updated={updated}:deleted={deleted}")  # noqa: T201
            # Format diagnostic output around a bound SQL result; do not build SQL
            # here. Print only synthetic demonstration results through the CLI output
            # stream.
            print(f"remaining={await connection.select('SELECT id FROM notes')}")  # noqa: S608, T201
        finally:
            await manager.disconnect("raw_example")
        return 0
```

```shell
uv run orionis db:raw-context-demo
```

Salida esperada:

```text
created=True:inserted=1:literal_preserved=True
updated=1:deleted=1
remaining=[]
```
