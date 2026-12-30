---
title: "MCP tools"
description: "Generate tools with schemas, typed output, injection, access hooks and dispatcher-validated error responses."
editUrl: true
lastUpdated: false
---

An MCP tool exposes an application operation with contract-defined arguments. Clients discover its name, description and JSON Schema through `tools/list`, then execute it with `tools/call`. A tool may read data or perform actions: its effect depends on your implementation and access checks.

## Generate a tool

Implement the operation in a tool belonging to the application's existing server. The generator below is optional when you need a new tool module; skip it for a component you already have.

```bash
uv run orionis make:mcp-tool echo
```

The required argument is `name`; `-h`/`--help` displays help. It creates `app/mcp/tools/echo_tool.py` with `EchoToolInput` and `EchoTool`. There are no additional generator options. The generated module has this structure, with its documentation completed:

```python
from orionis.mcp import McpResponse, Tool
from orionis.schemas import Schema


class EchoToolInput(Schema):
    """Declare the client-controlled echo message."""

    message: str


class EchoTool(Tool[EchoToolInput]):
    """Describe the work performed by this tool."""

    description = "Echo the provided message."
    input = EchoToolInput

    async def handle(self, payload: EchoToolInput) -> McpResponse:
        """
        Process the validated input message.

        Parameters
        ----------
        payload : EchoToolInput
            Validated arguments supplied by the MCP client.

        Returns
        -------
        McpResponse
            Text response containing the input message.
        """
        return McpResponse.text(payload.message)
```

`EchoToolInput` declares client-controlled arguments. `input` identifies the contract, also expressed by `Tool[EchoToolInput]`. `handle()` receives the validated payload and returns an `McpResponse`. The stub returns text, without a typed output contract.

