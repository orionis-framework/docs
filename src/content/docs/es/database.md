---
title: "Bases de datos"
description: "Consulta la conexión actual desde servicios y controladores y amplía su esquema SQL solo cuando la funcionalidad lo requiera."
editUrl: true
lastUpdated: false
---

Orionis integra las consultas SQL, conexiones, transacciones y evolución del esquema dentro del runtime actual de la aplicación. Usa el motor y conexión existentes; SQLite es solo una alternativa incluida para las comprobaciones aisladas opcionales del final.

`DB.table(...)` trabaja con filas sin exigir un modelo ORM. Los [modelos ORM](/es/orm) añaden estado de entidades, casts, eventos, scopes y relaciones sobre la misma infraestructura de conexiones. El caso principal consulta un catálogo existente desde un servicio; el fixture opcional independiente crea únicamente su propia tabla y archivos sintéticos.

## Vocabulario antes de la primera consulta

| Término | Significado en este bloque |
| --- | --- |
| Driver | Integración con el motor, como SQLite, PostgreSQL u Oracle. |
| Nombre de conexión | Clave del registro de la aplicación, como `sqlite` o `reporting`, distinta de una sesión física en el servidor. |
| Tabla | Filas almacenadas con columnas, claves y restricciones declaradas. |
| Esquema de base de datos | Namespace SQL como `sales`; en SQLite el habitual es `main`. Es distinto de un Schema para validar entradas. |
| Query builder | Objeto que describe operaciones SQL antes de ejecutarlas. |
| Binding | Dato suministrado por separado del texto SQL mediante un parámetro. |
| Migración | Paso versionado `up()`/`down()` registrado en la base de datos seleccionada. |
| Seeder | Paso de datos de aplicación registrado después de existir las tablas que necesita. |
| Transacción | Unidad de trabajo sobre una conexión seleccionada y la tarea que la posee. |

<a id="database-demo"></a>

<a id="preparar-un-proyecto-sqlite-local"></a>

## Consultar desde el servicio y controlador actuales

Usa la conexión configurada por tu aplicación e inyecta `IQueryBuilder` en el servicio que necesita datos. Este caso supone que tu dominio ya tiene una tabla `products` con `id`, `name` y `stock`; adapta esos nombres a tu esquema existente. No ejecutes una migración ni cambies la conexión predeterminada para copiar una consulta. Si necesitas preparar datos desechables, usa únicamente la comprobación SQLite opcional al final.

Guarda `app/services/stock_catalog.py`:

```python
"""Read public inventory fields through the configured application gateway."""

from orionis.orm.contracts.query_builder import IQueryBuilder


class StockCatalog:
    """Read a bounded inventory catalog without changing its connection."""

    def __init__(self, db: IQueryBuilder) -> None:
        """Retain the query gateway supplied by the application container.

        Parameters
        ----------
        db : IQueryBuilder
            Gateway using the application's configured default connection.

        Returns
        -------
        None
            Store the dependency for later queries.
        """
        self._db = db

    async def inStock(self) -> list[dict[str, object]]:
        """Read at most twenty products with positive stock.

        Returns
        -------
        list of dict
            Explicit public product identifiers, names and stock counts.
        """
        rows = await (
            self._db.table("products")
            .select("id", "name", "stock")
            .where("stock", ">", 0)
            .orderBy("id")
            .limit(20)
            .get()
        )
        return [
            {"id": row["id"], "name": row["name"], "stock": row["stock"]}
            for row in rows
        ]
```

En `app/http/controllers/stock_catalog_controller.py`, o en el controlador que ya atiende ese recurso:

```python
"""Expose a bounded catalog through the current application's HTTP runtime."""

from app.services.stock_catalog import StockCatalog
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class StockCatalogController(BaseController):
    """Delegate catalog reads to the application's query service."""

    async def index(self, catalog: StockCatalog) -> JSONResponse:
        """Return the catalog's explicitly selected public fields.

        Parameters
        ----------
        catalog : StockCatalog
            Application service resolved by the current container.

        Returns
        -------
        JSONResponse
            Bounded catalog data without model-wide serialization.
        """
        return JSONResponse({"products": await catalog.inStock()})
```

