---
title: "STDIO and MCP configuration"
description: "Publish local MCP servers with mcp:start, exchange newline-delimited JSON, and configure Orionis limits, origins, and budgets."
editUrl: true
lastUpdated: false
---

STDIO connects a client to a local Orionis process: the client writes requests to stdin and reads responses from stdout. It uses the same compiled server, schemas, hooks, and container as [HTTP](/en/mcp/http-and-clients), without opening an HTTP port.

## Register a local server

In your application's configured AI file, usually `routes/ai.py`, register an explicit handle:

```python
from app.mcp.servers.demo_server import DemoServer
from orionis.support.facades import Mcp

Mcp.local("demo", DemoServer)
```

If this registration already exists from [Servers and routes](/en/mcp/servers-and-routes), keep it only once. Load the file with `ai="routes/ai.py"` in the existing `app.withRouting(...)` call in `bootstrap/app.py`, before `app.create()`; retain its other arguments.

`Mcp.local()` receives a handle and a **class** inheriting `Server`. It does not accept an instance or a module path supplied by a client. Handles must be unique and match `[A-Za-z0-9][A-Za-z0-9_.-]{0,127}`: between 1 and 128 characters, starting with a letter or digit. `demo` and `support.internal` are valid; a name containing spaces is not.

The local handle is independent of `Server.name` and the HTTP address. You can register the same class using `Mcp.web("/mcp/demo", DemoServer)` and `Mcp.local("demo", DemoServer)`. Each registration publishes its own transport; creating one does not automatically create the other.

Merge this into the corresponding steps of your existing bootstrap, keeping the other settings and a single application creation call.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.withRouting(ai="routes/ai.py")
    return app.create()
```

To expose the same demo over HTTP, add the web route once alongside the local registration.

```python
from app.mcp.servers.demo_server import DemoServer
from orionis.support.facades import Mcp

