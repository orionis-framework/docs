---
title: "Concurrencia limitada"
description: "Ejecuta callbacks bloqueantes con threaded y BoundedExecutor, conserva la inyección y controla saturación, cancelación y cierre."
editUrl: true
lastUpdated: false
---

Utiliza este helper dentro de los servicios y handlers de tu **aplicación Orionis existente**. Conserva el entorno, la configuración y el runtime actuales. Las operaciones de referencia siguientes actúan sobre valores que tu aplicación ya posee; los comandos y las pruebas del final son diagnósticos opcionales.

Delega la lectura bloqueante de un reporte desde el servicio o handler async existente que la necesita. Espera una función `@threaded` con una ruta de archivo autorizada explícitamente, o entrega el callback síncrono a un `BoundedExecutor` propio. Conserva el event loop activo de la aplicación; no llames a `asyncio.run()` dentro de una petición. Reutiliza un pool de la aplicación para compartir el presupuesto de un flujo y ciérralo desde el shutdown existente de su propietario. El comando con archivo temporal del final solo comprueba estos contratos sin leer datos de la aplicación.

## Decorar un callable bloqueante

Utiliza `orionis.support.concurrency` para **I/O síncrono bloqueante**. `@threaded` devuelve un wrapper asíncrono que conserva la firma original para reflexión e inyección; debes esperarlo. La aplicación resuelve las dependencias antes de entrar al hilo y deben ser seguras para utilizarse allí. No se pueden decorar corutinas (`TypeError`). Un hilo no hace thread-safe a un cliente ni garantiza paralelismo de CPU bajo el GIL.

```python
from orionis.support.concurrency import threaded


@threaded
def read_report(path):
    return path.read_text(encoding="utf-8")


async def preview(path):
    return (await read_report(path))[:100]
```

## Administrar un límite de workers

```text
BoundedExecutor(max_workers: int = 4, *, max_pending: int = 32,
                name: str = "orionis-worker")
async run(callback, /, *args, **kwargs) -> callback result
close() -> None
async aclose() -> None
```

Los hilos se crean de forma diferida. `max_workers` debe ser un entero positivo y `max_pending` un entero no negativo; booleanos o contadores inválidos producen `ValueError`. La capacidad se comparte entre quienes usan **la misma instancia**, incluso desde distintos loops del proceso. Se copian los bindings de las variables de contexto en cada llamada admitida. Los argumentos y objetos mutables asociados se pasan por referencia, sin copia profunda.

La admisión no espera un cupo: una instancia llena produce `WorkQueueFullError`, subclase de `RuntimeError`. Elige explícitamente rechazar o reintentar. El resultado o excepción del callback se propaga; `run()` no adapta clientes asíncronos. Comparte un pool entre las operaciones que deban competir por capacidad. Un pool por operación, como el del diagnóstico opcional, no establece un presupuesto global de la aplicación.

`close()` bloquea, rechaza nuevas entradas, cancela trabajo en cola cuando es posible y espera al trabajo en ejecución. `await aclose()` lleva el cierre fuera del loop y lo drena antes de propagar cancelación. El cierre es terminal; nuevas entradas producen `RuntimeError`. Cierra solo pools propios, no el pool privado compartido por `@threaded`.

```python
from orionis.support.concurrency import BoundedExecutor


async def calculate_total(prices):
    pool = BoundedExecutor(max_workers=2, max_pending=8, name="totals")
    try:
        return await pool.run(sum, prices)
    finally:
        await pool.aclose()


def finish_in_sync_host(pool: BoundedExecutor):
    pool.close()
```

## Cancelación y propiedad de recursos

La cancelación intenta evitar que una llamada nativa en cola comience. Una carrera puede hacer que ya esté ejecutándose: el trabajo admitido en ejecución debe terminar antes de propagar cancelación y liberar su cupo. Cancelar no es rollback. Configura timeouts finitos para I/O bloqueante; Python no puede terminar por la fuerza un hilo bloqueado. No liberes archivos, clientes o buffers que ese hilo todavía usa.

