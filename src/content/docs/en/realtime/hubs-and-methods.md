---
title: "Hubs, routes, and remote methods"
description: "Build Realtime hubs with WebSocket routes, typed arguments, schemas, dependency injection, and an explicit lifecycle."
editUrl: true
lastUpdated: false
---

A **Hub** groups operations the browser can invoke and events the server can send to clients. Orionis Realtime uses WebSocket as its transport and adds its own protocol, result correlation, groups, and streams.

The class extends `Hub`. Only instance methods decorated with `@remote` are exposed to clients; public methods without the decorator stay internal.

## Generating a hub with the CLI

Implement the operation in a hub belonging to your application. If you need a new class and its target file is free, the following generator is optional; an existing hub needs only the relevant method and its route registration.

```bash
uv run orionis make:realtime-hub chat
```

The only argument is the required `name`. With `chat` and the default application paths, the command creates `app/realtime/hubs/chat_hub.py` with this exact content:

```python
from orionis.realtime import Hub, remote

class ChatHub(Hub):
    """Group explicitly exposed realtime operations."""

    @remote
    async def echo(self, message: str) -> str:
        """
        Return the message supplied by the client.

        Parameters
        ----------
        message : str
            Validated text supplied by the realtime client.

        Returns
        -------
        str
            Original client message.
        """
        return message
```

`ChatHub` extends `Hub`. Its only remote operation is `echo`: it receives a validated `str` and returns the same text in a `completion`. The Realtime runtime handles acceptance and the connection lifecycle.

The generator creates missing directories. If the file exists, it reports an error and preserves it. See `uv run orionis make:realtime-hub --help` for the supported options. The [routes and lifecycle](/en/realtime/routing-and-lifecycle) chapter explains names, subdirectories and configurable output paths.

Naming the component `chat` does not generate a complete chat application: the stub adds no rooms, broadcasting or history. The [chat with rooms](/en/realtime/chat) extends this class to implement those operations.

### Register the generated class

Generating the file does not publish an endpoint or start connections. Add this registration to `routes/websocket.py`:

```python
from app.realtime.hubs.chat_hub import ChatHub
from orionis.support.facades import Route

Route.hub("/realtime/echo", ChatHub).name("realtime.echo")
```

Register the **class**, without constructing an instance. The `/realtime/echo` URL lets you test the stub without using the complete chat example's route.

Include the file in the existing `app.withRouting(websocket="routes/websocket.py", ...)` call in `bootstrap/app.py`, before `app.create()`. Keep its other arguments. [Routes and lifecycle](/en/realtime/routing-and-lifecycle) explains files, prefixes, parameters and connection middleware.

| `Route.hub` argument | Purpose |
|---|---|
| `path` | WebSocket URL, supporting the usual router converters. |
| `hub` | Class extending `Hub`. |
| `protocol` | Optional keyword-only argument: `"json"` by default, or `"msgpack"` for binary MessagePack. |

The protocol applies to the entire route; it is not negotiated per message and is separate from the browser WebSocket constructor's `protocols` argument. Orionis prepares hub methods while loading the kernel's handlers.

With the server running, connect a client to `/realtime/echo`. After receiving `ready`, send:

```json
{"type":"invoke","id":"echo-1","target":"echo","args":["Hola"]}
```

The result is:

```json
{"type":"completion","id":"echo-1","result":"Hola"}
```

The [JavaScript and TypeScript client guide](/en/realtime/javascript-client) shows how to wait for `ready` and correlate the response.

Include the WebSocket file once in the current bootstrap/app.py registration. Keep your other route files.

```python
app.withRouting(
    web="routes/web.py",
    api="routes/api.py",
    websocket="routes/websocket.py",
)
app.create()
```

### Customize a hub: aliases and defaults

To reproduce the next example, generate another component:

```bash
uv run orionis make:realtime-hub math
```

Use the following complete class for a new, unused `math_hub.py`, or integrate its `add()` operation into an existing application hub. Retain existing methods and adjust the registration if you choose another class name.

```python
from orionis.realtime import Hub, remote


class MathHub(Hub):
    """Expose a typed addition operation."""

    @remote(name="sum")
    async def add(self, first: int, second: int = 2) -> int:
        """Add the supplied integer arguments.

        Parameters
        ----------
        first : int
            First integer supplied by the client.
        second : int
            Second integer, using the declared default when omitted.

        Returns
        -------
        int
            Sum of the validated arguments.
        """
        return first + second
```

