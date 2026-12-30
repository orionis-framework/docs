---
title: "Introduction to MCP"
description: "Create MCP servers with typed tools, resources, and prompts; publish them over HTTP or STDIO and connect compatible clients."
editUrl: true
lastUpdated: false
---

**MCP (Model Context Protocol)** lets a client discover an application's capabilities and use them through JSON-RPC messages. Orionis implements the server: it exposes your business services as tools, resources, and prompts, validates their contracts, and executes their components through the dependency container.

Declare the classes, assemble them in a `Server`, and register their transports. Orionis handles the protocol; you do not need a JSON-RPC parser, an HTTP controller for each tool, or a STDIO loop.

:::tip[Inspect your server in the browser]
Open [Orionis MCP Inspector](https://inspector.orionis-framework.com/) to discover tools, resources, and prompts, validate schemas, inspect JSON-RPC requests, and export diagnostic reports. It connects directly to HTTP servers using stateless MCP `2026-07-28`. Explicitly allow `https://inspector.orionis-framework.com` in MCP configuration: core `McpConfig` uses an empty origin allowlist by default. Your endpoint must also permit browser requests through HTTP CORS. See [browser testing](/en/mcp/testing#inspect-an-http-server-in-the-browser) to configure both checks, including in existing applications.
:::

## Choosing a component

| Component | Responsibility | Example |
| --- | --- | --- |
| `Server` | Assembles the capabilities published by a server. | An operations server and a support server, each with its own endpoint. |
| `Tool` | Executes an operation with declared input and output. | Query an order or create a support ticket. |
| `Resource` | Returns content identified by a fixed URI or a template. | Read `orders://reports/daily` or `orders://items/{order_id}`. |
| `Prompt` | Builds reusable messages for the client. | Prepare instructions for summarizing an order. |

A tool can modify data if you implement that operation. A resource provides content and a prompt returns messages: Orionis does not automatically call an AI model to resolve them. Classes must belong to a registered server; existing in a directory does not publish them.

## Supported protocol revision

Orionis supports **only MCP `2026-07-28`**: it is the value of `MCP_PROTOCOL_VERSION` and the sole entry in `SUPPORTED_VERSIONS` in `orionis/mcp/protocol/constants.py`. See the [MCP protocol specification](https://modelcontextprotocol.io/docs/2026-07-28/learn/versioning).

Requests are self-contained: they include the revision and client capabilities in `params._meta`. A client can call `server/discover` to learn about the server; there is no preceding `initialize` step or MCP session to retain. Earlier revisions, `initialize`, and `ping` are not implemented as core methods. Clients limited to earlier handshake protocols need support for this protocol before connecting.

The **protocol** revision differs from `Server.version`, which identifies your own server. Changing `Server.version` does not select an MCP revision. See [HTTP and clients](/en/mcp/http-and-clients) for the header and request contract.

## Getting started

1. [Create a server and register its routes](/en/mcp/servers-and-routes): includes a complete greeting example and several independent servers.
2. Create [tools](/en/mcp/tools), [resources](/en/mcp/resources), and [prompts](/en/mcp/prompts) with their CLI generators and contracts.
3. Choose the appropriate [responses and content blocks](/en/mcp/responses-and-content).
4. [Query the server over HTTP and check client requirements](/en/mcp/http-and-clients), or use [STDIO and its configuration](/en/mcp/stdio-and-configuration) for a local process.
5. Add [progress, continuation, subscriptions, and extensions](/en/mcp/advanced-workflows) when needed.
6. [Test capabilities within the process](/en/mcp/testing) before connecting an agent.

Add the examples to an Orionis application that is already [installed](/en/getting-started/installation). Slim MCP includes the AI context and an example server. In other variants, register AI routes as described in the server guide. Run commands from the project root through `uv run orionis ...`. MCP uses native schemas and the application's container; its handlers do not need another container or event loop.

## Execution flow

Startup loads registrations from `routes/ai.py` and compiles declarations, schemas, and invocation plans. The same compiled server can be published over HTTP and STDIO.

```mermaid
flowchart TD
    accTitle: MCP component execution in Orionis
    accDescr: HTTP and STDIO share compilation, dispatch, dependency injection and result validation.
    A["Server, Tool, Resource, and Prompt classes"] --> B["Mcp.web or Mcp.local registration"]
    B --> C["Contract compilation during startup"]
    C --> D{"Transport"}
    D --> E["HTTP: API kernel, middleware, and envelope validation"]
    D --> F["STDIO: newline-delimited JSON messages"]
    E --> G["Dispatcher and request context"]
    F --> G
    G --> H["Component construction and constructor injection"]
    H --> I["Availability and authorization"]
    I --> J["Input validation and handler invocation"]
    J --> K["Response normalization and validation"]
    K --> L["JSON-RPC result or message stream"]
```

The diagram shows a primitive invocation; discovery and list operations inspect the compiled catalog. Services can be injected into constructors and methods of `Tool`, `Resource`, and `Prompt`, separately from client payloads. See the [injection examples](/en/mcp/tools#services-in-the-constructor-and-method) and the [container](/en/application/container/bindings-and-invocation).

## Authenticate callers and authorize operations

For a private MCP endpoint, select the application's existing PAT or JWT guard and require its authentication middleware. Then check effective permissions in each primitive's boolean `authorize()` hook. A role or a valid token alone does not grant every operation, and `server/discover` does not evaluate each tool's access hook.

Follow [the complete authentication walkthrough](/en/mcp/http-and-clients#mcp-authentication): an application service, protected tool/resource/prompt, route variants, permission/role/scope matrix, Bearer clients and expected errors. [Native guest tests](/en/mcp/testing#mcp-private-server-tests) cover hook rejection; HTTP credentials need an endpoint test. STDIO requires its own trusted process policy.

For an operation open to any signed-in user, put this hook on the primitive and test it with an anonymous request. Check effective permissions separately for sensitive operations.

```python
from orionis.mcp import McpRequest


class SignedInAccess:
    def authorize(self, request: McpRequest) -> bool:
        return request.identity is not None


def check_anonymous_request(request: McpRequest) -> None:
    assert request.identity is None
    assert not SignedInAccess().authorize(request)
```

## Access and isolation

Each request has an independent context. Values in `params._meta`, including client capabilities, are client declarations and do not establish identity. An API MCP route does not require credentials by itself: add authentication middleware for private endpoints and use authorization hooks to control operations. An annotation such as `readOnlyHint` describes the tool; it does not grant or restrict permissions.

HTTP MCP endpoints use the protocol's error policy: failures return JSON-RPC rather than HTML exception pages. Both transports share contracts and execution, but only HTTP provides a native HTTP request. The component guides explain the context available in each case.

The server applies configurable payload, concurrency and subscription limits. The default notification bus belongs to the current process and delivers live events. A stateless protocol revision does not imply persistent notifications or automatically shared application state across workers. See [advanced workflows](/en/mcp/advanced-workflows) and [configuration](/en/mcp/stdio-and-configuration) before deploying multiple processes.