Integra la acción en el grupo de rutas existente que ya tiene la autenticación y autorización de tu catálogo. Esta declaración muestra la ruta final; conserva el middleware y los filtros de organización o tenant que correspondan a tus datos. No la declares pública solo para ejecutar el ejemplo. Si el grupo ya agrega `/api`, evita repetir el prefijo:

```python
"""Append the catalog endpoint to the application's existing route file."""

from app.http.controllers.stock_catalog_controller import StockCatalogController
from orionis.support.facades import Route


Route.get("/api/catalog/stock", [StockCatalogController, "index"])
```

El contenedor actual construye el servicio y resuelve sus dependencias por las anotaciones importadas en runtime. El servicio limita la respuesta y selecciona campos públicos; esa selección no sustituye la autorización. Prueba la ruta con el servidor, origen y credenciales que ya usa tu aplicación. Una colección vacía es una respuesta válida y no obliga a sembrar datos. El bloque siguiente explica las capas antes de presentar una comprobación aislada.

## Arquitectura

```mermaid
flowchart TD
    accTitle: De la consulta de aplicación a la base SQL
    accDescr: La configuración selecciona conexiones; DB, consultas de modelos y definiciones de tablas llegan al compilador y al engine que ejecuta la operación.
    A["Entorno y configuración tipada de base de datos"] --> B["ConnectionManager"]
    C["Builder de filas DB o consulta de modelo ORM"] --> D["Plan de consulta"]
    E["Blueprint Schema o definición versionada de tabla"] --> F["SQLCompiler"]
    D --> F
    B --> G["Connection con nombre"]
    F --> G
    G --> H["Engine asíncrono o driver mediante worker"]
    H --> I["Archivo SQLite o servidor de base de datos"]
```

`DB` es una fachada del gateway de consultas sin modelos. `DB.connection(nombre)` selecciona un gateway, mientras que `IConnectionManager.connection(nombre)` resuelve la `Connection` de menor nivel reutilizada por el gestor. Sus métodos tienen contratos distintos. `Schema` importado desde `orionis.support.facades` gestiona tablas SQL; `Schema` desde `orionis.schemas` describe registros de validación. Consulta [gestión de conexiones](/es/database/connections), [métodos de fachada](/es/database/db-facade) y [APIs de ejecución](/es/database/runtime-api).

## Tablas dentro de un esquema

El nombre de conexión selecciona un destino configurado; el esquema SQL es un namespace dentro de él. Para una tabla de servidor existente, `DB.connection("reporting").table("sales.products")` selecciona ambos. Requiere una conexión `reporting` registrada y esa tabla; la expresión no crea ninguna. La guía de [query builder](/es/database/query-builder) explica nombres cualificados y aliases. El ejercicio SQLite inicial utiliza su namespace predeterminado.

## Ciclo de vida

1. El arranque carga y valida opciones sin demostrar conectividad ni credenciales.
2. Resolver un nombre crea y conserva una `Connection`; su engine se abre cuando hace falta I/O.
3. Fuera de una transacción explícita, cada operación SQL posee una conexión física y una transacción temporal, la resuelve y libera después de materializar los resultados.
4. Dentro de una transacción, las operaciones secuenciales de la tarea propietaria reutilizan su conexión física. Iniciar tareas hijas no comparte de forma segura la transacción del padre.
5. Después de confirmar, otro proceso puede leer el archivo SQLite persistido. Una base en memoria tiene otro ciclo de vida.
6. El propietario del ciclo de vida desconecta los recursos al terminar. Desechar una conexión compartida durante otra operación no es una comprobación de disponibilidad ni una limpieza por petición.

La guía de [transacciones](/es/database/transactions) explica savepoints, diferencias de DDL y cancelación después de enviar COMMIT. Otros motores requieren pruebas con su infraestructura real antes de trasladar una observación de SQLite.

## Guías y referencia