Nested names such as `support/find_ticket` are supported; see the [generation and overwrite rules](/en/mcp/servers-and-routes#generate-a-server-declaration). Creating a file does not publish the tool: add its class to `Server.tools`.

## Define input and output contracts

In `app/mcp/tools/greet_tool.py`, this complete example returns a typed `str` output:

```python
from orionis.mcp import McpResponse, Tool, ToolAnnotations
from orionis.schemas import Schema


class GreetInput(Schema):
    """Declare the name supplied by the MCP client."""

    name: str


class GreetTool(Tool[GreetInput, str]):
    """Return a typed greeting for a supplied name."""

    name = "greet"
    title = "Greet a user"
    description = "Return a friendly greeting for the supplied name."
    annotations = ToolAnnotations(
        read_only=True,
        destructive=False,
        idempotent=True,
        open_world=False,
    )

    async def handle(self, payload: GreetInput) -> McpResponse:
        """
        Return the validated greeting as structured content.

        Parameters
        ----------
        payload : GreetInput
            Validated arguments supplied by the MCP client.

        Returns
        -------
        McpResponse
            Typed greeting response.
        """
        if not payload.name.strip():
            return McpResponse.error("Provide a nonempty name.")
        return McpResponse.structured(f"Hello, {payload.name}!")
```

Register `GreetTool` in your server's `tools` tuple. The [example server](/en/mcp/servers-and-routes#a-complete-first-mcp-application) includes that registration and its HTTP endpoint.

| Declaration | Effect |
| --- | --- |
| `Tool[Input]` | Declares validated input; does not require a typed structured output. |
| `Tool[Input, Output]` | Declares input and output. Successful calls must provide compatible `structuredContent`. |
| `input = Input` / `output = Output` | Explicit contract declarations. Non-null attributes take precedence over generics. |
| `Tool` without input | Only accepts an empty arguments object; the handler receives no payload. |

The input contract must be a `Schema` or `msgspec.Struct` class encoding a JSON object. A `dict`, list or array-encoded struct is not a supported input declaration. Output may declare other compatible types, such as the example's `str`.

Input is processed using native schemas and [validation rules](/en/validation), including asynchronous rules and nested schemas. Coercion requires `Coerce()` on the relevant field; an `int` annotation does not automatically accept a numeric string. Schemas ignore unknown fields by default; declare `class GreetInput(Schema, forbid_unknown_fields=True)` to reject them. Client fields are never expanded into dependency arguments.

Handlers may be synchronous or `async`; use `async` when awaiting asynchronous services. Both execute on the call's event loop: Orionis does not automatically move a synchronous handler to a thread. Avoid blocking operations or use a service that explicitly manages that work.

### Structured responses

`McpResponse.structured(value)` includes the JSON value in `structuredContent` and its JSON representation as text in `content`. It may be a string, object, list or another allowed JSON value. To return an object with an output contract:

```python
from orionis.mcp import McpResponse, Tool
from orionis.schemas import Schema


class SummaryInput(Schema):
    """Declare the numeric values to summarize."""

    values: list[float]


class SummaryOutput(Schema):
    """Describe the validated summary result."""

    count: int
    total: float


class SummaryTool(Tool[SummaryInput, SummaryOutput]):
    """Summarize the supplied numeric values."""

    name = "summarize"

    async def handle(self, payload: SummaryInput) -> McpResponse:
        """
        Return the count and total of the supplied values.

        Parameters
        ----------
        payload : SummaryInput
            Validated arguments supplied by the MCP client.

        Returns
        -------
        McpResponse
            Validated structured summary.
        """
        return McpResponse.structured(
            {
                "count": len(payload.values),
                "total": sum(payload.values, 0.0),
            }
        )
```

A call with `{"values": [2.5, 3.5]}` returns `{"count": 2, "total": 6.0}` as structured content. The dispatcher validates that output before serialization. A `McpResponse` return annotation does not convert a directly returned `dict` into a response: return an explicit response object. A successful text-only response does not satisfy a declared typed output contract.

Ordinary handlers return `McpResponse` or a list/tuple of those objects; complete protocol responses are also accepted when they satisfy the method and its validation. At most one structured result may be present among the contents. See [responses and content](/en/mcp/responses-and-content) for images, audio, links, metadata and progress.

## Services in the constructor and method

The dispatcher constructs tools through the current application's container and resolves `handle()` dependencies separately. This complete component set illustrates constructor and method injection. Integrate the services and methods into your own components, retaining the rest of the published server; its minimal `DemoServer` is an alternative example declaration, not a replacement for the application's server file.

```python
from orionis.mcp import (
    McpResponse,
    Prompt,
    PromptArgument,
    Resource,
    Server,
    Tool,
)
from orionis.schemas import Schema


class GreetingService:
    """Build greetings independently of the MCP transport."""

    def greet(self, name: str) -> str:
        """
        Build a greeting for the supplied name.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.

        Returns
        -------
        str
            Greeting text.
        """
        return f"Hello, {name}!"


class NameFormatter:
    """Normalize names before constructing greetings."""

    def normalize(self, name: str) -> str:
        """
        Remove surrounding whitespace from a name.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.

        Returns
        -------
        str
            Normalized name.
        """
        return name.strip()


class GreetInput(Schema):
    """Declare the name supplied by the MCP client."""

    name: str


class GreetTool(Tool[GreetInput, str]):
    """Return a typed greeting for a supplied name."""

    name = "greet"
    description = "Return a greeting."

    def __init__(self, greetings: GreetingService) -> None:
        """
        Store the injected greeting service.

        Parameters
        ----------
        greetings : GreetingService
            Service used to construct greetings.

        Returns
        -------
        None
            Retain the service for this component instance.
        """
        self.greetings = greetings

    async def handle(
        self,
        payload: GreetInput,
        names: NameFormatter,
    ) -> McpResponse:
        """
        Return the validated greeting as structured content.

        Parameters
        ----------
        payload : GreetInput
            Validated arguments supplied by the MCP client.
        names : NameFormatter
            Service used to normalize the supplied name.

        Returns
        -------
        McpResponse
            Typed greeting response.
        """
        name = names.normalize(payload.name)
        return McpResponse.structured(self.greetings.greet(name))


class GreetingResource(Resource):
    """Read a greeting from a declared URI template."""

    name = "greeting"
    uri_template = "demo://greetings/{name}"
    mime_type = "text/plain"

    def __init__(self, greetings: GreetingService) -> None:
        """
        Store the injected greeting service.

        Parameters
        ----------
        greetings : GreetingService
            Service used to construct greetings.

        Returns
        -------
        None
            Retain the service for this component instance.
        """
        self.greetings = greetings

    def handle(self, name: str, names: NameFormatter) -> McpResponse:
        """
        Read a greeting for the requested name.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.
        names : NameFormatter
            Service used to normalize the supplied name.

        Returns
        -------
        McpResponse
            Text resource for the requested URI.
        """
        return McpResponse.text(self.greetings.greet(names.normalize(name)))


class GreetingPrompt(Prompt):
    """Build reusable greeting messages."""

    name = "greeting"
    arguments = (PromptArgument(name="name", required=True),)

    def __init__(self, greetings: GreetingService) -> None:
        """
        Store the injected greeting service.

        Parameters
        ----------
        greetings : GreetingService
            Service used to construct greetings.

        Returns
        -------
        None
            Retain the service for this component instance.
        """
        self.greetings = greetings

    async def handle(self, name: str, names: NameFormatter) -> McpResponse:
        """
        Build a user message from the normalized greeting.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.
        names : NameFormatter
            Service used to normalize the supplied name.

        Returns
        -------
        McpResponse
            User message containing the greeting.
        """
        greeting = self.greetings.greet(names.normalize(name))
        return McpResponse.text(greeting).asUser()


class DemoServer(Server):
    """Publish the greeting tool, resource and prompt."""

    name = "Demo"
    tools = (GreetTool,)
    resources = (GreetingResource,)
    prompts = (GreetingPrompt,)
```

`greetings` is resolved while constructing the component; `names` is resolved when invoking the method. These concrete classes require no additional binding. The client sends only `{"name": "Ada"}`: `names` is not part of the payload or JSON Schema. A payload key cannot replace an injected service with the same name. A handler receives at most one typed payload, whose annotation must match the declared input contract.

The resource and prompt demonstrate the same constructor and method injection. URI variables and prompt arguments are supplied by name; they are not tool input schemas. Services and `McpRequest` can also be injected into typed hooks. For abstract contracts and shared lifetimes, see the [service container](/en/application/container/bindings-and-invocation).

### Request context

`McpRequest` exposes `id`, `method`, `server_id`, `transport`, `arguments`, `params`, `meta`, `uri`, `uri_variables`, `input_responses`, `request_state`, `identity`, `authentication` and `clientCapabilities`. `McpContext` is an alias for `McpRequest`. On HTTP, `native_request` holds the underlying Orionis `Request`. STDIO leaves it as `None`. Context mappings are immutable snapshots, including nested values. Capabilities belong to the current request. Read `request.clientCapabilities.get("extensions", {})` inside a handler to inspect its advertised extensions.

An HTTP `Request` parameter resolves only on the HTTP transport; use `McpRequest` for components shared with STDIO. Parameters without a valid source fail during compilation. Handlers cannot accept `*args` or `**kwargs`. Defaults on ordinary parameters are used as defaults; they do not declare additional tool arguments outside the input contract.

Instances are also built during listings to check visibility. Avoid business side effects in constructors and previous-call state in singleton services.

```python
from orionis.mcp import McpRequest


def client_extensions(request: McpRequest):
    return request.clientCapabilities.get("extensions", {})
```

## Visibility and authorization

The optional hooks are `shouldRegister()` and `authorize()`. The first decides whether a component is available; the second decides whether the identity may access it. Both run during listing and direct invocation:

```python
from orionis.mcp import McpRequest, McpResponse, Tool
from orionis.schemas import Schema


class PrivateInput(Schema):
    """Declare the message supplied by the MCP client."""

    message: str


class PrivateTool(Tool[PrivateInput]):
    """Restrict the message tool to authenticated callers."""

    name = "private-message"

    def shouldRegister(self, request: McpRequest) -> bool:
        """
        Expose this tool only to authenticated callers.

        Parameters
        ----------
        request : McpRequest
            Current MCP call and its trusted execution context.

        Returns
        -------
        bool
            Whether an authenticated identity is available.
        """
        return request.identity is not None

    async def authorize(self, request: McpRequest) -> bool:
        """
        Require an authenticated identity for access.

        Parameters
        ----------
        request : McpRequest
            Current MCP call and its trusted execution context.

        Returns
        -------
        bool
            Whether the current caller may access the primitive.
        """
        return request.identity is not None

    async def handle(self, payload: PrivateInput) -> McpResponse:
        """
        Return the message after access checks pass.

        Parameters
        ----------
        payload : PrivateInput
            Validated arguments supplied by the MCP client.

        Returns
        -------
        McpResponse
            Text response containing the validated message.
        """
        return McpResponse.text(payload.message)
```

Add `PrivateTool` to the server and configure real transport authentication to obtain an identity. This example requires an identity, but an operation on accounts or documents must also check the specific permission through application services.

When `shouldRegister()` returns false, the component is omitted from listings and direct invocation reports unknown or unavailable. When `authorize()` returns false, it is also omitted from listings, but direct invocation is rejected for authorization. Hiding a tool does not leave an unchecked direct-access path.

### Enforce application permissions

The identity-only example above establishes no application permission requirement. For a private operation, use the [shared report access service and complete tool](/en/mcp/http-and-clients#mcp-component-authorization): return the effective permission decision from `authorize()`. The service checks the framework's `McpRequest.authentication` snapshot, intersecting identity permissions with PAT/JWT abilities; client metadata is never authority.

Hooks execute before validating tool arguments, including during listing. Use context/services there, not a typed payload. Do not return `await Auth.authorize(...)`: it returns `None` on success and raises exceptions; use a boolean query. An ID-dependent resource policy belongs after validated input, before accessing the record, and can explicitly raise `McpAuthorizationException` on denial. The full walkthrough explains its error/stream behavior.

Use the boolean check in your MCP hook. The second function illustrates the exception-based check in a separate authenticated HTTP action.

```python
from orionis.mcp import McpRequest
from orionis.support.facades import Auth

async def authorize(self, request: McpRequest) -> bool:
    return request.identity is not None and await Auth.can("reports.read")

async def report_status():
    await Auth.authorize("reports.read")
    return {"available": True}
```

## Metadata and annotations

| Field | Use |
| --- | --- |
| `name` | Stable public identifier. If omitted, the class name loses its `Tool` suffix and becomes kebab-case. |
| `title`, `description` | Display name and operation description for clients. |
| `icons`, `meta`, `cache` | Icons, additional metadata and declared freshness; `cache` does not memoize server results. |
| `annotations` | `ToolAnnotations` with `title`, `read_only`, `destructive`, `idempotent` and `open_world`. |

Explicit names accept `[A-Za-z0-9_.-]{1,128}`. Duplicate names in a tool catalog fail compilation. Annotations are client hints: `read_only=True` does not prevent writes and `idempotent=True` does not implement deduplication. Enforce those guarantees in your services. To expose a large collection through search and execution tools, see `ToolCatalog` in [advanced workflows](/en/mcp/advanced-workflows).

## Errors and validation

- Arguments violating the contract return a tool result with `isError: true` and the safe message `Invalid tool arguments`; `handle()` is not executed.
- For an expected business failure, return `McpResponse.error("safe message")`. Error results do not have to satisfy the success output schema.
- An unexpected handler or output failure is reported and returns `isError: true` with `Tool execution failed`, without exposing a traceback.
- An unknown name, authorization problem or invalid JSON-RPC envelope belongs to the protocol layer; it differs from a tool result with `isError`.

The [HTTP guide](/en/mcp/http-and-clients) shows how clients distinguish `error` from `result.isError`.

## Check the contract without a network server

Save this native case as `tests/mcp/test_greeting_tool.py`, using `DemoServer` from either complete example. It uses the existing application's container and bindings:

```python
"""Test the declared greeting tool with the current application's bindings."""

from app.mcp.servers.demo_server import DemoServer
from orionis.test import TestCase


class TestGreetingTool(TestCase):
    """Exercise the greeting contract inside the native application runner."""

    async def testGreeting(self) -> None:
        """Invoke the declared tool through the application's MCP test client.

        Returns
        -------
        None
            Assert the structured and text forms of the successful response.
        """
        client = await self.mcp(DemoServer)
        result = await client.tool("greet", {"name": "Ada"})
        result.assertOk()
        self.assertEqual(result.message["result"]["structuredContent"], "Hello, Ada!")
        result.assertTextContains("Hello, Ada!")
```

```shell
uv run orionis tests --start-dir tests/mcp --file-pattern test_greeting_tool.py --no-panel
```

`self.mcp()` traverses decoding, scopes, invocation and JSON-RPC serialization using the application already booted by the native runner. Do not create a separate `Container` or application for this check. See the [MCP testing guide](/en/mcp/testing) for application-specific bindings. This case does not verify HTTP authentication or external client compatibility.
