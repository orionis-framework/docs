---
title: "Comandos de Database"
description: "Referencia de 19 comandos: almacenamiento interno, inspección, generadores, migraciones, seeders y borrado, con opciones y ejemplos."
editUrl: true
lastUpdated: false
---

Estos ejemplos operativos se ejecutan únicamente sobre una conexión de aprendizaje propia, aquí `docs_database`, registrada en la aplicación actual. Antes de un comando que ejecute migraciones o seeders, inspecciona todos los archivos descubiertos y sus conexiones explícitas: seleccionar un destino no filtra archivos ni limita un `DB.connection(...)` escrito dentro de ellos. Los comandos de reversión/borrado son referencias opcionales para recursos descartables propios, no pasos del recorrido inicial. Conserva las migraciones y datos de negocio.

Trabaja desde la raíz de tu aplicación existente y conserva su entorno, conexión y esquema actuales. La [introducción](/es/database) muestra cómo consultar desde un servicio. Los módulos completos de comprobación usan datos sintéticos propios y son opcionales; no se requiere preparar la conexión SQLite del ejemplo para leer esta referencia. Las declaraciones de esquema no ejecutan SQL hasta llamar a una operación de migración o Schema.

Esta referencia reúne los comandos de inspección, generación, migración, carga de datos y limpieza de Database. Ejecútalos desde la raíz del proyecto, con el entorno Python y la conexión configurados.

Utiliza **`uv run orionis ...`** desde la raíz del proyecto para seleccionar la CLI instalada en su entorno. Los ejemplos muestran invocaciones individuales, no pares que debas repetir.

Los cambios DDL y datos iniciales pertenecen al proceso de evolución controlada de tu aplicación, no a cada petición HTTP. Conserva sus archivos e historial aplicados. Los ejemplos `demo_*` son opcionales y se ejecutan solo sobre su conexión de comprobación; crea una migración o seeder nuevo únicamente cuando tu dominio realmente lo requiera. Antes de cualquier comando que aplique pendientes, inspecciona su alcance: no ejecuta solo el archivo visible en esta página.

## Primera secuencia de inspección