| Siguiente objetivo | Guía |
| --- | --- |
| Elegir motor e instalar dependencias | [Drivers](/es/database/drivers) |
| Configurar todas las opciones y destinos con nombre | [Configuración](/es/database/configuration) y [conexiones](/es/database/connections) |
| Utilizar DB o SQL parametrizado | [Fachada](/es/database/db-facade) y [consultas SQL](/es/database/raw-queries) |
| Leer, filtrar y combinar tablas | [Builder](/es/database/query-builder), [filtros](/es/database/query-filters), [joins y subconsultas](/es/database/joins-and-subqueries) |
| Escribir datos y agrupar operaciones | [Escrituras](/es/database/query-writes) y [transacciones](/es/database/transactions) |
| Definir y evolucionar tablas | [Esquemas](/es/database/schema), [tipos](/es/database/column-types), [modificadores](/es/database/schema-modifiers), [alteraciones](/es/database/schema-alterations) |
| Desplegar cambios versionados y datos iniciales | [Migraciones](/es/database/migrations), [seeders](/es/database/seeders) y [comandos](/es/database/commands) |
| Consultar capacidades y contratos de menor nivel | [Dialectos](/es/database/dialects-and-production), [API de ejecución](/es/database/runtime-api), [planes](/es/database/query-plans) |

Estas guías tratan filas e infraestructura SQL. Continúa con [ORM](/es/orm) para atributos de modelos, eventos, scopes, relaciones y factories.

## Comprobación opcional con SQLite aislado

Todo este recorrido es opcional. Ejecútalo solo si quieres una tabla sintética independiente para verificar la API exacta sin usar datos del negocio. Revisa antes los alias reservados y las rutas; conserva la conexión predeterminada, los modelos, migraciones y servidor existentes. Los archivos, migración directa y comandos de este bloque son fixtures de comprobación, no requisitos del servicio anterior ni pasos de despliegue.

### Preparar una conexión SQLite de aprendizaje

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su entorno y configuración actuales. Consulta la versión instalada sin modificar dependencias:

```shell
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

Conserva tu `.env`, `bootstrap/app.py`, modelos, conexiones y rutas. El recorrido añade `docs_database`, una conexión SQLite dedicada; no cambia `DB_CONNECTION` ni la base predeterminada. Usa nombres y archivos nuevos que pertenezcan únicamente a estos ejemplos. Si esos nombres o archivos ya contienen otros datos, elige otros y ajusta las referencias antes de continuar.

Guarda el siguiente provider en `app/providers/documentation_database_provider.py`. Si ya lo añadiste desde otro bloque, reutilízalo y regístralo una sola vez:

```python
"""Add dedicated documentation connections without replacing application targets."""

from orionis.container.providers import ServiceProvider
from orionis.database.contracts import IConnectionManager
from orionis.foundation.config.database import SQLite


class DocumentationDatabaseProvider(ServiceProvider):
    """Register reserved SQLite names for the documentation's own tables."""

    async def boot(self) -> None:
        """Add dedicated file targets while retaining the application's default.

        Returns
        -------
        None
            Register lazy connections without applying application migrations.

        Raises
        ------
        RuntimeError
            If either reserved connection name already belongs to the application.
        """
        manager = await self.app.make(IConnectionManager)
        names = ("docs_database", "docs_orm")
        if any(manager.hasConnection(name) for name in names):
            message = "Choose unused names for the documentation connections"
            raise RuntimeError(message)
        directory = self.app.path("storage") / "framework" / "documentation-data"
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            manager.addConnection(
                name,
                SQLite(
                    database=str(directory / f"{name}.sqlite"),
                    prefix="",
                    foreign_key_constraints=True,
                ).toDict(),
            )
```

Importa `DocumentationDatabaseProvider` desde ese módulo en `bootstrap/app.py` y añádelo a la llamada existente a `app.withProviders(...)`, conservando los providers y las rutas actuales. Si personalizaste las rutas de la aplicación, utiliza sus directorios equivalentes para los archivos de este recorrido. Los comandos usan el descubrimiento de tu aplicación y se ejecutan con `uv run orionis ...`.

El provider crea solo un directorio de recursos propios bajo `app.path("storage")` y declara conexiones lazy con prefijo vacío y claves foráneas habilitadas. Las bases `docs_database.sqlite` persisten para que CLI y HTTP vean los mismos datos; no utiliza `:memory:` para ese flujo. No aplica ninguna migración de negocio al arrancar ni reemplaza la configuración existente. El ejemplo siguiente crea únicamente su tabla, mediante una conexión explícita.

```python
from app.providers.documentation_database_provider import DocumentationDatabaseProvider

