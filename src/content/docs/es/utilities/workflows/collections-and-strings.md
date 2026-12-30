---
title: "Transformar colecciones y cadenas"
description: "Combina colecciones y texto en un servicio de inventario ejecutable sin modificar los datos originales."
editUrl: true
lastUpdated: false
---

<a id="preparar-un-resumen-sin-cambiar-los-datos-originales"></a>
<a id="referencia-y-próximos-pasos"></a>

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Añade los archivos indicados únicamente si sus nombres están disponibles. Utiliza estos módulos desde un controlador o servicio de la aplicación activa. El dispatcher HTTP o CLI gestiona su ciclo de vida; los comandos de diagnóstico y tests nativos siguientes son comprobaciones opcionales.

## Inicio rápido

Este flujo combina [Collection](/es/utilities/helpers/collection) y [Stringable](/es/utilities/helpers/stringable). Añade el servicio siguiente sin reemplazar un archivo de negocio existente. El [controlador de inventario](/es/utilities#utilities-controller) muestra su integración HTTP completa con la aplicación actual; el comando siguiente es solo una comprobación opcional.

```python title="app/services/utilities_inventory.py"
# ruff: noqa: FBT003
# Preserve the boolean comparison accepted by Collection.where.
"""Build an inventory summary from trusted in-memory application data."""

from orionis.support.types import Collection, Stringable


def sample_products() -> list[dict[str, object]]:
    """
    Return a fresh product fixture for the documented workflow.

    Returns
    -------
    list[dict[str, object]]
        Product rows owned by the caller.
    """
    return [
        {"id": 1, "name": "Desk lamp", "stock": 3,
         "active": True, "category": "lighting"},
        {"id": 2, "name": "Notebook", "stock": 0,
         "active": True, "category": "stationery"},
        {"id": 3, "name": "USB cable", "stock": 2,
         "active": False, "category": "cables"},
    ]


class InventoryReport:
    """Combine collection selection, grouping and immutable text operations."""

    def build(self, products: list[dict[str, object]]) -> dict[str, object]:
        """
        Build labels and counts without changing the supplied product rows.

        Parameters
        ----------
        products : list[dict[str, object]]
            Trusted rows already loaded and validated by the application.

        Returns
        -------
        dict[str, object]
            Available-product slugs, one page, grouped counts and source size.
        """
        rows = Collection(products)
        available = rows.where("active", True).where("stock", ">", 0)
        slugs = available.pluck("name").map(
            lambda name: str(Stringable(name).slug()),
        )
        grouped = rows.groupBy("category").all()
        return {
            "slugs": slugs.all(),
            "page": slugs.forPage(1, 2).all(),
            "groups": {key: len(value) for key, value in grouped.items()},
            "source_count": rows.count(),
        }
```

### Opcional: comprobar el servicio con un comando

```python title="app/console/commands/utilities_inventory_command.py"
"""Run an in-memory inventory workflow within the current application."""

import json
from orionis.console.base import BaseCommand
from app.services.utilities_inventory import InventoryReport, sample_products


class UtilitiesInventoryCommand(BaseCommand):
    """Print available inventory labels and category counts."""

    signature: str = "docs:utilities-inventory"
    description: str = "Build the documented inventory summary."
    timestamps: bool = False

    async def handle(self, report: InventoryReport) -> int:
        """
        Print the summary produced by the injected service.

        Parameters
        ----------
        report : InventoryReport
            Concrete report service constructed by the application container.

        Returns
        -------
        int
            Zero after printing the summary.
        """
        self.writeLine(json.dumps(report.build(sample_products())))
        return 0
```

```shell
uv run orionis docs:utilities-inventory
```

El resultado tiene `slugs: ["desk-lamp"]`, la misma primera página, un producto por categoría y `source_count: 3`. No crea tablas, modifica inventario ni realiza consultas externas. Sustituye la fábrica de datos por datos **ya validados y cargados** cuando integres el servicio con tu aplicación.

## Construir un resumen sin cambiar los datos originales

`Collection(products)` conserva la lista proporcionada; `all()` expone ese mismo contenedor. `where`, `filter`, `map` y `pluck` crean colecciones nuevas, pero no copian profundamente sus elementos. El servicio solo lee y transforma; no invoca `transform`, `push`, `put`, `forget`, `merge` ni otras operaciones mutables.

`where("active", True)` usa igualdad; `where("stock", ">", 0)` añade una comparación. Esto ocurre en memoria: filtra primero en Database/ORM cuando el origen es grande. `groupBy` ordena sus claves; mantén categorías comparables. `groupBy(...).all()` devuelve un mapping de claves a grupos, que el servicio convierte explícitamente en conteos.

`Stringable` es inmutable. Un slug no comprueba unicidad en la base de datos. `stripTags` no sanitiza HTML y un digest de texto no reemplaza hashing de contraseñas. `toHtmlString()` aplica escape HTML a una cadena ordinaria y puede producir doble escape si una plantilla vuelve a escaparla.

## Paginación y serialización

`forPage(1, 2)` selecciona una ventana de datos ya cargados; no conoce el total persistido de una base de datos. `chunk` requiere tamaño positivo; `forPage` requiere un número positivo de elementos y normaliza páginas menores que uno.

`serialize()` devuelve una lista y usa `serialize()` o `to_dict()` de cada elemento cuando existen; no equivale a exportar un agrupamiento como diccionario. `toJson()` codifica esa lista con JSON; los objetos arbitrarios necesitan un encoder apropiado. El ejemplo construye un diccionario de datos simples antes de `json.dumps()`. No compartas una colección mutable entre tareas sin coordinación.

La prueba comprueba el resultado y que los datos originales permanecen iguales:

```python title="tests/utilities_docs/test_utilities_inventory.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify the inventory utility workflow through the existing application."""

from orionis.test import TestCase
from copy import deepcopy
from app.services.utilities_inventory import InventoryReport, sample_products


class TestUtilitiesInventory(TestCase):
    """Verify the documented inventory integration."""

    def testInventory(self, report: InventoryReport) -> None:
        """
        Build a summary without modifying the original product data.

        Parameters
        ----------
        report : InventoryReport
            Concrete report service resolved by the test runner.

        Returns
        -------
        None
            Complete grouping, pagination and input-preservation assertions.
        """
        products = sample_products()
        original = deepcopy(products)
        result = report.build(products)
        self.assertEqual(result["slugs"], ["desk-lamp"])
        self.assertEqual(result["page"], ["desk-lamp"])
        self.assertEqual(result["groups"], {
            "cables": 1, "lighting": 1, "stationery": 1,
        })
        self.assertEqual(result["source_count"], 3)
        self.assertEqual(products, original)
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_inventory.py --no-panel --verbosity 1
```

Los casos heredan de `orionis.test.TestCase`; ejecuta el comando desde la misma raíz. Los métodos seleccionados reciben inyección, no los hooks de preparación o limpieza. Si tu aplicación registra un comando propio llamado `tests`, utiliza `uv run orionis test` con los mismos argumentos.

```python
from orionis.support.types import Collection, Stringable

rows = Collection([{"id": 1}, {"id": 2}]).forPage(1, 1)
print(rows.serialize(), rows.toJson())
print(Stringable("Report").toHtmlString())
```

## Referencia y siguientes pasos

[Collection](/es/utilities/helpers/collection) · [Stringable](/es/utilities/helpers/stringable) · [collection.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/types/collection.py) · [stringable.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/types/stringable.py)
