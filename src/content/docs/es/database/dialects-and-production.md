---
title: "Dialectos y producción"
description: "Compatibilidad real entre motores, Redshift, restricciones operativas y diagnóstico de Database."
editUrl: true
lastUpdated: false
---

Una API común no convierte todos los motores en equivalentes. Verifica tipos, DDL, identidades, locks y errores en una base de pruebas del motor de destino. SQLite valida numerosos ejemplos funcionales, pero no demuestra semántica de PostgreSQL, MySQL, Oracle, SQL Server o Redshift.

## Configuración efectiva

El runtime aplica PRAGMA SQLite, charset/collation/modo SQL MySQL, ajustes de sesión/TLS PGSQL, direccionamiento Oracle, TLS ODBC y opciones del conector Redshift. El [catálogo de configuración](/es/database/configuration) diferencia campos aplicados de campos conservados sin consumo.

En particular, `SQLite.url` no sobrescribe `database`; `MySQL.engine` y `prefix_indexes` no se aplican a creación de tablas/índices; Oracle no envía `encoding`/`nencoding` al conector y SQL Server no usa `charset` como parámetro ODBC. No supongas que cambiar esos campos altera el servidor.

Las conexiones no reciben indiscriminadamente todas las claves de configuración como opciones SQLAlchemy. No hay variables nativas `DB_POOL_*` ni ajustes generales de aislamiento/reintento en la plantilla.

### Columnas temporales

Las sesiones de PostgreSQL, MySQL, Oracle y Redshift usan la zona configurada en `config/app.py`. Para usar una zona IANA como `America/Bogota` en MySQL, el servidor debe tener cargadas sus tablas de zonas horarias. La configuración `UTC` funciona con el desplazamiento `+00:00`.

PostgreSQL `TIMESTAMP WITH TIME ZONE` y MySQL `TIMESTAMP` representan un instante. Al consultarlo desde un cliente SQL externo, la hora que muestra depende de la zona horaria de esa sesión.

En MySQL 8.0.19 y posteriores, una columna tipada `StrictTimestamp(timezone=True)` conserva los dos instantes de una hora repetida y sus microsegundos. Por ejemplo, `2026-11-01T01:30:00-04:00` y `2026-11-01T01:30:00-05:00` se leen y filtran por separado en `America/New_York`. En MySQL anterior a 8.0.19 y MariaDB, la escritura usa la hora local y puede perder esa distinción. Al leer un `TIMESTAMP` con SQL directo, el driver devuelve la hora local sin desplazamiento. `UNIX_TIMESTAMP(columna)` recupera el instante.

El compilador genera `TIME(6)`, `DATETIME(6)` y `TIMESTAMP(6)` en MySQL. Una tabla existente mantiene su precisión declarada hasta que se modifica su esquema.

