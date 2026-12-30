---
title: "Crear comandos e inyectar servicios"
description: "Genera un comando, entiende BaseCommand y recibe servicios por constructor o por método."
editUrl: true
lastUpdated: false
---

Un comando de consola expone una operación de la aplicación mediante un nombre CLI y un código de salida. Este tutorial agrega un informe de inventario a **tu aplicación existente**. El catálogo utiliza datos de ejemplo fijos para aprender parsing e inyección sin configurar una base de datos.

Ejecuta los comandos desde la raíz que contiene `bootstrap/app.py`, con el entorno actual del proyecto. Los ejemplos utilizan `uv run orionis`; si tu proyecto exige evitar la sincronización de dependencias, utiliza `uv run --no-sync orionis`. Conserva el bootstrap, las rutas y los proveedores existentes.

<a id="generator"></a>

## Generar el archivo

Primero revisa `bootstrap/app.py` y las rutas configuradas. Con la ruta predeterminada `app_console_commands`, ejecuta:

```shell
uv run orionis make:console-command inventory_report --signature docs:inventory-report --description "Print an inventory report."
```

Se crean `app/console/commands/inventory_report_command.py` y la clase `InventoryReportCommand`. `name` y `--signature` (`-s`) son obligatorios; `--description` (`-d`) usa `A custom console command.` si se omite. El generador valida la firma, rechaza una firma ya registrada y no sobrescribe un archivo existente. Si ya creaste el ejemplo, edita ese archivo directamente.

El generador utiliza la ruta configurada de comandos, admite subdirectorios como `reports/export` y agrega los sufijos `_command`/`Command` cuando faltan. Utiliza nombres de archivo `snake_case`. El `handle()` generado lanza `NotImplementedError("Implement the command logic.")`; reemplaza su cuerpo antes de ejecutarlo. Consulta los [generadores](/es/console/built-in-generators).

<a id="complete-command"></a>

## Completar y ejecutar el comando

Crea `app/services/inventory_report_service.py` (crea el directorio `services` si falta). Guarda este módulo completo:

```python
"""Provide deterministic inventory data and report formatting."""

import json


class InventoryCatalog:
    """Read inventory rows from the example catalog."""

    def rowsFor(
        self,
        warehouse: str,
        skus: list[str],
        limit: int,
    ) -> list[tuple[str, int]]:
        """Select rows for a warehouse and optional SKU filter.

        Parameters
        ----------
        warehouse : str
            Warehouse name, either north or south.
        skus : list[str]
            Requested SKUs; an empty list selects all rows.
        limit : int
            Maximum number of rows to return.

        Returns
        -------
        list[tuple[str, int]]
            SKU and available quantity pairs.

        Raises
        ------
        ValueError
            If the warehouse is unknown.
        """
        catalog = {
            "north": [("A-100", 12), ("B-200", 7), ("C-300", 0)],
            "south": [("A-100", 4), ("B-200", 9)],
        }
        if warehouse not in catalog:
            message = f"Unknown warehouse: {warehouse}"
            raise ValueError(message)
        rows = catalog[warehouse]
        return [row for row in rows if not skus or row[0] in skus][:limit]


class InventoryPresenter:
    """Render inventory rows for terminal output."""

    def render(
        self,
        warehouse: str,
        rows: list[tuple[str, int]],
        format_name: str,
        tags: list[str],
    ) -> str:
        """Format an inventory selection as text or JSON.

        Parameters
        ----------
        warehouse : str
            Selected warehouse.
        rows : list[tuple[str, int]]
            SKU and quantity pairs.
        format_name : str
            Output format, either text or json.
        tags : list[str]
            Labels supplied by the operator.

        Returns
        -------
        str
            Rendered report.
        """
        if format_name == "json":
            return json.dumps({"warehouse": warehouse, "rows": rows, "tags": tags})
        lines = [f"Warehouse: {warehouse}"]
        lines.extend(f"{sku}: {quantity}" for sku, quantity in rows)
        if tags:
            lines.append(f"Tags: {', '.join(tags)}")
        return "\n".join(lines)
```

Reemplaza el archivo generado `app/console/commands/inventory_report_command.py` por:

```python
"""Expose the inventory report through the application CLI."""

from typing import ClassVar, cast

from app.services.inventory_report_service import InventoryCatalog, InventoryPresenter
from orionis.console import Argument
from orionis.console.base import BaseCommand


class InventoryReportCommand(BaseCommand):
    """Print inventory with parsed options and injected services."""

    signature: str = "docs:inventory-report"
    description: str = "Print an inventory report."
    timestamps: bool = False
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="warehouse", help="Warehouse: north or south."),
        Argument(
            name_or_flags="--sku",
            action="append",
            default=[],
            help="Filter a SKU; repeat to select several.",
        ),
        Argument(
            name_or_flags=("-l", "--limit"),
            type_=int,
            default=2,
            help="Maximum rows; must be positive.",
        ),
        Argument(
            name_or_flags=("-f", "--format"),
            choices=("text", "json"),
            default="text",
            dest="format_name",
        ),
        Argument(name_or_flags="--verbose", action="store_true", default=False),
        Argument(name_or_flags="--tag", nargs="*", default=[]),
    ]

    def __init__(self, catalog: InventoryCatalog) -> None:
        """
        Initialize command state and retain the catalog service.

        Parameters
        ----------
        catalog : InventoryCatalog
            Catalog resolved by the application container.

        Returns
        -------
        None
            Retain the supplied dependencies or serializable job state.
        """
        super().__init__()
        self.catalog = catalog

    async def handle(self, presenter: InventoryPresenter) -> int:
        """Validate the limit and print the inventory report.

        Parameters
        ----------
        presenter : InventoryPresenter
            Formatter resolved when the handler is invoked.

        Returns
        -------
        int
            Zero on success or two for a nonpositive limit.

        Raises
        ------
        ValueError
            If the catalog does not contain the warehouse.
        """
        warehouse = cast("str", self.getArgument("warehouse"))
        limit = cast("int", self.getArgument("limit"))
        if limit < 1:
            self.error("--limit must be positive.", timestamp=False)
            return 2
        rows = self.catalog.rowsFor(
            warehouse,
            cast("list[str]", self.getArgument("sku")),
            limit,
        )
        report = presenter.render(
            warehouse,
            rows,
            cast("str", self.getArgument("format_name")),
            cast("list[str]", self.getArgument("tag")),
        )
        self.writeLine(report)
        if self.getArgument("verbose"):
            self.writeLine(f"Selected rows: {len(rows)}")
        return 0
```

Ambos módulos deben poder importarse desde la aplicación. El archivo del comando importa los servicios directamente para mantener disponibles sus anotaciones durante la inyección. `cast()` documenta los valores devueltos por el parser; no convierte ni valida la entrada.

```shell
uv run orionis docs:inventory-report --help
uv run orionis docs:inventory-report north
uv run orionis docs:inventory-report north --sku A-100 --sku C-300 --limit 3 --format json --tag audit daily
uv run orionis docs:inventory-report south -l 1 --verbose
```

La invocación predeterminada imprime `Warehouse: north`, `A-100: 12` y `B-200: 7`, y devuelve `0`. La invocación JSON selecciona A-100 y C-300 e incluye las dos etiquetas. La última imprime la primera fila de south y `Selected rows: 1`. `--tag` consume cero o más valores de una aparición; colócalo al final como en el ejemplo. `--sku` acumula un valor por aparición.

<a id="base-command"></a>

## Estructura y descubrimiento

`BaseCommand` se importa desde `orionis.console.base` y hereda `Console`. Utiliza directamente sus métodos de salida y preguntas; consulta [salida](/es/console/console-output), [entrada interactiva](/es/console/interactive-input) y [progreso](/es/console/progress).

| Miembro | Predeterminado y función |
| --- | --- |
| `signature: str` | Identidad obligatoria. Declara argumentos con `Argument`, fuera de la firma. |
| `description: str` | Su ausencia o `None` usa `No description provided.`. El descubrimiento rechaza valores explícitamente vacíos o que no sean string. |
| `timestamps: bool` | `True`; habilita mensajes de inicio/finalización del ejecutor. Cada llamada `self.info(..., timestamp=...)` tiene su propia configuración. |
| `arguments: ClassVar[list[Argument]]` | Lista vacía; declara una lista propia en cada comando. |

El descubrimiento busca módulos importables en `app.path("app_console_commands")`. Registra las subclases de `BaseCommand` definidas en esos módulos y excluye las clases importadas. No necesitas registrar cada clase en un archivo de rutas. Al reconstruir metadatos se cargan primero los comandos nativos, después las clases de aplicación y al final las rutas fluidas; una firma duplicada posterior reemplaza los metadatos anteriores. Elige nombres distintos sin depender de ese orden.

