---
title: "Migraciones y evolución del esquema"
description: "Generadores, comandos completos, lotes, reversiones, transacciones y API del migrador."
editUrl: true
lastUpdated: false
---

Estos ejemplos operativos se ejecutan únicamente sobre una conexión de aprendizaje propia, aquí `docs_database`, registrada en la aplicación actual. Antes de un comando que ejecute migraciones o seeders, inspecciona todos los archivos descubiertos y sus conexiones explícitas: seleccionar un destino no filtra archivos ni limita un `DB.connection(...)` escrito dentro de ellos. Los comandos de reversión/borrado son referencias opcionales para recursos descartables propios, no pasos del recorrido inicial. Conserva las migraciones y datos de negocio.

Trabaja desde la raíz de tu aplicación existente y conserva su entorno, conexión y esquema actuales. La [introducción](/es/database) muestra cómo consultar desde un servicio. Los módulos completos de comprobación usan datos sintéticos propios y son opcionales; no se requiere preparar la conexión SQLite del ejemplo para leer esta referencia. Las declaraciones de esquema no ejecutan SQL hasta llamar a una operación de migración o Schema.

Las migraciones son clases async que describen cambios físicos ordenados. up aplica el cambio y down describe su reversión. Cada archivo aplicado queda registrado en la tabla migrations, en la misma conexión. Los [seeders](/es/database/seeders) tienen su propio historial y se ejecutan después de disponer del esquema.


<a id="demo-products-migration"></a>

Los cambios DDL y datos iniciales pertenecen al proceso de evolución controlada de tu aplicación, no a cada petición HTTP. Conserva sus archivos e historial aplicados. Los ejemplos `demo_*` son opcionales y se ejecutan solo sobre su conexión de comprobación; crea una migración o seeder nuevo únicamente cuando tu dominio realmente lo requiera. Antes de cualquier comando que aplique pendientes, inspecciona su alcance: no ejecuta solo el archivo visible en esta página.

## Primera migración completa

Genera la tabla de productos utilizada en la introducción:

```shell
uv run orionis make:database-migration create_demo_products
```

El archivo real contiene la hora de la aplicación, por ejemplo `database/migrations/m20261215155227_create_demo_products.py`. Conserva el nombre generado en tu proyecto. Sustituye todo su contenido por:

```python
"""Create the product table used by the introductory database example."""

from orionis.database import Migration
from orionis.support.facades import Schema


class CreateDemoProducts(Migration):
    """Create and remove only the demonstration product table."""

    async def up(self) -> None:
        """Create products with a generated key and unique name.

        Returns
        -------
        None
            Create the table on the migration's selected connection.
        """
        async with Schema.create("demo_products") as table:
            table.id()
            table.string("name", 100).unique()
            table.integer("stock").default(0)

    async def down(self) -> None:
        """Remove the demonstration products and their table.

        Returns
        -------
        None
            Drop the table when reversing this migration.
        """
        await Schema.drop("demo_products")
```

```shell
uv run orionis migrate:status --database docs_database
uv run orionis migrate --database docs_database
uv run orionis migrate:status --database docs_database
uv run orionis db:table demo_products --database docs_database
uv run orionis migrate --database docs_database
```

Antes de aplicar, status muestra este stem como Pending. Después aparece Ran con su lote; la inspección muestra `id`, `name` y `stock`. Repetir `migrate` informa que no hay pendientes y conserva los registros. La restricción de `name` evita nombres duplicados; omitir stock asigna cero. Generar la migración no crea una tabla SQL. No generes otra copia si ya seguiste la introducción. El ejemplo posterior de `flags` es otro ejercicio opcional, no un requisito de `demo_products`.

Para comprobar la reversión **solo en la conexión de aprendizaje desechable**, ejecuta `uv run orionis migrate:rollback --database docs_database --step 1` y después `uv run orionis migrate --database docs_database`. La reversión llama a `down()` y borra los productos de esa tabla. `--step` cuenta lotes, por lo que puede revertir otros archivos aplicados en el mismo lote; revisa status primero. No recupera filas eliminadas por `down()`.

<a id="framework-storage-tables"></a>

## Preparar las tablas internas del framework

