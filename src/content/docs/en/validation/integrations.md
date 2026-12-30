---
title: "Schemas across HTTP, MCP, and Realtime"
description: "Run complete HTTP, MCP, Realtime and WebSocket examples while respecting each adapter's input and output validation boundary."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


A schema describes data, not a transport. Adapters decide where input comes from, which validation runs and how failures reach the client. A type annotation in a direct Python call does not activate those adapters.

## A shared contract

Use the [current application](/en/validation#validation-demo) with Orionis. These examples use synthetic email data and no accounts or database. Create the indicated directories when missing, and preserve existing route registrations.

Save `app/http/schemas/contact_schema.py`:

```python
"""Define a contact contract shared by several transport adapters."""

from orionis.schemas import Schema
from orionis.schemas.constraints import Email
from orionis.schemas.fields import Field


class ContactSchema(Schema, forbid_unknown_fields=True):
    """Require a valid email without creating or authenticating an account."""

    email: Field[str, Email(message="Use a valid email address.")]
```

`{"email":"ada@example.com"}` passes; `{"email":"invalid"}` fails the `Email` rule. This file follows the HTTP schema convention, but its class is reusable from a tool, hub or service.

## What each entry point integrates

| Context | Input | Output and failure boundary |
| --- | --- | --- |
| HTTP action/function | Body from `Request.data()`, automatically validated for a concrete Schema parameter. | Direct Schema return is validated; invalid input `422` JSON or WEB redirect, invalid output `500`. |
| MCP tool | Declared `Tool` input from the JSON-RPC tool `arguments`. | Declared structured output is validated, including streamed results; tool errors use MCP `isError`, not HTTP field-error responses. |
| Realtime `@remote` | Client `args`/`kwargs`, strict conversion and nested Schema rules. | Output is serialized, without automatic output-schema validation. Invocation failure has a protocol error code. |
| Plain WebSocket | Handler owns message reception and explicitly validates. | `sendJson(schema)` serializes; handler defines its own error envelope. |
| Command/service/job | Caller selects data and explicitly awaits the validator. | The consumer owns persistence, output and error handling. |

These validation paths honor `Coerce()` where declared. It does not make unrelated values permissive or cause every annotation to read an HTTP request. [Coercion](/en/validation/declaring-schemas#field-coercion) · [Errors and paths](/en/validation/validation-and-errors).

## HTTP: functions and controllers

Append this complete function and registration to `routes/api.py`:

```python
"""Register a schema-validated API function for contact previews."""

from app.http.schemas.contact_schema import ContactSchema
from orionis.support.facades import Route


async def preview_contact(payload: ContactSchema) -> ContactSchema:
    """Return a contact validated as both HTTP input and HTTP output.

    Parameters
    ----------
    payload : ContactSchema
        Contact obtained from the HTTP body by the container.

    Returns
    -------
    ContactSchema
        The validated demonstration contact.
    """
    return payload


Route.post("/api/validation/contacts", preview_contact)
```

For an optional check, use the application’s current server, origin and credentials. POST JSON to `/api/validation/contacts` with `Content-Type: application/json` and `Accept: application/json`. A valid email returns the contact with `200`; an invalid email returns `422` with an `errors.email` entry whose rule is `email`. A query-string email does not substitute for the body.

For a controller use the same parameter annotation on an action, registered as `[ControllerClass, "method"]`. The [complete HTTP chapter](/en/validation/controllers-and-http) provides a standard-library client, controller modules, output checks and a browser form with CSRF.

```python
from app.http.schemas.contact_schema import ContactSchema
from orionis.schemas.validator import Schema as Validator

payload = await request.data()
contact = await Validator.validate(payload, ContactSchema)
print(contact.toDict().keys())
```

## MCP: tool input and output

Save this complete module as `app/mcp/servers/contact_server.py`:

```python
"""Declare normal and streamed MCP results with native schema contracts."""

from collections.abc import AsyncIterator
from typing import ClassVar

from app.http.schemas.contact_schema import ContactSchema
from orionis.mcp import McpResponse, Server, Tool


class ContactTool(Tool[ContactSchema, ContactSchema]):
    """Preview one contact through declared input and output schemas."""

    name: ClassVar[str] = "contact-preview"

    async def handle(self, payload: ContactSchema) -> McpResponse:
        """Return structured content for output validation.

        Parameters
        ----------
        payload : ContactSchema
            Validated tool arguments.

        Returns
        -------
        McpResponse
            Structured contact content.
        """
        return McpResponse.structured(payload)


class ContactStreamTool(Tool[ContactSchema, ContactSchema]):
    """Yield one structured contact through the same validation contract."""

    name: ClassVar[str] = "contact-stream"

    async def handle(self, payload: ContactSchema) -> AsyncIterator[McpResponse]:
        """Yield structured content checked by the dispatcher.

        Parameters
        ----------
        payload : ContactSchema
            Validated tool arguments.

        Yields
        ------
        McpResponse
            One finite structured result.
        """
        yield McpResponse.structured(payload)


class ContactServer(Server):
    """Publish the contact validation demonstrations."""

    name: ClassVar[str] = "Contact validation"
    tools: ClassVar[tuple[type[Tool], ...]] = (ContactTool, ContactStreamTool)
```

`Tool[ContactSchema, ContactSchema]` declares both contracts. `handle` receives the validated `arguments` object, not the full JSON-RPC envelope. Its return annotation does not replace the declared output contract. Structured output uses `McpResponse.structured(...)`; returning a bare Schema is not this tool's response API.

To expose the server, append to `routes/ai.py`:

```python
"""Register contact demonstrations in the application's AI route file."""

from app.mcp.servers.contact_server import ContactServer
from orionis.support.facades import Mcp


Mcp.local("contacts", ContactServer)
Mcp.web("/mcp/validation", ContactServer)
```

Keep `ai="routes/ai.py"` in the existing `app.withRouting(...)` call. MCP authorization/registration policy is separate from schema validation. Use a protected deployment policy for real data; this local sample only previews synthetic input. See [MCP transports](/en/mcp/stdio-and-configuration) before connecting an external client.

In `bootstrap/app.py` retain the existing routing entries and include the AI route file before creating the application.

```python
app.withRouting(api="routes/api.py", ai="routes/ai.py")
```

### Run a native MCP check without sockets

Save `app/console/commands/docs_try_validation_mcp_command.py`. This test client uses the real dispatcher, protocol serialization and a scope for each call. It does not test a network proxy or STDIO process:

```python
"""Exercise schema-aware MCP dispatch without opening a transport socket."""

from app.mcp.servers.contact_server import ContactServer
from orionis.foundation.contracts.application import IApplication
from orionis.test import McpTestClient
from orionis.console.base import BaseCommand


async def main(app: IApplication) -> None:
    """Check normal, streamed and rejected tool arguments.

    Parameters
    ----------
    app : IApplication
        Current booted application supplying dispatcher dependencies.

    Returns
    -------
    None
        Print the protocol outcomes without requiring an HTTP MCP client.
    """
    client = McpTestClient(app, ContactServer)
    for name in ("contact-preview", "contact-stream"):
        result = await client.tool(name, {"email": "ada@example.com"})
        result.assertOk()
        content = result.message["result"]["structuredContent"]
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"{name}={content['email']}")  # noqa: T201
    invalid = await client.tool("contact-preview", {"email": "invalid"})
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"invalid_is_error={invalid.message['result']['isError']}")  # noqa: T201
    invalid.assertTextContains("Invalid tool arguments")


class DocsTryValidationMcpCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-validation-mcp"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Run the example inside the current application runtime.

        Parameters
        ----------
        app : IApplication
            Current application supplied by the container.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main(app)
        return 0
```

```shell
uv run orionis docs:try-validation-mcp
```

```text
contact-preview=ada@example.com
contact-stream=ada@example.com
invalid_is_error=True
```

Run the native command from the application root. `McpTestClient` uses the injected application container and its current services without booting a second application or opening another listener.

| Failure | Tool result |
| --- | --- |
| Invalid input | `isError: true`, text `Invalid tool arguments`; handler does not run. |
| Invalid declared structured output | `isError: true`, text `Tool execution failed`. |

For a streaming tool, the dispatcher validates structured results while normalizing the stream. Do not assume that declaring `AsyncIterator[...]` makes arbitrary yielded content trusted or that every stream is finite. The sample yields once and the test consumes that finite exchange. Transport/protocol failures and access rejection have their own JSON-RPC handling.

### Collections and other MCP types

Current MCP conversion also traverses Orionis Schema rules inside supported collections, nullable contracts and ordinary `msgspec.Struct` wrappers. The rule is **not** limited to a root Schema class. For example, a declared output `list[ContactSchema]` still checks the child email rules. Choose a root object Schema with `contacts: list[ContactSchema]` when an object-shaped contract is clearer for clients. Input declarations must satisfy the tool compiler's object-shape requirements.

Prompts use `PromptArgument` text arguments and resources use URI variables. Neither automatically binds a tool input Schema. Explicitly validate their application data where needed. Serializing a schema in resource/prompt content does not create an automatic typed tool-output contract.

## Realtime: typed hub parameters

Save `app/realtime/hubs/contact_hub.py`:

```python
"""Declare schema-aware Realtime operations with explicit output checking."""

from app.http.schemas.contact_schema import ContactSchema
from orionis.realtime import Hub, remote
from orionis.schemas.validator import Schema as Validator


class ContactHub(Hub):
    """Preview validated contacts through a remote method."""

    @remote
    async def preview(self, payload: ContactSchema) -> ContactSchema:
        """Check produced data explicitly before returning a Realtime result.

        Parameters
        ----------
        payload : ContactSchema
            Invocation argument validated before this method runs.

        Returns
        -------
        ContactSchema
            Contact explicitly revalidated for the published result.
        """
        return await Validator.validate(payload, ContactSchema)
```

`@remote` exposes the method. Its `payload` is converted from client `args`/`kwargs`, including Schema rules and marked coercion; it does not come from `Request.data()`. Container services resolve separately from client data. Missing/duplicate/unknown method arguments are `invalid_arguments`; rejected typed data or Schema rules are `validation_error`.

The method explicitly validates its produced result: Realtime serializes a returned Schema but does not automatically validate it based on `-> ContactSchema`. Permission to invoke and permission to access a record remain application policies, independently of valid input.

## WebSocket: validate the message explicitly

Append this complete module content to `routes/websocket.py`. It registers both the hub and a plain WebSocket handler:

```python
"""Register Realtime and plain WebSocket contact validation routes."""

from app.http.schemas.contact_schema import ContactSchema
from app.realtime.hubs.contact_hub import ContactHub
from orionis.http import WebSocket, WebSocketDisconnected
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.validator import Schema as Validator
from orionis.support.facades import Route


async def contact_socket(socket: WebSocket) -> None:
    """Validate one decoded WebSocket message and close the connection.

    Parameters
    ----------
    socket : WebSocket
        Active connection whose messages the handler owns.

    Returns
    -------
    None
        Send a validated contact or a controlled error and release the socket.
    """
    await socket.accept()
    try:
        data = await socket.receiveJson()
        try:
            payload = await Validator.validate(data, ContactSchema)
        except ValidationException as error:
            await socket.sendJson({"errors": error.errors})
        else:
            await socket.sendJson(payload)
    except WebSocketDisconnected:
        return
    except (TypeError, ValueError):
        await socket.sendJson({"message": "Invalid JSON message."})
    finally:
        await socket.close()


Route.hub("/realtime/validation", ContactHub)
Route.websocket("/ws/validation", contact_socket)
```

Keep `websocket="routes/websocket.py"` in bootstrap. The plain handler controls acceptance, JSON parsing, validation, sending and closure. Its error dictionary is **application-defined**; it is not an automatic HTTP error response. `sendJson(payload)` serializes the already validated object and does not itself validate it.

### Try both WebSocket boundaries in a browser

Append to `routes/web.py`:

```python
"""Serve the local browser client for validation transports."""

from orionis.http import HTMLResponse
from orionis.support.facades import Route, View


async def validation_transports() -> HTMLResponse:
    """Render the self-contained local WebSocket demonstration client.

    Returns
    -------
    HTMLResponse
        Browser page excluded from shared caches.
    """
    return await View.make(
        "validation.transports", headers={"Cache-Control": "no-store, private"},
    )


Route.get("/validation/transports", validation_transports)
```

Create `resources/views/validation/transports.html`. The page uses the browser's built-in WebSocket API; no Node.js package or frontend bundler is needed:

```html
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Validation transports</title></head>
<body>
  <h1>Validation transports</h1>
  <button id="hub-valid">Realtime valid</button>
  <button id="hub-invalid">Realtime invalid</button>
  <button id="ws-valid">WebSocket valid</button>
  <button id="ws-invalid">WebSocket invalid</button>
  <pre id="output" role="status"></pre>
  <script>
    const output = document.getElementById("output");
    function run(hub, email) {
      const url = new URL(hub ? "/realtime/validation" : "/ws/validation", location.href);
      url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
      const socket = new WebSocket(url);
      socket.onopen = () => {
        if (!hub) socket.send(JSON.stringify({ email }));
      };
      socket.onmessage = (event) => {
        const message = JSON.parse(event.data);
        if (hub && message.type === "ready") {
          socket.send(JSON.stringify({
            type: "invoke", id: "preview-1", target: "preview", args: [{ email }]
          }));
          return;
        }
        output.textContent += JSON.stringify(message) + "\n";
        socket.close(1000);
      };
      socket.onerror = () => {
        output.textContent += "Connection failed. Check the local server.\n";
      };
    }
    document.getElementById("hub-valid").onclick = () => run(true, "ada@example.com");
    document.getElementById("hub-invalid").onclick = () => run(true, "invalid");
    document.getElementById("ws-valid").onclick = () => run(false, "ada@example.com");
    document.getElementById("ws-invalid").onclick = () => run(false, "invalid");
  </script>
</body>
</html>
```

For an optional browser check, open `/validation/transports` on the current application’s server and origin, with any prefix declared by its existing route group, then press each button. `http://127.0.0.1:8000` is only a sample origin, not a required listener or port:

| Button | Result shown |
| --- | --- |
| Realtime valid | `completion` with `result: {"email":"ada@example.com"}`. |
| Realtime invalid | `completion` with `error: {"code":"validation_error","message":"Invocation failed"}`. |
| WebSocket valid | `{"email":"ada@example.com"}`. |
| WebSocket invalid | Application `errors.email` containing `rule: "email"`. |

Each button opens and closes a separate connection. Realtime waits for `ready` before sending the `invoke` envelope; the plain handler receives the contact object directly. Neither is an HTTP form submission or uses HTTP `422` to report an invocation's field errors. See [Realtime protocol](/en/realtime/protocol-and-streaming) for cancellation, streams, services and the maintained JavaScript client.

## Services and other asynchronous adapters

Within an async service, command or job, obtain your decoded data explicitly and execute `await Validator.validate(data, ContactSchema)`, importing the same alias from `orionis.schemas.validator`. A direct call requires its arguments; annotating a command parameter with a Schema does not automatically bind CLI options or job state.

Persistent jobs serialize supported primitive state/collections, not arbitrary Schema instances. Keep wire/job data compatible with that serializer and validate at the intended boundary. Use `await` inside application actions; the native runtime owns the event loop.
