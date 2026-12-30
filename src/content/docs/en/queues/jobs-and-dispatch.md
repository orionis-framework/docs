---
title: "Write and dispatch jobs"
description: "Prevent duplicate jobs in Orionis using string or integer keys. Configure uniqueness and timing on the class or at dispatch time."
editUrl: true
lastUpdated: false
---

A job represents a unit of work with its own data and an asynchronous `handle()` method. The producer constructs the instance and submits its data; the consumer restores that state and invokes `handle()` through the container. The connection determines whether this happens during submission (`sync`) or in a separate worker (`database` or `redis`).

You can [prevent duplicate jobs](#unique-jobs) with `await Queue.dispatch(job, unique_id="report:42")`. Uniqueness is optional. If you omit it on both the class and the dispatch, separate `dispatch()` calls can each create a message.

:::note[Before enabling uniqueness]
For SQL queues, prepare the [queue tables](/en/queues/drivers-and-configuration#command-migrate) with `uv run orionis queue:migrate`. Restart all workers first, including processes that retry or clear jobs. Then deploy producers with the same dependencies and enable uniqueness. Messages without keys still run independently.

[Per-dispatch timing](#per-job-timing) and `BaseJob.retry_after` work independently of uniqueness. Check each process's version with `uv run --no-sync python -c "from orionis.metadata import VERSION; print(VERSION)"`.
:::

<a id="job-construction"></a>

## Job structure and policy

Import `BaseJob` from `orionis.queues` and extend it with a concrete, importable class defined outside local functions. `BaseJob` declares no constructor arguments of its own; each job defines `__init__()` to retain the data it needs later.

`__slots__` declares instance fields and avoids an instance attribute dictionary when the hierarchy does not provide one either. Public annotations also declare persistent fields; inherited slots and annotations are collected together. `ClassVar` excludes class attributes from the serialized instance state.

| Class option | Value on `BaseJob` | Purpose |
| --- | --- | --- |
| `tries: ClassVar[int \| None]` | `None` | Maximum reservations/attempts. A positive integer; `True` and `False` are invalid. |
| `timeout: ClassVar[float \| None]` | `None` | Positive, finite execution duration in seconds. |
| `retry_after: ClassVar[float \| None]` | `None` | Positive, finite reservation duration in seconds. |
| `backoff: ClassVar[tuple[float, ...] \| None]` | `None` | Nonempty tuple of finite, nonnegative delays between attempts. |
| `unique: ClassVar[bool]` | `False` | Keep the key until the message is removed. |
| `unique_until_processing: ClassVar[bool]` | `False` | Enable uniqueness and release the key on the first reservation. |

For `tries`, `timeout`, and `backoff`, `None` selects the `queue.worker` defaults at dispatch. They default to `3`, `60.0`, and `(0.0,)` respectively. The generated template sets `timeout=30.0` and `backoff=(1.0, 5.0)`.

Set `retry_after` on the class or [when dispatching](#per-job-timing) to store a specific reservation duration in the envelope for every attempt. If neither sets a duration, the driver uses the connection default at reservation time. Declare policy settings on the class. For uniqueness options, use a plain assignment or a `ClassVar` annotation.

<a id="job-handle"></a>

### `async handle(...) -> None`

This is the required entry point. The base contract declares `async handle(self) -> None`; your implementation may add typed parameters that the container resolves during execution, such as `ILogger` in the template.

The worker waits for `handle()` to finish. Its return value is not a retrievable queue result: successful completion acknowledges and removes the job unless `JobContext` already performed another transition. Raise an exception to apply the worker's error policy, or use the explicit [`JobContext` controls](/en/queues/workers).

After adding the class below, test its handler directly in a temporary application workspace.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.foundation.contracts.application import IApplication
from uuid import uuid4


async def test_export(app: IApplication):
    job = QueuesDemoJob(str(uuid4()))
    await job.handle(app)
```

<a id="job-retryuntil"></a>

### `retryUntil() -> float | None`

Return an absolute Unix timestamp in seconds, or `None` for no additional deadline. The manager calls this method during submission and persists its result. The worker checks the deadline before execution and before scheduling a retry.

The deadline and `tries` both apply. An expired deadline may prevent even the first attempt. If you set the deadline when creating the job, store it as a finite number of seconds since the Unix epoch.

```python
from orionis.queues import BaseJob


def submission_deadline(job: BaseJob):
    return job.retryUntil()
```

### Timeout, backoff, and reservation

At dispatch, the manager takes each option from the submission, the job class, or the configuration, in that order. The worker reads the stored policy and uses the connection's reservation duration if the message omits `retry_after`. Both require `timeout < retry_after`. The worker also caps execution at 95% of the remaining reservation time, including dependency resolution.

The first exception uses the first backoff entry; subsequent failures advance through the tuple and reuse its last value when no more entries remain. `tries` counts reservations, including the first, rather than retries alone. See [retries and failures](/en/queues/failures-and-retries) for the full decision process.

## Constructor data and `handle()` dependencies

This complete job illustrates constructor state and execution-time injection. For the optional commands later in this page, use the [isolated SQL profile](/en/queues#queues-demo) or adapt their connection/channel to an existing backend. The job itself needs no new application or global configuration replacement. Reserve its filenames and result namespace before adding it.

Save this complete module as `app/jobs/queues_demo_job.py` (or under the actual `app_jobs` path):

```python
"""Write one application-owned queue demonstration result."""

from typing import ClassVar
from uuid import UUID
from orionis.foundation.contracts.application import IApplication
from orionis.queues import BaseJob


class QueuesDemoJob(BaseJob):
    """Write a stable result for a demonstration identifier."""

    __slots__ = ("record_id",)
    record_id: str
    tries: ClassVar[int] = 3
    timeout: ClassVar[float] = 10.0
    backoff: ClassVar[tuple[float, ...]] = (1.0, 5.0)

    def __init__(self, record_id: str) -> None:
        """Store the result identifier.

        Parameters
        ----------
        record_id : str
            UUID belonging to this demonstration run.

        Returns
        -------
        None
            Retain primitive state for serialization.
        """
        self.record_id = str(UUID(record_id))

    async def handle(self, app: IApplication) -> None:
        """Write the same content when an attempt is repeated.

        Parameters
        ----------
        app : IApplication
            Existing application injected into this attempt.

        Returns
        -------
        None
            Leave a local result for the verification command.
        """
        record_id = str(UUID(self.record_id))
        directory = app.path("storage") / "framework" / "queues-demo" / "results"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f"{record_id}.txt").write_text("done\n", encoding="utf-8")
```

The producer calls the constructor normally. The consumer restores `record_id` through `object.__new__` and field assignment: it does not run `__init__`. Therefore `handle()` validates the UUID again. Only that string travels in the message; DI resolves `IApplication` for each attempt inside an isolated scope. Other concrete services may receive their own constructor dependencies.

The local path comes from `app.path("storage")`. Reusing a record UUID writes the same content to the same file. This demonstrates a repeatable effect, not an atomic transaction with backend acknowledgement. Keep clients, live models, requests and credentials out of job state. A direct Python call to `handle` does not activate the queue runtime.

<a id="per-job-timing"></a>

### Dispatch the same instance twice to one queue

This example leaves uniqueness disabled and calls `Queue.dispatch()` once per message. The first call below uses keyword arguments and the second chains methods on `PendingDispatch`. Each has its own settings and ID. Both use the same `QueuesDemoJob` instance and inherit `tries=3`.

```python
from uuid import uuid4
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.support.facades import Queue


async def submit_twice() -> tuple[str, str]:
    job = QueuesDemoJob(str(uuid4()))

    slow = (
        Queue.dispatch(job, timeout=180, retry_after=210, backoff=240)
        .onConnection("queues_demo")
        .onQueue("queues_demo")
    )
    quick = (
        Queue.dispatch(job)
        .onConnection("queues_demo")
        .onQueue("queues_demo")
        .timeout(10)
        .retryAfter(30)
        .backoff(5)
    )
    return await slow, await quick
```

Call `await submit_twice()` in an async command using the [isolated SQL profile](/en/queues#queues-demo). Both messages refer to the same record. The demo handler writes the same content twice, so use the two returned IDs to tell the messages apart.

| Submission | Execution limit | Reservation from the start of each attempt | Wait after a retryable failure or timeout |
| --- | --- | --- | --- |
| `slow` | 180 s | 210 s | 240 s |
| `quick` | 10 s | 30 s | 5 s |

**The retry delay can exceed the reservation duration.** If `slow` fails, the worker releases the reservation and schedules the next attempt for 240 seconds after the failure. If the worker crashes without releasing it, another worker can reclaim the message 210 seconds after the original reservation, without waiting another 240 seconds.

The settings stay on each submission. A later `Queue.dispatch(job)` inherits the class defaults again. Awaiting the same `PendingDispatch` twice returns the same ID and submits only one message.

### Set defaults by job class

To try two policies with the same handler, save the following module as `app/jobs/report_jobs.py` alongside `QueuesDemoJob`. Call `await submit_reports()` from an async command with the [isolated SQL profile](/en/queues#queues-demo) and a worker consuming `queues_demo`.

```python
from uuid import uuid4
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.support.facades import Queue


class BatchReportJob(QueuesDemoJob):
    tries = 3
    timeout = 180.0
    retry_after = 210.0
    backoff = (240.0,)


class QuickReportJob(QueuesDemoJob):
    tries = 3
    timeout = 10.0
    retry_after = 30.0
    backoff = (5.0,)


async def submit_reports() -> None:
    for job_type in (BatchReportJob, QuickReportJob):
        await (
            Queue.dispatch(job_type(str(uuid4())))
            .onConnection("queues_demo")
            .onQueue("queues_demo")
        )
```

After a retryable failure or timeout, `BatchReportJob` becomes eligible again after 240 seconds and `QuickReportJob` after 5. Each allows up to two retries. If the worker crashes without releasing the job, the reservation expires 210 or 30 seconds **after the attempt started**. The driver can then reclaim it without adding `backoff`.

<a id="unique-jobs"></a>

## Prevent duplicate dispatches with unique jobs

If two requests ask for the same export, give that work a stable key. While a matching job is active, **the second dispatch returns the first job's UUID and preserves the original message**. The first dispatch determines the payload, delay, retry settings and when to release the key.

### Choose a key at dispatch time

Run this example from an async command with the [SQL demo profile](/en/queues#queues-demo). Keep the demo channel free of consumers during the check. Supply the key with `unique_id` or chain `.unique()`.

```python
from uuid import uuid4

from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.support.facades import Queue


async def submit_once() -> str:
    record_id = str(uuid4())
    key = f"export:{record_id}"

    first = await (
        Queue.dispatch(QueuesDemoJob(record_id), unique_id=key, backoff=240)
        .onConnection("queues_demo")
        .onQueue("queues_demo")
    )
    second = await (
        Queue.dispatch(QueuesDemoJob(record_id))
        .onConnection("queues_demo")
        .onQueue("queues_demo")
        .unique(key)
        .backoff(5)
    )
    assert second == first
    return first
```

Call `await submit_once()`. Only one message is queued. If it fails, the first retry waits **240 seconds**. The second call leaves that delay unchanged. The example generates one UUID to simulate a new record. In your application, reuse the record ID across all requests for the same work.

The key includes the **connection, queue, job class and typed identifier**. An identifier can be an integer, including `0`, or a UTF-8 string containing at least one non-whitespace character. `42` and `"42"` identify different jobs. If each tenant assigns its own report numbers, include the tenant in the key, for example `f"tenant:{tenant_id}:report:{report_id}"`.

### Set a policy on the class

To apply the same rule across producers, save this subclass in `app/jobs/unique_export_job.py`. It inherits the constructor and `handle()` from the previous example.

```python
from typing import ClassVar

from app.jobs.queues_demo_job import QueuesDemoJob


class UniqueExportJob(QueuesDemoJob):
    __slots__ = ()
    unique: ClassVar[bool] = True

    def uniqueId(self) -> str:
        return self.record_id
```

Now `await Queue.dispatch(UniqueExportJob(record_id))` applies the rule automatically. On a direct subclass of `BaseJob`, setting `unique = True` without overriding `uniqueId()` groups all instances of that class on the same connection and queue. The default method returns `None`. The [make:job template](#generator) already overrides it to return `record_id`.

### Choose when to accept the next dispatch

| Goal | Class or dispatch option | Fluent method |
| --- | --- | --- |
| Keep one job while it waits, runs or retries | `unique=True` | `.unique(key)` |
| Allow another job as soon as a worker reserves the first one | `unique_until_processing=True` | `.uniqueUntilProcessing(key)` |
| Bypass the class policy for an independent dispatch | `unique=False` | `.unique(enabled=False)` |

For example, `await Queue.dispatch(job, unique_id=42, unique_until_processing=True)` is equivalent to `await Queue.dispatch(job).uniqueUntilProcessing(42)`.

With `unique=True` and `unique_until_processing=False`, the key is released when the message is removed after success, explicit deletion, terminal failure or a queue clear. Delays, `release()` and lease expiry retain it. With `unique_until_processing=True`, the key is released at reservation, before `handle()` starts. The original job can overlap with its successor and its retries never reacquire the key.

With `database` or `redis`, producers share the key through the backend. With `sync`, only overlapping executions on the same driver instance can share an ID. Two sequential awaited calls both run. With `sync` and `unique_until_processing=True`, every call runs immediately, even when calls overlap. A worker's lease can expire and the same message can run again, so keep the effects of `handle()` idempotent.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def until_reserved(queue: IQueueManager, job: BaseJob, key: str):
    return await queue.dispatch(job).onConnection("queues_demo").uniqueUntilProcessing(key)
```

<a id="dispatch-from-a-controller"></a>

## Optional check: dispatch from the current CLI

An initialized controller may return the ID after awaiting dispatch; register its action in the project's existing routes. To run and verify this example without adding an HTTP route, save this complete native command as `app/console/commands/queues_demo_command.py`. Keep existing command discovery and console routes. It uses the current `Application`.

```python
"""Exercise dispatch and verification through the existing console lifecycle."""

from typing import ClassVar
from uuid import UUID, uuid4
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.console.args.argument import Argument
from orionis.console.base.command import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.queues.contracts.manager import IQueueManager


class QueuesDemoCommand(BaseCommand):
    """Submit or verify a local demonstration job."""

    signature: str = "queues:demo"
    description: str = "Submit or verify an isolated queue demonstration."
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="action", type_=str, choices=["dispatch", "sync", "verify"]),
        Argument(name_or_flags="--record-id", type_=str, default=None, dest="record_id"),
        Argument(name_or_flags="--delay", type_=float, default=0.0),
    ]

    async def handle(self, manager: IQueueManager, app: IApplication) -> int:
        """Dispatch once or inspect a result owned by this run.

        Parameters
        ----------
        manager : IQueueManager
            Native queue manager injected by the console.
        app : IApplication
            Existing application with its configured storage path.

        Returns
        -------
        int
            Zero on success, or one when verification finds no result.
        """
        action = self.getArgument("action")
        supplied = self.getArgument("record_id")
        if action == "verify" and supplied is None:
            self.error("verify requires --record-id", timestamp=False)
            return 1
        record_id = str(UUID(supplied)) if supplied else str(uuid4())
        path = app.path("storage") / "framework" / "queues-demo" / "results" / f"{record_id}.txt"
        if action == "verify":
            if not path.exists() or path.read_text(encoding="utf-8") != "done\n":
                self.error(f"No result: {record_id}", timestamp=False)
                return 1
            self.success(f"Result ready: {record_id}", timestamp=False)
            return 0
        connection = "sync" if action == "sync" else "queues_demo"
        pending = (
            manager.dispatch(QueuesDemoJob(record_id))
            .onConnection(connection)
            .onQueue("queues_demo")
            .delay(self.getArgument("delay"))
        )
        job_id = await pending
        if await pending != job_id:
            raise AssertionError("Repeated await must return the original job ID")
        self.info(f"record_id={record_id} job_id={job_id}", timestamp=False)
        return 0
```

Run each line from the project root. Copy the first command's `record_id` and replace `RECORD_UUID` with it. If no other worker consumes this channel, the first verification returns `1` because the result does not exist yet; after the worker it returns `0`. Each line starts an independent process.

```shell
uv run --no-sync orionis queues:demo dispatch
uv run --no-sync orionis queues:demo verify --record-id RECORD_UUID
uv run --no-sync orionis queue:work queues_demo --queue queues_demo --stop-when-empty --max-jobs 1
uv run --no-sync orionis queues:demo verify --record-id RECORD_UUID
```

A dispatch ID confirms acceptance by the driver, not completion of work. The job must remain importable in the new process. Retain or remove only the result file for the UUID you just created. Do not clear shared queues to restart this demonstration.

### Dispatch with an injected service

The command's `handle(manager: IQueueManager, app: IApplication)` receives both services from the container. Import the equivalent facade from `orionis.support.facades`: `Queue.dispatch(job)` returns the same configurable operation. The native provider registers the manager/serializer and pins the facade during boot. See [service and injection](/en/queues/manager-and-injection) for constructor injection.

<a id="pending-construction"></a>

## `PendingDispatch` reference

`Queue.dispatch(job, *, timeout=None, retry_after=None, backoff=None, unique=None, unique_id=None, unique_until_processing=None) -> PendingDispatch` is synchronous. It retains the instance and returns a configurable operation. Construction does not serialize the job, open a backend, or submit anything. An instance that does not extend `BaseJob` raises `QueueConfigurationError` immediately.

Normally use `dispatch()`. If you construct `PendingDispatch(submit, job, *, unique=None, unique_id=None, unique_until_processing=None)` directly, the async callback receives four positional arguments `(job, connection, queue, delay)` and returns the job ID. Explicit timing and uniqueness options are passed by keyword. For example, `.retryAfter(30).backoff(5)` also passes `retry_after=30.0` and `backoff=(5.0,)`. The callback must accept the keywords used.

<a id="pending-onconnection"></a>

### `onConnection(name: str) -> PendingDispatch`

Select a **configured connection**, rather than a driver directly. Returns the same object for chaining. When omitted, submission uses `queue.default`. Connection existence is checked during submission; syntactically invalid names are rejected when setting the option.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo")
```

<a id="pending-onqueue"></a>

### `onQueue(name: str) -> PendingDispatch`

Select a logical channel within the connection. No advance queue registration is required. When omitted, the selected connection's `queue` property applies.

Connection and queue names contain 1–128 characters, start with an ASCII letter or digit, and allow ASCII letters, digits, `.`, `_`, and `-` afterward. Names are neither trimmed nor lowercased. For example, `reports.high` is valid; `reports:high`, `../reports`, and `monthly reports` are not.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo").onQueue("queues_demo")
```

<a id="pending-delay"></a>

### `delay(seconds: float) -> PendingDispatch`

Set a finite, nonnegative delay relative to submission time. Accepts `int` or `float`, but not booleans. The initial value is `0.0`; subsequent calls replace it.

Try the complete command with `uv run --no-sync orionis queues:demo dispatch --delay 2`. For `database` and `redis` this controls when a message becomes available; it does not guarantee execution at that exact instant. `sync` rejects nonzero delays with `QueueDispatchError`. Zero means immediately available; only `sync` executes it during that submission.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo").delay(30)
```

<a id="pending-timing"></a>

### Per-submission execution and retry settings

The facade and [`IQueueManager.dispatch()`](/en/queues/manager-and-injection#manager-dispatch) accept the same keyword-only options. Each corresponding method returns the same `PendingDispatch` for chaining.

| Keyword | Method | Accepted values in seconds |
| --- | --- | --- |
| `timeout` | `.timeout(180)` | Positive finite execution limit. |
| `retry_after` | `.retryAfter(210)` | Positive finite reservation duration. |
| `backoff` | `.backoff(240)` | A finite nonnegative delay or a nonempty tuple or list of such delays. The operation copies the values into a tuple. |

Each setting is independent. An omitted keyword or `None` inherits the class setting, then the worker default for `timeout` and `backoff` or the connection default for `retry_after`. The last value for each option wins. For example, `Queue.dispatch(job, backoff=240).backoff([5, 15])` uses `(5.0, 15.0)` for that message.

Each supplied value is validated immediately. Booleans are invalid. The manager checks `timeout < retry_after` when you await the operation, once it knows both effective values. Invalid settings raise `QueueConfigurationError`.

```python
from orionis.queues import JobContext


async def defer_attempt(context: JobContext):
    await context.release(delay=60)
```

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo").timeout(10).retryAfter(90).backoff([5, 20])
```

<a id="pending-unique"></a>

### Per-dispatch uniqueness

- `.unique(identifier=None, *, enabled=True)` holds the key until the job is removed.
- `.uniqueUntilProcessing(identifier=None, *, enabled=True)` releases it at the first reservation.
- Both methods return the same `PendingDispatch`. The last method selects the mode. Omitting the identifier keeps the previous explicit key or uses `job.uniqueId()`. Passing `enabled=False` clears the explicit key and disables uniqueness for this dispatch.

In `Queue.dispatch()`, `unique_id` enables uniqueness and overrides `job.uniqueId()`. With `unique=True`, the class selects the release mode unless you also set `unique_until_processing`. Use `unique=True, unique_until_processing=False` to keep the key through completion even when the class releases it at reservation.

Combining `unique=False` with an explicit identifier or `unique_until_processing=True` raises `QueueConfigurationError`. Flags must be booleans. Identifiers reject booleans, floats, empty strings and whitespace-only strings. Explicit options are validated when set and the result of `uniqueId()` is checked when awaited.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob, key: str):
    return await queue.dispatch(job).onConnection("queues_demo").unique(key)
```

<a id="pending-__await__"></a>

### `__await__() -> Generator[object, None, str]`

Use `await pending`: the protocol calls the callback once and returns the `str` identifier. There is no terminal `send` method or automatic dispatch destructor.

The command above awaits the same object twice and checks that its ID is unchanged. This test checks concurrent waits and cancellation without accessing a backend. Save it as `tests/test_queue_pending.py`:

```python
# ruff: noqa: PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Verify deferred submission and serialization without business effects."""

from __future__ import annotations
import asyncio
from orionis.queues import BaseJob, PendingDispatch
from orionis.queues.exceptions import QueueDispatchError, QueuePayloadError
from orionis.queues.serializer import JobSerializer
from orionis.test import TestCase


class PayloadJob(BaseJob):
    """Keep postponed primitive annotations available to the serializer."""

    __slots__ = ("value",)
    value: int

    def __init__(self, value: int) -> None:
        """Store the supplied value for a round trip.

        Parameters
        ----------
        value : int
            Primitive value validated during encoding.

        Returns
        -------
        None
            Retain the declared field.
        """
        self.value = value

    async def handle(self) -> None:
        """Complete without external effects.

        Returns
        -------
        None
            Keep this serializer fixture inert.
        """


class TestQueuePending(TestCase):
    """Check one submission, cancellation ownership and strict restoration."""

    async def testOneShotAndCancellation(self) -> None:
        """Share one result and retain the initiating cancellation.

        Returns
        -------
        None
            Assert that repeated awaits never resubmit.
        """
        calls: list[tuple[str | None, str | None, float]] = []
        entered, finish = asyncio.Event(), asyncio.Event()

        async def submit(
            job: BaseJob, connection: str | None, queue: str | None, delay: float,
        ) -> str:
            """Wait for the test to authorize a controlled result.

            Parameters
            ----------
            job : BaseJob
                Inert job supplied by the pending dispatch.
            connection : str | None
                Selected connection name.
            queue : str | None
                Selected channel name.
            delay : float
                Initial availability delay.

            Returns
            -------
            str
                Stable identifier for this fake submission.
            """
            self.assertIsInstance(job, PayloadJob)
            calls.append((connection, queue, delay))
            entered.set()
            await finish.wait()
            return "controlled-id"

        pending = (
            PendingDispatch(submit, PayloadJob(7))
            .onConnection("queues_demo")
            .onQueue("queues_demo")
            .delay(2.0)
        )
        self.assertEqual(calls, [])
        initiator = asyncio.ensure_future(pending)
        await entered.wait()
        follower = asyncio.ensure_future(pending)
        await asyncio.sleep(0)
        follower.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await follower
        self.assertFalse(initiator.done())
        finish.set()
        self.assertEqual(await initiator, "controlled-id")
        self.assertEqual(await pending, "controlled-id")
        self.assertEqual(calls, [("queues_demo", "queues_demo", 2.0)])
        with self.assertRaises(QueueDispatchError):
            pending.delay(0.0)

        entered.clear()
        finish.clear()
        cancelled = PendingDispatch(submit, PayloadJob(8))
        owner = asyncio.ensure_future(cancelled)
        await entered.wait()
        owner.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await owner
        with self.assertRaises(asyncio.CancelledError):
            await cancelled
        self.assertEqual(len(calls), 2)

    async def testSerializer(self) -> None:
        """Restore postponed annotations and reject an incompatible value.

        Returns
        -------
        None
            Assert strict field types without dispatching a job.
        """
        serializer = JobSerializer()
        serializer.register(PayloadJob)
        identity, payload = serializer.encode(PayloadJob(7))
        restored = serializer.decode(identity, payload)
        self.assertIsInstance(restored, PayloadJob)
        self.assertEqual(restored.value, 7)
        invalid = PayloadJob(7)
        invalid.value = "7"
        with self.assertRaises(QueuePayloadError):
            serializer.encode(invalid)
```

```shell
uv run --no-sync orionis tests --start-dir tests/test_queue_pending.py --no-panel --verbosity 1
```

Repeated awaiters, including concurrent ones, share the result or error of one submission. Once the first `await` starts, changing any option raises `QueueDispatchError`. The operation stays immutable even if submission fails. Create another operation to submit another message.

The job is retained by reference until submission starts: do not mutate it while it is being submitted. Cancelling a later awaiter does not cancel the initial submission; cancelling the initiator leaves that operation cancelled without an automatic second push. If cancellation interrupts persistence, the producer may not know whether the backend accepted it; creating a new submission requires accounting for duplicates.

<a id="serializer"></a>

## Supported persistent state

`JobSerializer` stores explicit data and registered types, rather than arbitrary Python objects. Each producer and consumer needs the same importable class and field definitions.

### Supported fields and types

- Public fields declared through `__slots__` or public annotations, including inherited fields.
- `str`, `bytes`, `int`, finite `float`, `bool`, and `None`.
- Nested `list`, `tuple`, and `dict` containers of those values; dictionary keys must be `str`.
- Annotations using these types, their parameterized forms, and `|` unions, such as `list[int]` or `float | None`. Slot-only fields need no annotation, but their values remain subject to the same restrictions.

Annotations are checked strictly: `"42"` does not satisfy an `int` field. Unsupported objects include `datetime`, `UUID`, models, services, sets, subclasses of allowed containers, nonfinite numbers, and dictionaries with non-string keys. Convert such objects to identifiers or primitive data before dispatch.

Postponed annotations, including `from __future__ import annotations`, are resolved in the registered class module. `ClassVar` remains excluded and resolved persistent types retain strict validation. This evaluates trusted application declarations, not names supplied by a message. `Any` is unsupported; use concrete types such as `int | None`. The test above verifies postponed annotations and rejects a string in an `int` field.

Private fields, slots named `tries` / `timeout` / `retry_after` / `backoff`, and undeclared instance attributes are rejected. All persistent fields must exist during encoding. `ClassVar` stays outside the payload.

### Format, size, and discovery

State uses **MessagePack**, preserving tuples through a custom extension. The outer envelope uses **JSON**, representing its `bytes` field as base64. Neither format is pickle. Both encoded state and the complete envelope are limited to **1 MiB**; envelope metadata and base64 require headroom below that limit. Maximum state nesting depth is **32**.

SQL and Redis encode the envelope when pushing; the worker checks the outer limit on decode. A durable dispatch ID does not prove that the envelope passed this check. The depth of 32 includes the state mapping.

During startup, the provider discovers modules under `app_jobs` and registers their concrete job classes. The stable identity is `module:Class`, using `__qualname__` for the complete class name. A type defined inside a local function is rejected. Module imports must work in workers and should not execute business operations on import.

Submitting a job also registers its class in the producer. This does not register it in other processes or permit importing a module specified by external payload data: the consumer restores only identities already present in its registry. Moving or renaming classes, or changing fields while messages remain pending, requires preserving compatibility with the code that will consume them.

Store large documents in [Storage](/en/storage) and send a path or identifier. Support for `bytes` does not remove the envelope size limit.

## Serializer API

The native service binds `IJobSerializer` to a singleton `JobSerializer`. The manager normally uses it; its methods are available for integrations that inspect the format without changing its trust policy.

<a id="serializer-construction"></a>

### `JobSerializer()`

Creates reusable codecs and an empty registry. Does not automatically import application jobs or open connections.

```python
from orionis.queues.serializer import JobSerializer

serializer = JobSerializer()
print(type(serializer).__name__)
```

<a id="serializer-register"></a>

### `register(job_type: type[BaseJob]) -> None`

Registers a concrete class with `async handle()` and inspects its fields. Re-registering the same class is valid. Abstract classes, types defined in local functions, synchronous handlers, unsupported annotations, and identities occupied by another class raise `QueueConfigurationError`.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.queues.serializer import JobSerializer
from uuid import uuid4

serializer = JobSerializer()
serializer.register(QueuesDemoJob)
print(QueuesDemoJob.__name__)
```

<a id="serializer-encode"></a>

### `encode(job: BaseJob) -> tuple[str, bytes]`

Registers the type when necessary and returns `(identity, MessagePack_state)`. Checks every field and the size limit. Invalid state raises `QueuePayloadError`.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.queues.serializer import JobSerializer
from uuid import uuid4

serializer = JobSerializer()
serializer.register(QueuesDemoJob)
identity, payload = serializer.encode(QueuesDemoJob(str(uuid4())))
print(identity, len(payload))
```

<a id="serializer-decode"></a>

### `decode(identity: str, payload: bytes) -> BaseJob`

Restores a registered identity only. Requires exactly the expected fields, creates the object without running its constructor, and assigns restored state. An unknown identity raises `UnknownJobError`; corrupt, incompatible, or oversized data raises `QueuePayloadError`.

Serializer inspection neither submits nor executes the job:

The `testSerializer` case in `tests/test_queue_pending.py` registers, encodes and restores a job without executing it. A local `JobSerializer` isolates the registry; the application binds `IJobSerializer` to the singleton serializer used by its manager.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.queues.serializer import JobSerializer
from uuid import uuid4

serializer = JobSerializer()
serializer.register(QueuesDemoJob)
identity, payload = serializer.encode(QueuesDemoJob(str(uuid4())))
restored = serializer.decode(identity, payload)
print(restored.record_id)
```

<a id="serializer-encodeenvelope"></a>

### `encodeEnvelope(envelope: JobEnvelope) -> bytes`

Encodes the immutable envelope as JSON and checks the 1 MiB limit. Does not submit or reserve work.

```python
from orionis.queues.serializer import JobSerializer
from orionis.queues import JobEnvelope


def check_envelope(envelope: JobEnvelope):
    serializer = JobSerializer()
    wire = serializer.encodeEnvelope(envelope)
    return len(wire)
```

<a id="serializer-decodeenvelope"></a>

### `decodeEnvelope(payload: bytes) -> JobEnvelope`

Validates JSON bytes and envelope fields without resolving the job class. Unknown fields, malformed data, or an unsupported format version raise `QueuePayloadError`.

```python
from orionis.queues.serializer import JobSerializer
from orionis.queues import JobEnvelope


def check_envelope(envelope: JobEnvelope):
    serializer = JobSerializer()
    wire = serializer.encodeEnvelope(envelope)
    return serializer.decodeEnvelope(wire).id == envelope.id
```

<a id="job-envelope"></a>

## Dispatch envelope

The manager constructs `JobEnvelope` with keyword arguments. It is an immutable structure that forbids extra fields:

| Field | Type and default | Content |
| --- | --- | --- |
| `id` | `str`, required | Job UUID. |
| `job` | `str`, required | Registered `module:Class` identity. |
| `payload` | `bytes`, required | MessagePack state. |
| `connection` | `str`, required | Selected connection name. |
| `queue` | `str`, required | Logical channel name. |
| `max_tries` | `int`, required | Positive maximum attempt count. |
| `timeout` | `float \| None`, required | Execution duration; the manager always supplies a positive number. |
| `backoff` | `tuple[float, ...]`, required | Nonnegative delays; must not be empty. |
| `retry_after` | `float \| msgspec.UnsetType = msgspec.UNSET` | Reservation duration in seconds. Omitted from JSON when unset. |
| `retry_until` | `float \| None = None` | Finite absolute deadline. |
| `version` | `int = 1` | Internal envelope format version. |
| `unique_key` | `str \| msgspec.UnsetType = msgspec.UNSET` | SHA-256 digest of the scoped key. Only unique jobs include it. |
| `unique_until_processing` | `bool \| msgspec.UnsetType = msgspec.UNSET` | The manager sends `True` only when releasing the key at reservation. |

The `retry_after` field alone requires no extra table. Uniqueness uses an auxiliary table per SQL queue connection. If a job class used `retry_after` as instance data, rename that field and drain messages using the old format before deploying the updated class.

The constructor accepts `timeout=None` at the format level, but the worker rejects it when validating a reservation. Normal dispatch policy prevents this case. The envelope version describes its storage format, not a framework version you must pin in application code.

## Submission errors

Catch errors around `await Queue.dispatch(...)`: serialization and connection resolution happen when awaited, although some options are validated earlier.

| Error | Cause in this flow |
| --- | --- |
| `QueueConfigurationError` | Invalid job type, destination, annotations, or policy. |
| `QueuePayloadError` | Unsupported fields, values, depth, format, or size. |
| `UnknownJobError` | The consumer has not registered the persisted identity. |
| `QueueDispatchError` | Mutating a started operation or delaying the `sync` driver. |
| Backend error | Submission to storage could not complete. |

An exception from `handle()` is observed during dispatch only with `sync`. Persistent connections execute afterward in workers: use [failure and exception handling](/en/queues/failures-and-retries). Message acknowledgement and external effects do not form one automatic transaction; design work to tolerate repetition.

<a id="create-a-job-with-the-cli"></a>

<a id="generator"></a>

## Optional scaffolding: Create a job with the CLI

From your existing application root, use its current environment:

```shell
uv run --no-sync orionis make:job send_welcome
```


The syntax is `make:job name`. `name` is the only command-specific argument, required and typed `str`; `-h` / `--help` displays help. There is no overwrite or template-selection option.

The destination uses the application's `app_jobs` path, which defaults to `app/jobs`. The generator appends `Job` to the class and `_job` to the filename when the supplied name does not already end in `job`.

| Input | File under `app/jobs` | Class |
| --- | --- | --- |
| `send_welcome` | `send_welcome_job.py` | `SendWelcomeJob` |
| `send_welcome_job` | `send_welcome_job.py` | `SendWelcomeJob` |
| `emails/send_welcome` | `emails/send_welcome_job.py` | `SendWelcomeJob` |
| `SendWelcome` | `sendwelcome_job.py` | `SendWelcomeJob` |

Prefer `snake_case`: filenames become lowercase, but the generator does not insert underscores between words in CamelCase input. Directories also become lowercase. Both `/` and `\` separators are accepted, and a final extension is removed before generating `.py`. Every component must start with an ASCII letter and contain only letters, digits, or `_`. Absolute paths, empty components, `.`, and `..` are rejected.

Missing directories are created automatically. An existing file reports an error and keeps its contents: creation is exclusive, and there is no `--force`.

### Generated code

Running `uv run orionis make:job send_welcome` with Orionis generates `app/jobs/send_welcome_job.py`. Set `unique` to `True` to group submissions by `record_id`. If you omit the ID, all submissions without an ID share the same key for that class and queue.

```python
from typing import ClassVar
from orionis.logging.contracts.logger import ILogger
from orionis.queues import BaseJob

class SendWelcomeJob(BaseJob):
    """
    Log processing of the stored record identifier.

    Override timeout, retry_after and backoff per message with Queue.dispatch().
    Override retryUntil() to set an absolute retry deadline in Unix seconds.
    """

    __slots__ = ("record_id",)

    record_id: int | str | None

    # Set unique to True to coalesce pending and running jobs by uniqueId().
    unique: ClassVar[bool] = False

    # Set to True to allow a new dispatch once a worker reserves the job.
    unique_until_processing: ClassVar[bool] = False

    # Total attempts, including the first execution.
    tries: ClassVar[int] = 3

    # Execution limit in seconds per attempt.
    timeout: ClassVar[float] = 30.0

    # Reservation duration in seconds. Use None for the connection default
    # or set a value greater than timeout, such as 90.0.
    retry_after: ClassVar[float | None] = None

    # Seconds to wait after each failure before retrying.
    backoff: ClassVar[tuple[float, ...]] = (1.0, 5.0)

    def __init__(self, record_id: int | str | None = None) -> None:
        """
        Store the persistent record identifier.

        Parameters
        ----------
        record_id : int, str or None, optional
            Record identifier restored when the job is executed.
        """
        self.record_id = record_id

    def uniqueId(self) -> int | str | None:
        """
        Select the record used to identify duplicate submissions.

        Returns
        -------
        int, str or None
            A record identifier or None for one job per class and queue.
        """
        return self.record_id

    async def handle(self, logger: ILogger) -> None:
        """
        Log the record identifier through an injected application service.

        Parameters
        ----------
        logger : ILogger
            Application logger resolved for this job execution.
        """
        message = f"Queue job processed record {self.record_id}."
        logger.info(message)
```

The template logs the identifier. Implement the actual task, such as sending a welcome email, in `handle()`.
