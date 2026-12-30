---
title: "Queue configuration"
description: "Complete config/queue.py reference: connections, drivers, channels, failures, workers, environment variables, and validation."
editUrl: true
lastUpdated: false
---

Declare configuration in `config/queue.py` using `BootstrapQueue`, which extends `orionis.foundation.config.queue.Queue`. The manager reads these settings, validates their entities, and retains a normalized representation before resolving backends.

<a id="config-queue"></a>

## Main structure

Keep the existing `BootstrapQueue` in `config/queue.py`. Its four fields are listed below; this page describes their contracts, rather than replacing the project configuration. For an optional isolated SQL check, see [the existing-application guide](/en/queues#queues-demo).

The stock definition uses the native entities' environment values and defaults. Orionis's distributed file also spells out individual connection fields to make them easier to customize.

| Field | Accepted type | Default | Effect |
|---|---|---|---|
| `default` | `str`. | `QUEUE_CONNECTION`, or `"sync"`. | Queue connection used when dispatch or worker selects no explicit connection. Must exist in `connections`. |
| `connections` | `Connections`, or dictionary mapping names to `Sync`, `Database`, `Redis`, or their configuration dictionaries. | `Connections()` containing `sync`, `database`, and `redis`. | Available backends. Each may contain multiple logical channels. |
| `failed` | `Failed` or `dict`. | `Failed()`. | Shared SQL connection and table for terminal failures. |
| `worker` | `Worker` or `dict`. | `Worker()`. | Concurrency, polling pause, and execution defaults inherited by jobs. |

The native `Queue` entity converts nested connection, worker and failed-job dictionaries to validated entities. They retain valid public extra attributes in `toDict()`, which also converts `Drivers` members to their string values. Use `getFields(include_dynamic=True)` to include extras in field metadata. Private names, keywords, invalid identifiers and names already used by the class raise `TypeError`. The project template’s `BootstrapQueue` constructor accepts only its declared top-level arguments. Extra fields are application metadata: `failed={"driver": "memory"}` does not replace the SQL repository, and `Redis(url=...)` does not configure a Redis URL.

```python
from orionis.foundation.config.queue import Queue

settings = Queue()
print(settings.getFields(include_dynamic=True))
```

<a id="config-connections"></a>

## Connections and queue names

`Connections(sync=..., database=..., redis=...)` groups the three conventional names, accepting an entity or dictionary for each. Use a dictionary for `BootstrapQueue.connections` when you need custom names or multiple backends of the same type.

A queue connection name such as `reports` need not equal driver `database` or SQL connection `analytics`. Select a channel with `.onQueue("exports")`; channels do not require separate configuration entries.

Always specify `driver` in dictionaries for custom connection names. If omitted, Orionis tries to infer it from that entry's name, which works directly only for `sync`, `database`, and `redis`.

The demo adds only `queues_demo`, backed by SQL connection `queues_demo_db`, table `queues_demo_jobs` and channel `queues_demo`. Preserve all existing entries, the default connection, worker settings and `failed` repository. Producers and workers select that connection explicitly. A connection dictionary for this custom name needs `driver="database"`; a `Database(...)` entity already declares its driver.

Connection and queue names accept 1–128 ASCII characters: a letter or digit first, followed by letters, digits, `.`, `_`, or `-`. Names are retained as supplied, without trimming or lowercasing. Tables accept unqualified ASCII SQL identifiers matching `[A-Za-z_]\w*`, such as `report_jobs`.

```python
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues import BaseJob


async def submit_demo(queue: IQueueManager, job: BaseJob):
    pending = queue.dispatch(job).onConnection("queues_demo").onQueue("queues_demo")
    worker = await queue.worker(connection="queues_demo", queues=("queues_demo",))
    return await pending, worker
```

### Isolate persistent connections

Two `database` connections with the same `connection` value must use different tables. Two Redis connections using the same host, port, and database must use distinct prefixes. Changing only `queue` does not create independent storage and configuration rejects that overlap.

Each SQL queue also reserves the name `<table>_unique`. For example, with `QUEUE_TABLE=report_jobs`, Orionis uses `report_jobs_unique` for [unique jobs](/en/queues/jobs-and-dispatch#unique-jobs). Check that both names, including the SQL prefix, fit the database identifier length limit and do not collide with other tables.

Redis comparison includes `endpoint`, `port`, `db`, and `prefix`; credentials do not create a different namespace. SQL validation compares configured connection names and tables. If two SQL names actually point to the same storage, preserve physical separation yourself: validation does not discover infrastructure aliases.

<a id="config-drivers"></a>

## Drivers and enumeration

`Drivers` is a `StrEnum` containing `SYNC="sync"`, `DATABASE="database"`, and `REDIS="redis"`. Each connection entity requires its `driver` to match the implementation it represents.

Values are compared exactly: `"REDIS"`, `" redis "`, or unknown drivers are not normalized to `"redis"`. Native configuration has no mechanism to register other driver names; see the [backend comparison](/en/queues/drivers-and-configuration).

<a id="config-sync"></a>

## `sync` connection

| Field | Type | Environment | Default | Purpose and validation |
|---|---|---|---|---|
| `driver` | `Drivers` or `str`. | No dedicated variable. | `Drivers.SYNC` (`"sync"`). | Must equal `sync`. |
| `queue` | `str`. | `QUEUE_SYNC_QUEUE`. | `"default"`. | Channel used when dispatch does not call `.onQueue()`. Must be a valid name. |
| `retry_after` | `float`; also accepts `int`. | `QUEUE_SYNC_RETRY_AFTER`. | `90.0`. | Positive finite lifetime of the immediate attempt's reservation; does not enable persistent retries. |

Although `sync` stores no pending work, its reservation is validated against timeout just like persistent drivers' reservations.

<a id="config-database"></a>

## `database` connection

| Field | Type | Environment | Default | Purpose and validation |
|---|---|---|---|---|
| `driver` | `Drivers` or `str`. | No dedicated variable. | `Drivers.DATABASE`. | Must equal `database`. |
| `connection` | `str` or `None`. | `QUEUE_DB_CONNECTION`. | `None`. | Database service connection name; `None` selects its default. A string must be a valid name. |
| `table` | `str`. | `QUEUE_TABLE`. | `"jobs"`. | Logical table name without a schema, before the SQL prefix. |
| `queue` | `str`. | `QUEUE_DB_QUEUE`. | `"default"`. | Default logical channel. |
| `retry_after` | `float` or `int`. | `QUEUE_DB_RETRY_AFTER`. | `90.0`. | Positive finite reservation ownership seconds. An unacknowledged job becomes eligible again when they expire. |

Use [`queue:migrate`](/en/queues/drivers-and-configuration#command-migrate) to prepare the jobs and uniqueness tables for every configured SQL queue and the central failure repository before workers start. The command belongs to the [internal storage commands](/en/database/migrations#framework-storage-tables), preserves data, and uses configured connections without a `--database` option.

The table is created by the first operation needing its schema. Its primary key must enforce uniqueness; the driver rejects a connection without enforced unique constraints. See [SQL persistence](/en/queues/drivers-and-configuration#driver-database).

<a id="config-redis"></a>

## `redis` connection

| Field | Type | Environment | Default | Purpose and validation |
|---|---|---|---|---|
| `driver` | `Drivers` or `str`. | No dedicated variable. | `Drivers.REDIS`. | Must equal `redis`. |
| `endpoint` | `str`. | `REDIS_HOST`. | `"127.0.0.1"`. | Nonblank host, retained without trimming. |
| `port` | `int`. | `REDIS_PORT`. | `6379`. | Port between 1 and 65535, inclusive. |
| `db` | `int`. | `REDIS_DB`. | `0`. | Database index greater than or equal to zero. |
| `password` | `str` or `None`. | `REDIS_PASSWORD`. | `None`. | Optional password; the entity also permits an empty string. |
| `prefix` | `str`. | `QUEUE_REDIS_PREFIX`. | `"orionis:queues"`. | Nonblank namespace. The driver additionally rejects `{` and `}`. |
| `queue` | `str`. | `QUEUE_REDIS_QUEUE`. | `"default"`. | Default logical channel. |
| `retry_after` | `float` or `int`. | `QUEUE_REDIS_RETRY_AFTER`. | `90.0`. | Positive finite reservation ownership seconds. |

Other project services may also use `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`, and `REDIS_PASSWORD`. The queue prefix isolates its keys. This entity exposes no `url`, TLS, username, Sentinel, or Redis Cluster options. The Python client is already included; a reachable Redis server is required.

<a id="config-failed"></a>

## Failure storage

| Field | Type | Environment | Default | Purpose and validation |
|---|---|---|---|---|
| `connection` | `str` or `None`. | `QUEUE_FAILED_DB_CONNECTION`. | `None`. | SQL connection for terminal diagnostics; `None` uses the Database default. |
| `table` | `str`. | `QUEUE_FAILED_TABLE`. | `"failed_jobs"`. | Valid unqualified SQL identifier. Must differ from the jobs and uniqueness table names on the same SQL connection. |

`Failed` has no `driver` field: the included repository uses SQL. It resolves lazily and is shared by queue connections. Using Redis does not remove the SQL connection requirement for preserving terminal failures.

The table stores the recoverable envelope and exception diagnostics. See [failures and retries](/en/queues/failures-and-retries) to inspect, retry, and remove those records.

<a id="config-worker"></a>

## Worker and execution options

| Field | Type | Environment | Default | Effect and validation |
|---|---|---|---|---|
| `concurrency` | `int`. | `QUEUE_WORKER_CONCURRENCY`. | `1`. | Maximum concurrent worker jobs; integer greater than or equal to one. `Queue.worker()` can override it for one instance. |
| `sleep` | `float` or `int`. | `QUEUE_WORKER_SLEEP`. | `1.0`. | Polling pause when no work is available, in positive finite seconds. |
| `timeout` | `float` or `int`. | `QUEUE_WORKER_TIMEOUT`. | `60.0`. | Default per-job execution limit, positive and finite. Captured in the envelope on dispatch. |
| `tries` | `int`. | `QUEUE_WORKER_TRIES`. | `3`. | Maximum attempts, including the first; integer greater than or equal to one. Captured on dispatch. |
| `backoff` | `tuple[float, ...]` or `list[float]`. | `QUEUE_WORKER_BACKOFF`. | `(0.0,)`. | Nonempty retry delay schedule. Each value must be finite and nonnegative; copied into a tuple. |

`BaseJob.tries`, `timeout`, and `backoff` override these defaults when not `None`. Consequently, changing defaults does not rewrite execution budgets in previously stored envelopes.

`worker.timeout` must be **strictly below** `retry_after` for **every** declared connection, including `sync`, even when it is not the default.

A [single dispatch](/en/queues/jobs-and-dispatch#per-job-timing) can override `timeout`, `retry_after`, and `backoff` independently of class and configuration defaults. When awaited, the manager checks the effective `timeout` against the effective `retry_after`. This lets a job run longer than the connection's default reservation allows. Leave time for cleanup and acknowledgement because the worker cannot renew a reservation.

These are configuration keys, not instructions to overwrite `.env`. Keep existing `APP_KEY`, `DB_CONNECTION`, queue values and defaults. For a deliberate environment adjustment, `QUEUE_WORKER_BACKOFF="(1.0, 5.0, 15.0)"` is a collection literal; `"1,5,15"` is not the required list or tuple.

`Env` interprets numbers and collection literals. The schedule must become an actual list or tuple, rather than an arbitrary comma-separated string. Configuration does not coerce incorrect values left after environment parsing: it rejects booleans as integers or durations, string-valued ports, and `NaN` or infinite durations.

## Configuration errors

Entity construction raises `TypeError` for unsupported types or fields and `ValueError` for invalid names, ranges, drivers, or relationships. Validation happens before backend operations start.

For example, `Worker(timeout=90.0)` is valid alone, but `Queue(worker=Worker(timeout=90.0))` is rejected with default connections whose reservations last 90 seconds. Selecting an undeclared connection, an invalid queue name, or an invalid delay through the runtime API raises `QueueConfigurationError`.

Static validation does not test credentials, server reachability, or SQL permissions; those errors appear when the corresponding operation runs. The [drivers guide](/en/queues/drivers-and-configuration) explains resources and their creation time; the [API reference](/en/queues/api-reference) covers public contracts.

## Validate settings in the application

Save this complete command as `app/console/commands/queues_config_demo_command.py` (or the existing `app_commands` path). The registered console runner discovers it. Run from the project root:

```shell
uv run orionis queues:config-demo
```

```python
"""Validate queue configuration through the existing application command runner."""

from orionis.console.base import BaseCommand
from orionis.foundation.config.queue import Queue as QueueConfig
from orionis.foundation.contracts.application import IApplication
from orionis.queues.drivers.database import eligible_clauses
from orionis.queues.functions import current_time, validate_name, validate_seconds
from orionis.queues.schema import (
    build_failed_jobs_table,
    build_jobs_table,
    validate_table_name,
)

class QueuesConfigDemoCommand(BaseCommand):
    """Validate queue settings and inspect schemas in the current application."""

    signature: str = "queues:config-demo"
    description: str = "Validate queue configuration without backend I/O."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Validate the active settings without opening storage clients.

        Parameters
        ----------
        app : IApplication
            Current application supplying the existing queue configuration.

        Returns
        -------
        int
            Zero after validating settings and inspecting schema definitions.
        """
        settings = QueueConfig(**app.config("queue")).toDict()
        assert settings["default"] in settings["connections"]
        for options in settings["connections"].values():
            assert settings["worker"]["timeout"] < options["retry_after"]
        assert validate_name("queues_demo", "queue") == "queues_demo"
        assert validate_seconds(90, "retry_after", positive=True) == 90.0
        jobs = build_jobs_table("queues_demo_jobs")
        failed = build_failed_jobs_table("queues_demo_failed_probe")
        assert jobs.hasColumn("reservation_token")
        assert failed.hasColumn("traceback")
        assert validate_table_name("queues_demo_jobs") == "queues_demo_jobs"
        assert len(eligible_clauses("queues_demo", current_time())) == 3
        assert current_time() > 0
        self.success("Queue settings and schema definitions validated.")
        return 0
```

The schema helpers only build definitions: the probe table is never created. The command validates existing configuration and uses the application clock without opening SQL or Redis clients. Keep `retry_after` strictly above the current worker timeout when adding the demo; increase its own lease if needed, preserving the worker defaults.

Durations and retry deadlines must have a finite float representation. Excessively large integers fail validation with configuration or payload errors. Static validation never proves server reachability.
