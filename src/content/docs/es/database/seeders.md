---
title: "Seeders y datos iniciales"
description: "Generación, ejecución ordenada, reclamaciones, transacciones e integración con factories."
editUrl: true
lastUpdated: false
---

Estos ejemplos operativos se ejecutan únicamente sobre una conexión de aprendizaje propia, aquí `docs_database`, registrada en la aplicación actual. Antes de un comando que ejecute migraciones o seeders, inspecciona todos los archivos descubiertos y sus conexiones explícitas: seleccionar un destino no filtra archivos ni limita un `DB.connection(...)` escrito dentro de ellos. Los comandos de reversión/borrado son referencias opcionales para recursos descartables propios, no pasos del recorrido inicial. Conserva las migraciones y datos de negocio.

Trabaja desde la raíz de tu aplicación existente y conserva su entorno, conexión y esquema actuales. La [introducción](/es/database) muestra cómo consultar desde un servicio. Los módulos completos de comprobación usan datos sintéticos propios y son opcionales; no se requiere preparar la conexión SQLite del ejemplo para leer esta referencia. Las declaraciones de esquema no ejecutan SQL hasta llamar a una operación de migración o Schema.

Un seeder describe datos iniciales o de desarrollo en una clase con run async. `SeederRunner` descubre los archivos pendientes y registra su ejecución en la tabla seeders. Un seeder registrado no se repite en esa conexión; una factory genera modelos cada vez que la invocas y no sustituye ese historial. Migra primero las tablas utilizadas.