Después de la [migración de productos](/es/database/migrations#demo-products-migration), ejecuta:

```shell
uv run orionis db:show --database docs_database
uv run orionis db:table demo_products --database docs_database
uv run orionis migrate:status --database docs_database
```

El primero identifica la conexión elegida y su catálogo. El segundo inspecciona la tabla real de tres columnas y cuenta sus filas. El último muestra los stems y lotes descubiertos. No necesitas un cliente SQL gráfico. Los cambios y la inspección requieren permisos para sus operaciones reales; instalar un driver opcional no prueba que la conexión sea utilizable.

## Opciones comunes y selección de conexión

| Opción | Disponible en | Predeterminado y efecto |
| --- | --- | --- |
| `-h`, `--help` | Los 19 comandos | Muestra la ayuda; no ejecuta la operación ni genera archivos. |
| `--database NAME`, `-d NAME` | `db:*` y `migrate*` de esta página | `None`: usa la conexión predeterminada. `NAME` es el nombre registrado de una conexión, no una URL, archivo o nombre de tabla. |

Los generadores `make:*` no admiten `--database`: crean archivos y utilizan las [rutas de aplicación](/es/getting-started/architecture-and-lifecycle). Configura la conexión en [Database](/es/database/configuration); los ejemplos con `--database sqlite` presuponen esa conexión registrada. Una conexión inexistente, un driver sin dependencias o credenciales incorrectas producen errores al resolver o ejecutar la operación, no crean otra conexión automáticamente.

Para consultar una ayuda concreta:

```bash
uv run orionis db:show --help
```

Inspecciona la base de ejemplo tras su migración.

```python
from orionis.support.facades import DB

sample = DB.connection("docs_database")
print(await sample.table("demo_products").count())
```

## Elegir el comando

| Comando | Propósito |
| --- | --- |
| [`auth:migrate`](#auth-migrate) | Crea las tablas internas de roles, permisos, sus relaciones, tokens personales y recuperación de contraseñas. |
| [`cache:migrate`](#cache-migrate) | Crea las tablas SQL faltantes de cache y locks. |
| [`queue:migrate`](#queue-migrate) | Crea las tablas faltantes de todas las colas SQL y del repositorio central de fallos. |
| [`schedule:migrate`](#schedule-migrate) | Crea la tabla SQL e índices nativos del scheduler sin arrancar tareas. |
| [`session:migrate`](#session-migrate) | Crea la tabla SQL configurada para sesiones. |
| [`db:show`](#db-show) | Muestra un resumen de la conexión y las tablas visibles. Úsalo para confirmar el destino y conocer su contenido antes de migrar o inspeccionar una tabla. |
| [`db:table`](#db-table) | Inspecciona una tabla física existente: conexión, nombre resuelto, cantidad de filas, tamaño, columnas, índices y claves externas. |
| [`db:wipe`](#db-wipe) | Elimina los objetos de usuario descubiertos en la conexión seleccionada. Sirve para vaciar una base de desarrollo o pruebas cuando se desea retirar también las tablas ajenas al historial de migraciones. |
| [`db:seed`](#db-seed) | Ejecuta los seeders pendientes, en el orden de descubrimiento. Usa este comando después de crear las tablas que necesitan sus inserciones. |
| [`make:database-migration`](#make-database-migration) | Genera el archivo de una migración con métodos async up() y down() vacíos. No ejecuta la migración ni crea una tabla. |
| [`make:database-schema`](#make-database-schema) | Genera una definición de esquema reutilizable para una tabla. Es un archivo Python de soporte para migraciones; generarlo no ejecuta DDL. |
| [`make:database-seeder`](#make-database-seeder) | Genera un seeder con async run() vacío para definir datos iniciales. No lo ejecuta ni genera su tabla. |
| [`make:factory`](#make-factory) | Genera una factory para un modelo existente. El archivo permite definir atributos simulados; el comando no genera registros. |
| [`migrate`](#migrate) | Aplica todas las migraciones pendientes en la conexión seleccionada. Es el comando habitual después de implementar una nueva migración. |
| [`migrate:status`](#migrate-status) | Muestra cada migración descubierta, si ya fue aplicada y su lote. Úsalo para comprobar el estado antes o después de migrar. |
| [`migrate:rollback`](#migrate-rollback) | Revierte los últimos lotes de migraciones aplicadas mediante sus métodos down(). No vuelve a aplicar los cambios. |
| [`migrate:reset`](#migrate-reset) | Revierte todas las migraciones registradas como aplicadas en la conexión. Utiliza sus métodos down() en orden inverso. |
| [`migrate:refresh`](#migrate-refresh) | Revierte las migraciones seleccionadas y después aplica todas las pendientes. Úsalo para reconstruir cambios mediante el ciclo down()/up(). |
| [`migrate:fresh`](#migrate-fresh) | Revierte todas las migraciones aplicadas, elimina las tablas de historial de migraciones y seeders, y vuelve a aplicar las migraciones descubiertas. |

<a id="internal-storage-commands"></a>

## Comandos de almacenamiento interno

Estos comandos utilizan las definiciones del framework y la configuración de servicios de la aplicación. No tienen **argumentos posicionales** y solo aceptan `-h`/`--help`, **sin opciones `--database` ni `--force`**. Conservan tablas y registros existentes, no importan migraciones de aplicación ni escriben en su historial y no modifican esquemas incompatibles. La preparación devuelve `0` al completar y `1` ante un error de almacenamiento o configuración reportado. Consulta [tablas internas y proyectos existentes](/es/database/migrations#framework-storage-tables).

<a id="auth-migrate"></a>

### `auth:migrate`

Crea las siete tablas internas de autenticación y autorización desde las definiciones del core, en la conexión SQL predeterminada y con su prefijo de tablas:

| Tablas | Nombre o configuración |
| --- | --- |
| Roles y permisos | `permissions`, `roles`, `model_has_permissions`, `model_has_roles` y `role_has_permissions`. |
| Tokens personales | `auth.tokens.table` (`AUTH_TOKEN_TABLE`, predeterminado `personal_access_tokens`). |
| Recuperación de contraseñas | `auth.passwords.table` (`AUTH_PASSWORD_RESET_TABLE`, predeterminado `password_reset_tokens`). |

Cuando JWT está habilitado **y** existe `auth.jwt.private_key`, prepara además `auth.jwt.families_table` y `auth.jwt.refresh_table` en `auth.jwt.connection`, o en la predeterminada cuando se omite. Un verificador sin clave privada no crea tablas de renovación. No se crea una tabla de JWT de acceso ni una lista de revocación. Las colisiones de nombres se comprueban por conexión antes de crear tablas; los esquemas existentes no se actualizan. Consulta [almacenamiento JWT](/es/authentication/jwt).

Requiere restricciones de unicidad efectivas. Los nombres configurados de tokens y recuperación deben ser distintos entre sí y de las tablas de autorización, sin distinguir mayúsculas; una colisión devuelve `1` antes de crear tablas. El comando conserva los datos existentes y no ejecuta `ALTER` para adaptar esquemas incompatibles.

La identidad (`users` y su modelo), las migraciones de negocio, los nombres de roles y permisos, sus asignaciones y las policies siguen en la aplicación. Este comando prepara sus tablas técnicas; no crea cuentas, concede privilegios, ejecuta seeders ni escribe historial de migraciones.

```shell
uv run orionis auth:migrate
```

En una base nueva, ejecuta `migrate`, luego `auth:migrate` y finalmente `seed`. Para una aplicación existente, conserva las migraciones aplicadas y sus schemas; consulta la [guía de almacenamiento de autenticación](/es/database/migrations#authentication-storage).

<a id="cache-migrate"></a>

### `cache:migrate`

Crea las tablas de entradas y locks de `cache.stores.database`: `DB_CACHE_TABLE` y `DB_CACHE_LOCK_TABLE`, usando `DB_CACHE_CONNECTION` y su prefijo de tablas. El store de base de datos debe estar configurado aunque `CACHE_STORE` seleccione otro backend. Consulta [cache SQL](/es/cache/stores-and-drivers#driver-database).

```shell
uv run orionis cache:migrate
```

<a id="queue-migrate"></a>

### `queue:migrate`

El comando existente prepara cada conexión de colas con driver `database` y el repositorio central `queue.failed`, incluidos los prefijos de sus tablas SQL. Cada tabla de jobs tiene una tabla auxiliar de claves únicas, por ejemplo `jobs_unique` para `jobs`. `QUEUE_DB_CONNECTION` selecciona la conexión SQL de la cola de base de datos estándar; `QUEUE_FAILED_DB_CONNECTION`, el almacenamiento de fallos. Funciona también con `QUEUE_CONNECTION=sync` o `redis`, sin abrir clientes Redis, crear drivers de colas ni arrancar consumidores. Consulta [preparación de colas](/es/queues/drivers-and-configuration#command-migrate).

```shell
uv run orionis queue:migrate
```

<a id="schedule-migrate"></a>

### `schedule:migrate`

Crea la tabla e índices nativos de APScheduler mediante `scheduler.stores.database`, `DB_TASK_CONNECTION` y `DB_TASK_TABLE`. Utiliza directamente el nombre de tabla configurado, sin el prefijo de conexión de Orionis. El store de base de datos debe existir aunque `TASKS_STORE` seleccione memoria o Redis. Cierra su engine síncrono temporal al terminar la preparación, sin arrancar el scheduler ni ejecutar tareas. Consulta [almacenamiento del scheduler](/es/console/scheduler-configuration#config-database).

```shell
uv run orionis schedule:migrate
```

<a id="session-migrate"></a>

### `session:migrate`

Crea `session.table` (`SESSION_DB_TABLE`, predeterminado `sessions`) usando `session.connection` (`SESSION_DB_CONNECTION`) y su prefijo SQL. Una conexión omitida selecciona la predeterminada. Funciona también cuando `SESSION_DRIVER` utiliza otro store y conserva las sesiones existentes. Consulta [sesiones SQL](/es/sessions/stores-and-concurrency).

```shell
uv run orionis session:migrate
```

<a id="db-show"></a>

## `db:show`

```text
db:show [--database NAME] [--counts] [--views]
```

Muestra un resumen de la conexión y las tablas visibles. Úsalo para confirmar el destino y conocer su contenido antes de migrar o inspeccionar una tabla.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `--counts` | `bool` | False | Añade un COUNT(*) por tabla; puede ser costoso en bases grandes. |
| `--views` | `bool` | False | Añade el listado de vistas normales y materializadas disponibles. |

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis db:show --database docs_database
```

```bash
uv run orionis db:show --database docs_database --counts --views
```

La primera tabla muestra Connection, Driver, Database, Size, Open connections, Tables, Views y Materialized views. Después aparecen los nombres y tamaños de las tablas; `--counts` añade Rows. Sin `--views` igualmente se muestran los **totales** de vistas en el resumen, pero no su listado.

Los tamaños se expresan en B/KiB/MiB/GiB/TiB. `N/A` significa que la métrica no está disponible; no significa cero. No existe salida JSON ni un flag para filtrar tablas. Si no hay tablas, lo informa sin crear tablas de aplicación.

<a id="db-table"></a>

## `db:table`

```text
db:table table [--database NAME]
```

Inspecciona una tabla física existente: conexión, nombre resuelto, cantidad de filas, tamaño, columnas, índices y claves externas.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `table` | `str` | Obligatorio | Nombre de la tabla mostrado por db:show; no es el nombre de una clase de modelo. |

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis db:table products --database docs_database
```

Las columnas muestran nombre, tipo, nullable, default y si forman parte de la clave primaria. Los índices incluyen nombre, columnas, unicidad y marca de PK; las claves externas incluyen columna, referencia y ON DELETE. Si no hay índices o claves externas, aparece un mensaje específico.

`db:table` **siempre cuenta las filas**: no tiene `--counts` ni una opción para omitir ese recuento. El coste puede ser relevante en una tabla grande. No se añade automáticamente DB_PREFIX al nombre proporcionado.

En PostgreSQL, Redshift y SQL Server utiliza `schema.table` cuando el nombre sin schema sea ambiguo: por ejemplo `public.products` o `dbo.products`, si existen. Oracle resuelve nombres de su catálogo de usuario. Los nombres de objeto con puntos adicionales no se pueden representar sin ambigüedad en los tres motores con nombre calificado.

Una tabla ausente o un nombre ambiguo/inválido produce un mensaje de error y salida `1`; una inspección correcta devuelve `0`. Los errores de conexión o permisos se propagan desde Database. No se utiliza este comando para inspeccionar vistas. En Redshift no se listan índices y las PK/FK mostradas son declaraciones informativas, no una garantía de enforcement del motor.

<a id="db-wipe"></a>

## `db:wipe`

```text
db:wipe [--database NAME] [--force]
```

Elimina los objetos de usuario descubiertos en la conexión seleccionada. Sirve para vaciar una base de desarrollo o pruebas cuando se desea retirar también las tablas ajenas al historial de migraciones.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `--force` | `bool` | False | Omite la confirmación interactiva. Es necesario si stdin no es una terminal. |

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis db:wipe --database docs_database
```

:::caution[Eliminación de objetos y datos]
Verifica la conexión antes de ejecutar este comando. Retira tablas y sus datos, vistas, vistas materializadas y tipos/domains cuando el motor los expone. Incluye `migrations` y `seeders` si existen; no llama a `down()`, no vuelve a migrar y no vuelve a sembrar. No elimina los archivos Python de la aplicación ni el archivo SQLite.
:::

Sin `--force`, pide confirmación con respuesta predeterminada **no**. Rechazarla devuelve `0` y muestra que se canceló. Sin terminal, devuelve `1` sin borrar y explica que falta `--force`. Con éxito devuelve `0` y muestra las cantidades de tablas, vistas y tipos retirados.

Para una automatización que deliberadamente deba vaciar **esa conexión**, la forma no interactiva es:

```bash
uv run orionis db:wipe --database docs_database --force
```

`--force` no valida el entorno ni garantiza rollback; sólo omite la pregunta. El comando no contiene una protección adicional basada en `APP_ENV`. El catálogo visible y los permisos del usuario de base de datos determinan qué objetos puede descubrir y eliminar. La operación no está limitada al prefijo de tablas del framework.

### Diferencias de borrado por motor

| Motor | Comportamiento verificado en la implementación |
| --- | --- |
| SQLite | Vistas y tablas en una transacción; difiere claves externas hasta commit para poder retirar ciclos. No enumera objetos internos sqlite_ como objetivos y conserva el archivo de base de datos. |
| MySQL / MariaDB | Vistas y tablas; conserva la misma conexión física, desactiva FOREIGN_KEY_CHECKS temporalmente y restaura su valor previo en finally. El DDL hace commits implícitos: no hay garantía de revertir todo el borrado. |
| PostgreSQL | Vistas materializadas, vistas, tablas, domains y tipos de usuario; utiliza una transacción y CASCADE en las operaciones pertinentes. Los objetos dependientes también pueden verse afectados. |
| Redshift | Vistas materializadas, vistas y tablas mediante su catálogo específico; utiliza transacción y CASCADE donde corresponde. No confunde el catálogo con el de PostgreSQL. |
| SQL Server | Ordena dependencias de vistas/tipos, desactiva SYSTEM_VERSIONING en las tablas temporales y retira claves externas antes de las tablas; ejecuta el conjunto en una transacción. Dependencias no resolubles pueden detener la operación. |
| Oracle | Vistas materializadas, vistas, tablas y tipos del usuario; comprueba dependencias de tipos antes de borrar y vuelve a consultar tablas después de retirar vistas materializadas. El DDL confirma implícitamente, por lo que puede quedar un borrado parcial si falla. |

En Oracle, dependencias externas o ciclos entre tipos pueden impedir el borrado. `--force` no elimina esas restricciones: no se utiliza `DROP TYPE FORCE`.

No es un comando para eliminar la base o el usuario del servidor, ni garantiza retirar toda clase de objeto que exista en cada motor. Las cantidades del resumen corresponden a las categorías descubiertas; CASCADE puede afectar dependencias adicionales.

<a id="db-seed"></a>

## `db:seed`

```text
db:seed [--database NAME]
```

Ejecuta los seeders pendientes, en el orden de descubrimiento. Usa este comando después de crear las tablas que necesitan sus inserciones.

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis db:seed --database docs_database
```

Es un alias de `seed`, con las mismas opciones y comportamiento. Cada seeder completado queda registrado en `seeders`; ejecutarlo de nuevo no repite los ya registrados. Muestra progreso por archivo o un mensaje indicando que no hay pendientes.

Cada seeder utiliza su propia transacción. Si falla, sus cambios y su registro se revierten; los seeders anteriores pueden estar confirmados. Redshift rechaza el runner porque no puede garantizar su reclamación mediante UNIQUE. No acepta un nombre de clase ni `--class`, `--force` o `--count`. Consulta [Seeders](/es/database/seeders) para orden, historial y ejemplos completos.

<a id="make-database-migration"></a>

## `make:database-migration`

```text
make:database-migration name
```

Genera el archivo de una migración con métodos async up() y down() vacíos. No ejecuta la migración ni crea una tabla.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `name` | `str` | Obligatorio | Nombre descriptivo, con subdirectorios opcionales. |

También acepta `--help`/`-h`.

```bash
uv run orionis make:database-migration create_products
```

Con las rutas predeterminadas crea `database/migrations/m<YYYYmmddHHMMSS>_create_products.py`, con clase `CreateProducts`. La marca temporal usa la zona horaria de la aplicación; no se introduce literalmente `<YYYYmmddHHMMSS>` en el comando.

También admite `catalog/create_products`. Completa `up()` y `down()` antes de ejecutar `migrate`; el generador no añade operaciones a partir del nombre. No admite `--create`, `--table`, `--database` ni `--force`. El flujo completo está en [Migraciones](/es/database/migrations).

En un ejercicio aislado, implementa la migración generada con la definición de tabla del ejemplo.

```python
from orionis.database import Migration
from orionis.orm import Integer, String
from orionis.orm.schema import TableDefinition
from orionis.support.facades import Schema

columns = {"id": Integer().primary(), "name": String(100)}
for key, column in columns.items():
    column.name = key
TABLE = TableDefinition(name="sample_products", columns=columns)


class CreateSampleProducts(Migration):
    async def up(self) -> None:
        await Schema.createFromDefinition(TABLE)

    async def down(self) -> None:
        await Schema.drop(TABLE.name)
```

<a id="make-database-schema"></a>

## `make:database-schema`

```text
make:database-schema name
```

Genera una definición de esquema reutilizable para una tabla. Es un archivo Python de soporte para migraciones; generarlo no ejecuta DDL.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `name` | `str` | Obligatorio | Nombre del módulo; añade el sufijo Schema al archivo si falta. |

También acepta `--help`/`-h`.

```bash
uv run orionis make:database-schema products
```

Con las rutas predeterminadas genera `database/schemas/products_schema.py`. También admite subdirectorios, como `catalog/products`. el stub contiene una constante de módulo, sin clase contenedora:

```python
from typing import Final
from orionis.orm.schema import TableDefinition

TABLE: Final[TableDefinition | None] = None
```

Reemplaza `None` por una `TableDefinition`, importa `TABLE` en la migración y aplícala con `await Schema.createFromDefinition(TABLE)`. No crea el modelo ORM ni aplica el esquema automáticamente. Sólo admite `name` y ayuda. Consulta [Crear esquemas y tablas](/es/database/schema).

<a id="make-database-seeder"></a>

## `make:database-seeder`

```text
make:database-seeder name
```

Genera un seeder con async run() vacío para definir datos iniciales. No lo ejecuta ni genera su tabla.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `name` | `str` | Obligatorio | Nombre de archivo y clase; añade el sufijo Seeder si falta. |

También acepta `--help`/`-h`.

```bash
uv run orionis make:database-seeder initial_products
```

Con las rutas predeterminadas crea un archivo como `database/seeders/s20261022090000_initial_products_seeder.py` con la clase `InitialProductsSeeder`. El prefijo registra la fecha y hora de creación en la zona horaria de la aplicación. Admite nombres con subdirectorios, por ejemplo `catalog/initial_products`.

Completa `run()` y ejecuta `db:seed` cuando las tablas existan. Sólo admite `name` y ayuda; no incorpora flags para modelo, sobrescritura ni cantidad. Consulta [Seeders](/es/database/seeders).

Carga una sola vez la tabla creada por la migración anterior.

```python
from orionis.database import Seeder
from orionis.support.facades import DB


class SampleProductsSeeder(Seeder):
    async def run(self) -> None:
        await DB.table("sample_products").insert({"id": 1, "name": "Guide"})
```

<a id="make-factory"></a>

## `make:factory`

```text
make:factory name [--model MODEL]
```

Genera una factory para un modelo existente. El archivo permite definir atributos simulados; el comando no genera registros.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `name` | `str` | Obligatorio | Nombre de la factory, con subdirectorios opcionales; añade Factory si falta. |
| `--model, -m` | `str` | None | Modelo relativo a app/models. Si se omite, se deriva quitando Factory y conservando subdirectorios. |

También acepta `--help`/`-h`.

```bash
uv run orionis make:factory ProductFactory --model Product
```

```bash
uv run orionis make:factory catalog/ProductFactory --model catalog/Product
```

El primer ejemplo crea `database/factories/product_factory.py`, clase `ProductFactory`, e import de `app.models.product.Product`. El segundo utiliza las carpetas `catalog` correspondientes. Los destinos se resuelven mediante las rutas configuradas `database_factories` y `app_models`.

El generador no comprueba que exista el módulo del modelo: un nombre sintácticamente válido puede crear un import que falle después si falta ese archivo. El stub incluye `model = Product` y `definition()` síncrono que devuelve `{}`. Debes completar los atributos: el comando no genera el modelo ni crea su tabla, ni acepta `--count` o `--force`. Para construir o persistir datos utiliza después `make()`/`create()` en código; consulta [Factories](/es/orm/factories).

Con la fábrica y tabla de productos de la guía de fábricas del ORM, compara atributos generados, borrador y producto guardado.

```python
factory = FactoryProductFactory(seed=7)
attributes = factory.definition()
draft = factory.make(name="Preview")
stored = await factory.create(name="Guide")
print(attributes["price"], draft.id, stored.id)
```

## `migrate`

```text
migrate [--database NAME] [--seed]
```

Aplica todas las migraciones pendientes en la conexión seleccionada. Es el comando habitual después de implementar una nueva migración.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `--seed` | `bool` | False | Ejecuta seeders pendientes después de finalizar correctamente las migraciones. |

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis migrate --database docs_database
```

```bash
uv run orionis migrate --database docs_database --seed
```

Las migraciones pendientes de una ejecución comparten un batch; cada archivo utiliza su propia transacción. El CLI muestra líneas RUNNING/DONE/FAIL con tiempos o indica que no hay pendientes.

`--seed` también ejecuta seeders si la base ya estaba migrada. Un error de seeder no deshace migraciones que ya se confirmaron. No admite `--step`, `--force` ni `--pretend`. Consulta [Migraciones](/es/database/migrations) para historial, descubrimiento y transacciones.

<a id="migrate-status"></a>

## `migrate:status`

```text
migrate:status [--database NAME]
```

Muestra cada migración descubierta, si ya fue aplicada y su lote. Úsalo para comprobar el estado antes o después de migrar.

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis migrate:status --database docs_database
```

La tabla contiene Migration, Status (`Ran` o `Pending`) y Batch (`-` si está pendiente). Si no descubre archivos, muestra un mensaje específico.

No ejecuta `up()` ni `down()`, pero puede crear la tabla de historial `migrations` si falta. Por ello no es estrictamente una operación sin escrituras ni sirve como inspección completa de tablas ajenas a las migraciones. Para ese caso utiliza `db:show`.

<a id="migrate-rollback"></a>

## `migrate:rollback`

```text
migrate:rollback [--database NAME] [--step N]
```

Revierte los últimos lotes de migraciones aplicadas mediante sus métodos down(). No vuelve a aplicar los cambios.

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `--step, -s` | `int` | 1 efectivo | Número positivo de lotes. Si se omite, el comando utiliza 1. |

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis migrate:rollback --database docs_database
```

```bash
uv run orionis migrate:rollback --database docs_database --step 2
```

`--step` cuenta **lotes, no archivos**. Si N supera la cantidad disponible, selecciona todos los lotes disponibles. Se revierte en orden inverso de aplicación, con una transacción por archivo. Un número no positivo se rechaza; un fallo detiene el proceso y las reversiones ya confirmadas no se deshacen como un único conjunto.

Cuando la reversión retira la última migración aplicada, el runner elimina también la tabla de historial de seeders de esa conexión. Una reversión parcial lo conserva. No hay un `down()` de seeder que retire automáticamente sus datos. El efecto real sobre datos depende del `down()` de cada migración.

<a id="migrate-reset"></a>

## `migrate:reset`

```text
migrate:reset [--database NAME]
```

Revierte todas las migraciones registradas como aplicadas en la conexión. Utiliza sus métodos down() en orden inverso.

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis migrate:reset --database docs_database
```

No aplica migraciones después de revertirlas. No elimina por catálogo las tablas ajenas al historial; un `down()` puede ejecutar operaciones propias, por lo que su implementación determina qué objetos desaparecen. Cuando revierte la última aplicada elimina la tabla de historial de seeders. La tabla migrations permanece vacía. Si no había migraciones aplicadas, no hace esa limpieza adicional.

Sólo admite selección de conexión y ayuda. No acepta `--step` ni `--seed`, y no solicita una confirmación específica antes de ejecutar los `down()`. Si necesitas reversiones parciales utiliza `migrate:rollback`.

<a id="migrate-refresh"></a>

## `migrate:refresh`

```text
migrate:refresh [--database NAME] [--step N]
```

Revierte las migraciones seleccionadas y después aplica todas las pendientes. Úsalo para reconstruir cambios mediante el ciclo down()/up().

| Argumento u opción propia | Tipo | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `--step, -s` | `int` | None | Si se omite, revierte todas las aplicadas. Si se indica, revierte los últimos N lotes; N debe ser positivo. |

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis migrate:refresh --database docs_database
```

```bash
uv run orionis migrate:refresh --database docs_database --step 1
```

La fase de aplicación no se limita a los archivos recién revertidos: ejecuta todas las migraciones que estén pendientes en ese momento. No existe una transacción global que envuelva ambas fases. No acepta `--seed`; para poblar después utiliza `db:seed`.

Puede borrar datos porque ejecuta `down()`. No tiene confirmación propia ni `--force`. No reinicia el historial como `migrate:fresh`: conserva la tabla migrations y retira los registros revertidos. Si revierte la última aplicada, también elimina la tabla seeders.

<a id="migrate-fresh"></a>

## `migrate:fresh`

```text
migrate:fresh [--database NAME]
```

Revierte todas las migraciones aplicadas, elimina las tablas de historial de migraciones y seeders, y vuelve a aplicar las migraciones descubiertas.

También acepta `--database`/`-d` y `--help`/`-h`.

```bash
uv run orionis migrate:fresh --database docs_database
```

La nueva ejecución comienza el historial de migraciones en batch 1. **No equivale a `db:wipe`**: usa los métodos `down()` de las migraciones, no un borrado por catálogo de todas las tablas. Si una tabla ajena no se retira por esos métodos, permanece.

No acepta `--seed`, `--step` ni `--force`, no pide una confirmación propia y no ejecuta seeders. Después de reconstruir puedes ejecutar `db:seed` explícitamente. Si `down()` o una migración nueva falla, el proceso se interrumpe y no existe un rollback global de todas sus fases.

## Convenciones de los generadores

Los cuatro `make:*` de esta página exigen `name`, crean los directorios necesarios y no sobrescriben un archivo existente. Admiten rutas relativas anidadas con `/` o `\` y validan que produzcan módulos Python; no se aceptan rutas absolutas ni componentes de traversal como `..`. Los nombres de módulo se normalizan y los sufijos Schema/Seeder/Factory sólo se añaden cuando faltan. Usa snake_case para migraciones y nombres coherentes para archivos y clases.

Las rutas mostradas son las predeterminadas: `database_migrations`, `database_schemas`, `database_seeders` y `database_factories` pueden apuntar a otros directorios de la aplicación. Generar un archivo no registra una ejecución en las tablas `migrations` o `seeders`; eso ocurre al ejecutar el runner correspondiente.

## Interpretar salidas y errores

| Resultado | Código observado en el CLI |
| --- | --- |
| Ayuda u operación correcta | `0` |
| Cancelar la confirmación de db:wipe | `0`, sin borrar |
| Tabla inexistente, wipe sin terminal y sin --force, o excepción del runner | `1` |
| Argumento obligatorio ausente, flag desconocido o valor no parseable | `2` |
| Error de generación capturado por MakeStubCommand | Puede devolver `0` aunque haya mostrado un error |

Los generadores capturan `OSError`, `TypeError` y `ValueError` y los imprimen; su retorno no distingue esos fallos del éxito. En una automatización verifica el mensaje de creación y la existencia del archivo esperado; no basta con comprobar el código `0`. Un archivo existente no se sobrescribe. Los defaults de las tablas anteriores describen el comportamiento efectivo: un marcador interno de ausencia que aparezca en la ayuda no es un valor que debas pasar.

Las migraciones utilizan transacciones por archivo, pero la posibilidad de revertir DDL depende del [motor](/es/database/dialects-and-production); MySQL y Oracle tienen commits implícitos. El CLI no convierte toda una operación refresh/fresh en una transacción global.

## Elegir entre reversión, reconstrucción y borrado

| Comando | Ejecuta down() | Aplica pendientes después | Elimina historial completo | Descubre y elimina tablas ajenas |
| --- | --- | --- | --- | --- |
| `migrate:rollback` | Últimos N lotes | No | Retira registros revertidos; si queda vacío, limpia seeders | No; depende del contenido de down() |
| `migrate:reset` | Todas las aplicadas | No | Conserva migrations vacía; elimina seeders al revertir la última aplicada | No; depende del contenido de down() |
| `migrate:refresh` | Todas o últimos N lotes | Sí | Conserva migrations; elimina seeders si la reversión agota las aplicadas | No; depende del contenido de down() |
| `migrate:fresh` | Todas las aplicadas | Sí | Elimina tablas migrations y seeders; nuevo batch 1 | No; depende del contenido de down() |
| `db:wipe` | No | No | Retira esas tablas si el catálogo las descubre | Sí, dentro del catálogo visible |

Los cuatro comandos `migrate:*` que ejecutan `down()` no solicitan la confirmación interactiva de `db:wipe`. Su efecto sobre los datos depende de las migraciones. No existe `--force` en esos comandos: no lo añadas copiando convenciones de otro CLI.

Para profundizar: [Migraciones](/es/database/migrations), [Seeders](/es/database/seeders), [Factories](/es/orm/factories), [transacciones](/es/database/transactions) y [pruebas con una base aislada](/es/orm/testing).

Cuando JWT está habilitado expresamente para emisión, `auth:migrate` también prepara sus tablas configuradas de refresh tokens y familias en `auth.jwt.connection`; con JWT deshabilitado no crea ese almacenamiento. Estas tablas siguen siendo independientes del historial de migraciones de aplicación.

Al capturar salida de consola redirigida en Windows, selecciona UTF-8 para el proceso Python antes de iniciarlo (por ejemplo `PYTHONUTF8=1`). Es una opción del intérprete, no una configuración de Database que se cargue después desde `.env`. La salida de terminal y los resultados SQL programáticos son interfaces diferentes.
