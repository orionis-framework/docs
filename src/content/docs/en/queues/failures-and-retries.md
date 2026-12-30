---
title: "Retries, exceptions and failed jobs"
description: "Understand attempts, backoff and deadlines, use JobContext transitions, inspect durable failures, and retry or forget one recorded event."
editUrl: true
lastUpdated: false
---

A failed attempt and a terminal failed job are different states. A retryable exception can release the same job for another reservation. A terminal failure is recorded before the worker attempts to delete its current reservation.

[Workers](/en/queues/workers) explain consumption, leases, timeout, and graceful shutdown. This page covers the decisions made after execution and the APIs for inspecting their evidence.

## Attempts and retry policy

Dispatch stores these settings in the envelope:

| Setting | Meaning |
| --- | --- |
| `max_tries` | Total reservation budget, including the first attempt. Comes from the job's `tries` or worker defaults at dispatch. |
| `backoff` | Nonempty tuple of nonnegative seconds between retryable failed attempts. A single delay or list supplied at dispatch becomes a tuple and takes precedence over the class and worker settings. |
| `timeout` | Cooperative execution limit. Must be positive, finite, and below the effective `retry_after`. |
| `retry_after` | Optional lease duration in seconds. The driver uses the connection default if neither the dispatch nor the class sets it. |
| `retry_until` | Optional absolute epoch deadline returned by `retryUntil()`. It is not a relative delay. |

`tries=3` permits an initial attempt and up to two automatic retries. `JobContext.attempts` counts reservations, including reservations recovered after a crash; it is not necessarily the number of completed calls to `handle`.

With `backoff=(1.0, 5.0)`, attempt 1's retry waits one second, attempt 2's retry waits five, and any later eligible retry reuses five. The index is `min(attempts - 1, len(backoff) - 1)`.

