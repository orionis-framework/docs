---
title: "Definir modelos y atributos"
description: "Definir modelos y atributos en Orionis Framework."
editUrl: true
lastUpdated: false
---

Un modelo es un objeto Python asociado a una tabla SQL. Su declaración describe columnas y comportamiento; una migración crea la tabla real. Construir una instancia cambia la memoria y `await model.save()` escribe en la base de datos. Aplica estas definiciones al [modelo que ya usa tu aplicación](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Si ya existen su modelo y tabla, no necesitas instalar, preparar fixtures ni ejecutar una primera migración; el comando del final es una comprobación opcional de asignación.

Aplica esta API al modelo que tu aplicación ya declara, desde sus [servicios y controladores actuales](/es/orm#consultar-el-modelo-existente-desde-un-servicio). Conserva su conexión, tabla, permisos y filtros de tenant. Los nombres `DemoRecord`, `DemoArticle` y los modelos de relaciones representan fixtures de referencia, no modelos que debas crear para usar la API. Solo para reproducir exactamente las comprobaciones opcionales, copia sus helpers completos y utiliza sus alias reservados; eso no exige el proveedor ni la migración SQLite de la introducción.

## Columnas inline y tabla por convención

```python
from typing import ClassVar
from orionis.orm import Boolean, DateTime, Integer, Model, String


class Article(Model):
    """Map an article with explicit input and output policies."""

    id = Integer().primary().autoIncrement()
    title = String(180)
    status = String(30).default("draft")
    internal_token = String(80).nullable()
    published = Boolean().default(False)
    created_at = DateTime()
    updated_at = DateTime()
    fillable: ClassVar[list[str]] = ["title", "status", "published"]
    hidden: ClassVar[list[str]] = ["internal_token"]
    casts: ClassVar[dict[str, str]] = {"published": "bool"}
    appends: ClassVar[list[str]] = ["label"]

    def setTitleAttribute(self, value: str) -> str:
        """Trim the supplied title.

        Parameters
        ----------
        value : str
            Incoming title.

        Returns
        -------
        str
            Title without surrounding whitespace.
        """
        return value.strip()

    def getLabelAttribute(self, value: object = None) -> str:
        """Return a computed title label.

        Parameters
        ----------
        value : object, optional
            Stored value, unused for this computed attribute.

        Returns
        -------
        str
            Uppercase title.
        """
        return (self.title or "").upper()
```

Este mapeo es distinto de `DemoArticle` del índice: guárdalo como `app/models/article.py` para los fragmentos de referencia. Requiere una tabla `articles` con **todas** estas columnas antes de ejecutar SQL; el ejercicio de asignación anterior no. Usa una migración o [una definición compartida](/es/orm/schema-and-type-reference).

`Article` resuelve `articles`. `Article.table` sigue siendo la opción declarada (`None`); el nombre resuelto está en `Article.__meta__.table_name`. Las declaraciones de columna se retiran de la clase y se consultan desde los atributos de instancia. Una columna no cargada devuelve `None`; un nombre desconocido produce `AttributeError`.

Los defaults de columna son defaults SQL: `Article({"title": "Guía"})` no añade automáticamente `status` o `published`. Los valores generados por la base, salvo la identidad, no se recargan tras INSERT; consulta de nuevo para obtenerlos. Las anotaciones Python solas tampoco declaran columnas.

Ejecuta el ejemplo después de migrar la tabla de artículos.

```python
from orionis.support.facades import DB

article = Article({"title": "Guide", "status": "draft", "published": False})
if await article.save():
    query = Article.query().select("id", "title")
    stored = await query.findOrFail(article.id)
    row = await DB.table("articles").where("id", stored.id).first()
    print(stored.title, row["title"] if row else None)
```

## Definición compartida y tabla explícita

```python
from typing import ClassVar
from orionis.orm import Integer, Model, String
from orionis.orm.schema import TableDefinition


articles_v1 = TableDefinition(
    name="content_articles",
    columns={
        "id": Integer().primary().autoIncrement(),
        "title": String(180),
    },
)


class SharedArticle(Model):
    """Map the versioned article table without duplicating columns."""

    table_definition: ClassVar[TableDefinition] = articles_v1
    timestamps = False
    fillable: ClassVar[list[str]] = ["title"]
```

La definición se puede reutilizar en migraciones. Alternativamente conserva columnas inline y establece `table = "content_articles"`. No combines ambas formas. Una definición inválida, columnas propias junto a una compartida, o un nombre de tabla/PK contradictorio produce `OrmConfigurationException`. Configurar una tabla no ejecuta DDL.

<a id="schema-table"></a>

## Modelo de una tabla dentro de un esquema

Para consultar `sales.products` con un modelo, declara `name="products"` y `schema="sales"` en una `TableDefinition`. El modelo recibe esa definición mediante `table_definition`. Este ejemplo supone que la tabla ya existe, con las columnas indicadas, en la conexión predeterminada:

```python
from typing import ClassVar
from orionis.orm import Boolean, Integer, Model, String
from orionis.orm.schema import TableDefinition


class SalesProduct(Model):
    """Map products belonging to the sales schema."""

    table_definition: ClassVar[TableDefinition] = TableDefinition(
        name="products",
        schema="sales",
        columns={
            "id": Integer().primary().autoIncrement(),
            "name": String(180),
            "active": Boolean(),
        },
        primary_key="id",
    )
    timestamps = False
    fillable: ClassVar[list[str]] = ["name", "active"]


async def active_sales_products() -> list[dict[str, object]]:
    """Retrieve active products from the existing sales schema.

    Returns
    -------
    list of dict
        Visible product attributes.
    """
    products = await SalesProduct.where("active", True).orderBy("id").get()
    return [product.toDict() for product in products]
```

La llamada `SalesProduct.where(...)` crea un builder nuevo, igual que `SalesProduct.query().where(...)`, y `get()` devuelve modelos. Añade `connection = "reporting"` al cuerpo de la clase si la tabla pertenece a esa conexión registrada. `timestamps = False` corresponde a esta tabla de ejemplo, que no declara `created_at` ni `updated_at`.

En la configuración del modelo, `table = "sales.products"` no separa el esquema del nombre: utiliza `TableDefinition(schema="sales", name="products", ...)`. La forma abreviada `"esquema.tabla"` se interpreta en `DB.table()` y los joins con nombres de tabla. No combines la definición compartida con columnas inline. Definir el modelo no crea el esquema ni la tabla.

## Opciones de configuración

Las opciones se leen al crear la clase. Configúralas en el cuerpo de la clase; modificar una lista de configuración después no reconstruye sus metadatos automáticamente.

<a id="model-option-table"></a>

### `table`

`table: ClassVar[str | None] = None`. Nombre explícito; si falta, snake case de la clase y pluralización inglesa sencilla. `Category` → `categories`; usa un nombre explícito para plurales irregulares.

<a id="model-option-table-definition"></a>

### `table_definition`

`table_definition: ClassVar[TableDefinition | None] = None`. Definición compartida y versionada; alternativa a columnas inline. No se combina con columnas propias ni con `table`/`primary_key` contradictorios.

<a id="model-option-connection"></a>

### `connection`

`connection: ClassVar[str | None] = None`. Nombre registrado en Database; `None` usa la predeterminada y respeta el contexto de conexión de migración.

<a id="model-option-fillable"></a>

### `fillable`

`fillable: ClassVar[list[str]] = []`. Lista permitida para constructor, `fill`, `update` y `create`. Si no está vacía, prevalece sobre `guarded`.

<a id="model-option-guarded"></a>

### `guarded`

`guarded: ClassVar[list[str]] = []`. Lista bloqueada cuando `fillable` está vacía; `"*"` bloquea toda asignación masiva. Ambas vacías permiten columnas declaradas.

<a id="model-option-hidden"></a>

### `hidden`

`hidden: ClassVar[list[str]] = []`. Omite claves de `toDict`, `serialize` y `toJson`; no las cifra ni modifica SELECT. `only` y `exclude` no aplican esta política.

<a id="model-option-casts"></a>

### `casts`

`casts: ClassVar[dict[str, str]] = {}`. Conversiones al asignar e hidratar; se fusionan desde ancestros. Cast no admitido: `OrmException` al declarar la clase.

<a id="model-option-primary-key"></a>

### `primary_key`

`primary_key: ClassVar[str | None] = None`. Nombre único de identidad: opción explícita, primera columna `.primary()` o `"id"`. Las operaciones de entidad no representan identidades compuestas.

<a id="model-option-incrementing"></a>

### `incrementing`

`incrementing: ClassVar[bool] = True`. Adopta `last_insert_id` del INSERT. Usa `False` para identidades cliente o claves no autoincrementales.

<a id="model-option-timestamps"></a>

### `timestamps`

`timestamps: ClassVar[bool] = True`. Mantiene solo las columnas de creación/actualización realmente declaradas. No añade columnas.

<a id="model-option-soft-deletes"></a>

### `soft_deletes`

`soft_deletes: ClassVar[bool] = False`. Activa el borrado lógico solo si existe la columna `DELETED_AT`. Ver su guía para consultas y restauración.

<a id="model-option-uuids"></a>

### `uuids`

`uuids: ClassVar[bool] = False`. Genera `newUniqueId()` antes de INSERT si falta la identidad. Configura también `incrementing=False` y el tipo de columna adecuado.

<a id="model-option-appends"></a>

### `appends`

`appends: ClassVar[list[str]] = []`. Accessors añadidos a la representación visible, salvo los ocultos. No son columnas ni campos para `fill`.

<a id="model-option-created-at"></a>

### `CREATED_AT`

`CREATED_AT: ClassVar[str] = "created_at"`. Nombre de la columna de creación. Se rellena al insertar solo si no se proporcionó.

<a id="model-option-updated-at"></a>

### `UPDATED_AT`

`UPDATED_AT: ClassVar[str] = "updated_at"`. Nombre de actualización. Se renueva en escrituras con cambios, salvo valor explícito.

<a id="model-option-deleted-at"></a>

### `DELETED_AT`

`DELETED_AT: ClassVar[str] = "deleted_at"`. Nombre de la marca de eliminación lógica; debe poder almacenar `None`.

<a id="datetime-storage"></a>

## Cómo se almacena un instante

El ORM usa `timezone` de `config/app.py` al guardar y leer fechas. Esta regla se aplica a las marcas automáticas (`created_at`, `updated_at` y `deleted_at`) y a las columnas de negocio declaradas con `DateTime` o `StrictTimestamp`. El modelo convierte los valores con desplazamiento a la zona configurada e interpreta los valores sin desplazamiento como hora local de esa zona.

Por ejemplo, si `timezone` es `America/Bogota`, el instante `2026-11-24T02:00:00+00:00` corresponde a `2026-11-23T21:00:00-05:00`. Una columna `created_at` y una columna `appointment_at` de tipo `DateTime()` guardan ambas `2026-11-23 21:00:00`. Al leerlas, el modelo devuelve la fecha con el desplazamiento `-05:00`.

Una columna SQL sin desplazamiento solo conserva la hora local. En zonas con cambio de horario, dos instantes distintos pueden compartir esa hora. Para distinguirlos usa un tipo y un motor que conserven el instante.

Los filtros `where`, `whereIn` y `whereBetween` usan la misma regla para columnas del modelo, incluso cuando se califican con la tabla o su alias. `DB.table(nombre)` consulta los tipos temporales físicos en la conexión que ejecuta el plan. `DB.table(definición)` usa los tipos proporcionados en los parámetros y los resultados. En SQLite, las columnas de texto y sin tipo conservan su representación nativa en los resultados. El SQL directo sigue las reglas del motor. [Parámetros y ejemplo de `DB.table()`](/es/database/db-facade#table).

```python
identifier = Article.newUniqueId()
print(str(identifier))
```

<a id="casts-nativos-los-siete-nombres-admitidos"></a>

## Casts nativos

El modelo infiere `datetime` para `DateTime` y `StrictTimestamp`, `date` para `Date` y `time` para `Time`. Un cast declarado en `casts` tiene prioridad. Una fecha de calendario o una hora del día conservan su valor civil. Si asignas un `datetime` a una columna `Date` o `Time`, el ORM lo convierte primero a la zona configurada y después extrae la fecha o la hora.

Guarda este comando completo como `app/console/commands/import_cast_demo_command.py`. A diferencia del primer ejercicio de asignación, los casts temporales necesitan la aplicación inicializada para resolver `app.timezone`. Ejecuta `uv run orionis orm:cast-demo`; imprime `Native casts: OK` y devuelve `0`.

```python
"""Check native casts within an initialized application."""

from datetime import date, datetime, time
from uuid import UUID
from typing import ClassVar

from orionis.console.base import BaseCommand
from orionis.orm import Integer, Model, String, Text

EXPECTED_UNITS = 3
EXPECTED_PRICE = 9.5


class ImportRow(Model):
    """Convert trusted imported values using the native cast registry."""

    id = Integer().primary().autoIncrement()
    quantity = Integer()
    price = String(30)
    active = String(10)
    occurred_at = String(60)
    day = String(30)
    opens_at = String(30)
    metadata = Text()
    external_id = String(36)
    timestamps = False
    casts: ClassVar[dict[str, str]] = {
        "quantity": "int",
        "price": "float",
        "active": "bool",
        "occurred_at": "datetime",
        "day": "date",
        "opens_at": "time",
        "metadata": "json",
        "external_id": "uuid",
    }


class ImportCastDemoCommand(BaseCommand):
    """Verify every native cast using synthetic imported values."""

    signature: str = "orm:cast-demo"
    description: str = "Check attribute casts in the booted application."
    timestamps: bool = False

    async def handle(self) -> int:
        """Check the converted attributes against their Python types.

        Returns
        -------
        int
            Zero after all cast assertions pass.
        """
        row = ImportRow(
            {
                "quantity": "3",
                "price": "9.5",
                "active": "yes",
                "occurred_at": "2026-01-15T10:00:00+00:00",
                "day": "2026-01-15",
                "opens_at": "09:30:00",
                "metadata": '{"source":"import"}',
                "external_id": "12345678-1234-5678-1234-567812345678",
            },
        )
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert row.quantity == EXPECTED_UNITS  # noqa: S101
        assert row.price == EXPECTED_PRICE  # noqa: S101
        assert row.active is True  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert isinstance(row.occurred_at, datetime)  # noqa: S101
        assert isinstance(row.day, date)  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert row.opens_at == time(9, 30)  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert row.metadata == {"source": "import"}  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert isinstance(row.external_id, UUID)  # noqa: S101
        self.writeLine("Native casts: OK")
        return 0
```

`int` y `float` llaman a las conversiones Python. `bool` acepta como verdaderas las cadenas `1`, `true`, `yes`, `on`, ignorando espacios y mayúsculas; otras cadenas son falsas. `datetime` acepta un datetime, texto ISO o un timestamp POSIX. `date` y `time` aceptan su tipo Python correspondiente, su representación ISO o un datetime. `json` decodifica str/bytes/bytearray y conserva estructuras ya decodificadas. `uuid` conserva UUID o convierte su representación textual. `None` siempre permanece `None`. Una entrada inválida propaga el error de conversión (`ValueError`, `TypeError` o error JSON); esto no sustituye [validación](/es/validation).

Al persistir, dict/list en una columna que no es JSON/Pickle se convierten a texto JSON; UUID en otra columna se convierte a texto. La conversión de salida SQL no convierte arbitrariamente todos los tipos. Las escrituras masivas de builder no ejecutan mutadores ni el ciclo de asignación de instancia.

En columnas de texto con un cast `date`, `time` o `datetime`, el modelo persiste la representación ISO del valor. Un `datetime` incluye el desplazamiento de la zona de la aplicación, por ejemplo `2026-11-23T21:00:00-05:00`.

## Accessors, mutadores y herencia

`setTitleAttribute(value)` devuelve el valor almacenado; luego se aplica el cast. `getLabelAttribute(value)` recibe el valor almacenado o `None` y devuelve lo expuesto. Usa métodos síncronos. `appends=["label"]` incluye ese cálculo en `toDict`; no permite asignarlo con `fill`.

Una clase base con `__abstract__ = True` aplaza metadatos y columnas a sus descendientes concretos. Las columnas se heredan y una declaración hija con el mismo nombre las reemplaza; los casts se fusionan y los comportamientos se descubren por MRO. Las demás opciones usan la resolución normal de clase. Un `table` explícito se hereda: sobrescríbelo si la subclase debe usar otra tabla. No se implementa persistencia polimórfica por discriminador ni creación de tablas por herencia.

Consulta la [API de atributos y serialización](/es/orm/model-api) para `fill`, `getAttribute`, `only`, `exclude` y estado original.

Un modelo hidratado mediante una conexión seleccionada conserva esa conexión exacta para escrituras posteriores de instancia. Las instancias nuevas usan la política de conexión del modelo. Puedes reutilizar una declaración inline entre atributos o modelos: la creación de clase copia la definición antes de asignar el nombre. Los `TableDefinition` explícitos siguen conteniendo builders mutables; mantén estables las definiciones compiladas.

Un `fill()` fallido no es atómico: las claves asignadas antes de otra inválida permanecen cambiadas. Valida la entrada completa antes de asignarla. Las opciones de clase se compilan al definir la clase; no existe una API de reconfiguración por petición. `hidden` no es autorización y un nombre de columna proporcionado por el usuario necesita una lista permitida.

La hidratación es una lectura de base de datos: convierte valores cargados, captura el snapshot original y dispara `retrieved`; no llama a tu constructor ni a los mutadores de asignación. Un `select()` parcial deja las demás columnas declaradas sin cargar (`None` al leerlas), sin consultarlas de forma diferida. Vuelve a consultar las columnas necesarias antes de depender de un registro completo. Accessors y mutadores son transformaciones síncronas, no lugares para E/S de base de datos.

`StrictTimestamp` conserva valores bytes como un rowversion de SQL Server. No es un campo de bloqueo optimista automático: las escrituras de instancia siguen filtrando por la clave primaria original. El ORM no agrega una comparación de versión ni reintenta ediciones concurrentes.

## Comprobar la asignación antes de conectar

**Comprobación CLI opcional.** El módulo verifica las operaciones descritas con sus propios datos de referencia. No necesitas ejecutarlo para usar tu modelo existente, ni reconstruir el esquema de la aplicación. Conserva el helper y sus reglas de propiedad únicamente si eliges esta comprobación exacta.

Guarda este módulo completo como `app/console/commands/attribute_demo_command.py` y ejecuta `uv run orionis orm:attribute-demo` desde la raíz de la aplicación existente. El CLI nativo gestiona el arranque y la ejecución; las comprobaciones construyen un modelo sin guardar, sin crear tablas ni ejecutar SQL.

```python
"""Check model input and output without opening a database connection."""

from typing import ClassVar

from orionis.console.base import BaseCommand

from orionis.orm import Boolean, Integer, MassAssignmentException, Model, String


class DraftArticle(Model):
    """Describe an article whose public fields are explicitly allowlisted."""

    id = Integer().primary().autoIncrement()
    title = String(120)
    published = Boolean().default(value=False)
    internal_token = String(80).nullable()
    timestamps = False
    fillable: ClassVar[list[str]] = ["title", "published"]
    guarded: ClassVar[list[str]] = ["*"]
    hidden: ClassVar[list[str]] = ["internal_token"]
    casts: ClassVar[dict[str, str]] = {"published": "bool"}
    appends: ClassVar[list[str]] = ["label"]

    def setTitleAttribute(self, value: str) -> str:
        """Trim the supplied title before storing it.

        Parameters
        ----------
        value : str
            Incoming title.

        Returns
        -------
        str
            Title without surrounding whitespace.
        """
        return value.strip()

    # Retain the parameter names required by the native hook or accessor contract.
    def getLabelAttribute(self, value: object = None) -> str:  # noqa: ARG002
        """Return a label derived from the current title.

        Parameters
        ----------
        value : object, optional
            Stored label, unused for this computed attribute.

        Returns
        -------
        str
            Uppercase title.
        """
        return (self.title or "").upper()


class AttributeDemoCommand(BaseCommand):
    """Verify assignment and serialization inside the current application."""

    signature: str = "orm:attribute-demo"
    description: str = "Check model assignment and public serialization."
    timestamps: bool = False

    async def handle(self) -> int:
        """Check model input and output without issuing SQL.

        Returns
        -------
        int
            Zero after every assignment and serialization check passes.
        """
        article = DraftArticle({"title": " Orionis "})
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.id is None  # noqa: S101
        assert article.published is None  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.title == "Orionis"  # noqa: S101
        assert article.isDirty("title")  # noqa: S101
        article.fill({"published": "yes"})
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.published is True  # noqa: S101
        try:
            article.fill({"internal_token": "synthetic-secret"})
        except MassAssignmentException:
            # Print only synthetic demonstration results through the CLI output stream.
            print("Mass assignment blocked: OK")  # noqa: T201
        else:
            message = "The hidden field must not be mass assignable."
            raise AssertionError(message)
        article.setAttribute("internal_token", "synthetic-secret")
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.toDict() == {  # noqa: S101
            "title": "Orionis",
            "published": True,
            "label": "ORIONIS",
        }
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.only("internal_token") == {"internal_token": "synthetic-secret"}  # noqa: S101
        # Assert verification outcomes; these checks do not enforce runtime
        # authorization.
        assert article.getOriginal() == {}  # noqa: S101
        # Print only synthetic demonstration results through the CLI output stream.
        print("Input, casts and visible output: OK")  # noqa: T201
        return 0
```

La salida esperada es `Mass assignment blocked: OK` e `Input, casts and visible output: OK`. `fillable` tiene prioridad sobre `guarded=["*"]`; `hidden` controla por separado la serialización pública. El default de almacenamiento sigue ausente en memoria. `setAttribute()` es una escritura interna de confianza que omite la lista permitida; `only()` expone el valor oculto y no sirve para construir una respuesta pública.

## Generar y completar un modelo

**Generación opcional.** Solo crea un archivo cuando falta el modelo de una nueva entidad de tu dominio. Si ya existe `Article`, conserva su definición y utiliza sus atributos actuales; no lo sobrescribas para seguir la referencia.

```bash
uv run orionis make:model Article
```

El argumento obligatorio `name` determina archivo y clase; el generador utiliza la ruta `app_models` (normalmente `app/models`), snake case para el archivo y PascalCase para la clase. Admite subdirectorios, los crea si faltan y rechaza un archivo existente; no expone un flag de sobrescritura. La plantilla genera exactamente:

```python
from typing import ClassVar
from orionis.orm import Model
from orionis.orm.schema import TableDefinition

class Article(Model):
    """
    Represent a database record managed by the application.

    Define the table mapping and model metadata when the database schema is
    ready. Mass assignment, hidden fields, casts and appended values start
    empty so each model can declare only its own behavior.
    """

    fillable: ClassVar[list[str]] = []
    guarded: ClassVar[list[str]] = []
    hidden: ClassVar[list[str]] = []
    casts: ClassVar[dict[str, str]] = {}
    appends: ClassVar[list[str]] = []

    # Assign a TableDefinition when the model's schema is ready.
    table_definition: ClassVar[TableDefinition | None] = None
```

Ese punto de partida no descubre las columnas de una tabla existente. Define columnas inline o asigna una `TableDefinition` antes de usar persistencia/asignación masiva.
