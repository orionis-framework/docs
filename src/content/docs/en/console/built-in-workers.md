---
title: "Worker and scheduler commands"
description: "Queue, scheduler and local MCP server command reference: flags, outcomes and errors."
editUrl: true
lastUpdated: false
---

`queue:work`, `schedule:work` and `mcp:start` are distinct consumer/service processes. Other commands inspect or change their records. Run each from the project root using `uv run orionis`.

Every signature supports `-h` / `--help`. Retry/persistence policies belong to Queues or the scheduler; do not infer flags from other worker systems.

<a id="command-mcp-list"></a>

## mcp:list

List HTTP and local MCP servers.

Takes no arguments or command-specific options; automatic help remains available.

Read `IMcpManager.servers()` and display transport, endpoint/handle and server class. An empty registry produces an informational message. It neither starts servers nor takes filters.

```shell
uv run orionis mcp:list
```

Pass an initialized MCP manager and the list command to this isolated test.

```python
async def list_servers(manager, command):
    entries = manager.servers()
    await command.handle(manager)
    return entries
```

<a id="command-mcp-start"></a>

## mcp:start

Start a local MCP server over STDIO.

| Argument or option | Type and presence | Effective value when omitted | Purpose |
|---|---|---|---|
| `name` | str, required | — | Registered local server handle. |

`name` is a required local MCP handle, not a URL or class. Check it exists and execute `IMcpManager.startLocal(name)`. A missing/invalid handle returns `1`; normal completion returns `0`. STDIN/STDOUT carry the protocol while startup/command/shutdown diagnostics are redirected to STDERR. This does not start HTTP and has no `--host`, `--port` or `--transport`. See the MCP guide for handle registration and the implemented protocol revision.

```shell
uv run orionis mcp:start catalog
```

Inside a dedicated STDIO process with the Slim MCP example registration.

```python
async def serve_local(manager):
    await manager.startLocal("example")
```

<a id="command-queue-clear"></a>

## queue:clear

Clear a queue, including delayed or reserved jobs.

| Argument or option | Type and presence | Effective value when omitted | Purpose |
|---|---|---|---|
| `connection` | str, optional | Default connection | Queue connection name. |
| `--queue` | str, optional | `default` | Name of a single queue. |

`connection` is optional and uses the default connection when omitted. `--queue` uses the literal name `default` even if the connection specifies a different queue. The command removes ready, delayed, and reserved jobs and displays the number of messages removed. It preserves failure records and returns `0` on success or `1` on `QueueError`.

**Deletion is immediate.** The command skips confirmation and has no `--force` option. It also releases the queue’s unique keys. A new submission with the same key can enter the queue while the previous `handle()` is still running.

```shell
uv run orionis queue:clear database --queue reports
```

<a id="command-queue-failed"></a>

## queue:failed

List terminally failed jobs.

Takes no arguments or command-specific options; automatic help remains available.

Take no connection, pagination or flags. Read the SQL failure repository configured in `queue.failed`, including when jobs use Redis or sync. Display failure-record ID, job ID, connection/queue, attempts and exception. Use the first ID with retry/forget. Return `0` on successful querying or `1` on `QueueError`.

```shell
uv run orionis queue:failed
```

<a id="command-queue-forget"></a>

## queue:forget

Remove a failure record.

| Argument or option | Type and presence | Effective value when omitted | Purpose |
|---|---|---|---|
| `id` | str, required | — | Failure-record ID, rather than the job ID. |

`id` is a required positional string identifying a failure record. It neither retries the job nor deletes active queue work. Return `0` on deletion or `1` if absent or a `QueueError` occurs.

```shell
uv run orionis queue:forget 866a127d-3185-4e5c-b21c-65eef9cd78a8
```

<a id="command-queue-migrate"></a>

## queue:migrate

Creates missing tables for every queue connection using the `database` driver and the central SQL failure repository. The command also prepares a `<table>_unique` table for unique keys in each SQL jobs table. For example, if the jobs table is `jobs`, it creates `jobs_unique` if missing.

Takes no arguments or command-specific options; only automatic help.

Uses the application's queue configuration and respects configured SQL connections, table names, and prefixes. Includes non-default Database queue connections and prepares failure storage even when jobs use `sync` or `redis`. Creates columns and indexes while preserving existing data; it does not compare or update incompatible older structures. It neither opens Redis clients nor starts workers. Lazy creation on first use remains available.

