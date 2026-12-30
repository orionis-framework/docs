---
title: "Introducción al ORM"
description: "Consulta un modelo existente desde servicios y controladores y comprende persistencia, relaciones y ciclo de vida de los modelos."
editUrl: true
lastUpdated: false
---

El ORM de Orionis implementa **Active Record**: una clase representa una tabla y cada instancia representa una fila. Añade políticas de atributos, conversiones de tipos, estado de cambios, relaciones y eventos sobre la infraestructura de [Database](/es/database). No necesitas escribir SQL para las operaciones habituales, pero las tablas, restricciones y transacciones siguen siendo responsabilidad de la base de datos.

El caso principal utiliza un modelo ya definido por tu aplicación desde un servicio y controlador actuales. Conserva su conexión y esquema. Las páginas siguientes explican cada API; los modelos, datos y comandos de referencia son comprobaciones opcionales, no una nueva aplicación ni un recorrido de instalación.

## Conceptos antes de empezar

| Concepto | Significado |
| --- | --- |
| Modelo | Clase que declara tabla, clave, columnas y políticas de una entidad. |
| Instancia | Objeto con los valores de una fila y su estado original. |
| Migración | Cambio versionado que crea o modifica la tabla física. |
| Hidratación | Construcción de una instancia persistida a partir de una fila leída. |
| Cast | Conversión entre un valor de Python y su representación almacenada. |
| Builder | Consulta que se compone antes de ejecutarse. |
| Estado dirty | Diferencias frente al último guardado o la hidratación. |
| Asignación masiva | Construcción o llenado desde un diccionario sujeto a `fillable`/`guarded`. |

<a id="orm-demo"></a>

<a id="preparar-una-aplicación-sqlite"></a>

## Consultar el modelo existente desde un servicio

Usa los modelos, tablas y conexión que tu aplicación ya tiene. Este caso supone un modelo `app.models.article.Article` con los atributos `id`, `title` y `published`; sustituye ese import y los nombres por el modelo equivalente de tu dominio. No generes otro modelo ni recrees su tabla para añadir una consulta. Si aún no tienes una entidad adecuada y deseas comprobar el ORM con datos desechables, el recorrido SQLite del final es opcional.

Guarda `app/services/article_catalog.py`:

```python
"""Read explicitly published fields from the application's article model."""

from app.models.article import Article


PUBLISHED_STATUS = True


class ArticleCatalog:
    """Read a bounded catalog using the current model and connection."""

    async def published(self) -> list[dict[str, object]]:
        """Read at most twenty published articles without serializing private fields.

        Returns
        -------
        list of dict
            Explicit public article identifiers and titles.
        """
        articles = await (
            Article.query()
            .where("published", PUBLISHED_STATUS)
            .orderBy("id")
            .limit(20)
            .get()
        )
        return [{"id": article.id, "title": article.title} for article in articles]
```

En `app/http/controllers/article_catalog_controller.py`, o en el controlador que ya atiende ese recurso:

```python
"""Expose a bounded catalog through the current application's HTTP runtime."""

from app.services.article_catalog import ArticleCatalog
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class ArticleCatalogController(BaseController):
    """Delegate catalog reads to the application's query service."""

    async def index(self, catalog: ArticleCatalog) -> JSONResponse:
        """Return the catalog's explicitly selected public fields.

        Parameters
        ----------
        catalog : ArticleCatalog
            Application service resolved by the current container.

        Returns
        -------
        JSONResponse
            Bounded catalog data without model-wide serialization.
        """
        return JSONResponse({"articles": await catalog.published()})
```

Integra la acción en el grupo de rutas existente que ya tiene la autenticación y autorización de tu catálogo. Esta declaración muestra la ruta final; conserva el middleware y los filtros de organización o tenant que correspondan a tus datos. No la declares pública solo para ejecutar el ejemplo. Si el grupo ya agrega `/api`, evita repetir el prefijo:

```python
"""Append the catalog endpoint to the application's existing route file."""

from app.http.controllers.article_catalog_controller import ArticleCatalogController
from orionis.support.facades import Route


Route.get("/api/catalog/articles", [ArticleCatalogController, "index"])
```