Mcp.web("/mcp/demo", DemoServer)
```

## Inventory and execution

From the project root, use the CLI installed in the application's environment:

```shell
uv run orionis mcp:list
```

The optional inventory shows transport, endpoint or handle, and class without opening ports. For STDIO, retain the launch command configured in the MCP client that owns the process. The command below illustrates the existing application's `demo` handle; do not start another manual process if that client already launches it.

```shell
uv run orionis mcp:start demo
```

| Command | Own arguments | Result |
| --- | --- | --- |
| `mcp:list` | None. | Displays registered servers. |
| `mcp:start name` | Required `name`: local handle. | Runs STDIO until input closes or the transport terminates. |
| `mcp:start --help` | `--help`. | Describes the local argument without starting a server. |

An unknown handle writes a diagnostic to stderr and exits with code 1. `mcp:start` does not discover classes from arbitrary names. [Component generators](/en/mcp/servers-and-routes) create files; they do not replace `Mcp.local()` registration.

## STDIO message contract

Each message is **one UTF-8 JSON-RPC object on a single line**, terminated by a newline. Do not send a pretty-printed multiline JSON document or an array of calls. This message discovers the server:

```json
{"jsonrpc":"2.0","id":"discover-1","method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
```

The response uses the same `id` and returns the same `server/discover` contract as HTTP. Do not send HTTP headers through stdin: the revision and capabilities live in `params._meta`. There is no `initialize` step; only [MCP `2026-07-28`](/en/mcp#supported-protocol-revision) is supported.

The reader keeps accepting input while requests execute within the configured budget. Each request has its own scope; correlate concurrent responses by `id` without depending on their order. A `notifications/cancelled` notification with `params.requestId` can cancel an active STDIO request. EOF or transport I/O failure cancels active requests and waits for cleanup; delivery of pending responses is not guaranteed. An ordinary JSON-RPC error returns its error without terminating other requests.

**stdout is reserved for protocol messages.** Orionis separates its console output from the MCP channel, but your components must also avoid writing diagnostics or non-JSON-RPC data there. Use stderr or a logging channel that writes to stderr or a file. This matters when converting an example containing `print()` into an MCP tool. Keep stdout and stderr separate in the client process. Startup rejects a stdout without a binary buffer or one sharing its buffer with stderr.

A client must keep stdin open until the results it needs arrive. A pipe that sends one line and immediately closes its output can trigger EOF and cancel the operation before its response arrives. Launch the server through a process manager that retains the channels and correlates responses by `id`.

```mermaid
sequenceDiagram
    accTitle: Lifecycle of an MCP request over STDIO
    accDescr: The client keeps channels open, receives correlated results, and closes input to terminate the process.
    participant C as Local client
    participant S as mcp:start process
    participant D as MCP dispatcher
    C->>S: JSON-RPC + newline through stdin
    S->>S: Bounded read and admission
    S->>D: Request within its scope
    D-->>S: Result or progress messages
    S-->>C: JSON-RPC lines on stdout
    C->>S: Another request or cancellation
    C->>S: EOF on input close
    S->>S: Finish tasks and release transport
```

## Context and access

Use `McpRequest` for the call's method, arguments, and metadata. Services inject into constructors and methods as in the [tool examples](/en/mcp/tools#services-in-the-constructor-and-method). An HTTP `Request` exists only in HTTP transport; do not request it for a tool that must also work over STDIO.

HTTP middleware and `Authorization` headers do not execute over stdin. A local handle does not inherit the guard or middleware of an HTTP registration using the same `Server`. Native STDIO opens an independent call scope; without a trusted application integration establishing identity, `McpRequest.identity` is `None`. Primitive `shouldRegister` and `authorize` hooks still apply, so the [private report primitives](/en/mcp/http-and-clients#mcp-component-authorization) reject this guest.

Environment credentials used by the local process to call another service do not automatically authenticate the MCP caller as an Orionis user. Protect process execution, its service account, environment and exposed operations through your application's trust policy. Do not create an authenticated context from client `_meta`, a claimed role or a token string in tool arguments. If the caller needs the application's normal PAT/JWT flow, use the [protected HTTP endpoint](/en/mcp/http-and-clients#mcp-authentication).

## Application configuration

Ordinary MCP calls use the application's current `mcp` configuration. No file generation or bootstrap rewrite is required. If a budget must change, modify its existing configuration source; `bootstrap:config mcp` is an optional helper only when an editable template is missing. The fragment below shows an alternative bootstrap override for the existing `app` instance, not a second configuration to add alongside one already in use.

```python
app.withConfigMcp(
    max_request_size=1024 * 1024,
    max_concurrent_requests=32,
    default_page_size=50,
    max_page_size=100,
    allowed_origins=["https://agent.example.com"],
)
```

Specify only options you intend to change. Remaining fields use entity defaults and environment variables. If your project already has MCP configuration, integrate values there rather than maintaining two sources. When using compiled bootstrap, follow the [cache and restart procedure](/en/application/paths-and-caching) after changes.

### Requests, responses, and pagination

| Field | Environment variable | Default |
| --- | --- | --- |
| `max_request_size` | `MCP_MAX_REQUEST_SIZE` | `HTTP_MAX_BODY_SIZE` or 1 MiB; maximum input bytes. |
| `max_concurrent_requests` | `MCP_MAX_CONCURRENT_REQUESTS` | `HTTP_MAX_CONCURRENT_REQUESTS` or 32 active requests. |
| `max_response_size` | `MCP_MAX_RESPONSE_SIZE` | 4 MiB; serialized response budget. |
| `max_metadata_size` | `MCP_MAX_METADATA_SIZE` | 64 KiB of serialized metadata. |
| `default_page_size` | `MCP_DEFAULT_PAGE_SIZE` | 50 entries per page. |
| `max_page_size` | `MCP_MAX_PAGE_SIZE` | 100; validation ceiling for `default_page_size`. |

MCP pagination accepts an opaque cursor, rather than a client-provided page size. `max_page_size` does not enable an RPC `limit` argument. Concurrency limits apply per transport instance; each HTTP endpoint has its own. The HTTP kernel can impose an additional request limit.

### Subscriptions and tool catalogs

| Field | Environment variable | Default |
| --- | --- | --- |
| `subscription_buffer_size` | `MCP_SUBSCRIPTION_BUFFER_SIZE` | 64 events in each subscription buffer. |
| `max_subscriptions` | `MCP_MAX_SUBSCRIPTIONS` | 1024 listeners in the event bus. |
| `max_resource_subscriptions` | `MCP_MAX_RESOURCE_SUBSCRIPTIONS` | 64 resource URIs per listener. |
| `subscription_keepalive` | `MCP_SUBSCRIPTION_KEEPALIVE` | 15 seconds between keepalives. |
| `tool_search_max_results` | `MCP_TOOL_SEARCH_MAX_RESULTS` | 20 results per catalog search. |
| `tool_search_max_calls` | `MCP_TOOL_SEARCH_MAX_CALLS` | 5 calls per catalog execution. |
| `tool_search_max_output_bytes` | `MCP_TOOL_SEARCH_MAX_OUTPUT_BYTES` | 256 KiB of catalog output. |

Open streams retain an admission slot until they finish. Limits and the in-memory bus belong to the process; they are not distributed quotas shared between workers. See [Advanced workflows](/en/mcp/advanced-workflows) for subscriptions, grouped tools, and their requirements.

### Allowed HTTP origins

| Field | Environment variable | Default |
| --- | --- | --- |
| `allowed_origins` | `CORS_ALLOW_ORIGINS` | `[]`; explicitly configure trusted browser origins. |

The table shows the core fallback. The framework's generated `config/mcp.py` chooses the inspector origin when `CORS_ALLOW_ORIGINS` is absent. Check which configuration your application loads, particularly if it was created with an earlier version.

`allowed_origins` accepts a `list[str]` or tuple and owns an independent list for each configuration instance. To allow the inspector, use this complete configuration in `config/mcp.py`, preserving any other options in your existing `BootstrapMcp` class:

```python
from dataclasses import dataclass, field

from orionis.environment import Env
from orionis.mcp import McpConfig


@dataclass(frozen=True, kw_only=True)
class BootstrapMcp(McpConfig):
    """Configure trusted MCP browser origins."""

    allowed_origins: list[str] = field(
        default_factory=lambda: Env.get(
            "CORS_ALLOW_ORIGINS", ["https://inspector.orionis-framework.com"],
        ),
    )
```

This example explicitly chooses the inspector as its fallback; `McpConfig` itself does not add that origin. A defined `CORS_ALLOW_ORIGINS` replaces this fallback rather than extending it, including when it is `[]`. To allow the inspector and another browser client, include both:

```dotenv
CORS_ALLOW_ORIGINS=["https://inspector.orionis-framework.com","https://agent.example.com"]
```

A request **without `Origin`** is accepted by this check. When present, the header must exactly match a configured HTTP(S) origin; otherwise MCP returns `403`. Entries contain only scheme, host, and optional port, with no path or trailing slash. The inspector's English and Spanish pages share the origin `https://inspector.orionis-framework.com`; do not append `/` or `/es/`. Wildcards and an implicit same-origin exception are not accepted. An explicit empty list rejects every present `Origin`.

This option validates MCP origins; browser integrations also need [HTTP CORS](/en/http/middleware#http-cors) for response headers and preflight requests. Although both read `CORS_ALLOW_ORIGINS`, MCP rejects `["*"]` during configuration validation. Use explicit origins in the shared variable, or configure HTTP and MCP separately in their editable files. An agent running as a remote process is not necessarily a browser and need not send `Origin`. Restart the application after changing origins: existing transports retain the list captured at startup.

Integer budgets must be positive; `subscription_keepalive` must be finite and greater than zero, and `default_page_size` cannot exceed `max_page_size`. Invalid configuration is rejected while creating the entity, before serving requests.