`delay` postpones initial availability. `backoff` determines the wait after a retryable failure. `retry_after` starts when the driver reserves the job and determines when another worker can recover an abandoned attempt. See [two retry schedules on one queue](/en/queues/jobs-and-dispatch#per-job-timing).

By default, a [unique job](/en/queues/jobs-and-dispatch#unique-jobs) keeps its key across automatic retries, delays from `JobContext.release()`, and expired reservation recovery. During a 240-second `backoff`, another submission with the same key returns the original ID and leaves the delay intact. The driver releases the key when it deletes the job, including after a terminal failure. If deletion fails, recording the failure alone does not free the key.

With `unique_until_processing=True`, the first reservation releases the key before `handle()`. Automatic retries of the same job do not reacquire it.

### What the worker retries automatically

After an ordinary exception and while the context is unfinished, the worker releases the reservation only if:

1. `raise_errors` is `False`.
2. The envelope was successfully decoded.
3. `attempts < max_tries`.
4. The exception is not `QueuePayloadError`, `QueueConfigurationError`, or `QueueRetryError`, including their subclasses.
5. If a deadline exists, `current_time + selected_backoff < retry_until`.

Otherwise it attempts terminal failure recording. `UnknownJobError` is a `QueuePayloadError`, so an unregistered job is not treated as a temporary business outage.

Before invoking `handle`, the worker also rejects a reservation whose attempts already exceed the budget or whose deadline is reached. A recovered/explicitly released claim can therefore be recorded with an attempt count above `max_tries` without running the handler again.

A timeout becomes `TimeoutError` and can be retried under those same rules. A failed acknowledgement can also lead to another attempt even if the handler already completed business work.

### Declare a bounded retry policy

The complete `QueuesDemoJob` in [writing and dispatching jobs](/en/queues/jobs-and-dispatch) declares `tries=3`, `timeout=10.0` and `backoff=(1.0, 5.0)`. The common prerequisite sets `retry_after=90.0`, above that timeout. Keep other jobs' defaults when running this example.

For an additional deadline, implement `retryUntil() -> float | None` and return an absolute epoch instant calculated before submission; retain it as a job field if the handler needs it. The envelope stores it. A later manual retry does not recalculate the deadline or open another window.

The complete test [below](#isolated-transitions) uses two attempts and zero backoff to verify retry without waiting or causing external effects.

```python
from orionis.queues import BaseJob


def inspect_deadline(job: BaseJob):
    deadline = job.retryUntil()
    return deadline if deadline is not None else "unlimited"
```

<a id="job-context"></a>
<a id="job-context-construction"></a>

## JobContext: inspect and complete the current reservation

Orionis binds a new `JobContext` inside each job's isolated DI scope. Receive it as an annotated `handle` argument, as in the complete test below. Do not serialize it in the job constructor or reuse it outside that execution.

Its advanced constructor is:

```text
JobContext(
    driver: IQueueDriver,
    reserved: ReservedJob,
    connection: str,
    fail: FailureCallback,
) -> None

FailureCallback = Callable[[ReservedJob, Exception], Awaitable[bool]]
```

All four arguments are required. The worker supplies the driver, real fenced claim, logical connection, and callback that records terminal failures. Construction sets `finished=False` and `failure=None`; it does not acquire a reservation.

Use a test reservation and an isolated driver. The callback records failures in memory.

```python
from orionis.queues import JobContext
from orionis.queues.entities.reserved_job import ReservedJob


async def test_failure(driver, reserved: ReservedJob):
    events = []
    async def record_failure(job, error):
        events.append((job.id, str(error)))
        return True
    context = JobContext(driver, reserved, "queues_demo", record_failure)
    await context.fail(ValueError("Invalid report id"))
    return context.finished, events
```

### Read-only properties

<a id="job-context-id"></a>
<a id="job-context-attempts"></a>
<a id="job-context-queue"></a>
<a id="job-context-connection"></a>
<a id="job-context-finished"></a>
<a id="job-context-failure"></a>

| Property | Type | Meaning |
| --- | --- | --- |
| `id` | `str` | Original dispatch identifier. |
| `attempts` | `int` | One-based reservation count for this execution. |
| `queue` | `str` | Logical channel of the reservation. |
| `connection` | `str` | Logical queue connection selected by the worker. |
| `finished` | `bool` | Whether an explicit lifecycle operation completed. Initially `False`. |
| `failure` | `Exception \| None` | The exception passed to a completed explicit `fail`. Initially `None`. |

The `TransitionJob` test receives `JobContext` through DI. An application may also add `ILogger` to `handle()` and log `context.id`, `attempts`, `connection` and `queue`; this operational data is not serialized job state.

<a id="job-context-release"></a>

### release: explicitly schedule another reservation

```text
async release(delay: float = 0.0) -> None
```

`delay` is optional nonnegative finite seconds; booleans, negative values, NaN, and infinity raise `QueueConfigurationError`. It calls the driver's release operation on the current claim. On success, `finished` becomes `True` and automatic acknowledgement is skipped.

A repeated transition or a driver returning `False` for lost/expired ownership raises `QueueLeaseError`. Backend exceptions can propagate; an unsuccessful operation does not mark the context finished.

This is an explicit release, not automatic exception backoff. It uses the delay you pass and does not check the retry budget/deadline itself. The next reservation performs those checks. Return from `handle` immediately after releasing:

In `TransitionJob`, mode `release` releases the first reservation with zero delay and returns; the next completes normally.

Use a durable connection; `sync` does not support release for later execution.

```python
from orionis.queues import JobContext


async def retry_later(context: JobContext):
    await context.release(delay=30)
    return context.finished
```

<a id="job-context-delete"></a>

### delete: acknowledge an intentionally completed or skipped job

```text
async delete() -> None
```

Takes no arguments. Deletes the currently owned reservation and sets `finished=True`. A repeated transition or rejected ownership raises `QueueLeaseError`; storage exceptions propagate.

Normal `handle` completion already calls this automatically. Use it explicitly when you deliberately acknowledge a branch and return:

Fixture mode `delete` acknowledges the reservation and returns immediately. An existence check in a business service does not replace an atomic distributed lock.

A successful business write still precedes automatic acknowledgement.

```python
from orionis.queues import JobContext


async def skip_duplicate(context: JobContext):
    await context.delete()
    return context.finished
```

<a id="job-context-fail"></a>

### fail: record a terminal application decision

```text
async fail(exception: Exception) -> None
```

`exception` is required. The worker callback records it before attempting to delete the reservation. On success, `failure` contains that same exception and `finished=True`. No automatic retry follows a completed explicit failure.

A repeated transition or a callback returning `False` raises `QueueLeaseError`. Missing failure storage, repository resolution, SQL errors, or deletion errors can propagate. If recording succeeds but deletion fails, a failure event can exist while the queue job remains.

Mode `fail` catches a `ValueError`, passes it to `context.fail(error)` and returns. The test inspects only its own temporary repository.

There is no `failed()` job hook in `IJob`, `BaseJob`, or the worker pipeline. Implement an explicit decision in `handle` with `context.fail` or inspect the failed-job repository; do not rely on a callback from another framework.

After a successful `release`, `delete`, or `fail`, stop executing that handler branch. The framework does not interrupt Python control flow for you. A later exception is observed, but a finished context keeps its completed transition; it does not get an additional automatic retry.

```python
from orionis.queues import JobContext


async def reject_invalid(context: JobContext):
    await context.fail(ValueError("Invalid export identifier"))
    return context.finished
```

<a id="job-handle-exceptions"></a>

## Catch an exception inside handle

Catch an error when the job can make an explicit lifecycle decision:

The complete fixture below catches `ValueError` from `int("invalid")` and preserves its traceback by passing it to `context.fail(error)`. Mode `error` lets the exception reach the worker and verifies automatic retry.

The caught `ValueError` retains its traceback when passed to `context.fail(error)`. The following `return` ends that branch. Errors outside the caught block still reach the worker for its retry policy.

Catching and suppressing an exception without `fail` or `release` makes the handler appear successful, unless another exception occurs. Normal completion then triggers automatic acknowledgement. To retain the worker's error handling from an `except` block, use a bare `raise` to propagate the original exception.

## Terminal failure sequence and storage problems

```mermaid
flowchart TD
    accTitle: Job processing lifecycle
    A["Exception with unfinished JobContext"] --> B{"Automatic retry eligible?"}
    B -->|"Yes"| C["Release current claim with selected backoff"]
    B -->|"No"| D{"Reservation has not expired?"}
    D -->|"No"| E["Keep unacknowledged; no new failure record"]
    D -->|"Yes"| F["Resolve failed-job repository"]
    F --> G["Record original payload and exception"]
    G --> H["Delete current fenced reservation"]
    C --> I["Another reservation checks attempts and deadline"]
    H --> J["Terminal transition completed"]
```

The worker checks reservation expiry before terminal recording; native deletion then checks ownership/fencing. Recording and queue deletion are separate operations, possibly in different stores. A competing reclaim or backend failure between them can leave the durable failure record and a queue job at the same time.

The normal worker offers failures to release, resolve failure storage, record, or delete to the exception runtime. If no capture receipt is returned, it attempts fallback logging. When it cannot finish safely, it retains an unacknowledged claim where possible for lease recovery. That recovery can repeat a job whose business effect already happened. Use business idempotency or reconciliation; queue acknowledgement is not an exactly-once transaction with an external system.

The `sync` driver calls `execute(..., raise_errors=True)`: it attempts one immediate execution, bypasses automatic retries, and propagates its original error. It may still need SQL failure storage for terminal recording. See [execution modes](/en/queues/execution-modes).

### Central failure observation

Each job attempt runs in an isolated `queue` operation with its job ID as correlation ID. Execution, reservation, retry recovery, terminal recording, and cancellation-release failures are offered to the [exception handler](/en/exceptions); recovered failures retain their original exception. A completed terminal recording also emits a result event with outcome `failed` and acknowledgement metadata. Reporting is distinct from the failed-job SQL repository and does not replace retry, fencing, or idempotency rules.

If failure storage or release itself fails, that recovery error is observed separately while `raise_errors=True` preserves the original job error. Cancellation is still propagated after the worker attempts to release an unfinished reservation, including under repeated cancellation.

<a id="isolated-transitions"></a>

## Verify transitions with owned storage

Save the complete module as `tests/test_queue_transitions.py` in the existing application. The native runner starts its current bootstrap and injects `IApplication`; it does not create another application or replace its services/configuration. This fixture constructs a dedicated `Worker`, driver and repository on an SQL file that only it owns. This is a deliberate low-level test: `queue:work` instead uses the global repository configured by `queue.failed`.

Only this temporary table is listed and cleaned. It verifies explicit release, delete, two attempts after an exception, explicit failure with traceback, event ID versus job ID, replay with reset attempts, delayed availability, expired deadlines, and release after cancelling `execute`. The fixture replay sequence (`push` followed by `forget`) illustrates the real order, but does not replace a `Queue.retryFailed` test against production configuration.

```python
# ruff: noqa: PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Verify real queue transitions using SQL storage owned by each case."""

import asyncio
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar
from uuid import uuid4
from orionis.database.connection import Connection
from orionis.foundation.contracts.application import IApplication
from orionis.queues import BaseJob, JobContext, JobEnvelope
from orionis.queues.drivers.database import DatabaseQueueDriver
from orionis.queues.failed.repository import DatabaseFailedJobRepository
from orionis.queues.serializer import JobSerializer
from orionis.queues.worker import Worker, WorkerOptions
from orionis.test import TestCase


class TransitionJob(BaseJob):
    """Select an explicit transition or a controlled application error."""

    __slots__ = ("mode",)
    mode: str
    entered: ClassVar[asyncio.Event | None] = None

    def __init__(self, mode: str) -> None:
        """Store primitive input for the selected transition.

        Parameters
        ----------
        mode : str
            Transition selected by the owning test.

        Returns
        -------
        None
            Retain the operation in serializable state.
        """
        self.mode = mode

    async def handle(self, context: JobContext) -> None:
        """Complete the selected transition and return immediately.

        Parameters
        ----------
        context : JobContext
            Current reservation injected by the real worker.

        Returns
        -------
        None
            Finish normally after an explicit transition or recovery.

        Raises
        ------
        ValueError
            If the test selects an automatic retry.
        """
        if self.mode == "release" and context.attempts == 1:
            await context.release(delay=0.0)
            return
        if self.mode == "delete":
            await context.delete()
            return
        if self.mode == "fail":
            try:
                int("invalid")
            except ValueError as error:
                await context.fail(error)
                return
        if self.mode == "error":
            message = "Controlled retry demonstration"
            raise ValueError(message)
        if self.mode == "wait":
            if self.entered is not None:
                self.entered.set()
            await asyncio.sleep(30.0)


class TestQueueTransitions(TestCase):
    """Exercise a real worker without modifying application queue settings."""

    async def testTransitions(self, app: IApplication) -> None:  # noqa: PLR0915
        """Verify release, delete, retry, failure replay and cancellation.

        Parameters
        ----------
        app : IApplication
            Existing application used for scopes and method injection.

        Returns
        -------
        None
            Assert transitions against a temporary SQLite database.
        """
        with TemporaryDirectory(prefix="orionis-queue-case-") as directory:
            connection = Connection(
                "queue_case",
                {
                    "driver": "sqlite",
                    "database": str(Path(directory) / "queue.sqlite"),
                    "prefix": "",
                    "journal_mode": "WAL",
                    "busy_timeout": 5000,
                },
            )
            driver = DatabaseQueueDriver(connection, "case_jobs")
            failed = DatabaseFailedJobRepository(connection, "case_failed_jobs")
            serializer = JobSerializer()
            serializer.register(TransitionJob)
            worker = Worker(
                app,
                driver,
                serializer,
                WorkerOptions(
                    "queue_case",
                    queues=("case",),
                    retry_after=90.0,
                    sleep=0.0,
                ),
                failed,
            )
            try:
                for mode, expected_attempts in (
                    ("release", 2),
                    ("delete", 1),
                    ("error", 2),
                    ("fail", 1),
                ):
                    identity, payload = serializer.encode(TransitionJob(mode))
                    envelope = JobEnvelope(
                        id=str(uuid4()),
                        job=identity,
                        payload=payload,
                        connection="queue_case",
                        queue="case",
                        max_tries=2,
                        timeout=10.0,
                        backoff=(0.0,),
                    )
                    await driver.push(envelope)
                    self.assertEqual(
                        await worker.run(stop_when_empty=True, max_jobs=2),
                        expected_attempts,
                    )
                    self.assertEqual(await driver.size("case"), 0)
                    if mode in ("error", "fail"):
                        events = await failed.all()
                        self.assertEqual(len(events), 1)
                        event = events[0]
                        self.assertEqual(event.job_id, envelope.id)
                        self.assertNotEqual(event.id, event.job_id)
                        self.assertEqual(event.attempts, expected_attempts)
                        self.assertIn("ValueError", event.traceback)
                        self.assertIsNotNone(await failed.find(event.id))
                        restored = serializer.decodeEnvelope(event.payload)
                        self.assertEqual(await driver.push(restored), envelope.id)
                        self.assertTrue(await failed.forget(event.id))
                        replay = await driver.reserve(("case",), 90.0)
                        self.assertIsNotNone(replay)
                        self.assertEqual(replay.attempts, 1)
                        self.assertTrue(await driver.delete(replay))
                identity, payload = serializer.encode(TransitionJob("complete"))
                delayed = JobEnvelope(
                    id=str(uuid4()),
                    job=identity,
                    payload=payload,
                    connection="queue_case",
                    queue="case",
                    max_tries=2,
                    timeout=10.0,
                    backoff=(0.0,),
                )
                await driver.push(delayed, delay=1.0)
                self.assertEqual(await worker.run(stop_when_empty=True), 0)
                self.assertEqual(await driver.size("case"), 1)
                await asyncio.sleep(1.05)
                self.assertEqual(await worker.run(stop_when_empty=True), 1)
                expired = JobEnvelope(
                    id=str(uuid4()),
                    job=identity,
                    payload=payload,
                    connection="queue_case",
                    queue="case",
                    max_tries=2,
                    timeout=10.0,
                    backoff=(0.0,),
                    retry_until=time.time() - 1.0,
                )
                await driver.push(expired)
                self.assertEqual(await worker.run(stop_when_empty=True), 1)
                events = await failed.all()
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0].job_id, expired.id)
                self.assertIn("QueueRetryError", events[0].exception_type)
                self.assertTrue(await failed.forget(events[0].id))
                identity, payload = serializer.encode(TransitionJob("wait"))
                await driver.push(
                    JobEnvelope(
                        id=str(uuid4()),
                        job=identity,
                        payload=payload,
                        connection="queue_case",
                        queue="case",
                        max_tries=2,
                        timeout=10.0,
                        backoff=(0.0,),
                    ),
                )
                reserved = await driver.reserve(("case",), 90.0)
                self.assertIsNotNone(reserved)
                TransitionJob.entered = asyncio.Event()
                attempt = asyncio.create_task(worker.execute(reserved))
                try:
                    await asyncio.wait_for(TransitionJob.entered.wait(), 5.0)
                finally:
                    attempt.cancel()
                    with self.assertRaises(asyncio.CancelledError):
                        await attempt
                recovered = await driver.reserve(("case",), 90.0)
                self.assertIsNotNone(recovered)
                self.assertEqual(recovered.attempts, 2)
                self.assertTrue(await driver.delete(recovered))
            finally:
                TransitionJob.entered = None
                await driver.close()
                await failed.close()
                await connection.disconnect()
```

```shell
uv run --no-sync orionis tests --start-dir tests/test_queue_transitions.py --no-panel --verbosity 1
```

<a id="command-failed"></a>

## queue:failed: list failure events

`uv run --no-sync orionis queue:failed` is a global inspection reference and may show events unrelated to the demonstration. The isolated fixture does not require it.

There are no positional arguments or queue-specific options; `-h`/`--help` is available. It lists every stored event chronologically, printing:

```text
FAILURE_ID | job=JOB_ID | CONNECTION/QUEUE | attempts=N | EXCEPTION_TYPE: MESSAGE
```

The command does not print payload bytes or the stored traceback. An empty repository prints `No failed jobs.`. It returns `0` on success or `1` for a caught `QueueError`; unrelated SQL/infrastructure exceptions are not converted by that catch.

The first ID is a **failure event ID**, distinct from `job=...`. Use that failure ID with `queue:retry` or `queue:forget`.

<a id="command-retry"></a>

## queue:retry: requeue one recorded event

`uv run --no-sync orionis queue:retry FAILURE_ID` is limited here to an owned failure ID verified by job ID and routing.

`id` is a required positional `str`. Replace `FAILURE_ID` with one listed by `queue:failed`. There is no `all` special argument, `--all` flag, or connection override.

It calls `retryFailed(failed_id: str) -> str` on the manager:

1. Find the failure; a missing record raises `QueueRetryError`.
2. Decode the original envelope and reject an expired original deadline.
3. Try to push it onto its original connection and logical queue, with no added dispatch delay.
4. Forget that failure event **after** successful push.
5. Return the preserved job ID; backend attempt state starts over from its initial push state.

A manual retry of a unique job uses the key and release mode stored in the original message. If another job holds the key, `await Queue.retryFailed(failed_id)` raises `QueueRetryError` and `queue:retry` returns `1`. The active job continues and the failure record remains available. Once the key is free, you can retry with the same failure ID if the original deadline has not passed.

The envelope keeps its job data, ID, max tries, timeout, backoff, deadline, and any explicit `retry_after`. Editing current defaults does not replace these values. A corrupt payload, unknown configured connection, expired deadline, or failed push leaves the failure record available.

The command prints `Job JOB_ID queued for retry.` and returns `0`; a caught `QueueError` returns `1`. It does not run a persistent job immediately: a worker must consume it. An original `sync` connection is the exception because its `push` executes immediately.

Push and forgetting are not one cross-store transaction. If push succeeds and forgetting raises, the job can already be queued while the command reports failure. Inspect the queue and record before retrying the administrative action blindly.

The complete test uses these operations on its own temporary SQL repository; it never iterates or deletes events from the application's shared repository.

```python
from orionis.queues.contracts.manager import IQueueManager


async def retry_one(queue: IQueueManager, failed_id: str):
    failures = await queue.failed()
    if await failures.find(failed_id) is None:
        return None
    return await queue.retryFailed(failed_id)
```

<a id="command-forget"></a>

## queue:forget: remove one failure record

`uv run --no-sync orionis queue:forget FAILURE_ID` removes only one verified owned event; do not delete complete listings.

`id` is a required positional `str`. This removes the failed-job evidence only; it does not run the job or clear a durable queue.

A deletion prints `Failed job deleted.` and returns `0`. A missing record prints `Failed job not found.` and returns `1`. Caught `QueueError` instances also return `1`. There is no confirmation prompt, batch deletion, or `--force` option.

For clearing ready, delayed, and reserved jobs instead, see [queue:clear](/en/queues/workers#command-clear).

<a id="failed-repository"></a>

## Failed-job repository API

`await manager.failed()` returns the shared `IFailedJobRepository`, backed natively by `DatabaseFailedJobRepository`. Failure storage uses a framework database connection even for Redis or sync queue connections. Its configuration is separate from the durable jobs' storage.

### Construction

<a id="failed-repository-construction"></a>

```text
DatabaseFailedJobRepository(
    connection: IConnection,
    table: str = "failed_jobs",
) -> None
```

`connection` is required; `table` defaults to `"failed_jobs"`. It is a logical table name, with the database connection's prefix applied by the DB layer. Invalid SQL identifiers raise `QueueConfigurationError`.

Construction defines the schema without creating a table. The first `record`, `all`, `find`, or `forget` ensures the table exists. SQL permissions and connection failures can therefore surface when an inspection command first uses it. Schema creation is lazy and protected per repository; use shared framework connection lifecycle rather than opening one manually per call.

Pass a dedicated test connection that supports unique constraints.

```python
from orionis.queues.failed.repository import DatabaseFailedJobRepository


async def count_test_failures(connection):
    repository = DatabaseFailedJobRepository(connection, table="demo_failed_jobs")
    try:
        return len(await repository.all())
    finally:
        await repository.close()
```

<a id="failed-repository-record"></a>

### record: persist one reservation's failure

```text
async record(
    reserved: ReservedJob,
    connection: str,
    exception: BaseException,
) -> FailedJob
```

All arguments are required. Retains the original encoded envelope, queue routing, attempt count, qualified exception type, message, formatted traceback, and failure timestamp.

The failure ID is deterministic for the queue connection, job ID, and reservation token. Recording the same claim again returns its existing event instead of overwriting its original diagnostics. Another reservation token produces a different event, even for the same job.

This method alone **does not validate the lease, delete the job, or call a job hook**. The worker coordinates those steps. Use it directly only when implementing such an operational integration:

The complete test uses these operations on its own temporary SQL repository; it never iterates or deletes events from the application's shared repository.

SQL errors propagate unless the existing deterministic failure event can be retrieved after an insertion conflict. A newly created exception that was never raised has formatted type/message information, not an execution stack it never acquired.

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository
from orionis.queues.entities.reserved_job import ReservedJob


async def save_failure(repository: IFailedJobRepository, reserved: ReservedJob, error: Exception):
    event = await repository.record(reserved, "queues_demo", error)
    return event.id
```

<a id="failed-repository-all"></a>

### all: read every event

```text
async all() -> tuple[FailedJob, ...]
```

No arguments. Returns an immutable tuple ordered by `failed_at` and then `id`. An empty repository returns `()`. There are no built-in pagination or filtering arguments on this method.

The complete test uses these operations on its own temporary SQL repository; it never iterates or deletes events from the application's shared repository.

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository


async def list_failures(repository: IFailedJobRepository):
    return [event.id for event in await repository.all()]
```

<a id="failed-repository-find"></a>

### find: retrieve one event

```text
async find(failed_id: str) -> FailedJob | None
```

Returns the matching event or `None`. The identifier is the failure ID, not the job ID. It does not decode or execute the stored job.

The complete test uses these operations on its own temporary SQL repository; it never iterates or deletes events from the application's shared repository.

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository


async def find_failure(repository: IFailedJobRepository, failed_id: str):
    event = await repository.find(failed_id)
    return event.exception_type if event else None
```

<a id="failed-repository-forget"></a>

### forget: delete one event

```text
async forget(failed_id: str) -> bool
```

Returns `True` only when one matching row was removed, otherwise `False`. It does not alter ready/reserved queue storage or perform a retry.

The complete test uses these operations on its own temporary SQL repository; it never iterates or deletes events from the application's shared repository.

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository


async def forget_resolved(repository: IFailedJobRepository, failed_id: str):
    return await repository.forget(failed_id)
```

<a id="failed-repository-close"></a>

### close: reset repository readiness

```text
async close() -> None
```

No arguments. The native implementation resets its schema-readiness marker. It **does not disconnect the shared DB connection**, delete rows, or permanently disable the repository. A later operation ensures schema readiness again.

Application shutdown normally coordinates this through the manager. The test closes only the resources it creates:

The complete test uses these operations on its own temporary SQL repository; it never iterates or deletes events from the application's shared repository.

Both the contract and SQL repository accept `await repo.find(failed_id=failure.id)` and `await repo.forget(failed_id=failure.id)`. Use the failure record ID, either by name or position. The SQL implementation also accepts `failure_id` as an alias. Supplying both names or passing a non-string raises `TypeError`. The `record` method takes a `BaseException` and `JobContext.fail` takes an `Exception`. See the [API reference](/en/queues/api-reference).

```python
from orionis.queues.contracts.failed_repository import IFailedJobRepository


async def close_test_repository(repository: IFailedJobRepository):
    await repository.close()
```

<a id="failed-job"></a>

## FailedJob fields and sensitive evidence

This frozen, keyword-only `msgspec.Struct` has ten required fields:

```text
FailedJob(
    *,
    id: str,
    job_id: str,
    connection: str,
    queue: str,
    payload: bytes,
    exception_type: str,
    exception_message: str,
    traceback: str,
    failed_at: float,
    attempts: int,
)
```

| Field | Meaning |
| --- | --- |
| `id` | Stable identifier for this failure event/claim token. |
| `job_id` | Original dispatch identifier, preserved by manual retry. |
| `connection` | Logical queue connection on which this failure occurred. |
| `queue` | Logical channel. |
| `payload` | Original envelope bytes, including serialized job state and retry policy. |
| `exception_type` | Module-qualified exception class name in the native repository. |
| `exception_message` | `str(exception)`, stored without automatic redaction. |
| `traceback` | Formatted exception and available traceback, stored without automatic redaction. |
| `failed_at` | Wall-clock epoch seconds. |
| `attempts` | Reservation count associated with the recorded event. |

Payloads, messages, and tracebacks can contain business data or secrets. The repository does not sanitize them automatically or provide a failure notification hook. Limit access to inspection endpoints and apply your application's retention policy; forgetting an event removes its recovery evidence.

There is no automatic pruning command in this API. The worker offers ordinary exceptions to the exception runtime; `orionis.queues.worker` provides fallback logging when capture returns no receipt. Inspect the configured exception handler and available logs as well as durable records when failure storage itself is unavailable.

This fixture tests display fields only. Use a real serialized payload when testing retries.

```python
from orionis.queues.entities.failed_job import FailedJob

failure = FailedJob(
    id="failure-42",
    job_id="export-42",
    connection="queues_demo",
    queue="queues_demo",
    payload=b"{}",
    exception_type="ValueError",
    exception_message="Invalid report id",
    traceback="",
    failed_at=1_750_000_000.0,
    attempts=2,
)
assert failure.id != failure.job_id
```