El contenedor actual construye el servicio y resuelve sus dependencias por las anotaciones importadas en runtime. El servicio limita la respuesta y selecciona campos públicos; esa selección no sustituye la autorización. Prueba la ruta con el servidor, origen y credenciales que ya usa tu aplicación. Una colección vacía es una respuesta válida y no obliga a sembrar datos. El bloque siguiente explica las capas antes de presentar una comprobación aislada.

## Arquitectura y ciclo de vida

```mermaid
flowchart TD
    C["Controller / service / command"] --> M["Model: attributes and lifecycle"]
    M --> Q["ModelQueryBuilder: query plan"]
    Q --> R["ConnectionResolver"]
    R --> D["Database connection manager"]
    D --> S["SQL compiler and driver"]
    S --> B[(Database)]
    B --> H["Rows → casts → model hydration"]
    H --> C
```

Al declarar la clase, `ModelMeta` recoge columnas, tabla, clave primaria, casts, accessors, scopes y listeners. Construir `DemoArticle({...})` solo crea una instancia en memoria. Guardarla inserta o actualiza; consultar hidrata otra instancia persistida; `delete()` elimina o aplica [borrado lógico](/es/orm/soft-deletes) si se ha configurado correctamente.

Las declaraciones y los métodos que componen una consulta son síncronos; los terminales que acceden a datos se esperan con `await`. Trabaja dentro de la aplicación iniciada —controlador, servicio, comando, tarea o prueba nativa—. El provider de Database instala el resolver de conexiones; fuera de ese arranque, una consulta sin resolver lanza `OrmConfigurationException`. No instales un segundo gestor global para ejecutar código de aplicación.

## Elegir el nivel adecuado

| Necesidad | API |
| --- | --- |
| Fila con política de atributos, estado y eventos | Instancia de `Model` y `save()`/`update()`/`delete()` |
| Consultas y relaciones de una entidad | `DemoArticle.query()`; algunos métodos también se delegan desde la clase |
| Filas y escrituras sin ciclo de entidad | `DB.table(...)` |
| Conexiones, SQL y transacciones | [Database](/es/database) y `DB` |

`DB.table()` devuelve filas sin casts, accessors, scopes ni eventos del modelo. Las escrituras masivas de un builder de modelo también evitan el ciclo de cada instancia, aunque sus lecturas hidraten modelos. No confíes en eventos como única garantía de una regla que debe cubrir escrituras masivas o SQL externo: utiliza las restricciones adecuadas y una capa de autorización explícita.

Los builders son mutables: usa `clone()` antes de ramificar una consulta. Un scope no sustituye los permisos de acceso; una relación no crea una clave foránea; habilitar soft deletes exige declarar su columna en modelo **y** base de datos. Estos temas tienen ejemplos específicos en los capítulos siguientes.

Para comparar con una consulta del modelo, lee dos filas directamente de una tabla de productos existente. La colección contiene filas sin convertir en modelos.

```python
from orionis.support.facades import DB

async def latest_rows():
    records = await DB.table("products").latest("id").limit(2).get()
    return records.all()
```

## Recorrido de aprendizaje

- [Definir modelos y atributos](/es/orm/models-and-attributes): generador, columnas, casts y serialización.
- [Persistencia y estado](/es/orm/model-api): API completa de clase e instancia.
- [Consultas](/es/orm/querying): filtros, agregados, builders y operaciones masivas.
- [Relaciones](/es/orm/relationships), [operaciones](/es/orm/relationship-operations) y [carga anticipada](/es/orm/eager-loading).
- [Scopes](/es/orm/scopes), [eventos](/es/orm/events) y [soft deletes](/es/orm/soft-deletes).
- [Colecciones y paginación](/es/orm/collections-and-pagination).
- [Factories](/es/orm/factories), [pruebas](/es/orm/testing) y [referencia de tipos](/es/orm/schema-and-type-reference).

El ORM no abre automáticamente una transacción para agrupar acciones distintas. Consulta [transacciones](/es/database/transactions) para elegir conexión, propietario y comportamiento ante errores. Las demostraciones locales usan SQLite; revisa las restricciones del [driver de producción](/es/database/dialects-and-production) antes de trasladar DDL, bloqueos, tipos o transacciones a otro motor.

