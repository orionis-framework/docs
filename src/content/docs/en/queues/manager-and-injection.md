---
title: "Queue facade and injection"
description: "Complete queue manager API, Queue facade, dependency injection, and service lifecycle."
editUrl: true
lastUpdated: false
---

<a id="facade"></a>

## One service, two access patterns

Import the facade with `from orionis.support.facades import Queue`, or inject the contract with `from orionis.queues.contracts.manager import IQueueManager`.

`Queue` delegates to the `IQueueManager` singleton. The native provider registers it together with `IJobSerializer`, discovers job classes under the configured `app_jobs` path (normally `app/jobs`) during startup, and pins the facade before use. No additional provider is needed for normal use. Startup does not launch workers or open every connection: each driver and the failure repository are resolved when requested.

The examples run inside a controller, command, or another async component of a booted application. `dispatch()` constructs a pending operation; **submission happens when you `await` it**. See [the complete application example](/en/queues#queues-demo).

## Constructor and method injection

Request `IQueueManager` in a service constructor or in a method invoked by the container. With the [demo SQL profile](/en/queues#queues-demo) and the [`QueuesDemoJob` class](/en/queues/jobs-and-dispatch), pass that manager and the record UUID to this function to avoid duplicate submissions.

```python
from app.jobs.queues_demo_job import QueuesDemoJob
from orionis.queues.contracts.manager import IQueueManager


async def submit_demo(queue: IQueueManager, record_id: str) -> str:
    job = QueuesDemoJob(record_id)
    return await (
        queue.dispatch(job, unique_id=job.record_id)
        .onConnection("queues_demo")
        .onQueue("queues_demo")
    )
```

## Manager construction

```text
QueueManager(app: IApplication, serializer: IJobSerializer) -> None
```

The container supplies `orionis.queues.manager.QueueManager`. Its constructor validates the dictionary from `app.config("queue")` with the native `Queue` entity. Valid public extras survive normalization. The worker and drivers read their declared options. An invalid extra name or field type can raise `TypeError`, and an invalid option or combination can raise `ValueError`. Backend clients are resolved on first use.

For an isolated integration test, supply the application and services owned by the fixture. In a controller, use the injected service.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.queues.manager import QueueManager
from orionis.queues.serializer import JobSerializer


async def test_manager(app: IApplication):
    manager = QueueManager(app, JobSerializer())
    try:
        await manager.boot()
        driver = await manager.connection("queues_demo")
        return await driver.size("queues_demo")
    finally:
        await manager.close()
```

<a id="manager-boot"></a>

## Discover jobs: boot()

```text
async def boot(self) -> None: ...
```

Imports modules from the `app_jobs` application path, finds concrete `BaseJob` classes defined in those modules, and registers them with the serializer. The path must be a `Path`; an import failure becomes `QueueConfigurationError`. Classes must also satisfy the serializer's requirements. The producer registers a class during dispatch, but a separate consumer must discover or register it in its own process.

The provider calls this method automatically. Application code normally leaves discovery to that provider.

It does not reread configuration or start consumers. Avoid job modules with import-time side effects: discovery imports them during each process's startup.

Only manage the lifecycle of a manager owned by your test.

```python
from orionis.queues.contracts.manager import IQueueManager


async def prepare_manager(queue: IQueueManager):
    await queue.boot()
```

<a id="manager-dispatch"></a>

## Prepare and submit: dispatch()

```text
def dispatch(
    self,
    job: BaseJob,
    *,
    timeout: float | None = None,
    retry_after: float | None = None,
    backoff: float | tuple[float, ...] | list[float] | None = None,
    unique: bool | None = None,
    unique_id: str | int | None = None,
    unique_until_processing: bool | None = None,
) -> PendingDispatch: ...
```

Both `IQueueManager.dispatch()` and `Queue.dispatch()` accept a `BaseJob` **instance** and return a configurable operation without I/O. Passing a class or another object raises `QueueConfigurationError`. Awaiting the operation registers the class, serializes the job, submits the envelope and returns the job ID as a `str`.

Set [timing options](/en/queues/jobs-and-dispatch#pending-timing) by keyword or chain `.timeout()`, `.retryAfter()`, and `.backoff()`. A value on this submission overrides the class setting, which in turn overrides configuration. Omit a keyword or pass `None` to inherit that setting. See how to [submit the same instance with different timings](/en/queues/jobs-and-dispatch#per-job-timing).

You can configure [unique jobs](/en/queues/jobs-and-dispatch#unique-jobs) on the class or per dispatch.

| `dispatch()` option | Effect |
| --- | --- |
| `unique=True` | Enables uniqueness using `job.uniqueId()`. If it returns `None`, the key covers the whole class. |
| `unique_id="report-42"` | Enables uniqueness and overrides the identifier. Accepts nonblank UTF-8 strings or integers other than `bool`. `42` and `"42"` are distinct keys. |
| `unique_until_processing=True` | Enables uniqueness and releases the key on the first reservation. |
| `unique=False` | Bypasses the class policy for this dispatch. Combining it with an explicit identifier or `unique_until_processing=True` raises `QueueConfigurationError`. |

Omitting the release mode inherits the class setting. You can also chain `.unique(record_id)` to keep the key across retries or `.uniqueUntilProcessing(record_id)` to release it on the first reservation.

While the key is active for the same connection, queue, class, and identifier, `await` returns the first job's ID. A duplicate leaves the original payload, delay, and timing settings unchanged.

`onConnection()` selects a configured connection, `onQueue()` a logical channel, and `delay()` the seconds before availability. The `sync` driver rejects nonzero delay. Configuration, serialization, or storage errors occur while preparing or awaiting the operation, depending on the validation. With `sync`, an exception from `handle()` may also propagate; persistent drivers handle it later in the worker.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_report(queue: IQueueManager, job: BaseJob):
    pending = queue.dispatch(job).onConnection("queues_demo").onQueue("queues_demo")
    return await pending.delay(10).timeout(15).retryAfter(90).backoff([5, 15])
```

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_once(queue: IQueueManager, job: BaseJob, until_processing: bool):
    key = job.uniqueId()
    pending = queue.dispatch(job).onConnection("queues_demo")
    if until_processing:
        return await pending.uniqueUntilProcessing(key)
    return await pending.unique(key)
```

<a id="manager-connection"></a>

## Get a driver: connection()

```text
async def connection(self, name: str | None = None) -> IQueueDriver: ...
```

`None` selects `queue.default`; an empty string is invalid. Valid names contain 1–128 ASCII characters: they start with a letter or digit and continue with letters, digits, `_`, `.`, or `-`. An unknown connection raises `QueueConfigurationError`. Creation is protected by an async lock, and the manager reuses the driver. Resolving Redis constructs a client; it does not verify connectivity.

`size()` includes ready, delayed, and reserved messages; it does not count only those available for a worker to reserve now. `clear()` removes all these states and must be used according to [each driver's semantics](/en/queues/api-reference#driver-clear). There is no native `extend` method for registering additional drivers.

```python
from orionis.queues.contracts.manager import IQueueManager


async def count_reports(queue: IQueueManager):
    driver = await queue.connection("queues_demo")
    return await driver.size("queues_demo")
```

Use a dedicated test connection and channel. Only acknowledge reservations after processing them successfully. Clearing the channel removes every pending job.

```python
from orionis.queues.contracts.manager import IQueueManager


async def clear_test_channel(queue: IQueueManager):
    driver = await queue.connection("queues_demo")
    return await driver.clear("queues_demo")
```

<a id="manager-worker"></a>

## Create a worker: worker()

```text
async def worker(
    self,
    connection: str | None = None,
    queues: tuple[str, ...] | None = None,
    concurrency: int | None = None,
) -> Worker: ...
```

`IQueueManager` annotates its return as `IWorker`; the implementation returns `Worker`. `None` arguments use, respectively, the default connection, its configured channel, and `queue.worker.concurrency`. `queues` must be a nonempty tuple of valid names in priority order; `concurrency` must be a positive integer other than `bool`. `sync` does not support consuming workers.

Creating a worker does not run it. `run()` returns the number of processed reservations, including failed or released attempts; it does not certify business success. Invalid configuration may raise `QueueConfigurationError` or `WorkerOptions` validation errors. See [workers and their limits](/en/queues/workers).

```python
from orionis.queues.contracts.manager import IQueueManager


async def run_demo(queue: IQueueManager):
    worker = await queue.worker(connection="queues_demo", queues=("queues_demo",))
    return await worker.run(stop_when_empty=True, max_jobs=1)
```

<a id="manager-failed"></a>

## Get failures: failed()

```text
async def failed(self) -> IFailedJobRepository: ...
```

Resolves and retains the SQL repository defined by `queue.failed`. It may use a database connection different from the message store. It is also required when the primary backend is Redis or `sync`. Resolution does not turn a SQL failure into an in-memory record.

The failure record ID differs from the job ID. The [failure repository](/en/queues/failures-and-retries#failed-repository) documents query and deletion methods, their errors, and traceback data.

```python
from orionis.queues.contracts.manager import IQueueManager


async def failure_ids(queue: IQueueManager):
    repository = await queue.failed()
    return [row.id for row in await repository.all()]
```

<a id="manager-migrate"></a>

## Prepare SQL storage: migrate()

```text
async def migrate(self) -> None: ...
```

Creates missing tables for every queue connection using the `database` driver and the `queue.failed` repository, with their columns and indexes. It uses configured SQL connections, table names, and prefixes even when the default queue connection is `sync` or `redis`. For each jobs table it also creates `<table>_unique` (`jobs_unique` by default) if missing. It preserves existing tables and data without modifying incompatible older structures.

A custom implementation of `IQueueManager` must implement the asynchronous `migrate()` method. Application services may also call it on an injected `IQueueManager`.

The application must be booted. The method accepts no connection selection and returns `None`, without a count. It neither creates drivers, opens Redis clients, nor starts consumers. It requires enforced unique constraints and propagates Database or storage errors. The [`queue:migrate` command](/en/queues/drivers-and-configuration#command-migrate) runs the same preparation before workers start. Lazy creation on first use remains available.

```python
from orionis.queues.contracts.manager import IQueueManager


async def prepare_tables(queue: IQueueManager):
    await queue.migrate()
```

<a id="manager-retryfailed"></a>

## Requeue a failure: retryFailed()

```text
async def retryFailed(self, failed_id: str) -> str: ...
```

Finds the record, decodes the envelope, and checks `retry_until`. It requeues the job on the original connection and queue with the same ID and uniqueness policy. The backend resets the attempts. After successful submission, the manager deletes the failure record and returns the job ID.

If another job owns the unique key, `retryFailed()` raises `QueueRetryError` and retains the failure record. A missing record or expired deadline also raises this exception. Invalid payload data or a backend error may also prevent a retry.

Submission and failure deletion do not form a shared transaction. If submission succeeds and deletion fails, the job may already be queued while the record remains visible. Keep business operations repeatable and inspect the state before manually retrying again.

```python
from orionis.queues.contracts.manager import IQueueManager


async def retry_one(queue: IQueueManager, failed_id: str):
    return await queue.retryFailed(failed_id)
```

<a id="manager-close"></a>

## Release resources: close()

```text
async def close(self) -> None: ...
```

Waits for admitted initialization, detaches cached drivers and the failure repository, then attempts **every** owned cleanup. Redis clients are closed only when owned; shared SQL services remain managed by the application. Cancellation takes precedence among cleanup failures; otherwise the first error is raised after all resources are attempted and secondary errors are reported centrally. Caller cancellation waits for owned cleanup to finish. A resource cannot close its own manager while initializing; this raises `QueueConfigurationError`.

The provider registers `close()` for application shutdown. **Do not call it after each request**. It also does not automatically stop and wait for every worker it created: request their stop and await their tasks before closing services still used by `handle()`.

Closing does not stop and drain workers, delete messages, or permanently disable the manager. Stop consumers and await their running tasks first; a later resolution can create a fresh driver. Application commands need no manual `boot()`, `close()` or second `Application`.

Only manage the lifecycle of a manager owned by your test.

```python
from orionis.queues.contracts.manager import IQueueManager


async def shutdown_fixture(queue: IQueueManager):
    await queue.close()
```

## Optional check: inspect queue services

Complete [the existing-application demo](/en/queues#queues-demo), then save `app/console/commands/queues_inspect_demo_command.py` below. The command uses action injection for `IQueueManager`; its monitor demonstrates constructor injection. It validates the reserved SQL file and routing before opening the demo connection. Console discovery uses the existing `app_commands` path.

```python
"""Inspect the queue demo through the existing application command runner."""

from pathlib import Path

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.foundation.contracts.application import IApplication
from orionis.queues.contracts.manager import IQueueManager
from orionis.support.facades import Queue

class QueuesDemoMonitor:
    """Inspect the demo channel through a constructor-injected manager."""

    def __init__(self, queue: IQueueManager) -> None:
        """Retain the application queue service.

        Parameters
        ----------
        queue : IQueueManager
            Shared queue manager resolved by the container.

        Returns
        -------
        None
            Retain the service for channel inspection.
        """
        self.queue = queue

    async def count(self) -> int:
        """Count ready, delayed and reserved demo messages.

        Returns
        -------
        int
            Number of messages stored in the demo channel.
        """
        driver = await self.queue.connection("queues_demo")
        return await driver.size("queues_demo")

class QueuesInspectDemoCommand(BaseCommand):
    """Inspect the reserved demo namespace using application injection."""

    signature: str = "queues:inspect-demo"
    description: str = "Inspect the isolated queues demo channel."
    timestamps: bool = False

    async def handle(
        self, app: IApplication, queue: IQueueManager, monitor: QueuesDemoMonitor,
        databases: IConnectionManager,
    ) -> int:
        """Check routing and inspect the demo with the existing runtime.

        Parameters
        ----------
        app : IApplication
            Current application supplying queue and database settings.
        queue : IQueueManager
            Shared queue manager injected into this command action.
        monitor : QueuesDemoMonitor
            Service constructed with the same manager.
        databases : IConnectionManager
            Application SQL service containing the provider's dedicated connection.

        Returns
        -------
        int
            Zero after inspecting the demo namespace.
        """
        options = app.config("queue.connections.queues_demo")
        expected = {
            "driver": "database", "connection": "queues_demo_db",
            "table": "queues_demo_jobs", "queue": "queues_demo",
        }
        if not isinstance(options, dict) or any(
            options.get(key) != value for key, value in expected.items()
        ):
            raise RuntimeError("Configure the isolated queues demo first.")
        database = databases.configFor("queues_demo_db")
        target = app.path("storage") / "framework" / "queues-demo" / "queue.sqlite"
        if (
            not isinstance(database, dict)
            or database.get("driver") != "sqlite"
            or database.get("url") != "sqlite:///" + str(database.get("database", ""))
            or Path(database.get("database", "")).resolve() != target.resolve()
            or database.get("prefix", "") != ""
        ):
            raise RuntimeError("Use the demo's dedicated SQLite file.")
        assert queue is monitor.queue
        assert queue is await Queue.resolve()
        assert await queue.connection("queues_demo") is await Queue.connection("queues_demo")
        self.info(f"Demo messages: {await monitor.count()}")
        return 0
```

```shell
uv run orionis queues:inspect-demo
```

The count includes ready, delayed and reserved messages; it may change as producers and consumers run. This command creates the demo jobs table lazily if absent, without querying failures or clearing messages. The provider owns startup and shutdown. A controller route and a job's `handle()` can request the same runtime-visible contract. Job constructors only receive serializable state; restoration does not run `__init__`.
