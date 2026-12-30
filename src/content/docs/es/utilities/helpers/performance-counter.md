---
title: "PerformanceCounter"
description: "Mide intervalos síncronos y asíncronos con contextos, conversión de unidades e inyección de dependencias."
editUrl: true
lastUpdated: false
---

Utiliza este helper dentro de los servicios y handlers de tu **aplicación Orionis existente**. Conserva el entorno, la configuración y el runtime actuales. Las operaciones de referencia siguientes actúan sobre valores que tu aplicación ya posee; los comandos y las pruebas del final son diagnósticos opcionales.

Mide la operación del servicio existente que necesitas observar, en lugar de iniciar otro comando para realizar el trabajo de negocio. Utiliza un `PerformanceCounter()` propio por medición: envuelve una transformación síncrona en `with counter`, o una operación con espera en `async with counter`, y consulta `counter.getMilliseconds()` después del bloque. Devuelve o registra esa cifra mediante la política de respuestas/logs de la aplicación. No compartas su intervalo mutable entre peticiones concurrentes.

## Crear y medir

<a id="performancecounter-method-init"></a>

Importa `PerformanceCounter` desde `orionis.support.performance` o `orionis.support.performance.counter`. Utiliza `time.perf_counter()` para medir duración **transcurrida**, incluidas las esperas, no tiempo exclusivo de CPU. Una instancia nueva no recibe argumentos.

## Inicio, parada y reinicio

<a id="performancecounter-method-start"></a>
<a id="performancecounter-method-stop"></a>
<a id="performancecounter-method-restart"></a>

### Medición síncrona

```text
start() -> PerformanceCounter
stop() -> PerformanceCounter
restart() -> PerformanceCounter
```

`start()` registra un inicio síncrono y borra el resultado anterior. `stop()` registra la diferencia desde ese inicio. `restart()` descarta el intervalo anterior e inicia en modo síncrono, incluso sobre una instancia no usada. Todos devuelven la misma instancia. `stop()` sin inicio produce `ValueError`; tras un inicio asíncrono produce `RuntimeError`. Las paradas repetidas recalculan la duración desde el inicio original.

```python
from orionis.support.performance import PerformanceCounter

timer = PerformanceCounter().start()
sum(range(100))
timer.stop()
print(timer.getMilliseconds())
timer.restart()
sum(range(1_000))
print(timer.stop().getMilliseconds())
```

<a id="performancecounter-method-astart"></a>
<a id="performancecounter-method-astop"></a>
<a id="performancecounter-method-arestart"></a>

### Medición asíncrona

```text
async astart() -> PerformanceCounter
async astop() -> PerformanceCounter
async arestart() -> PerformanceCounter
```

Espera estos métodos con `await`. Realizan las mismas operaciones en modo asíncrono y no hacen I/O por sí mismos. `astop()` sobre un contador sin uso o tras un inicio síncrono produce `RuntimeError`. Mantén consistente cada pareja de inicio y parada; un nuevo inicio o reinicio puede cambiar explícitamente de modo.

```python
from orionis.support.performance import PerformanceCounter


async def compare(read_orders):
    timer = PerformanceCounter()
    await timer.astart()
    await read_orders()
    await timer.astop()
    first = await timer.agetMilliseconds()
    await timer.arestart()
    await read_orders()
    await timer.astop()
    return first, await timer.agetMilliseconds()
```

## Leer el resultado y convertir unidades

Los lectores no reciben argumentos y devuelven `float`. Requieren un intervalo completado; de lo contrario producen `ValueError`. Reiniciar invalida el resultado anterior. Un intervalo parado se puede leer con ambas familias: el modo restringe inicio y parada, no sus lectores.

### Lectores síncronos

<a id="performancecounter-method-elapsedtime"></a>
<a id="performancecounter-method-getmicroseconds"></a>
<a id="performancecounter-method-getmilliseconds"></a>
<a id="performancecounter-method-getseconds"></a>
<a id="performancecounter-method-getminutes"></a>

| Método | Duración almacenada |
| --- | --- |
| `elapsedTime()`, `getSeconds()` | Segundos. |
| `getMicroseconds()` | Segundos × 1.000.000. |
| `getMilliseconds()` | Segundos × 1.000. |
| `getMinutes()` | Segundos / 60. |

```python
from orionis.support.performance import PerformanceCounter

with PerformanceCounter() as timer:
    total = sum(range(1_000))
print(total, timer.elapsedTime(), timer.getSeconds())
print(timer.getMicroseconds(), timer.getMilliseconds(), timer.getMinutes())
```

### Lectores asíncronos

<a id="performancecounter-method-aelapsedtime"></a>
<a id="performancecounter-method-agetmicroseconds"></a>
<a id="performancecounter-method-agetmilliseconds"></a>
<a id="performancecounter-method-agetseconds"></a>
<a id="performancecounter-method-agetminutes"></a>

Espera `aelapsedTime()`, `agetMicroseconds()`, `agetMilliseconds()`, `agetSeconds()` y `agetMinutes()`. Utilizan las mismas unidades y devuelven los mismos resultados almacenados.

```python
from orionis.support.performance import PerformanceCounter


async def measure(read_orders):
    async with PerformanceCounter() as timer:
        orders = await read_orders()
    print(len(orders), await timer.aelapsedTime(), await timer.agetSeconds())
    print(await timer.agetMicroseconds(), await timer.agetMilliseconds())
    return await timer.agetMinutes()
```