## Comprobación opcional con SQLite aislado

Todo este recorrido es opcional. Ejecútalo solo si quieres una tabla sintética independiente para verificar la API exacta sin usar datos del negocio. Revisa antes los alias reservados y las rutas; conserva la conexión predeterminada, los modelos, migraciones y servidor existentes. Los archivos, migración directa y comandos de este bloque son fixtures de comprobación, no requisitos del servicio anterior ni pasos de despliegue.

### Preparar la conexión del ejemplo en tu aplicación

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su entorno y configuración actuales. Consulta la versión instalada sin modificar dependencias:

```shell
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

Conserva tu `.env`, `bootstrap/app.py`, modelos, conexiones y rutas. El recorrido añade `docs_orm`, una conexión SQLite dedicada; no cambia `DB_CONNECTION` ni la base predeterminada. Usa nombres y archivos nuevos que pertenezcan únicamente a estos ejemplos. Si esos nombres o archivos ya contienen otros datos, elige otros y ajusta las referencias antes de continuar.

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
            raise RuntimeError("Choose unused names for the documentation connections")
        directory = self.app.path("storage") / "framework" / "documentation-data"
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            manager.addConnection(name, SQLite(
                database=str(directory / f"{name}.sqlite"),
                prefix="", foreign_key_constraints=True,
            ).toDict())
```

Importa `DocumentationDatabaseProvider` desde ese módulo en `bootstrap/app.py` y añádelo a la llamada existente a `app.withProviders(...)`, conservando los providers y las rutas actuales. Si personalizaste las rutas de la aplicación, utiliza sus directorios equivalentes para los archivos de este recorrido. Los comandos usan el descubrimiento de tu aplicación y se ejecutan con `uv run orionis ...`.

El provider crea solo un directorio de recursos propios bajo `app.path("storage")` y declara conexiones lazy con prefijo vacío y claves foráneas habilitadas. Las bases `docs_orm.sqlite` persisten para que CLI y HTTP vean los mismos datos; no utiliza `:memory:` para ese flujo. No aplica ninguna migración de negocio al arrancar ni reemplaza la configuración existente. El ejemplo siguiente crea únicamente su tabla, mediante una conexión explícita.

```python
from app.providers.documentation_database_provider import DocumentationDatabaseProvider

app.withProviders(DocumentationDatabaseProvider)
```

### Crear la tabla con una migración

Guarda este módulo completo como `app/console/commands/orm_prepare_demo_command.py`. Conserva las migraciones existentes. La clase `Migration` declara `up()` y `down()`; el comando ejecuta **solo su `up()`**, con `docs_orm` explícita, y no descubre ni aplica otras migraciones:

```python
"""Create the table used by the introductory ORM example."""

from orionis.console.base import BaseCommand
from orionis.database import Migration
from orionis.support.facades import Schema


class CreateOrmDemoArticles(Migration):
    """Create and remove only the demonstration article table."""

    async def up(self) -> None:
        """Create articles with a generated key and a unique title.

        Returns
        -------
        None
            Create the table on the migration's selected connection.
        """
        schema = await Schema.connection("docs_orm")
        async with schema.create("orm_demo_articles") as table:
            table.integer("id").primary().autoIncrement()
            table.string("title", 120).unique()
            table.boolean("published").default(value=False)

    async def down(self) -> None:
        """Remove the demonstration articles and their table.

        Returns
        -------
        None
            Drop the table when reversing this migration.
        """
        schema = await Schema.connection("docs_orm")
        await schema.drop("orm_demo_articles")


class OrmPrepareDemoCommand(BaseCommand):
    """Apply only this exercise's schema to its dedicated connection."""

    signature: str = "orm:prepare-demo"
    description: str = "Create only the documentation example table."
    timestamps: bool = False

    async def handle(self) -> int:
        """Create the owned table without discovering application migrations.

        Returns
        -------
        int
            Zero after the explicit schema declaration completes.
        """
        await CreateOrmDemoArticles().up()
        self.writeLine("documentation_schema_ready=True")
        return 0
```

```shell
uv run orionis orm:prepare-demo
```

