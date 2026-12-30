---
title: "Comandos por rutas de consola"
description: "Registra handlers por clase y método en routes/console.py, con argumentos e inyección de dependencias."
editUrl: true
lastUpdated: false
---

Las rutas de consola exponen un método de clase como comando CLI mediante `Reactor.command()`. Utiliza este estilo si la operación ya pertenece a una clase normal. Comparte el parser, el scope de consola y los códigos de salida de los comandos descubiertos.

<a id="console-routes"></a>

## Dónde se registran

Abre el `bootstrap/app.py` existente y busca el argumento `console` de su llamada `app.withRouting(...)`. Utiliza el archivo registrado allí, normalmente `routes/console.py`. Si no existe esa entrada, agrega `console="routes/console.py"` a **la llamada existente**, antes de `app.create()`, y crea el archivo importable. Conserva los otros contextos de rutas y proveedores. Para cargar varios archivos usa `["routes/console.py", "routes/reports.py"]` como valor de ese argumento y crea ambos archivos.

El loader importa los módulos de rutas de consola al descubrir los metadatos. El código a nivel de módulo debe declarar rutas; el trabajo de negocio pertenece al handler. Una caché compilada válida puede omitir el descubrimiento, así que no dependas de la importación de rutas para efectos de arranque.

Combina estos ajustes con las declaraciones existentes del arranque. Conserva los demás archivos de rutas y el único paso final de creación.

```python
def configure_console(app):
    app.withRouting(console="routes/console.py")
    return app.create()
```

<a id="fluent-construction"></a>

## Registrar una clase invocable