Add its route to `routes/websocket.py`:

```python
from app.realtime.hubs.math_hub import MathHub
from orionis.support.facades import Route

Route.hub("/realtime/math", MathHub).name("realtime.math")
```

Here the remote name is `sum` and the Python name is `add`. After receiving `ready`, the client sends:

```json
{"type":"invoke","id":"sum-1","target":"sum","args":[3]}
```

The response is `{"type":"completion","id":"sum-1","result":5}`: `second` keeps its default value. The following client examples use this `MathHub`.

## Arguments and accepted values

Annotate every remote parameter. Orionis separates client data from container services.

Synchronous and asynchronous instance methods are supported. Synchronous work runs on the event loop, so keep blocking work in an appropriate service or executor. Data supports `msgspec`-compatible types: scalars such as `str`, `int`, `float`, and `bool`; typed collections; enums; schemas/structures; and other supported types such as dates, `UUID`, or `Decimal`. Conversion and validation happen before the method executes. An HTTP body is not read to resolve an invocation.

Types are strict by default. Use `Coerce()` metadata explicitly on the field or parameter that needs conversion. Defaults are validated too, and a nullable annotation still needs an argument unless it has a default. Default values make arguments optional. Parameters after `*` can only be supplied through `kwargs`:

```python
from orionis.realtime import Hub, remote


class SearchHub(Hub):
    """Return a search request with its selected limit."""

    @remote
    async def search(
        self,
        term: str,
        *,
        limit: int = 10,
    ) -> dict[str, object]:
        """Return the search term and requested result limit.

        Parameters
        ----------
        term : str
            Client-supplied search term.
        limit : int
            Maximum result count supplied through keyword arguments.

        Returns
        -------
        dict[str, object]
            Search data returned as a protocol value.
        """
        return {"term": term, "limit": limit}
```

With `Route.hub("/realtime/search", SearchHub)`, a valid call is:

```json
{"type":"invoke","id":"search-1","target":"search","args":["Orionis"],"kwargs":{"limit":5}}
```

Do not repeat an argument in `args` and `kwargs`, omit required arguments, or send unknown names. Binding failures produce `invalid_arguments`; invalid types or rules produce `validation_error`.

## Validation with schemas

Use schemas to validate complete objects, including asynchronous rules. For example, save `app/realtime/profile_hub.py`:

```python
from orionis.realtime import Hub, remote
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength
from orionis.schemas.fields import Field


class ProfileInput(Schema, forbid_unknown_fields=True):
    """Describe a bounded display name."""

    display_name: Field[str, MinLength(2), MaxLength(40)]


class ProfileHub(Hub):
    """Validate and preview a profile."""

    @remote
    async def preview(self, profile: ProfileInput) -> dict[str, str]:
        """Return the validated preview value.

        Parameters
        ----------
        profile : ProfileInput
            Profile converted and validated before invocation.

        Returns
        -------
        dict[str, str]
            Selected connection or profile values.
        """
        return {"display_name": profile.display_name}
```

After registering `Route.hub("/realtime/profile", ProfileHub)`, send the object inside `args`:

```json
{"type":"invoke","id":"profile-1","target":"preview","args":[{"display_name":"Ada"}]}
```

Orionis converts the data and runs nested schema rules too. A failure terminates the invocation with `validation_error`; it does not produce an HTTP 422 JSON response or the HTML exception page. The public message is sanitized and does not include individual field errors. See [Validation](/en/validation) to define custom rules.

## Dependency injection

Orionis supports injection into the **hub constructor** and **`@remote` methods**. Use the constructor for a dependency shared by several operations; a method parameter declares a dependency needed by that action.

First create a concrete service in `app/services/message_formatter.py`:

```python
class MessageFormatter:
    """Normalize text supplied to preview operations."""

    def format(self, text: str) -> str:
        """Trim surrounding whitespace from the message.

        Parameters
        ----------
        text : str
            Client-supplied text to normalize.

        Returns
        -------
        str
            Normalized message text.
        """
        return text.strip()
```

This service can be built without additional configuration: it has no required dependencies that you need to register. Abstract contracts require a container binding to an implementation.

### Constructor and remote methods

Save the following hub in `app/realtime/hubs/preview_hub.py`. The two actions demonstrate each injection form separately:

```python
from app.services.message_formatter import MessageFormatter
from orionis.realtime import Hub, remote


class PreviewHub(Hub):
    """Demonstrate constructor and method injection."""

    __slots__ = ("_formatter",)

    def __init__(self, formatter: MessageFormatter) -> None:
        """Retain the formatter supplied by the container.

        Parameters
        ----------
        formatter : MessageFormatter
            Message formatter resolved from the active container scope.

        Returns
        -------
        None
            Store the formatter for the instance's operations.
        """
        self._formatter = formatter

    @remote
    async def preview(self, text: str) -> str:
        """Return the validated preview value.

        Parameters
        ----------
        text : str
            Client-supplied text to normalize.

        Returns
        -------
        str
            Normalized message text.
        """
        return self._formatter.format(text)

    @remote
    async def previewOnce(
        self,
        text: str,
        formatter: MessageFormatter,
    ) -> str:
        """Normalize text with the injected formatter.

        Parameters
        ----------
        text : str
            Client-supplied text to normalize.
        formatter : MessageFormatter
            Message formatter resolved from the active container scope.

        Returns
        -------
        str
            Normalized message text.
        """
        return formatter.format(text)
```

In `__init__()`, Orionis resolves `MessageFormatter` and supplies it when constructing the hub. `preview()` uses that dependency stored in `self._formatter`; its slot allows this subclass to store the attribute.

In `previewOnce()`, Orionis identifies `text: str` as client data and `formatter: MessageFormatter` as a service. It converts and validates the text, resolves the service from the container, and executes the method with both arguments. You do not need to instantiate or pass the service when registering the route.

Add this to `routes/websocket.py`:

```python
from app.realtime.hubs.preview_hub import PreviewHub
from orionis.support.facades import Route

Route.hub("/realtime/preview", PreviewHub)
```

