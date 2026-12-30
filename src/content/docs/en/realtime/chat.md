---
title: "Realtime chat with rooms"
description: "Build a complete chat with a typed Hub, isolated rooms, an HTML view, and native JavaScript."
editUrl: true
lastUpdated: false
---

This example connects multiple tabs to a public room, validates messages, and broadcasts them to its participants. It uses Orionis Framework, `Hub`, Orionis schemas, and the [JavaScript and TypeScript client](/en/realtime/javascript-client).

This is an **anonymous** demonstration: users supply their names and anyone who knows a room URL can join. A private application must resolve identity and authorize room access before joining the group. This example stores no history and does not promise delivery to disconnected users.

## 1. Create the hub

Add the chat operations to a suitable application hub, or create the following example module when that path is free. The generator is an optional way to create a missing class; skip it when integrating an existing hub.

```bash
uv run orionis make:realtime-hub chat
```

For a newly generated, unused example module, implement the class below instead of its initial echo action. If that module or hub already serves application operations, retain them and integrate `ChatMessage`, `onConnect()` and `publish()` deliberately, or choose another class/module name and adjust the route import.

```python
from orionis.realtime import Hub, remote
from orionis.realtime.errors import RPCError
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength
from orionis.schemas.fields import Field


class ChatMessage(Schema, forbid_unknown_fields=True):
    """Describe the author and text accepted by the public chat."""

    author: Field[str, MinLength(1), MaxLength(40)]
    text: Field[str, MinLength(1), MaxLength(500)]


class ChatHub(Hub):
    """Broadcast validated messages to the URL-selected room."""

    async def onConnect(self) -> None:
        """Join the room selected during the WebSocket handshake.

        Returns
        -------
        None
            Register this connection's room membership before readiness.
        """
        room = self.context.socket.routeParams()["room"]
        await self.groups.join(room)

    @remote
    async def publish(self, message: ChatMessage) -> dict[str, int]:
        """Publish a message to the current room.

        Parameters
        ----------
        message : ChatMessage
            Author and text validated by the hub dispatcher.

        Returns
        -------
        dict[str, int]
            Successful and failed transport delivery counts.

        Raises
        ------
        RPCError
            If the author or message contains only whitespace.
        """
        author = message.author.strip()
        text = message.text.strip()
        if not author or not text:
            raise RPCError("empty_message", "Author and text cannot be blank")

        room = self.context.socket.routeParams()["room"]
        delivery = await self.clients.group(room).send(
            "message",
            {
                "room": room,
                "author": author,
                "text": text,
                "sender": self.context.connection_id,
            },
        )
        return {"delivered": delivery.sent, "failed": delivery.failed}
```

The room comes from the handshake URL, not from a client message. `onConnect()` joins the group before announcing `ready`. `publish()` validates the schema, rejects whitespace-only text, and broadcasts the `message` event to that room's members, including the sender.

The return value is an **acknowledgement of transport deliveries**. It does not confirm that every browser displayed the message. The visible message arrives through a `send` event, so the client does not add it again when receiving `completion`.

## 2. Register the socket and page

Add this declaration to the application's registered WebSocket route file. The chat URL needs `room`; keep an existing `/realtime/echo` endpoint if the application still uses it. These are separate routes, not a reason to replace a working hub registration.

```python
from app.realtime.hubs.chat_hub import ChatHub
from orionis.support.facades import Route

Route.hub("/realtime/chat/{room:slug}", ChatHub).name("realtime.chat")
```

`slug` accepts lowercase ASCII letters, digits, and hyphens. Examples include `lobby` and `python-help`. A room that does not match the converter does not resolve the route.

Add the HTML page in `routes/web.py`:

```python
from orionis.support.facades import Route

Route.view("/chat", "chat").name("chat")
```

