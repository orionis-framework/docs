---
title: "Tipos y utilidades de soporte"
description: "Integra helpers, metadata e introspección con ejemplos completos en la aplicación existente."
editUrl: true
lastUpdated: false
---

## Descripción general

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Añade los archivos indicados únicamente si sus nombres están disponibles. El runtime HTTP o CLI actual gestiona el arranque y el cierre. Los servicios y controladores siguientes usan esa misma aplicación.

`orionis.support` reúne tipos de valores, serialización, estructuras, diagnósticos y acceso a servicios. No convierte una colección en una consulta SQL ni valida entradas HTTP automáticamente. Los paquetes `orionis.support.types` y `orionis.support.facades` exponen nombres seleccionados; el paquete raíz `orionis.support` no los reexporta. Los módulos Metadata e Introspection tienen sus propios namespaces.

[Consulta la API instalada](/es/utilities/guidelines) para buscar la firma de un método o localizar su guía en el entorno actual.

## Requisitos

La referencia cubre Orionis y Python 3.14. Utiliza las dependencias ya instaladas en tu aplicación: estos helpers no requieren añadir otro paquete. Los valores se construyen explícitamente. Las fachadas necesitan el servicio y ámbito correspondientes; `DateTime` es una clase autónoma que también recibe la configuración del reloj de la aplicación.

## Referencias de Helpers y Metadata

| Utilidad | Guía y propósito |
| --- | --- |
| [Collection](/es/utilities/helpers/collection) | Transformación en memoria, aliasing y mutación. |
| [DotDict](/es/utilities/helpers/dot-dict) | Acceso anidado por atributos y copia. |
| [Sentinel](/es/utilities/helpers/sentinel) | Diferenciar ausencia con `MISSING`. |
| [StdClass](/es/utilities/helpers/std-class) | Atributos dinámicos y exportación superficial. |
| [Stringable](/es/utilities/helpers/stringable) | Texto inmutable, formatos y conversión. |
| [Workers](/es/utilities/helpers/workers) | Estimación de procesos según CPU y memoria. |
| [Concurrency](/es/utilities/helpers/concurrency) | Admisión y cancelación del trabajo bloqueante. |
| [FreezeThaw](/es/utilities/helpers/freeze-thaw) | Congelar y reconstruir grafos de contenedores. |
| [PerformanceCounter](/es/utilities/helpers/performance-counter) | Medición de intervalos sync y async. |
| [Debug](/es/utilities/helpers/debug) | Volcados de desarrollo según contexto. |
| [Metadata](/es/utilities/metadata) | Código importado, distribución y versión. |
| [Introspection](/es/utilities/introspection) | Inspección de clases, callables y módulos. |

## Recorrido del módulo

- [Colecciones y cadenas](/es/utilities/workflows/collections-and-strings)
- [Entidades y estructuras](/es/utilities/workflows/entities-and-structures)
- [Fachadas, fechas y runtime](/es/utilities/extensions/runtime-utilities)

## Elegir una utilidad según la tarea

Usa una colección después de filtrar y cargar los datos necesarios desde Database/ORM; una Schema para validar entrada externa; una entidad para expresar un resultado y su serialización; una fachada o un contrato para servicios configurados. Los helpers de datos no se inyectan como valores de una petición por el simple hecho de anotar su tipo.

<a id="utilities-controller"></a>

## Usar un servicio de colecciones desde un controlador