`auth:migrate`, `cache:migrate`, `schedule:migrate` y `session:migrate` preparan el almacenamiento SQL interno junto al comando existente `queue:migrate`. Crean las tablas faltantes desde las definiciones incluidas en Orionis, de forma independiente de las migraciones de aplicación. No descubren archivos dentro de `database/` ni agregan registros al historial `migrations`.

| Comando | Tablas configuradas | Conexión SQL |
|---|---|---|
| [`auth:migrate`](/es/database/commands#auth-migrate) | `AUTH_TOKEN_TABLE` (`personal_access_tokens`), `AUTH_PASSWORD_RESET_TABLE` (`password_reset_tokens`) y las cinco tablas de autorización. | Conexión predeterminada de la aplicación. |
| [`cache:migrate`](/es/database/commands#cache-migrate) | `DB_CACHE_TABLE` (`cache`) y `DB_CACHE_LOCK_TABLE` (`cache_locks`) | `DB_CACHE_CONNECTION`. |
| [`queue:migrate`](/es/database/commands#queue-migrate) | Cada tabla de cola SQL y su tabla de claves únicas (`jobs` y `jobs_unique` con `QUEUE_TABLE=jobs`), además de `QUEUE_FAILED_TABLE` (`failed_jobs`) | La conexión SQL de cada cola, incluida `QUEUE_DB_CONNECTION`, y `QUEUE_FAILED_DB_CONNECTION` para fallos. |
| [`schedule:migrate`](/es/database/commands#schedule-migrate) | `DB_TASK_TABLE` (`scheduler_tasks`) | `DB_TASK_CONNECTION`. |
| [`session:migrate`](/es/database/commands#session-migrate) | `SESSION_DB_TABLE` (`sessions`) | `SESSION_DB_CONNECTION`. |

Las conexiones son nombres declarados en `config/database.py`; las conexiones opcionales omitidas usan la predeterminada. Ejecuta el comando pertinente desde la raíz de la aplicación, por ejemplo:

```shell
uv run orionis auth:migrate
```

Estos comandos solo aceptan `-h`/`--help`, **no `--database`**. Configura su destino antes de ejecutarlos. Pueden preparar SQL aunque el driver activo correspondiente use memoria, archivos, Redis o `sync`; cache y scheduler requieren que exista su configuración `stores.database`. No arrancan workers, ejecutan tareas programadas ni cambian el driver activo.

Los nombres de todas las tablas de autenticación, cache, colas y sesiones respetan el prefijo de su conexión SQL. El scheduler utiliza el esquema e índices nativos de APScheduler y toma `DB_TASK_TABLE` directamente, sin aplicar ese prefijo. La conexión requiere los permisos DDL y las garantías del backend correspondientes, incluidas restricciones de unicidad efectivas.

Repetir un comando conserva las filas y tablas existentes. No ejecuta `DROP` ni `ALTER`, repara esquemas incompatibles ni traslada datos después de cambiar la configuración. Usa una migración de aplicación explícita para un cambio deliberado de esquema. La preparación correcta devuelve `0`; un fallo de almacenamiento o configuración reportado devuelve `1`.

<a id="authentication-storage"></a>

### Almacenamiento de autenticación

`auth:migrate` prepara `permissions`, `roles`, `model_has_permissions`, `model_has_roles` y `role_has_permissions`, además de las tablas configuradas de tokens personales y recuperación de contraseñas. Los nombres de estas dos tablas configurables deben ser distintos entre sí y de las cinco tablas de autorización, sin distinguir mayúsculas. Configúralos antes de ejecutar el comando: una colisión se rechaza antes de crear almacenamiento.

El core proporciona el esquema técnico. La identidad (`users`, su modelo y su migración), el dominio, los nombres de capacidades del negocio, sus asignaciones y las policies pertenecen a la aplicación. En una base nueva, ejecuta esta secuencia para que los seeders dispongan de todas sus tablas:

```shell
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

Esta secuencia de autenticación usa la conexión predeterminada actual de las identidades, **no `docs_database`**. Ejecútala solo después de revisar las migraciones y seeders pendientes. `auth:migrate` no permite seleccionar conexión: no mezcles su destino predeterminado con migraciones o seeders de autorización dirigidos a otra conexión. Es un flujo operativo separado, no un requisito de los comandos con productos sintéticos.

Un emisor JWT habilitado crea además dos tablas de renovación en `auth.jwt.connection` (la predeterminada cuando se omite). Un verificador sin clave privada no crea esas tablas. El comando valida colisiones de nombres en cada conexión seleccionada antes de crear tablas; conserva los esquemas existentes sin actualizarlos.

`auth:migrate` no crea usuarios ni inserta roles, permisos o cuentas de administrador. Tampoco ejecuta seeders. `migrate --seed` no prepara por sí solo el almacenamiento interno de auth; usa la secuencia anterior cuando un seeder dependa de él.

Conserva las migraciones de aplicación ya ejecutadas y las definiciones de esquema que importan para poder revertir los lotes registrados. Los comandos de almacenamiento interno crean tablas faltantes; usa una migración de aplicación explícita para modificar una tabla existente.

## Generar una migración

```shell
uv run orionis make:database-migration create_flags
```

Utiliza la invocación mostrada. El comando real es make:database-migration, con name: str obligatorio y solo -h/--help como opción de ayuda; no existe --create, --table ni --force. El generador usa la ruta database_migrations, normalmente database/migrations. Crea un archivo `m<YYYYmmddHHMMSS>_create_flags.py`, con la hora de la aplicación, y clase CreateFlags con up/down async vacíos. El prefijo m permite importar el archivo como módulo Python.

Elige snake_case para nombres predecibles. Se aceptan subdirectorios con / o \, por ejemplo catalog/create_flags. Los componentes se normalizan a minúsculas y deben formar módulos Python (letras, dígitos y guion bajo, comenzando por letra). El generador elimina una extensión del nombre; rechaza rutas absolutas, componentes vacíos, `.` y `..`. Los directorios necesarios se crean. Un archivo existente produce error y no se sobrescribe; dos nombres iguales creados en el mismo segundo pueden coincidir.

Completa el contenido generado:

```python
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateFlags(Migration):
    """Create and remove the optional flags table."""

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with Schema.create("flags") as table:
            table.id()
            table.string("name", 80)
            table.unique("name", name="uq_flags_name")

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await Schema.drop("flags")
```

<a id="migration-contract"></a>

## Descubrimiento y orden

El runner descubre recursivamente módulos en la ruta configurada e importa subclases locales de `Migration`. No exige inicializadores de paquete. Ignora reexportaciones y módulos de inicialización. Cada archivo debe tener una sola subclase local inequívoca: dos clases para la misma identidad producen `ValueError`. La identidad es el nombre de archivo sin extensión, no el nombre de clase ni el directorio: dos subdirectorios con el mismo stem también colisionan. Los archivos se ordenan lexicográficamente; el prefijo temporal conserva el orden de creación.

El descubrimiento se guarda en la instancia de `Migrator`. Un proceso nuevo ve archivos nuevos. No renombres, elimines ni cambies una migración ya aplicada: el historial usa esa identidad y down podría dejar de resolver. Para cambios futuros añade otro archivo y conserva los schemas versionados.

<a id="commands"></a>

## Todos los comandos y opciones

[Referencia de comandos de Database](/es/database/commands): sintaxis, argumentos y opciones para migraciones de aplicación, almacenamiento interno, inspección y borrado.

Los comandos de migraciones de aplicación de la tabla siguiente se ejecutan desde la raíz mediante orionis <comando> o uv run orionis <comando>. Sus opciones comunes son --database NAME o -d NAME (str opcional, None usa la conexión default) y -h/--help. El nombre debe estar declarado en config/database.py. Los comandos de almacenamiento interno anteriores no admiten --database.

| Comando | Opciones propias | Resultado |
|---|---|---|
| migrate | --seed, bool False por defecto | Aplica pendientes; si se indica --seed, ejecuta seeders pendientes después del éxito. También los ejecuta si no había migraciones nuevas. |
| migrate:status | Ninguna | Muestra migraciones descubiertas, estado y lote; puede crear la tabla de historial vacía. |
| migrate:rollback | --step N / -s N, int opcional, efectivo 1 | Revierte los últimos N lotes. |
| migrate:reset | Ninguna | Ejecuta down de todas las aplicadas, en orden inverso. |
| migrate:refresh | --step N / -s N, int opcional, None significa todas | Revierte los lotes seleccionados y vuelve a aplicar pendientes. |
| migrate:fresh | Ninguna | Reset, eliminación del historial migrations/seeders y nueva aplicación como lote 1. |
| seed / db:seed | Ninguna | Ejecuta seeders pendientes; ver su [guía](/es/database/seeders). |

```shell
uv run orionis migrate:status --database docs_database

uv run orionis migrate --seed --database docs_database

uv run orionis migrate --database reporting

uv run orionis migrate:rollback --step 1 --database docs_database

uv run orionis migrate:refresh --step 2 --database docs_database
```

step cuenta **lotes, no archivos** y debe ser un entero positivo. Una invocación migrate comparte un lote entre sus pendientes, pero cada archivo tiene su propia transacción. rollback revierte los registros más recientes dentro de los últimos lotes. refresh no acepta --seed; ejecuta seed después si deseas poblar de nuevo. fresh tampoco acepta --seed y **no borra todas las tablas arbitrariamente**: depende de down para retirar las tablas registradas; las tablas ajenas se conservan.

## Transacciones e historial

```mermaid
sequenceDiagram
    accTitle: Aplicar una declaración de base de datos
    accDescr: Sigue la operación de esquema o datos a través de su conexión e historial.
    participant CLI as Orionis CLI
    participant M as Migrator
    participant DB as Selected connection
    participant U as Migration
    CLI->>M: migrate(connection)
    M->>DB: Read migration history
    loop Pending files in lexical order
        M->>DB: Begin transaction
        M->>U: Build through container and await up()
        U->>DB: Schema / DB operations
        M->>DB: Insert migration, batch, migrated_at
        alt Success
            M->>DB: Commit
        else Failure
            M->>DB: Rollback and propagate error
        end
    end
```

La tabla migrations contiene id autogenerado, migration único, batch y migrated_at como segundos epoch. Dentro de cada operación se fija la conexión contextual: las llamadas no calificadas de `DB`, `Schema` y resolución ORM la respetan. Una conexión seleccionada explícitamente puede escapar de esa transacción; mantén los cambios del archivo en su conexión objetivo. Las migraciones se construyen con app.build: admiten inyección por constructor; up/down se llaman sin argumentos y no reciben inyección por método.

```python
from orionis.database import Migration
from orionis.database.contracts.schema import ISchema


class CreateAuditEntries(Migration):
    """Apply audit schema changes through the injected schema service."""

    def __init__(self, schema: ISchema) -> None:
        """Retain the injected database dependency.

        Parameters
        ----------
        schema : ISchema
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        self._schema = schema

    async def up(self) -> None:
        """Apply the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with self._schema.create("audit_entries") as table:
            table.id()
            table.string("message", 255)

    async def down(self) -> None:
        """Reverse the documented schema change.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await self._schema.drop("audit_entries")
```

Un error aborta el archivo actual, revierte su transacción e impide registrar su éxito. Los archivos previos del mismo lote ya pueden estar confirmados; volver a ejecutar aplica los restantes. **La reversibilidad del DDL depende del motor**: motores con commits implícitos no garantizan restaurar una tabla solo por hacer rollback. down es código explícito y debe probarse. El runner no proporciona un bloqueo de despliegue global entre varios procesos de migración; coordina un ejecutor por conexión.

Una reversión parcial conserva el historial seeders. Cuando se revierte la última migración aplicada, ese historial se elimina junto al último paso; seed puede volver a ejecutarse tras reconstruir. reset deja el historial migrations vacío; fresh elimina y recrea el historial como primer lote.

<a id="migrator-init"></a>

## API programática de `Migrator`

`Migrator`(app: `IApplication`, conn_manager: `IConnectionManager`) puede recibirse mediante inyección en comandos propios. Todas sus operaciones son async; connection=None usa default y events=None no informa progreso. No hay selección por archivo ni parámetro force.

<a id="migrator-migrate"></a>

### migrate

```text
async migrate(*, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

Devuelve list[str] de identidades aplicadas en orden. Sin pendientes devuelve []. Esta API no ejecuta seeders: --seed pertenece al comando CLI.

```python
from orionis.database import Migrator


async def migrate_example(migrator: Migrator) -> list[str]:
    """Apply pending migrations on the default connection.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.migrate(connection=None, events=None)
```

<a id="migrator-rollback"></a>

### rollback

```text
async rollback(steps: int=1, *, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

Devuelve list[str] de revertidas en orden inverso. steps=1 por defecto; valores no enteros, bool o <1 producen `ValueError`. Una identidad aplicada sin archivo produce `MigrationNotFoundException` antes de iniciar reversiones.

```python
from orionis.database import Migrator


async def rollback_example(migrator: Migrator) -> list[str]:
    """Reverse the latest applied migration batch.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.rollback(steps=1, connection=None, events=None)
```

<a id="migrator-reset"></a>

### reset

```text
async reset(*, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

Revierte todas y devuelve identidades en orden inverso; [] si no había aplicadas. Propaga errores de down y archivos faltantes.

```python
from orionis.database import Migrator


async def reset_example(migrator: Migrator) -> list[str]:
    """Reverse all applied migrations on the default connection.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.reset(connection=None, events=None)
```

<a id="migrator-refresh"></a>

### refresh

```text
async refresh(steps: int | None=None, *, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

steps=None equivale a reset seguido de migrate; steps=N equivale a rollback(N) seguido de migrate. Devuelve las nuevas identidades aplicadas, no las revertidas.

```python
from orionis.database import Migrator


async def refresh_example(migrator: Migrator) -> list[str]:
    """Reverse and reapply migrations on the default connection.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.refresh(steps=None, connection=None, events=None)
```

<a id="migrator-fresh"></a>

### fresh

```text
async fresh(*, connection: str | None=None, events: MigrationEvents | None=None) -> list[str]
```

Reset, eliminación del historial migrations y seeders residual, y migrate. Devuelve las identidades reaplicadas. No reemplaza un down incorrecto ni elimina tablas no registradas.

```python
from orionis.database import Migrator


async def fresh_example(migrator: Migrator) -> list[str]:
    """Rebuild migration histories and reapply discovered files.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[str]
        Result produced by the documented database operation.
    """
    return await migrator.fresh(connection=None, events=None)
```

<a id="migrator-status"></a>

### status

```text
async status(*, connection: str | None=None) -> list[dict[str, Any]]
```

Devuelve list[dict] en orden descubierto con migration: str, ran: bool, batch: int | None. Solo enumera archivos descubiertos, no una lista independiente de todos los registros históricos.

```python
from orionis.database import Migrator


async def status_example(migrator: Migrator) -> list[dict[str, object]]:
    """Retrieve the state of discovered migration files.

    Parameters
    ----------
    migrator : Migrator
        Value supplied to the documented operation.

    Returns
    -------
    list[dict[str, object]]
        Result produced by the documented database operation.
    """
    return await migrator.status(connection=None)
```

```python
from orionis.console.base.command import BaseCommand
from orionis.database import Migrator


class InspectMigrations(BaseCommand):
    """Display discovered migration states on the configured connection."""

    signature = "database:inspect-migrations"
    description = "Show migration history for the default connection."

    async def handle(self, migrator: Migrator) -> None:
        """Execute the documented database command.

        Parameters
        ----------
        migrator : Migrator
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        rows = await migrator.status()
        self.table(
            ["Migration", "Ran", "Batch"],
            [[row["migration"], row["ran"], row["batch"]] for row in rows],
        )
```

```python
[
    {"migration": "m20261022090000_create_flags", "ran": True, "batch": 1},
    {"migration": "m20261022090100_create_audit_entries", "ran": False, "batch": None},
]
```

El segundo bloque ilustra el resultado, no es un archivo de migración. Las firmas del contrato `IMigrator` coinciden con esas operaciones.

<a id="migrationevents"></a>

## Progreso y errores

```python
from orionis.console.base.command import BaseCommand
from orionis.database import Migrator
from orionis.database.migrations.events import MigrationEvents


class ApplyMigrations(BaseCommand):
    """Apply pending migrations and report synchronous progress events."""

    signature = "database:apply-migrations"
    description = "Apply pending migrations and show progress."

    async def handle(self, migrator: Migrator) -> None:
        """Execute the documented database command.

        Parameters
        ----------
        migrator : Migrator
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        events = MigrationEvents(
            on_start=lambda name: self.info(f"Starting {name}"),
            on_success=lambda name, elapsed: self.info(f"Done {name}: {elapsed:.2f}s"),
            on_error=lambda name, elapsed: self.error(f"Failed {name}: {elapsed:.2f}s"),
        )
        applied = await migrator.migrate(connection=None, events=events)
        self.info(f"Applied: {len(applied)}")
```

`MigrationEvents`(*, on_start: Callable[[str], None] | None = None, on_success: Callable[[str, float], None] | None = None, on_error: Callable[[str, float], None] | None = None) es frozen/slots y acepta callbacks síncronos. started(name) llama on_start; succeeded(name, elapsed) llama on_success; failed(name, elapsed) llama on_error. Los tres métodos devuelven None; elapsed se mide en segundos. NO_EVENTS es la instancia sin callbacks.

Mantén los callbacks como observadores: started precede la transacción y succeeded sigue al commit. Un callback de éxito fallido no demuestra rollback. Si error falla mientras ya existe un fallo de ejecución, el runner informa ese fallo secundario y conserva el error original. `SeederEvents` es un alias del mismo tipo.

Un nombre de conexión inexistente produce `ConnectionNotFoundException`. Un tipo sin builder o un DDL inválido produce `QueryException`. Un módulo con errores Python falla al importar. Una migración ambigua produce `ValueError`. No hay opciones de ejecución ficticia, salto de archivos, confirmación de producción ni compatibilidad automática con DDL de otros motores. Para evolucionar tablas existentes utiliza [alteraciones verificadas](/es/database/schema-alterations).

<a id="migration-connection-context"></a>

### Contexto de conexión para integraciones

```text
current_migration_connection() -> IConnection | None
migration_connection_scope(connection: IConnection) -> Generator[None]
```

Se encuentran en orionis.database.migrations.context. La primera consulta la conexión contextual sin crearla; la segunda es un contextmanager síncrono que fija y restaura el ContextVar en finally. El migrador y los seeders lo gestionan automáticamente; utilizar el contexto por sí solo no abre una transacción, no confirma ni revierte. Si implementas otro runner, conserva la misma tarea async y combina este contexto con la transacción real de la conexión.

```text
MigrationEvents.started(name: str) -> None
MigrationEvents.succeeded(name: str, elapsed: float) -> None
MigrationEvents.failed(name: str, elapsed: float) -> None
```

Los scopes de conexión de migración y seeder expiran cuando sale su propietario, incluidas copias heredadas por tareas hijas. El descubrimiento omite inicializadores de paquete, deduplica alias de la misma clase y propaga errores de recorrido del sistema de archivos. Mantén el trabajo dentro de la operación propietaria y espéralo antes de salir.

Los callbacks de progreso son observadores síncronos: start precede la transacción y success sigue al commit. Si falla el callback de éxito, el cambio puede estar confirmado. Si falla error mientras ya existe un fallo de ejecución, el runner informa el fallo secundario y conserva el error original.

Cuando JWT está habilitado expresamente para emisión, `auth:migrate` también prepara sus tablas configuradas de refresh tokens y familias en `auth.jwt.connection`; con JWT deshabilitado no crea ese almacenamiento. Estas tablas siguen siendo independientes del historial de migraciones de aplicación.

Prueba el contrato de callbacks con la conexión de demostración. El ejecutor emite estos eventos en el flujo normal.

```python
from orionis.database.migrations.context import (
    current_migration_connection, migration_connection_scope,
)
from orionis.database.migrations.events import MigrationEvents
from time import monotonic

connection = manager.connection("docs_database")
events = MigrationEvents(on_start=print, on_success=print, on_error=print)
started_at = monotonic()
events.started("inspect_products")
try:
    with migration_connection_scope(connection):
        async with connection.transaction():
            active = current_migration_connection()
            print(await active.select("SELECT id FROM demo_products"))
except Exception:
    events.failed("inspect_products", monotonic() - started_at)
    raise
else:
    events.succeeded("inspect_products", monotonic() - started_at)
```
