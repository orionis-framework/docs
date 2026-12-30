---
title: "Workers"
description: "Calcula una recomendación de procesos según CPU, memoria total y presupuesto de RAM por worker."
editUrl: true
lastUpdated: false
---

Utiliza este helper dentro de los servicios y handlers de tu **aplicación Orionis existente**. Conserva el entorno, la configuración y el runtime actuales. Las operaciones de referencia siguientes actúan sobre valores que tu aplicación ya posee; los comandos y las pruebas del final son diagnósticos opcionales.

Utiliza `Workers.calculate()` cuando un servicio existente de capacidad necesite una estimación del host y devuelve el entero por su interfaz administrativa actual. Trátalo como información de planificación, no como una instrucción para reiniciar la aplicación o cambiar los workers desplegados. Si una carga de importación necesita otro presupuesto de RAM, aísla esa política en una subclase de `Workers` y establécela deliberadamente en el servicio propietario; el diagnóstico opcional del final demuestra ese aislamiento sin arrancar workers.

## Importación y uso directo

Importa `Workers` desde `orionis.support.system` o su módulo de definición `orionis.support.system.workers`. Estima procesos; no crea workers, ejecuta jobs ni supervisa un servidor.

## Presupuesto de memoria

<a id="workers-method-setramperworker"></a>

### `setRamPerWorker`

```text
Workers.setRamPerWorker(ram_per_worker: float) -> None
```

El presupuesto obligatorio usa **GiB** (`1024 ** 3` bytes), aunque la documentación de implementación lo llama GB. Su valor predeterminado es **0.5 GiB**. La conversión utiliza la razón entera del número y descarta fracciones de byte. El método cambia el estado de clase utilizado por cálculos posteriores; otra instancia no aísla ese ajuste. Una subclase puede mantener su presupuesto, como muestra el diagnóstico opcional, compartiendo los datos de hardware almacenados por el módulo.

Cero, negativos, valores no finitos y presupuestos inferiores a un byte producen `ValueError`. Las cadenas no se convierten; entradas incompatibles pueden producir `TypeError` o no ofrecer el protocolo numérico requerido. No es la validación estricta de contadores de `BoundedExecutor`: utiliza un número finito y positivo.

```python
from orionis.support.system import Workers


class ExportWorkers(Workers):
    pass


ExportWorkers.setRamPerWorker(1.5)
print(ExportWorkers.calculate())
```

## Cálculo y límites

<a id="workers-method-calculate"></a>

### `calculate`

```text
Workers.calculate() -> int

CPU = os.process_cpu_count() or os.cpu_count() or 1
RAM = psutil.virtual_memory().total  # cached at module import
recommendation = min(CPU, RAM // budget_bytes) or 1
```

CPU y RAM **total**, no la memoria libre actual, se capturan al cargar el módulo. Cambiar el presupuesto no los actualiza. No se aplica una corrección adicional por cuotas de memoria de contenedores. El mínimo de uno se mantiene aunque la RAM no alcance para un presupuesto: esta heurística no garantiza que la carga quepa en memoria. Mide el consumo real y comprueba los límites del despliegue.

No configura automáticamente los workers HTTP o de colas ni admite trabajo en un pool de hilos. Consulta [concurrencia limitada](/es/utilities/helpers/concurrency).

```python
from orionis.support.system import Workers

recommended = Workers.calculate()
print(recommended)
```

## Acceso mediante inyección

El contenedor puede construir la clase concreta sin argumentos. Sus métodos siguen usando estado de clase; normalmente basta la llamada directa. `IWorkers`, de `orionis.support.system.contracts.workers`, **no tiene binding automático**. Si tu aplicación usa ese contrato, vincúlalo con `Workers` en su proveedor existente mediante `self.app.transient(IWorkers, Workers)` y conserva ese proveedor registrado en el bootstrap.

```python
from orionis.support.system import Workers
from orionis.support.system.contracts.workers import IWorkers


def register_workers(app):
    app.transient(IWorkers, Workers)
```

## Opcional: comprobar un caso sintético con un comando

Si quieres una comprobación aislada, añade este módulo completo solo cuando su ruta esté libre y el descubrimiento de comandos existente incluya ese directorio. Usa datos sintéticos mediante el despacho normal del CLI; no es necesario instalarlo para utilizar el helper en un servicio.

```python title="app/console/commands/utility_workers_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

from orionis.console.base import BaseCommand
from orionis.support.system import Workers


class ImportWorkers(Workers):
    """Keep an independent memory budget for the import workload."""

    __slots__ = ()


class UtilityWorkersCommand(BaseCommand):
    """Inspect process estimates with an isolated class budget."""

    signature: str = "docs:utility-workers"
    description: str = "Inspect a process-capacity estimate without starting workers."
    timestamps: bool = False

    def handle(self) -> int:
        """
        Execute the documented operation in the existing application.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        ImportWorkers.setRamPerWorker(1.0)
        self.writeLine(f"Import estimate: {ImportWorkers.calculate()}")
        self.writeLine(f"General estimate: {Workers.calculate()}")
        return 0
```

```shell
uv run orionis docs:utility-workers
```

Los dos enteros de salida son al menos uno; sus valores exactos dependen del host. La subclase tiene el presupuesto del ejemplo, por lo que cambiarlo conserva el ajuste de `Workers`.

## Comprobaciones nativas opcionales

Las pruebas siguientes son comprobaciones de regresión opcionales dentro de la aplicación actual. No forman parte de la preparación del runtime del helper.

Estas dos pruebas nativas comprueban la recomendación y los presupuestos rechazados sin cambiar la clase base. Importan `ImportWorkers` del módulo de demostración opcional anterior; añade esa fixture solo si ejecutas estas comprobaciones.

```python title="tests/utility_runtime_docs/test_workers.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

from orionis.support.system import Workers
from orionis.test import TestCase
from app.console.commands.utility_workers_command import ImportWorkers


class TestUtilityWorkers(TestCase):
    """Verify capacity estimates and invalid worker budgets."""

    def testRecommendation(self) -> None:
        """
        Verify that a custom budget leaves the base helper unchanged.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        original = Workers.calculate()
        ImportWorkers.setRamPerWorker(1.5)
        self.assertGreaterEqual(ImportWorkers.calculate(), 1)
        self.assertEqual(Workers.calculate(), original)

    def testInvalidBudget(self) -> None:
        """
        Reject nonfinite and unusable worker budgets.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        for budget in (0.0, -1.0, float("inf"), float("nan"), 1e-12):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                ImportWorkers.setRamPerWorker(budget)
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_workers.py --no-panel --verbosity 1
```