Guarda primero el servicio completo `InventoryReport` y el fixture `sample_products()` de [colecciones y cadenas](/es/utilities/workflows/collections-and-strings#inicio-rápido). Añade este controlador en tu directorio de controladores actual; delega la transformación en ese servicio:

```python title="app/http/controllers/inventory_summary_controller.py"
"""Expose an in-memory report from an existing application service."""

from app.services.utilities_inventory import InventoryReport, sample_products
from orionis.http import JSONResponse


class InventorySummaryController:
    """Delegate collection transformations to the inventory service."""

    async def show(self, report: InventoryReport) -> JSONResponse:
        """Return the summary built from the documented local fixture.

        Parameters
        ----------
        report : InventoryReport
            Concrete service supplied by the current request container.

        Returns
        -------
        JSONResponse
            Product labels and category counts without database writes.
        """
        return JSONResponse(report.build(sample_products()))
```

Añade la ruta al archivo API registrado, manteniendo sus grupos y autorización actuales:

```python title="routes/api.py"
"""Register the inventory summary action in the current route file."""

from app.http.controllers.inventory_summary_controller import InventorySummaryController
from orionis.support.facades import Route

Route.get("/reports/inventory-summary", [InventorySummaryController, "show"])
```

Consulta la acción desde el servidor que ya utilizas y con su prefijo real de rutas. Devuelve `slugs: ["desk-lamp"]`, `source_count: 3` y un producto por categoría. El fixture permite ejecutar el ejemplo sin depender de tu base de datos: para informes reales, pasa a `report.build()` filas ya cargadas y validadas por el flujo actual. Este servicio concreto no necesita cambios de configuración ni proveedores. Las referencias de helpers muestran operaciones para estos servicios, no aplicaciones separadas.

## Opcional: inspeccionar valores mediante el CLI

Guarda este comando completo en la ruta de comandos existente, normalmente `app/console/commands`:

```python title="app/console/commands/utilities_overview_command.py"
"""Inspect utilities through the existing application's native console."""

import json
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.metadata import VERSION
from orionis.support.types import Collection, DotDict, MISSING, Stringable


def utilities_overview(app: IApplication) -> dict[str, object]:
    """
    Describe application identity and selected in-memory utilities.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    dict[str, object]
        Public identity, normalized labels and an absence check.
    """
    options = DotDict({"limit": 2, "optional": None})
    labels = Collection(["  Daily report  ", "Inventory"])
    slugs = labels.map(lambda value: str(Stringable(value).squish().slug()))
    return {
        "application": str(app.config("app.name")),
        "framework": VERSION,
        "labels": slugs.all(),
        "missing": options.get("absent", MISSING) is MISSING,
        "optional": options.get("optional", MISSING),
    }


class UtilitiesOverviewCommand(BaseCommand):
    """Run the utilities introduction within the current application."""

    signature: str = "docs:utilities"
    description: str = "Inspect the utilities introduction."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """
        Print the introduction result without creating another application.

        Parameters
        ----------
        app : IApplication
            Application injected by console dispatch.

        Returns
        -------
        int
            Zero after printing the selected public values.
        """
        self.writeLine(json.dumps(utilities_overview(app)))
        return 0
```

```shell
uv run orionis docs:utilities
```

La salida contiene el nombre configurado de tu aplicación, la versión dinámica del framework, `labels: ["daily-report", "inventory"]`, `missing: true` y `optional: null`. `MISSING` detecta ausencia por identidad; un `None` almacenado sigue siendo un valor presente. El comando no cambia el entorno ni escribe datos de negocio.

### Verificar el ejemplo

```python title="tests/utilities_docs/test_utilities_overview.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify the overview utility workflow through the existing application."""

from orionis.test import TestCase
from orionis.foundation.contracts.application import IApplication
from orionis.metadata import VERSION
from app.console.commands.utilities_overview_command import utilities_overview


class TestUtilitiesOverview(TestCase):
    """Verify the documented overview integration."""

    def testOverview(self, app: IApplication) -> None:
        """
        Distinguish an absent value from a stored null.

        Parameters
        ----------
        app : IApplication
            Application supplied by the native test runner.

        Returns
        -------
        None
            Complete identity, label and absence assertions.
        """
        result = utilities_overview(app)
        self.assertEqual(result["framework"], VERSION)
        self.assertEqual(result["labels"], ["daily-report", "inventory"])
        self.assertTrue(result["missing"])
        self.assertIsNone(result["optional"])
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_overview.py --no-panel --verbosity 1
```

Los casos heredan de `orionis.test.TestCase`; ejecuta el comando desde la misma raíz. Los métodos seleccionados reciben inyección, no los hooks de preparación o limpieza. Si tu aplicación registra un comando propio llamado `tests`, utiliza `uv run orionis test` con los mismos argumentos.