Completa primero el [tutorial de inventario](/es/console/creating-commands#complete-command), que proporciona `InventoryCatalog`. Crea `app/console/handlers/stock_level_handler.py` y guarda este módulo. El handler de salud demuestra `__call__`; el de stock selecciona un método por nombre y combina valores CLI con inyección.

```python
"""Expose inventory lookup methods for fluent CLI routes."""

from app.services.inventory_report_service import InventoryCatalog
from orionis.console import Console


class StockLevelHandler:
    """Display stock using named CLI values and injected services."""

    async def show(
        self, warehouse: str, sku: str, row_limit: int,
        catalog: InventoryCatalog,
    ) -> int:
        """Print the selected stock rows.

        Parameters
        ----------
        warehouse : str
            Warehouse parsed from the positional argument.
        sku : str
            SKU parsed from the required option.
        row_limit : int
            Row limit parsed using the option's destination name.
        catalog : InventoryCatalog
            Catalog service resolved by the container.

        Returns
        -------
        int
            Zero after printing the selection.

        Raises
        ------
        ValueError
            If the warehouse is unknown.
        """
        rows = catalog.rowsFor(warehouse, [sku], row_limit)
        Console().writeLine(f"Stock: {rows}")
        return 0


class InventoryHealthHandler:
    """Provide a minimal invokable CLI handler."""

    async def __call__(self) -> int:
        """Print readiness and return a successful status.

        Returns
        -------
        int
            Zero after printing the message.
        """
        Console().writeLine("Inventory ready")
        return 0
```

## Elegir un método y combinar argumentos con DI

Agrega este código de registro al archivo de rutas de consola configurado. Conserva las definiciones existentes y combina los imports repetidos:

```python
"""Register documentation commands alongside existing console routes."""

from app.console.handlers.stock_level_handler import (
    InventoryHealthHandler,
    StockLevelHandler,
)
from orionis.console import Argument
from orionis.support.facades import Reactor

(
    Reactor.command("docs:stock-level", [StockLevelHandler, "show"])
    .description("Show stock for one SKU.")
    .arguments([
        Argument(name_or_flags="warehouse"),
        Argument(name_or_flags="--sku", required=True),
        Argument(name_or_flags=("-l", "--limit"), type_=int, default=1,
                 choices=(1, 2, 3), dest="row_limit"),
    ])
    .timestamp(enabled=False)
)

(
    Reactor.command("docs:inventory-health", [InventoryHealthHandler])
    .description("Check inventory command wiring.")
    .timestamp(enabled=False)
)
```

```shell
uv run orionis docs:inventory-health
uv run orionis docs:stock-level --help
uv run orionis docs:stock-level north --sku A-100 --limit 2
```

El comando de salud imprime `Inventory ready`. El comando de stock imprime `Stock: [('A-100', 12)]`; ambos devuelven `0`. Omitir `--sku`, utilizar `--limit 4` o abreviar `--lim` provoca `SystemExit(2)` durante el parsing.

Si el handler no implementa `IBaseCommand`, Reactor entrega los valores analizados a `app.call()` como argumentos por nombre. Aquí `warehouse`, `sku` y `row_limit` deben coincidir exactamente con los parámetros del método. `dest="row_limit"` convierte `--limit` en ese nombre. El parámetro anotado `catalog` se resuelve como servicio. Una opción ausente sin default se omite de esos argumentos; define un valor predeterminado en el método si deseas permitir su ausencia, o declara un default explícito en el parser. Evita usar el destino de una opción como nombre de una dependencia de servicio.

`[StockLevelHandler, "show"]` selecciona un método; `[InventoryHealthHandler]` selecciona `__call__`. Pasar una clase directamente también selecciona `__call__`. Utiliza referencias a clases importables, no instancias, cadenas de importación, lambdas, closures ni funciones libres. Los metadatos guardan el nombre del módulo y de la clase. Aunque la anotación amplia incluye `str`, no admite una cadena con una ruta de importación. Un handler fluido que implemente `IBaseCommand` recibe los valores mediante `setArguments()` y los lee con `getArgument()`, igual que un comando descubierto.

```python
def test_parsed_values(command):
    command.setArguments({"warehouse": "north"})
    return command.getArgument("warehouse")
```

<a id="fluent-api"></a>

## API del constructor fluido

`Reactor.command(signature, handler)` devuelve `ICommand` de forma síncrona; lo implementa `orionis.console.fluent.command.Command`. Configura el objeto antes de la primera consulta al registro. La validación de firma y descripción difiere de la de clases descubiertas: utiliza deliberadamente la [misma gramática de nombres](/es/console/creating-commands#base-command) y descripciones no vacías.

El constructor de bajo nivel es `Command(signature: str, concrete: Callable[..., Any], method: str = "handle")`. A diferencia de `Reactor.command()`, su método predeterminado es `handle`. Valida una referencia callable, un nombre de método string y la existencia de un método callable; una definición inválida lanza `TypeError` o `AttributeError`. El registro del loader exige además un callable con `__name__` y una lista de handler no vacía. Utiliza las formas de clase/método anteriores para reconstruirlo correctamente.

```python
async def inspect_commands(reactor):
    if await reactor.hasCommand("list"):
        catalog = await reactor.info()
        print(len(catalog))
        return await reactor.call("list")
    return 1
```

<a id="fluent-timestamp"></a>

### timestamp(*, enabled: bool = True) -> Self

Activa o desactiva mensajes de inicio/finalización del ejecutor. El valor inicial es `True`. Pasa el argumento nombrado `enabled`; un valor no booleano lanza `TypeError`. No modifica cada llamada de salida.

```python
from orionis.console.fluent.command import Command
from app.console.handlers.stock_level_handler import StockLevelHandler

builder = Command("docs:stock-level", StockLevelHandler, "show")
builder.timestamp(enabled=False)
print(builder.get()[1].timestamps)
```

<a id="fluent-description"></a>

### description(desc: str) -> Self

Reemplaza la ayuda, inicialmente `No description provided.`. Un valor no string lanza `TypeError`; este builder no rechaza un string vacío.

```python
from orionis.console.fluent.command import Command
from app.console.handlers.stock_level_handler import StockLevelHandler

builder = Command("docs:stock-level", StockLevelHandler, "show")
builder.description("Inspect stock by warehouse")
print(builder.get()[1].description)
```

<a id="fluent-arguments"></a>

### arguments(args: list[Argument]) -> Self

Reemplaza toda la lista, inicialmente vacía. No agrega elementos a la anterior. Un valor que no sea lista, o una lista con elementos que no sean `Argument`, lanza `TypeError`. Consulta las [definiciones de argumentos](/es/console/commands-and-arguments).

```python
from orionis.console import Argument
from orionis.console.fluent.command import Command
from app.console.handlers.stock_level_handler import StockLevelHandler

builder = Command("docs:stock-level", StockLevelHandler, "show")
builder.arguments([Argument(name_or_flags="warehouse")])
print(builder.get()[1].args)
```

<a id="fluent-get"></a>

### get() -> tuple[str, CommandEntity]

Devuelve la firma y la entidad de metadatos (clase, método, descripción, timestamps y argumentos). No ejecuta el handler ni construye el parser; el loader consume la entidad. Para registrar rutas basta con la cadena anterior.

`timestamp()`, `description()` y `arguments()` modifican y devuelven el mismo builder. Registra y configura todo antes de que `call()`, `hasCommand()` o `info()` carguen metadatos. Un registro posterior no invalida el loader ni la lista de metadatos de Reactor. Para cambios persistidos, sigue el [procedimiento de actualización](/es/console/command-cache#invalidate-command-cache) y reinicia los procesos de larga duración.

```python
from orionis.console.fluent.command import Command
from app.console.handlers.stock_level_handler import StockLevelHandler

builder = Command("docs:stock-level", StockLevelHandler, "show")
signature, definition = builder.get()
print(signature, definition.method)
```