En Oracle, `StrictTimestamp(timezone=True)` conserva el instante, los microsegundos y el desplazamiento numérico de la aplicación en esa fecha. Las operaciones tipadas interpretan las fechas sin desplazamiento en la zona de la aplicación y devuelven la hora local con su desplazamiento para esa fecha. Una columna Oracle `DateTime` usa `DATE`, con precisión de segundos. [Almacenamiento de fechas en el modelo](/es/orm/models-and-attributes#datetime-storage).

SQLite y SQL Server carecen de una zona de sesión equivalente. Las funciones nativas de SQL y los defaults que ejecuta el servidor siguen las reglas del motor. Por ejemplo, `CURRENT_TIMESTAMP` en SQLite produce UTC.

## Amazon Redshift

Utiliza `redshift-connector` y `sqlalchemy-redshift` mediante un engine Core y un worker reservado por checkout. No es PostgreSQL a través de `asyncpg`. Cada conexión física conserva su thread durante una transacción; las independientes pueden usar workers distintos. Las filas se materializan en ese worker antes de devolver resultados a Python.

| Capacidad | Comportamiento real |
|---|---|
| Savepoints | No soportados; anidamiento produce `TransactionException`. |
| Locks de fila SELECT | `lockForUpdate()` y `sharedLock()` producen `QueryException`, incluso en planes anidados/agregados. |
| DML `RETURNING` | Desactivado; no se devuelve identidad omitida. |
| `IDENTITY(1,1)` | Puede compilarse desde autoincremento; si el modelo necesita su clave inmediata, proporciona una desde el cliente. |
| Índices tradicionales | No soportados; no los declares como si fueran PostgreSQL. |
| PK/unique/FK | Declaraciones informativas, sin enforcement de unicidad/referencia. |
| `supportsUniqueConstraints()` | `False`. |

Cache database, sesiones database, cola database, seeders registrados y almacén database del scheduler rechazan Redshift porque requieren unicidad impuesta y/o índices. Esto no impide sus consultas analíticas ni modelos compatibles.

### IAM y Serverless

```dotenv
DB_CONNECTION=redshift
DB_HOST=warehouse.example.test
DB_PORT=5439
DB_DATABASE=dev
DB_REDSHIFT_SSL=true
DB_REDSHIFT_SSLMODE=verify-full
DB_REDSHIFT_TIMEOUT=30
DB_REDSHIFT_IAM=true
DB_REDSHIFT_REGION=us-east-1
DB_REDSHIFT_CLUSTER_IDENTIFIER=example-cluster
DB_REDSHIFT_DB_USER=app_user
```

El conector recibe `iam`, `region`, `cluster_identifier`, `db_user` y `profile` opcional. Sin perfil explícito utiliza su resolución de credenciales. Serverless añade `is_serverless`, `serverless_work_group` y `serverless_acct_id`. Estos campos se validan y transmiten; Orionis no crea recursos AWS ni obtiene permisos de cuenta por ti.

TLS predetermina `ssl=True` y `sslmode=verify-full`; también admite `verify-ca`. `timeout=None` permite no fijar límite de socket. La [tabla de configuración](/es/database/configuration#redshift) documenta variables, tipos y defaults.

## Identidades y lotes

Un insert de una fila puede informar su primera clave primaria según el driver. Un lote no garantiza claves. PostgreSQL parametrizado utiliza `RETURNING 1` para contar filas reales, incluidas filas omitidas por un trigger; SQL Server utiliza filas OUTPUT cuando el driver devuelve recuento negativo. Oracle preserva el recuento antes de cerrar resultados de lotes.

No confundas el entero de `DB.execute("INSERT...")` con el `InsertResult` que devuelve `DB.table(...).insert(...)` o `Connection.insert(plan)`. Obtén la identidad disponible desde `result.last_insert_id`; no existe `insertGetId()` en esta API. No infieras éxito de cada entrada sólo por la longitud enviada.

Usa un catálogo temporal en un motor compatible con ambos bloqueos. Mantén el mismo destino registrado durante todo el ejemplo.

```python
from orionis.support.facades import DB

connection = manager.connection("reporting")
catalog = DB.connection("reporting")
print(connection.supportsUniqueConstraints())
async with connection.transaction():
    result = await catalog.table("notes").insert({"body": "Review"})
    print(result.row_count)
    item = await catalog.table("products").where("id", 1).lockForUpdate().first()
    categories = await catalog.table("categories").sharedLock().get()
    if item is not None and categories:
        changed = await connection.execute(
            "UPDATE products SET stock = :stock WHERE id = :id",
            {"stock": 2, "id": item["id"]},
        )
        print(changed)
```

## Recursos, cancelación y diagnóstico

Los engines son perezosos. Las operaciones temporales liberan su checkout después de materializar resultados y completar control transaccional; una transacción explícita lo retiene hasta cerrar su último nivel. No desconectes servicios compartidos en mitad de peticiones.

La [cancelación](/es/database/transactions#aislamiento-y-cancelación) espera trabajo sensible y limpieza; no promete detener SQL instantáneamente. Un commit puede completarse aunque el consumidor sea cancelado. Reintenta sólo cuando conozcas el resultado o tengas idempotencia.

Todas las lecturas materializan datos completos: filtra, selecciona columnas, pagina y divide lotes. No presupongas cursores en streaming. Para observar producción registra operación de negocio, nombre de conexión, latencia y recuento sin credenciales ni bindings. Los errores SQL se sanitizan y no hay reintentos automáticos generales.

`db:show`, `db:table` y `db:wipe` disponen de introspección de catálogos, incluido Redshift. Sus métricas Redshift utilizan bloques asignados de 1 MB; tablas vacías/permisos limitados pueden dejar tamaño desconocido. Las restricciones mostradas son declaraciones, no prueba de enforcement.

## Comparar compilación en local

Guarda `app/console/commands/database_dialects_demo_command.py` en [el entorno instalado](/es/database#database-demo). Utiliza cinco dialectos incorporados en SQLAlchemy sin abrir sockets. Solo prueba compilación; el dialecto opcional separado de Redshift queda fuera del ejercicio.

```python
"""Compare dialect compilation without contacting external database servers."""

from orionis.console.base import BaseCommand
from orionis.database import Connection
from orionis.orm.query.expressions import LockMode, SelectPlan, WhereClause
from orionis.orm.schema.table import TableDefinition


def main() -> None:
    """Verify placeholders, prefixes and supported SQL Server lock hints.

    Returns
    -------
    None
        Print compiler results without requiring optional DBAPI connectors.
    """
    for driver in ("sqlite", "mysql", "pgsql", "oracle", "sqlserver"):
        connection = Connection("preview", {"driver": driver, "prefix": "app_"})
        plan = SelectPlan(
            table=TableDefinition(name="jobs"),
            columns=("id",),
            wheres=[WhereClause("status", value="private-pending-value")],
        )
        sql = connection.toSql(plan)
        # Print only synthetic demonstration results through the CLI output stream.
        print(  # noqa: T201
            (
                f"{driver}"
                ":prefix="
                f"{'app_jobs' in sql}"
                ",bound="
                f"{'private-pending-value' not in sql}"
            ),
        )
    plan.lock = LockMode.UPDATE
    sql = connection.toSql(plan)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"sqlserver_update_lock={'WITH (UPDLOCK, ROWLOCK)' in sql}")  # noqa: T201


class DatabaseDialectsDemoCommand(BaseCommand):
    """Inspect SQL compilation inside the current application runtime."""

    signature: str = "db:dialects-demo"
    description: str = "Check SQL compilation without executing database statements."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the synchronous preview checks without opening a connection.

        Returns
        -------
        int
            Zero after the compilation checks complete.
        """
        main()
        return 0
```

```shell
uv run orionis db:dialects-demo
```

Cada motor muestra `prefix=True,bound=True`; la última línea de SQL Server muestra `True`. SQLite omite el bloqueo de fila; SQL Server compila `UPDLOCK`/`ROWLOCK` (o `HOLDLOCK`/`ROWLOCK` para shared). Solo una prueba transaccional en el servidor demuestra el comportamiento real de los locks.

## Modos Oracle y conteos SQL Server

Oracle Thin usa async nativo. Con `DB_ORACLE_THICK_MODE=bool:true`, Orionis inicializa Oracle Client y utiliza un motor Core bloqueante con un worker reservado por checkout. Las conexiones Oracle del proceso deben coincidir en el modo. Es independiente del conector Redshift, aunque ambos usan el adaptador con threads.

Los UPDATE/DELETE planificados de SQL Server consultan el conteo en la misma conexión inmediatamente después del statement; añade un round trip y trata `NOCOUNT` y conteos afectados por triggers. Un `execute()` SQL directo conserva el resultado del driver, sin esa garantía de escritura planificada. `StrictTimestamp` en SQL Server es TIMESTAMP/rowversion nativo, no una fecha; para fechas y horas utiliza `DateTime`.

## Comprobaciones del despliegue

Valida conector y bibliotecas del sistema, confianza TLS, migraciones, identidades, constraints, bloqueos, precisión temporal y cancelación en una instancia de pruebas identificada. Comprueba permisos con las credenciales de aplicación y la recuperación de transacciones fallidas. Conserva backups y prueba restauración antes de comandos destructivos. No publiques credenciales, previews SQL literales ni configuración compilada en logs. Ningún ejemplo local de este bloque acredita validación real de Oracle, SQL Server o Redshift.