app.withProviders(DocumentationDatabaseProvider)
```

### Crear la tabla con una migración

Guarda este módulo completo como `app/console/commands/database_prepare_demo_command.py`. Conserva las migraciones existentes. La clase `Migration` declara `up()` y `down()`; el comando ejecuta **solo su `up()`**, con `docs_database` explícita, y no descubre ni aplica otras migraciones:

```python
"""Create the product table used by the introductory database example."""

from orionis.console.base import BaseCommand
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
        schema = await Schema.connection("docs_database")
        async with schema.create("demo_products") as table:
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
        schema = await Schema.connection("docs_database")
        await schema.drop("demo_products")


class DatabasePrepareDemoCommand(BaseCommand):
    """Apply only this exercise's schema to its dedicated connection."""

    signature: str = "db:prepare-demo"
    description: str = "Create only the documentation example table."
    timestamps: bool = False

    async def handle(self) -> int:
        """Create the owned table without discovering application migrations.

        Returns
        -------
        int
            Zero after the explicit schema declaration completes.
        """
        await CreateDemoProducts().up()
        self.writeLine("documentation_schema_ready=True")
        return 0
```

```shell
uv run orionis db:prepare-demo
```

Debe imprimir `documentation_schema_ready=True`. Esta llamada directa crea la tabla de aprendizaje, **sin historial de Migrator**. La creación condicional conserva una tabla existente y no comprueba que su estructura coincida: reserva esta tabla y conexión para el ejercicio. `down()` elimina solamente esa tabla y sus filas; no lo ejecutes sobre una tabla ajena.

Para cambios versionados de la aplicación, utiliza [el flujo de migraciones](/es/database/migrations): `make:database-migration` crea un archivo con timestamp y `migrate --database NOMBRE` aplica **todas las migraciones pendientes descubiertas** en la conexión elegida y registra su historial. No ejecutes ese conjunto como requisito de este ejercicio; primero revisa qué migraciones de tu aplicación se descubrirían y sus conexiones explícitas.

### Guardar y consultar un producto

Crea el archivo del comando:

```shell
uv run orionis make:console-command database_demo --signature db:demo --description "Store and read the demonstration product."
```

Sustituye todo `app/console/commands/database_demo_command.py` por:

```python
"""Persist and query one synthetic product through the application database."""

import json

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB


class DatabaseDemoCommand(BaseCommand):
    """Store and read the introductory product without creating a model."""

    signature: str = "db:demo"
    description: str = "Store and read the demonstration product."
    timestamps: bool = False

    async def handle(self, connections: IConnectionManager) -> int:
        """Reset and update the synthetic product in one owned transaction.

        Parameters
        ----------
        connections : IConnectionManager
            Application registry used to close only this exercise's named connection.

        Returns
        -------
        int
            Zero after the transaction commits and the results are printed.
        """
        try:
            async with DB.transaction("docs_database"):
                existing = await (
                    DB.connection("docs_database")
                    .table("demo_products")
                    .where("name", "Notebook")
                    .first()
                )
                if existing is None:
                    await (
                        DB.connection("docs_database")
                        .table("demo_products")
                        .insert(
                            {
                                "name": "Notebook",
                                "stock": 3,
                            },
                        )
                    )
                else:
                    await (
                        DB.connection("docs_database")
                        .table("demo_products")
                        .where("name", "Notebook")
                        .update({"stock": 3})
                    )
                before = await (
                    DB.connection("docs_database")
                    .table("demo_products")
                    .where("name", "Notebook")
                    .first()
                )
                if before is None:
                    message = "The demonstration product is missing."
                    raise RuntimeError(message)
                changed = await (
                    DB.connection("docs_database")
                    .table("demo_products")
                    .where("name", "Notebook")
                    .update({"stock": 5})
                )
                products = await (
                    DB.connection("docs_database")
                    .table("demo_products")
                    .select("name", "stock")
                    .where("name", "Notebook")
                    .orderBy("id")
                    .get()
                )
            self.writeLine(f"stock_before={before['stock']}")
            self.writeLine(f"updated={changed}")
            self.writeLine("products=" + json.dumps(products.all(), sort_keys=True))
            return 0
        finally:
            await connections.disconnect("docs_database")
