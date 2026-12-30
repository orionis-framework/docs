---
title: "Concurrency and lifecycle"
description: "Run concurrent outbound calls with bounded capacity, interpret pool and deadline timeouts, and start or close the client correctly in each Orionis runtime."
editUrl: true
lastUpdated: false
---

A controller can use the same `Http.client("catalog")` builder for several operations. Each awaited send has its own deadline and response. When an Orionis runtime is active, compatible calls on the same event loop reuse connections. Use the [integration already configured in your application](/en/http-client/configuration), adapting the illustrative profile and paths while retaining its environment and bootstrap.

## Choose who starts and closes the client

| Where the code runs | Who owns the resources? |
| --- | --- |
| HTTP controller or middleware under ASGI with lifespan | Orionis opens the runtime during application startup and closes it on shutdown. The first actual network send initializes the pool. Each incoming request can use the same worker's pool. |
| RSGI application under Granian | Orionis binds the pool to the worker's event loop using RSGI startup and shutdown hooks. |
| Native application command (`uv run orionis ...`) | The CLI runtime manages resources for the command. Resolve the manager by injection or use the facade during the command. Await any child tasks before returning. |
| Existing application service, command, job or native test | Keep ownership with its active Orionis runtime. Independent headless ownership is a separate [lifecycle integration](/en/application/lifecycle), not preparation for these examples. |
| Direct HTTP dispatch without a running server lifespan | An unowned send can use a temporary transport that closes after that operation. Run with the normal application lifecycle when connection reuse matters. |

A pool belongs to one application, process and event loop. Separate server workers have separate pools and limits. Keep builders tied to the application currently handling the work. The [integration examples](/en/http-client/integrations) show how to inject the manager into application code.

## Preload transport dependencies

In an async service that receives `http: IHttpManager` from `orionis.http.client`, call `await http.preload()` if you want to move the initial transport imports out of the first send. The manager loads dependencies in a worker thread. Connection pools stay lazy and this call sends no requests, so a successful preload tells you nothing about the availability of the destination.

When [Inertia SSR](/en/inertia/rendering) has an `ssr_url`, Orionis already awaits this step as it sets up the renderer. The first actual request still establishes the connection.

A startup hook can preload the injected manager before the first lookup.

```python
from orionis.http.client import IHttpManager

async def warm_up(http: IHttpManager):
    await http.preload()
```

<a id="run-a-standalone-command-line-script"></a>
### Run an application command

As an optional CLI check, save the following command at an unused `app/console/commands/read_product_command.py` path and run `uv run orionis catalog:read-product`. It uses the existing integration and CLI-owned lifecycle. Keep the current command discovery and bootstrap. Use a catalog you control returning `{"data":{"name":"Notebook"}}`, or verify the same call with a [native test fake](/en/http-client/testing) without network traffic.

```python
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

from orionis.console.base import BaseCommand
from orionis.http.client import IHttpManager


class ReadProductCommand(BaseCommand):
    """Read a catalog product through the application's native command."""

    signature = "catalog:read-product"
    description = "Read a product through the configured catalog integration."

    async def handle(self, http: IHttpManager) -> None:
        """Read and display the product within the native CLI lifecycle.

        Parameters
        ----------
        http : IHttpManager
        Application-managed outbound client supplied by the container.

        Returns
        -------
        None
        Complete the operation within the existing application runtime.
        """
        result = await http.client("catalog").get("/products/42")
        self.info(str(result.throw().json("data.name")))
```

## Bound concurrent work

For example, fetch distinct product IDs four at a time. The following service is called after application startup. Each batch finishes before the next batch starts, so a list of thousands of IDs creates at most four request tasks at once. With the sample payload above, `await product_names(http, [42])` returns `{42: "Notebook"}`.

```python
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

import asyncio
from itertools import batched
from orionis.http.client import IHttpManager


async def product_names(http: IHttpManager, ids: list[int]) -> dict[int, str]:
    """Read product names in batches owned by the current task.

    Parameters
    ----------
    http : IHttpManager
    Application-managed outbound client supplied by the container.
    ids : list[int]
    Product identifiers to read in bounded batches.

    Returns
    -------
    dict[int, str]
    Validated names indexed by the requested product identifiers.

    Raises
    ------
    TypeError
    If a returned name is not a string.
    """
    catalog = http.client("catalog").acceptJson()
    names = {}
    for batch in batched(ids, 4):
        async with asyncio.TaskGroup() as group:
            tasks = {
                key: group.create_task(catalog.get(f"/products/{key}")) for key in batch
            }
        for key, task in tasks.items():
            name = task.result().throw().json("data.name")
            if not isinstance(name, str):
                message = "Expected a product name string."
                raise TypeError(message)
            names[key] = name
    return names
```

The builder is immutable. Per-request credentials or options should be applied on a derived builder. `TaskGroup` waits for its tasks; if one task raises a transport error, it cancels unfinished siblings and raises an exception group. In this example HTTP error statuses are inspected **after** the batch completes. If you need independent per-item outcomes, catch the specific expected failures inside each worker and return a result for that ID.

| Setting | Meaning under load |
| --- | --- |
| `max_in_flight` (32 by default) | Maximum admitted operations on one application event loop, shared across profiles. |
| `max_pending` (64) | Further sends wait in arrival order until an active slot is free. Once the waiting queue is full a new send raises `HttpCapacityException`. A value of 0 rejects immediately when all active slots are busy. |
| `max_connections` (32) | Physical connection budget on that loop. An admitted operation can still wait for a pooled connection. |
| `max_keepalive_connections` (16), `keepalive_expiry` (5 s) | How many idle connections HTTPX can retain and how long they may remain idle. |

