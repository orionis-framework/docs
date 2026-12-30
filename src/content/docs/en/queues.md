---
title: "Queues and jobs"
description: "Define and dispatch jobs, prevent duplicates and configure timing per dispatch. Try persistent queues and workers with a SQLite example."
editUrl: true
lastUpdated: false
---

A **job** declares a task and the data needed to execute it. A **persistent queue** stores its message until a **worker** reserves it and runs its asynchronous `handle()` method. For example, a request can submit a report and receive identifiers before the report has been generated.

Use your existing application's job, queue selection and worker policy. The job and action below submit one report through that configuration. Keep the current `.env`, keys, dependency version, models, routes and database. A separate SQLite profile and CLI/test modules appear later only as an optional reproducible check.

You can prevent two requests from queuing the same task. With `await Queue.dispatch(job, unique_id="report:42")`, repeated submissions of the same class to the same connection and queue return the original UUID while the key is held. See [unique jobs](/en/queues/jobs-and-dispatch#unique-jobs) to choose a key and when to release it.

You can [dispatch the same instance twice to one queue](/en/queues/jobs-and-dispatch#per-job-timing) with different timings. `timeout` limits each attempt, `backoff` sets the wait after a failure, and `retry_after` determines when another worker can reclaim an abandoned reservation. You can also set all three on the job class.

## Choose the mechanism

| Mechanism | Execution time | Persistence and use |
| --- | --- | --- |
| Queue using `sync` | During the producer's own `await`. | Retains no pending work for another process; the producer waits for the attempt. |
| Queue using `database` or `redis` | When a worker reserves an available message. | Stores messages in the selected backend; requires consumers, configuration and idempotence. |
| `BackgroundTask` / `BackgroundTasks` | After the response's send step if the adapter reaches its hook, or when explicitly awaited. | Current-process callbacks, without durable storage or automatic retries. |
| Scheduler | When a scheduled command is due. | Can dispatch jobs; does not consume a queue by itself. |

`database` is a driver, while a queue connection selects a configured backend and a channel identifies the work it consumes. The optional isolated check later uses `queues_demo` for its queue connection/channel and `queues_demo_db` for its own SQL connection; these names are not required by the main application flow.

<a id="queues-demo"></a>

## Work inside the current application

Run commands from the root containing `pyproject.toml` and `bootstrap/app.py`. Add modules to the paths your application already uses: normally `app/jobs`, `app/console/commands`, `app/providers` and its registered API file. If a class, signature, file, route or connection name already belongs to your application, choose another and update its references; preserve the original.

The main action honors `queue.default`. With `sync`, the producer waits for the job attempt; with a durable backend it waits for submission and the configured worker processes the message. The job uses the application's `local` Storage disk: keep its current root and select an existing suitable disk in the job if your project uses another name.

```mermaid
flowchart TD
    accTitle: Queue producer, storage and consumer
    Producer["Application command or request"] --> Pending["Await PendingDispatch"]
    Pending --> Driver{"Selected driver"}
    Driver --> Sync["sync: attempt in the producer"]
    Driver --> Store["database / redis: persisted message"]
    Store --> Worker["Worker: token and expiring reservation"]
    Worker --> Handle["Scope and handle injection"]
    Sync --> Handle
    Handle --> Effect["Business effect and reservation transition"]
```

<a id="2-generate-and-complete-a-job"></a>

## Declare the application job

Add the complete job below under the application's `app_jobs` path, normally `app/jobs/docs_export_job.py`. If an export job already owns this operation, integrate the behavior into that job rather than replacing it. This example uses an available `DocsExportJob` class:

```python title="app/jobs/docs_export_job.py"
"""Write an owned export artifact through an injected storage service."""

from typing import ClassVar
from uuid import UUID

from orionis.queues import BaseJob
from orionis.storage.contracts import IStorageManager


class DocsExportJob(BaseJob):
    """Describe one repeatable export using only its persistent identifier."""

    __slots__ = ("export_id",)
    export_id: str
    tries: ClassVar[int] = 3
    timeout: ClassVar[float] = 30.0
    backoff: ClassVar[tuple[float, ...]] = (1.0, 5.0)

    def __init__(self, export_id: str) -> None:
        """Store the synthetic export identifier without resolving services.

        Parameters
        ----------
        export_id : str
            Canonical 32-character UUID hex string generated by the producer.

        Returns
        -------
        None
            Retain the state that another process can restore.
        """
        self.export_id = export_id

    async def handle(self, storage: IStorageManager) -> None:
        """Validate the restored identifier and write its deterministic artifact.

        Parameters
        ----------
        storage : IStorageManager
            Existing application service injected for this job attempt.

        Returns
        -------
        None
            Retain the same bytes when the same export is attempted again.

        Raises
        ------
        ValueError
            If the restored identifier is not canonical UUID hex.
        RuntimeError
            If the owned path already contains unexpected data.
        """
        if UUID(self.export_id).hex != self.export_id:
            message = "The export identifier must be canonical UUID hex"
            raise ValueError(message)
        target = storage.disk("local").file(f"docs/queues/{self.export_id}.txt")
        payload = f"Export {self.export_id}\n".encode()
        if await target.exists() and await target.read() != payload:
            message = "Refusing to replace unrelated export content"
            raise RuntimeError(message)
        await target.write(payload, visibility="private")
```


The job stores only `export_id`. Storage is injected into `handle()` inside each attempt's scope; it is not stored in the payload. The consumer restores state **without calling `__init__`**, so the handler validates the restored identifier before constructing a path. The producer's UUID does not come from a client-supplied file path.

Repeating the same job writes the same bytes to its owned file. That operation is repeatable but provides neither a distributed transaction nor a guarantee of a single external effect. Apply permissions and idempotence for business data; the content check is not a lock between `read()` and `write()`. Do not rename or remove the class while messages depend on its importable identity.

<a id="3-submit-from-a-controller"></a>

## Request an export from an application action

To request the job from the application, save `app/http/controllers/queue_export_controller.py`:

```python
"""Submit a fixed kind of export from an existing application's API action."""

from uuid import uuid4

from app.jobs.docs_export_job import DocsExportJob
from orionis.http import JSONResponse
from orionis.queues.contracts.manager import IQueueManager


class QueueExportController:
    """Submit an export through the application's configured queue."""

    async def store(self, queue: IQueueManager) -> JSONResponse:
        """Generate an export identifier and await the configured queue.

        Parameters
        ----------
        queue : IQueueManager
            Native singleton injected into the current HTTP action.

        Returns
        -------
        JSONResponse
            HTTP 202 with identifiers after the selected driver responds.
        """
        export_id = uuid4().hex
        job_id = await queue.dispatch(DocsExportJob(export_id))
        return JSONResponse({"job_id": job_id, "export_id": export_id}, status_code=202)
```


Add the route to the API file your bootstrap already registers, retaining other routes:

```python
from app.http.controllers.queue_export_controller import QueueExportController
from orionis.support.facades import Route


Route.post("/api/demo/queues/exports", [QueueExportController, "store"])
```


Use your current server and origin for an optional HTTP check; adapt the illustrative localhost URL below. The request must satisfy your application's existing authentication and middleware; add its usual headers or credentials. The example request is:

```shell
curl -X POST http://127.0.0.1:8000/api/demo/queues/exports
```

The response is HTTP **202** with `job_id` and `export_id`, after the configured driver responds. A durable backend confirms submission; `sync` has already awaited the attempt. The receipt alone does not establish the business result. Each POST generates a new UUID. If multiple requests should share the same job, use a [stable identifier](/en/queues/jobs-and-dispatch#unique-jobs) for that operation. Before exposing a real operation, integrate your application's [authorization](/en/authentication/authorization), validation and usage limits. Use `curl.exe` if PowerShell defines `curl` as an alias.

## Scope and next steps

The `sync` driver does not separate producer and consumer: it executes one attempt during dispatch without retaining retries. Database and Redis allow recovery of expired reservations but provide neither automatic lease renewal nor a single-execution guarantee. Keep timeout below `retry_after` and make handlers repeatable. An exception, timeout or connection loss can occur after an external effect.

[Response tasks](/en/queues/background-tasks) live in the HTTP process and retain no work for another worker. [Scheduled tasks](/en/console/task-scheduling) can dispatch jobs but do not replace persistent consumers.

<a id="1-select-persistence"></a>

## Optional check: 1. Select persistence

Use this separate profile only if you want to reproduce the SQL/worker checks without touching an existing queue. If your application already has a suitable durable connection and consumer, use those instead and skip this profile. Reserve every name/path below for this check; no default connection or existing queue is replaced.



### Add a dedicated SQL connection

Save this complete module as `app/providers/queues_documentation_provider.py`:

```python
"""Add a dedicated SQL target without replacing application connections."""

from orionis.container.providers import ServiceProvider
from orionis.database.contracts import IConnectionManager
from orionis.foundation.config.database import SQLite


class QueuesDocumentationProvider(ServiceProvider):
    """Register the reserved SQL connection used by queue examples."""

    async def boot(self) -> None:
        """Add one lazy SQLite connection through the current application.

        Returns
        -------
        None
            Register the dedicated connection without running migrations.

        Raises
        ------
        RuntimeError
            If the reserved name already belongs to another connection.
        """
        manager = await self.app.make(IConnectionManager)
        if manager.hasConnection("queues_demo_db"):
            raise RuntimeError("Choose an unused SQL name for the queue examples")
        directory = self.app.path("storage") / "framework" / "queues-demo"
        directory.mkdir(parents=True, exist_ok=True)
        manager.addConnection(
            "queues_demo_db",
            SQLite(database=str(directory / "queue.sqlite"), url=None, prefix="").toDict(),
        )
```


Add `QueuesDocumentationProvider` to the **existing** `app.withProviders(...)` list in `bootstrap/app.py`, importing it from `app.providers.queues_documentation_provider`. Retain other providers and register this one once, before `app.create()`. If your providers are registered elsewhere, integrate it there.

The `queues_demo_db` connection uses `framework/queues-demo/queue.sqlite` relative to `app.path("storage")`: in the standard layout this is `storage/framework/queues-demo/queue.sqlite`. The directory must be writable. Reserve that location for these examples; choose another if it already contains unrelated data. The provider preserves the default SQL connection and applies no application migrations.

Merge these options into the existing bootstrap before startup. Preserve the other registrations and the single final call that creates the application.

```python
from orionis.foundation.contracts.application import IApplication
from app.providers.queues_documentation_provider import QueuesDocumentationProvider


def configure(app: IApplication):
    app.withProviders(QueuesDocumentationProvider)
    return app.create()
```

### Add a backend without replacing existing ones

In `config/queue.py`, merge the following imports and helper **at module level**. The helper copies your current factory's result and adds one entry:

```python
from orionis.foundation.config.queue import Connections, Database, Queue as QueueConfig


def with_queue_example(connections: Connections | dict) -> dict:
    """Add the example backend while retaining all existing connection settings.

    Parameters
    ----------
    connections : Connections or dict
        Original value produced by the application's connection factory.

    Returns
    -------
    dict
        Copy containing the original backends and the dedicated SQL backend.

    Raises
    ------
    ValueError
        If the reserved queue connection name is already declared.
    """
    settings = connections.toDict() if isinstance(connections, Connections) else dict(connections)
    if "queues_demo" in settings:
        raise ValueError("Choose an unused queue connection name")
    settings["queues_demo"] = Database(
        connection="queues_demo_db",
        table="queues_demo_jobs",
        queue="queues_demo",
        retry_after=90.0,
    )
    return settings
```


Add this method **inside the existing** `BootstrapQueue` class. Preserve all its fields and factories. If it already defines `__post_init__`, merge the addition before validation without declaring a second method or losing its logic:

```python
def __post_init__(self: QueueConfig) -> None:
    """Merge the example backend before validating the complete configuration.

    Returns
    -------
    None
        Retain application defaults, failure storage and worker settings.
    """
    object.__setattr__(self, "connections", with_queue_example(self.connections))
    QueueConfig.__post_init__(self)
```


`QueueConfig.__post_init__(self)` validates every connection after merging them. The explicit call also works with the template's `slots=True` dataclass. The method preserves `default`, `failed` and `worker`.

This connection's `retry_after` must exceed `worker.timeout` and the timeout of jobs that inherit its reservation duration. If only one job needs more time, you can extend its reservation [on the class or at dispatch](/en/queues/jobs-and-dispatch#pending-timing) and keep the 90-second default for other jobs.

Restart producer and consumer processes after changing configuration or classes. When using compiled bootstrap, follow the [cache update procedure](/en/application/paths-and-caching). Processes must load the same importable code and configuration.

The driver creates `queues_demo_jobs` when using the queue and `queues_demo_jobs_unique` when it needs to manage unique keys. It needs permission to create any missing tables. `uv run orionis queue:migrate` can prepare tables beforehand, but targets **every configured SQL queue connection and shared failure repository**, without filtering for this example. Review [drivers and migration](/en/queues/drivers-and-configuration#command-migrate) before running it in an existing application. It neither replaces application Migrator nor alters existing incompatible schemas.

<a id="dispatch-and-inspect-from-commands"></a>

## Optional check: Dispatch and inspect from commands

Save `app/console/commands/queue_submit_command.py`:

```python
"""Dispatch one synthetic export through the current application's queue manager."""

from uuid import uuid4

from app.jobs.docs_export_job import DocsExportJob
from orionis.console.base import BaseCommand
from orionis.queues.contracts.manager import IQueueManager


class QueueSubmitCommand(BaseCommand):
    """Persist a synthetic export without running its handler."""

    signature: str = "docs:queue-submit"
    description: str = "Submit one export to the dedicated queue."
    timestamps: bool = False

    async def handle(self, queue: IQueueManager) -> int:
        """Await durable submission and print its independent identifiers.

        Parameters
        ----------
        queue : IQueueManager
            Native queue singleton of the existing application.

        Returns
        -------
        int
            Zero after the SQL backend confirms submission.
        """
        export_id = uuid4().hex
        job_id = await (
            queue.dispatch(DocsExportJob(export_id))
            .onConnection("queues_demo")
            .onQueue("queues_demo")
        )
        self.writeLine(f"job_id={job_id}")
        self.writeLine(f"export_id={export_id}")
        return 0
```


Save `app/console/commands/queue_verify_command.py`:

```python
"""Inspect only the synthetic export named by the user."""

from typing import ClassVar
from uuid import UUID

from orionis.console.args.argument import Argument
from orionis.console.base import BaseCommand
from orionis.storage.contracts import IStorageManager


class QueueVerifyCommand(BaseCommand):
    """Inspect the business artifact without inventing a queue status API."""

    signature: str = "docs:queue-verify"
    description: str = "Check the artifact for one export identifier."
    timestamps: bool = False
    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="export_id", type_=str, required=True),
    ]

    async def handle(self, storage: IStorageManager) -> int:
        """Check one owned path and validate any existing bytes.

        Parameters
        ----------
        storage : IStorageManager
            Native storage service supplied by the console dispatcher.

        Returns
        -------
        int
            Zero after reporting presence; absence is not a failure diagnosis.
        """
        export_id = self.getArgument("export_id")
        if UUID(export_id).hex != export_id:
            raise ValueError("Use the canonical export_id printed by submission")
        target = storage.disk("local").file(f"docs/queues/{export_id}.txt")
        exists = await target.exists()
        if exists:
            assert await target.read() == f"Export {export_id}\n".encode()
        self.writeLine(f"artifact_exists={exists}")
        return 0
```


Submit a job and retain both identifiers:

```shell
uv run orionis docs:queue-submit
```

```text
job_id=<message UUID>
export_id=<32 hexadecimal report characters>
```

The identifiers are distinct. The first identifies the message; the second identifies our business file. Replace `EXPORT_ID` with the actual `export_id`, without the `< >` characters:

```shell
uv run orionis docs:queue-verify EXPORT_ID
```

Before starting a consumer for this channel, expect `artifact_exists=False`. The dispatch ID confirms the backend operation, rather than handler execution. If a worker already consumes that channel, it can finish before this check.

<a id="4-run-the-consumer"></a>

## Optional check: 4. Run the consumer

From another terminal in the **same project**, run a bounded pass over the reserved channel:

```shell
uv run orionis queue:work queues_demo --queue queues_demo --concurrency 1 --stop-when-empty --max-jobs 100
```

The worker reserves available messages and executes the job with that application's services. `Worker stopped after N attempt(s)` counts processed reservations, including retries and failures; it is not a count of successful jobs. `--stop-when-empty` means a poll found no ready work: delayed or backoff messages may remain.

Check the original dispatch's `export_id` again:

```shell
uv run orionis docs:queue-verify EXPORT_ID
```

After a successful attempt it must print `artifact_exists=True` and verify the file's bytes. The verifier inspects a business result; it neither queries a job-status API nor proves by itself that the reservation was acknowledged. Leave a continuous worker running to consume new messages:

```shell
uv run orionis queue:work queues_demo --queue queues_demo --concurrency 1
```

Stop it with `Ctrl+C` and let active attempts finish before closing services or deploying other code. Do not run `queue:clear` on unrelated channels: it also removes active reservations. Configured `queue.failed` storage remains shared across connections; it requires SQL when an attempt fails terminally. Read [failures and retries](/en/queues/failures-and-retries) before provoking failures or replaying messages.

<a id="test-declarations-with-the-native-runner"></a>

## Optional check: Test declarations with the native runner

Save `tests/queues/test_queue_intro.py`:

```python
# ruff: noqa: PT009, PT027
# Keep explicit checks and diagnostic output in this runnable tutorial.
# Use Orionis native TestCase assertions without adding a pytest dependency.
"""Check declared queue state through the existing application's native runner."""

from uuid import uuid4

from app.jobs.docs_export_job import DocsExportJob
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues.exceptions import QueuePayloadError
from orionis.queues.serializer import JobSerializer
from orionis.test import TestCase


class TestQueueIntro(TestCase):
    """Verify serialized state and deferred submission without creating jobs."""

    def testRoundTrip(self) -> None:
        """Restore an importable job and retain its declared identifier.

        Returns
        -------
        None
            Assert the restored class and payload without storage I/O.
        """
        serializer = JobSerializer()
        serializer.register(DocsExportJob)
        original = DocsExportJob(uuid4().hex)
        identity, payload = serializer.encode(original)
        restored = serializer.decode(identity, payload)
        self.assertIsInstance(restored, DocsExportJob)
        self.assertIsNot(restored, original)
        self.assertEqual(restored.export_id, original.export_id)

    def testInvalidState(self) -> None:
        """Reject a field whose value violates its declared type.

        Returns
        -------
        None
            Assert strict state validation using an owned serializer.
        """
        serializer = JobSerializer()
        serializer.register(DocsExportJob)
        invalid = DocsExportJob(uuid4().hex)
        object.__setattr__(invalid, "export_id", 42)
        with self.assertRaises(QueuePayloadError):
            serializer.encode(invalid)

    async def testDiscardedPending(self, queue: IQueueManager) -> None:
        """Construct and discard a pending dispatch without pushing a job.

        Parameters
        ----------
        queue : IQueueManager
            Native singleton supplied by the existing application runner.

        Returns
        -------
        None
            Assert that an isolated channel retains its original stored count.
        """
        channel = f"docs-no-push-{uuid4().hex}"
        driver = await queue.connection("queues_demo")
        before = await driver.size(channel)
        queue.dispatch(DocsExportJob(uuid4().hex)).onConnection("queues_demo").onQueue(
            channel,
        )
        self.assertEqual(await driver.size(channel), before)
```


```shell
uv run orionis tests --start-dir tests/queues --file-pattern test_queue_intro.py --no-panel
```

All three tests must pass inside the current application. The first two own their serializer; the third queries a UUID channel on the dedicated backend and checks that discarding a `PendingDispatch` submits nothing. They neither consume jobs nor clear shared queues. If your application has its own `tests` command, use `uv run orionis test` for the built-in runner.

## Documentation guide

| Need | Guide |
| --- | --- |
| Compare persistence, tables and requirements | [Drivers and persistence](/en/queues/drivers-and-configuration) |
| Configure connections, channels and policies | [Configuration](/en/queues/configuration) |
| Declare state, serialization and dispatch options | [Writing and dispatching jobs](/en/queues/jobs-and-dispatch) |
| Prevent duplicate submissions by class or identifier | [Unique jobs](/en/queues/jobs-and-dispatch#unique-jobs) |
| Retry after 5 or 240 seconds on the same queue | [Per-dispatch timing](/en/queues/jobs-and-dispatch#per-job-timing) |
| Choose immediate execution or consumers | [Execution modes](/en/queues/execution-modes) |
| Manage consumers, reservations and signals | [Workers](/en/queues/workers) |
| Interpret errors and replay an owned failure | [Retries and exceptions](/en/queues/failures-and-retries) |
| Resolve the facade and manager | [Facade and injection](/en/queues/manager-and-injection) |
| Look up contracts and public types | [Technical reference](/en/queues/api-reference) |