```

Ejecútalo y repítelo desde otro proceso:

```shell
uv run orionis db:demo
uv run orionis db:demo
```

Ambas invocaciones producen este resultado SQLite:

```text
stock_before=3
updated=1
products=[{"name": "Notebook", "stock": 5}]
```

Cada ejecución busca o inserta el `Notebook` ficticio, restablece solo su stock a 3, lo actualiza a 5, lo consulta y confirma antes de mostrar el resultado. No restablece otros registros. La base de datos exige el nombre único. La búsqueda seguida de inserción inicial **no** es un upsert atómico nativo ni una receta de creación segura ante concurrencia: ejecuta este primer comando con un único operador. Las guías de [escrituras](/es/database/query-writes) y [transacciones](/es/database/transactions) desarrollan la persistencia concurrente y los resultados de cada backend.

El comando recibe `IConnectionManager` mediante inyección y cierra sus conexiones en `finally` porque posee este proceso de una sola ejecución. Un servidor o worker duradero debe gestionar la vida del gestor durante su cierre. La acción HTTP siguiente utiliza ese ciclo de vida del servidor.

| Operación del ejemplo | Resultado | ¿Await? |
| --- | --- | --- |
| `DB.connection("docs_database").table("demo_products")` | Builder de filas nuevo y mutable. | No. |
| `.where(...)`, `.select(...)`, `.orderBy(...)` | Añaden cláusulas a esa consulta. | No. |
| `.first()` | Un diccionario o `None`. | Sí. |
| `.insert({...})` | `InsertResult`, con filas afectadas y clave generada opcional. | Sí. |
| `.update({...})` | Recuento del driver; este UPDATE SQLite afecta una fila. | Sí. |
| `.get()` | `Collection` de diccionarios de filas. | Sí. |
| `.all()` de esa colección | Lista materializada de sus filas. | No. |

Mantén los datos en argumentos del builder o bindings SQL. Los identificadores como tablas, columnas y direcciones de ordenación deben proceder de la aplicación o de una lista permitida. Un binding no convierte un identificador arbitrario en SQL seguro.

### Primera consulta desde un controlador

Crea `app/http/controllers/demo_product_controller.py`:

```python
"""Read demonstration products through a routed HTTP action."""

from orionis.http import JSONResponse
from orionis.http.base import BaseController
from orionis.support.facades import DB


class DemoProductController(BaseController):
    """Publish a bounded preview of the synthetic product table."""

    async def index(self) -> JSONResponse:
        """Read at most twenty products using the configured database.

        Returns
        -------
        JSONResponse
            Selected product fields from the shared SQLite file.
        """
        products = await (
            DB.connection("docs_database").table("demo_products")
            .select("name", "stock")
            .orderBy("id")
            .limit(20)
            .get()
        )
        return JSONResponse({"products": products.all()})
```

Añade a `routes/api.py`, conservando las rutas existentes:

```python
"""Register the read-only demonstration product endpoint."""

from app.http.controllers.demo_product_controller import DemoProductController
from orionis.support.facades import Route


Route.get("/api/demo/products", [DemoProductController, "index"])
```

La categoría API no añade `/api`: el path lo declara expresamente. Para comprobar este fixture opcional, usa el servidor y origen actuales. Solo si ese servidor está detenido, la siguiente invocación ilustra un arranque local; conserva su comando, TLS y puerto habituales.

```shell
uv run orionis serve --host 127.0.0.1 --port 8000
```

Abre `http://127.0.0.1:8000/api/demo/products`. Después del comando anterior, la respuesta es `200` con `{"products":[{"name":"Notebook","stock":5}]}`. La lectura ocurre en otro proceso que utiliza el mismo archivo SQLite. Selecciona columnas explícitas y veinte filas como máximo; no devuelve un modelo ni gestiona cuentas. Añade la [autorización necesaria](/es/authentication/authorization) para los datos reales de la aplicación.