Check that the existing `app.withRouting(...)` call includes `web="routes/web.py"` and `websocket="routes/websocket.py"` before `app.create()`. Keep the other routes. [Routes and lifecycle](/en/realtime/routing-and-lifecycle) explains this configuration.

Include the WebSocket file once in the current bootstrap/app.py registration. Keep your other route files.

```python
app.withRouting(
    web="routes/web.py",
    api="routes/api.py",
    websocket="routes/websocket.py",
)
app.create()
```

## 3. Create the browser client

If your frontend does not already provide the client, [install the latest client from npm](/en/realtime/javascript-client#install-from-npm). This HTML page uses native browser modules. Follow [Serve the module from Orionis](/en/realtime/javascript-client#serve-the-module-from-orionis) to expose the installed `orionis-realtime.js` file at `/assets/orionis-realtime.js`.

If your frontend uses a bundler, import `RealtimeClient` from `@orionis-framework/realtime-client`. In a TypeScript project, you can [type the `publish` method and `message` event](/en/realtime/javascript-client#use-typescript) in `.ts` and `.tsx` files.

Save this complete document as `resources/views/chat.html`, the default views directory:

```html
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Orionis Realtime Chat</title>
</head>
<body>
    <h1>Chat: <span id="room"></span></h1>
    <p id="status" role="status">Connecting...</p>
    <form id="chat-form">
        <label>
            Name
            <input id="author" maxlength="40" value="Ada" required>
        </label>
        <label>
            Message
            <input id="text" maxlength="500" required>
        </label>
        <button id="send" disabled>Send</button>
    </form>
    <p id="delivery" aria-live="polite"></p>
    <ul id="messages" aria-live="polite"></ul>

    <script type="module">
        import { RealtimeClient } from "/assets/orionis-realtime.js";

        const room = new URLSearchParams(location.search).get("room") || "lobby";
        const validRoom = /^[a-z0-9-]{1,256}$/.test(room);
        const status = document.querySelector("#status");
        const button = document.querySelector("#send");
        const text = document.querySelector("#text");
        const author = document.querySelector("#author");
        const delivery = document.querySelector("#delivery");
        const messages = document.querySelector("#messages");
        document.querySelector("#room").textContent = room;

        const url = new URL("/realtime/chat/" + encodeURIComponent(room), location.href);
        url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
        const client = new RealtimeClient(url);
        let sending = false;
        const errorText = {
            validation_error: "Invalid name or message.",
            empty_message: "Enter a name and a message.",
            busy: "Too many operations; try again later.",
            timeout: "The server did not complete the operation in time.",
        };

        function updateButton() {
            button.disabled = sending || client.state !== "connected";
        }

        client.onState(({ state }) => {
            status.textContent = state === "connected"
                ? "Connected to " + room
                : "State: " + state;
            updateButton();
        });
        client.onError((error) => {
            delivery.textContent = errorText[error.code] || "Realtime reported a problem.";
        });
        client.on("message", ([item]) => {
            if (!item || typeof item.author !== "string" || typeof item.text !== "string") return;
            const row = document.createElement("li");
            row.textContent = item.author + ": " + item.text;
            messages.append(row);
            while (messages.children.length > 200) messages.firstElementChild.remove();
        });

        async function connect() {
            if (!validRoom) {
                status.textContent = "Use a room with 1–256 lowercase letters, digits or hyphens.";
                return;
            }
            try {
                await client.connect();
            } catch {
                status.textContent = "Connection unavailable.";
            }
        }

        document.querySelector("#chat-form").addEventListener("submit", async (event) => {
            event.preventDefault();
            if (sending || client.state !== "connected") return;
            sending = true;
            updateButton();
            const sentText = text.value;
            try {
                const result = await client.invoke("publish", [{
                    author: author.value.trim(),
                    text: sentText.trim(),
                }], { timeoutMs: 8000, serverTimeout: 5 });
                if (!Number.isInteger(result?.delivered) || !Number.isInteger(result?.failed)) {
                    throw new TypeError("Invalid delivery response");
                }
                delivery.textContent = "Delivered: " + result.delivered
                    + "; failed: " + result.failed + ".";
                if (text.value === sentText) text.value = "";
                text.focus();
            } catch (error) {
                delivery.textContent = errorText[error.code] || "Delivery could not be confirmed. The message will not be resent automatically.";
            } finally {
                sending = false;
                updateButton();
            }
        });

        window.addEventListener("pagehide", () => { void client.stop(); });
        window.addEventListener("pageshow", (event) => {
            if (event.persisted) void connect();
        });
        await connect();
    </script>
</body>
</html>
```

The client validates the room against the route's character set and the 256-character group budget before connecting. It waits for `ready` before enabling sends and reconnects according to its policy. State changes control the connection status. The separate `onError` observer also handles callback and capacity failures that can occur while connected.

The local deadline is eight seconds and server execution requests five. Unconfirmed text remains in the input for reconciliation after an interrupted operation. The visible list keeps the latest 200 messages to bound DOM growth. `pagehide` stops the client and `pageshow` reconnects it when the page returns from the browser cache.

`textContent` displays messages as text without interpreting user input as HTML. The connection uses the page's host and port and selects `wss:` for HTTPS pages.

<a id="4-run-with-one-worker"></a>

## 4. Check delivery within the existing worker

Use the application's existing chat page and current HTTP origin. For the optional two-tab check, first confirm both connections reach the same worker: the built-in room registry is process-local. This example does not require changing `APP_ENV`, starting another service or replacing deployment settings.


A development server typically runs one worker, while a deployment may have several. Interpret the delivery counts within the worker handling each connection. If you test with Node.js, see the [connection shutdown guidance](/en/realtime/groups-and-deployment#node-rsgi-shutdown).

Production mode can use multiple workers on Unix. `serve` derives that count from the environment and platform. Configure the production launcher for a single process when relying on this worker-local registry, or implement a distributed strategy. Read [Groups and deployment](/en/realtime/groups-and-deployment) before using multiple workers.

On the application's current origin, optionally open two tabs at `/chat?room=lobby`, choose different names and send messages. Both receive `lobby` events when they share the worker. A third tab at `/chat?room=python-help` receives only `python-help` events. Retain any deployment prefix in all three URLs.

Use the same host in every tab. The server checks handshake origins and the default configuration allows the same origin.

## Message flow

```mermaid
sequenceDiagram
    participant A as Browser A
    participant K as WebSocket kernel
    participant H as ChatHub
    participant B as Browser B in the same room
    A->>K: Handshake /realtime/chat/lobby
    K->>H: onConnect() and groups.join("lobby")
    H-->>A: ready
    Note over B: B also connects and receives ready
    A->>H: invoke publish with id and ChatMessage
    H->>H: Convert and validate schema
    H->>A: send message
    H->>B: send message
    H-->>A: completion with delivered and failed
    A->>A: Resolve promise without duplicating message
```

Connections in another room are not recipients. Groups are selected by hub class and name: reusing `ChatHub` on another route shares that hub's room namespace. A URL prefix alone does not isolate organizations or users.

## Verify and extend the example

- A valid message appears once in each tab in the room.
- The page trims author and text before sending. Empty values, invalid types, or lengths outside the schema produce `validation_error`. A direct RPC containing whitespace-only strings reaches the hub's `empty_message` check.
- Closing a tab cancels its pending calls and removes its groups.
- Reloading creates a new connection, runs `onConnect()`, and rejoins the room. Earlier messages are not recovered.
- If only the sender receives messages across tabs, verify that the server uses one worker and all tabs share the same room and host.

For history, save messages in a domain service and query that history explicitly. For private rooms, check permissions during admission and operations. Broadcasting from another process requires a distributed strategy; configuring Redis in another module does not automatically turn this local registry into a backplane.