Si un seeder crea roles, permisos o sus asignaciones, prepara también las tablas internas con [`auth:migrate`](/es/database/commands#auth-migrate). Para una base nueva, ejecuta `uv run orionis migrate`, `uv run orionis auth:migrate` y luego `uv run orionis seed`. `migrate --seed` no prepara por sí solo ese almacenamiento. Los datos y privilegios del negocio siguen definidos por tus seeders; el comando de auth solo crea las tablas faltantes.


Los cambios DDL y datos iniciales pertenecen al proceso de evolución controlada de tu aplicación, no a cada petición HTTP. Conserva sus archivos e historial aplicados. Los ejemplos `demo_*` son opcionales y se ejecutan solo sobre su conexión de comprobación; crea una migración o seeder nuevo únicamente cuando tu dominio realmente lo requiera. Antes de cualquier comando que aplique pendientes, inspecciona su alcance: no ejecuta solo el archivo visible en esta página.

## Primer seeder completo con historial

Aplica primero la [migración de productos](/es/database/migrations#demo-products-migration) y después genera:

```shell
uv run orionis make:database-seeder demo_products
```

Conserva el nombre temporal real terminado en `_demo_products_seeder.py` y sustituye todo su contenido por:

```python
"""Populate the introductory table with two synthetic seed products."""

from orionis.database import Seeder
from orionis.support.facades import DB


class DemoProductsSeeder(Seeder):
    """Add initial products once through tracked seeder execution."""

    async def run(self) -> None:
        """Insert the fixed synthetic products on the runner's connection.

        Returns
        -------
        None
            Insert the two records inside the runner's transaction.
        """
        await DB.table("demo_products").insert([
            {"name": "Seed notebook", "stock": 7},
            {"name": "Seed pencil", "stock": 12},
        ])
```

```shell
uv run orionis seed --database docs_database
uv run orionis db:table demo_products --database docs_database
uv run orionis seed --database docs_database
```

La primera ejecución registra este stem e inserta exactamente los dos productos seed nombrados; el registro introductorio `Notebook` puede coexistir. La inspección cuenta todos los productos. La segunda ejecución informa que no hay pendientes y no duplica esos nombres. Editar un archivo ya completado no lo repite: añade otro seeder para otro cambio. Si alguien insertó antes esos nombres fuera del seeding registrado, el conflicto UNIQUE es un error; el runner no fusiona filas arbitrarias silenciosamente. Los ejemplos posteriores de `flags` son independientes y necesitan su migración opcional correspondiente.

La hora del generador es variable; no copies una fecha histórica a otro archivo. El historial pertenece a la conexión SQL seleccionada. Un seeder no tiene `down()`; su nombre no crea capacidad de rollback.

## Crear un seeder

```shell
uv run orionis make:database-seeder default_flags
```

El comando recibe un `name` obligatorio y escribe en `database_seeders`, normalmente `database/seeders`. Añade al archivo el prefijo `sYYYYMMDDHHMMSS_` con la hora de la aplicación. Por ejemplo, `default_flags` crea un archivo como `s20261022090000_default_flags_seeder.py` con la clase `DefaultFlagsSeeder`. El generador añade el sufijo `Seeder` solo si falta.

El stub importa `Seeder` y genera async def run(self) -> None vacío. No hay flags de sobrescritura ni selección de modelo. Se admiten subdirectorios y se crean automáticamente; se rechazan rutas absolutas, . y .., componentes vacíos o nombres que no forman módulos. Los archivos existentes no se sobrescriben.

Completa el archivo generado. La tabla flags pertenece a la [migración de ejemplo](/es/database/migrations).

```python
from orionis.database import Seeder
from orionis.support.facades import DB


class DefaultFlagsSeeder(Seeder):
    """Insert the initial flag through tracked seeder execution."""

    async def run(self) -> None:
        """Insert the initial records for this seeder.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await DB.table("flags").insert({"name": "enabled"})
```

<a id="seeder-contract"></a>

## Ejecutar pendientes

[Referencia de comandos de Database](/es/database/commands): sintaxis, argumentos y opciones para migraciones de aplicación, almacenamiento interno, inspección y borrado.

```shell
uv run orionis seed --database docs_database

uv run orionis db:seed --database reporting

uv run orionis migrate --seed --database docs_database
```

Cada par de líneas es alternativo. seed y db:seed tienen el mismo comportamiento. Admiten --database NAME / -d NAME (str opcional, None usa default) y -h/--help. No hay argumento de clase, --class, --force, --count ni --seed en esos dos comandos. migrate --seed es la variante que aplica migraciones y después ejecuta seeders. El fallo de un seeder no deshace migraciones confirmadas previamente.

## Orden e identidad

Los archivos se descubren recursivamente y se ordenan por stem lexicográfico. Solo cuentan subclases de `Seeder` definidas localmente; reexportaciones no se ejecutan. Cada identidad debe corresponder a una clase inequívoca. Dos clases locales en el mismo archivo o el mismo stem en subdirectorios distintos producen `ValueError`. No se necesitan archivos __init__.py adicionales.

Los seeders generados se ordenan por la marca temporal del prefijo. Si dos comparten la misma marca, el resto del nombre determina el orden. Por ejemplo, `s20261022090000_roles_seeder.py` se ejecuta antes que `s20261022090000_users_seeder.py`. Una tabla no se crea porque el seeder use su modelo. Si necesitas cambiar datos sembrados en producción, añade un nuevo seeder en lugar de renombrar o editar uno ejecutado. El descubrimiento queda cacheado en la instancia del runner.

## Transacción, exclusión y errores

```mermaid
flowchart TD
    accTitle: Aplicar una declaración de base de datos
    accDescr: Sigue la operación de esquema o datos a través de su conexión e historial.
    A[Discover seeders] --> B[Read committed identities]
    B --> C[Next pending file]
    C --> D[Begin transaction]
    D --> E[Insert unique claim: seeded_at 0]
    E -->|Claim accepted| F[Build seeder and await run]
    F --> G[Update completion timestamp]
    G --> H[Commit data and history]
    E -->|Conflict| I[Rollback and check committed claim]
    I -->|Already completed| J[Skip this file]
    I -->|Not completed| K[Propagate query failure]
    F -->|Exception| L[Rollback data and claim]
```

seeders contiene id, seeder único, batch y seeded_at (segundos epoch). Cada seeder se reclama mediante su identidad única antes de ejecutar run; el dato y el registro se confirman en la misma transacción. Si otra ejecución ya confirmó la identidad, la segunda la omite. Una reclamación fallida que no corresponde a un seeder completado propaga su `QueryException`; no se transforma cualquier error de base en un salto silencioso.

Un error de run revierte las escrituras de datos transaccionales y su reclamación: sigue pendiente para reintentar. Esa garantía no incluye DDL con commits implícitos; conserva los cambios de esquema en migraciones y comprueba las transacciones del motor. Los seeders previos pueden estar confirmados; no hay una transacción global del conjunto. Mantén las operaciones en la conexión contextual y la misma tarea async. No envíes correos ni servicios externos suponiendo que rollback los deshará. La reclamación necesita restricciones UNIQUE efectivas: **Redshift rechaza seed antes de comenzar** porque no puede garantizarlas.

## Inyección de dependencias

`SeederRunner` usa app.build para construir la clase, por lo que el constructor puede recibir servicios. run se llama sin argumentos: no se inyectan parámetros adicionales en ese método. Este ejemplo sustituye la fachada por el contrato real de Query Builder:

```python
from orionis.database import Seeder
from orionis.orm.contracts.query_builder import IQueryBuilder


class DefaultFlagsSeeder(Seeder):
    """Insert the initial flag through tracked seeder execution."""

    def __init__(self, db: IQueryBuilder) -> None:
        """Retain the injected database dependency.

        Parameters
        ----------
        db : IQueryBuilder
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        self._db = db

    async def run(self) -> None:
        """Insert the initial records for this seeder.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await self._db.table("flags").insert({"name": "enabled"})
```

Consulta también [`Faker`](/es/faker) para datos simulados.

## Modelos y factories

Para este ejercicio opcional de factories, aplica primero la migración completa `CreateProducts` del [final del catálogo de tipos](/es/database/column-types#aplicar-una-declaración-completa). Crea `products` con `id`, `name`, `price`, `active` y timestamps anulables compatibles. Conserva esa migración separada de `demo_products`.

El siguiente archivo funciona como seeder una vez creada products con id, name y price. `Factory.definition` es síncrono; create es async y persiste por el flujo normal del modelo. El runner ya proporciona la transacción que rodea las 20 inserciones.

```python
from decimal import Decimal
from typing import Any
from orionis.database import Seeder
from orionis.orm import Integer, Model, Numeric, String
from orionis.orm.factories import Factory


class Product(Model):
    """Map factory product attributes to the existing products table."""

    table = "products"
    timestamps = False
    fillable = ("name", "price")
    id = Integer().primary().autoIncrement()
    name = String(120)
    price = Numeric(12, 2)


class ProductFactory(Factory[Product]):
    """Generate a fixed synthetic product for the factory exercise."""

    model = Product

    def definition(self) -> dict[str, Any]:
        """Return the attributes for a demonstration model.

        Returns
        -------
        dict[str, Any]
            Result produced by the documented database operation.
        """
        return {"name": "Demo product", "price": Decimal("9.50")}


class DemoProductsSeeder(Seeder):
    """Insert the initial records described by this seeder."""

    async def run(self) -> None:
        """Insert the initial records for this seeder.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        await ProductFactory().count(20).create()
```

Los registros tienen valores repetidos deliberadamente y la tabla no declara UNIQUE(name). Para variaciones, secuencias, `Faker`, relaciones y estados utiliza la [guía de factories](/es/orm/factories). No esperes que `Factory` cree tablas o asigne relaciones por sí sola.

<a id="seederrunner-seed"></a>

## API de `SeederRunner`

En una prueba de integración que controla los seeders descubiertos y la base de datos, construye el ejecutor con la aplicación y el gestor inyectado.

```python
from orionis.database import SeederRunner

runner = SeederRunner(app, manager)
completed = await runner.seed(connection="docs_database")
print(completed)
```

<a id="seederrunner-init"></a>

```text
SeederRunner(app: IApplication, conn_manager: IConnectionManager)
async seed(*, connection: str | None=None, events: SeederEvents | None=None) -> list[str]
```

seed devuelve list[str] de identidades completadas por esa llamada en orden, o [] cuando no hay pendientes o las reclamó otra ejecución. connection=None usa default; events=None desactiva progreso. `SeederEvents` es alias de `MigrationEvents` y utiliza callbacks síncronos on_start(name), on_success(name, elapsed) y on_error(name, elapsed). Las propiedades default son None. Ver [eventos de migración](/es/database/migrations#progreso-y-errores) para su firma y métodos started/succeeded/failed.

```python
from orionis.console.base.command import BaseCommand
from orionis.database import SeederRunner
from orionis.database.seeders.events import SeederEvents


class SeedReporting(BaseCommand):
    """Run pending seeders on the configured reporting connection."""

    signature = "database:seed-reporting"
    description = "Run pending seeders on reporting."

    async def handle(self, runner: SeederRunner) -> None:
        """Execute the documented database command.

        Parameters
        ----------
        runner : SeederRunner
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        events = SeederEvents(
            on_start=lambda name: self.info(f"Starting {name}"),
            on_success=lambda name, elapsed: self.info(f"Done {name}: {elapsed:.2f}s"),
            on_error=lambda name, elapsed: self.error(f"Failed {name}: {elapsed:.2f}s"),
        )
        names = await runner.seed(connection="reporting", events=events)
        self.info(f"Completed: {len(names)}")
```

## Ejecutar una clase de forma explícita

No hay selección individual en seed. Cuando tu aplicación necesita invocar una clase específica, puede resolverla e invocar run en un comando propio. Esta es una ejecución explícita **sin registro ni reclamación de `SeederRunner`**; se repetirá cada vez y debes decidir la idempotencia. El ejemplo solo sirve con la variante DefaultFlagsSeeder que no tiene dependencias o con sus dependencias registradas.

```python
# Usa la marca temporal de tu archivo generado.
from database.seeders.s20261022090000_default_flags_seeder import DefaultFlagsSeeder
from orionis.console.base.command import BaseCommand
from orionis.support.facades import DB


class InsertDefaultFlags(BaseCommand):
    """Invoke one known seeder without runner tracking."""

    signature = "database:insert-default-flags"
    description = "Invoke one seeder explicitly without recorded history."

    async def handle(self, seeder: DefaultFlagsSeeder) -> None:
        """Execute the documented database command.

        Parameters
        ----------
        seeder : DefaultFlagsSeeder
            Value supplied to the documented operation.

        Returns
        -------
        None
            Complete the documented database operation.
        """
        async with DB.transaction():
            await seeder.run()
```

## Relación con rollback y reconstrucción

Los seeders no tienen down ni un comando independiente de rollback. Cuando migrate:rollback/reset revierte todas las migraciones aplicadas de una conexión, elimina también el historial seeders. Una reversión parcial lo conserva. migrate:fresh reconstruye ambos historiales y luego requiere seed o migrate --seed para poblar. Conserva datos que deban sobrevivir mediante migraciones cuidadosamente diseñadas, no editando el historial manualmente.

Los errores de descubrimiento del sistema de archivos se propagan en vez de producir una lista pendiente vacía. Si falla la reserva de un seeder, el runner comprueba si otra ejecución lo registró. Si también falla esa lectura de recuperación, el error de reserva permanece como principal y el de lectura se reporta centralmente.

El seeder carece de reversión automática. En este ejemplo `down` pertenece a una migración de la tabla temporal.

```python
from orionis.database import Migration
from orionis.support.facades import DB, Schema


class CreateSeedNotes(Migration):
    async def up(self) -> None:
        async with Schema.create("seed_notes") as table:
            table.id()
            table.string("body", 100)

    async def down(self) -> None:
        await Schema.drop("seed_notes")


async def count_notes() -> int:
    return await DB.connection("docs_database").table("seed_notes").count()
```