After you [install the client from npm](/en/realtime/javascript-client#install-from-npm), try the two methods from a browser module. Both calls send only the text.

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/preview");

try {
    await client.connect();
    console.log(await client.invoke("preview", ["  Hola  "])); // Hola
    console.log(await client.invoke("previewOnce", ["  Hola  "])); // Hola
} finally {
    await client.dispose();
}
```

The server injects `formatter`. Sending it through `args` or `kwargs` produces `invalid_arguments`. In a [TypeScript contract](/en/realtime/javascript-client#use-typescript), include only `text` in the argument tuple for each method. Both calls return a string.

### Instances, context, and hooks

The runtime constructs a new hub for each invocation. Service lifetime and reuse depend on their bindings: an unregistered concrete class is automatically built, but constructor and method injection are not guaranteed to receive the same object. A `scoped` binding shares one instance within that invocation's scope; another invocation has an independent scope.

`WebSocket` and `HubContext` can also be injected by type into constructors and remote methods. They are already registered in the active scope. However, `self.context`, `self.clients`, and `self.groups` are assigned **after** the constructor executes: use these attributes inside methods and hooks, rather than in `__init__()`.

The `onConnect(self)` and `onDisconnect(self, code, reason)` hooks are called directly with their lifecycle arguments; they do not receive additional dependencies through parameters. If they need a service, inject it through the constructor and use the corresponding attribute. Each hook receives a new hub instance; an attribute stored in `onConnect()` does not automatically survive into invocations or `onDisconnect()`.

Keep annotation classes imported and available when loading the module: Orionis resolves them during compilation. Importing them exclusively inside `TYPE_CHECKING` can prevent this.

Unannotated parameters, positional-only parameters, `*args`, `**kwargs`, and ambiguous unions mixing data and services are rejected. Remote methods must be ordinary instance methods, not `staticmethod`, `classmethod`, or properties. Names and aliases must be public Python identifiers of at most 128 characters, cannot start with `_`, and cannot be duplicated.

## Context and route parameters

| Attribute | Content |
|---|---|
| `self.context.connection_id` | Identifier generated for this connection. It changes after reconnecting. |
| `self.context.socket` | The connection's `WebSocket` object. |
| `self.context.user` | The `IAuthenticatable` identity when the connection starts, or `None` for a guest. |
| `self.clients` | `HubClients` selects recipients for events or invocations. |
| `self.groups` | `HubGroups` provides `join` and `leave` for the current connection. |

A route such as `Route.hub("/realtime/projects/{project_id:int}", ProjectHub)` exposes its parameter as follows:

```python
from orionis.realtime import Hub, remote


class ProjectHub(Hub):
    """Expose the project selected by the connection URL."""

    @remote
    async def current(self) -> dict[str, int]:
        """Return the project identifier from the connection route.

        Returns
        -------
        dict[str, int]
            Identifier returned by the operation.
        """
        project_id = self.context.socket.routeParams()["project_id"]
        return {"project_id": project_id}
```

`project_id` is already an `int`. It is not automatically injected as a remote argument: declaring `current(self, project_id: int)` would make it part of the client's invocation data.

The WebSocket handshake does not automatically apply HTTP session, CSRF, or identity-resolution layers. For authenticated users, configure WebSocket middleware to resolve identity and authorize access. Shared cookies or `@remote` alone do not authenticate; groups do not replace permissions either.

## Lifecycle and instances

Orionis creates an instance for `onConnect()`, a new one for **every invocation**, and another for `onDisconnect()`. Do not store state shared across calls in hub attributes. Use `self.context.socket.state` for connection-local data and services/storage for persistent data.

```mermaid
flowchart TD
    A["Validated handshake and resolved Hub route"] --> B["Register connection in its active scope"]
    B --> C["New instance: onConnect()"]
    C --> D{"Is the connection still open?"}
    D -- No --> K["Cancel and release connection-owned work"]
    D -- Yes --> E["Accept if needed and send ready"]
    E --> F["Read protocol messages"]
    F --> G["invoke: schedule independent task"]
    G --> F
    G --> H["Task: open new scope"]
    H --> P["Convert arguments, validate schemas, and resolve services"]
    P --> Q["Build new hub instance"]
    Q --> I["Execute method and send stream items if present"]
    I --> O["Release scope and send termination"]
    F --> J["Disconnect, close, or failure"]
    J --> K
    K --> L["Remove connection and group memberships"]
    L --> M["New instance: onDisconnect(code, reason)"]
    M --> N["Close socket and release scope"]
```

`onConnect()` runs before `ready`. It can join groups or reject the handshake with `await self.context.socket.reject(403)`. The runtime accepts afterward if acceptance is still pending. Event recipients only include ready connections. Use the hook to prepare connection state and wait for caller results from a remote method after readiness. Bound external initialization with its own deadline, since `invocation_timeout` governs remote invocations.

`onDisconnect(code, reason)` runs after removing the connection from the registry and its groups. It has a five-second limit; failures are logged without preventing the attempt to close the socket. Use it to release application resources idempotently, without sending a final event to the disconnected client.

Invocations can run concurrently, each with its own scope and a copy of the connection's authentication context. Do not assume they finish in arrival order.

In an existing hub that requires an authenticated connection, reject anonymous handshakes. Use the connection ID for cleanup because each hook can run on a different instance.

```python
import logging
from orionis.realtime import Hub

class UpdatesHub(Hub):
    async def onConnect(self):
        if self.context.user is None:
            await self.context.socket.reject(403)
            return
        await self.groups.join("updates")

    async def onDisconnect(self, code: int, reason: str | None = None):
        logging.info("Closed %s (%s)", self.context.connection_id, code)
```

## Responses and business errors

A method returns protocol-serializable data. A compatible schema/structure, scalar, collection, or `None` travels in `completion`. An asynchronous iterable produces a stream. The Realtime runtime encodes the actual result. Validate application output explicitly with the schema validator when its fields must satisfy output rules. The return annotation helps identify declared streams.

For a business rejection:

```python
from orionis.realtime import Hub, remote
from orionis.realtime.errors import RPCError


class OrderHub(Hub):
    """Demonstrate an application-defined RPC rejection."""

    @remote
    async def cancel(self, order_id: int) -> dict[str, int]:
        """Cancel an order unless its status prevents the operation.

        Parameters
        ----------
        order_id : int
            Client-supplied order identifier.

        Returns
        -------
        dict[str, int]
            Identifier returned by the operation.

        Raises
        ------
        RPCError
            If the example order is already closed.
        """
        if order_id == 42:
            raise RPCError("order_closed", "This order is already closed")
        return {"cancelled": order_id}
```

With `Route.hub("/realtime/orders", OrderHub)`, canceling `42` returns code `order_closed`. The runtime keeps the code and replaces its text with `"Invocation failed"`; it does not automatically transmit the `RPCError` message or traceback. Clients can translate codes into their own messages. Unexpected failures produce `internal_error`. See the [protocol reference](/en/realtime/protocol-and-streaming) for other codes.