Debe imprimir `documentation_schema_ready=True`. Esta llamada directa crea la tabla de aprendizaje, **sin historial de Migrator**. La creación condicional conserva una tabla existente y no comprueba que su estructura coincida: reserva esta tabla y conexión para el ejercicio. `down()` elimina solamente esa tabla y sus filas; no lo ejecutes sobre una tabla ajena.

Para cambios versionados de la aplicación, utiliza [el flujo de migraciones](/es/database/migrations): `make:database-migration` crea un archivo con timestamp y `migrate --database NOMBRE` aplica **todas las migraciones pendientes descubiertas** en la conexión elegida y registra su historial. No ejecutes ese conjunto como requisito de este ejercicio; primero revisa qué migraciones de tu aplicación se descubrirían y sus conexiones explícitas.

### Declarar el modelo

Crea `app/models/demo_article.py` con este contenido:

```python
"""Map the article table used by the introductory ORM example."""

from typing import ClassVar

from orionis.orm import Boolean, Integer, Model, String


class DemoArticle(Model):
    """Represent one article with an explicit table and assignment policy."""

    table: ClassVar[str] = "orm_demo_articles"
    connection: ClassVar[str] = "docs_orm"
    timestamps: ClassVar[bool] = False
    fillable: ClassVar[list[str]] = ["title", "published"]

    id = Integer().primary().autoIncrement()
    title = String(120)
    published = Boolean().default(value=False)
```


Las columnas del modelo describen cómo trabajar con los atributos; **no crean ni modifican la tabla**. La migración conserva los mismos tipos y añade una restricción única al título. `table` evita depender de la pluralización del nombre de clase. `timestamps=False` desactiva los timestamps porque esta tabla no declara columnas de creación ni actualización.

`fillable` permite `title` y `published` en asignación masiva, dejando la identidad generada fuera del diccionario de entrada. No valida permisos ni sustituye la [validación de entrada](/es/validation). La asignación directa de un atributo no pasa por esa lista; una operación masiva del builder tampoco.

El valor por defecto de la columna no implica que un constructor nuevo ya contenga `published=False`. En el comando pasamos el valor explícitamente. `save()` adopta la identidad generada, pero no recarga todos los defaults calculados en SQL: vuelve a consultar cuando los necesites.

### Guardar, actualizar y consultar

Crea `app/console/commands/orm_demo_command.py`:

```python
"""Create, update and query one synthetic article through the ORM."""

import json

from app.models.demo_article import DemoArticle
from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.support.facades import DB

ACTIVE_FILTER = True


class OrmDemoCommand(BaseCommand):
    """Run the introductory article lifecycle in an owned transaction."""

    signature: str = "orm:demo"
    description: str = "Persist and query the demonstration article."
    timestamps: bool = False

    async def handle(self, connections: IConnectionManager) -> int:
        """Reset, publish and reload the synthetic article.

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
            async with DB.transaction("docs_orm"):
                article = await (
                    DemoArticle.query().where("title", "First ORM article").first()
                )
                if article is None:
                    article = DemoArticle(
                        {
                            "title": "First ORM article",
                            "published": False,
                        },
                    )
                else:
                    article.published = False
                if not await article.save():
                    message = "The article could not be saved."
                    raise RuntimeError(message)

                article.published = True
                dirty_before_save = article.isDirty("published")
                if not await article.save():
                    message = "The article could not be published."
                    raise RuntimeError(message)
                clean_after_save = article.isClean()

                stored = await DemoArticle.find(article.id)
                if stored is None:
                    message = "The stored article is missing."
                    raise RuntimeError(message)
                articles = await (
                    DemoArticle.query()
                    .where("published", ACTIVE_FILTER)
                    .orderBy("id")
                    .limit(20)
                    .get()
                )
            self.writeLine(f"dirty_before_save={dirty_before_save}")
            self.writeLine(f"clean_after_save={clean_after_save}")
            self.writeLine("stored=" + json.dumps(stored.toDict(), sort_keys=True))
            self.writeLine(
                "articles="
                + json.dumps(
                    [item.toDict() for item in articles],
                    sort_keys=True,
                ),
            )
            return 0
        finally:
            await connections.disconnect("docs_orm")
```


Los comandos de esa carpeta son descubiertos por el CLI de tu aplicación; no agregues otro entry point. Ejecuta:

```shell
uv run orionis orm:demo
uv run orionis orm:demo
```

En la base reservada para el ejercicio verás estos resultados en ambas ejecuciones:

```text
dirty_before_save=True
clean_after_save=True
stored={"id": 1, "published": true, "title": "First ORM article"}
articles=[{"id": 1, "published": true, "title": "First ORM article"}]
```

El identificador puede variar si ya había filas. El comando reutiliza su título único, restablece el estado y lo publica; no borra otras filas. Es un ejercicio secuencial, **no un upsert atómico**: dos primeras ejecuciones simultáneas pueden competir por el título y una recibirá una excepción de unicidad. La restricción de la tabla impide el duplicado.

`save()` devuelve un booleano: `False` puede indicar un veto de un evento o que una actualización no encontró su fila. El ejemplo lo comprueba y provoca rollback ante el fallo. `Model.create(...)` también guarda, pero puede devolver una instancia sin persistir si un listener veta la escritura; no asumas éxito solo porque recibiste un objeto.

`find(id)` devuelve un modelo o `None`; `get()` devuelve una `Collection` de modelos. El segundo `save()` escribe los atributos dirty y sincroniza el estado original. La transacción abarca todas las operaciones del comando sobre la misma conexión y tarea; si se revierte, los objetos de Python no se restauran solos. Lee otra instancia antes de reutilizarlos.

El bloque `finally` desconecta únicamente `docs_orm`, incluso al fallar. No copies ese cierre dentro de cada petición HTTP: el servidor administra su propio ciclo de vida.

Compara las dos API en la tabla temporal de artículos tras ejecutar el ejemplo.

```python
from orionis.support.facades import DB

articles = DemoArticle.query().where("published", True)
article = await articles.clone().orderBy("id").first()
if article is not None:
    print(article.only("id", "title"))
    print(article.exclude("published"))
rows = await DB.connection("docs_orm").table("orm_demo_articles").get()
print(len(rows))
draft = await DemoArticle.create({"title": "Temporary title", "published": False})
await draft.update({"title": "Revised draft"})
print(await draft.delete())
```

### Consultar desde HTTP

Crea `app/http/controllers/demo_article_controller.py`:

```python
"""Read demonstration articles through a routed HTTP action."""

from app.models.demo_article import DemoArticle
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class DemoArticleController(BaseController):
    """Publish a bounded preview of the synthetic article table."""

    async def index(self) -> JSONResponse:
        """Read at most twenty published articles from the shared database.

        Returns
        -------
        JSONResponse
            Explicitly serialized article attributes.
        """
        articles = await (
            DemoArticle.query()
            .where("published", True)
            .orderBy("id")
            .limit(20)
            .get()
        )
        return JSONResponse({"articles": [article.toDict() for article in articles]})
```


Añade estas importaciones y esta ruta a `routes/api.py`, conservando las rutas existentes:

```python
"""Register the read-only demonstration article endpoint."""

from app.http.controllers.demo_article_controller import DemoArticleController
from orionis.support.facades import Route


Route.get("/api/demo/articles", [DemoArticleController, "index"])
```


El archivo de categoría API no añade `/api`: aquí el prefijo está escrito en la ruta. Para comprobar el fixture opcional, utiliza el servidor y origen actuales. Solo si ese proceso está detenido, la siguiente invocación ilustra un arranque local; conserva su comando, TLS y puerto habituales:

```shell
uv run orionis serve --host 127.0.0.1 --port 8000
```

Desde otra terminal visita `http://127.0.0.1:8000/api/demo/articles` o ejecuta:

```shell
curl http://127.0.0.1:8000/api/demo/articles
```

```json
{"articles":[{"id":1,"title":"First ORM article","published":true}]}
```

Antes de insertar filas la respuesta es `{"articles":[]}`; sin aplicar la migración, consultar la tabla falla. Este endpoint expone únicamente datos sintéticos del ejercicio. Una API real necesita definir autorización, campos públicos, validación de las escrituras y estrategia de [paginación](/es/orm/collections-and-pagination). `toDict()` aplica `hidden`, accessors y `appends`; los helpers `only()`/`exclude()` no aplican esa política y requieren cuidado con campos sensibles.