La firma de clase se recorta y debe coincidir por completo con `(?:[a-z][a-z0-9]*:)?[a-z][a-z0-9]*(?:[-_][a-z0-9]+)*`. Son válidos `greet`, `daily-report`, `daily_report` y `docs:inventory-report`. `daily-report` y `daily_report` son nombres diferentes. No se admiten mayúsculas, varios dos puntos, separadores en el namespace como `my_app:run`, ni separadores consecutivos o finales. El generador valida la misma gramática sin recortar el valor recibido. Sigue también esta convención para registros fluidos; su builder no aplica la validación del descubrimiento de clases.

<a id="base-construction"></a>

### Constructor y handle()

El constructor base es síncrono, `__init__(self) -> None`, e inicializa el estado de argumentos. Si lo sobrescribes, llama a `super().__init__()`. El `async handle(self) -> None` base lanza `NotImplementedError`. Una subclase puede implementar un handler síncrono o asíncrono y devolver un entero. Utiliza `async def` y `await` para operaciones asíncronas.

En una prueba aislada, pasa explícitamente el comando de inventario y su presentador.

```python
async def test_report(command, presenter):
    command.setArguments({})
    print(command.getArguments())
    return await command.handle(presenter)
```

<a id="dependency-injection"></a>

## Inyección por constructor y por método

En el ejemplo completo, Reactor abre un scope de consola, analiza la entrada y construye `InventoryReportCommand` mediante el contenedor. El constructor recibe `InventoryCatalog`. Reactor asigna los valores con `setArguments()` e invoca `handle()` mediante el contenedor, que proporciona `InventoryPresenter`.

Estos servicios concretos no requieren un proveedor personalizado. Una dependencia anotada con un contrato necesita el binding correspondiente en un proveedor registrado. Mantén las anotaciones inyectables disponibles durante la ejecución. Resuelve los servicios scoped dentro del scope activo del comando; no reutilices instancias guardadas desde una petición HTTP anterior.

**Los comandos de clase leen los valores CLI mediante `getArgument()` o `getArguments()`.** Agregar `warehouse: str` a `InventoryReportCommand.handle()` no inyecta el token warehouse. Sus parámetros reciben servicios. Una clase normal registrada como [ruta fluida](/es/console/command-routing) sí recibe los valores CLI por nombre de parámetro. Llamar directamente a `handle()` desde Python omite el parsing, la asignación de argumentos y la inyección automática.

Si HTTP, jobs u otro comando necesitan datos de inventario, inyecta `InventoryCatalog` y llama a `rowsFor()` para recibir filas estructuradas. El [dispatch programático con Reactor](/es/console/reactor-and-injection) devuelve un código de salida, no esos datos de negocio.

```python
async def inventory_location(app, reactor):
    return app.path("app_console_commands"), await reactor.info()
```

<a id="command-exceptions"></a>

## Errores y códigos de salida

Ejecuta estos casos por separado; el shell puede detenerse después de un fallo:

```shell
uv run orionis docs:inventory-report north --limit 0
uv run orionis docs:inventory-report unknown
uv run orionis docs:inventory-report north --limit invalid
uv run orionis docs:inventory-report north --format csv
```

| Caso | Resultado |
| --- | --- |
| Operación válida | `handle()` devuelve `0`. |
| Límite no positivo | El handler imprime su validación y devuelve `2`. |
| Almacén desconocido | `rowsFor()` lanza `ValueError`; Reactor informa el fallo de ejecución capturado y normalmente devuelve `1`. |
| Entero u opción inválidos, warehouse ausente o flag desconocido | Argparse falla antes de construir el comando; propaga `SystemExit(2)`. |
| `--help` | Muestra ayuda y lanza `SystemExit(0)` antes del handler. |

Devuelve enteros explícitos. Un retorno normal de otro tipo, incluido `None`, se convierte en `0`; `bool` es subtipo de `int`, así que evita `True`/`False` como códigos. Un resultado no cero se conserva y el runtime de fallos lo registra como resultado fallido. Reactor observa las excepciones ordinarias capturadas, invoca el manejador de excepciones de consola y normalmente devuelve `1`; la creación del scope, el reporte de errores o la cancelación todavía pueden propagar errores. `SystemExit` queda fuera de `except Exception`.

Captura una excepción localmente cuando puedas recuperarte o elegir un código útil; capturarla y continuar hasta el final puede indicar éxito. Devuelve un código para la finalización normal. Los [helpers que terminan el proceso](/es/console/console-output) y los prompts afectan al dispatch desatendido; un resultado programado no cero tiene su propia [semántica de listeners](/es/console/scheduler-listeners). Si un cambio no aparece, revisa [descubrimiento y caché](/es/console/command-cache).