El mismo módulo expone tres helpers con contratos de propiedad diferentes:

| API | Comportamiento |
| --- | --- |
| `await wait_for_completion(pending)` | Recibe Future/Task de asyncio. Cancelar separa al waiter sin cancelar el future; su propietario debe recogerlo. |
| `await complete_on_cancel(awaitable, *, on_cancel=None)` | Drena trabajo propio antes de propagar cancelación, incluso repetida. El hook opcional es síncrono. Los fallos tardíos se notifican al runtime de failure activo. |
| `close_abandoned_awaitable(result, *, on_error)` | Limpieza síncrona de awaitables no consumidos. Cierra una corutina cerrable o solicita cancelar el future en su loop propietario; notifica errores diferidos al callback. |

Son primitivas de limpieza, no timeouts ni schedulers. Espera un Future en su loop propietario: `wait_for_completion()` no es un puente entre loops. Cuando `close_abandoned_awaitable()` recibe un Future, invócalo desde una operación con un loop activo para que identifique si debe programar la cancelación en otro loop. Conserva la propiedad explícita en lugar de descartar la tarea tras cancelar una espera.

<a id="framework-worker-budgets"></a>

## Límites de workers del framework

Estos valores predeterminados son **por proceso**, no compartidos entre workers del servidor:

| Trabajo | Activos | Pendientes adicionales |
| --- | ---: | ---: |
| `@threaded` | 4 | 32 |
| Argon2 + bcrypt | 2 | 14 |
| Carga y warmup de vistas | 2 | 64 |
| SMTP `sendMany()` | 4 | 16 |

