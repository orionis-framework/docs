---
title: "Servers and routes"
description: "Create MCP servers, register multiple endpoints and handles, and organize components with the Orionis generators."
editUrl: true
lastUpdated: false
---

An MCP server declares the tools, resources and prompts that your application offers to a client. Orionis compiles that declaration and publishes it over HTTP or STDIO. The server does not run a language model: the client discovers its capabilities and decides which operations to request.

## Generate a server declaration

Extend the `Server` declaration already published by your application. When you need an additional declaration and the target module is free, this generator is an optional helper inside the same project:

```bash
uv run orionis make:mcp-server demo
```

The command creates `app/mcp/servers/demo_server.py` with the `DemoServer` class. This is the generated template:

```python
from orionis.mcp import Server

class DemoServer(Server):
    """Expose application tools, resources and prompts through MCP."""

    name = "DemoServer"
    version = "1.0.0"
    instructions = "Describe the capabilities of this server."
    tools = ()
    resources = ()
    prompts = ()
```

`name` identifies the implementation to clients; `version` is **your server's** version, not the MCP protocol revision. `instructions` explains how to use its capabilities. The tuples contain component classes, not instances or string import paths. Generating the file does not register it automatically.

The `name` argument is required. This generator has no transport, authentication or overwrite flags; `-h`/`--help` displays help. The other generators share these naming rules:

| Command | Default destination | Class and file suffix |
| --- | --- | --- |
| `make:mcp-server demo` | `app/mcp/servers/demo_server.py` | `DemoServer` / `_server.py` |
| `make:mcp-tool greet` | `app/mcp/tools/greet_tool.py` | `GreetTool` / `_tool.py` |
| `make:mcp-resource greeting` | `app/mcp/resources/greeting_resource.py` | `GreetingResource` / `_resource.py` |
| `make:mcp-prompt greeting` | `app/mcp/prompts/greeting_prompt.py` | `GreetingPrompt` / `_prompt.py` |

These destinations use the configured MCP application paths. Nested names are supported: `make:mcp-tool support/find_ticket` creates `app/mcp/tools/support/find_ticket_tool.py` and `FindTicketTool`. Directories are created automatically. Filenames are lowercased and class names are formed from underscore-separated words; CamelCase input is not automatically converted to snake_case. An existing matching suffix is not added twice. Absolute paths, empty segments, `.` and `..`, and components incompatible with a module name are rejected. Existing files produce an error and are preserved; there is no `--force` option.

<a id="a-complete-first-mcp-application"></a>

## A complete greeting server inside the application

The following complete declaration groups the greeting components in one module. Use it for a new, unused example module or integrate its classes into your existing MCP modules. Preserve the application's other components, registration keys and access policy; do not replace a server file that already publishes business operations.

```python
from orionis.mcp import McpResponse, Prompt, PromptArgument, Resource, Server, Tool
from orionis.schemas import Schema


class GreetInput(Schema):
    """Declare the name supplied by the client."""

    name: str


class GreetTool(Tool[GreetInput, str]):
    """Return a typed greeting."""

    name = "greet"
    description = "Return a greeting."

    async def handle(self, payload: GreetInput) -> McpResponse:
        """
        Greet the person identified by the validated payload.

        Parameters
        ----------
        payload : GreetInput
            Validated name supplied by the client.

        Returns
        -------
        McpResponse
            Greeting matching the declared string output.
        """
        return McpResponse.structured(f"Hello, {payload.name}!")


class GreetingResource(Resource):
    """Expose a greeting through a URI template."""

    name = "greeting"
    uri_template = "demo://greetings/{name}"
    mime_type = "text/plain"

    async def handle(self, name: str) -> McpResponse:
        """
        Read the greeting selected by the URI.

        Parameters
        ----------
        name : str
            Name extracted from the resource URI.

        Returns
        -------
        McpResponse
            Text content for the requested resource.
        """
        return McpResponse.text(f"Hello, {name}!")


class GreetingPrompt(Prompt):
    """Build a reusable greeting instruction."""

    name = "greeting"
    arguments = (PromptArgument(name="name", required=True),)

    async def handle(self, name: str) -> McpResponse:
        """
        Build a user message for the requested name.

        Parameters
        ----------
        name : str
            Required argument supplied by the client.

        Returns
        -------
        McpResponse
            User message containing the greeting instruction.
        """
        return McpResponse.text(f"Greet {name} in a friendly way.").asUser()


class DemoServer(Server):
    """Publish the greeting tool, resource and prompt."""

    name = "Demo"
    instructions = "Use the greeting components to welcome a user."
    tools = (GreetTool,)
    resources = (GreetingResource,)
    prompts = (GreetingPrompt,)
```

The `greet` tool receives `{"name": "Ada"}` and returns the JSON value `"Hello, Ada!"`. Read the resource at `demo://greetings/Ada`. The `greeting` prompt produces a user message asking to greet Ada. Tool, resource and prompt names belong to separate catalogs.

### Register the server

In `routes/ai.py`:

```python
from app.mcp.servers.demo_server import DemoServer
from orionis.support.facades import Mcp

Mcp.web("/mcp/demo", DemoServer)
Mcp.local("demo", DemoServer)
```

In the existing `bootstrap/app.py` configuration, include `ai="routes/ai.py"` in `app.withRouting(...)` before `app.create()`. Preserve the other arguments your application already uses. The minimal registration is:

```python
app.withRouting(
    ai="routes/ai.py",
)
```

`Mcp.web()` creates a **POST** route with API semantics and returns a fluent route. `Mcp.local()` registers a STDIO handle and does not create a URL. Always import `Mcp` from `orionis.support.facades`. MCP registration uses `Mcp.web()`, not a `Route.mcp` method.

During startup, the MCP provider calls `Mcp.finalizeRoutes()` through the manager to index final paths after group prefixes have been applied. Each normalized HTTP endpoint must be fixed and unique. If two declarations resolve to the same path, correct the registrations before serving requests. This operation belongs to route setup. Ordinary request handlers can rely on the [built-in dispatcher](/en/mcp/http-and-clients#mcp-dispatch).

Use the AI file your application's bootstrap already loads; Slim MCP commonly uses `routes/ai.py`. Only if the application genuinely lacks that context and needs MCP registration, the optional `bootstrap:ai` helper can connect it. Keep existing transports and server declarations.

For HTTP, the existing application process serves the registered MCP path after its normal reload. Use its current origin and endpoint, with any deployment prefix. [HTTP and clients](/en/mcp/http-and-clients) provides optional wire checks with the required headers and JSON-RPC; opening an MCP URL with browser GET does not list tools.

For STDIO, use `uv run orionis mcp:start demo`. The client must launch the process from the application root and communicate through its standard input and output; see [STDIO and configuration](/en/mcp/stdio-and-configuration).

Merge this into the corresponding steps of your existing bootstrap, keeping the other settings and a single application creation call.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.withRouting(ai="routes/ai.py")
    return app.create()
```

For an isolated route test, finalize the paths after registering all groups. The normal bootstrap handles this automatically.

```python
from orionis.support.facades import Mcp


def finalize_test_routes():
    Mcp.finalizeRoutes()
    return Mcp.servers()
```

### Protect a registered HTTP server

`Mcp.web()` does not require credentials automatically. On the existing registration, select `.authGuard("token")` and `AuthenticateTokenMiddleware` for PAT, or `.authGuard("jwt")` and `AuthenticateJwtMiddleware` for an enabled JWT profile. Do not duplicate the path or replace the application's global guard. The [complete private-server example](/en/mcp/http-and-clients#mcp-authentication) also checks permissions inside the three primitive types. An HTTP middleware policy does not transfer to `Mcp.local()`.

Replace the earlier web registration if this endpoint requires a token.

```python
from app.mcp.servers.demo_server import DemoServer
from orionis.support.facades import Mcp
from orionis.auth.middleware import AuthenticateTokenMiddleware

Mcp.web("/mcp/demo", DemoServer).authGuard("token").middleware(AuthenticateTokenMiddleware)
```

## Multiple servers in one application

Each endpoint or handle explicitly binds to a `Server` class. To add another catalog, create `app/mcp/servers/support_server.py`:

```python
from app.mcp.servers.demo_server import GreetTool
from orionis.mcp import Server


class SupportServer(Server):
    """Publish the greeting tool for support clients."""

    name = "Support"
    instructions = "Welcome users contacting support."
    tools = (GreetTool,)
```

The following block shows the resulting inventory when both servers are needed. Keep existing `DemoServer` registrations exactly once and add only the missing `SupportServer` entries to the configured AI file, after checking that their paths, names and handles are free. Preserve the application's other registrations and access middleware:

```python
from app.mcp.servers.demo_server import DemoServer
from app.mcp.servers.support_server import SupportServer
from orionis.support.facades import Mcp

Mcp.web("/mcp/demo", DemoServer).name("mcp.demo")
Mcp.web("/mcp/support", SupportServer).name("mcp.support")

Mcp.local("demo", DemoServer)
Mcp.local("support", SupportServer)
```

`/mcp/demo` publishes the three example components; `/mcp/support` publishes only the tool. A client's `DEMO_MCP` and `SUPPORT_MCP` labels do not need to match `Server.name` or a STDIO handle. Reusing a tool class in different servers is supported; each server retains its catalog and context. The `demo` and `support` local handles are independent of the HTTP URLs.

Endpoints must be fixed paths: they cannot contain `{...}` parameters, query strings or fragments. To separate servers, use `/mcp/demo` and `/mcp/support`, for example, instead of a parameterized `/mcp/{server}` endpoint. Duplicate HTTP addresses or STDIO handles fail at registration. Handles contain 1–128 characters, start with a letter or digit, and accept only letters, digits, dots, `_` and `-`.

Separating registrations by domain is optional. If the application needs that organization, move each declaration to its destination file once and update the existing `withRouting()` call. The following list illustrates those two destinations; retain every other AI file and routing argument the application already uses:

```python
app.withRouting(
    ai=["routes/mcp/demo.py", "routes/mcp/support.py"],
)
```

Each file imports its classes and registers its own servers. Remove the moved declarations from their former module so they are not registered twice. Creating a directory does not automatically discover its contents: the `withRouting()` list determines which modules are loaded.

## Inspect registration and organize components

These inventory commands are optional checks against the application's existing registrations:

```bash
uv run orionis mcp:list
uv run orionis route:list
```

`mcp:list` shows the transport, endpoint or handle, and server class; it does not start transports or list internal tools. `route:list` shows HTTP routes, including MCP POST routes. STDIO handles appear only in the MCP inventory. You can also request `--help` for each command.

When splitting the example, place each class in its component's generated file and update the declaration:

```python
from app.mcp.prompts.greeting_prompt import GreetingPrompt
from app.mcp.resources.greeting_resource import GreetingResource
from app.mcp.tools.greet_tool import GreetTool
from orionis.mcp import Server


class DemoServer(Server):
    """Assemble greeting components from their own modules."""

    name = "Demo"
    instructions = "Use the greeting components to welcome a user."
    tools = (GreetTool,)
    resources = (GreetingResource,)
    prompts = (GreetingPrompt,)
```

`GreetInput` can stay next to `GreetTool`. The [Tools](/en/mcp/tools), [Resources](/en/mcp/resources) and [Prompts](/en/mcp/prompts) guides develop those files, hooks and contracts. Do not register duplicate declarations from both the single-file example and the separate component organization.

For application integrations that need the inventory, `Mcp.servers()` synchronously returns a tuple of `(transport, address, server_class)` entries. `Mcp.getWebServer(path)` and `Mcp.getLocalServer(name)` return compiled metadata and raise `KeyError` for unknown registrations. The framework manages dispatch, transport and shutdown through the application's lifecycle.

```python
from orionis.support.facades import Mcp


def server_inventory():
    return Mcp.servers(), Mcp.getWebServer("/mcp/demo"), Mcp.getLocalServer("demo")
```

## Server and request lifecycle

```mermaid
flowchart TD
    accTitle: MCP registration and request lifecycle
    accDescr: The application compiles servers, receives requests and executes components in a scope retained during streams.
    A["Startup"] --> B["Load routes/ai.py"]
    B --> C["Compile Server and contracts"]
    C --> D["Register endpoint or handle"]
    D --> E["MCP request"]
    E --> F["Scope and context"]
    F --> G["Build component and check access"]
    G --> H["Validate arguments and invoke"]
    H --> I["Normalize response"]
    I --> J["Close scope"]
```

The manager compiles once per server class and application instance. It validates names, URIs, contracts and metadata, then retains immutable catalogs. The dispatcher resolves components through the container in each operation's scope, preserving the normal lifetimes of registered dependencies. The HTTP kernel, STDIO transport or test client opens that scope before dispatch. The dispatcher evaluates `shouldRegister()` and `authorize()` when present, validates arguments and invokes the handler. Streaming requests retain their scope until completion or cancellation.

Components are also built when evaluating their visibility in listings. Constructors should therefore prepare collaborators and avoid business side effects such as sending emails or writing domain records.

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

### Services in the constructor and method

Injection applies to `Tool`, `Resource` and `Prompt` classes, both in `handle()` and in their typed hooks. `Server` is the static declaration grouping them. See the [complete injection example](/en/mcp/tools#services-in-the-constructor-and-method), including resource and prompt variants. `McpRequest` represents the MCP call; an HTTP `Request` dependency is available only on the HTTP transport.

## Server metadata and capabilities

| Attribute | Purpose |
| --- | --- |
| `name`, `version` | Implementation name and version; both must be nonempty. |
| `title`, `description`, `website_url`, `icons` | Server presentation. Icons are `Icon` declarations; sources accept HTTPS or `data:` URIs. |
| `instructions` | Usage instructions returned during discovery. |
| `tools`, `resources`, `prompts` | Tuples of classes forming the catalogs. `tools` also accepts `ToolCatalog` groups, described in advanced workflows. |
| `list_changed = False` | Set to `True` to advertise changes to present catalogs. It does not automatically detect data changes. |
| `resource_subscriptions = False` | Set to `True` to enable resource subscriptions. Corresponding notifications must be published explicitly. |
| `cache` | Default `CacheHint()`: zero TTL and private scope. Declares freshness to clients; it does not cache server results. |
| `extensions` | Explicit `McpExtension` declarations; receiving an extension name from a client does not enable arbitrary extensions. |

Only capabilities backed by registered components are advertised. A resource or prompt `complete()` method enables completions. Notifications, extensions and grouped catalogs are covered by [advanced workflows](/en/mcp/advanced-workflows).

Use a completion request for the resource from the resources guide.

```python
from orionis.mcp import McpRequest
from app.mcp.resources.greeting_resource import GreetingResource


def suggest_names(request: McpRequest):
    return GreetingResource().complete(request)
```