## Gestores de contexto

<a id="performancecounter-method-enter"></a>
<a id="performancecounter-method-exit"></a>
<a id="performancecounter-method-aenter"></a>
<a id="performancecounter-method-aexit"></a>

`with counter` llama a `start()`/`stop()`; `async with counter` espera `astart()`/`astop()`. La entrada devuelve la misma instancia. La salida devuelve `None`, registra el tiempo y **no suprime excepciones**. No cambies de modo dentro del bloque ni compartas un contador entre mediciones anidadas o concurrentes: cada inicio sobrescribe su estado. Usa una instancia nueva por operación independiente.

## Inyección de dependencias

El contenedor actual construye la clase concreta sin registro, por lo que una acción o un servicio existente puede solicitarla explícitamente. El contrato opcional `IPerformanceCounter`, de `orionis.support.performance.contracts.counter`, no tiene binding automático. Para utilizarlo, registra `self.app.transient(IPerformanceCounter, PerformanceCounter)` en el proveedor existente de tu aplicación y conserva ese proveedor en el bootstrap. El lifetime transient evita compartir estado mutable de medición entre consumidores.

```python
from orionis.support.performance import PerformanceCounter

from orionis.support.performance.contracts.counter import IPerformanceCounter


def register_counter(app):
    app.transient(IPerformanceCounter, PerformanceCounter)
```

## Opcional: comprobar un caso sintético con un comando

Si quieres una comprobación aislada, añade este módulo completo solo cuando su ruta esté libre y el descubrimiento de comandos existente incluya ese directorio. Usa datos sintéticos mediante el despacho normal del CLI; no es necesario instalarlo para utilizar el helper en un servicio.

```python title="app/console/commands/utility_counter_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

import json
from orionis.console.base import BaseCommand
from orionis.support.performance import PerformanceCounter


class UtilityCounterCommand(BaseCommand):
    """Measure a command using its injected performance counter."""

    signature: str = "docs:utility-counter"
    description: str = "Measure a transformation using an injected counter."
    timestamps: bool = False

    async def handle(self, counter: PerformanceCounter) -> int:
        """
        Execute the documented operation in the existing application.

        Parameters
        ----------
        counter : PerformanceCounter
            Counter constructed for this command by the application container.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        async with counter:
            total = sum(range(100))
        self.writeLine(json.dumps({
            "total": total,
            "seconds": await counter.agetSeconds(),
            "milliseconds": counter.getMilliseconds(),
        }))
        return 0
```

```shell
uv run orionis docs:utility-counter
```

El JSON contiene `total: 4950` y duraciones no negativas; sus valores exactos varían. El contador no imprime ni persiste nada por sí mismo.

## Comprobaciones nativas opcionales

Las pruebas siguientes son comprobaciones de regresión opcionales dentro de la aplicación actual. No forman parte de la preparación del runtime del helper.

Estas tres pruebas nativas comprueban unidades, modos, reinicio y manejo de excepciones:

```python title="tests/utility_runtime_docs/test_counter.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

from orionis.support.performance import PerformanceCounter
from orionis.test import TestCase


class TestUtilityCounter(TestCase):
    """Verify counter modes, units and context ownership."""

    def testReadersAndRestart(self) -> None:
        """
        Verify unit conversion and restart invalidation.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        counter = PerformanceCounter()
        with self.assertRaises(ValueError):
            counter.getSeconds()
        with self.assertRaises(ValueError):
            counter.stop()
        with counter:
            total = sum(range(100))
        seconds = counter.elapsedTime()
        self.assertEqual(total, 4950)
        self.assertGreaterEqual(seconds, 0)
        self.assertEqual(counter.getMicroseconds(), seconds * 1_000_000)
        self.assertEqual(counter.getMilliseconds(), seconds * 1000)
        self.assertEqual(counter.getMinutes(), seconds / 60)
        self.assertIs(counter.restart(), counter)
        with self.assertRaises(ValueError):
            counter.getSeconds()
        counter.stop()

    async def testModesAndAsyncReaders(self) -> None:
        """
        Verify asynchronous readers and incompatible measurement modes.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        counter = PerformanceCounter()
        with self.assertRaises(RuntimeError):
            await counter.astop()
        await counter.astart()
        with self.assertRaises(RuntimeError):
            counter.stop()
        await counter.astop()
        self.assertEqual(await counter.aelapsedTime(), counter.elapsedTime())
        self.assertEqual(await counter.agetMicroseconds(), counter.getMicroseconds())
        self.assertEqual(await counter.agetMilliseconds(), counter.getMilliseconds())
        self.assertEqual(await counter.agetMinutes(), counter.getMinutes())
        self.assertIs(await counter.arestart(), counter)
        await counter.astop()
        self.assertGreaterEqual(await counter.agetSeconds(), 0)

    def testContextRecordsFailure(self) -> None:
        """
        Record elapsed time without suppressing the block's exception.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        counter = PerformanceCounter()
        with self.assertRaisesRegex(ValueError, "demonstration"), counter:
            message = "demonstration failure"
            raise ValueError(message)
        self.assertGreaterEqual(counter.getSeconds(), 0)
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_counter.py --no-panel --verbosity 1
```