Las llamadas SMTP por lote admiten hasta 100 mensajes preparados. `send()` ordinario conserva su ruta de executor separada. El logging en cola utiliza su listener y `queue_capacity`, no estos pools. Multiplica los presupuestos por los procesos desplegados. La capacidad no acota la memoria retenida por argumentos, resultados o buffers de SDK. Consulta [hashing](/es/cryptography/hashing/password-storage#hashing-worker-budget), [vistas](/es/views/configuration-and-cache#view-warmup), [correo](/es/mail/transports-and-extensions#smtp-batches) y [logs](/es/logging/configuration#logging-queue-capacity).

Para el transporte SMTP, pasa mensajes ya preparados por el servicio de correo. Usa solo un destino de pruebas configurado.

```python
async def send_prepared(transport, messages):
    if len(messages) == 1:
        return (await transport.send(messages[0], mailer="smtp", driver="smtp"),)
    return await transport.sendMany(messages, mailer="smtp", driver="smtp")
```

## Opcional: comprobar un caso sintético con un comando

Si quieres una comprobación aislada, añade este módulo completo solo cuando su ruta esté libre y el descubrimiento de comandos existente incluya ese directorio. Usa datos sintéticos mediante el despacho normal del CLI; no es necesario instalarlo para utilizar el helper en un servicio.

```python title="app/console/commands/utility_concurrency_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.support.concurrency import BoundedExecutor, threaded


@threaded
def read_report(path: Path) -> str:
    """
    Read the supplied UTF-8 report in a worker thread.

    Parameters
    ----------
    path : Path
        Owned report path supplied explicitly to the callback.

    Returns
    -------
    str
        UTF-8 text read from the supplied report.
    """
    return path.read_text(encoding="utf-8")


class UtilityConcurrencyCommand(BaseCommand):
    """Read an owned temporary report through bounded worker APIs."""

    signature: str = "docs:utility-concurrency"
    description: str = "Read an owned report through both bounded execution APIs."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """
        Execute the documented operation in the existing application.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by native command dispatch.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        pool = BoundedExecutor(2, max_pending=8, name="report-docs")
        try:
            with TemporaryDirectory() as directory:
                path = Path(directory) / "report.txt"
                path.write_text("Report ready", encoding="utf-8")
                decorated = await app.invoke(read_report, path=path)
                owned = await pool.run(path.read_text, encoding="utf-8")
                self.writeLine(f"{decorated}; {owned}")
        finally:
            await pool.aclose()
        return 0
```

```shell
uv run orionis docs:utility-concurrency
```

Imprime `Report ready; Report ready`. La aplicación inyectada invoca la función decorada con una ruta explícita. Los clientes asíncronos nativos se deben esperar en el loop al que pertenecen.

## Comprobaciones nativas opcionales

Las pruebas siguientes son comprobaciones de regresión opcionales dentro de la aplicación actual. No forman parte de la preparación del runtime del helper.

Las cuatro pruebas nativas siguientes usan esperas acotadas y liberan siempre el trabajo propio:

```python title="tests/utility_runtime_docs/test_concurrency.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

import asyncio
import inspect
from contextvars import ContextVar
from threading import Event
from orionis.support.concurrency import (
    BoundedExecutor,
    WorkQueueFullError,
    close_abandoned_awaitable,
    complete_on_cancel,
    wait_for_completion,
)
from orionis.test import TestCase


def wait_for_release(started: Event, release: Event) -> str:
    """
    Wait for the owning test to release its worker.

    Parameters
    ----------
    started : Event
        Signal published when the native worker starts.
    release : Event
        Signal controlled by the owning test to finish native work.

    Returns
    -------
    str
        Completion marker after the owner releases its worker.
    """
    started.set()
    if not release.wait(timeout=5):
        message = "The test did not release its worker."
        raise TimeoutError(message)
    return "complete"


class TestUtilityConcurrency(TestCase):
    """Verify bounded admission, context propagation and cleanup."""

    async def testContextAndCapacity(self) -> None:
        """
        Verify context propagation and immediate overload rejection.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        value = ContextVar("utility_docs_value", default="missing")
        pool = BoundedExecutor(1, max_pending=0)
        started, release = Event(), Event()
        token = value.set("report-7")
        try:
            self.assertEqual(await pool.run(value.get), "report-7")
            pending = asyncio.create_task(pool.run(wait_for_release, started, release))
            try:
                self.assertTrue(await asyncio.to_thread(started.wait, 2))
                with self.assertRaises(WorkQueueFullError):
                    await pool.run(str, "another")
            finally:
                release.set()
                await pending
        finally:
            value.reset(token)
            await pool.aclose()

    async def testCancellationDrainsRunningWork(self) -> None:
        """
        Drain admitted work before propagating cancellation.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        pool = BoundedExecutor(1, max_pending=0)
        started, release = Event(), Event()
        pending = asyncio.create_task(pool.run(wait_for_release, started, release))
        try:
            self.assertTrue(await asyncio.to_thread(started.wait, 2))
            pending.cancel()
            await asyncio.sleep(0)
            self.assertFalse(pending.done())
            release.set()
            with self.assertRaises(asyncio.CancelledError):
                await pending
        finally:
            release.set()
            await asyncio.gather(pending, return_exceptions=True)
            await pool.aclose()

    async def testWaitingAndAbandonedCoroutine(self) -> None:
        """
        Collect owned results and close an unconsumed coroutine.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        pending = asyncio.create_task(asyncio.sleep(0, result="ready"))
        self.assertEqual(await wait_for_completion(pending), "ready")
        self.assertEqual(await complete_on_cancel(asyncio.sleep(0, result=3)), 3)
        abandoned = asyncio.sleep(0)
        close_abandoned_awaitable(abandoned, on_error=self.fail)
        self.assertEqual(inspect.getcoroutinestate(abandoned), inspect.CORO_CLOSED)

    async def testClosedPoolRejectsWork(self) -> None:
        """
        Reject submissions after the owned executor closes.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        pool = BoundedExecutor(1)
        await pool.aclose()
        with self.assertRaises(RuntimeError):
            await pool.run(str, "closed")
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_concurrency.py --no-panel --verbosity 1
```