The SQL user needs creation permissions, and the backend must enforce unique constraints. It accepts neither `--database`, a positional connection, nor `--force`. Success prints `Queue tables migrated successfully.` and returns `0`; a caught `DatabaseException` or `QueueError` returns `1`. See [table preparation](/en/queues/drivers-and-configuration#command-migrate) and [`Queue.migrate()`](/en/queues/manager-and-injection#manager-migrate).

```shell
uv run orionis queue:migrate
```

```python
from orionis.support.facades import Queue


async def prepare_queue_storage():
    await Queue.migrate()
```

<a id="command-queue-retry"></a>

## queue:retry

Requeue one identified failed job.

| Argument or option | Type and presence | Effective value when omitted | Purpose |
|---|---|---|---|
| `id` | str, required | — | Failure-record ID, rather than the job ID. |

Use the record `id` shown by `queue:failed`. The command requeues the envelope on the original connection and queue, preserves the job ID and uniqueness policy, and resets the attempt count. After submission, it removes the failure record in [a separate step](/en/queues/manager-and-injection#manager-retryfailed). It accepts no `all`, `--all`, or connection selector.

If another job holds the same key, the command returns `1` and **keeps the failure record**. Retry once the key is released, provided the `retryUntil()` deadline has not passed. A missing record or expired deadline also returns `1`.

```shell
uv run orionis queue:retry 866a127d-3185-4e5c-b21c-65eef9cd78a8
```

<a id="command-queue-work"></a>

## queue:work

Consume persisted jobs from a queue connection.

| Argument or option | Type and presence | Effective value when omitted | Purpose |
|---|---|---|---|
| `connection` | str, optional | Default connection | Queue connection name. |
| `--queue` | str, optional | Connection queue | Queue name; queue:work accepts comma-separated names. |
| `--concurrency` | int, optional | `queue.worker.concurrency` | Concurrent consumers; positive integer. |
| `--max-jobs` | int, optional | Unlimited | Maximum reserved attempts; positive integer. |
| `--stop-when-empty` | Flag, optional | `False` | Stop when polling finds no ready work. |

`connection` is an optional positional string (`None`: default connection). `--queue` takes comma-separated names, trimming surrounding whitespace and preserving priority order. Omission uses the connection's configured queue. `--concurrency` is an optional positive integer (default `queue.worker.concurrency`); `--max-jobs` limits reserved attempts using a positive integer, with no limit when omitted. Enable `--stop-when-empty` (default `False`) to stop when no work is ready at polling time: delayed or reserved jobs may remain.

The `sync` connection cannot create workers. Signal handlers request graceful shutdown. The command prints the attempt count and returns `0` on success or `1` if it catches a `QueueError`.

The command has no `--tries`, `--timeout`, `--backoff`, `--sleep` or `--retry-after` options. Set defaults in [queue configuration](/en/queues/configuration). You can set `timeout`, `backoff` and `retry_after` on the job class or [per dispatch](/en/queues/jobs-and-dispatch#pending-timing).

Configure [unique jobs](/en/queues/jobs-and-dispatch#unique-jobs) on the class or in `dispatch()`. No additional `queue:work` options are required.

For SQL queues, run `uv run orionis queue:migrate` and restart the workers before producers submit unique jobs. Keep producers and workers on the same release.

**Before enabling uniqueness on producers**, run [`queue:migrate`](#command-queue-migrate) for SQL queues and upgrade and restart all workers. Older workers may reject the new fields and leave keys behind. Previously queued messages without keys remain independent.

```shell
uv run orionis queue:work database --queue critical,default --concurrency 2 --max-jobs 100 --stop-when-empty
```

```python
from orionis.support.facades import Queue


async def enqueue(job):
    deadline = job.retryUntil()
    message_id = await Queue.dispatch(job)
    return message_id, deadline
```

<a id="command-schedule-list"></a>

## schedule:list

Inspect tasks defined by the scheduler.

Takes no arguments or command-specific options; automatic help remains available.

Resolve `app.getScheduler()` and `ISchedule`, then invoke `tasks(schedule=...)` through the container before reading `info()`. Display signature, arguments, purpose, random delay, coalescing, maximum instances, misfire grace and dates. It does not call the service's `boot()` or process tasks. The application's `tasks()` method is evaluated, so keep it focused on schedule declarations.

```shell
uv run orionis schedule:list
```

```python
async def read_agenda(app, schedule):
    scheduler = await app.getScheduler()
    await scheduler.tasks(schedule=schedule)
    return await schedule.info()
```

<a id="command-schedule-migrate"></a>

## schedule:migrate

Create the configured scheduler task table without starting the scheduler.

Takes no command-specific arguments or options. The connection and table come from `scheduler.stores.database`, even when the selected default store is memory or Redis. It creates missing schema and preserves rows, without applying application migrations or repairing incompatible existing tables. Returns `0` after preparation, or `1` for a caught `DatabaseException` or `RuntimeError`, including missing database store configuration or an unsupported backend.

```shell
uv run orionis schedule:migrate
```

<a id="command-schedule-work"></a>

## schedule:work

Start the scheduler process.

Takes no arguments or command-specific options; automatic help remains available.

Load the registered scheduler, require a callable `tasks()`, register tasks and `onStarted`, `onPaused`, `onResumed` / `onShutdown` listeners, run `ISchedule.boot()` and await `wait()`. This is a persistent process rather than one tick or a command to launch every minute. There are no `--once`, `--queue` or driver flags: task configuration selects persistence.

After startup, `KeyboardInterrupt` or cancellation triggers `shutdown()` followed by a wait for closure. Recognized connection, persistence and filesystem errors are displayed with status `1`; other exceptions propagate. The scheduler guide covers scheduled-job exceptions and listeners.

```shell
uv run orionis schedule:work
```

See [Queue workers](/en/queues/workers), [Retries and failures](/en/queues/failures-and-retries), [Task scheduling](/en/console/task-scheduling) and [MCP](/en/mcp) to configure services and components.

In an isolated scheduler test, shut down immediately after checking startup.

```python
async def check_clock(schedule):
    await schedule.boot()
    try:
        return schedule.isRunning()
    finally:
        schedule.shutdown(wait=0)
        await schedule.wait()
```
