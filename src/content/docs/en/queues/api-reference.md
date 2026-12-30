---
title: "Queue technical reference"
description: "Contracts, driver methods and public helpers for queue processing."
editUrl: true
lastUpdated: false
---

This reference complements the usage guides. Submit work through [the facade or `IQueueManager`](/en/queues/manager-and-injection); drivers provide the storage interface used by the worker.

Only `BaseJob`, `JobContext`, `JobEnvelope` and `PendingDispatch` are exported from `orionis.queues`. Import `Queue` from `orionis.support.facades`, and `ReservedJob` / `FailedJob` from their defining entity modules. Signatures on this page are reference declarations, not runnable application functions. For complete commands using these helpers and injected services, see [configuration](/en/queues/configuration#validate-settings-in-the-application) and [injection](/en/queues/manager-and-injection#facade).

<a id="contracts"></a>

## Contract map

| Contract | Implementation and reference |
| --- | --- |
| `IQueueManager` | `QueueManager`: [all its methods](/en/queues/manager-and-injection#manager-construction), including [`migrate()`](/en/queues/manager-and-injection#manager-migrate) to prepare SQL storage. |
| `IJob` | Each concrete `BaseJob` subclass implements [`handle()`](/en/queues/jobs-and-dispatch#job-handle) and can override [`uniqueId()`](/en/queues/jobs-and-dispatch#unique-jobs). |
| `IJobSerializer` | `JobSerializer`: [registration, state, and envelopes](/en/queues/jobs-and-dispatch#serializer). |
| `IQueueDriver` | `SyncQueueDriver`, `DatabaseQueueDriver`, `RedisQueueDriver`: the API on this page. |
| `IWorker` | `Worker`: [`run()`, `stop()`, and `execute()`](/en/queues/workers#worker-construction). |
| `IFailedJobRepository` | `DatabaseFailedJobRepository`: [recording, querying, and deletion](/en/queues/failures-and-retries#failed-repository). |

Contracts live under `orionis.queues.contracts`, in the `manager`, `job`, `serializer`, `driver`, `worker`, and `failed_repository` modules, respectively. Guide signatures describe the implementations. The manager contract annotates `worker()` with `IWorker`; its concrete implementation returns `Worker`. The repository has naming and annotation differences detailed [in its reference](/en/queues/failures-and-retries#failed-repository).

In a unit test, pass a job whose handler needs no injected arguments. Production dispatch goes through the manager.

```python
from orionis.queues import BaseJob


async def run_unit_test(job: BaseJob):
    await job.handle()
    return job.uniqueId()
```

Run this against the isolated SQL profile from the queue guide.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def run_demo(queue: IQueueManager, job: BaseJob):
    await queue.migrate()
    job_id = await queue.dispatch(job).onConnection("queues_demo").onQueue("queues_demo")
    worker = await queue.worker(connection="queues_demo", queues=("queues_demo",))
    processed = await worker.run(stop_when_empty=True, max_jobs=1)
    return job_id, processed
```

```python
from orionis.queues.worker import Worker
from orionis.queues.entities.reserved_job import ReservedJob


async def consume_one(worker: Worker, reserved: ReservedJob):
    try:
        await worker.execute(reserved, raise_errors=True)
    finally:
        worker.stop()
```


## Driver construction

```text
SyncQueueDriver(
    app: IApplication,
    serializer: IJobSerializer,
    connection: str,
    failed_resolver: FailedResolver,
    retry_after: float = 90.0,
) -> None

DatabaseQueueDriver(connection: IConnection, table: str = "jobs") -> None

RedisQueueDriver(
    config: RedisConfig | None = None,
    *,
    client: Redis | None = None,
) -> None
```

These are reference signatures, not construction statements to copy as calls. Import classes from `orionis.queues.drivers.sync`, `.database`, or `.redis`. `RedisConfig` is `orionis.foundation.config.queue.Redis`, and `Redis` is the `redis.asyncio.Redis` client. The manager constructs each driver for you from [configuration](/en/queues/configuration).

`SyncQueueDriver` requires the container, serializer, connection name, and an async failure resolver. Database requires a shared SQL connection with unique-constraint support; it validates the logical table name and creates its schema when needed. Redis accepts configuration or uses its defaults; when supplied with `client`, it does not own or close that client. An invalid logical table name raises `QueueConfigurationError`. Database without unique constraints and Redis with an invalid configuration type or namespace raise `QueueStorageError`; configuration entities may also raise `TypeError` or `ValueError`.

Durability and reservation behavior differ: see [`sync`](/en/queues/drivers-and-configuration#driver-sync), [Database](/en/queues/drivers-and-configuration#driver-database), and [Redis](/en/queues/drivers-and-configuration#driver-redis).

Provide a disposable ORM connection, a Redis test client and the failed-job repository. The test owns the external Redis client.

```python
from orionis.queues.drivers.database import DatabaseQueueDriver
from orionis.queues.drivers.redis import RedisQueueDriver
from orionis.queues.drivers.sync import SyncQueueDriver
from orionis.queues.serializer import JobSerializer


async def inspect_test_drivers(app, connection, client, failures):
    async def resolve_failures():
        return failures
    drivers = (
        DatabaseQueueDriver(connection, table="demo_jobs"),
        RedisQueueDriver(client=client),
        SyncQueueDriver(app, JobSerializer(), "sync", resolve_failures, retry_after=90),
    )
    try:
        return [type(driver).__name__ for driver in drivers]
    finally:
        for driver in drivers:
            await driver.close()
```

<a id="driver-push"></a>

## Store: push()

```text
async def push(self, envelope: JobEnvelope, delay: float = 0) -> str: ...
```

The `delay` default is `0.0` in Sync and `0` in the contract, Database, and Redis. Accepts finite, nonnegative seconds. Storing a new message returns its ID. Persistent backends initialize `attempts` to zero. The manager registers and validates the job before calling `push()`.

Sync awaits a single attempt and rejects nonzero delay with `QueueDispatchError`. Errors from `handle()` may propagate. Database and Redis serialize the envelope and store its availability. Redis translates client errors into `QueueStorageError`. Database may propagate SQL connection exceptions.

Use `await Queue.dispatch(job, unique_id=record_id)` to [prevent duplicate jobs](/en/queues/jobs-and-dispatch#unique-jobs). The manager computes `JobEnvelope.unique_key` as a SHA-256 hash of the connection, queue, class, and typed identifier. Reusing an [envelope](/en/queues/jobs-and-dispatch#job-envelope) UUID can cause a storage error.

Database and Redis check the key and enqueue the message atomically. If another job owns the key, `push()` returns that job's ID without replacing or rescheduling the message. Sync only prevents overlapping executions on the same driver instance when the key is held throughout execution.

Use a dedicated test connection and channel. Only acknowledge reservations after processing them successfully. Clearing the channel removes every pending job.

```python
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues import JobEnvelope


async def submit_envelope(driver: IQueueDriver, envelope: JobEnvelope):
    return await driver.push(envelope, delay=5)
```

<a id="driver-reserve"></a>

## Reserve: reserve()

```text
async def reserve(
    self, queues: tuple[str, ...], retry_after: float,
) -> ReservedJob | None: ...
```

Checks channels in priority order and returns a reservation for the first eligible message, or `None`. The positive `retry_after` argument supplies the default lease in seconds. An explicit `JobEnvelope.retry_after` overrides it for that job. Database uses a conditional update and Redis uses Lua scripts; a reservation includes a new token and increments `attempts`. Delayed messages and messages with an active reservation are ineligible. Sync always returns `None`.

With `unique_until_processing=True`, the first reservation releases the key immediately. Another job with the same key can enter the queue before `handle()` finishes.

Database rejects reservation inside an active transaction on the connection in the current context: it must publish the reservation immediately. It does not hold a SQL lock throughout `handle()`. There is no automatic lease renewal. The [reservation](/en/queues/workers#reserved-job) reference describes every field, and the [worker](/en/queues/workers) manages execution.

```python
from orionis.queues.contracts.driver import IQueueDriver


async def reserve_demo(driver: IQueueDriver):
    return await driver.reserve(("queues_demo",), retry_after=90)
```

<a id="driver-release"></a>

## Release: release()

```text
async def release(self, reserved: ReservedJob, delay: float = 0) -> bool: ...
```

Sync declares `delay=0.0`; the contract and persistent drivers use `delay=0`. Release keeps the message and attempt count, removes its reservation, and sets a new availability time. Returns `True` only while the token still owns an active reservation; an old token or expired lease returns `False`. Seconds must be finite and nonnegative. Sync raises `QueueDispatchError` because it cannot return a message to a persistent queue.

Full-lifecycle uniqueness survives release, lease expiry, and retries. If the first reservation released the key, retries do not reacquire it.

Inside a job, use [`JobContext.release()`](/en/queues/failures-and-retries#job-context-release), which also updates the attempt's state; calling the driver directly does not mark the context as finished.

```python
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues.entities.reserved_job import ReservedJob


async def defer_demo(driver: IQueueDriver, reserved: ReservedJob):
    return await driver.release(reserved, delay=30)
```

<a id="driver-delete"></a>

## Acknowledge: delete()

```text
async def delete(self, reserved: ReservedJob) -> bool: ...
```

Database and Redis delete only a message whose reservation remains active and matches the token. Deletion releases the unique key only if that message still owns it. Both drivers return `False` if another consumer recovered the job, it was deleted, or its lease expired. Sync returns `True`. This does not reverse an external effect already performed by `handle()`.

During normal execution, the worker automatically acknowledges a successful job. Inside `handle()`, use [`JobContext.delete()`](/en/queues/failures-and-retries#job-context-delete) to keep its state coordinated.

```python
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues.entities.reserved_job import ReservedJob


async def acknowledge(driver: IQueueDriver, reserved: ReservedJob):
    return await driver.delete(reserved)
```

<a id="driver-size"></a>

## Count: size()

```text
async def size(self, queue: str) -> int: ...
```

Counts every message in the channel, including delayed and reserved ones. Database creates its schema if needed and queries the table; Redis counts the payload hash. This is not a ready-message-only query, and its value is not guaranteed to remain stable while other processes work. Sync returns zero.

```python
from orionis.queues.contracts.driver import IQueueDriver


async def pending_count(driver: IQueueDriver):
    return await driver.size("queues_demo")
```

<a id="driver-clear"></a>

## Clear: clear()

```text
async def clear(self, queue: str) -> int: ...
```

Removes ready and delayed messages and **active reservations** from the channel, along with their unique keys. Returns the number of messages removed. Code already running may complete an external effect and then fail to acknowledge it. Failure records are preserved. Sync returns zero.

Channel names must be valid. Redis modification operations use scripts and translate storage failures; Database may propagate SQL errors. The [`queue:clear` command](/en/queues/workers#command-clear) exposes this operation through the console.

Use a dedicated test connection and channel. Only acknowledge reservations after processing them successfully. Clearing the channel removes every pending job.

```python
from orionis.queues.contracts.driver import IQueueDriver


async def clear_fixture(driver: IQueueDriver):
    return await driver.clear("queues_demo")
```

<a id="driver-close"></a>

## Close: close()

```text
async def close(self) -> None: ...
```

Sync requests a stop for its internal worker. Database resets its schema-ready flag while retaining the shared SQL connection. Redis closes its client only when the driver created it. None of these operations deletes messages during closure. Normally, the manager performs this operation at application shutdown.

```python
from orionis.queues.contracts.driver import IQueueDriver


async def close_owned_driver(driver: IQueueDriver):
    await driver.close()
```

<a id="eligible-clauses"></a>

## SQL eligibility predicates

```text
def eligible_clauses(queue: str, now: float) -> list[WhereClause]: ...
```

This function from `orionis.queues.drivers.database` builds filters for the channel, `available_at <= now`, and an absent or expired reservation. Returns ORM planning objects; it does not execute SQL, acquire a reservation, or validate arguments itself. It is a helper for the plan used by Database, rather than a filter to add to business tables.

```python
from orionis.queues.drivers.database import eligible_clauses
from orionis.queues.functions import current_time

conditions = eligible_clauses("queues_demo", current_time())
print(len(conditions))
```

## Schemas and entities

The public [`validate_table_name()`, `build_jobs_table()`, `build_unique_jobs_table()`, and `build_failed_jobs_table()` functions](/en/queues/drivers-and-configuration#schema-functions) expose validation and schemas used by the repositories. See that guide for their columns, indexes, and signatures.

Data contracts are [`JobEnvelope`](/en/queues/jobs-and-dispatch#job-envelope), [`ReservedJob`](/en/queues/workers#reserved-job), and [`FailedJob`](/en/queues/failures-and-retries#failed-job). Do not confuse a failure ID with its job ID or construct a reservation with an invented token.

```python
from orionis.queues.schema import (
    validate_table_name, build_jobs_table, build_unique_jobs_table, build_failed_jobs_table,
)

table = "demo_jobs"
validate_table_name(table)
schemas = (
    build_jobs_table(table),
    build_unique_jobs_table("demo_unique_jobs"),
    build_failed_jobs_table("demo_failed_jobs"),
)
print(len(schemas))
```

<a id="helper-validate-name"></a>

## Validate names

```text
def validate_name(value: str, label: str) -> str: ...
```

From `orionis.queues.functions`. Accepts an ASCII name of 1–128 characters, starting with a letter or digit and continuing with letters, digits, `_`, `.`, or `-`. Preserves case and does not trim spaces. `label` identifies the field in an error; invalid input raises `QueueConfigurationError`.

```python
from orionis.queues.functions import validate_name

channel = validate_name("reports", "queue")
print(channel)
```

<a id="helper-validate-seconds"></a>

## Validate seconds

```text
def validate_seconds(value: float, label: str, *, positive: bool = False) -> float: ...
```

Accepts finite `int` or `float` values, excludes `bool`, and returns `float`. Zero is allowed by default; `positive=True` requires a value greater than zero. Numeric strings are not accepted. Invalid values raise `QueueConfigurationError`.

```python
from orionis.queues.functions import validate_seconds

lease = validate_seconds(90, "retry_after", positive=True)
print(lease)
```

<a id="helper-current-time"></a>

## Get epoch time

```text
def current_time() -> float: ...
```

Uses the application's `DateTime.now().timestamp()` and returns epoch seconds. Used for availability, expiration, and retry policies; it is neither a monotonic clock nor a duration. Run it with framework services initialized.

```python
from orionis.queues.functions import current_time
from orionis.support.facades.datetime import DateTime

deadline = current_time() + 300
print(deadline - DateTime.now().timestamp())
```

<a id="queue-types"></a>

## Callback types

| Public type | Signature and purpose |
| --- | --- |
| `orionis.queues.types.DispatchCallback` | `Callable[[BaseJob, str \| None, str \| None, float], Awaitable[str]]` for `(job, connection, queue, delay)` without timing or uniqueness overrides. |
| `orionis.queues.types.TimedDispatchCallback` | Protocol for the same callback with `**timing: Unpack[DispatchTiming]`. [`PendingDispatch`](/en/queues/jobs-and-dispatch#pending-construction) passes only the options explicitly set on that submission. |
| `orionis.queues.types.DispatchTiming` | `TypedDict` with optional keys `timeout: float`, `retry_after: float`, `backoff: tuple[float, ...]`, `unique: bool`, `unique_id: str \| int`, and `unique_until_processing: bool`. |
| `orionis.queues.context.FailureCallback` | `Callable[[ReservedJob, Exception], Awaitable[bool]]`: records a failure and finishes a reservation. |
| `orionis.queues.worker.FailedResolver` | `Callable[[], Awaitable[IFailedJobRepository]]`: obtains the failure repository when needed. |

The manager and worker construct these callbacks during normal use. If you construct `PendingDispatch`, `JobContext`, or a driver manually, follow both the signature and the meaning of its result; a callback returning `True` without recording the failure and finishing the reservation breaks the worker contract.

<a id="exceptions"></a>

## Public exceptions

All are imported from `orionis.queues.exceptions` and derive from `QueueError`, which extends `RuntimeError`:

| Exception | When it matters |
| --- | --- |
| `QueueError` | Common base for subsystem-specific errors. |
| `QueueConfigurationError` | Invalid destination, names, durations, uniqueness options, or runtime configuration. |
| `QueuePayloadError` | Invalid state or envelope, unsupported type, or excessive size. |
| `UnknownJobError` | Unregistered identity; extends `QueuePayloadError`. |
| `QueueStorageError` | Storage operation errors wrapped by the driver. |
| `QueueLeaseError` | The context already finished or cannot complete a transition with a valid reservation. |
| `QueueDispatchError` | A pending operation already started, or an unsupported Sync operation. |
| `QueueRetryError` | Retry blocked by policy, an expired deadline, a missing failure record, or another active job with the same key. |

Not every external error becomes `QueueError`: SQL, validation, and job exceptions may also propagate. The [exception and retry flow](/en/queues/failures-and-retries) distinguishes these cases.

<a id="provider"></a>

## Native provider

```text
def register(self) -> None: ...
async def boot(self) -> None: ...
```

These methods on `orionis.queues.provider.QueueProvider` register `IQueueManager` and `IJobSerializer` as singletons. During `boot()`, it discovers jobs, registers manager closure with `Lifespan.SHUTDOWN`, and pins the facade. An invalid job module may prevent startup; it is not hidden to let the consumer import arbitrary code from a message.

In a test that owns a fresh application, run the provider before any consumer resolves the service. Skip this step during normal startup.

```python
from orionis.queues.provider import QueueProvider


async def install_for_test(app):
    provider = QueueProvider(app)
    provider.register()
    await provider.boot()
```


## Facade accessor

```text
@classmethod
def getFacadeAccessor(cls) -> type[IQueueManager]: ...
```

`Queue.getFacadeAccessor()` returns `IQueueManager`. This links the facade to the container; use service methods to submit work. Import `Queue` from `orionis.support.facades`.

Custom adapters must implement the entire `IQueueDriver` contract and preserve envelope encoding, fencing tokens, active-lease checks, expiry and attempt counts. They must also acquire unique keys atomically and release them according to the job's policy. The stock `QueueManager` recognizes only `sync`, `database` and `redis`; it has no `extend` registry. To replace manager behavior, bind an application implementation of `IQueueManager` through the project provider and implement all its abstract methods, including `migrate()` and `close()`. Merely adding a driver string or extra config field cannot register it.

```python
from orionis.support.facades import Queue
from orionis.queues.contracts.manager import IQueueManager

assert Queue.getFacadeAccessor() is IQueueManager
```