Start by limiting the number of tasks created by **your caller**. Raising the queue length lets more callers wait; it does not create more connections. Your total potential load also depends on how many worker processes you deploy.

## Distinguish a slow response from a busy client

The time limits are measured in seconds. Every send makes one attempt. With the default profile, `catalog.timeout(2).connectTimeout(1).deadline(4)` allows up to one second for connection setup and up to four seconds for the entire send. `timeout(2)` applies to each I/O phase within its configured ceiling. `connectTimeout()` and `deadline()` reject values above their corresponding profile ceilings.

| `HttpTimeoutException.phase` | Time being measured | Useful next check |
| --- | --- | --- |
| `connect` | Opening a connection (default 5 s). | Check reachability of the configured host and port. |
| `write` | Inactivity while writing request data (5 s). | Inspect payload size and whether the upstream is receiving it. |
| `read` | Inactivity while reading response data (5 s). | Check whether the upstream stops producing data between chunks. |
| `pool` | Waiting for HTTPX to allocate a connection (2 s). | Compare concurrent sends with `max_connections`. |
| `deadline` | Total operation budget (15 s), including admission wait, preparation, I/O and reading the complete response. | A request can hit this limit before opening a connection or while data is still arriving. Review queueing and the service's total latency. |

A full waiting queue raises `HttpCapacityException` immediately. Cancellation initiated by the caller propagates as `asyncio.CancelledError`. Let it propagate after cleanup. On final shutdown Orionis stops admitting work for that pool, wakes waiters and gives active sends a five-second grace period before cancelling unfinished I/O. A task holding an expired runtime owner receives `HttpClosedException` when it tries another send.

Set short timeouts for one catalog lookup and limit the payload to one MiB.

```python
from orionis.support.facades import Http

async def lookup():
    client = Http.client("catalog").connectTimeout(2).timeout(5)
    return await client.deadline(8).maxResponseBytes(1_048_576).get("/products/42")
```

## Read the attempt log

Enable INFO for the Python logger `orionis.http.client` to see one record per attempt reaching the response reader. A typical message looks like the following.

```text
HTTP client=catalog method=GET result=response status=200 duration=0.012345 attempt=1
```

The record contains the profile name, method, outcome (`response`, `error` or `cancelled`), status when available and elapsed seconds in the transport/reader. A received 503 has outcome `response`. Use the exception type and `phase` or `category` to diagnose failures. URLs, query parameters, headers and bodies are omitted. For caller-observed latency, measure around the awaited send; an attempt log excludes time queued before it.

## Check transport compatibility

Verify the outgoing Accept header and two incoming tags without sending a network request.

```python
from orionis.support.facades import Http

async def check_tags():
    url = "https://catalog.example.com/status"
    tags = [("X-Tag", "a"), ("X-Tag", "b")]
    async with Http.fake({("GET", url): Http.response("ready", headers=tags)}) as fake:
        result = await Http.acceptJson().get(url)
        assert result.text() == "ready"
        assert result.headerValues("X-Tag") == ("a", "b")
        fake.assertSent(
            lambda req: any(
                k.lower() == "accept" and v == "application/json" for k, v in req.headers
            )
        )
```

### The transport for a single attempt

`IHttpTransport`, exported from `orionis.http.client.contracts`, defines the lifetime of one outbound attempt and of the transport itself. Its synchronous `open(request)` accepts a `PreparedRequest` and returns an asynchronous context manager. In `async with transport.open(request) as raw`, `raw` is a `TransportResponse`. Read its integer `status`, ordered `headers` pairs (which can repeat names), and asynchronous iterator of raw bytes `chunks` inside that context. Exiting releases the response. The runtime later awaits `transport.aclose()` on the event loop that owns it.

The native manager creates the HTTPX transport itself. Registering an `IHttpTransport` container binding alone does not replace it. Application tests can supply responses through [`Http.fake()`](/en/http-client/testing).

In a transport contract test, supply a prepared request and a dedicated transport owned by the test. Leave shared transports to the application.

```python
async def check_transport(transport, request):
    try:
        async with transport.open(request) as reply:
            assert reply is not None
    finally:
        await transport.aclose()
```

### HTTPX behavior

- **TLS and proxies.** The HTTPX transport supports authorized HTTP and HTTPS destinations and uses HTTP/1.1. For HTTPS it verifies the server certificate; use HTTPS for remote credentials. It sets `trust_env=False` for its TLS context and transport. The public Orionis configuration has no option to select a proxy, provide a client certificate for mutual TLS, disable certificate verification or enable HTTP/2.
- **Compression and size.** Orionis sets `Accept-Encoding: identity` itself. On a response with a body it accepts absent `Content-Encoding` or `identity`; for example, `Content-Encoding: gzip` raises `HttpDecodeException` during the awaited send. Downloads are buffered within the response budget. For a large export, use an upstream paginated or bounded endpoint. This version offers neither streaming downloads nor multipart uploads.
- **Redirects, cookies and attempts.** Each send issues one attempt. The application receives a 3xx and its `Location` header directly. Received `Set-Cookie` values remain available as headers; the client does not keep a cookie jar or retry calls automatically. [Requests](/en/http-client/requests) · [Responses and errors](/en/http-client/responses)
