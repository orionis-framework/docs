---
title: "Job execution modes"
description: "Immediate execution, persistent queues, continuous workers, and bounded job processing."
editUrl: true
lastUpdated: false
---

Choose the execution mode from the queue connections the application already has. The literal `queues_demo` examples are the [optional isolated SQL check](/en/queues#queues-demo), not a replacement for its default. To reproduce those commands exactly, use its owned job/profile; otherwise select the existing connection and compatible job policy. The `sync` driver also requires `timeout < retry_after` and uses the job's reservation duration when specified.

## Choose where work executes

The API is async for every driver. This does not mean every submission uses another process: the backend determines when `handle()` executes.

| Mode | What the producer awaits when submitting a new job | What executes the job |
| --- | --- | --- |
| `sync` | The complete attempt execution. | The submitting process and event loop. |
| `database` | Persistent insertion of the message. | A worker consuming the same table and channel. |
| `redis` | Writing the message to Redis. | A worker consuming the same namespace and channel. |

For [unique jobs](/en/queues/jobs-and-dispatch#unique-jobs), a duplicate dispatch returns the ID of the job holding the key without waiting for it to finish. `database` and `redis` coordinate submissions across processes that share the same queue.

With `sync`, the key only covers concurrent calls to the same driver instance. Two consecutive calls with `await` run the job twice. Setting `unique_until_processing=True` skips deduplication because execution starts immediately.

Database durability depends on the configured database; an in-memory SQLite database does not survive its process. Redis depends on its persistence and recovery configuration. See [drivers and persistence](/en/queues/drivers-and-configuration).

## Execute immediately with sync

Select the existing sync connection explicitly:

```shell
uv run --no-sync orionis queues:demo sync
```

The driver serializes state, prepares a one-attempt reservation, and invokes `Worker.execute(raise_errors=True)`: the scope, `handle()` injection, and timeout apply. Successful completion returns the ID; an execution exception is recorded as a failure when possible and propagates to the producer. It does not use the normal automatic retry budget or keep a pending queue, and rejects nonzero `delay()` or `JobContext.release()`.

Use it when the operation must finish before continuing, while retaining a job's structure. It does not shorten a request that awaits that work or create a separate worker.

## Submit now and process later

With `database` or `redis`, producer and consumer must share configuration, channel, and importable job classes. For example:

```shell
uv run --no-sync orionis queues:demo dispatch
```

Successful submission returns the ID before `handle()` executes. Delay only establishes when the message becomes reservable; it does not guarantee its exact execution time. Without a worker, the message remains pending.

```mermaid
sequenceDiagram
    accTitle: Persistent submission and independent execution
    participant P as Producer
    participant Q as Database or Redis
    participant W as Worker
    participant J as Job.handle
    P->>Q: await dispatch and store envelope
    Q-->>P: Job ID
    W->>Q: Reserve available message
    Q-->>W: Payload, attempt, token, and expiry
    W->>J: New scope and service injection
    J-->>W: Complete or raise an exception
    W->>Q: Delete, release, or handle failure
```

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_later(queue: IQueueManager, job: BaseJob):
    return await queue.dispatch(job).onConnection("queues_demo").delay(30)
```

## Continuous CLI worker

From the project root, in another process:

```shell
uv run --no-sync orionis queue:work queues_demo --queue queues_demo --concurrency 2
```


The command remains active waiting for messages. Concurrency is a number of async consumers within the process; it does not create that many processes or turn blocking Python operations into parallel CPU work. The [worker manual](/en/queues/workers#command-work) explains all arguments, signals, and defaults.

## Bounded CLI processing

To process available messages and exit when none are ready:

```shell
uv run --no-sync orionis queue:work queues_demo --queue queues_demo --stop-when-empty
```


To limit the number of processed reservations:

```shell
uv run --no-sync orionis queue:work queues_demo --queue queues_demo --max-jobs 100 --stop-when-empty
```

`--stop-when-empty` can exit while messages remain delayed or reserved by another consumer. `--max-jobs` counts reserved attempts, not unique jobs or successes. A successful command exit does not prove every business operation succeeded: inspect [terminal failures](/en/queues/failures-and-retries).

## Control a worker from an async component

Save this complete command as `app/console/commands/queues_drain_demo_command.py`. The CLI starts the application and injects its manager; the connection and resources retain their existing lifecycle.

```python
"""Consume the demonstration channel using the native application manager."""

from orionis.console.base.command import BaseCommand
from orionis.queues.contracts.manager import IQueueManager


class QueuesDrainDemoCommand(BaseCommand):
    """Drain ready demonstration attempts through a bounded worker."""

    signature: str = "queues:drain-demo"
    description: str = "Consume up to ten ready demonstration reservations."

    async def handle(self, manager: IQueueManager) -> int:
        """Create and await a worker without taking over application shutdown.

        Parameters
        ----------
        manager : IQueueManager
            Native queue manager injected by the command runtime.

        Returns
        -------
        int
            Zero after a clean bounded run.
        """
        worker = await manager.worker(
            "queues_demo", queues=("queues_demo",), concurrency=1,
        )
        processed = await worker.run(stop_when_empty=True, max_jobs=10)
        self.info(f"Processed {processed} attempt(s).", timestamp=False)
        return 0
```

```shell
uv run --no-sync orionis queues:drain-demo
```

`worker()` creates the runtime and `run()` executes it. A component running `run()` continuously must supervise its task, call synchronous `worker.stop()` when appropriate, and await the task before shutdown. Native CLI signals already coordinate that stop; see [workers](/en/queues/workers#worker-stop). Stopping lets active attempts complete and does not undo effects.

`Worker.execute(reserved)` requires a real driver claim: it neither reserves nor starts a loop. The [isolated transition test](/en/queues/failures-and-retries#isolated-transitions) shows a complete call with its own reservation and cleanup.

Use the same driver that reserved the job.

```python
from orionis.queues.worker import Worker
from orionis.queues.contracts.driver import IQueueDriver
from orionis.queues.entities.reserved_job import ReservedJob


async def process_reserved(worker: Worker, driver: IQueueDriver, reserved: ReservedJob, ready: bool):
    if not ready:
        return await driver.release(reserved, delay=10)
    await worker.execute(reserved, raise_errors=True)
    return True
```

```python
from orionis.queues.worker import Worker


def request_shutdown(worker: Worker):
    worker.stop()
```

## Response tasks and scheduling

A [task after responding](/en/queues/background-tasks/response-tasks) executes within the application process and does not by itself represent a persistent message. It can submit a job to Database or Redis, but submission must still complete and a worker must be active.

The [task scheduler](/en/console/task-scheduling) determines when to invoke a command or callback. If it submits jobs, their consumers remain independent: scheduling submission does not automatically start `queue:work`.

Calling `job.handle()` directly also bypasses queue serialization, reservations, policies, scopes, and failure handling. Use `await Queue.dispatch(job)` with the appropriate backend for those facilities.
