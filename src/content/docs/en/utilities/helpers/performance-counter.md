---
title: "PerformanceCounter"
description: "Measure synchronous and asynchronous intervals with contexts, unit conversion and dependency injection."
editUrl: true
lastUpdated: false
---

Use this helper within the services and handlers of your **existing Orionis application**. Keep the current environment, configuration and runtime. The reference operations below act on values your application already owns; the commands and tests at the end are optional diagnostics.

Measure the existing service operation you need to observe, rather than starting a separate command to perform the business work. Own one `PerformanceCounter()` per measurement: wrap a synchronous transformation in `with counter`, or an awaited operation in `async with counter`, then read `counter.getMilliseconds()` after the block. Return or record that number through the application's existing response/logging policy. Do not share its mutable interval between concurrent requests.

## Construct and measure

<a id="performancecounter-method-init"></a>

Import `PerformanceCounter` from `orionis.support.performance` or `orionis.support.performance.counter`. It uses `time.perf_counter()` to measure **elapsed** duration, including waits, rather than CPU time. A new instance takes no arguments.

## Start, stop and restart

<a id="performancecounter-method-start"></a>
<a id="performancecounter-method-stop"></a>
<a id="performancecounter-method-restart"></a>

### Synchronous measurement

```text
start() -> PerformanceCounter
stop() -> PerformanceCounter
restart() -> PerformanceCounter
```

`start()` records a synchronous start and clears the previous result. `stop()` records the difference from that start. `restart()` discards the previous interval and starts in synchronous mode, including on an unused instance. All return the same instance. `stop()` before start raises `ValueError`; after an async start it raises `RuntimeError`. Repeated stops recalculate the duration from the original start.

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

### Asynchronous measurement

```text
async astart() -> PerformanceCounter
async astop() -> PerformanceCounter
async arestart() -> PerformanceCounter
```

Await these methods. They perform the same operations in async mode and do no I/O themselves. `astop()` on an unused counter or after a synchronous start raises `RuntimeError`. Keep each start/stop pair consistent; a new start or restart can explicitly switch modes.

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

## Read results and convert units

Readers take no arguments and return `float`. They require a completed interval, otherwise `ValueError` is raised. Restarting invalidates the previous result. A stopped interval can be read through either family: the mode restricts start/stop, not result readers.

### Synchronous readers

<a id="performancecounter-method-elapsedtime"></a>
<a id="performancecounter-method-getmicroseconds"></a>
<a id="performancecounter-method-getmilliseconds"></a>
<a id="performancecounter-method-getseconds"></a>
<a id="performancecounter-method-getminutes"></a>

| Method | Stored duration |
| --- | --- |
| `elapsedTime()`, `getSeconds()` | Seconds. |
| `getMicroseconds()` | Seconds × 1,000,000. |
| `getMilliseconds()` | Seconds × 1,000. |
| `getMinutes()` | Seconds / 60. |

```python
from orionis.support.performance import PerformanceCounter

with PerformanceCounter() as timer:
    total = sum(range(1_000))
print(total, timer.elapsedTime(), timer.getSeconds())
print(timer.getMicroseconds(), timer.getMilliseconds(), timer.getMinutes())
```

### Asynchronous readers

<a id="performancecounter-method-aelapsedtime"></a>
<a id="performancecounter-method-agetmicroseconds"></a>
<a id="performancecounter-method-agetmilliseconds"></a>
<a id="performancecounter-method-agetseconds"></a>
<a id="performancecounter-method-agetminutes"></a>

Await `aelapsedTime()`, `agetMicroseconds()`, `agetMilliseconds()`, `agetSeconds()` and `agetMinutes()`. They use the same units and return the same stored results.

```python
from orionis.support.performance import PerformanceCounter


async def measure(read_orders):
    async with PerformanceCounter() as timer:
        orders = await read_orders()
    print(len(orders), await timer.aelapsedTime(), await timer.agetSeconds())
    print(await timer.agetMicroseconds(), await timer.agetMilliseconds())
    return await timer.agetMinutes()
```

## Context managers

<a id="performancecounter-method-enter"></a>
<a id="performancecounter-method-exit"></a>
<a id="performancecounter-method-aenter"></a>
<a id="performancecounter-method-aexit"></a>

`with counter` calls `start()`/`stop()`; `async with counter` awaits `astart()`/`astop()`. Entry returns the same instance. Exit returns `None`, records elapsed time and **does not suppress exceptions**. Do not change modes inside the block or share one counter among nested or concurrent measurements: each start overwrites its state. Use a new instance for every independently owned operation.

## Dependency injection

The current container can construct the concrete class without registration, so an existing action or service can request it explicitly. The optional `IPerformanceCounter` contract, from `orionis.support.performance.contracts.counter`, is not automatically bound. To use it, register `self.app.transient(IPerformanceCounter, PerformanceCounter)` in the application's existing provider and retain that provider in bootstrap. A transient lifetime avoids sharing mutable timing state between consumers.

```python
from orionis.support.performance import PerformanceCounter

from orionis.support.performance.contracts.counter import IPerformanceCounter


def register_counter(app):
    app.transient(IPerformanceCounter, PerformanceCounter)
```

## Optional: inspect a synthetic case with a command

If you want an isolated check, add this complete module only when its path is unused and the application's existing command discovery includes that directory. It uses synthetic data within normal CLI dispatch; installing it is not required to use this helper in a service.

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

The JSON contains `total: 4950` and nonnegative durations; actual durations vary. The counter prints or stores nothing by itself.

## Optional native checks

The following tests are optional regression checks in the current application. They are not part of the helper's runtime setup.

These three native tests check units, modes, restart and exception handling:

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
